/// Enums and contract models mirrored directly from `bwp-pratham/app/models/*`
/// and `bwp-pratham/docs/openapi.json`.

enum CauseStatus {
  active('ACTIVE'),
  paused('PAUSED'),
  closed('CLOSED');

  const CauseStatus(this.apiValue);
  final String apiValue;

  static CauseStatus fromApi(String? value) {
    return CauseStatus.values.firstWhere(
      (s) => s.apiValue == value,
      orElse: () => CauseStatus.active,
    );
  }
}

enum KycStatus {
  pending('PENDING'),
  submitted('SUBMITTED'),
  approved('APPROVED'),
  rejected('REJECTED'),
  correctionRequired('CORRECTION_REQUIRED');

  const KycStatus(this.apiValue);
  final String apiValue;

  static KycStatus fromApi(String? value) {
    return KycStatus.values.firstWhere(
      (s) => s.apiValue == value,
      orElse: () => KycStatus.pending,
    );
  }
}

enum KycDocumentType {
  pan('PAN', 'PAN Card'),
  aadhaarMasked('AADHAAR_MASKED', 'Masked Aadhaar'),
  passport('PASSPORT', 'Passport'),
  voterId('VOTER_ID', 'Voter ID'),
  drivingLicense('DRIVING_LICENSE', 'Driving License'),
  trustRegistration('TRUST_REGISTRATION', 'Trust Registration'),
  other('OTHER', 'Other Document');

  const KycDocumentType(this.apiValue, this.displayLabel);
  final String apiValue;
  final String displayLabel;

  static KycDocumentType fromApi(String? value) {
    return KycDocumentType.values.firstWhere(
      (d) => d.apiValue == value,
      orElse: () => KycDocumentType.other,
    );
  }
}

enum OtpPurpose {
  emailVerification('EMAIL_VERIFICATION'),
  phoneVerification('PHONE_VERIFICATION'),
  passwordReset('PASSWORD_RESET'),
  loginMfa('LOGIN_MFA'),
  donationConfirmation('DONATION_CONFIRMATION');

  const OtpPurpose(this.apiValue);
  final String apiValue;
}

enum AccountStatus {
  active('ACTIVE'),
  suspended('SUSPENDED');

  const AccountStatus(this.apiValue);
  final String apiValue;

  static AccountStatus fromApi(String? value) {
    return AccountStatus.values.firstWhere(
      (s) => s.apiValue == value,
      orElse: () => AccountStatus.active,
    );
  }
}

enum DonationIntentStatus {
  created('CREATED'),
  pendingPayment('PENDING_PAYMENT'),
  paid('PAID'),
  failed('FAILED'),
  cancelled('CANCELLED'),
  refunded('REFUNDED');

  const DonationIntentStatus(this.apiValue);
  final String apiValue;

  static DonationIntentStatus fromApi(String? value) {
    return DonationIntentStatus.values.firstWhere(
      (s) => s.apiValue == value,
      orElse: () => DonationIntentStatus.created,
    );
  }
}

enum PaymentProvider {
  razorpay('RAZORPAY'),
  stripe('STRIPE'),
  cashfree('CASHFREE'),
  payu('PAYU'),
  mock('MOCK');

  const PaymentProvider(this.apiValue);
  final String apiValue;
}

enum PaymentAttemptStatus {
  initiated('INITIATED'),
  pending('PENDING'),
  succeeded('SUCCEEDED'),
  failed('FAILED'),
  expired('EXPIRED'),
  refunded('REFUNDED');

  const PaymentAttemptStatus(this.apiValue);
  final String apiValue;

  static PaymentAttemptStatus fromApi(String? value) {
    return PaymentAttemptStatus.values.firstWhere(
      (s) => s.apiValue == value,
      orElse: () => PaymentAttemptStatus.initiated,
    );
  }
}

enum MandateFrequency {
  weekly('WEEKLY', 700),
  monthly('MONTHLY', 3000),
  quarterly('QUARTERLY', 9000),
  yearly('YEARLY', 36500);

  const MandateFrequency(this.apiValue, this.dailyRupeeAmountPaise);
  final String apiValue;
  final int dailyRupeeAmountPaise;

  static MandateFrequency fromApi(String? value) {
    return MandateFrequency.values.firstWhere(
      (f) => f.apiValue == value,
      orElse: () => MandateFrequency.monthly,
    );
  }
}

enum MandateStatus {
  created('CREATED'),
  active('ACTIVE'),
  paused('PAUSED'),
  cancelled('CANCELLED'),
  expired('EXPIRED');

  const MandateStatus(this.apiValue);
  final String apiValue;

  static MandateStatus fromApi(String? value) {
    return MandateStatus.values.firstWhere(
      (s) => s.apiValue == value,
      orElse: () => MandateStatus.created,
    );
  }
}

enum UtilizationReportStatus {
  submitted('SUBMITTED'),
  verified('VERIFIED'),
  rejected('REJECTED');

  const UtilizationReportStatus(this.apiValue);
  final String apiValue;
}

class HealthStatus {
  const HealthStatus({
    required this.status,
    required this.database,
  });

  factory HealthStatus.fromJson(Map<String, dynamic> json) {
    return HealthStatus(
      status: json['status'] as String? ?? 'unknown',
      database: json['database'] as String? ?? 'unknown',
    );
  }

  final String status;
  final String database;

  bool get isHealthy => status == 'ok';
}

class MockModeStatus {
  const MockModeStatus({
    required this.mock,
    required this.environment,
    required this.notice,
    required this.mockedEndpoints,
    required this.databaseRequiredEndpoints,
  });

  factory MockModeStatus.fromJson(Map<String, dynamic> json) {
    return MockModeStatus(
      mock: json['mock'] as bool? ?? false,
      environment: json['environment'] as String? ?? 'development',
      notice: json['notice'] as String? ?? '',
      mockedEndpoints: List<String>.from(
        json['mocked_endpoints'] as List<dynamic>? ?? const [],
      ),
      databaseRequiredEndpoints: List<String>.from(
        json['database_required_endpoints'] as List<dynamic>? ?? const [],
      ),
    );
  }

  final bool mock;
  final String environment;
  final String notice;
  final List<String> mockedEndpoints;
  final List<String> databaseRequiredEndpoints;
}

class CauseItem {
  const CauseItem({
    required this.id,
    required this.title,
    required this.description,
    required this.category,
    required this.status,
    required this.minAllocationPaise,
    this.organizationName,
    this.collectedPaise,
    this.targetPaise,
    this.donorCount,
    this.isMockContract = false,
  });

  factory CauseItem.fromJson(
    Map<String, dynamic> json, {
    bool isMockContract = false,
  }) {
    return CauseItem(
      id: json['id'] as String,
      title: json['title'] as String,
      description: json['description'] as String,
      category: json['category'] as String,
      status: CauseStatus.fromApi(json['status'] as String?),
      minAllocationPaise: (json['min_allocation_paise'] as num).toInt(),
      organizationName: json['organization_name'] as String?,
      collectedPaise: (json['collected_paise'] as num?)?.toInt(),
      targetPaise: (json['target_paise'] as num?)?.toInt(),
      donorCount: (json['donor_count'] as num?)?.toInt(),
      isMockContract: isMockContract,
    );
  }

  final String id;
  final String title;
  final String description;
  final String category;
  final CauseStatus status;
  final int minAllocationPaise;
  final String? organizationName;
  final int? collectedPaise;
  final int? targetPaise;
  final int? donorCount;
  final bool isMockContract;

  bool get hasServerProgress =>
      collectedPaise != null && targetPaise != null && targetPaise! > 0;

  double? get progressRatio {
    if (!hasServerProgress) return null;
    final ratio = collectedPaise! / targetPaise!;
    return ratio.clamp(0.0, 1.0);
  }
}

class UtilizationReportItem {
  const UtilizationReportItem({
    required this.id,
    required this.causeId,
    required this.reportTitle,
    required this.description,
    required this.amountSpentPaise,
    required this.evidenceReference,
    required this.submittedAt,
    this.verifiedAt,
    required this.status,
  });

  factory UtilizationReportItem.fromJson(Map<String, dynamic> json) {
    return UtilizationReportItem(
      id: json['id'] as String? ?? '',
      causeId: json['cause_id'] as String? ?? '',
      reportTitle: json['report_title'] as String? ?? '',
      description: json['description'] as String? ?? '',
      amountSpentPaise: (json['amount_spent_paise'] as num?)?.toInt() ?? 0,
      evidenceReference: json['evidence_reference'] as String? ?? '',
      submittedAt: DateTime.tryParse(json['submitted_at'] as String? ?? '') ??
          DateTime.fromMillisecondsSinceEpoch(0),
      verifiedAt: json['verified_at'] != null
          ? DateTime.tryParse(json['verified_at'] as String)
          : null,
      status: UtilizationReportStatus.values.firstWhere(
        (s) => s.apiValue == json['status'],
        orElse: () => UtilizationReportStatus.submitted,
      ),
    );
  }

  final String id;
  final String causeId;
  final String reportTitle;
  final String description;
  final int amountSpentPaise;
  final String evidenceReference;
  final DateTime submittedAt;
  final DateTime? verifiedAt;
  final UtilizationReportStatus status;
}

class DonationIntentRecord {
  const DonationIntentRecord({
    required this.id,
    required this.idempotencyKey,
    required this.amountPaise,
    required this.currency,
    required this.status,
    required this.causeId,
    this.causeTitle,
    required this.createdAt,
    this.upiUri,
    this.providerOrderId,
    this.providerPaymentId,
    this.verificationReference,
    this.ledgerReference,
    this.verifiedAt,
  });

  factory DonationIntentRecord.fromJson(Map<String, dynamic> json) {
    return DonationIntentRecord(
      id: json['id'] as String? ?? '',
      idempotencyKey: json['idempotency_key'] as String? ?? '',
      amountPaise: (json['amount_paise'] as num?)?.toInt() ?? 0,
      currency: json['currency'] as String? ?? 'INR',
      status: DonationIntentStatus.fromApi(json['status'] as String?),
      causeId: json['cause_id'] as String? ?? '',
      causeTitle: json['cause_title'] as String?,
      createdAt: DateTime.tryParse(json['created_at'] as String? ?? '') ??
          DateTime.fromMillisecondsSinceEpoch(0),
      upiUri: json['upi_uri'] as String?,
      providerOrderId: json['provider_order_id'] as String?,
      providerPaymentId: json['provider_payment_id'] as String?,
      verificationReference: json['verification_reference'] as String?,
      ledgerReference: json['ledger_reference'] as String?,
      verifiedAt: json['verified_at'] != null
          ? DateTime.tryParse(json['verified_at'] as String)
          : null,
    );
  }

  final String id;
  final String idempotencyKey;
  final int amountPaise;
  final String currency;
  final DonationIntentStatus status;
  final String causeId;
  final String? causeTitle;
  final DateTime createdAt;
  final String? upiUri;
  final String? providerOrderId;
  final String? providerPaymentId;
  final String? verificationReference;
  final String? ledgerReference;
  final DateTime? verifiedAt;

  bool get isVerifiedPaid =>
      status == DonationIntentStatus.paid && verificationReference != null;
}

class MonthlyGivingPoint {
  const MonthlyGivingPoint({
    required this.monthLabel,
    required this.totalPaise,
  });

  final String monthLabel;
  final int totalPaise;
}

class TransparencySummary {
  const TransparencySummary({
    required this.collectedPaise,
    required this.utilizedPaise,
    required this.remainingPaise,
    this.verifiedReportCount = 0,
    this.lastUpdatedAt,
  });

  factory TransparencySummary.fromJson(Map<String, dynamic> json) {
    return TransparencySummary(
      collectedPaise: (json['collected_paise'] as num?)?.toInt() ?? 0,
      utilizedPaise: (json['utilized_paise'] as num?)?.toInt() ?? 0,
      remainingPaise: (json['remaining_paise'] as num?)?.toInt() ?? 0,
      verifiedReportCount:
          (json['verified_report_count'] as num?)?.toInt() ?? 0,
      lastUpdatedAt: json['last_updated_at'] != null
          ? DateTime.tryParse(json['last_updated_at'] as String)
          : null,
    );
  }

  final int collectedPaise;
  final int utilizedPaise;
  final int remainingPaise;
  final int verifiedReportCount;
  final DateTime? lastUpdatedAt;
}

class DailyRupeeStats {
  const DailyRupeeStats({
    required this.activeMembersCount,
    required this.dailyPoolPaise,
    required this.monthlyProjectedPaise,
  });

  factory DailyRupeeStats.fromJson(Map<String, dynamic> json) {
    return DailyRupeeStats(
      activeMembersCount:
          (json['active_members_count'] as num?)?.toInt() ?? 0,
      dailyPoolPaise: (json['daily_pool_paise'] as num?)?.toInt() ?? 0,
      monthlyProjectedPaise:
          (json['monthly_projected_paise'] as num?)?.toInt() ?? 0,
    );
  }

  final int activeMembersCount;
  final int dailyPoolPaise;
  final int monthlyProjectedPaise;
}

class RecurringMandateRecord {
  const RecurringMandateRecord({
    required this.id,
    required this.provider,
    required this.providerMandateId,
    required this.amountPaise,
    required this.frequency,
    required this.status,
    this.nextChargeAt,
    required this.createdAt,
  });

  factory RecurringMandateRecord.fromJson(Map<String, dynamic> json) {
    return RecurringMandateRecord(
      id: json['id'] as String? ?? '',
      provider: json['provider'] as String? ?? 'RAZORPAY',
      providerMandateId: json['provider_mandate_id'] as String? ?? '',
      amountPaise: (json['amount_paise'] as num?)?.toInt() ?? 0,
      frequency: MandateFrequency.fromApi(json['frequency'] as String?),
      status: MandateStatus.fromApi(json['status'] as String?),
      nextChargeAt: json['next_charge_at'] != null
          ? DateTime.tryParse(json['next_charge_at'] as String)
          : null,
      createdAt: DateTime.tryParse(json['created_at'] as String? ?? '') ??
          DateTime.fromMillisecondsSinceEpoch(0),
    );
  }

  final String id;
  final String provider;
  final String providerMandateId;
  final int amountPaise;
  final MandateFrequency frequency;
  final MandateStatus status;
  final DateTime? nextChargeAt;
  final DateTime createdAt;
}

class KycStatusPayload {
  const KycStatusPayload({
    required this.kycStatus,
    required this.canDonate,
    this.isMock = false,
    this.notice,
  });

  factory KycStatusPayload.fromJson(Map<String, dynamic> json) {
    return KycStatusPayload(
      kycStatus: KycStatus.fromApi(json['kyc_status'] as String?),
      canDonate: json['can_donate'] as bool? ?? false,
      isMock: json['mock'] as bool? ?? false,
      notice: json['notice'] as String?,
    );
  }

  final KycStatus kycStatus;
  final bool canDonate;
  final bool isMock;
  final String? notice;
}

class DonationPreviewResponse {
  const DonationPreviewResponse({
    required this.mock,
    required this.notice,
    required this.causeId,
    required this.amountPaise,
    required this.currency,
    required this.simulatedProvider,
    required this.createsVerifiedPayment,
    required this.createsLedgerEntry,
  });

  factory DonationPreviewResponse.fromJson(Map<String, dynamic> json) {
    return DonationPreviewResponse(
      mock: json['mock'] as bool? ?? true,
      notice: json['notice'] as String? ?? '',
      causeId: json['cause_id'] as String,
      amountPaise: (json['amount_paise'] as num).toInt(),
      currency: json['currency'] as String? ?? 'INR',
      simulatedProvider: json['simulated_provider'] as String? ?? 'MOCK',
      createsVerifiedPayment: json['creates_verified_payment'] as bool? ?? false,
      createsLedgerEntry: json['creates_ledger_entry'] as bool? ?? false,
    );
  }

  final bool mock;
  final String notice;
  final String causeId;
  final int amountPaise;
  final String currency;
  final String simulatedProvider;
  final bool createsVerifiedPayment;
  final bool createsLedgerEntry;
}

class UserProfile {
  const UserProfile({
    required this.id,
    required this.fullName,
    required this.email,
    this.phone,
    required this.kycStatus,
    required this.accountStatus,
    this.referralCode,
  });

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    return UserProfile(
      id: json['id'] as String? ?? '',
      fullName: json['full_name'] as String? ?? '',
      email: json['email'] as String? ?? '',
      phone: json['phone'] as String?,
      kycStatus: KycStatus.fromApi(json['kyc_status'] as String?),
      accountStatus: AccountStatus.fromApi(json['account_status'] as String?),
      referralCode: json['referral_code'] as String?,
    );
  }

  final String id;
  final String fullName;
  final String email;
  final String? phone;
  final KycStatus kycStatus;
  final AccountStatus accountStatus;
  final String? referralCode;
}

class AuthSession {
  const AuthSession({
    required this.accessToken,
    required this.refreshToken,
    required this.user,
    this.requiresOtp = false,
    this.otpDestination,
    this.otpPurpose,
  });

  factory AuthSession.fromJson(Map<String, dynamic> json) {
    final userMap = json['user'] as Map<String, dynamic>? ?? const {};
    return AuthSession(
      accessToken: json['access_token'] as String? ?? '',
      refreshToken: json['refresh_token'] as String? ?? '',
      user: UserProfile.fromJson(userMap),
      requiresOtp: json['requires_otp'] as bool? ?? false,
      otpDestination: json['otp_destination'] as String?,
      otpPurpose: json['otp_purpose'] as String?,
    );
  }

  final String accessToken;
  final String refreshToken;
  final UserProfile user;
  final bool requiresOtp;
  final String? otpDestination;
  final String? otpPurpose;
}

class OtpChallengeResponse {
  const OtpChallengeResponse({
    required this.destination,
    required this.purpose,
    required this.expiresInSeconds,
    this.message,
  });

  factory OtpChallengeResponse.fromJson(Map<String, dynamic> json) {
    return OtpChallengeResponse(
      destination: json['destination'] as String? ?? '',
      purpose: json['purpose'] as String? ?? '',
      expiresInSeconds: (json['expires_in_seconds'] as num?)?.toInt() ?? 300,
      message: json['message'] as String?,
    );
  }

  final String destination;
  final String purpose;
  final int expiresInSeconds;
  final String? message;
}

class KycSubmissionRecord {
  const KycSubmissionRecord({
    required this.id,
    required this.documentType,
    required this.documentReference,
    required this.status,
    required this.submittedAt,
    this.reviewedAt,
    this.reviewerRemarks,
  });

  factory KycSubmissionRecord.fromJson(Map<String, dynamic> json) {
    return KycSubmissionRecord(
      id: json['id'] as String? ?? '',
      documentType: KycDocumentType.fromApi(json['document_type'] as String?),
      documentReference: json['document_reference'] as String? ?? '',
      status: KycStatus.fromApi(json['status'] as String?),
      submittedAt: DateTime.tryParse(json['submitted_at'] as String? ?? '') ??
          DateTime.fromMillisecondsSinceEpoch(0),
      reviewedAt: json['reviewed_at'] != null
          ? DateTime.tryParse(json['reviewed_at'] as String)
          : null,
      reviewerRemarks: json['remarks'] as String?,
    );
  }

  final String id;
  final KycDocumentType documentType;
  final String documentReference;
  final KycStatus status;
  final DateTime submittedAt;
  final DateTime? reviewedAt;
  final String? reviewerRemarks;
}

class ReferralRedemptionResult {
  const ReferralRedemptionResult({
    required this.code,
    required this.redeemed,
    this.message,
  });

  factory ReferralRedemptionResult.fromJson(Map<String, dynamic> json) {
    return ReferralRedemptionResult(
      code: json['code'] as String? ?? '',
      redeemed: json['redeemed'] as bool? ?? true,
      message: json['message'] as String?,
    );
  }

  final String code;
  final bool redeemed;
  final String? message;
}
