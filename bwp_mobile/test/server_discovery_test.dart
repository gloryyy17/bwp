import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

import 'package:bwp_mobile/core/network/api_client.dart';
import 'package:bwp_mobile/core/network/server_discovery.dart';
import 'package:bwp_mobile/core/storage/secure_storage.dart';

void main() {
  group('ServerDiscovery URL classification', () {
    test('identifies private LAN, loopback, emulator, and .local URLs', () {
      expect(ServerDiscovery.isLocalOrPrivateUrl('http://192.168.1.15:8000'), isTrue);
      expect(ServerDiscovery.isLocalOrPrivateUrl('http://192.168.1.31:8000'), isTrue);
      expect(ServerDiscovery.isLocalOrPrivateUrl('http://10.0.2.2:8000'), isTrue);
      expect(ServerDiscovery.isLocalOrPrivateUrl('http://172.20.10.3:8000'), isTrue);
      expect(ServerDiscovery.isLocalOrPrivateUrl('http://127.0.0.1:8000'), isTrue);
      expect(ServerDiscovery.isLocalOrPrivateUrl('http://Gayu.local:8000'), isTrue);

      expect(ServerDiscovery.isLocalOrPrivateUrl('https://api.bwp.example.org'), isFalse);
      expect(ServerDiscovery.isLocalOrPrivateUrl('https://172.32.0.1:8000'), isFalse);
      expect(ServerDiscovery.isLocalOrPrivateUrl('not-a-url'), isFalse);
    });
  });

  group('ServerDiscovery health check & BwpApiClient recovery', () {
    test('verifies BWP /health JSON and rejects non-BWP responses', () async {
      final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
      addTearDown(() => server.close(force: true));

      var returnValid = true;
      server.listen((req) async {
        if (req.uri.path == '/health') {
          req.response.statusCode = 200;
          req.response.headers.contentType = ContentType.json;
          req.response.write(
            jsonEncode(
              returnValid
                  ? {'status': 'ok', 'database': 'connected'}
                  : {'status': 'other'},
            ),
          );
        } else {
          req.response.statusCode = 404;
        }
        await req.response.close();
      });

      final url = 'http://127.0.0.1:${server.port}';
      expect(await ServerDiscovery.verifyBwpHealth(url), isTrue);

      returnValid = false;
      expect(await ServerDiscovery.verifyBwpHealth(url), isFalse);
    });

    test('automatically discovers new local server URL and retries request', () async {
      final liveServer = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
      addTearDown(() => liveServer.close(force: true));

      liveServer.listen((req) async {
        if (req.uri.path == '/api/v1/causes') {
          req.response.statusCode = 200;
          req.response.headers.contentType = ContentType.json;
          req.response.write(jsonEncode([{'id': 'cause-1'}]));
        } else {
          req.response.statusCode = 404;
        }
        await req.response.close();
      });

      final deadServer = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
      final deadPort = deadServer.port;
      await deadServer.close(force: true);

      final discoveredUrl = 'http://127.0.0.1:${liveServer.port}';
      var discoveryCalls = 0;

      final client = BwpApiClient(
        baseUrl: 'http://127.0.0.1:$deadPort',
        tokenStorage: SecureTokenStorage(),
        onDiscoverServer: () async {
          discoveryCalls += 1;
          return discoveredUrl;
        },
      );

      final result = await client.get('/api/v1/causes', authenticated: false);
      expect(discoveryCalls, 1);
      expect(client.baseUrl, discoveredUrl);
      expect(result, [{'id': 'cause-1'}]);
    });
  });
}
