import 'dart:convert';
import 'dart:typed_data';

import 'package:bwp_donor_app/core/config/app_config.dart';
import 'package:bwp_donor_app/core/l10n/app_localizations.dart';
import 'package:bwp_donor_app/core/network/api_client.dart';
import 'package:bwp_donor_app/core/network/api_exception.dart';
import 'package:bwp_donor_app/core/storage/secure_token_storage.dart';
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class _MockAdapter implements HttpClientAdapter {
  _MockAdapter(this.handler);

  final ResponseBody Function(RequestOptions options) handler;
  RequestOptions? lastRequest;

  @override
  void close({bool force = false}) {}

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    lastRequest = options;
    return handler(options);
  }
}

void main() {
  group('AppLocalizations (en, mr, hi)', () {
    test('loads all 3 supported locales with non-empty translations', () async {
      for (final locale in AppLocalizations.supportedLocales) {
        expect(AppLocalizations.delegate.isSupported(locale), isTrue);
        final l10n = await AppLocalizations.delegate.load(locale);
        expect(l10n.appTitle, isNotEmpty);
        expect(l10n.navHome, isNotEmpty);
        expect(l10n.navCauses, isNotEmpty);
        expect(l10n.navDonate, isNotEmpty);
        expect(l10n.navMyGiving, isNotEmpty);
        expect(l10n.navProfile, isNotEmpty);
        expect(l10n.dailyRupeeBannerTitle, isNotEmpty);
        expect(l10n.fundsCollectedLabel, isNotEmpty);
      }
      expect(
        AppLocalizations.delegate.isSupported(const Locale('fr')),
        isFalse,
      );
    });
  });

  group('ApiException & DioBwpApiClient', () {
    test('parses FastAPI _error_payload shape cleanly', () {
      final err = ApiException.fromResponseBody(
        statusCode: 403,
        data: const {
          'error': {
            'code': 'HTTP_403',
            'message': 'Mock contract endpoints are disabled.',
          },
        },
      );
      expect(err.statusCode, 403);
      expect(err.code, 'HTTP_403');
      expect(err.message, 'Mock contract endpoints are disabled.');
    });

    test('attaches X-Request-ID & Bearer token and parses mock preview',
        () async {
      final storage = MemoryTokenStorage();
      await storage.saveTokens(
        accessToken: 'jwt-abc',
        refreshToken: 'ref-xyz',
      );

      final adapter = _MockAdapter((options) {
        return ResponseBody.fromString(
          jsonEncode({
            'mock': true,
            'notice': 'MOCK_MODE response only',
            'cause_id': '00000000-0000-4000-8000-000000000101',
            'amount_paise': 50000,
            'currency': 'INR',
            'simulated_provider': 'MOCK',
            'creates_verified_payment': false,
            'creates_ledger_entry': false,
          }),
          200,
          headers: {
            Headers.contentTypeHeader: [Headers.jsonContentType],
          },
        );
      });

      final dio = Dio(BaseOptions(baseUrl: 'http://127.0.0.1:8000'))
        ..httpClientAdapter = adapter;

      final client = DioBwpApiClient(
        config: const AppConfig(
          apiBaseUrl: 'http://127.0.0.1:8000',
          mockMode: true,
        ),
        tokenStorage: storage,
        dio: dio,
      );

      final preview = await client.previewMockDonation(
        causeId: '00000000-0000-4000-8000-000000000101',
        amountPaise: 50000,
      );

      expect(preview.createsVerifiedPayment, isFalse);
      expect(preview.createsLedgerEntry, isFalse);
      expect(adapter.lastRequest?.headers['Authorization'], 'Bearer jwt-abc');
      expect(adapter.lastRequest?.headers['X-Request-ID'], isNotNull);
    });
  });
}
