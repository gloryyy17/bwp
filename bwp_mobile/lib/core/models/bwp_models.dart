// Strongly-typed domain models aligned 1:1 with `bwp-pratham` FastAPI schemas.

enum KycStatus {
  pending('PENDING'),
  submitted('SUBMITTED'),
  approved('APPROVED'),
  rejected('REJECTED'),
  correctionRequired('CORRECTION_REQUIRED');

  const KycStatus(this.apiValue);
  final String apiValue;

  static KycStatus fromApi(String? raw) {
    return KycStatus.values.firstWhere(
      (e) => e.apiValue == raw?.toUpperCase(),
      orElse: () => KycStatus.pending,
    );
  }
}

enum AccountStatus {
  active('ACTIVE'),
  suspended('SUSPENDED');

  const AccountStatus(this.apiValue);
  final String apiValue;

  static AccountStatus fromApi(String? raw) {
    return AccountStatus.values.firstWhere(
      (e) => e.apiValue == raw?.toUpperCase(),
      orElse: () => AccountStatus.active,
    );
  }
}

enum OtpPurpose {
  emailVerification('EMAIL_VERIFICATION', 'Email Verification'),
  phoneVerification('PHONE_VERIFICATION', 'Phone Verification'),
  passwordReset('PASSWORD_RESET', 'Password Reset'),
  loginMfa('LOGIN_MFA', 'Login Verification'),
  donationConfirmation('DONATION_CONFIRMATION', 'Donation Confirmation');

  const OtpPurpose(this.apiValue, this.label);
  final String apiValue;
  final String label;
}

enum KycDocumentType {
  pan('PAN', 'PAN Card'),
  aadhaarMasked('AADHAAR_MASKED', 'Masked Aadhaar'),
  passport('PASSPORT', 'Passport'),
  voterId('VOTER_ID', 'Voter ID'),
  drivingLicense('DRIVING_LICENSE', 'Driving License'),
  trustRegistration('TRUST_REGISTRATION', 'Trust / Vihara Registration'),
  other('OTHER', 'Other Govt ID');

  const KycDocumentType(this.apiValue, this.label);
  final String apiValue;
  final String label;

  static KycDocumentType fromApi(String? raw) {
    return KycDocumentType.values.firstWhere(
      (e) => e.apiValue == raw?.toUpperCase(),
      orElse: () => KycDocumentType.other,
    );
  }
}

enum CauseStatus {
  active('ACTIVE'),
  paused('PAUSED'),
  closed('CLOSED');

  const CauseStatus(this.apiValue);
  final String apiValue;

  static CauseStatus fromApi(String? raw) {
    return CauseStatus.values.firstWhere(
      (e) => e.apiValue == raw?.toUpperCase(),
      orElse: () => CauseStatus.active,
    );
  }
}

enum UtilizationReportStatus {
  submitted('SUBMITTED'),
  verified('VERIFIED'),
  rejected('REJECTED');

  const UtilizationReportStatus(this.apiValue);
  final String apiValue;

  static UtilizationReportStatus fromApi(String? raw) {
    return UtilizationReportStatus.values.firstWhere(
      (e) => e.apiValue == raw?.toUpperCase(),
      orElse: () => UtilizationReportStatus.submitted,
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

  static DonationIntentStatus fromApi(String? raw) {
    return DonationIntentStatus.values.firstWhere(
      (e) => e.apiValue == raw?.toUpperCase(),
      orElse: () => DonationIntentStatus.created,
    );
  }
}

enum PaymentProvider {
  razorpay('RAZORPAY', 'Razorpay UPI'),
  cashfree('CASHFREE', 'Cashfree UPI'),
  payu('PAYU', 'PayU UPI'),
  stripe('STRIPE', 'Stripe'),
  mock('MOCK', 'Dev Mock Gateway');

  const PaymentProvider(this.apiValue, this.displayName);
  final String apiValue;
  final String displayName;

  static PaymentProvider fromApi(String? raw) {
    return PaymentProvider.values.firstWhere(
      (e) => e.apiValue == raw?.toUpperCase(),
      orElse: () => PaymentProvider.razorpay,
    );
  }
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

  static PaymentAttemptStatus fromApi(String? raw) {
    return PaymentAttemptStatus.values.firstWhere(
      (e) => e.apiValue == raw?.toUpperCase(),
      orElse: () => PaymentAttemptStatus.initiated,
    );
  }
}

enum MandateFrequency {
  weekly('WEEKLY', 'Weekly'),
  monthly('MONTHLY', 'Monthly'),
  quarterly('QUARTERLY', 'Quarterly'),
  yearly('YEARLY', 'Yearly');

  const MandateFrequency(this.apiValue, this.label);
  final String apiValue;
  final String label;

  static MandateFrequency fromApi(String? raw) {
    return MandateFrequency.values.firstWhere(
      (e) => e.apiValue == raw?.toUpperCase(),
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

  static MandateStatus fromApi(String? raw) {
    return MandateStatus.values.firstWhere(
      (e) => e.apiValue == raw?.toUpperCase(),
      orElse: () => MandateStatus.created,
    );
  }
}

class BwpUser {
  const BwpUser({
    required this.id,
    required this.fullName,
    required this.email,
    required this.phone,
    required this.kycStatus,
    required this.accountStatus,
    required this.roles,
    required this.createdAt,
    required this.updatedAt,
  });

  final String id;
  final String fullName;
  final String email;
  final String? phone;
  final KycStatus kycStatus;
  final AccountStatus accountStatus;
  final List<String> roles;
  final DateTime createdAt;
  final DateTime updatedAt;

  bool get isKycApproved => kycStatus == KycStatus.approved;
  bool get isAdmin => roles.contains('ADMIN') || roles.contains('SUPER_ADMIN');
  bool get isReviewer => isAdmin;
  bool get isOrganization => roles.contains('ORGANIZATION') || isAdmin;

  factory BwpUser.fromJson(Map<String, dynamic> json) {
    return BwpUser(
      id: json['id'].toString(),
      fullName: json['full_name']?.toString() ?? '',
      email: json['email']?.toString() ?? '',
      phone: json['phone']?.toString(),
      kycStatus: KycStatus.fromApi(json['kyc_status']?.toString()),
      accountStatus: AccountStatus.fromApi(json['account_status']?.toString()),
      roles: (json['roles'] as List<dynamic>? ?? const [])
          .map((e) => e.toString().toUpperCase())
          .toList(),
      createdAt: DateTime.tryParse(json['created_at']?.toString() ?? '') ??
          DateTime.now(),
      updatedAt: DateTime.tryParse(json['updated_at']?.toString() ?? '') ??
          DateTime.now(),
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'full_name': fullName,
        'email': email,
        'phone': phone,
        'kyc_status': kycStatus.apiValue,
        'account_status': accountStatus.apiValue,
        'roles': roles,
        'created_at': createdAt.toIso8601String(),
        'updated_at': updatedAt.toIso8601String(),
      };
}

class OtpChallenge {
  const OtpChallenge({
    required this.challengeId,
    required this.destination,
    required this.purpose,
    required this.expiresAt,
    this.mockOtpPreview,
  });

  final String challengeId;
  final String destination;
  final String purpose;
  final DateTime expiresAt;
  final String? mockOtpPreview;

  factory OtpChallenge.fromJson(Map<String, dynamic> json) {
    return OtpChallenge(
      challengeId: json['challenge_id'].toString(),
      destination: json['destination'].toString(),
      purpose: json['purpose'].toString(),
      expiresAt: DateTime.tryParse(json['expires_at']?.toString() ?? '') ??
          DateTime.now().add(const Duration(minutes: 10)),
      mockOtpPreview: json['mock_otp_preview']?.toString(),
    );
  }
}

class ReferralCodeItem {
  const ReferralCodeItem({
    required this.id,
    required this.userId,
    required this.code,
    required this.isActive,
    required this.createdAt,
    required this.redemptionCount,
  });

  final String id;
  final String userId;
  final String code;
  final bool isActive;
  final DateTime createdAt;
  final int redemptionCount;

  factory ReferralCodeItem.fromJson(Map<String, dynamic> json) {
    return ReferralCodeItem(
      id: json['id'].toString(),
      userId: json['user_id'].toString(),
      code: json['code'].toString(),
      isActive: json['is_active'] == true,
      createdAt: DateTime.tryParse(json['created_at']?.toString() ?? '') ??
          DateTime.now(),
      redemptionCount: (json['redemption_count'] as num?)?.toInt() ?? 0,
    );
  }
}

class ReferralRedemptionItem {
  const ReferralRedemptionItem({
    required this.id,
    required this.referralCodeId,
    required this.referredUserId,
    required this.redeemedAt,
  });

  final String id;
  final String referralCodeId;
  final String referredUserId;
  final DateTime redeemedAt;

  factory ReferralRedemptionItem.fromJson(Map<String, dynamic> json) {
    return ReferralRedemptionItem(
      id: json['id'].toString(),
      referralCodeId: json['referral_code_id'].toString(),
      referredUserId: json['referred_user_id'].toString(),
      redeemedAt: DateTime.tryParse(json['redeemed_at']?.toString() ?? '') ??
          DateTime.now(),
    );
  }
}

class KycSubmissionItem {
  const KycSubmissionItem({
    required this.id,
    required this.userId,
    required this.documentType,
    required this.documentReference,
    required this.status,
    required this.submittedAt,
    this.reviewedAt,
  });

  final String id;
  final String userId;
  final KycDocumentType documentType;
  final String documentReference;
  final KycStatus status;
  final DateTime submittedAt;
  final DateTime? reviewedAt;

  factory KycSubmissionItem.fromJson(Map<String, dynamic> json) {
    return KycSubmissionItem(
      id: json['id'].toString(),
      userId: json['user_id'].toString(),
      documentType: KycDocumentType.fromApi(json['document_type']?.toString()),
      documentReference: json['document_reference']?.toString() ?? '',
      status: KycStatus.fromApi(json['status']?.toString()),
      submittedAt: DateTime.tryParse(json['submitted_at']?.toString() ?? '') ??
          DateTime.now(),
      reviewedAt: json['reviewed_at'] != null
          ? DateTime.tryParse(json['reviewed_at'].toString())
          : null,
    );
  }
}

class KycReviewEventItem {
  const KycReviewEventItem({
    required this.id,
    required this.submissionId,
    required this.reviewerUserId,
    required this.action,
    this.remarks,
    required this.createdAt,
  });

  final String id;
  final String submissionId;
  final String reviewerUserId;
  final String action;
  final String? remarks;
  final DateTime createdAt;

  factory KycReviewEventItem.fromJson(Map<String, dynamic> json) {
    return KycReviewEventItem(
      id: json['id'].toString(),
      submissionId: json['submission_id'].toString(),
      reviewerUserId: json['reviewer_user_id'].toString(),
      action: json['action']?.toString() ?? '',
      remarks: json['remarks']?.toString(),
      createdAt: DateTime.tryParse(json['created_at']?.toString() ?? '') ??
          DateTime.now(),
    );
  }
}

class KycOverview {
  const KycOverview({
    required this.kycStatus,
    required this.submissions,
    required this.reviewEvents,
  });

  final KycStatus kycStatus;
  final List<KycSubmissionItem> submissions;
  final List<KycReviewEventItem> reviewEvents;

  factory KycOverview.fromJson(Map<String, dynamic> json) {
    return KycOverview(
      kycStatus: KycStatus.fromApi(json['kyc_status']?.toString()),
      submissions: (json['submissions'] as List<dynamic>? ?? const [])
          .map((e) => KycSubmissionItem.fromJson(e as Map<String, dynamic>))
          .toList(),
      reviewEvents: (json['review_events'] as List<dynamic>? ?? const [])
          .map((e) => KycReviewEventItem.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class WelfareCause {
  const WelfareCause({
    required this.id,
    required this.organizationUserId,
    required this.title,
    required this.description,
    required this.category,
    required this.status,
    required this.minAllocationPaise,
    required this.createdAt,
    required this.updatedAt,
    this.organizationName,
    this.organizationLocation,
    this.imageUrl,
    this.assetImagePath,
    this.categoryLabel,
    this.collectedPaise = 0,
    this.utilizedPaise = 0,
    this.targetPaise = 0,
    this.isUrgent = false,
    this.isFeatured = false,
  });

  final String id;
  final String organizationUserId;
  final String title;
  final String description;
  final String category;
  final CauseStatus status;
  final int minAllocationPaise;
  final DateTime createdAt;
  final DateTime updatedAt;
  // Optional enrichment fields for display / transparency estimates
  final String? organizationName;
  final String? organizationLocation;
  final String? imageUrl;
  final String? assetImagePath;
  final String? categoryLabel;
  final int collectedPaise;
  final int utilizedPaise;
  final int targetPaise;
  final bool isUrgent;
  final bool isFeatured;

  int get remainingPaise =>
      collectedPaise > utilizedPaise ? collectedPaise - utilizedPaise : 0;

  bool get isCompleted =>
      status == CauseStatus.closed ||
      (targetPaise > 0 && collectedPaise >= targetPaise);

  String get displayStatusLabel {
    if (isCompleted) return 'Completed';
    if (isUrgent) return 'Urgent';
    if (status == CauseStatus.paused) return 'Paused';
    return 'Active';
  }

  factory WelfareCause.fromJson(Map<String, dynamic> json) {
    return WelfareCause(
      id: json['id'].toString(),
      organizationUserId: json['organization_user_id']?.toString() ??
          '00000000-0000-4000-8000-000000000001',
      title: json['title']?.toString() ?? '',
      description: json['description']?.toString() ?? '',
      category: (json['category']?.toString() ?? 'GENERAL').toUpperCase(),
      status: CauseStatus.fromApi(json['status']?.toString()),
      minAllocationPaise: (json['min_allocation_paise'] as num?)?.toInt() ?? 100,
      createdAt: DateTime.tryParse(json['created_at']?.toString() ?? '') ??
          DateTime.now(),
      updatedAt: DateTime.tryParse(json['updated_at']?.toString() ?? '') ??
          DateTime.now(),
      imageUrl: json['image_url']?.toString(),
      assetImagePath: json['asset_image_path']?.toString(),
      categoryLabel: json['category_label']?.toString(),
      collectedPaise: (json['total_collected_paise'] as num?)?.toInt() ?? 0,
      utilizedPaise: (json['total_utilized_paise'] as num?)?.toInt() ?? 0,
      targetPaise: (json['goal_paise'] as num?)?.toInt() ?? 0,
      isUrgent: json['is_urgent'] == true,
      isFeatured: json['is_featured'] == true,
    );
  }

  WelfareCause copyWith({
    String? organizationName,
    String? organizationLocation,
    String? imageUrl,
    String? assetImagePath,
    String? categoryLabel,
    int? collectedPaise,
    int? utilizedPaise,
    int? targetPaise,
    bool? isUrgent,
    bool? isFeatured,
  }) {
    return WelfareCause(
      id: id,
      organizationUserId: organizationUserId,
      title: title,
      description: description,
      category: category,
      status: status,
      minAllocationPaise: minAllocationPaise,
      createdAt: createdAt,
      updatedAt: updatedAt,
      organizationName: organizationName ?? this.organizationName,
      organizationLocation: organizationLocation ?? this.organizationLocation,
      imageUrl: imageUrl ?? this.imageUrl,
      assetImagePath: assetImagePath ?? this.assetImagePath,
      categoryLabel: categoryLabel ?? this.categoryLabel,
      collectedPaise: collectedPaise ?? this.collectedPaise,
      utilizedPaise: utilizedPaise ?? this.utilizedPaise,
      targetPaise: targetPaise ?? this.targetPaise,
      isUrgent: isUrgent ?? this.isUrgent,
      isFeatured: isFeatured ?? this.isFeatured,
    );
  }
}

class CauseStatusHistoryItem {
  const CauseStatusHistoryItem({
    required this.id,
    required this.causeId,
    this.previousStatus,
    required this.newStatus,
    required this.changedBy,
    this.remarks,
    required this.createdAt,
  });

  final String id;
  final String causeId;
  final CauseStatus? previousStatus;
  final CauseStatus newStatus;
  final String changedBy;
  final String? remarks;
  final DateTime createdAt;

  factory CauseStatusHistoryItem.fromJson(Map<String, dynamic> json) {
    return CauseStatusHistoryItem(
      id: json['id'].toString(),
      causeId: json['cause_id'].toString(),
      previousStatus: json['previous_status'] != null
          ? CauseStatus.fromApi(json['previous_status'].toString())
          : null,
      newStatus: CauseStatus.fromApi(json['new_status']?.toString()),
      changedBy: json['changed_by'].toString(),
      remarks: json['remarks']?.toString(),
      createdAt: DateTime.tryParse(json['created_at']?.toString() ?? '') ??
          DateTime.now(),
    );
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

  final String id;
  final String causeId;
  final String reportTitle;
  final String description;
  final int amountSpentPaise;
  final String evidenceReference;
  final DateTime submittedAt;
  final DateTime? verifiedAt;
  final UtilizationReportStatus status;

  factory UtilizationReportItem.fromJson(Map<String, dynamic> json) {
    return UtilizationReportItem(
      id: json['id'].toString(),
      causeId: json['cause_id'].toString(),
      reportTitle: json['report_title']?.toString() ?? '',
      description: json['description']?.toString() ?? '',
      amountSpentPaise: (json['amount_spent_paise'] as num?)?.toInt() ?? 0,
      evidenceReference: json['evidence_reference']?.toString() ?? '',
      submittedAt: DateTime.tryParse(json['submitted_at']?.toString() ?? '') ??
          DateTime.now(),
      verifiedAt: json['verified_at'] != null
          ? DateTime.tryParse(json['verified_at'].toString())
          : null,
      status: UtilizationReportStatus.fromApi(json['status']?.toString()),
    );
  }
}

class CauseDetail {
  const CauseDetail({
    required this.cause,
    required this.statusHistory,
    required this.utilizationReports,
  });

  final WelfareCause cause;
  final List<CauseStatusHistoryItem> statusHistory;
  final List<UtilizationReportItem> utilizationReports;

  factory CauseDetail.fromJson(Map<String, dynamic> json) {
    return CauseDetail(
      cause: WelfareCause.fromJson(json['cause'] as Map<String, dynamic>),
      statusHistory: (json['status_history'] as List<dynamic>? ?? const [])
          .map(
            (e) => CauseStatusHistoryItem.fromJson(e as Map<String, dynamic>),
          )
          .toList(),
      utilizationReports:
          (json['utilization_reports'] as List<dynamic>? ?? const [])
              .map(
                (e) =>
                    UtilizationReportItem.fromJson(e as Map<String, dynamic>),
              )
              .toList(),
    );
  }
}

class DonationAllocationItem {
  const DonationAllocationItem({
    required this.id,
    required this.donationIntentId,
    required this.causeId,
    required this.amountPaise,
    required this.allocatedAt,
  });

  final String id;
  final String donationIntentId;
  final String causeId;
  final int amountPaise;
  final DateTime allocatedAt;

  factory DonationAllocationItem.fromJson(Map<String, dynamic> json) {
    return DonationAllocationItem(
      id: json['id'].toString(),
      donationIntentId: json['donation_intent_id'].toString(),
      causeId: json['cause_id'].toString(),
      amountPaise: (json['amount_paise'] as num?)?.toInt() ?? 0,
      allocatedAt: DateTime.tryParse(json['allocated_at']?.toString() ?? '') ??
          DateTime.now(),
    );
  }
}

class DonationIntentItem {
  const DonationIntentItem({
    required this.id,
    required this.userId,
    required this.idempotencyKey,
    required this.amountPaise,
    required this.currency,
    required this.status,
    required this.createdAt,
    required this.allocations,
  });

  final String id;
  final String userId;
  final String idempotencyKey;
  final int amountPaise;
  final String currency;
  final DonationIntentStatus status;
  final DateTime createdAt;
  final List<DonationAllocationItem> allocations;

  bool get isVerifiedPaid => status == DonationIntentStatus.paid;

  factory DonationIntentItem.fromJson(Map<String, dynamic> json) {
    return DonationIntentItem(
      id: json['id'].toString(),
      userId: json['user_id'].toString(),
      idempotencyKey: json['idempotency_key']?.toString() ?? '',
      amountPaise: (json['amount_paise'] as num?)?.toInt() ?? 0,
      currency: json['currency']?.toString() ?? 'INR',
      status: DonationIntentStatus.fromApi(json['status']?.toString()),
      createdAt: DateTime.tryParse(json['created_at']?.toString() ?? '') ??
          DateTime.now(),
      allocations: (json['allocations'] as List<dynamic>? ?? const [])
          .map(
            (e) => DonationAllocationItem.fromJson(e as Map<String, dynamic>),
          )
          .toList(),
    );
  }
}

class PaymentAttemptItem {
  const PaymentAttemptItem({
    required this.id,
    required this.donationIntentId,
    required this.provider,
    this.providerOrderId,
    this.providerPaymentId,
    required this.amountPaise,
    required this.status,
    this.failureReason,
    required this.createdAt,
    required this.updatedAt,
  });

  final String id;
  final String donationIntentId;
  final PaymentProvider provider;
  final String? providerOrderId;
  final String? providerPaymentId;
  final int amountPaise;
  final PaymentAttemptStatus status;
  final String? failureReason;
  final DateTime createdAt;
  final DateTime updatedAt;

  factory PaymentAttemptItem.fromJson(Map<String, dynamic> json) {
    return PaymentAttemptItem(
      id: json['id'].toString(),
      donationIntentId: json['donation_intent_id'].toString(),
      provider: PaymentProvider.fromApi(json['provider']?.toString()),
      providerOrderId: json['provider_order_id']?.toString(),
      providerPaymentId: json['provider_payment_id']?.toString(),
      amountPaise: (json['amount_paise'] as num?)?.toInt() ?? 0,
      status: PaymentAttemptStatus.fromApi(json['status']?.toString()),
      failureReason: json['failure_reason']?.toString(),
      createdAt: DateTime.tryParse(json['created_at']?.toString() ?? '') ??
          DateTime.now(),
      updatedAt: DateTime.tryParse(json['updated_at']?.toString() ?? '') ??
          DateTime.now(),
    );
  }
}

class WebhookProcessResult {
  const WebhookProcessResult({
    required this.status,
    required this.idempotentReplay,
    required this.paymentAttemptId,
    this.verifiedPaymentId,
    this.ledgerEntryId,
  });

  final PaymentAttemptStatus status;
  final bool idempotentReplay;
  final String paymentAttemptId;
  final String? verifiedPaymentId;
  final String? ledgerEntryId;

  factory WebhookProcessResult.fromJson(Map<String, dynamic> json) {
    return WebhookProcessResult(
      status: PaymentAttemptStatus.fromApi(json['status']?.toString()),
      idempotentReplay: json['idempotent_replay'] == true,
      paymentAttemptId: json['payment_attempt_id'].toString(),
      verifiedPaymentId: json['verified_payment_id']?.toString(),
      ledgerEntryId: json['ledger_entry_id']?.toString(),
    );
  }
}

class RecurringMandateItem {
  const RecurringMandateItem({
    required this.id,
    required this.userId,
    required this.provider,
    required this.providerMandateId,
    required this.amountPaise,
    required this.frequency,
    required this.status,
    this.nextChargeAt,
    required this.createdAt,
  });

  final String id;
  final String userId;
  final PaymentProvider provider;
  final String providerMandateId;
  final int amountPaise;
  final MandateFrequency frequency;
  final MandateStatus status;
  final DateTime? nextChargeAt;
  final DateTime createdAt;

  factory RecurringMandateItem.fromJson(Map<String, dynamic> json) {
    return RecurringMandateItem(
      id: json['id'].toString(),
      userId: json['user_id'].toString(),
      provider: PaymentProvider.fromApi(json['provider']?.toString()),
      providerMandateId: json['provider_mandate_id']?.toString() ?? '',
      amountPaise: (json['amount_paise'] as num?)?.toInt() ?? 0,
      frequency: MandateFrequency.fromApi(json['frequency']?.toString()),
      status: MandateStatus.fromApi(json['status']?.toString()),
      nextChargeAt: json['next_charge_at'] != null
          ? DateTime.tryParse(json['next_charge_at'].toString())
          : null,
      createdAt: DateTime.tryParse(json['created_at']?.toString() ?? '') ??
          DateTime.now(),
    );
  }
}

class BwpNotificationItem {
  const BwpNotificationItem({
    required this.id,
    required this.title,
    required this.body,
    required this.timestamp,
    required this.category,
    this.isRead = false,
  });

  final String id;
  final String title;
  final String body;
  final DateTime timestamp;
  final String category;
  final bool isRead;

  BwpNotificationItem copyWith({bool? isRead}) => BwpNotificationItem(
        id: id,
        title: title,
        body: body,
        timestamp: timestamp,
        category: category,
        isRead: isRead ?? this.isRead,
      );
}

class CauseFundBreakdown {
  const CauseFundBreakdown({
    required this.causeId,
    required this.title,
    required this.category,
    required this.collectedPaise,
    required this.utilizedPaise,
    required this.remainingPaise,
    this.goalPaise = 0,
    this.imageUrl,
  });

  final String causeId;
  final String title;
  final String category;
  final int collectedPaise;
  final int utilizedPaise;
  final int remainingPaise;
  final int goalPaise;
  final String? imageUrl;

  factory CauseFundBreakdown.fromJson(Map<String, dynamic> json) {
    return CauseFundBreakdown(
      causeId: json['cause_id'].toString(),
      title: json['title']?.toString() ?? '',
      category: json['category']?.toString() ?? '',
      collectedPaise: (json['collected_paise'] as num?)?.toInt() ?? 0,
      utilizedPaise: (json['utilized_paise'] as num?)?.toInt() ?? 0,
      remainingPaise: (json['remaining_paise'] as num?)?.toInt() ?? 0,
      goalPaise: (json['goal_paise'] as num?)?.toInt() ?? 0,
      imageUrl: json['image_url']?.toString(),
    );
  }
}

class TransparencySummary {
  const TransparencySummary({
    required this.totalCollectedPaise,
    required this.totalUtilizedPaise,
    required this.totalRemainingPaise,
    required this.causeBreakdowns,
    required this.recentVerifiedReports,
  });

  final int totalCollectedPaise;
  final int totalUtilizedPaise;
  final int totalRemainingPaise;
  final List<CauseFundBreakdown> causeBreakdowns;
  final List<UtilizationReportItem> recentVerifiedReports;

  factory TransparencySummary.fromJson(Map<String, dynamic> json) {
    return TransparencySummary(
      totalCollectedPaise:
          (json['total_collected_paise'] as num?)?.toInt() ?? 0,
      totalUtilizedPaise: (json['total_utilized_paise'] as num?)?.toInt() ?? 0,
      totalRemainingPaise:
          (json['total_remaining_paise'] as num?)?.toInt() ?? 0,
      causeBreakdowns: (json['cause_breakdowns'] as List<dynamic>? ?? const [])
          .map((e) => CauseFundBreakdown.fromJson(e as Map<String, dynamic>))
          .toList(),
      recentVerifiedReports:
          (json['recent_verified_reports'] as List<dynamic>? ?? const [])
              .map(
                (e) =>
                    UtilizationReportItem.fromJson(e as Map<String, dynamic>),
              )
              .toList(),
    );
  }
}

class OrganizationProfile {
  const OrganizationProfile({
    required this.userId,
    required this.name,
    required this.registrationBadge,
    required this.location,
    required this.focusArea,
    required this.about,
  });

  final String userId;
  final String name;
  final String registrationBadge;
  final String location;
  final String focusArea;
  final String about;
}
