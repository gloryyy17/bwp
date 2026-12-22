import 'dart:convert';
import 'dart:typed_data';

import 'package:bwp_mobile/core/config/app_config.dart';
import 'package:bwp_mobile/core/models/bwp_models.dart';
import 'package:bwp_mobile/core/network/api_client.dart';
import 'package:bwp_mobile/core/services/live_bwp_repository.dart';
import 'package:bwp_mobile/core/storage/secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  const testConfig = AppConfig(
    environment: AppEnvironment.production,
    apiBaseUrl: 'https://bwp-1-0mw0.onrender.com',
    upiVpa: '',
    upiPayeeName: 'Buddhist Welfare Program',
    devWebhookSecret: '',
  );

  test('LiveBwpRepository uploads raw KYC bytes to /submissions/upload', () async {
    final storage = SecureTokenStorage();
    await storage.write(SecureTokenStorage.accessTokenKey, 'test-jwt');

    late http.Request capturedRequest;
    final mockClient = MockClient((request) async {
      capturedRequest = request;
      return http.Response(
        jsonEncode({
          'id': 'sub-123',
          'user_id': 'user-456',
          'document_type': 'AADHAAR_MASKED',
          'document_reference': 'doc-789',
          'status': 'SUBMITTED',
          'submitted_at': '2026-12-22T10:00:00Z',
          'reviewed_at': null,
        }),
        201,
      );
    });

    final api = BwpApiClient(
      baseUrl: testConfig.apiBaseUrl,
      tokenStorage: storage,
      httpClient: mockClient,
    );
    final repo = LiveBwpRepository(
      apiClient: api,
      tokenStorage: storage,
      config: testConfig,
    );

    final pdfBytes = Uint8List.fromList(utf8.encode('%PDF-1.4\nSynthetic KYC'));
    final result = await repo.submitKycDocument(
      documentType: KycDocumentType.aadhaarMasked,
      documentReference: 'kyc-vault/user/aadhaar.enc',
      fileBytes: pdfBytes,
      contentType: 'application/pdf',
    );

    expect(result.id, 'sub-123');
    expect(result.status, KycStatus.submitted);
    expect(capturedRequest.method, 'POST');
    expect(
      capturedRequest.url.toString(),
      'https://bwp-1-0mw0.onrender.com/api/v1/kyc/submissions/upload?document_type=AADHAAR_MASKED',
    );
    expect(capturedRequest.headers['Authorization'], 'Bearer test-jwt');
    expect(capturedRequest.headers['Content-Type'], 'application/pdf');
    expect(capturedRequest.bodyBytes, pdfBytes);
  });

  test('LiveBwpRepository rejects KYC submission without file bytes', () async {
    final storage = SecureTokenStorage();
    final mockClient = MockClient((_) async => throw StateError('Should not call network'));
    final api = BwpApiClient(
      baseUrl: testConfig.apiBaseUrl,
      tokenStorage: storage,
      httpClient: mockClient,
    );
    final repo = LiveBwpRepository(
      apiClient: api,
      tokenStorage: storage,
      config: testConfig,
    );

    expect(
      () => repo.submitKycDocument(
        documentType: KycDocumentType.pan,
        documentReference: 'kyc-vault/user/pan.enc',
      ),
      throwsA(isA<ApiException>().having((e) => e.code, 'code', 'FILE_REQUIRED')),
    );
  });
}
