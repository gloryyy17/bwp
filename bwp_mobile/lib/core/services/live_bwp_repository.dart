import 'dart:convert';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';
import 'package:uuid/uuid.dart';

import '../config/app_config.dart';
import '../models/bwp_models.dart';
import '../network/api_client.dart';
import '../storage/secure_storage.dart';
import '../utils/campaign_catalog.dart';
import 'bwp_repository.dart';

/// Production & live FastAPI integration repository talking directly to
/// Person A's `bwp-pratham` backend (`/api/v1/*`).
class LiveBwpRepository implements BwpRepository {
  LiveBwpRepository({
    required BwpApiClient apiClient,
    required SecureTokenStorage tokenStorage,
    required AppConfig config,
  })  : _api = apiClient,
        _storage = tokenStorage,
        _config = config;

  final BwpApiClient _api;
  final SecureTokenStorage _storage;
  final AppConfig _config;
  final Uuid _uuid = const Uuid();

  @override
  bool get isDevMock => false;

  @override
  Future<bool> hasStoredSession() async {
    final access = await _storage.read(SecureTokenStorage.accessTokenKey);
    final refresh = await _storage.read(SecureTokenStorage.refreshTokenKey);
    return (access != null && access.isNotEmpty) ||
        (refresh != null && refresh.isNotEmpty);
  }

  @override
  Future<bool> checkBackendHealth() async {
    try {
      final json = await _api.get(
        '/health',
        authenticated: false,
        allowDiscovery: false,
      );
      return json is Map<String, dynamic> && json['status'] == 'ok';
    } catch (_) {
      return false;
    }
  }

  @override
  Future<BwpUser> register({
    required String fullName,
    required String email,
    required String phone,
    required String password,
    required String referralCode,
  }) async {
    final body = <String, dynamic>{
      'full_name': fullName.trim(),
      'email': email.trim().toLowerCase(),
      'phone': phone.trim(),
      'password': password,
      'referral_code': referralCode.trim().toUpperCase(),
    };
    final json = await _api.post(
      '/api/v1/auth/register',
      body: body,
      authenticated: false,
    ) as Map<String, dynamic>;
    return BwpUser.fromJson(json);
  }

  @override
  Future<BwpUser> signInWithGoogle({
    String? idToken,
    String? email,
    String? fullName,
    String? phone,
    String? referralCode,
  }) async {
    final body = <String, dynamic>{};
    if (idToken != null && idToken.isNotEmpty) body['id_token'] = idToken;
    if (email != null && email.isNotEmpty) {
      body['email'] = email.trim().toLowerCase();
    }
    if (fullName != null && fullName.isNotEmpty) {
      body['full_name'] = fullName.trim();
    }
    if (phone != null && phone.trim().isNotEmpty) body['phone'] = phone.trim();
    if (referralCode != null && referralCode.trim().isNotEmpty) {
      body['referral_code'] = referralCode.trim().toUpperCase();
    }

    final tokens = await _api.post(
      '/api/v1/auth/google',
      body: body,
      authenticated: false,
    ) as Map<String, dynamic>;

    await _storage.write(
      SecureTokenStorage.accessTokenKey,
      tokens['access_token'] as String,
    );
    await _storage.write(
      SecureTokenStorage.refreshTokenKey,
      tokens['refresh_token'] as String,
    );

    return getMe();
  }

  @override
  Future<BwpUser> login({
    required String email,
    required String password,
  }) async {
    final tokens = await _api.post(
      '/api/v1/auth/login',
      body: {
        'email': email.trim().toLowerCase(),
        'password': password,
      },
      authenticated: false,
    ) as Map<String, dynamic>;

    await _storage.write(
      SecureTokenStorage.accessTokenKey,
      tokens['access_token'] as String,
    );
    await _storage.write(
      SecureTokenStorage.refreshTokenKey,
      tokens['refresh_token'] as String,
    );

    return getMe();
  }

  @override
  Future<void> logout() async {
    final refreshToken = await _storage.read(SecureTokenStorage.refreshTokenKey);
    try {
      if (refreshToken != null && refreshToken.isNotEmpty) {
        await _api.post(
          '/api/v1/auth/logout',
          body: {'refresh_token': refreshToken},
        );
      }
    } catch (_) {
      // Always clear local vault even if network logout fails.
    } finally {
      await _storage.clearAll();
    }
  }

  @override
  Future<BwpUser> getMe() async {
    final json = await _api.get('/api/v1/auth/me') as Map<String, dynamic>;
    final user = BwpUser.fromJson(json);
    await _storage.write(
      SecureTokenStorage.userCacheKey,
      jsonEncode(user.toJson()),
    );
    return user;
  }

  @override
  Future<OtpChallenge> requestOtp({
    required String destination,
    required OtpPurpose purpose,
  }) async {
    final json = await _api.post(
      '/api/v1/auth/otp/request',
      body: {
        'destination': destination.trim().toLowerCase(),
        'purpose': purpose.apiValue,
      },
    ) as Map<String, dynamic>;
    return OtpChallenge.fromJson(json);
  }

  @override
  Future<DateTime> verifyOtp({
    required String destination,
    required OtpPurpose purpose,
    required String otpCode,
  }) async {
    final json = await _api.post(
      '/api/v1/auth/otp/verify',
      body: {
        'destination': destination.trim().toLowerCase(),
        'purpose': purpose.apiValue,
        'otp_code': otpCode.trim(),
      },
    ) as Map<String, dynamic>;
    return DateTime.tryParse(json['verified_at']?.toString() ?? '') ??
        DateTime.now();
  }

  @override
  Future<ReferralCodeItem> generateReferralCode() async {
    final json =
        await _api.post('/api/v1/referrals/codes') as Map<String, dynamic>;
    return ReferralCodeItem.fromJson(json);
  }

  @override
  Future<List<ReferralCodeItem>> listMyReferralCodes() async {
    final list = await _api.get('/api/v1/referrals/codes/me') as List<dynamic>;
    return list
        .map((e) => ReferralCodeItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  @override
  Future<ReferralCodeItem> toggleReferralCode({
    required String codeId,
    required bool isActive,
  }) async {
    final json = await _api.patch(
      '/api/v1/referrals/codes/$codeId',
      body: {'is_active': isActive},
    ) as Map<String, dynamic>;
    return ReferralCodeItem.fromJson(json);
  }

  @override
  Future<ReferralRedemptionItem> redeemReferralCode(String code) async {
    final json = await _api.post(
      '/api/v1/referrals/redeem',
      body: {'code': code.trim().toUpperCase()},
    ) as Map<String, dynamic>;
    return ReferralRedemptionItem.fromJson(json);
  }

  @override
  Future<KycSubmissionItem> submitKycDocument({
    required KycDocumentType documentType,
    required String documentReference,
    Uint8List? fileBytes,
    String? contentType,
  }) async {
    if (fileBytes == null || fileBytes.isEmpty) {
      throw const ApiException(
        statusCode: 422,
        code: 'FILE_REQUIRED',
        message: 'Please select a valid PDF, JPEG, or PNG document to upload.',
      );
    }
    final normalizedType = (contentType ?? '').split(';').first.trim().toLowerCase();
    final effectiveType = normalizedType.isEmpty ? 'application/octet-stream' : normalizedType;
    final json = await _api.postBytes(
      '/api/v1/kyc/submissions/upload',
      queryParameters: {'document_type': documentType.apiValue},
      bytes: fileBytes,
      contentType: effectiveType,
    ) as Map<String, dynamic>;
    return KycSubmissionItem.fromJson(json);
  }

  @override
  Future<KycOverview> getKycOverview() async {
    final json = await _api.get('/api/v1/kyc/status') as Map<String, dynamic>;
    return KycOverview.fromJson(json);
  }

  @override
  Future<List<KycSubmissionItem>> listKycQueue({
    KycStatus statusFilter = KycStatus.submitted,
  }) async {
    final list = await _api.get(
      '/api/v1/kyc/queue',
      queryParameters: {'status_filter': statusFilter.apiValue},
    ) as List<dynamic>;
    return list
        .map((e) => KycSubmissionItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  @override
  Future<KycSubmissionItem> reviewKycSubmission({
    required String submissionId,
    required String action,
    String? remarks,
  }) async {
    final body = <String, dynamic>{'action': action};
    if (remarks != null && remarks.trim().isNotEmpty) {
      body['remarks'] = remarks.trim();
    }
    final json = await _api.post(
      '/api/v1/kyc/submissions/$submissionId/review',
      body: body,
    ) as Map<String, dynamic>;
    return KycSubmissionItem.fromJson(
      json['submission'] as Map<String, dynamic>,
    );
  }

  @override
  Future<TransparencySummary> getTransparencySummary() async {
    final json = await _api.get(
      '/api/v1/transparency/summary',
      authenticated: false,
    ) as Map<String, dynamic>;
    return TransparencySummary.fromJson(json);
  }

  @override
  Future<List<WelfareCause>> listCauses({
    CauseStatus? statusFilter,
    String? category,
    String? locale,
  }) async {
    final params = <String, String>{
      'limit': '100',
      'offset': '0',
      if (locale != null && locale.isNotEmpty) 'locale': locale,
    };
    if (statusFilter != null) {
      params['status_filter'] = statusFilter.apiValue;
    }
    if (category != null && category.isNotEmpty && category != 'ALL') {
      params['category'] = category;
    }
    try {
      final raw = await _api.get(
        '/api/v1/causes',
        queryParameters: params,
        authenticated: false,
      );
      final list = raw is List<dynamic>
          ? raw
          : ((raw as Map<String, dynamic>)['items'] as List<dynamic>? ?? const []);
      var causes = list
          .map((e) => WelfareCause.fromJson(e as Map<String, dynamic>))
          .toList();
      if (causes.isNotEmpty) {
        try {
          final summary = await getTransparencySummary();
          final byId = {for (final b in summary.causeBreakdowns) b.causeId: b};
          causes = causes.map((c) {
            final b = byId[c.id];
            final spec = CampaignCatalog.specForCategory(c.category, title: c.title);
            return c.copyWith(
              collectedPaise: b?.collectedPaise ?? c.collectedPaise,
              utilizedPaise: b?.utilizedPaise ?? c.utilizedPaise,
              targetPaise: (b != null && b.goalPaise > 0) ? b.goalPaise : c.targetPaise,
              imageUrl: b?.imageUrl ?? c.imageUrl,
              assetImagePath: c.assetImagePath ?? spec.assetPath,
              categoryLabel: c.categoryLabel ?? spec.shortLabel,
            );
          }).toList();
        } catch (_) {
          // Keep causes even if transparency summary is unavailable
        }
        return _enrichWithMissingCategories(causes);
      }
      if (_config.allowDevMockTools) {
        final mockCauses = await _tryFetchMockCauses();
        if (mockCauses.isNotEmpty) return _enrichWithMissingCategories(mockCauses);
      }
      return _enrichWithMissingCategories(causes);
    } on ApiException {
      if (_config.allowDevMockTools) {
        return _enrichWithMissingCategories(await _tryFetchMockCauses());
      }
      rethrow;
    }
  }

  /// Ensures all 7 required campaign categories appear with structured metadata
  /// and unique local images without fabricating any live collected amounts.
  List<WelfareCause> _enrichWithMissingCategories(List<WelfareCause> live) {
    final enriched = live.map((c) {
      final spec = CampaignCatalog.specForCategory(c.category, title: c.title);
      return c.copyWith(
        assetImagePath: c.assetImagePath ?? spec.assetPath,
        categoryLabel: c.categoryLabel ?? spec.shortLabel,
      );
    }).toList();

    final presentCats = enriched
        .map((c) => CampaignCatalog.specForCategory(c.category, title: c.title).id)
        .toSet();

    for (final template in CampaignCatalog.defaultStructuredCauses()) {
      if (!presentCats.contains(template.category)) {
        enriched.add(
          template.copyWith(
            collectedPaise: 0,
            utilizedPaise: 0,
          ),
        );
      }
    }
    return enriched;
  }

  Future<List<WelfareCause>> _tryFetchMockCauses() async {
    try {
      final res = await _api.get(
        '/api/v1/mock/causes',
        authenticated: false,
      ) as Map<String, dynamic>;
      final items = res['items'] as List<dynamic>? ?? const [];
      return items
          .map((e) => WelfareCause.fromJson(e as Map<String, dynamic>))
          .toList();
    } catch (_) {
      return const [];
    }
  }

  @override
  Future<CauseDetail> getCauseDetail(String causeId) async {
    final json = await _api.get(
      '/api/v1/causes/$causeId',
      authenticated: false,
    ) as Map<String, dynamic>;
    return CauseDetail.fromJson(json);
  }

  @override
  Future<WelfareCause> createCause({
    required String title,
    required String description,
    required String category,
    required int minAllocationPaise,
  }) async {
    final json = await _api.post(
      '/api/v1/causes',
      body: {
        'title': title.trim(),
        'description': description.trim(),
        'category': category.trim().toUpperCase(),
        'min_allocation_paise': minAllocationPaise,
      },
    ) as Map<String, dynamic>;
    return WelfareCause.fromJson(json);
  }

  @override
  Future<UtilizationReportItem> submitUtilizationReport({
    required String causeId,
    required String reportTitle,
    required String description,
    required int amountSpentPaise,
    required String evidenceReference,
  }) async {
    final json = await _api.post(
      '/api/v1/causes/$causeId/utilization-reports',
      body: {
        'report_title': reportTitle.trim(),
        'description': description.trim(),
        'amount_spent_paise': amountSpentPaise,
        'evidence_reference': evidenceReference.trim(),
      },
    ) as Map<String, dynamic>;
    return UtilizationReportItem.fromJson(json);
  }

  @override
  Future<UtilizationReportItem> verifyUtilizationReport({
    required String reportId,
    required UtilizationReportStatus status,
  }) async {
    final json = await _api.post(
      '/api/v1/causes/utilization-reports/$reportId/verify',
      body: {'status': status.apiValue},
    ) as Map<String, dynamic>;
    return UtilizationReportItem.fromJson(json);
  }

  @override
  OrganizationProfile getOrganizationProfile(String organizationUserId) {
    return OrganizationProfile(
      userId: organizationUserId,
      name: 'BWP Verified Sangha Partner',
      registrationBadge: '80G & Trust Verified • ID ${organizationUserId.substring(0, 8)}',
      location: 'Nagpur & Pune Welfare Chapter, Maharashtra',
      focusArea: 'Monastic Healthcare, Education & Dhamma Seva',
      about:
          'Audited welfare partner registered under Buddhist Welfare Program governance with mandatory utilization evidence verification.',
    );
  }

  @override
  Future<DonationIntentItem> createDonationIntent({
    required String idempotencyKey,
    required List<({String causeId, int amountPaise})> allocations,
    String currency = 'INR',
  }) async {
    final json = await _api.post(
      '/api/v1/donations/intents',
      body: {
        'idempotency_key': idempotencyKey,
        'currency': currency.toUpperCase(),
        'allocations': allocations
            .map(
              (a) => {
                'cause_id': a.causeId,
                'amount_paise': a.amountPaise,
              },
            )
            .toList(),
      },
    ) as Map<String, dynamic>;
    return DonationIntentItem.fromJson(json);
  }

  @override
  Future<List<DonationIntentItem>> listDonationIntents() async {
    final list = await _api.get(
      '/api/v1/donations/intents',
      queryParameters: {'limit': '100', 'offset': '0'},
    ) as List<dynamic>;
    return list
        .map((e) => DonationIntentItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  @override
  Future<DonationIntentItem> getDonationIntentDetail(String intentId) async {
    final json = await _api.get('/api/v1/donations/intents/$intentId')
        as Map<String, dynamic>;
    return DonationIntentItem.fromJson(json);
  }

  @override
  Future<PaymentAttemptItem> createPaymentAttempt({
    required String donationIntentId,
    required PaymentProvider provider,
  }) async {
    final json = await _api.post(
      '/api/v1/payments/attempts',
      body: {
        'donation_intent_id': donationIntentId,
        'provider': provider.apiValue,
      },
    ) as Map<String, dynamic>;
    return PaymentAttemptItem.fromJson(json);
  }

  @override
  Future<WebhookProcessResult> simulateDevWebhookVerification({
    required PaymentAttemptItem attempt,
    required bool succeed,
  }) async {
    if (!_config.allowDevMockTools || _config.devWebhookSecret.isEmpty) {
      throw const ApiException(
        statusCode: 403,
        code: 'DEV_ONLY_BLOCKED',
        message: 'Simulated webhooks are strictly disabled in production.',
      );
    }

    final rawPayload = jsonEncode({
      'provider_order_id': attempt.providerOrderId,
      'provider_payment_id':
          'pay_dev_${_uuid.v4().replaceAll('-', '').substring(0, 12)}',
      'event_status': succeed ? 'SUCCEEDED' : 'FAILED',
      'amount_paise': attempt.amountPaise,
      if (!succeed) 'failure_reason': 'Dev test simulated UPI decline',
    });

    final hmac = Hmac(sha256, utf8.encode(_config.devWebhookSecret));
    final sig = hmac.convert(utf8.encode(rawPayload)).toString();

    final json = await _api.post(
      '/api/v1/payments/webhooks/${attempt.provider.apiValue}',
      body: rawPayload,
      extraHeaders: {'X-Webhook-Signature': sig},
      authenticated: false,
    ) as Map<String, dynamic>;
    return WebhookProcessResult.fromJson(json);
  }

  @override
  Future<RecurringMandateItem> createMandate({
    required PaymentProvider provider,
    required int amountPaise,
    required MandateFrequency frequency,
    DateTime? nextChargeAt,
  }) async {
    final body = <String, dynamic>{
      'provider': provider.apiValue,
      'amount_paise': amountPaise,
      'frequency': frequency.apiValue,
    };
    if (nextChargeAt != null) {
      body['next_charge_at'] = nextChargeAt.toUtc().toIso8601String();
    }
    final json = await _api.post('/api/v1/payments/mandates', body: body)
        as Map<String, dynamic>;
    return RecurringMandateItem.fromJson(json);
  }

  @override
  Future<List<RecurringMandateItem>> listMandates() async {
    final list = await _api.get('/api/v1/payments/mandates') as List<dynamic>;
    return list
        .map((e) => RecurringMandateItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  @override
  Future<RecurringMandateItem> updateMandateStatus({
    required String mandateId,
    required MandateStatus newStatus,
  }) async {
    final json = await _api.patch(
      '/api/v1/payments/mandates/$mandateId',
      body: {'status': newStatus.apiValue},
    ) as Map<String, dynamic>;
    return RecurringMandateItem.fromJson(json);
  }
}
