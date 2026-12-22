import 'dart:typed_data';

import '../models/bwp_models.dart';

abstract class BwpRepository {
  bool get isDevMock;

  // Auth & OTP
  Future<bool> hasStoredSession();
  Future<bool> checkBackendHealth();
  Future<BwpUser> register({
    required String fullName,
    required String email,
    required String phone,
    required String password,
    required String referralCode,
  });
  Future<BwpUser> login({
    required String email,
    required String password,
  });
  Future<BwpUser> signInWithGoogle({
    String? idToken,
    String? email,
    String? fullName,
    String? phone,
    String? referralCode,
  });
  Future<void> logout();
  Future<BwpUser> getMe();
  Future<OtpChallenge> requestOtp({
    required String destination,
    required OtpPurpose purpose,
  });
  Future<DateTime> verifyOtp({
    required String destination,
    required OtpPurpose purpose,
    required String otpCode,
  });

  // Referrals
  Future<ReferralCodeItem> generateReferralCode();
  Future<List<ReferralCodeItem>> listMyReferralCodes();
  Future<ReferralCodeItem> toggleReferralCode({
    required String codeId,
    required bool isActive,
  });
  Future<ReferralRedemptionItem> redeemReferralCode(String code);

  // KYC
  Future<KycSubmissionItem> submitKycDocument({
    required KycDocumentType documentType,
    required String documentReference,
    Uint8List? fileBytes,
    String? contentType,
  });
  Future<KycOverview> getKycOverview();
  Future<List<KycSubmissionItem>> listKycQueue({
    KycStatus statusFilter = KycStatus.submitted,
  });
  Future<KycSubmissionItem> reviewKycSubmission({
    required String submissionId,
    required String action,
    String? remarks,
  });

  // Causes & Transparency
  Future<TransparencySummary> getTransparencySummary();
  Future<List<WelfareCause>> listCauses({
    CauseStatus? statusFilter,
    String? category,
    String? locale,
  });
  Future<CauseDetail> getCauseDetail(String causeId);
  Future<WelfareCause> createCause({
    required String title,
    required String description,
    required String category,
    required int minAllocationPaise,
  });
  Future<UtilizationReportItem> submitUtilizationReport({
    required String causeId,
    required String reportTitle,
    required String description,
    required int amountSpentPaise,
    required String evidenceReference,
  });
  Future<UtilizationReportItem> verifyUtilizationReport({
    required String reportId,
    required UtilizationReportStatus status,
  });
  OrganizationProfile getOrganizationProfile(String organizationUserId);

  // Donations, Payments & Mandates
  Future<DonationIntentItem> createDonationIntent({
    required String idempotencyKey,
    required List<({String causeId, int amountPaise})> allocations,
    String currency = 'INR',
  });
  Future<List<DonationIntentItem>> listDonationIntents();
  Future<DonationIntentItem> getDonationIntentDetail(String intentId);
  Future<PaymentAttemptItem> createPaymentAttempt({
    required String donationIntentId,
    required PaymentProvider provider,
  });
  Future<WebhookProcessResult> simulateDevWebhookVerification({
    required PaymentAttemptItem attempt,
    required bool succeed,
  });
  Future<RecurringMandateItem> createMandate({
    required PaymentProvider provider,
    required int amountPaise,
    required MandateFrequency frequency,
    DateTime? nextChargeAt,
  });
  Future<List<RecurringMandateItem>> listMandates();
  Future<RecurringMandateItem> updateMandateStatus({
    required String mandateId,
    required MandateStatus newStatus,
  });
}
