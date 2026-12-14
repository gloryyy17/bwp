import 'package:uuid/uuid.dart';

import '../models/bwp_models.dart';
import '../network/api_client.dart';
import 'bwp_repository.dart';

/// Development-only in-memory contract repository used ONLY when the developer
/// explicitly selects offline contract sandbox mode (disabled in release builds).
class DevMockBwpRepository implements BwpRepository {
  DevMockBwpRepository();

  final Uuid _uuid = const Uuid();
  bool _loggedIn = false;
  BwpUser _user = BwpUser(
    id: '00000000-0000-4000-8000-000000000099',
    fullName: 'Ananda Gautama',
    email: 'ananda.dev@bwp.org',
    phone: '+919876543210',
    kycStatus: KycStatus.pending,
    accountStatus: AccountStatus.active,
    roles: const ['DONOR'],
    createdAt: DateTime(2026, 11, 1),
    updatedAt: DateTime(2026, 12, 10),
  );

  final List<ReferralCodeItem> _referralCodes = [
    ReferralCodeItem(
      id: '00000000-0000-4000-8000-000000000301',
      userId: '00000000-0000-4000-8000-000000000001',
      code: 'BWP-ADMIN2026',
      isActive: true,
      createdAt: DateTime(2026, 11, 12),
      redemptionCount: 4,
    ),
  ];

  bool _hasRedeemedReferral = false;
  final Map<String, String> _otpCodes = {};
  final List<KycSubmissionItem> _kycSubmissions = [];
  final List<KycReviewEventItem> _kycEvents = [];

  final List<WelfareCause> _causes = [
    WelfareCause(
      id: '00000000-0000-4000-8000-000000000101',
      organizationUserId: '00000000-0000-4000-8000-000000000201',
      title: 'Monastic Healthcare & Medicine Support',
      description:
          'Primary medical clinics, cataract care, and essential medicines for elderly monks, nuns, and rural elders.',
      category: 'HEALTHCARE',
      status: CauseStatus.active,
      minAllocationPaise: 10000,
      createdAt: DateTime(2026, 10, 15),
      updatedAt: DateTime(2026, 12, 5),
      organizationName: 'Sangha Karuna Trust',
      organizationLocation: 'Nagpur, Maharashtra',
      collectedPaise: 48500000,
      utilizedPaise: 36200000,
      targetPaise: 60000000,
    ),
    WelfareCause(
      id: '00000000-0000-4000-8000-000000000102',
      organizationUserId: '00000000-0000-4000-8000-000000000202',
      title: 'Community Education & Nalanda Scholarship',
      description:
          'Textbooks, digital study kits, and residential school scholarships for first-generation rural students.',
      category: 'EDUCATION',
      status: CauseStatus.active,
      minAllocationPaise: 5000,
      createdAt: DateTime(2026, 10, 20),
      updatedAt: DateTime(2026, 12, 8),
      organizationName: 'Bodhi Vidya Foundation',
      organizationLocation: 'Pune & Aurangabad, Maharashtra',
      collectedPaise: 32500000,
      utilizedPaise: 24100000,
      targetPaise: 45000000,
    ),
    WelfareCause(
      id: '00000000-0000-4000-8000-000000000103',
      organizationUserId: '00000000-0000-4000-8000-000000000201',
      title: 'Daily Annadaan & Vihara Nutrition Kitchen',
      description:
          'Nutritious warm meals served daily to senior citizens, travelling pilgrims, and community learners.',
      category: 'FOOD_SEVA',
      status: CauseStatus.active,
      minAllocationPaise: 3000,
      createdAt: DateTime(2026, 11, 1),
      updatedAt: DateTime(2026, 12, 9),
      organizationName: 'Sangha Karuna Trust',
      organizationLocation: 'Wardha, Maharashtra',
      collectedPaise: 21800000,
      utilizedPaise: 17900000,
      targetPaise: 30000000,
    ),
    WelfareCause(
      id: '00000000-0000-4000-8000-000000000104',
      organizationUserId: '00000000-0000-4000-8000-000000000203',
      title: 'Elder Vihara Shelter & Winter Care',
      description:
          'Solar water heating, bedding, and assisted living support for abandoned senior residents.',
      category: 'ELDER_CARE',
      status: CauseStatus.active,
      minAllocationPaise: 10000,
      createdAt: DateTime(2026, 11, 10),
      updatedAt: DateTime(2026, 12, 10),
      organizationName: 'Maitri Ashram Samiti',
      organizationLocation: 'Bodh Gaya & Nashik',
      collectedPaise: 19400000,
      utilizedPaise: 11200000,
      targetPaise: 25000000,
    ),
  ];

  final Map<String, List<UtilizationReportItem>> _reports = {
    '00000000-0000-4000-8000-000000000101': [
      UtilizationReportItem(
        id: '00000000-0000-4000-8000-000000000501',
        causeId: '00000000-0000-4000-8000-000000000101',
        reportTitle: 'Mobile Clinic & Essential Medicines Q4',
        description:
            'Purchased blood pressure kits, insulin strips, and antibiotics for 420 rural seniors.',
        amountSpentPaise: 18500000,
        evidenceReference: 'evidence-vault/2026-q4-med-invoices.pdf',
        submittedAt: DateTime(2026, 11, 25),
        verifiedAt: DateTime(2026, 11, 28),
        status: UtilizationReportStatus.verified,
      ),
      UtilizationReportItem(
        id: '00000000-0000-4000-8000-000000000502',
        causeId: '00000000-0000-4000-8000-000000000101',
        reportTitle: 'Cataract Surgery Camp — Wardha Vihara',
        description:
            'Sponsored 64 corrective eye surgeries with post-op lenses and follow-up.',
        amountSpentPaise: 17700000,
        evidenceReference: 'evidence-vault/2026-wardha-eye-camp.pdf',
        submittedAt: DateTime(2026, 12, 4),
        verifiedAt: DateTime(2026, 12, 6),
        status: UtilizationReportStatus.verified,
      ),
    ],
    '00000000-0000-4000-8000-000000000102': [
      UtilizationReportItem(
        id: '00000000-0000-4000-8000-000000000503',
        causeId: '00000000-0000-4000-8000-000000000102',
        reportTitle: 'Winter Term Tuition & Book Kits',
        description:
            'Distributed 310 Marathi/Hindi/English science kits and scholarship stipends.',
        amountSpentPaise: 24100000,
        evidenceReference: 'evidence-vault/2026-nalanda-kits.pdf',
        submittedAt: DateTime(2026, 12, 1),
        verifiedAt: DateTime(2026, 12, 3),
        status: UtilizationReportStatus.verified,
      ),
    ],
  };

  final List<DonationIntentItem> _intents = [];
  final Map<String, PaymentAttemptItem> _attemptsByOrder = {};
  final List<RecurringMandateItem> _mandates = [];

  @override
  bool get isDevMock => true;

  @override
  Future<bool> hasStoredSession() async => _loggedIn;

  @override
  Future<bool> checkBackendHealth() async => true;

  @override
  Future<BwpUser> register({
    required String fullName,
    required String email,
    required String phone,
    required String password,
    required String referralCode,
  }) async {
    final normalized = referralCode.trim().toUpperCase();
    if (!_referralCodes.any((c) => c.code == normalized && c.isActive)) {
      throw const ApiException(
        statusCode: 404,
        code: 'HTTP_404',
        message: 'Admin referral code not found. Use BWP-ADMIN2026 in Dev Sandbox.',
      );
    }
    _user = BwpUser(
      id: _uuid.v4(),
      fullName: fullName.trim(),
      email: email.trim().toLowerCase(),
      phone: phone.trim(),
      kycStatus: KycStatus.pending,
      accountStatus: AccountStatus.active,
      roles: const ['DONOR'],
      createdAt: DateTime.now(),
      updatedAt: DateTime.now(),
    );
    _hasRedeemedReferral = true;
    return _user;
  }

  @override
  Future<BwpUser> signInWithGoogle({
    String? idToken,
    String? email,
    String? fullName,
    String? phone,
    String? referralCode,
  }) async {
    final normalizedEmail = (email ?? 'google.member@bwp.org').trim().toLowerCase();
    if (normalizedEmail != _user.email) {
      if (phone == null ||
          phone.trim().isEmpty ||
          referralCode == null ||
          referralCode.trim().isEmpty) {
        throw const ApiException(
          statusCode: 400,
          code: 'HTTP_400',
          message:
              'REFERRAL_AND_PHONE_REQUIRED: New Google accounts require a mobile number and an admin-issued referral code.',
        );
      }
      await register(
        fullName: fullName ?? 'Google Member',
        email: normalizedEmail,
        phone: phone,
        password: 'Google#Auth2026!',
        referralCode: referralCode,
      );
    }
    _loggedIn = true;
    return _user;
  }

  @override
  Future<BwpUser> login({
    required String email,
    required String password,
  }) async {
    _loggedIn = true;
    _user = BwpUser(
      id: _user.id,
      fullName: _user.fullName,
      email: email.trim().toLowerCase(),
      phone: _user.phone,
      kycStatus: _user.kycStatus,
      accountStatus: AccountStatus.active,
      roles: _user.roles,
      createdAt: _user.createdAt,
      updatedAt: DateTime.now(),
    );
    return _user;
  }

  @override
  Future<void> logout() async {
    _loggedIn = false;
  }

  @override
  Future<BwpUser> getMe() async => _user;

  @override
  Future<OtpChallenge> requestOtp({
    required String destination,
    required OtpPurpose purpose,
  }) async {
    const code = '482916';
    _otpCodes['${destination.toLowerCase()}:${purpose.apiValue}'] = code;
    return OtpChallenge(
      challengeId: _uuid.v4(),
      destination: destination.toLowerCase(),
      purpose: purpose.apiValue,
      expiresAt: DateTime.now().add(const Duration(minutes: 10)),
      mockOtpPreview: code,
    );
  }

  @override
  Future<DateTime> verifyOtp({
    required String destination,
    required OtpPurpose purpose,
    required String otpCode,
  }) async {
    final key = '${destination.toLowerCase()}:${purpose.apiValue}';
    final expected = _otpCodes[key];
    if (expected == null || expected != otpCode.trim()) {
      throw const ApiException(
        statusCode: 400,
        code: 'HTTP_400',
        message: 'Invalid OTP code.',
      );
    }
    _otpCodes.remove(key);
    return DateTime.now();
  }

  @override
  Future<ReferralCodeItem> generateReferralCode() async {
    final suffix = _uuid.v4().replaceAll('-', '').substring(0, 8).toUpperCase();
    final created = ReferralCodeItem(
      id: _uuid.v4(),
      userId: _user.id,
      code: 'BWP-$suffix',
      isActive: true,
      createdAt: DateTime.now(),
      redemptionCount: 0,
    );
    _referralCodes.insert(0, created);
    return created;
  }

  @override
  Future<List<ReferralCodeItem>> listMyReferralCodes() async =>
      List.unmodifiable(_referralCodes);

  @override
  Future<ReferralCodeItem> toggleReferralCode({
    required String codeId,
    required bool isActive,
  }) async {
    final idx = _referralCodes.indexWhere((c) => c.id == codeId);
    if (idx < 0) {
      throw const ApiException(
        statusCode: 404,
        code: 'HTTP_404',
        message: 'Referral code not found.',
      );
    }
    final old = _referralCodes[idx];
    final updated = ReferralCodeItem(
      id: old.id,
      userId: old.userId,
      code: old.code,
      isActive: isActive,
      createdAt: old.createdAt,
      redemptionCount: old.redemptionCount,
    );
    _referralCodes[idx] = updated;
    return updated;
  }

  @override
  Future<ReferralRedemptionItem> redeemReferralCode(String code) async {
    final normalized = code.trim().toUpperCase();
    if (_referralCodes.any((c) => c.code == normalized)) {
      throw const ApiException(
        statusCode: 400,
        code: 'HTTP_400',
        message: 'Self-referral is not allowed.',
      );
    }
    if (_hasRedeemedReferral) {
      throw const ApiException(
        statusCode: 409,
        code: 'HTTP_409',
        message: 'User has already redeemed a referral code.',
      );
    }
    _hasRedeemedReferral = true;
    return ReferralRedemptionItem(
      id: _uuid.v4(),
      referralCodeId: _uuid.v4(),
      referredUserId: _user.id,
      redeemedAt: DateTime.now(),
    );
  }

  @override
  Future<KycSubmissionItem> submitKycDocument({
    required KycDocumentType documentType,
    required String documentReference,
  }) async {
    if (_user.kycStatus == KycStatus.approved) {
      throw const ApiException(
        statusCode: 409,
        code: 'HTTP_409',
        message: 'User KYC is already approved.',
      );
    }
    final hasSubmitted =
        _kycSubmissions.any((s) => s.status == KycStatus.submitted);
    if (hasSubmitted) {
      throw const ApiException(
        statusCode: 409,
        code: 'HTTP_409',
        message: 'A KYC submission is already awaiting review.',
      );
    }
    final item = KycSubmissionItem(
      id: _uuid.v4(),
      userId: _user.id,
      documentType: documentType,
      documentReference: documentReference,
      status: KycStatus.submitted,
      submittedAt: DateTime.now(),
    );
    _kycSubmissions.insert(0, item);
    _user = BwpUser(
      id: _user.id,
      fullName: _user.fullName,
      email: _user.email,
      phone: _user.phone,
      kycStatus: KycStatus.submitted,
      accountStatus: _user.accountStatus,
      roles: _user.roles,
      createdAt: _user.createdAt,
      updatedAt: DateTime.now(),
    );
    return item;
  }

  @override
  Future<KycOverview> getKycOverview() async {
    return KycOverview(
      kycStatus: _user.kycStatus,
      submissions: List.unmodifiable(_kycSubmissions),
      reviewEvents: List.unmodifiable(_kycEvents),
    );
  }

  @override
  Future<List<KycSubmissionItem>> listKycQueue({
    KycStatus statusFilter = KycStatus.submitted,
  }) async {
    return _kycSubmissions.where((s) => s.status == statusFilter).toList();
  }

  @override
  Future<KycSubmissionItem> reviewKycSubmission({
    required String submissionId,
    required String action,
    String? remarks,
  }) async {
    final idx = _kycSubmissions.indexWhere((s) => s.id == submissionId);
    if (idx < 0) {
      throw const ApiException(
        statusCode: 404,
        code: 'HTTP_404',
        message: 'KYC submission not found.',
      );
    }
    final old = _kycSubmissions[idx];
    final nextStatus = switch (action) {
      'APPROVE' => KycStatus.approved,
      'REJECT' => KycStatus.rejected,
      _ => KycStatus.correctionRequired,
    };
    final updated = KycSubmissionItem(
      id: old.id,
      userId: old.userId,
      documentType: old.documentType,
      documentReference: old.documentReference,
      status: nextStatus,
      submittedAt: old.submittedAt,
      reviewedAt: DateTime.now(),
    );
    _kycSubmissions[idx] = updated;
    _kycEvents.insert(
      0,
      KycReviewEventItem(
        id: _uuid.v4(),
        submissionId: old.id,
        reviewerUserId: _user.id,
        action: action,
        remarks: remarks,
        createdAt: DateTime.now(),
      ),
    );
    _user = BwpUser(
      id: _user.id,
      fullName: _user.fullName,
      email: _user.email,
      phone: _user.phone,
      kycStatus: nextStatus,
      accountStatus: _user.accountStatus,
      roles: _user.roles,
      createdAt: _user.createdAt,
      updatedAt: DateTime.now(),
    );
    return updated;
  }

  @override
  Future<TransparencySummary> getTransparencySummary() async {
    final breakdowns = _causes.map((c) {
      return CauseFundBreakdown(
        causeId: c.id,
        title: c.title,
        category: c.category,
        collectedPaise: c.collectedPaise,
        utilizedPaise: c.utilizedPaise,
        remainingPaise: c.remainingPaise,
      );
    }).toList();
    final totalCollected =
        breakdowns.fold<int>(0, (s, b) => s + b.collectedPaise);
    final totalUtilized =
        breakdowns.fold<int>(0, (s, b) => s + b.utilizedPaise);
    final reports = _reports.values
        .expand((list) => list)
        .where((r) => r.status == UtilizationReportStatus.verified)
        .toList();
    return TransparencySummary(
      totalCollectedPaise: totalCollected,
      totalUtilizedPaise: totalUtilized,
      totalRemainingPaise:
          totalCollected > totalUtilized ? totalCollected - totalUtilized : 0,
      causeBreakdowns: breakdowns,
      recentVerifiedReports: reports,
    );
  }

  @override
  Future<List<WelfareCause>> listCauses({
    CauseStatus? statusFilter,
    String? category,
    String? locale,
  }) async {
    return _causes.where((c) {
      if (statusFilter != null && c.status != statusFilter) return false;
      if (category != null &&
          category.isNotEmpty &&
          category != 'ALL' &&
          c.category != category.toUpperCase()) {
        return false;
      }
      return true;
    }).toList();
  }

  @override
  Future<CauseDetail> getCauseDetail(String causeId) async {
    final cause = _causes.firstWhere(
      (c) => c.id == causeId,
      orElse: () => throw const ApiException(
        statusCode: 404,
        code: 'HTTP_404',
        message: 'Cause not found.',
      ),
    );
    return CauseDetail(
      cause: cause,
      statusHistory: [
        CauseStatusHistoryItem(
          id: _uuid.v4(),
          causeId: cause.id,
          previousStatus: null,
          newStatus: CauseStatus.active,
          changedBy: cause.organizationUserId,
          remarks: 'Verified and activated for BWP welfare ledger',
          createdAt: cause.createdAt,
        ),
      ],
      utilizationReports: _reports[cause.id] ?? const [],
    );
  }

  @override
  Future<WelfareCause> createCause({
    required String title,
    required String description,
    required String category,
    required int minAllocationPaise,
  }) async {
    final cause = WelfareCause(
      id: _uuid.v4(),
      organizationUserId: _user.id,
      title: title,
      description: description,
      category: category.toUpperCase(),
      status: CauseStatus.active,
      minAllocationPaise: minAllocationPaise,
      createdAt: DateTime.now(),
      updatedAt: DateTime.now(),
      organizationName: _user.fullName,
      organizationLocation: 'Maharashtra',
    );
    _causes.insert(0, cause);
    return cause;
  }

  @override
  Future<UtilizationReportItem> submitUtilizationReport({
    required String causeId,
    required String reportTitle,
    required String description,
    required int amountSpentPaise,
    required String evidenceReference,
  }) async {
    final item = UtilizationReportItem(
      id: _uuid.v4(),
      causeId: causeId,
      reportTitle: reportTitle,
      description: description,
      amountSpentPaise: amountSpentPaise,
      evidenceReference: evidenceReference,
      submittedAt: DateTime.now(),
      status: UtilizationReportStatus.submitted,
    );
    _reports.putIfAbsent(causeId, () => []).insert(0, item);
    return item;
  }

  @override
  Future<UtilizationReportItem> verifyUtilizationReport({
    required String reportId,
    required UtilizationReportStatus status,
  }) async {
    for (final entry in _reports.entries) {
      final idx = entry.value.indexWhere((r) => r.id == reportId);
      if (idx >= 0) {
        final old = entry.value[idx];
        final updated = UtilizationReportItem(
          id: old.id,
          causeId: old.causeId,
          reportTitle: old.reportTitle,
          description: old.description,
          amountSpentPaise: old.amountSpentPaise,
          evidenceReference: old.evidenceReference,
          submittedAt: old.submittedAt,
          verifiedAt: DateTime.now(),
          status: status,
        );
        entry.value[idx] = updated;
        return updated;
      }
    }
    throw const ApiException(
      statusCode: 404,
      code: 'HTTP_404',
      message: 'Utilization report not found.',
    );
  }

  @override
  OrganizationProfile getOrganizationProfile(String organizationUserId) {
    if (organizationUserId == '00000000-0000-4000-8000-000000000202') {
      return const OrganizationProfile(
        userId: '00000000-0000-4000-8000-000000000202',
        name: 'Bodhi Vidya Foundation',
        registrationBadge: 'Trust Reg MH/2018/0419 • 80G Certified',
        location: 'Pune & Aurangabad, Maharashtra',
        focusArea: 'Rural Scholarships, Digital Literacy & Study Kits',
        about:
            'Empowers rural and monastic community students with scholarships, books, and STEM kits with quarterly audited receipts.',
      );
    }
    if (organizationUserId == '00000000-0000-4000-8000-000000000203') {
      return const OrganizationProfile(
        userId: '00000000-0000-4000-8000-000000000203',
        name: 'Maitri Ashram Samiti',
        registrationBadge: 'Section 8 Non-Profit • BWP Tier-1 Audited',
        location: 'Nashik & Bodh Gaya',
        focusArea: 'Senior Vihara Care & Assisted Living',
        about:
            'Provides safe shelter, nutrition, and geriatric care for elderly residents across community viharas.',
      );
    }
    return const OrganizationProfile(
      userId: '00000000-0000-4000-8000-000000000201',
      name: 'Sangha Karuna Trust',
      registrationBadge: '80G & 12A Registered • BWP Core Partner',
      location: 'Nagpur & Wardha, Maharashtra',
      focusArea: 'Monastic Healthcare & Annadaan Seva',
      about:
          'Operates mobile medical camps, cataract surgeries, and daily community nutrition kitchens.',
    );
  }

  @override
  Future<DonationIntentItem> createDonationIntent({
    required String idempotencyKey,
    required List<({String causeId, int amountPaise})> allocations,
    String currency = 'INR',
  }) async {
    if (!_user.isKycApproved) {
      throw const ApiException(
        statusCode: 403,
        code: 'HTTP_403',
        message: 'Approved KYC status is required before donating.',
      );
    }
    final existing =
        _intents.where((i) => i.idempotencyKey == idempotencyKey).firstOrNull;
    if (existing != null) {
      return existing;
    }

    final intentId = _uuid.v4();
    final total = allocations.fold<int>(0, (sum, a) => sum + a.amountPaise);
    final allocModels = allocations
        .map(
          (a) => DonationAllocationItem(
            id: _uuid.v4(),
            donationIntentId: intentId,
            causeId: a.causeId,
            amountPaise: a.amountPaise,
            allocatedAt: DateTime.now(),
          ),
        )
        .toList();

    final created = DonationIntentItem(
      id: intentId,
      userId: _user.id,
      idempotencyKey: idempotencyKey,
      amountPaise: total,
      currency: currency.toUpperCase(),
      status: DonationIntentStatus.created,
      createdAt: DateTime.now(),
      allocations: allocModels,
    );
    _intents.insert(0, created);
    return created;
  }

  @override
  Future<List<DonationIntentItem>> listDonationIntents() async =>
      List.unmodifiable(_intents);

  @override
  Future<DonationIntentItem> getDonationIntentDetail(String intentId) async {
    return _intents.firstWhere(
      (i) => i.id == intentId,
      orElse: () => throw const ApiException(
        statusCode: 404,
        code: 'HTTP_404',
        message: 'Donation intent not found.',
      ),
    );
  }

  @override
  Future<PaymentAttemptItem> createPaymentAttempt({
    required String donationIntentId,
    required PaymentProvider provider,
  }) async {
    final idx = _intents.indexWhere((i) => i.id == donationIntentId);
    if (idx < 0) {
      throw const ApiException(
        statusCode: 404,
        code: 'HTTP_404',
        message: 'Donation intent not found.',
      );
    }
    final intent = _intents[idx];
    _intents[idx] = DonationIntentItem(
      id: intent.id,
      userId: intent.userId,
      idempotencyKey: intent.idempotencyKey,
      amountPaise: intent.amountPaise,
      currency: intent.currency,
      status: DonationIntentStatus.pendingPayment,
      createdAt: intent.createdAt,
      allocations: intent.allocations,
    );

    final orderId = 'order_mock_${_uuid.v4().replaceAll('-', '').substring(0, 12)}';
    final attempt = PaymentAttemptItem(
      id: _uuid.v4(),
      donationIntentId: intent.id,
      provider: provider,
      providerOrderId: orderId,
      amountPaise: intent.amountPaise,
      status: PaymentAttemptStatus.initiated,
      createdAt: DateTime.now(),
      updatedAt: DateTime.now(),
    );
    _attemptsByOrder[orderId] = attempt;
    return attempt;
  }

  @override
  Future<WebhookProcessResult> simulateDevWebhookVerification({
    required PaymentAttemptItem attempt,
    required bool succeed,
  }) async {
    final idx = _intents.indexWhere((i) => i.id == attempt.donationIntentId);
    if (idx >= 0) {
      final old = _intents[idx];
      _intents[idx] = DonationIntentItem(
        id: old.id,
        userId: old.userId,
        idempotencyKey: old.idempotencyKey,
        amountPaise: old.amountPaise,
        currency: old.currency,
        status: succeed
            ? DonationIntentStatus.paid
            : DonationIntentStatus.failed,
        createdAt: old.createdAt,
        allocations: old.allocations,
      );
      if (succeed) {
        for (final alloc in old.allocations) {
          final cIdx = _causes.indexWhere((c) => c.id == alloc.causeId);
          if (cIdx >= 0) {
            final c = _causes[cIdx];
            _causes[cIdx] = c.copyWith(
              collectedPaise: c.collectedPaise + alloc.amountPaise,
            );
          }
        }
      }
    }

    return WebhookProcessResult(
      status: succeed
          ? PaymentAttemptStatus.succeeded
          : PaymentAttemptStatus.failed,
      idempotentReplay: false,
      paymentAttemptId: attempt.id,
      verifiedPaymentId: succeed ? _uuid.v4() : null,
      ledgerEntryId: succeed ? _uuid.v4() : null,
    );
  }

  @override
  Future<RecurringMandateItem> createMandate({
    required PaymentProvider provider,
    required int amountPaise,
    required MandateFrequency frequency,
    DateTime? nextChargeAt,
  }) async {
    if (!_user.isKycApproved) {
      throw const ApiException(
        statusCode: 403,
        code: 'HTTP_403',
        message: 'Approved KYC status is required before creating a mandate.',
      );
    }
    final mandate = RecurringMandateItem(
      id: _uuid.v4(),
      userId: _user.id,
      provider: provider,
      providerMandateId:
          'mnd_${provider.apiValue.toLowerCase()}_${_uuid.v4().substring(0, 8)}',
      amountPaise: amountPaise,
      frequency: frequency,
      status: MandateStatus.active,
      nextChargeAt:
          nextChargeAt ?? DateTime.now().add(const Duration(days: 30)),
      createdAt: DateTime.now(),
    );
    _mandates.insert(0, mandate);
    return mandate;
  }

  @override
  Future<List<RecurringMandateItem>> listMandates() async =>
      List.unmodifiable(_mandates);

  @override
  Future<RecurringMandateItem> updateMandateStatus({
    required String mandateId,
    required MandateStatus newStatus,
  }) async {
    final idx = _mandates.indexWhere((m) => m.id == mandateId);
    if (idx < 0) {
      throw const ApiException(
        statusCode: 404,
        code: 'HTTP_404',
        message: 'Recurring mandate not found.',
      );
    }
    final old = _mandates[idx];
    if (old.status == MandateStatus.cancelled) {
      throw const ApiException(
        statusCode: 409,
        code: 'HTTP_409',
        message: 'Cancelled mandates cannot be reactivated.',
      );
    }
    final updated = RecurringMandateItem(
      id: old.id,
      userId: old.userId,
      provider: old.provider,
      providerMandateId: old.providerMandateId,
      amountPaise: old.amountPaise,
      frequency: old.frequency,
      status: newStatus,
      nextChargeAt: old.nextChargeAt,
      createdAt: old.createdAt,
    );
    _mandates[idx] = updated;
    return updated;
  }
}
