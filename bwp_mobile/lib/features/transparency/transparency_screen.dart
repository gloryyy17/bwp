import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/models/bwp_models.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/utils/currency_formatter.dart';
import '../../core/widgets/bwp_widgets.dart';
import '../causes/cause_detail_screen.dart';

class TransparencyScreen extends StatefulWidget {
  const TransparencyScreen({super.key});

  @override
  State<TransparencyScreen> createState() => _TransparencyScreenState();
}

class _TransparencyScreenState extends State<TransparencyScreen> {
  bool _loadingReports = false;
  final List<UtilizationReportItem> _allReports = [];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadReports());
  }

  Future<void> _loadReports() async {
    final controller = context.read<BwpAppController>();
    if (controller.causes.isEmpty) return;
    setState(() => _loadingReports = true);
    final collected = <UtilizationReportItem>[];
    for (final cause in controller.causes.take(6)) {
      final detail = await controller.loadCauseDetail(cause.id);
      if (detail != null) {
        collected.addAll(detail.utilizationReports);
      }
    }
    if (mounted) {
      setState(() {
        _allReports
          ..clear()
          ..addAll(collected);
        _loadingReports = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final controller = context.watch<BwpAppController>();

    final collected = controller.totalCollectedPaise;
    final utilized = controller.totalUtilizedPaise;
    final remaining = controller.totalRemainingPaise;
    final displayReports = _allReports.isNotEmpty
        ? _allReports
        : (controller.transparencySummary?.recentVerifiedReports ??
            const <UtilizationReportItem>[]);
    final scheme = Theme.of(context).colorScheme;

    return Scaffold(
      appBar: AppBar(title: Text(l10n.navTransparency)),
      body: RefreshIndicator(
        onRefresh: () async {
          await controller.refreshAllData();
          await _loadReports();
        },
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Public Transparency Banner
            Card(
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Icon(
                          Icons.assured_workload_rounded,
                          color: BwpColors.royalBlue,
                        ),
                        const SizedBox(width: 8),
                        Text(
                          'Public Financial Transparency',
                          style: Theme.of(context).textTheme.titleMedium,
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Text(
                      l10n.t('server_verified_only'),
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                    const SizedBox(height: 16),
                    Row(
                      children: [
                        Expanded(
                          child: _LedgerSummaryBox(
                            label: l10n.t('collected_funds'),
                            amount: CurrencyFormatter.formatCompactPaise(
                              collected,
                            ),
                            color: BwpColors.royalBlue,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: _LedgerSummaryBox(
                            label: l10n.t('utilized_funds'),
                            amount: CurrencyFormatter.formatCompactPaise(
                              utilized,
                            ),
                            color: BwpColors.cobaltBlue,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: _LedgerSummaryBox(
                            label: l10n.t('remaining_funds'),
                            amount: CurrencyFormatter.formatCompactPaise(
                              remaining,
                            ),
                            color: BwpColors.skyAccent,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 18),

            // Per-Cause Allocation & Utilization Breakdown
            Text(
              'Cause-Wise Collected & Utilized Funds',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            ...controller.causes.map((cause) {
              final detail = controller.cachedCauseDetail(cause.id);
              final verifiedSpent = detail?.utilizationReports
                      .where((r) => r.status == UtilizationReportStatus.verified)
                      .fold<int>(0, (s, r) => s + r.amountSpentPaise) ??
                  cause.utilizedPaise;
              final ratio = cause.collectedPaise > 0
                  ? (verifiedSpent / cause.collectedPaise).clamp(0.0, 1.0)
                  : 0.0;
              return Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: InkWell(
                  borderRadius: BorderRadius.circular(20),
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => CauseDetailScreen(cause: cause),
                    ),
                  ),
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          cause.title,
                          style: const TextStyle(fontWeight: FontWeight.w600),
                        ),
                        const SizedBox(height: 8),
                        ClipRRect(
                          borderRadius: BorderRadius.circular(999),
                          child: LinearProgressIndicator(
                            value: ratio,
                            minHeight: 7,
                            backgroundColor: scheme.surfaceContainerHighest,
                            color: BwpColors.royalBlue,
                          ),
                        ),
                        const SizedBox(height: 8),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              'Collected: ${CurrencyFormatter.formatCompactPaise(cause.collectedPaise)}',
                              style: const TextStyle(fontSize: 12),
                            ),
                            Text(
                              'Utilized: ${CurrencyFormatter.formatCompactPaise(verifiedSpent)}',
                              style: const TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w500,
                                color: BwpColors.royalBlue,
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
              );
            }),
            const SizedBox(height: 18),

            // Utilization Evidence Feed
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  'Audited Utilization Reports',
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                IconButton(
                  onPressed: _loadReports,
                  icon: const Icon(Icons.refresh_rounded),
                ),
              ],
            ),
            if (_loadingReports)
              const Padding(
                padding: EdgeInsets.all(20),
                child: Center(child: CircularProgressIndicator()),
              )
            else if (displayReports.isEmpty)
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text(
                    'No utilization reports loaded yet. Pull down to refresh.',
                  ),
                ),
              )
            else
              ...displayReports.map(
                (rep) => Card(
                  margin: const EdgeInsets.only(bottom: 10),
                  child: ListTile(
                    contentPadding: const EdgeInsets.all(14),
                    leading: const CircleAvatar(
                      backgroundColor: BwpColors.blueSoft,
                      child: Icon(
                        Icons.verified_outlined,
                        color: BwpColors.royalBlue,
                      ),
                    ),
                    title: Text(
                      rep.reportTitle,
                      style: const TextStyle(fontWeight: FontWeight.w600),
                    ),
                    subtitle: Text(
                      '${rep.description}\nSpent: ${CurrencyFormatter.formatPaise(rep.amountSpentPaise)} • ${rep.evidenceReference}',
                    ),
                    trailing: BwpStatusPill(
                      label: rep.status.apiValue,
                      color: rep.status == UtilizationReportStatus.verified
                          ? BwpColors.success
                          : BwpColors.warning,
                    ),
                    isThreeLine: true,
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _LedgerSummaryBox extends StatelessWidget {
  const _LedgerSummaryBox({
    required this.label,
    required this.amount,
    required this.color,
  });

  final String label;
  final String amount;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: color.withValues(alpha: 0.25)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w500,
              color: color,
            ),
          ),
          const SizedBox(height: 4),
          FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerLeft,
            child: Text(
              amount,
              style: TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.w600,
                color: color,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
