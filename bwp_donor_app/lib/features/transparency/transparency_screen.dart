import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../core/constants/currency_formatter.dart';
import '../../core/l10n/app_localizations.dart';
import '../../core/models/domain_models.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/bwp_widgets.dart';
import 'transparency_controller.dart';

class TransparencyScreen extends StatefulWidget {
  const TransparencyScreen({
    super.key,
    required this.controller,
  });

  final TransparencyController controller;

  @override
  State<TransparencyScreen> createState() => _TransparencyScreenState();
}

class _TransparencyScreenState extends State<TransparencyScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      widget.controller.loadTransparencyData();
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final dateFmt = DateFormat('dd MMM yyyy');

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.transparencyShortcut),
        actions: [
          IconButton(
            tooltip: l10n.refresh,
            onPressed: widget.controller.loadTransparencyData,
            icon: const Icon(Icons.refresh_rounded),
          ),
        ],
      ),
      body: ListenableBuilder(
        listenable: widget.controller,
        builder: (context, _) {
          final summary = widget.controller.summary;
          final reports = widget.controller.reports;

          return RefreshIndicator(
            onRefresh: widget.controller.loadTransparencyData,
            child: ListView(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 28),
              children: [
                if (widget.controller.isLoading && summary == null)
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: 32),
                    child: Center(child: CircularProgressIndicator()),
                  )
                else if (summary == null)
                  BwpStateCard(
                    icon: Icons.account_balance_outlined,
                    title: l10n.transparencyShortcut,
                    subtitle: widget.controller.summaryError ??
                        l10n.awaitingServerTotals,
                    actionLabel: l10n.retry,
                    onAction: widget.controller.loadTransparencyData,
                  )
                else ...[
                  _FundSummaryCards(summary: summary),
                  const SizedBox(height: 16),
                  _UtilizationBreakdownChart(summary: summary),
                ],
                const SizedBox(height: 22),
                SectionHeader(title: l10n.publishedReportsTab),
                const SizedBox(height: 8),
                if (reports.isEmpty)
                  BwpStateCard(
                    icon: Icons.description_outlined,
                    title: l10n.publishedReportsTab,
                    subtitle: l10n.noUtilizationReports,
                  )
                else
                  ...reports.map(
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
                                        fontSize: 15,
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
                                  height: 1.4,
                                ),
                              ),
                              const SizedBox(height: 10),
                              Row(
                                children: [
                                  Text(
                                    CurrencyFormatter.formatPaise(
                                      report.amountSpentPaise,
                                    ),
                                    style: const TextStyle(
                                      fontWeight: FontWeight.w800,
                                      color: BwpColors.maroon,
                                    ),
                                  ),
                                  const Spacer(),
                                  Text(
                                    '${dateFmt.format(report.submittedAt.toLocal())} • ${report.evidenceReference}',
                                    style: const TextStyle(
                                      fontSize: 12,
                                      color: BwpColors.textSecondary,
                                    ),
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                const SizedBox(height: 22),
                SectionHeader(title: l10n.aboutBwp),
                const SizedBox(height: 8),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          l10n.aboutBwpMissionTitle,
                          style: const TextStyle(
                            fontSize: 15.5,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          l10n.aboutBwpMissionBody,
                          style: const TextStyle(
                            fontSize: 13.5,
                            color: BwpColors.textSecondary,
                            height: 1.45,
                          ),
                        ),
                        const SizedBox(height: 14),
                        const Divider(),
                        const SizedBox(height: 12),
                        Text(
                          l10n.immutableLedgerTitle,
                          style: const TextStyle(
                            fontSize: 15,
                            fontWeight: FontWeight.w700,
                            color: BwpColors.sage,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          l10n.immutableLedgerBody,
                          style: const TextStyle(
                            fontSize: 13.5,
                            color: BwpColors.textSecondary,
                            height: 1.45,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          );
        },
      ),
    );
  }
}

class _FundSummaryCards extends StatelessWidget {
  const _FundSummaryCards({required this.summary});

  final TransparencySummary summary;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Column(
      children: [
        Card(
          color: BwpColors.maroonSoft,
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        l10n.fundsCollectedLabel,
                        style: const TextStyle(
                          fontSize: 12.5,
                          fontWeight: FontWeight.w600,
                          color: BwpColors.maroon,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        CurrencyFormatter.formatPaise(summary.collectedPaise),
                        style: const TextStyle(
                          fontSize: 24,
                          fontWeight: FontWeight.w800,
                          color: BwpColors.maroon,
                        ),
                      ),
                    ],
                  ),
                ),
                const Icon(
                  Icons.account_balance_wallet_outlined,
                  color: BwpColors.maroon,
                  size: 30,
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 10),
        Row(
          children: [
            Expanded(
              child: Card(
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        l10n.fundsUtilizedLabel,
                        style: const TextStyle(
                          fontSize: 12,
                          color: BwpColors.textSecondary,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        CurrencyFormatter.formatPaise(summary.utilizedPaise),
                        style: const TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.w800,
                          color: BwpColors.sage,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Card(
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        l10n.fundsRemainingLabel,
                        style: const TextStyle(
                          fontSize: 12,
                          color: BwpColors.textSecondary,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        CurrencyFormatter.formatPaise(summary.remainingPaise),
                        style: const TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.w800,
                          color: BwpColors.saffronDark,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ],
    );
  }
}

class _UtilizationBreakdownChart extends StatelessWidget {
  const _UtilizationBreakdownChart({required this.summary});

  final TransparencySummary summary;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final total = summary.utilizedPaise + summary.remainingPaise;
    if (total <= 0) return const SizedBox.shrink();

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            SizedBox(
              width: 120,
              height: 120,
              child: PieChart(
                PieChartData(
                  centerSpaceRadius: 28,
                  sectionsSpace: 2,
                  sections: [
                    PieChartSectionData(
                      value: summary.utilizedPaise.toDouble(),
                      color: BwpColors.sage,
                      radius: 26,
                      showTitle: false,
                    ),
                    PieChartSectionData(
                      value: summary.remainingPaise.toDouble(),
                      color: BwpColors.saffron,
                      radius: 26,
                      showTitle: false,
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _LegendItem(
                    color: BwpColors.sage,
                    label:
                        '${l10n.fundsUtilizedLabel}: ${CurrencyFormatter.formatPaise(summary.utilizedPaise)}',
                  ),
                  const SizedBox(height: 8),
                  _LegendItem(
                    color: BwpColors.saffron,
                    label:
                        '${l10n.fundsRemainingLabel}: ${CurrencyFormatter.formatPaise(summary.remainingPaise)}',
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _LegendItem extends StatelessWidget {
  const _LegendItem({
    required this.color,
    required this.label,
  });

  final Color color;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Container(
          width: 12,
          height: 12,
          decoration: BoxDecoration(
            color: color,
            borderRadius: BorderRadius.circular(3),
          ),
        ),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            label,
            style: const TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
      ],
    );
  }
}
