import 'package:flutter/material.dart';

import '../../core/models/domain_models.dart';
import '../../core/network/api_client.dart';
import '../../core/network/api_exception.dart';

/// Loads public fund totals (collected, utilized, remaining) and published
/// utilization reports from Person A's backend without fabricating totals.
class TransparencyController extends ChangeNotifier {
  TransparencyController({required this.apiClient});

  final BwpApiClient apiClient;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  String? _summaryError;
  String? get summaryError => _summaryError;

  TransparencySummary? _summary;
  TransparencySummary? get summary => _summary;

  List<UtilizationReportItem> _reports = const [];
  List<UtilizationReportItem> get reports => _reports;

  Future<void> loadTransparencyData() async {
    _isLoading = true;
    _summaryError = null;
    notifyListeners();

    try {
      _summary = await apiClient.getTransparencySummary();
    } on ApiException catch (e) {
      _summary = null;
      _summaryError = (e.statusCode == 404 || e.statusCode == 501)
          ? 'Public ledger summary endpoint is awaiting backend deployment (HTTP ${e.statusCode}).'
          : e.message;
    }

    try {
      _reports = await apiClient.getPublishedUtilizationReports();
    } on ApiException {
      _reports = const [];
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }
}
