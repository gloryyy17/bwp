import 'package:flutter/material.dart';

import '../../core/models/domain_models.dart';
import '../../core/network/api_client.dart';
import '../../core/network/api_exception.dart';

/// Coordinates M9 (₹1 a Day collective counter and RecurringMandate setup/control).
class DailyGivingController extends ChangeNotifier {
  DailyGivingController({required this.apiClient});

  final BwpApiClient apiClient;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  bool _isMutating = false;
  bool get isMutating => _isMutating;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  String? _infoMessage;
  String? get infoMessage => _infoMessage;

  DailyRupeeStats? _stats;
  DailyRupeeStats? get stats => _stats;

  List<RecurringMandateRecord> _mandates = const [];
  List<RecurringMandateRecord> get mandates => _mandates;

  Future<void> loadDailyGiving({required bool isAuthenticated}) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      _stats = await apiClient.getDailyRupeeStats();
    } on ApiException catch (e) {
      _stats = null;
      _errorMessage = (e.statusCode == 404 || e.statusCode == 501)
          ? '₹1 a Day collective endpoint awaiting backend deployment (HTTP ${e.statusCode}).'
          : e.message;
    }

    if (isAuthenticated) {
      try {
        _mandates = await apiClient.getMyMandates();
      } on ApiException {
        _mandates = const [];
      }
    } else {
      _mandates = const [];
    }

    _isLoading = false;
    notifyListeners();
  }

  Future<bool> createMandate({
    required MandateFrequency frequency,
    required bool isAuthenticated,
    required bool kycApproved,
  }) async {
    if (!isAuthenticated) {
      _errorMessage = 'Please sign in to set up a recurring mandate.';
      notifyListeners();
      return false;
    }
    if (!kycApproved) {
      _errorMessage = 'KYC approval is required before authorizing mandates.';
      notifyListeners();
      return false;
    }

    _isMutating = true;
    _errorMessage = null;
    _infoMessage = null;
    notifyListeners();

    try {
      final created = await apiClient.createRecurringMandate(
        amountPaise: frequency.dailyRupeeAmountPaise,
        frequency: frequency,
      );
      _mandates = [created, ..._mandates];
      _infoMessage = 'Recurring mandate created (${created.status.apiValue}).';
      return true;
    } on ApiException catch (e) {
      _errorMessage = e.message;
      return false;
    } finally {
      _isMutating = false;
      notifyListeners();
    }
  }

  Future<void> updateStatus({
    required String mandateId,
    required MandateStatus newStatus,
  }) async {
    _isMutating = true;
    _errorMessage = null;
    _infoMessage = null;
    notifyListeners();

    try {
      final updated = await apiClient.updateMandateStatus(
        mandateId: mandateId,
        status: newStatus,
      );
      _mandates = _mandates
          .map((m) => m.id == mandateId ? updated : m)
          .toList();
      _infoMessage = 'Mandate updated (${updated.status.apiValue}).';
    } on ApiException catch (e) {
      _errorMessage = e.message;
    } finally {
      _isMutating = false;
      notifyListeners();
    }
  }
}
