import 'package:flutter/material.dart';

import '../../core/constants/currency_formatter.dart';
import '../../core/l10n/app_localizations.dart';
import '../../core/models/domain_models.dart';
import '../../core/network/api_client.dart';
import '../../core/network/api_exception.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/bwp_widgets.dart';

class CauseDetailScreen extends StatefulWidget {
  const CauseDetailScreen({
    super.key,
    required this.initialCause,
    required this.apiClient,
    required this.onDonate,
  });

  final CauseItem initialCause;
  final BwpApiClient apiClient;
  final ValueChanged<CauseItem> onDonate;

  @override
  State<CauseDetailScreen> createState() => _CauseDetailScreenState();
}

class _CauseDetailScreenState extends State<CauseDetailScreen> {
  late CauseItem _cause;
  List<UtilizationReportItem> _reports = const [];
  bool _loadingReports = true;
  String? _reportsNotice;

  @override
  void initState() {
    super.initState();
    _cause = widget.initialCause;
    _loadDetails();
  }

  Future<void> _loadDetails() async {
    setState(() {
      _loadingReports = true;
      _reportsNotice = null;
    });

    try {
      if (!_cause.isMockContract) {
        _cause = await widget.apiClient.getCauseDetail(_cause.id);
      }
      final reports =
          await widget.apiClient.getCauseUtilizationReports(_cause.id);
      if (!mounted) return;
      setState(() => _reports = reports);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _reports = const [];
        _reportsNotice = (e.statusCode == 404 || e.statusCode == 501)
            ? null
            : e.message;
      });
    } finally {
      if (mounted) {
        setState(() => _loadingReports = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final isActive = _cause.status == CauseStatus.active;

    return Scaffold(
      appBar: AppBar(title: Text(_cause.category)),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 96),
        children: [
          if (_cause.isMockContract) ...[
            MockContractBanner(
              badgeLabel: l10n.mockModeBadge,
              message: l10n.mockModeDisclaimer,
            ),
            const SizedBox(height: 14),
          ],
          Card(
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      BwpStatusPill(
                        label: _cause.category,
                        color: BwpColors.saffronDark,
                        backgroundColor: BwpColors.saffronSoft,
                      ),
                      const Spacer(),
                      BwpStatusPill(
                        label: _cause.status.apiValue,
                        color: isActive ? BwpColors.success : BwpColors.warning,
                        backgroundColor: isActive
                            ? BwpColors.sageSoft
                            : BwpColors.saffronSoft,
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Text(
                    _cause.title,
                    style: const TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.w800,
                      color: BwpColors.textPrimary,
                    ),
                  ),
                  if (_cause.organizationName != null) ...[
                    const SizedBox(height: 4),
                    Text(
                      _cause.organizationName!,
                      style: const TextStyle(
                        fontSize: 13,
                        fontWeight: FontWeight.w600,
                        color: BwpColors.maroon,
                      ),
                    ),
                  ],
                  const SizedBox(height: 10),
                  Text(
                    _cause.description,
                    style: const TextStyle(
                      fontSize: 14.5,
                      color: BwpColors.textSecondary,
                      height: 1.5,
                    ),
                  ),
                  const SizedBox(height: 14),
                  const Divider(),
                  const SizedBox(height: 10),
                  Row(
                    children: [
                      Text(
                        l10n.minContribution,
                        style: const TextStyle(
                          fontSize: 13,
                          color: BwpColors.textSecondary,
                        ),
                      ),
                      const Spacer(),
                      Text(
                        CurrencyFormatter.formatPaise(
                          _cause.minAllocationPaise,
                        ),
                        style: const TextStyle(
                          fontSize: 15,
                          fontWeight: FontWeight.w800,
                          color: BwpColors.textPrimary,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    l10n.campaignProgressLabel,
                    style: const TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 10),
                  if (_cause.hasServerProgress) ...[
                    LinearProgressIndicator(
                      value: _cause.progressRatio,
                      minHeight: 10,
                      borderRadius: BorderRadius.circular(6),
                      backgroundColor: BwpColors.surfaceMuted,
                      color: BwpColors.sage,
                    ),
                    const SizedBox(height: 10),
                    Row(
                      children: [
                        Text(
                          '${l10n.raisedLabel}: ${CurrencyFormatter.formatPaise(_cause.collectedPaise!)}',
                          style: const TextStyle(
                            fontWeight: FontWeight.w700,
                            color: BwpColors.sage,
                          ),
                        ),
                        const Spacer(),
                        Text(
                          '${l10n.goalLabel}: ${CurrencyFormatter.formatPaise(_cause.targetPaise!)}',
                          style: const TextStyle(
                            fontWeight: FontWeight.w600,
                            color: BwpColors.textSecondary,
                          ),
                        ),
                      ],
                    ),
                  ] else
                    Text(
                      l10n.awaitingServerTotals,
                      style: const TextStyle(
                        fontSize: 13,
                        color: BwpColors.textSecondary,
                      ),
                    ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 18),
          SectionHeader(title: l10n.utilizationReportsTitle),
          const SizedBox(height: 8),
          if (_loadingReports)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 20),
              child: Center(child: CircularProgressIndicator()),
            )
          else if (_reports.isEmpty)
            BwpStateCard(
              icon: Icons.description_outlined,
              title: l10n.utilizationReportsTitle,
              subtitle: _reportsNotice ?? l10n.noUtilizationReports,
            )
          else
            ..._reports.map(
              (report) => Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Card(
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: Text(
                                report.reportTitle,
                                style: const TextStyle(
                                  fontWeight: FontWeight.w700,
                                  fontSize: 14.5,
                                ),
                              ),
                            ),
                            BwpStatusPill(
                              label: report.status.apiValue,
                              color: report.status ==
                                      UtilizationReportStatus.verified
                                  ? BwpColors.success
                                  : BwpColors.warning,
                              backgroundColor: report.status ==
                                      UtilizationReportStatus.verified
                                  ? BwpColors.sageSoft
                                  : BwpColors.saffronSoft,
                            ),
                          ],
                        ),
                        const SizedBox(height: 6),
                        Text(
                          report.description,
                          style: const TextStyle(
                            fontSize: 13,
                            color: BwpColors.textSecondary,
                          ),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          '${CurrencyFormatter.formatPaise(report.amountSpentPaise)} • ${l10n.evidenceRefLabel}: ${report.evidenceReference}',
                          style: const TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
          child: FilledButton.icon(
            onPressed: isActive
                ? () {
                    Navigator.of(context).pop();
                    widget.onDonate(_cause);
                  }
                : null,
            icon: const Icon(Icons.volunteer_activism_outlined),
            label: Text(l10n.donateToCause),
          ),
        ),
      ),
    );
  }
}
