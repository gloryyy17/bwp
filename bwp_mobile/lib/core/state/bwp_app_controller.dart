import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../config/app_config.dart';
import '../l10n/app_localizations.dart';
import '../models/bwp_models.dart';
import '../network/api_client.dart';
import '../network/server_discovery.dart';
import '../platform/android_platform_bridge.dart';
import '../services/bwp_repository.dart';
import '../services/dev_mock_bwp_repository.dart';
import '../services/live_bwp_repository.dart';
import '../storage/secure_storage.dart';

class BwpAppController extends ChangeNotifier with WidgetsBindingObserver {
  BwpAppController({
    required this.config,
    required this.tokenStorage,
    required this.platformBridge,
    BwpRepository? repositoryOverride,
  }) : _repositoryOverride = repositoryOverride {
    _apiClient = BwpApiClient(
      baseUrl: config.apiBaseUrl,
      tokenStorage: tokenStorage,
      onSessionExpired: _handleSessionExpired,
      onDiscoverServer:
          repositoryOverride == null ? _discoverAndSaveServer : null,
    );
    _liveRepo = LiveBwpRepository(
      apiClient: _apiClient,
      tokenStorage: tokenStorage,
      config: config,
    );
    _devMockRepo = DevMockBwpRepository();
    if (_repositoryOverride == null) {
      WidgetsBinding.instance.addObserver(this);
    }
  }

  final AppConfig config;
  final SecureTokenStorage tokenStorage;
  final AndroidPlatformBridge platformBridge;
  final BwpRepository? _repositoryOverride;

  Timer? _autoSyncTimer;
  bool _isSyncInFlight = false;

  late final BwpApiClient _apiClient;
  late final LiveBwpRepository _liveRepo;
  late final DevMockBwpRepository _devMockRepo;

  bool _useDevMockMode = false;
  bool _isInitializing = true;
  bool _isBusy = false;
  bool _isOffline = false;
  String? _errorMessage;

  ThemeMode _themeMode = ThemeMode.light;
  BwpLanguage _language = BwpLanguage.en;
  String _customApiUrl = '';
  String _customUpiVpa = '';

  BwpUser? _user;
  KycOverview? _kycOverview;
  TransparencySummary? _transparencySummary;
  List<WelfareCause> _causes = const [];
  final Map<String, CauseDetail> _causeDetailsCache = {};
  List<DonationIntentItem> _donations = const [];
  List<RecurringMandateItem> _mandates = const [];
  List<ReferralCodeItem> _referralCodes = const [];
  final List<BwpNotificationItem> _notifications = [];

  // Multi-cause basket: causeId -> amount in paise
  final Map<String, int> _basketPaise = {};
  String _selectedCategoryFilter = 'ALL';

  // ₹1/day Seva local check-in days (ISO date YYYY-MM-DD)
  final Set<String> _sevaCheckInDates = {};

  BwpRepository get repo {
    if (_repositoryOverride != null) return _repositoryOverride;
    if (config.allowDevMockTools && _useDevMockMode) {
      return _devMockRepo;
    }
    return _liveRepo;
  }

  bool get isDevMockActive => repo.isDevMock;
  bool get isInitializing => _isInitializing;
  bool get isBusy => _isBusy;
  bool get isOffline => _isOffline;
  String? get errorMessage => _errorMessage;
  bool get isAuthenticated => _user != null;

  ThemeMode get themeMode => _themeMode;
  BwpLanguage get language => _language;
  String get activeApiUrl =>
      _customApiUrl.isNotEmpty ? _customApiUrl : config.apiBaseUrl;
  String? resolveMediaUrl(String? rawUrl) {
    final trimmed = rawUrl?.trim() ?? '';
    if (trimmed.isEmpty) return null;
    if (trimmed.startsWith('http://') || trimmed.startsWith('https://')) {
      return trimmed;
    }
    final base = activeApiUrl.replaceAll(RegExp(r'/+$'), '');
    final path = trimmed.startsWith('/') ? trimmed : '/$trimmed';
    return '$base$path';
  }
  String get activeUpiVpa =>
      _customUpiVpa.isNotEmpty ? _customUpiVpa : config.upiVpa;

  BwpUser? get user => _user;
  KycOverview? get kycOverview => _kycOverview;
  TransparencySummary? get transparencySummary => _transparencySummary;
  List<WelfareCause> get causes => _causes;
  List<DonationIntentItem> get donations => _donations;
  List<RecurringMandateItem> get mandates => _mandates;
  List<ReferralCodeItem> get referralCodes => _referralCodes;
  List<BwpNotificationItem> get notifications => List.unmodifiable(_notifications);
  int get unreadNotificationCount =>
      _notifications.where((n) => !n.isRead).length;

  Map<String, int> get basketPaise => Map.unmodifiable(_basketPaise);
  int get basketTotalPaise =>
      _basketPaise.values.fold<int>(0, (sum, value) => sum + value);
  String get selectedCategoryFilter => _selectedCategoryFilter;

  void setCategoryFilter(String category) {
    _selectedCategoryFilter = category;
    notifyListeners();
  }

  void prepareCauseDonation(WelfareCause cause) {
    final amount =
        cause.minAllocationPaise > 50100 ? cause.minAllocationPaise : 50100;
    _basketPaise[cause.id] = amount;
    notifyListeners();
  }

  Set<String> get sevaCheckInDates => Set.unmodifiable(_sevaCheckInDates);
  int get sevaStreakDays => _sevaCheckInDates.length;

  /// Aggregate public/dashboard statistics derived strictly from verified data.
  int get totalCollectedPaise {
    if (_transparencySummary != null) {
      return _transparencySummary!.totalCollectedPaise;
    }
    final fromCauses =
        _causes.fold<int>(0, (sum, c) => sum + c.collectedPaise);
    final fromPaidIntents = _donations
        .where((d) => d.status == DonationIntentStatus.paid)
        .fold<int>(0, (sum, d) => sum + d.amountPaise);
    return fromCauses > 0 ? fromCauses : fromPaidIntents;
  }

  int get totalUtilizedPaise {
    if (_transparencySummary != null) {
      return _transparencySummary!.totalUtilizedPaise;
    }
    var total = 0;
    for (final c in _causes) {
      total += c.utilizedPaise;
    }
    if (total == 0) {
      for (final detail in _causeDetailsCache.values) {
        total += detail.utilizationReports
            .where((r) => r.status == UtilizationReportStatus.verified)
            .fold<int>(0, (s, r) => s + r.amountSpentPaise);
      }
    }
    return total;
  }

  int get totalRemainingPaise => totalCollectedPaise > totalUtilizedPaise
      ? totalCollectedPaise - totalUtilizedPaise
      : 0;

  Future<void> initialize() async {
    _isInitializing = true;
    notifyListeners();

    try {
      final prefs = await SharedPreferences.getInstance();
      final themeRaw = prefs.getString('bwp_theme_mode_v2');
      _themeMode = switch (themeRaw) {
        'dark' => ThemeMode.dark,
        'system' => ThemeMode.system,
        _ => ThemeMode.light,
      };
      _language = BwpLanguage.fromCode(prefs.getString('bwp_language'));
      final savedApi = prefs.getString('bwp_api_url') ?? '';
      _customApiUrl = (savedApi == 'http://192.168.29.175:8000' ||
              savedApi == 'http://192.168.1.15:8000' ||
              savedApi == 'http://192.168.1.31:8000')
          ? ''
          : savedApi;
      _customUpiVpa = prefs.getString('bwp_upi_vpa') ?? '';
      if (_customApiUrl.isNotEmpty) {
        _apiClient.updateBaseUrl(_customApiUrl);
      }
      if (_repositoryOverride == null &&
          ServerDiscovery.isLocalOrPrivateUrl(activeApiUrl)) {
        unawaited(_proactiveDiscoverIfLocal());
      }
      if (config.allowDevMockTools) {
        _useDevMockMode = prefs.getBool('bwp_dev_mock_mode') ?? false;
      }
      final savedCheckIns = prefs.getStringList('bwp_seva_checkins') ?? const [];
      _sevaCheckInDates.addAll(savedCheckIns);

      if (await repo.hasStoredSession()) {
        try {
          _user = await repo.getMe();
          await refreshAllData();
        } on ApiException catch (e) {
          if (e.isNetworkError) {
            _isOffline = true;
          } else {
            await tokenStorage.clearAll();
            _user = null;
          }
        }
      }
    } finally {
      _isInitializing = false;
      _startAutoSyncIfLive();
      notifyListeners();
    }
  }

  void _startAutoSyncIfLive() {
    if (_repositoryOverride != null) return;
    _autoSyncTimer?.cancel();
    _autoSyncTimer = Timer.periodic(
      const Duration(seconds: 12),
      (_) => unawaited(_silentSync()),
    );
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      unawaited(_silentSync());
    }
  }

  Future<void> _silentSync() async {
    if (_isSyncInFlight || _isBusy || isDevMockActive) return;
    _isSyncInFlight = true;
    try {
      await refreshAllData();
    } catch (_) {
      // Background sync silently ignores transient glitches.
    } finally {
      _isSyncInFlight = false;
    }
  }

  @override
  void dispose() {
    _autoSyncTimer?.cancel();
    if (_repositoryOverride == null) {
      WidgetsBinding.instance.removeObserver(this);
    }
    super.dispose();
  }

  Future<void> setThemeMode(ThemeMode mode) async {
    _themeMode = mode;
    notifyListeners();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(
      'bwp_theme_mode_v2',
      switch (mode) {
        ThemeMode.light => 'light',
        ThemeMode.dark => 'dark',
        ThemeMode.system => 'system',
      },
    );
  }

  Future<void> setLanguage(BwpLanguage language) async {
    _language = language;
    notifyListeners();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('bwp_language', language.code);
    if (_repositoryOverride == null) {
      unawaited(_silentSync());
    }
  }

  Future<void> setApiBaseUrl(String url) async {
    final cleaned = url.trim();
    _customApiUrl = cleaned;
    _apiClient.updateBaseUrl(cleaned.isEmpty ? config.apiBaseUrl : cleaned);
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('bwp_api_url', cleaned);
    notifyListeners();
  }

  Future<void> setUpiVpa(String vpa) async {
    final cleaned = vpa.trim();
    _customUpiVpa = cleaned;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('bwp_upi_vpa', cleaned);
    notifyListeners();
  }

  Future<bool> checkBackendHealth() => repo.checkBackendHealth();

  Future<String?> autoDiscoverBackendUrl() => _discoverAndSaveServer();

  Future<void> _proactiveDiscoverIfLocal() async {
    if (await ServerDiscovery.verifyBwpHealth(activeApiUrl)) return;
    await _discoverAndSaveServer();
  }

  Future<String?> _discoverAndSaveServer() async {
    if (_repositoryOverride != null) return null;
    final discovered = await ServerDiscovery.discover(
      currentUrl: activeApiUrl,
    );
    if (discovered != null && discovered.isNotEmpty) {
      await setApiBaseUrl(discovered);
    }
    return discovered;
  }

  Future<void> setDevMockMode(bool enabled) async {
    if (!config.allowDevMockTools) return;
    _useDevMockMode = enabled;
    _user = null;
    _kycOverview = null;
    _causes = const [];
    _donations = const [];
    _mandates = const [];
    _referralCodes = const [];
    _isOffline = false;
    _errorMessage = null;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool('bwp_dev_mock_mode', enabled);
    notifyListeners();
  }

  Future<bool> login({
    required String email,
    required String password,
  }) async {
    return (await _runGuarded(() async {
          _user = await repo.login(email: email, password: password);
          _addNotification(
            title: 'Welcome back, ${_user!.fullName}',
            body: 'Session authenticated securely via BWP JWT vault.',
            category: 'AUTH',
          );
          await refreshAllData();
          return true;
        })) ??
        false;
  }

  Future<bool> register({
    required String fullName,
    required String email,
    required String phone,
    required String password,
    required String referralCode,
  }) async {
    return (await _runGuarded(() async {
          await repo.register(
            fullName: fullName,
            email: email,
            phone: phone,
            password: password,
            referralCode: referralCode,
          );
          _user = await repo.login(email: email, password: password);
          _addNotification(
            title: 'Welcome to BWP!',
            body: 'Verify your email/phone via OTP and submit KYC for Admin approval.',
            category: 'ONBOARDING',
          );
          await refreshAllData();
          return true;
        })) ??
        false;
  }

  Future<bool> signInWithGoogle({
    String? idToken,
    String? email,
    String? fullName,
    String? phone,
    String? referralCode,
  }) async {
    return (await _runGuarded(() async {
          _user = await repo.signInWithGoogle(
            idToken: idToken,
            email: email,
            fullName: fullName,
            phone: phone,
            referralCode: referralCode,
          );
          _addNotification(
            title: 'Signed in with Google',
            body: 'Authenticated as ${_user!.email}.',
            category: 'AUTH',
          );
          await refreshAllData();
          return true;
        })) ??
        false;
  }

  Future<void> logout() async {
    await repo.logout();
    _user = null;
    _kycOverview = null;
    _donations = const [];
    _mandates = const [];
    _referralCodes = const [];
    _basketPaise.clear();
    notifyListeners();
  }

  Future<OtpChallenge?> requestOtp({
    required String destination,
    required OtpPurpose purpose,
  }) async {
    return _runGuarded(() async {
      return repo.requestOtp(destination: destination, purpose: purpose);
    });
  }

  Future<bool> verifyOtp({
    required String destination,
    required OtpPurpose purpose,
    required String otpCode,
  }) async {
    return (await _runGuarded(() async {
          await repo.verifyOtp(
            destination: destination,
            purpose: purpose,
            otpCode: otpCode,
          );
          _addNotification(
            title: 'OTP Verified',
            body: '${purpose.label} completed for $destination.',
            category: 'SECURITY',
          );
          return true;
        })) ??
        false;
  }

  Future<void> refreshAllData() async {
    _isOffline = false;
    _errorMessage = null;
    try {
      final results = await Future.wait<dynamic>([
        repo.listCauses(locale: _language.code),
        repo.getTransparencySummary().then<TransparencySummary?>((v) => v).catchError((_) => null),
        if (_user != null) repo.getMe(),
        if (_user != null) repo.getKycOverview(),
        if (_user != null) repo.listDonationIntents(),
        if (_user != null) repo.listMandates(),
        if (_user != null) repo.listMyReferralCodes(),
      ]);

      _causes = results[0] as List<WelfareCause>;
      _transparencySummary = results[1] as TransparencySummary?;
      if (_user != null) {
        _user = results[2] as BwpUser;
        _kycOverview = results[3] as KycOverview;
        _donations = results[4] as List<DonationIntentItem>;
        _mandates = results[5] as List<RecurringMandateItem>;
        _referralCodes = results[6] as List<ReferralCodeItem>;
      }
    } on ApiException catch (e) {
      _errorMessage = e.message;
      _isOffline = e.isNetworkError;
    }
    notifyListeners();
  }

  Future<CauseDetail?> loadCauseDetail(String causeId) async {
    try {
      final detail = await repo.getCauseDetail(causeId);
      _causeDetailsCache[causeId] = detail;
      notifyListeners();
      return detail;
    } on ApiException catch (e) {
      _errorMessage = e.message;
      _isOffline = e.isNetworkError;
      notifyListeners();
      return null;
    }
  }

  CauseDetail? cachedCauseDetail(String causeId) => _causeDetailsCache[causeId];

  Future<bool> submitKyc({
    required KycDocumentType documentType,
    required String documentReference,
    Uint8List? fileBytes,
    String? contentType,
  }) async {
    return (await _runGuarded(() async {
          await repo.submitKycDocument(
            documentType: documentType,
            documentReference: documentReference,
            fileBytes: fileBytes,
            contentType: contentType,
          );
          _user = await repo.getMe();
          _kycOverview = await repo.getKycOverview();
          _addNotification(
            title: 'KYC Submitted',
            body:
                '${documentType.label} sent for confidential reviewer verification.',
            category: 'KYC',
          );
          return true;
        })) ??
        false;
  }

  Future<bool> reviewKyc({
    required String submissionId,
    required String action,
    String? remarks,
  }) async {
    return (await _runGuarded(() async {
          await repo.reviewKycSubmission(
            submissionId: submissionId,
            action: action,
            remarks: remarks,
          );
          _user = await repo.getMe();
          _kycOverview = await repo.getKycOverview();
          _addNotification(
            title: 'KYC Decision Recorded',
            body: 'Submission updated with decision: $action.',
            category: 'KYC',
          );
          return true;
        })) ??
        false;
  }

  Future<ReferralCodeItem?> generateReferralCode() async {
    return _runGuarded(() async {
      final created = await repo.generateReferralCode();
      _referralCodes = await repo.listMyReferralCodes();
      return created;
    });
  }

  Future<bool> toggleReferralCode(ReferralCodeItem item) async {
    return (await _runGuarded(() async {
          await repo.toggleReferralCode(
            codeId: item.id,
            isActive: !item.isActive,
          );
          _referralCodes = await repo.listMyReferralCodes();
          return true;
        })) ??
        false;
  }

  Future<bool> redeemReferralCode(String code) async {
    return (await _runGuarded(() async {
          await repo.redeemReferralCode(code);
          _addNotification(
            title: 'Referral Redeemed',
            body:
                'Successfully joined via BWP referral code ${code.toUpperCase()}.',
            category: 'REFERRAL',
          );
          return true;
        })) ??
        false;
  }

  // Multi-cause basket helpers
  void setCauseAllocation(String causeId, int amountPaise) {
    if (amountPaise <= 0) {
      _basketPaise.remove(causeId);
    } else {
      _basketPaise[causeId] = amountPaise;
    }
    notifyListeners();
  }

  void clearBasket() {
    _basketPaise.clear();
    notifyListeners();
  }

  Future<DonationIntentItem?> createDonationIntent({
    required String idempotencyKey,
    required List<({String causeId, int amountPaise})> allocations,
  }) async {
    return _runGuarded(() async {
      final intent = await repo.createDonationIntent(
        idempotencyKey: idempotencyKey,
        allocations: allocations,
      );
      _donations = await repo.listDonationIntents();
      _basketPaise.clear();
      return intent;
    });
  }

  Future<PaymentAttemptItem?> createPaymentAttempt({
    required String donationIntentId,
    required PaymentProvider provider,
  }) async {
    return _runGuarded(() async {
      return repo.createPaymentAttempt(
        donationIntentId: donationIntentId,
        provider: provider,
      );
    });
  }

  Future<DonationIntentItem?> verifyPaymentStatusOnServer(String intentId) async {
    return _runGuarded(() async {
      final updated = await repo.getDonationIntentDetail(intentId);
      _donations = await repo.listDonationIntents();
      if (updated.status == DonationIntentStatus.paid) {
        _addNotification(
          title: 'Donation Verified',
          body: 'Your donation receipt is ready in My Giving.',
          category: 'DONATION',
        );
      }
      return updated;
    });
  }

  Future<WebhookProcessResult?> simulateDevWebhook({
    required PaymentAttemptItem attempt,
    required bool succeed,
  }) async {
    return _runGuarded(() async {
      final res = await repo.simulateDevWebhookVerification(
        attempt: attempt,
        succeed: succeed,
      );
      _donations = await repo.listDonationIntents();
      _causes = await repo.listCauses();
      if (succeed) {
        _addNotification(
          title: 'Payment Verified (Dev Webhook)',
          body: 'Ledger entry ${res.ledgerEntryId ?? ''} posted.',
          category: 'DONATION',
        );
      }
      return res;
    });
  }

  Future<RecurringMandateItem?> createMandate({
    required PaymentProvider provider,
    required int amountPaise,
    required MandateFrequency frequency,
  }) async {
    return _runGuarded(() async {
      final mandate = await repo.createMandate(
        provider: provider,
        amountPaise: amountPaise,
        frequency: frequency,
      );
      _mandates = await repo.listMandates();
      _addNotification(
        title: 'Recurring Seva Activated',
        body: '${frequency.label} mandate created for your welfare pledge.',
        category: 'MANDATE',
      );
      return mandate;
    });
  }

  Future<bool> updateMandateStatus({
    required String mandateId,
    required MandateStatus newStatus,
  }) async {
    return (await _runGuarded(() async {
          await repo.updateMandateStatus(
            mandateId: mandateId,
            newStatus: newStatus,
          );
          _mandates = await repo.listMandates();
          return true;
        })) ??
        false;
  }

  Future<void> markTodaySevaCheckedIn() async {
    final now = DateTime.now();
    final key =
        '${now.year}-${now.month.toString().padLeft(2, '0')}-${now.day.toString().padLeft(2, '0')}';
    _sevaCheckInDates.add(key);
    notifyListeners();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setStringList('bwp_seva_checkins', _sevaCheckInDates.toList());
  }

  void markAllNotificationsRead() {
    for (var i = 0; i < _notifications.length; i++) {
      _notifications[i] = _notifications[i].copyWith(isRead: true);
    }
    notifyListeners();
  }

  void clearError() {
    _errorMessage = null;
    notifyListeners();
  }

  void _addNotification({
    required String title,
    required String body,
    required String category,
  }) {
    _notifications.insert(
      0,
      BwpNotificationItem(
        id: DateTime.now().microsecondsSinceEpoch.toString(),
        title: title,
        body: body,
        timestamp: DateTime.now(),
        category: category,
      ),
    );
  }

  void _handleSessionExpired() {
    _user = null;
    _errorMessage = 'Your session expired. Please sign in again.';
    notifyListeners();
  }

  Future<T?> _runGuarded<T>(Future<T> Function() action) async {
    _isBusy = true;
    _errorMessage = null;
    _isOffline = false;
    notifyListeners();
    try {
      return await action();
    } on ApiException catch (e) {
      _errorMessage = e.message;
      _isOffline = e.isNetworkError;
      return null;
    } catch (e) {
      _errorMessage = e.toString();
      return null;
    } finally {
      _isBusy = false;
      notifyListeners();
    }
  }
}
