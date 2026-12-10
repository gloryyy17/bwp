import 'package:flutter/material.dart';

import '../../core/config/app_config.dart';
import '../../core/models/domain_models.dart';
import '../../core/network/api_client.dart';
import '../../core/network/api_exception.dart';
import '../../core/storage/secure_token_storage.dart';

/// Coordinates donor authentication, OTP verification, referral code redemption,
/// and KYC submission/status checks against Person A/B backend APIs.
class AuthController extends ChangeNotifier {
  AuthController({
    required this.config,
    required this.apiClient,
    required this.tokenStorage,
  });

  final AppConfig config;
  final BwpApiClient apiClient;
  final TokenStorage tokenStorage;

  UserProfile? _currentUser;
  UserProfile? get currentUser => _currentUser;

  bool get isAuthenticated => _currentUser != null;

  bool _isBusy = false;
  bool get isBusy => _isBusy;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  String? _infoMessage;
  String? get infoMessage => _infoMessage;

  String? _pendingOtpDestination;
  String? get pendingOtpDestination => _pendingOtpDestination;

  OtpPurpose _pendingOtpPurpose = OtpPurpose.emailVerification;
  OtpPurpose get pendingOtpPurpose => _pendingOtpPurpose;

  KycStatusPayload? _kycStatus;
  KycStatusPayload? get kycStatus => _kycStatus;

  List<KycSubmissionRecord> _kycSubmissions = const [];
  List<KycSubmissionRecord> get kycSubmissions => _kycSubmissions;

  void clearMessages() {
    _errorMessage = null;
    _infoMessage = null;
    notifyListeners();
  }

  /// Restores an authenticated session if an access token is stored securely.
  Future<void> restoreSession() async {
    final token = await tokenStorage.readAccessToken();
    if (token == null || token.isEmpty) {
      await refreshKycStatus();
      return;
    }

    _setBusy(true);
    try {
      _currentUser = await apiClient.getCurrentUser();
      await refreshKycStatus();
    } on ApiException {
      await tokenStorage.clearTokens();
      _currentUser = null;
      await refreshKycStatus();
    } finally {
      _setBusy(false);
    }
  }

  Future<bool> register({
    required String fullName,
    required String email,
    required String password,
    String? phone,
    String? referralCode,
  }) async {
    _setBusy(true);
    _errorMessage = null;
    _infoMessage = null;
    try {
      final session = await apiClient.register(
        fullName: fullName.trim(),
        email: email.trim(),
        password: password,
        phone: phone?.trim(),
        referralCode: referralCode?.trim(),
      );
      return await _handleAuthSession(
        session,
        fallbackDestination: email.trim(),
        fallbackPurpose: OtpPurpose.emailVerification,
      );
    } on ApiException catch (e) {
      _errorMessage = _formatBackendError(e);
      return false;
    } finally {
      _setBusy(false);
    }
  }

  Future<bool> login({
    required String email,
    required String password,
  }) async {
    _setBusy(true);
    _errorMessage = null;
    _infoMessage = null;
    try {
      final session = await apiClient.login(
        email: email.trim(),
        password: password,
      );
      return await _handleAuthSession(
        session,
        fallbackDestination: email.trim(),
        fallbackPurpose: OtpPurpose.loginMfa,
      );
    } on ApiException catch (e) {
      _errorMessage = _formatBackendError(e);
      return false;
    } finally {
      _setBusy(false);
    }
  }

  Future<bool> _handleAuthSession(
    AuthSession session, {
    required String fallbackDestination,
    required OtpPurpose fallbackPurpose,
  }) async {
    if (session.requiresOtp) {
      _pendingOtpDestination = session.otpDestination ?? fallbackDestination;
      _pendingOtpPurpose = OtpPurpose.values.firstWhere(
        (p) => p.apiValue == session.otpPurpose,
        orElse: () => fallbackPurpose,
      );
      _infoMessage = 'Verification OTP sent to $_pendingOtpDestination.';
      return true;
    }

    if (session.accessToken.isNotEmpty) {
      await tokenStorage.saveTokens(
        accessToken: session.accessToken,
        refreshToken: session.refreshToken,
      );
    }
    _currentUser = session.user;
    _pendingOtpDestination = null;
    await refreshKycStatus();
    return true;
  }

  Future<bool> requestOtp({
    required String destination,
    required OtpPurpose purpose,
  }) async {
    _setBusy(true);
    _errorMessage = null;
    _infoMessage = null;
    try {
      final challenge = await apiClient.requestOtp(
        destination: destination.trim(),
        purpose: purpose,
      );
      _pendingOtpDestination = challenge.destination;
      _pendingOtpPurpose = purpose;
      _infoMessage = challenge.message ??
          'OTP sent to ${challenge.destination} (expires in ${challenge.expiresInSeconds}s).';
      return true;
    } on ApiException catch (e) {
      _errorMessage = _formatBackendError(e);
      return false;
    } finally {
      _setBusy(false);
    }
  }

  Future<bool> verifyOtp(String otpCode) async {
    final destination = _pendingOtpDestination;
    if (destination == null || destination.isEmpty) {
      _errorMessage = 'No pending OTP challenge.';
      notifyListeners();
      return false;
    }

    _setBusy(true);
    _errorMessage = null;
    _infoMessage = null;
    try {
      final session = await apiClient.verifyOtp(
        destination: destination,
        otpCode: otpCode.trim(),
        purpose: _pendingOtpPurpose,
      );
      await tokenStorage.saveTokens(
        accessToken: session.accessToken,
        refreshToken: session.refreshToken,
      );
      _currentUser = session.user;
      _pendingOtpDestination = null;
      _infoMessage = 'OTP verified successfully.';
      await refreshKycStatus();
      return true;
    } on ApiException catch (e) {
      _errorMessage = _formatBackendError(e);
      return false;
    } finally {
      _setBusy(false);
    }
  }

  Future<bool> redeemReferralCode(String code) async {
    _setBusy(true);
    _errorMessage = null;
    _infoMessage = null;
    try {
      final result = await apiClient.redeemReferralCode(code.trim());
      _infoMessage =
          result.message ?? 'Referral code ${result.code} applied successfully.';
      return result.redeemed;
    } on ApiException catch (e) {
      _errorMessage = _formatBackendError(e);
      return false;
    } finally {
      _setBusy(false);
    }
  }

  Future<bool> submitKyc({
    required KycDocumentType documentType,
    required String documentReference,
  }) async {
    _setBusy(true);
    _errorMessage = null;
    _infoMessage = null;
    try {
      final submission = await apiClient.submitKyc(
        documentType: documentType,
        documentReference: documentReference.trim(),
      );
      _kycSubmissions = [submission, ..._kycSubmissions];
      _kycStatus = KycStatusPayload(
        kycStatus: submission.status,
        canDonate: submission.status == KycStatus.approved,
      );
      _infoMessage = 'KYC submitted (${submission.status.apiValue}).';
      return true;
    } on ApiException catch (e) {
      _errorMessage = _formatBackendError(e);
      return false;
    } finally {
      _setBusy(false);
    }
  }

  Future<void> refreshKycStatus() async {
    try {
      _kycStatus = await apiClient.getKycStatus(
        useMockContract: config.mockMode && !isAuthenticated,
      );
      if (isAuthenticated) {
        _kycSubmissions = await apiClient.getMyKycSubmissions();
      }
      notifyListeners();
    } on ApiException catch (e) {
      _errorMessage = _formatBackendError(e);
      notifyListeners();
    }
  }

  Future<void> signOut() async {
    _setBusy(true);
    try {
      final refreshToken = await tokenStorage.readRefreshToken();
      await apiClient.logout(refreshToken: refreshToken);
    } finally {
      await tokenStorage.clearTokens();
      _currentUser = null;
      _pendingOtpDestination = null;
      _kycSubmissions = const [];
      _infoMessage = null;
      _errorMessage = null;
      await refreshKycStatus();
      _setBusy(false);
    }
  }

  String _formatBackendError(ApiException error) {
    if (error.statusCode == 404 || error.statusCode == 501) {
      return '${error.message} (Backend endpoint not yet enabled on server — HTTP ${error.statusCode}).';
    }
    return error.message;
  }

  void _setBusy(bool value) {
    _isBusy = value;
    notifyListeners();
  }
}
