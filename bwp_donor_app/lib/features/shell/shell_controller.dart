import 'package:flutter/material.dart';

import '../../core/config/app_config.dart';
import '../../core/models/domain_models.dart';
import '../../core/network/api_client.dart';
import '../../core/network/api_exception.dart';

/// Shared application state for the donor shell: tab selection, backend health,
/// causes catalog, KYC contract status, and selected cause for donation.
class BwpShellController extends ChangeNotifier {
  BwpShellController({
    required this.config,
    required this.apiClient,
  });

  final AppConfig config;
  final BwpApiClient apiClient;

  int _currentTabIndex = 0;
  int get currentTabIndex => _currentTabIndex;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  bool? _backendReachable;
  bool? get backendReachable => _backendReachable;

  MockModeStatus? _mockStatus;
  MockModeStatus? get mockStatus => _mockStatus;

  List<CauseItem> _causes = const [];
  List<CauseItem> get causes => _causes;

  KycStatusPayload? _kycStatus;
  KycStatusPayload? get kycStatus => _kycStatus;

  CauseItem? _selectedCauseForDonation;
  CauseItem? get selectedCauseForDonation => _selectedCauseForDonation;

  String? _selectedCategoryFilter;
  String? get selectedCategoryFilter => _selectedCategoryFilter;

  void selectTab(int index) {
    if (index == _currentTabIndex || index < 0 || index > 4) return;
    _currentTabIndex = index;
    notifyListeners();
  }

  void openCausesForCategory(String? category) {
    _selectedCategoryFilter = category;
    _currentTabIndex = 1; // Causes tab
    notifyListeners();
  }

  void setCategoryFilter(String? category) {
    if (_selectedCategoryFilter == category) return;
    _selectedCategoryFilter = category;
    notifyListeners();
  }

  void startDonationForCause(CauseItem cause) {
    _selectedCauseForDonation = cause;
    _currentTabIndex = 2; // Donate tab
    notifyListeners();
  }

  /// Loads initial shell state from Person A's FastAPI server.
  Future<void> loadInitialData() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      if (config.mockMode) {
        _mockStatus = await apiClient.getMockStatus();
        _backendReachable = true;
      } else {
        final health = await apiClient.getHealth();
        _backendReachable = health.isHealthy;
      }

      _causes = await apiClient.getCauses(useMockContract: config.mockMode);
      _kycStatus = await apiClient.getKycStatus(
        useMockContract: config.mockMode,
      );

      if (_selectedCauseForDonation == null && _causes.isNotEmpty) {
        _selectedCauseForDonation = _causes.first;
      }
    } on ApiException catch (e) {
      _backendReachable = false;
      _errorMessage = e.message;
    } catch (e) {
      _backendReachable = false;
      _errorMessage = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }
}
