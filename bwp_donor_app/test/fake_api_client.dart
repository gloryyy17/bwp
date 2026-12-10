import 'package:bwp_donor_app/core/models/domain_models.dart';
import 'package:bwp_donor_app/core/network/api_client.dart';

/// Shared test double implementing [BwpApiClient] for unit and widget tests.
class FakeBwpApiClient implements BwpApiClient {
  @override
  Future<List<CauseItem>> getCauses({bool useMockContract = false}) async {
    return const [
      CauseItem(
        id: '00000000-0000-4000-8000-000000000101',
        title: 'Monastic Healthcare & Medicine Support',
        description: 'Essential medical aid and clinic supplies.',
        category: 'HEALTHCARE',
        status: CauseStatus.active,
        minAllocationPaise: 10000,
        collectedPaise: 250000,
        targetPaise: 500000,
        isMockContract: true,
      ),
      CauseItem(
        id: '00000000-0000-4000-8000-000000000102',
        title: 'Community Education & Scholarship Fund',
        description: 'Books and learning kits for rural students.',
        category: 'EDUCATION',
        status: CauseStatus.paused,
        minAllocationPaise: 5000,
        isMockContract: true,
      ),
    ];
  }

  @override
  Future<CauseItem> getCauseDetail(String causeId) async {
    final causes = await getCauses();
    return causes.firstWhere(
      (c) => c.id == causeId,
      orElse: () => causes.first,
    );
  }

  @override
  Future<List<UtilizationReportItem>> getCauseUtilizationReports(
    String causeId,
  ) async {
    return [
      UtilizationReportItem(
        id: 'rep-1',
        causeId: causeId,
        reportTitle: 'Q3 Medical Clinic Supplies',
        description: 'Procured essential medicines for regional vihara clinic.',
        amountSpentPaise: 120000,
        evidenceReference: 'INV-2026-0091',
        submittedAt: DateTime.utc(2026, 10, 15),
        verifiedAt: DateTime.utc(2026, 10, 18),
        status: UtilizationReportStatus.verified,
      ),
    ];
  }

  @override
  Future<HealthStatus> getHealth() async {
    return const HealthStatus(status: 'ok', database: 'connected');
  }

  @override
  Future<KycStatusPayload> getKycStatus({bool useMockContract = false}) async {
    return const KycStatusPayload(
      kycStatus: KycStatus.approved,
      canDonate: true,
      isMock: true,
    );
  }

  @override
  Future<MockModeStatus> getMockStatus() async {
    return const MockModeStatus(
      mock: true,
      environment: 'development',
      notice: 'MOCK_MODE response only',
      mockedEndpoints: ['GET /api/v1/mock/causes'],
      databaseRequiredEndpoints: ['GET /health'],
    );
  }

  @override
  Future<DonationPreviewResponse> previewMockDonation({
    required String causeId,
    required int amountPaise,
    String currency = 'INR',
  }) async {
    return DonationPreviewResponse(
      mock: true,
      notice: 'MOCK_MODE response only',
      causeId: causeId,
      amountPaise: amountPaise,
      currency: currency,
      simulatedProvider: 'MOCK',
      createsVerifiedPayment: false,
      createsLedgerEntry: false,
    );
  }

  @override
  Future<AuthSession> register({
    required String fullName,
    required String email,
    required String password,
    String? phone,
    String? referralCode,
  }) async {
    return AuthSession(
      accessToken: '',
      refreshToken: '',
      requiresOtp: true,
      otpDestination: email,
      otpPurpose: OtpPurpose.emailVerification.apiValue,
      user: UserProfile(
        id: 'user-1',
        fullName: fullName,
        email: email,
        phone: phone,
        kycStatus: KycStatus.pending,
        accountStatus: AccountStatus.active,
        referralCode: 'BWP2026',
      ),
    );
  }

  @override
  Future<AuthSession> login({
    required String email,
    required String password,
  }) async {
    return AuthSession(
      accessToken: 'test-access-token',
      refreshToken: 'test-refresh-token',
      user: UserProfile(
        id: 'user-1',
        fullName: 'Asha Donor',
        email: email,
        kycStatus: KycStatus.pending,
        accountStatus: AccountStatus.active,
        referralCode: 'BWP2026',
      ),
    );
  }

  @override
  Future<OtpChallengeResponse> requestOtp({
    required String destination,
    required OtpPurpose purpose,
  }) async {
    return OtpChallengeResponse(
      destination: destination,
      purpose: purpose.apiValue,
      expiresInSeconds: 300,
    );
  }

  @override
  Future<AuthSession> verifyOtp({
    required String destination,
    required String otpCode,
    required OtpPurpose purpose,
  }) async {
    return AuthSession(
      accessToken: 'otp-access-token',
      refreshToken: 'otp-refresh-token',
      user: UserProfile(
        id: 'user-1',
        fullName: 'Asha Donor',
        email: destination,
        kycStatus: KycStatus.pending,
        accountStatus: AccountStatus.active,
        referralCode: 'BWP2026',
      ),
    );
  }

  @override
  Future<UserProfile> getCurrentUser() async {
    return const UserProfile(
      id: 'user-1',
      fullName: 'Asha Donor',
      email: 'asha@example.org',
      kycStatus: KycStatus.approved,
      accountStatus: AccountStatus.active,
      referralCode: 'BWP2026',
    );
  }

  @override
  Future<ReferralRedemptionResult> redeemReferralCode(String code) async {
    return ReferralRedemptionResult(
      code: code,
      redeemed: true,
      message: 'Referral code $code applied',
    );
  }

  @override
  Future<KycSubmissionRecord> submitKyc({
    required KycDocumentType documentType,
    required String documentReference,
  }) async {
    return KycSubmissionRecord(
      id: 'kyc-sub-1',
      documentType: documentType,
      documentReference: documentReference,
      status: KycStatus.submitted,
      submittedAt: DateTime.utc(2026, 12, 10),
    );
  }

  @override
  Future<List<KycSubmissionRecord>> getMyKycSubmissions() async {
    return [
      KycSubmissionRecord(
        id: 'kyc-sub-1',
        documentType: KycDocumentType.pan,
        documentReference: 'ABCDE1234F',
        status: KycStatus.submitted,
        submittedAt: DateTime.utc(2026, 12, 10),
      ),
    ];
  }

  @override
  Future<void> logout({String? refreshToken}) async {}

  @override
  Future<DonationIntentRecord> createDonationIntent({
    required String causeId,
    required int amountPaise,
    required String idempotencyKey,
    String currency = 'INR',
    PaymentProvider provider = PaymentProvider.razorpay,
  }) async {
    return DonationIntentRecord(
      id: 'intent-1',
      idempotencyKey: idempotencyKey,
      amountPaise: amountPaise,
      currency: currency,
      status: DonationIntentStatus.pendingPayment,
      causeId: causeId,
      causeTitle: 'Monastic Healthcare & Medicine Support',
      createdAt: DateTime.utc(2026, 12, 10),
      upiUri: 'upi://pay?pa=bwp@upi&pn=BWP&am=${amountPaise / 100}&cu=INR',
      providerOrderId: 'order_123',
    );
  }

  @override
  Future<DonationIntentRecord> verifyDonationPayment({
    required String donationIntentId,
    String? providerPaymentId,
    String? providerSignature,
  }) async {
    return DonationIntentRecord(
      id: donationIntentId,
      idempotencyKey: 'idem-1',
      amountPaise: 50000,
      currency: 'INR',
      status: DonationIntentStatus.paid,
      causeId: '00000000-0000-4000-8000-000000000101',
      causeTitle: 'Monastic Healthcare & Medicine Support',
      createdAt: DateTime.utc(2026, 12, 10),
      providerPaymentId: providerPaymentId ?? 'pay_verified_999',
      verificationReference: 'VER-2026-999',
      ledgerReference: 'LED-2026-999',
      verifiedAt: DateTime.utc(2026, 12, 10, 10, 30),
    );
  }

  @override
  Future<List<DonationIntentRecord>> getMyDonations() async {
    return [
      DonationIntentRecord(
        id: 'intent-paid-1',
        idempotencyKey: 'idem-1',
        amountPaise: 50000,
        currency: 'INR',
        status: DonationIntentStatus.paid,
        causeId: '00000000-0000-4000-8000-000000000101',
        causeTitle: 'Monastic Healthcare & Medicine Support',
        createdAt: DateTime.utc(2026, 11, 15),
        providerPaymentId: 'pay_1',
        verificationReference: 'VER-1',
        ledgerReference: 'LED-1',
        verifiedAt: DateTime.utc(2026, 11, 15),
      ),
      DonationIntentRecord(
        id: 'intent-failed-2',
        idempotencyKey: 'idem-2',
        amountPaise: 25000,
        currency: 'INR',
        status: DonationIntentStatus.failed,
        causeId: '00000000-0000-4000-8000-000000000101',
        causeTitle: 'Monastic Healthcare & Medicine Support',
        createdAt: DateTime.utc(2026, 12, 1),
      ),
    ];
  }

  @override
  Future<TransparencySummary> getTransparencySummary() async {
    return TransparencySummary(
      collectedPaise: 1500000,
      utilizedPaise: 900000,
      remainingPaise: 600000,
      verifiedReportCount: 2,
      lastUpdatedAt: DateTime.utc(2026, 12, 10),
    );
  }

  @override
  Future<List<UtilizationReportItem>> getPublishedUtilizationReports() async {
    return [
      UtilizationReportItem(
        id: 'pub-rep-1',
        causeId: '00000000-0000-4000-8000-000000000101',
        reportTitle: 'Mobile Clinic Outreach',
        description: 'Medical camp serving 220 beneficiaries.',
        amountSpentPaise: 450000,
        evidenceReference: 'AUD-2026-441',
        submittedAt: DateTime.utc(2026, 11, 20),
        verifiedAt: DateTime.utc(2026, 11, 22),
        status: UtilizationReportStatus.verified,
      ),
    ];
  }

  @override
  Future<DailyRupeeStats> getDailyRupeeStats() async {
    return const DailyRupeeStats(
      activeMembersCount: 412,
      dailyPoolPaise: 41200,
      monthlyProjectedPaise: 1236000,
    );
  }

  @override
  Future<List<RecurringMandateRecord>> getMyMandates() async {
    return [
      RecurringMandateRecord(
        id: 'mandate-1',
        provider: 'RAZORPAY',
        providerMandateId: 'sub_123',
        amountPaise: 3000,
        frequency: MandateFrequency.monthly,
        status: MandateStatus.active,
        createdAt: DateTime.utc(2026, 11, 1),
      ),
    ];
  }

  @override
  Future<RecurringMandateRecord> createRecurringMandate({
    required int amountPaise,
    required MandateFrequency frequency,
    PaymentProvider provider = PaymentProvider.razorpay,
  }) async {
    return RecurringMandateRecord(
      id: 'mandate-new',
      provider: provider.apiValue,
      providerMandateId: 'sub_new',
      amountPaise: amountPaise,
      frequency: frequency,
      status: MandateStatus.active,
      createdAt: DateTime.utc(2026, 12, 10),
    );
  }

  @override
  Future<RecurringMandateRecord> updateMandateStatus({
    required String mandateId,
    required MandateStatus status,
  }) async {
    return RecurringMandateRecord(
      id: mandateId,
      provider: 'RAZORPAY',
      providerMandateId: 'sub_123',
      amountPaise: 3000,
      frequency: MandateFrequency.monthly,
      status: status,
      createdAt: DateTime.utc(2026, 11, 1),
    );
  }
}
