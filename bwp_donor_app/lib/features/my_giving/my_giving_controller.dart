import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../core/models/domain_models.dart';
import '../../core/network/api_client.dart';
import '../../core/network/api_exception.dart';

/// Loads server-verified donor donation history and aggregates monthly giving
/// strictly from PAID records.
class MyGivingController extends ChangeNotifier {
  MyGivingController({required this.apiClient});

  final BwpApiClient apiClient;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  List<DonationIntentRecord> _donations = const [];
  List<DonationIntentRecord> get donations => _donations;

  List<DonationIntentRecord> get verifiedPaidDonations => _donations
      .where((d) => d.status == DonationIntentStatus.paid)
      .toList();

  int get totalVerifiedPaise => verifiedPaidDonations.fold<int>(
        0,
        (sum, item) => sum + item.amountPaise,
      );

  int get verifiedCount => verifiedPaidDonations.length;

  /// Aggregates PAID donations by calendar month (up to the last 6 active months).
  List<MonthlyGivingPoint> get monthlySeries {
    final buckets = <String, int>{};
    for (final item in verifiedPaidDonations) {
      final date = (item.verifiedAt ?? item.createdAt).toLocal();
      final key =
          '${date.year}-${date.month.toString().padLeft(2, '0')}';
      buckets[key] = (buckets[key] ?? 0) + item.amountPaise;
    }

    final sortedKeys = buckets.keys.toList()..sort();
    final recentKeys = sortedKeys.length > 6
        ? sortedKeys.sublist(sortedKeys.length - 6)
        : sortedKeys;

    final labelFmt = DateFormat('MMM');
    return recentKeys.map((key) {
      final parts = key.split('-');
      final dt = DateTime(int.parse(parts[0]), int.parse(parts[1]));
      return MonthlyGivingPoint(
        monthLabel: labelFmt.format(dt),
        totalPaise: buckets[key] ?? 0,
      );
    }).toList();
  }

  Future<void> loadHistory({required bool isAuthenticated}) async {
    if (!isAuthenticated) {
      _donations = const [];
      _errorMessage = null;
      notifyListeners();
      return;
    }

    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      _donations = await apiClient.getMyDonations();
    } on ApiException catch (e) {
      _errorMessage = e.message;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }
}
