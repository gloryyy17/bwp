import 'dart:async';
import 'dart:convert';
import 'dart:io';

/// Automatic LAN and local-transport discovery for the BWP FastAPI backend.
///
/// When a PC's Wi-Fi IP changes via DHCP (e.g., 192.168.1.15 -> 192.168.1.31),
/// this utility probes local transports and the device's active Wi-Fi `/24`
/// subnet for `/health` so the mobile app reconnects automatically without
/// requiring manual IP updates or APK rebuilds.
class ServerDiscovery {
  const ServerDiscovery._();

  static const int defaultPort = 8000;

  /// Returns true only for loopback, emulator, `.local`, or RFC1918 LAN URLs.
  /// Public production URLs (e.g. `https://api.bwp.example.org`) return false
  /// so production builds never scan local networks.
  static bool isLocalOrPrivateUrl(String rawUrl) {
    final uri = Uri.tryParse(rawUrl.trim());
    if (uri == null || uri.host.isEmpty) return false;
    final host = uri.host.toLowerCase();

    if (host == 'localhost' ||
        host == '127.0.0.1' ||
        host == '10.0.2.2' ||
        host.endsWith('.local')) {
      return true;
    }

    return _isPrivateIpv4(host);
  }

  static bool _isPrivateIpv4(String host) {
    final parts = host.split('.');
    if (parts.length != 4) return false;
    final octets = <int>[];
    for (final part in parts) {
      final value = int.tryParse(part);
      if (value == null || value < 0 || value > 255) return false;
      octets.add(value);
    }

    final a = octets[0];
    final b = octets[1];
    if (a == 10) return true;
    if (a == 192 && b == 168) return true;
    if (a == 172 && b >= 16 && b <= 31) return true;
    return false;
  }

  /// Verifies that [baseUrl]/health responds HTTP 200 with a BWP health payload.
  static Future<bool> verifyBwpHealth(
    String baseUrl, {
    Duration timeout = const Duration(milliseconds: 1200),
  }) async {
    final cleanUrl = baseUrl.trim().replaceAll(RegExp(r'/+$'), '');
    final uri = Uri.tryParse('$cleanUrl/health');
    if (uri == null || !uri.hasScheme || uri.host.isEmpty) return false;

    final client = HttpClient()..connectionTimeout = timeout;
    try {
      final request = await client.getUrl(uri).timeout(timeout);
      request.headers.set(HttpHeaders.acceptHeader, 'application/json');
      final response = await request.close().timeout(timeout);
      if (response.statusCode != 200) return false;

      final body = await response.transform(utf8.decoder).join().timeout(timeout);
      final decoded = jsonDecode(body);
      return decoded is Map<String, dynamic> &&
          decoded['status'] == 'ok' &&
          decoded.containsKey('database');
    } catch (_) {
      return false;
    } finally {
      client.close(force: true);
    }
  }

  /// Attempts to locate a reachable BWP backend on local transports or the
  /// device's Wi-Fi `/24` subnet. Returns the normalized base URL or `null`.
  static Future<String?> discover({
    String? currentUrl,
    int port = defaultPort,
  }) async {
    final parsedCurrent =
        currentUrl == null ? null : Uri.tryParse(currentUrl.trim());
    final targetPort = (parsedCurrent != null && parsedCurrent.hasPort)
        ? parsedCurrent.port
        : port;

    final fastCandidates = <String>{
      if (currentUrl != null && currentUrl.trim().isNotEmpty)
        currentUrl.trim().replaceAll(RegExp(r'/+$'), ''),
      'http://127.0.0.1:$targetPort',
      'http://10.0.2.2:$targetPort',
    }.toList();

    final fastMatch = await _firstHealthy(fastCandidates);
    if (fastMatch != null) return fastMatch;

    final subnetHosts = await _collectLanSubnetHosts();
    if (subnetHosts.isEmpty) return null;

    const batchSize = 64;
    for (var i = 0; i < subnetHosts.length; i += batchSize) {
      final end = (i + batchSize < subnetHosts.length)
          ? i + batchSize
          : subnetHosts.length;
      final batch = subnetHosts.sublist(i, end);

      final openIps = await Future.wait(
        batch.map((ip) => _probeTcpPort(ip, targetPort)),
      );
      final reachableUrls = openIps
          .whereType<String>()
          .map((ip) => 'http://$ip:$targetPort')
          .toList();

      if (reachableUrls.isNotEmpty) {
        final verified = await _firstHealthy(reachableUrls);
        if (verified != null) return verified;
      }
    }

    return null;
  }

  static Future<String?> _firstHealthy(List<String> urls) async {
    if (urls.isEmpty) return null;
    final checks = await Future.wait(
      urls.map((url) async => (await verifyBwpHealth(url)) ? url : null),
    );
    for (final match in checks) {
      if (match != null) return match;
    }
    return null;
  }

  static Future<String?> _probeTcpPort(String ip, int port) async {
    Socket? socket;
    try {
      socket = await Socket.connect(
        ip,
        port,
        timeout: const Duration(milliseconds: 350),
      );
      return ip;
    } catch (_) {
      return null;
    } finally {
      socket?.destroy();
    }
  }

  static Future<List<String>> _collectLanSubnetHosts() async {
    final interfaces = await NetworkInterface.list(
      type: InternetAddressType.IPv4,
      includeLoopback: false,
    );

    final prefixes = <String>{};
    final ownIps = <String>{};

    for (final iface in interfaces) {
      for (final addr in iface.addresses) {
        final ip = addr.address;
        if (!_isPrivateIpv4(ip)) continue;
        ownIps.add(ip);
        final parts = ip.split('.');
        if (parts.length == 4) {
          prefixes.add('${parts[0]}.${parts[1]}.${parts[2]}');
        }
      }
    }

    final candidates = <String>[];
    for (final prefix in prefixes) {
      for (var host = 1; host <= 254; host++) {
        final candidate = '$prefix.$host';
        if (!ownIps.contains(candidate)) {
          candidates.add(candidate);
        }
      }
    }
    return candidates;
  }
}
