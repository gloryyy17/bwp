import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/models/bwp_models.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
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
  String _selectedCategory = 'ALL';
  String _searchQuery = '';

  static const List<({String id, String label, IconData icon})> _categories = [
    (id: 'ALL', label: 'All Causes', icon: Icons.apps_rounded),
    (id: 'HEALTHCARE', label: 'Healthcare', icon: Icons.medical_services_outlined),
    (id: 'EDUCATION', label: 'Education', icon: Icons.school_outlined),
    (id: 'FOOD_SEVA', label: 'Annadaan', icon: Icons.restaurant_outlined),
    (id: 'ELDER_CARE', label: 'Elder Care', icon: Icons.elderly_outlined),
    (id: 'MONASTERY_CARE', label: 'Vihara Care', icon: Icons.temple_buddhist_outlined),
  ];

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final controller = context.watch<BwpAppController>();
    final basketCount = controller.basketPaise.length;
    final basketTotal = controller.basketTotalPaise;

    final filtered = controller.causes.where((cause) {
      if (_selectedCategory != 'ALL' && cause.category != _selectedCategory) {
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
                hintText: 'Search welfare causes, clinics, scholarships...',
                prefixIcon: Icon(Icons.search_rounded),
              ),
            ),
            const SizedBox(height: 12),

            // Category Pills
            SizedBox(
              height: 44,
              child: ListView.separated(
                scrollDirection: Axis.horizontal,
                itemCount: _categories.length,
                separatorBuilder: (_, __) => const SizedBox(width: 8),
                itemBuilder: (context, index) {
                  final cat = _categories[index];
                  final selected = _selectedCategory == cat.id;
                  return FilterChip(
                    selected: selected,
                    avatar: Icon(cat.icon, size: 16),
                    label: Text(cat.label),
                    onSelected: (_) =>
                        setState(() => _selectedCategory = cat.id),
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
                onAction: () => setState(() {
                  _selectedCategory = 'ALL';
                  _searchQuery = '';
                }),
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
              if (resolvedImage != null)
                SizedBox(
                  width: double.infinity,
                  height: 164,
                  child: Image.network(
                    resolvedImage,
                    fit: BoxFit.cover,
                    errorBuilder: (_, __, ___) => Container(
                      color: BwpColors.sanghaMaroon.withValues(alpha: 0.12),
                      alignment: Alignment.center,
                      child: const Icon(
                        Icons.temple_buddhist_rounded,
                        size: 42,
                        color: BwpColors.sanghaMaroon,
                      ),
                    ),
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
                        BwpStatusPill(
                          label: cause.categoryLabel?.isNotEmpty == true
                              ? cause.categoryLabel!
                              : cause.category,
                          color: BwpColors.bodhiTeal,
                        ),
                        Text(
                          'Min ${CurrencyFormatter.formatPaise(cause.minAllocationPaise)}',
                          style:
                              Theme.of(context).textTheme.bodySmall?.copyWith(
                                    fontWeight: FontWeight.w700,
                                  ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    Text(
                      cause.title,
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                    const SizedBox(height: 6),
                    Text(
                      cause.description,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                    if (cause.targetPaise > 0 || cause.collectedPaise > 0) ...[
                      const SizedBox(height: 12),
                      if (cause.targetPaise > 0)
                        ClipRRect(
                          borderRadius: BorderRadius.circular(999),
                          child: LinearProgressIndicator(
                            value: progress,
                            minHeight: 7,
                            backgroundColor: scheme.surfaceContainerHighest,
                          ),
                        ),
                      const SizedBox(height: 6),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(
                            '${CurrencyFormatter.formatCompactPaise(cause.collectedPaise)} raised',
                            style: const TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w700,
                              color: BwpColors.bodhiTeal,
                            ),
                          ),
                          if (cause.targetPaise > 0)
                            Text(
                              'Goal ${CurrencyFormatter.formatCompactPaise(cause.targetPaise)}',
                              style: Theme.of(context).textTheme.bodySmall,
                            ),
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
                            icon: Icon(
                              inBasketPaise > 0
                                  ? Icons.check_circle_rounded
                                  : Icons.add_circle_outline_rounded,
                              size: 18,
                            ),
                            label: Text(
                              inBasketPaise > 0
                                  ? 'In Split (${CurrencyFormatter.formatPaise(inBasketPaise)})'
                                  : 'Add to Split',
                            ),
                          ),
                        ),
                        const SizedBox(width: 10),
                        FilledButton(
                          onPressed: onOpenDetail,
                          style: FilledButton.styleFrom(
                            minimumSize: const Size(110, 48),
                          ),
                          child: const Text('Explore'),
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
