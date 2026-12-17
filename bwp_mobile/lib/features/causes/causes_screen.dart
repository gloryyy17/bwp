import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/models/bwp_models.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/utils/campaign_catalog.dart';
import '../../core/utils/currency_formatter.dart';
import '../../core/widgets/bwp_widgets.dart';
import '../donations/donation_checkout_screen.dart';
import 'cause_detail_screen.dart';

class CausesScreen extends StatefulWidget {
  const CausesScreen({super.key});

  @override
  State<CausesScreen> createState() => _CausesScreenState();
}

class _CausesScreenState extends State<CausesScreen> {
  String _searchQuery = '';

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final controller = context.watch<BwpAppController>();
    final selectedCategory = controller.selectedCategoryFilter;
    final basketCount = controller.basketPaise.length;
    final basketTotal = controller.basketTotalPaise;

    final filtered = controller.causes.where((cause) {
      final mappedCategory =
          CampaignCatalog.specForCategory(cause.category, title: cause.title).id;
      if (selectedCategory != 'ALL' &&
          cause.category != selectedCategory &&
          mappedCategory != selectedCategory) {
        return false;
      }
      if (_searchQuery.trim().isNotEmpty) {
        final q = _searchQuery.trim().toLowerCase();
        return cause.title.toLowerCase().contains(q) ||
            cause.description.toLowerCase().contains(q) ||
            cause.category.toLowerCase().contains(q);
      }
      return true;
    }).toList();

    final categoryChips = [
      (
        id: 'ALL',
        label: 'All (${CampaignCatalog.categories.length})',
        icon: Icons.apps_rounded,
      ),
      ...CampaignCatalog.categories.map(
        (c) => (id: c.id, label: c.shortLabel, icon: c.icon),
      ),
    ];

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.navCauses),
        actions: [
          if (basketCount > 0)
            Padding(
              padding: const EdgeInsets.only(right: 12),
              child: FilledButton.tonalIcon(
                onPressed: () {
                  Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const DonationCheckoutScreen(),
                    ),
                  );
                },
                icon: const Icon(Icons.volunteer_activism_rounded, size: 18),
                label: Text(
                  '$basketCount • ${CurrencyFormatter.formatPaise(basketTotal)}',
                ),
              ),
            ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: controller.refreshAllData,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
          children: [
            // Search
            TextField(
              onChanged: (v) => setState(() => _searchQuery = v),
              decoration: const InputDecoration(
                hintText: 'Search IT labs, schools, hospitals, farming, viharas...',
                prefixIcon: Icon(Icons.search_rounded),
              ),
            ),
            const SizedBox(height: 12),

            // All 7 Welfare Categories Filter Strip
            SizedBox(
              height: 44,
              child: ListView.separated(
                scrollDirection: Axis.horizontal,
                itemCount: categoryChips.length,
                separatorBuilder: (_, __) => const SizedBox(width: 8),
                itemBuilder: (context, index) {
                  final cat = categoryChips[index];
                  final selected = selectedCategory == cat.id;
                  return FilterChip(
                    selected: selected,
                    avatar: Icon(cat.icon, size: 16),
                    label: Text(cat.label),
                    onSelected: (_) => controller.setCategoryFilter(cat.id),
                  );
                },
              ),
            ),
            const SizedBox(height: 16),

            if (controller.isOffline && controller.causes.isEmpty)
              BwpEmptyState(
                icon: Icons.wifi_off_rounded,
                title: 'Offline',
                subtitle: l10n.t('offline_notice'),
                actionLabel: 'Retry',
                onAction: controller.refreshAllData,
              )
            else if (filtered.isEmpty)
              BwpEmptyState(
                icon: Icons.volunteer_activism_outlined,
                title: 'No matching welfare causes',
                subtitle:
                    'Try another category filter or pull down to refresh from the BWP server.',
                actionLabel: 'Reset Filter',
                onAction: () {
                  controller.setCategoryFilter('ALL');
                  setState(() => _searchQuery = '');
                },
              )
            else
              ...filtered.map(
                (cause) => _CauseCard(
                  cause: cause,
                  inBasketPaise: controller.basketPaise[cause.id] ?? 0,
                  onOpenDetail: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => CauseDetailScreen(cause: cause),
                      ),
                    );
                  },
                  onToggleBasket: () {
                    final existing = controller.basketPaise[cause.id] ?? 0;
                    if (existing > 0) {
                      controller.setCauseAllocation(cause.id, 0);
                    } else {
                      controller.setCauseAllocation(
                        cause.id,
                        cause.minAllocationPaise < 10000
                            ? 10000
                            : cause.minAllocationPaise,
                      );
                    }
                  },
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _CauseCard extends StatelessWidget {
  const _CauseCard({
    required this.cause,
    required this.inBasketPaise,
    required this.onOpenDetail,
    required this.onToggleBasket,
  });

  final WelfareCause cause;
  final int inBasketPaise;
  final VoidCallback onOpenDetail;
  final VoidCallback onToggleBasket;

  @override
  Widget build(BuildContext context) {
    final controller = context.watch<BwpAppController>();
    final resolvedImage = controller.resolveMediaUrl(cause.imageUrl);
    final scheme = Theme.of(context).colorScheme;
    final progress = cause.targetPaise > 0
        ? (cause.collectedPaise / cause.targetPaise).clamp(0.0, 1.0)
        : 0.0;

    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Card(
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onOpenDetail,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              SizedBox(
                width: double.infinity,
                height: 176,
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    BwpCampaignImage(
                      cause: cause,
                      resolvedNetworkUrl: resolvedImage,
                    ),
                    Positioned(
                      top: 12,
                      right: 12,
                      child: BwpStatusPill.cause(cause),
                    ),
                  ],
                ),
              ),
              Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Flexible(
                          child: BwpStatusPill(
                            label: CampaignCatalog.displayCategoryLabel(cause),
                            color: BwpColors.royalBlue,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Text(
                          'Min ${CurrencyFormatter.formatPaise(cause.minAllocationPaise)}',
                          style:
                              Theme.of(context).textTheme.bodySmall?.copyWith(
                                    fontWeight: FontWeight.w500,
                                  ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Text(
                      cause.title,
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                            fontSize: 16,
                            fontWeight: FontWeight.w600,
                          ),
                    ),
                    const SizedBox(height: 5),
                    Text(
                      cause.description,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                            fontSize: 13.5,
                          ),
                    ),
                    if (cause.targetPaise > 0 || cause.collectedPaise > 0) ...[
                      const SizedBox(height: 12),
                      if (cause.targetPaise > 0)
                        ClipRRect(
                          borderRadius: BorderRadius.circular(999),
                          child: LinearProgressIndicator(
                            value: progress,
                            minHeight: 6,
                            color: BwpColors.skyAccent,
                            backgroundColor: scheme.surfaceContainerHighest,
                          ),
                        ),
                      const SizedBox(height: 6),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Flexible(
                            child: Text(
                              '${CurrencyFormatter.formatCompactPaise(cause.collectedPaise)} raised',
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w500,
                                color: BwpColors.royalBlue,
                              ),
                            ),
                          ),
                          if (cause.targetPaise > 0) ...[
                            const SizedBox(width: 8),
                            Text(
                              'Goal ${CurrencyFormatter.formatCompactPaise(cause.targetPaise)}',
                              style: Theme.of(context).textTheme.bodySmall,
                            ),
                          ],
                        ],
                      ),
                    ],
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton.icon(
                            onPressed: cause.status == CauseStatus.active
                                ? onToggleBasket
                                : null,
                            style: OutlinedButton.styleFrom(
                              minimumSize: const Size.fromHeight(42),
                            ),
                            icon: Icon(
                              inBasketPaise > 0
                                  ? Icons.check_circle_rounded
                                  : Icons.add_circle_outline_rounded,
                              size: 17,
                            ),
                            label: Text(
                              inBasketPaise > 0
                                  ? 'In Split (${CurrencyFormatter.formatPaise(inBasketPaise)})'
                                  : 'Add to Split',
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                        ),
                        const SizedBox(width: 10),
                        FilledButton(
                          onPressed: cause.status == CauseStatus.active
                              ? () {
                                  controller.prepareCauseDonation(cause);
                                  Navigator.of(context).push(
                                    MaterialPageRoute<void>(
                                      builder: (_) =>
                                          DonationCheckoutScreen(initialCause: cause),
                                    ),
                                  );
                                }
                              : onOpenDetail,
                          style: FilledButton.styleFrom(
                            minimumSize: const Size(116, 42),
                          ),
                          child: const Text('Donate Now'),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
