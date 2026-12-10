import 'package:flutter/material.dart';
import 'package:uuid/uuid.dart';

import '../../core/config/app_config.dart';
import '../../core/constants/currency_formatter.dart';
import '../../core/models/domain_models.dart';
import '../../core/network/api_client.dart';
import '../../core/network/api_exception.dart';

/// Manages cause-allocated donation previews (`MOCK_MODE`) and live
/// idempotent UPI/gateway donation creation & server-side verification.
class DonationController extends ChangeNotifier {
  DonationController({
    required this.config,
    required this.apiClient,
  });

  final AppConfig config;
  final BwpApiClient apiClient;

  bool _isBusy = false;
  bool get isBusy => _isBusy;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  DonationPreviewResponse? _previewResponse;
  DonationPreviewResponse? get previewResponse => _previewResponse;

  DonationIntentRecord? _activeIntent;
  DonationIntentRecord? get activeIntent => _activeIntent;

  String? _currentIdempotencyKey;

  void resetFlow() {
    _errorMessage = null;
    _previewResponse = null;
    _activeIntent = null;
    _currentIdempotencyKey = null;
    notifyListeners();
  }

  String? validateAmount({
    required CauseItem cause,
    required int? rupees,
  }) {
    if (rupees == null || rupees <= 0) {
      return 'Enter a valid whole rupee amount.';
    }
    final paise = rupees * 100;
    if (paise < cause.minAllocationPaise) {
      return 'Minimum allocation for this cause is ${CurrencyFormatter.formatPaise(cause.minAllocationPaise)}.';
    }
    return null;
  }

  Future<bool> submitPreview({
    required CauseItem cause,
    required int rupees,
  }) async {
    final validation = validateAmount(cause: cause, rupees: rupees);
    if (validation != null) {
      _errorMessage = validation;
      _previewResponse = null;
      notifyListeners();
      return false;
    }

    _setBusy(true);
    _errorMessage = null;
    _previewResponse = null;
    try {
      _previewResponse = await apiClient.previewMockDonation(
        causeId: cause.id,
        amountPaise: rupees * 100,
      );
      return true;
    } on ApiException catch (e) {
      _errorMessage = e.message;
      return false;
    } finally {
      _setBusy(false);
    }
  }

  Future<DonationIntentRecord?> initiateLiveDonation({
    required CauseItem cause,
    required int rupees,
    required bool kycApproved,
  }) async {
    if (!kycApproved) {
      _errorMessage = 'KYC approval is required before initiating payment.';
      notifyListeners();
      return null;
    }

    final validation = validateAmount(cause: cause, rupees: rupees);
    if (validation != null) {
      _errorMessage = validation;
      notifyListeners();
      return null;
    }

    _currentIdempotencyKey ??= const Uuid().v4();
    _setBusy(true);
    _errorMessage = null;
    try {
      final intent = await apiClient.createDonationIntent(
        causeId: cause.id,
        amountPaise: rupees * 100,
        idempotencyKey: _currentIdempotencyKey!,
      );
      _activeIntent = intent;
      return intent;
    } on ApiException catch (e) {
      _errorMessage = e.message;
      return null;
    } finally {
      _setBusy(false);
    }
  }

  /// Queries backend cryptographic/webhook verification; never assumes success.
  Future<DonationIntentRecord?> verifyActivePayment({
    String? providerPaymentId,
  }) async {
    final intent = _activeIntent;
    if (intent == null) return null;

    _setBusy(true);
    _errorMessage = null;
    try {
      final verified = await apiClient.verifyDonationPayment(
        donationIntentId: intent.id,
        providerPaymentId: providerPaymentId,
      );
      _activeIntent = verified;
      if (verified.isVerifiedPaid) {
        _currentIdempotencyKey = null;
      }
      return verified;
    } on ApiException catch (e) {
      _errorMessage = e.message;
      return null;
    } finally {
      _setBusy(false);
    }
  }

  void _setBusy(bool value) {
    _isBusy = value;
    notifyListeners();
  }
}
