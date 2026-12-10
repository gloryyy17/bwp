import 'package:dio/dio.dart';
import 'package:uuid/uuid.dart';

import '../config/app_config.dart';
import '../models/domain_models.dart';
import '../storage/secure_token_storage.dart';
import 'api_exception.dart';

/// Backend API contract interface for BWP FastAPI services.
abstract class BwpApiClient {
  Future<HealthStatus> getHealth();
  Future<MockModeStatus> getMockStatus();
  Future<List<CauseItem>> getCauses({bool useMockContract = false});
  Future<CauseItem> getCauseDetail(String causeId);
  Future<List<UtilizationReportItem>> getCauseUtilizationReports(
    String causeId,
  );
  Future<KycStatusPayload> getKycStatus({bool useMockContract = false});
  Future<DonationPreviewResponse> previewMockDonation({
    required String causeId,
    required int amountPaise,
    String currency = 'INR',
  });

  // Donations & Payment Verification (M8)
  Future<DonationIntentRecord> createDonationIntent({
    required String causeId,
    required int amountPaise,
    required String idempotencyKey,
    String currency = 'INR',
    PaymentProvider provider = PaymentProvider.razorpay,
  });

  Future<DonationIntentRecord> verifyDonationPayment({
    required String donationIntentId,
    String? providerPaymentId,
    String? providerSignature,
  });

  Future<List<DonationIntentRecord>> getMyDonations();

  // Public Transparency (M6)
  Future<TransparencySummary> getTransparencySummary();
  Future<List<UtilizationReportItem>> getPublishedUtilizationReports();

  // ₹1 a Day & Recurring Mandates (M9)
  Future<DailyRupeeStats> getDailyRupeeStats();
  Future<List<RecurringMandateRecord>> getMyMandates();
  Future<RecurringMandateRecord> createRecurringMandate({
    required int amountPaise,
    required MandateFrequency frequency,
    PaymentProvider provider = PaymentProvider.razorpay,
  });
  Future<RecurringMandateRecord> updateMandateStatus({
    required String mandateId,
    required MandateStatus status,
  });

  // Auth, OTP, Referral & KYC (Person A / Person B APIs)
  Future<AuthSession> register({
    required String fullName,
    required String email,
    required String password,
    String? phone,
    String? referralCode,
  });

  Future<AuthSession> login({
    required String email,
    required String password,
  });

  Future<OtpChallengeResponse> requestOtp({
    required String destination,
    required OtpPurpose purpose,
  });

  Future<AuthSession> verifyOtp({
    required String destination,
    required String otpCode,
    required OtpPurpose purpose,
  });

  Future<UserProfile> getCurrentUser();

  Future<ReferralRedemptionResult> redeemReferralCode(String code);

  Future<KycSubmissionRecord> submitKyc({
    required KycDocumentType documentType,
    required String documentReference,
  });

  Future<List<KycSubmissionRecord>> getMyKycSubmissions();

  Future<void> logout({String? refreshToken});
}

/// Dio-backed implementation integrating with `bwp-pratham` FastAPI endpoints.
class DioBwpApiClient implements BwpApiClient {
  DioBwpApiClient({
    required AppConfig config,
    required TokenStorage tokenStorage,
    Dio? dio,
  })  : _tokenStorage = tokenStorage,
        _dio = dio ??
            Dio(
              BaseOptions(
                baseUrl: config.apiBaseUrl,
                connectTimeout: Duration(seconds: config.requestTimeoutSeconds),
                receiveTimeout: Duration(seconds: config.requestTimeoutSeconds),
                headers: const {
                  'Accept': 'application/json',
                  'Content-Type': 'application/json',
                },
              ),
            ) {
    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          options.headers['X-Request-ID'] = const Uuid().v4();
          final token = await _tokenStorage.readAccessToken();
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
      ),
    );
  }

  final Dio _dio;
  final TokenStorage _tokenStorage;

  @override
  Future<HealthStatus> getHealth() async {
    try {
      final response = await _dio.get<Map<String, dynamic>>('/health');
      return HealthStatus.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Health check failed');
    }
  }

  @override
  Future<MockModeStatus> getMockStatus() async {
    try {
      final response =
          await _dio.get<Map<String, dynamic>>('/api/v1/mock/status');
      return MockModeStatus.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to read mock contract status');
    }
  }

  @override
  Future<List<CauseItem>> getCauses({bool useMockContract = false}) async {
    final path = useMockContract ? '/api/v1/mock/causes' : '/api/v1/causes';
    try {
      final response = await _dio.get<Map<String, dynamic>>(path);
      final data = response.data ?? const {};
      final rawItems = data['items'] as List<dynamic>? ?? const [];
      final isMock = data['mock'] as bool? ?? useMockContract;
      return rawItems
          .whereType<Map<String, dynamic>>()
          .map((item) => CauseItem.fromJson(item, isMockContract: isMock))
          .toList();
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to load causes');
    }
  }

  @override
  Future<CauseItem> getCauseDetail(String causeId) async {
    try {
      final response =
          await _dio.get<Map<String, dynamic>>('/api/v1/causes/$causeId');
      return CauseItem.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to load cause details');
    }
  }

  @override
  Future<List<UtilizationReportItem>> getCauseUtilizationReports(
    String causeId,
  ) async {
    try {
      final response = await _dio.get<Map<String, dynamic>>(
        '/api/v1/causes/$causeId/utilization-reports',
      );
      final rawItems = response.data?['items'] as List<dynamic>? ?? const [];
      return rawItems
          .whereType<Map<String, dynamic>>()
          .map(UtilizationReportItem.fromJson)
          .toList();
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to load utilization reports');
    }
  }

  @override
  Future<KycStatusPayload> getKycStatus({bool useMockContract = false}) async {
    final path =
        useMockContract ? '/api/v1/mock/kyc/status' : '/api/v1/kyc/status';
    try {
      final response = await _dio.get<Map<String, dynamic>>(path);
      return KycStatusPayload.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to load KYC status');
    }
  }

  @override
  Future<DonationPreviewResponse> previewMockDonation({
    required String causeId,
    required int amountPaise,
    String currency = 'INR',
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/mock/donations/preview',
        data: {
          'cause_id': causeId,
          'amount_paise': amountPaise,
          'currency': currency,
        },
      );
      return DonationPreviewResponse.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to validate donation preview');
    }
  }

  @override
  Future<DonationIntentRecord> createDonationIntent({
    required String causeId,
    required int amountPaise,
    required String idempotencyKey,
    String currency = 'INR',
    PaymentProvider provider = PaymentProvider.razorpay,
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/donations/intents',
        data: {
          'idempotency_key': idempotencyKey,
          'amount_paise': amountPaise,
          'currency': currency,
          'provider': provider.apiValue,
          'allocations': [
            {
              'cause_id': causeId,
              'amount_paise': amountPaise,
            },
          ],
        },
      );
      return DonationIntentRecord.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to create donation intent');
    }
  }

  @override
  Future<DonationIntentRecord> verifyDonationPayment({
    required String donationIntentId,
    String? providerPaymentId,
    String? providerSignature,
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/donations/intents/$donationIntentId/verify',
        data: {
          if (providerPaymentId != null && providerPaymentId.isNotEmpty)
            'provider_payment_id': providerPaymentId,
          if (providerSignature != null && providerSignature.isNotEmpty)
            'provider_signature': providerSignature,
        },
      );
      return DonationIntentRecord.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to verify payment status');
    }
  }

  @override
  Future<List<DonationIntentRecord>> getMyDonations() async {
    try {
      final response =
          await _dio.get<Map<String, dynamic>>('/api/v1/donations/my');
      final rawItems = response.data?['items'] as List<dynamic>? ?? const [];
      return rawItems
          .whereType<Map<String, dynamic>>()
          .map(DonationIntentRecord.fromJson)
          .toList();
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to load donation history');
    }
  }

  @override
  Future<TransparencySummary> getTransparencySummary() async {
    try {
      final response =
          await _dio.get<Map<String, dynamic>>('/api/v1/transparency/summary');
      return TransparencySummary.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to load transparency summary');
    }
  }

  @override
  Future<List<UtilizationReportItem>> getPublishedUtilizationReports() async {
    try {
      final response = await _dio.get<Map<String, dynamic>>(
        '/api/v1/transparency/utilization-reports',
      );
      final rawItems = response.data?['items'] as List<dynamic>? ?? const [];
      return rawItems
          .whereType<Map<String, dynamic>>()
          .map(UtilizationReportItem.fromJson)
          .toList();
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to load utilization reports');
    }
  }

  @override
  Future<DailyRupeeStats> getDailyRupeeStats() async {
    try {
      final response = await _dio.get<Map<String, dynamic>>(
        '/api/v1/mandates/daily-rupee/stats',
      );
      return DailyRupeeStats.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to load ₹1 a Day collective stats');
    }
  }

  @override
  Future<List<RecurringMandateRecord>> getMyMandates() async {
    try {
      final response =
          await _dio.get<Map<String, dynamic>>('/api/v1/mandates/my');
      final rawItems = response.data?['items'] as List<dynamic>? ?? const [];
      return rawItems
          .whereType<Map<String, dynamic>>()
          .map(RecurringMandateRecord.fromJson)
          .toList();
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to load recurring mandates');
    }
  }

  @override
  Future<RecurringMandateRecord> createRecurringMandate({
    required int amountPaise,
    required MandateFrequency frequency,
    PaymentProvider provider = PaymentProvider.razorpay,
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/mandates',
        data: {
          'amount_paise': amountPaise,
          'frequency': frequency.apiValue,
          'provider': provider.apiValue,
        },
      );
      return RecurringMandateRecord.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to set up recurring mandate');
    }
  }

  @override
  Future<RecurringMandateRecord> updateMandateStatus({
    required String mandateId,
    required MandateStatus status,
  }) async {
    try {
      final response = await _dio.patch<Map<String, dynamic>>(
        '/api/v1/mandates/$mandateId',
        data: {'status': status.apiValue},
      );
      return RecurringMandateRecord.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to update mandate status');
    }
  }

  @override
  Future<AuthSession> register({
    required String fullName,
    required String email,
    required String password,
    String? phone,
    String? referralCode,
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/auth/register',
        data: {
          'full_name': fullName,
          'email': email,
          'password': password,
          if (phone != null && phone.isNotEmpty) 'phone': phone,
          if (referralCode != null && referralCode.isNotEmpty)
            'referral_code': referralCode,
        },
      );
      return AuthSession.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Registration failed');
    }
  }

  @override
  Future<AuthSession> login({
    required String email,
    required String password,
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/auth/login',
        data: {
          'email': email,
          'password': password,
        },
      );
      return AuthSession.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Sign in failed');
    }
  }

  @override
  Future<OtpChallengeResponse> requestOtp({
    required String destination,
    required OtpPurpose purpose,
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/auth/otp/request',
        data: {
          'destination': destination,
          'purpose': purpose.apiValue,
        },
      );
      return OtpChallengeResponse.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to send OTP');
    }
  }

  @override
  Future<AuthSession> verifyOtp({
    required String destination,
    required String otpCode,
    required OtpPurpose purpose,
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/auth/otp/verify',
        data: {
          'destination': destination,
          'otp_code': otpCode,
          'purpose': purpose.apiValue,
        },
      );
      return AuthSession.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'OTP verification failed');
    }
  }

  @override
  Future<UserProfile> getCurrentUser() async {
    try {
      final response = await _dio.get<Map<String, dynamic>>('/api/v1/users/me');
      return UserProfile.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to load donor profile');
    }
  }

  @override
  Future<ReferralRedemptionResult> redeemReferralCode(String code) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/referrals/redeem',
        data: {'code': code},
      );
      return ReferralRedemptionResult.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to redeem referral code');
    }
  }

  @override
  Future<KycSubmissionRecord> submitKyc({
    required KycDocumentType documentType,
    required String documentReference,
  }) async {
    try {
      final response = await _dio.post<Map<String, dynamic>>(
        '/api/v1/kyc/submissions',
        data: {
          'document_type': documentType.apiValue,
          'document_reference': documentReference,
        },
      );
      return KycSubmissionRecord.fromJson(response.data ?? const {});
    } on DioException catch (e) {
      throw _mapDioError(e, 'KYC submission failed');
    }
  }

  @override
  Future<List<KycSubmissionRecord>> getMyKycSubmissions() async {
    try {
      final response =
          await _dio.get<Map<String, dynamic>>('/api/v1/kyc/submissions');
      final rawItems = response.data?['items'] as List<dynamic>? ?? const [];
      return rawItems
          .whereType<Map<String, dynamic>>()
          .map(KycSubmissionRecord.fromJson)
          .toList();
    } on DioException catch (e) {
      throw _mapDioError(e, 'Unable to load KYC submissions');
    }
  }

  @override
  Future<void> logout({String? refreshToken}) async {
    try {
      await _dio.post<void>(
        '/api/v1/auth/logout',
        data: {
          if (refreshToken != null && refreshToken.isNotEmpty)
            'refresh_token': refreshToken,
        },
      );
    } on DioException {
      // Local token clearance still proceeds even if remote revocation fails.
    }
  }

  ApiException _mapDioError(DioException error, String fallbackMessage) {
    final response = error.response;
    if (response != null) {
      return ApiException.fromResponseBody(
        statusCode: response.statusCode,
        data: response.data,
        fallbackMessage: fallbackMessage,
      );
    }
    return ApiException(
      code: 'NETWORK_ERROR',
      message: error.message ?? fallbackMessage,
    );
  }
}
