import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/models/bwp_models.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/utils/currency_formatter.dart';
import '../../core/widgets/bwp_widgets.dart';
import '../donations/donation_checkout_screen.dart';

class CauseDetailScreen extends StatefulWidget {
  const CauseDetailScreen({super.key, required this.cause});

  final WelfareCause cause;

  @override
  State<CauseDetailScreen> createState() => _CauseDetailScreenState();
}

class _CauseDetailScreenState extends State<CauseDetailScreen> {
  CauseDetail? _detail;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _fetchDetail());
  }

  Future<void> _fetchDetail() async {
    final controller = context.read<BwpAppController>();
    final detail = await controller.loadCauseDetail(widget.cause.id);
    if (mounted) {
      setState(() {
        _detail = detail;
        _loading = false;
      });
    }
  }

  void _showOrganizationProfile(OrganizationProfile org) {
    showModalBottomSheet<void>(
      context: context,
      builder: (ctx) => Padding(
        padding: const EdgeInsets.all(22),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const CircleAvatar(
                  radius: 24,
                  backgroundColor: BwpColors.saffronSoft,
                  child: Icon(
                    Icons.temple_buddhist_rounded,
                    color: BwpColors.sanghaMaroon,
                  ),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        org.name,
                        style: Theme.of(ctx).textTheme.titleLarge,
                      ),
                      Text(
                        org.registrationBadge,
                        style: const TextStyle(
                          color: BwpColors.bodhiTeal,
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            _OrgInfoRow(icon: Icons.location_on_outlined, text: org.location),
            const SizedBox(height: 8),
            _OrgInfoRow(icon: Icons.category_outlined, text: org.focusArea),
            const SizedBox(height: 12),
            Text(org.about, style: Theme.of(ctx).textTheme.bodyMedium),
            const SizedBox(height: 18),
            FilledButton(
              onPressed: () => Navigator.pop(ctx),
              child: const Text('Close'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final controller = context.watch<BwpAppController>();
    final cause = _detail?.cause ?? widget.cause;
    final org = controller.repo.getOrganizationProfile(cause.organizationUserId);
    final reports = _detail?.utilizationReports ?? const [];
    final history = _detail?.statusHistory ?? const [];

    final verifiedSpentPaise = reports
        .where((r) => r.status == UtilizationReportStatus.verified)
        .fold<int>(0, (s, r) => s + r.amountSpentPaise);
    final displayUtilized =
        cause.utilizedPaise > 0 ? cause.utilizedPaise : verifiedSpentPaise;
    final displayCollected = cause.collectedPaise;
    final displayRemaining = displayCollected > displayUtilized
        ? displayCollected - displayUtilized
        : 0;

    final resolvedImage = controller.resolveMediaUrl(cause.imageUrl);

    return Scaffold(
      appBar: AppBar(title: Text(cause.categoryLabel ?? cause.category)),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 14),
          child: Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: cause.status != CauseStatus.active
                      ? null
                      : () {
                          controller.setCauseAllocation(
                            cause.id,
                            cause.minAllocationPaise,
                          );
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(
                              content: Text(
                                'Added ${cause.title} (${CurrencyFormatter.formatPaise(cause.minAllocationPaise)}) to multi-cause basket.',
                              ),
                            ),
                          );
                        },
                  icon: const Icon(Icons.add_shopping_cart_rounded, size: 18),
                  label: const Text('Add to Split'),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                flex: 2,
                child: FilledButton.icon(
                  onPressed: cause.status != CauseStatus.active
                      ? null
                      : () {
                          controller.setCauseAllocation(
                            cause.id,
                            cause.minAllocationPaise < 50000
                                ? 50000
                                : cause.minAllocationPaise,
                          );
                          Navigator.of(context).push(
                            MaterialPageRoute<void>(
                              builder: (_) => const DonationCheckoutScreen(),
                            ),
                          );
                        },
                  icon: const Icon(Icons.volunteer_activism_rounded),
                  label: const Text('Donate Now'),
                ),
              ),
            ],
          ),
        ),
      ),
      body: RefreshIndicator(
        onRefresh: _fetchDetail,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Campaign Hero Card
            Card(
              clipBehavior: Clip.antiAlias,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (resolvedImage != null)
                    SizedBox(
                      width: double.infinity,
                      height: 200,
                      child: Image.network(
                        resolvedImage,
                        fit: BoxFit.cover,
                        errorBuilder: (_, __, ___) => const SizedBox.shrink(),
                      ),
                    ),
                  Padding(
                    padding: const EdgeInsets.all(18),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        BwpStatusPill(
                          label: cause.category,
                          color: BwpColors.saffron,
                        ),
                        BwpStatusPill(
                          label: cause.status.apiValue,
                          color: cause.status == CauseStatus.active
                              ? BwpColors.success
                              : BwpColors.warning,
                        ),
                      ],
                    ),
                    const SizedBox(height: 14),
                    Text(
                      cause.title,
                      style: Theme.of(context).textTheme.headlineSmall,
                    ),
                    const SizedBox(height: 10),
                    Text(
                      cause.description,
                      style: Theme.of(context).textTheme.bodyLarge,
                    ),
                    const SizedBox(height: 14),
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: Theme.of(context)
                            .colorScheme
                            .surfaceContainerHighest,
                        borderRadius: BorderRadius.circular(14),
                      ),
                      child: Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          const Text(
                            'Minimum Allocation',
                            style: TextStyle(fontWeight: FontWeight.w600),
                          ),
                          Text(
                            CurrencyFormatter.formatPaise(
                              cause.minAllocationPaise,
                            ),
                            style: const TextStyle(
                              fontWeight: FontWeight.w900,
                              color: BwpColors.saffron,
                              fontSize: 16,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              ],
              ),
            ),
            const SizedBox(height: 14),

            // Organization Profile Tile
            Card(
              child: ListTile(
                contentPadding: const EdgeInsets.all(14),
                leading: const CircleAvatar(
                  backgroundColor: BwpColors.saffronSoft,
                  child: Icon(
                    Icons.temple_buddhist_rounded,
                    color: BwpColors.sanghaMaroon,
                  ),
                ),
                title: Text(
                  cause.organizationName ?? org.name,
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
                subtitle: Text(org.registrationBadge),
                trailing: const Icon(Icons.chevron_right_rounded),
                onTap: () => _showOrganizationProfile(org),
              ),
            ),
            const SizedBox(height: 14),

            // Collected / Utilized / Remaining Breakdown
            Card(
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Cause Fund Breakdown',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          child: _FundMetric(
                            label: 'Collected',
                            value: CurrencyFormatter.formatCompactPaise(
                              displayCollected,
                            ),
                            color: BwpColors.bodhiTeal,
                          ),
                        ),
                        Expanded(
                          child: _FundMetric(
                            label: 'Utilized',
                            value: CurrencyFormatter.formatCompactPaise(
                              displayUtilized,
                            ),
                            color: BwpColors.saffron,
                          ),
                        ),
                        Expanded(
                          child: _FundMetric(
                            label: 'Remaining',
                            value: CurrencyFormatter.formatCompactPaise(
                              displayRemaining,
                            ),
                            color: BwpColors.sanghaMaroon,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Utilization Reports
            Text(
              'Verified Utilization Reports (${reports.length})',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            if (_loading)
              const Padding(
                padding: EdgeInsets.all(20),
                child: Center(child: CircularProgressIndicator()),
              )
            else if (reports.isEmpty)
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text(
                    'No utilization reports submitted yet for this cause.',
                  ),
                ),
              )
            else
              ...reports.map(
                (rep) => Card(
                  margin: const EdgeInsets.only(bottom: 10),
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(
                              child: Text(
                                rep.reportTitle,
                                style: const TextStyle(
                                  fontWeight: FontWeight.w800,
                                  fontSize: 15,
                                ),
                              ),
                            ),
                            BwpStatusPill(
                              label: rep.status.apiValue,
                              color: rep.status ==
                                      UtilizationReportStatus.verified
                                  ? BwpColors.success
                                  : BwpColors.warning,
                            ),
                          ],
                        ),
                        const SizedBox(height: 6),
                        Text(rep.description),
                        const SizedBox(height: 10),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              'Spent: ${CurrencyFormatter.formatPaise(rep.amountSpentPaise)}',
                              style: const TextStyle(
                                fontWeight: FontWeight.w800,
                                color: BwpColors.bodhiTeal,
                              ),
                            ),
                            Flexible(
                              child: Text(
                                'Evidence: ${rep.evidenceReference}',
                                overflow: TextOverflow.ellipsis,
                                style: Theme.of(context).textTheme.bodySmall,
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
              ),

            if (history.isNotEmpty) ...[
              const SizedBox(height: 16),
              Text(
                'Cause Audit History',
                style: Theme.of(context).textTheme.titleMedium,
              ),
              const SizedBox(height: 8),
              ...history.map(
                (h) => ListTile(
                  dense: true,
                  leading: const Icon(Icons.timeline_rounded, size: 18),
                  title: Text('Status -> ${h.newStatus.apiValue}'),
                  subtitle: Text(h.remarks ?? 'Updated'),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _OrgInfoRow extends StatelessWidget {
  const _OrgInfoRow({required this.icon, required this.text});
  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Icon(icon, size: 18, color: BwpColors.saffron),
        const SizedBox(width: 8),
        Expanded(child: Text(text)),
      ],
    );
  }
}

class _FundMetric extends StatelessWidget {
  const _FundMetric({
    required this.label,
    required this.value,
    required this.color,
  });

  final String label;
  final String value;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: Theme.of(context).textTheme.bodySmall,
        ),
        const SizedBox(height: 4),
        Text(
          value,
          style: TextStyle(
            fontSize: 16,
            fontWeight: FontWeight.w900,
            color: color,
          ),
        ),
      ],
    );
  }
}
