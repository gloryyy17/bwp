import 'package:flutter/services.dart';

class PickedKycDocument {
  const PickedKycDocument({
    required this.fileName,
    required this.mimeType,
    required this.sizeBytes,
    required this.sha256,
    this.bytes,
  });

  final String fileName;
  final String mimeType;
  final int sizeBytes;
  final String sha256;
  final Uint8List? bytes;

  /// Generates a private vault storage reference compatible with `POST /api/v1/kyc/submissions`
  /// without exposing local device paths or public URLs.
  String toPrivateVaultReference({
    required String userId,
    required String documentType,
  }) {
    final shortHash = sha256.length >= 16 ? sha256.substring(0, 16) : sha256;
    final cleanUser = userId.replaceAll(RegExp(r'[^a-zA-Z0-9_-]'), '');
    final cleanType = documentType.toLowerCase();
    return 'kyc-vault/$cleanUser/$cleanType-$shortHash.enc';
  }
}

/// Bridge to native Android document picker, PDF receipt renderer, and share sheet.
class AndroidPlatformBridge {
  AndroidPlatformBridge({MethodChannel? channel})
      : _channel = channel ?? const MethodChannel('org.bwp.welfare/platform');

  final MethodChannel _channel;

  Future<PickedKycDocument?> pickKycDocument() async {
    try {
      final raw = await _channel.invokeMapMethod<String, dynamic>('pickKycDocument');
      if (raw == null) return null;
      final rawBytes = raw['bytes'];
      return PickedKycDocument(
        fileName: raw['fileName']?.toString() ?? 'document',
        mimeType: raw['mimeType']?.toString() ?? 'application/octet-stream',
        sizeBytes: (raw['sizeBytes'] as num?)?.toInt() ?? 0,
        sha256: raw['sha256']?.toString() ?? '',
        bytes: rawBytes is Uint8List ? rawBytes : null,
      );
    } on MissingPluginException {
      return null;
    }
  }

  Future<String?> generateReceiptPdf({
    required String receiptNumber,
    required String donorName,
    required String donorEmail,
    required String amountDisplay,
    required String dateDisplay,
    required String paymentReference,
    required String status,
    required List<String> allocations,
  }) async {
    try {
      return await _channel.invokeMethod<String>('generateReceiptPdf', {
        'receiptNumber': receiptNumber,
        'donorName': donorName,
        'donorEmail': donorEmail,
        'amountDisplay': amountDisplay,
        'dateDisplay': dateDisplay,
        'paymentReference': paymentReference,
        'status': status,
        'allocations': allocations,
      });
    } on MissingPluginException {
      return null;
    }
  }

  Future<({String email, String fullName})?> pickGoogleAccount() async {
    try {
      final raw = await _channel.invokeMapMethod<String, dynamic>(
        'pickGoogleAccount',
      );
      if (raw == null || raw['email'] == null) return null;
      return (
        email: raw['email'].toString(),
        fullName: raw['fullName']?.toString() ?? 'BWP Member',
      );
    } on MissingPluginException {
      return null;
    }
  }

  Future<bool> sharePdfFile({
    required String filePath,
    required String title,
  }) async {
    try {
      final shared = await _channel.invokeMethod<bool>('sharePdfFile', {
        'filePath': filePath,
        'title': title,
      });
      return shared ?? false;
    } on MissingPluginException {
      return false;
    }
  }
}
