import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/models/bwp_models.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/utils/campaign_catalog.dart';
import '../../core/utils/currency_formatter.dart';
import '../../core/widgets/bwp_logo.dart';
import '../../core/widgets/bwp_widgets.dart';
import '../causes/cause_detail_screen.dart';
import '../donations/donation_checkout_screen.dart';
import '../kyc/kyc_screen.dart';
import '../profile/notifications_screen.dart';
import '../seva/one_rupee_seva_screen.dart';
import '../transparency/transparency_screen.dart';

class HomeDashboardScreen extends StatefulWidget {
  const HomeDashboardScreen({
    super.key,
    required this.onNavigateTab,
  });

  final void Function(int tabIndex) onNavigateTab;

  @override
  State<HomeDashboardScreen> createState() => _HomeDashboardScreenState();
}

class _HomeDashboardScreenState extends State<HomeDashboardScreen> {
  late final PageController _campaignPageController;
  int _activeCampaignPage = 0;

  @override
  void initState() {
    super.initState();
    _campaignPageController = PageController(viewportFraction: 0.84);
  }

  @override
  void dispose() {
    _campaignPageController.dispose();
    super.dispose();
  }

  void _donateToCause(BwpAppController controller, WelfareCause cause) {
    controller.prepareCauseDonation(cause);
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => DonationCheckoutScreen(initialCause: cause),
      ),
    );
  }

  void _openCauseDetail(WelfareCause cause) {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => CauseDetailScreen(cause: cause),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final controller = context.watch<BwpAppController>();
    final user = controller.user;
    final scheme = Theme.of(context).colorScheme;

    final collected = controller.totalCollectedPaise;
    final utilized = controller.totalUtilizedPaise;
    final remaining = controller.totalRemainingPaise;
    final utilizationRatio =
        collected > 0 ? (utilized / collected).clamp(0.0, 1.0) : 0.0;
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final textScale = MediaQuery.textScalerOf(context).scale(1.0).clamp(1.0, 1.35);

    final activeCampaigns = controller.causes
        .where((c) => c.status == CauseStatus.active)
        .toList();
    final allCampaigns =
        activeCampaigns.isNotEmpty ? activeCampaigns : controller.causes;

    final featuredCampaigns = allCampaigns.where((c) => c.isFeatured).toList();
    final displayFeatured = featuredCampaigns.isNotEmpty
        ? featuredCampaigns
        : allCampaigns.take(3).toList();

    final urgentCampaigns = allCampaigns.where((c) => c.isUrgent).toList();
    final displayUrgent = urgentCampaigns.isNotEmpty
        ? urgentCampaigns
        : allCampaigns.take(2).toList();

    return Scaffold(
      appBar: AppBar(
        backgroundColor: scheme.surface,
        surfaceTintColor: Colors.transparent,
        titleSpacing: 16,
        title: const BwpLogo(size: 30, showWordmark: true, compact: true),
        actions: [
          Stack(
            alignment: Alignment.center,
            children: [
              IconButton(
                tooltip: l10n.notifications,
                onPressed: () {
                  Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const NotificationsScreen(),
                    ),
                  );
                },
                icon: const Icon(Icons.notifications_outlined),
              ),
              if (controller.unreadNotificationCount > 0)
                Positioned(
                  right: 10,
                  top: 10,
                  child: Container(
                    width: 8,
                    height: 8,
                    decoration: const BoxDecoration(
                      color: BwpColors.saffron,
                      shape: BoxShape.circle,
                    ),
                  ),
                ),
            ],
          ),
          IconButton(
            tooltip: l10n.navProfile,
            onPressed: () => widget.onNavigateTab(4),
            icon: const Icon(Icons.account_circle_outlined),
          ),
          const SizedBox(width: 4),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: controller.refreshAllData,
        child: ListView(
          padding: const EdgeInsets.only(bottom: 28),
          children: [
            // 1. Welcome Header Section (vibrant light-blue tint & clean KYC badge)
            Container(
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                  colors: isDark
                      ? [scheme.surface, scheme.surface]
                      : [scheme.surface, BwpColors.lightBlueCard],
                ),
              ),
              padding: const EdgeInsets.fromLTRB(16, 10, 16, 14),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.center,
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Compassionate Giving, Verified Impact',
                          style:
                              Theme.of(context).textTheme.titleLarge?.copyWith(
                                    fontSize: 17.5,
                                    color: isDark
                                        ? BwpColors.cobaltLight
                                        : BwpColors.royalBlue,
                                    fontWeight: FontWeight.w600,
                                  ),
                        ),
                        const SizedBox(height: 3),
                        Text(
                          'Supporting ${CampaignCatalog.categories.length} verified Buddhist & community welfare sectors',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                    ),
                  ),
                  if (user != null) ...[
                    const SizedBox(width: 10),
                    GestureDetector(
                      onTap: () => Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) => const KycScreen(),
                        ),
                      ),
                      child: BwpStatusPill.kyc(user.kycStatus),
                    ),
                  ],
                ],
              ),
            ),

            // 2. Broad, Edge-to-Edge Horizontal Moving Announcement & Funds Ticker
            BwpBroadTickerStrip(
              collectedPaise: collected,
              utilizedPaise: utilized,
              remainingPaise: remaining,
              activeCampaignCount: allCampaigns.length,
              onTap: () => Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) => const TransparencyScreen(),
                ),
              ),
            ),

            Padding(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 0),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (controller.isOffline)
                    Container(
                      margin: const EdgeInsets.only(bottom: 12),
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: BwpColors.warningSoft,
                        borderRadius: BorderRadius.circular(14),
                      ),
                      child: Row(
                        children: [
                          const Icon(
                            Icons.wifi_off_rounded,
                            color: BwpColors.warning,
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Text(
                              l10n.t('offline_notice'),
                              style: const TextStyle(
                                color: Color(0xFF78350F),
                                fontWeight: FontWeight.w500,
                                fontSize: 13,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),

                  // KYC reminder if unapproved
                  if (user != null && !user.isKycApproved)
                    Card(
                      color: isDark
                          ? BwpColors.darkSurfaceVariant
                          : BwpColors.lightBlueCard,
                      margin: const EdgeInsets.only(bottom: 14),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 14,
                          vertical: 10,
                        ),
                        child: Row(
                          children: [
                            const Icon(
                              Icons.verified_user_outlined,
                              color: BwpColors.cobaltBlue,
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Text(
                                l10n.t('kyc_required_banner'),
                                style: const TextStyle(
                                  fontWeight: FontWeight.w500,
                                  fontSize: 13,
                                ),
                              ),
                            ),
                            TextButton(
                              onPressed: () => Navigator.of(context).push(
                                MaterialPageRoute<void>(
                                  builder: (_) => const KycScreen(),
                                ),
                              ),
                              child: const Text('Verify KYC'),
                            ),
                          ],
                        ),
                      ),
                    ),

                  // 3. Vibrant Light Welfare & Donation Banner Card
                  Container(
                    decoration: BoxDecoration(
                      gradient: LinearGradient(
                        begin: Alignment.topLeft,
                        end: Alignment.bottomRight,
                        colors: isDark
                            ? const [Color(0xFF162038), Color(0xFF111827)]
                            : const [Color(0xFFFFFFFF), BwpColors.lightBlueCard],
                      ),
                      borderRadius: BorderRadius.circular(18),
                      border: Border.all(
                        color: isDark
                            ? BwpColors.darkOutline
                            : const Color(0xFFDCE7FA),
                      ),
                      boxShadow: isDark
                          ? null
                          : [
                              BoxShadow(
                                color: BwpColors.royalBlue
                                    .withValues(alpha: 0.06),
                                blurRadius: 16,
                                offset: const Offset(0, 6),
                              ),
                            ],
                    ),
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 10,
                                vertical: 4,
                              ),
                              decoration: BoxDecoration(
                                color: BwpColors.skySoft,
                                borderRadius: BorderRadius.circular(999),
                              ),
                              child: const Text(
                                'AUDITED PUBLIC LEDGER',
                                style: TextStyle(
                                  color: BwpColors.tealDark,
                                  fontSize: 11,
                                  fontWeight: FontWeight.w600,
                                  letterSpacing: 0.4,
                                ),
                              ),
                            ),
                            const Spacer(),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 9,
                                vertical: 3,
                              ),
                              decoration: BoxDecoration(
                                color: BwpColors.saffronSoft,
                                borderRadius: BorderRadius.circular(999),
                              ),
                              child: Text(
                                'Streak: ${controller.sevaStreakDays}d',
                                style: const TextStyle(
                                  color: BwpColors.saffron,
                                  fontSize: 11.5,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 10),
                        Text(
                          'Support verified education, healthcare, technology, farming & viharas.',
                          style: Theme.of(context)
                              .textTheme
                              .titleMedium
                              ?.copyWith(
                                fontSize: 15.5,
                                fontWeight: FontWeight.w600,
                                height: 1.38,
                              ),
                        ),
                        const SizedBox(height: 14),
                        Row(
                          children: [
                            Expanded(
                              child: FilledButton.icon(
                                onPressed: () => widget.onNavigateTab(2),
                                style: FilledButton.styleFrom(
                                  minimumSize: const Size.fromHeight(44),
                                  backgroundColor: BwpColors.royalBlue,
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 12,
                                  ),
                                ),
                                icon: const Icon(
                                  Icons.volunteer_activism_rounded,
                                  size: 17,
                                ),
                                label: Text(
                                  l10n.donateNow,
                                  overflow: TextOverflow.ellipsis,
                                ),
                              ),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: OutlinedButton.icon(
                                onPressed: () => Navigator.of(context).push(
                                  MaterialPageRoute<void>(
                                    builder: (_) => const OneRupeeSevaScreen(),
                                  ),
                                ),
                                style: OutlinedButton.styleFrom(
                                  minimumSize: const Size.fromHeight(44),
                                  backgroundColor: isDark
                                      ? null
                                      : Colors.white,
                                  side: const BorderSide(
                                    color: BwpColors.skyAccent,
                                  ),
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 10,
                                  ),
                                ),
                                icon: const Icon(
                                  Icons.spa_outlined,
                                  size: 17,
                                  color: BwpColors.skyAccent,
                                ),
                                label: Text(
                                  l10n.oneRupeeDay,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(
                                    color: BwpColors.tealDark,
                                    fontWeight: FontWeight.w500,
                                  ),
                                ),
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 20),

                  // 4. Welfare Campaign Categories (All 8)
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        'Welfare Categories',
                        style: Theme.of(context).textTheme.titleLarge?.copyWith(
                              fontSize: 17.5,
                              fontWeight: FontWeight.w600,
                            ),
                      ),
                      TextButton(
                        onPressed: () {
                          controller.setCategoryFilter('ALL');
                          widget.onNavigateTab(1);
                        },
                        child: const Text('View All'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  SizedBox(
                    height: 98 * textScale,
                    child: ListView.separated(
                      scrollDirection: Axis.horizontal,
                      itemCount: CampaignCatalog.categories.length,
                      separatorBuilder: (_, __) => const SizedBox(width: 10),
                      itemBuilder: (context, index) {
                        final cat = CampaignCatalog.categories[index];
                        final tintList = [
                          (bg: BwpColors.blueSoft, fg: BwpColors.royalBlue),
                          (bg: BwpColors.skySoft, fg: BwpColors.tealDark),
                          (bg: BwpColors.saffronSoft, fg: BwpColors.saffron),
                          (bg: BwpColors.indigoMist, fg: BwpColors.cobaltBlue),
                        ];
                        final palette = tintList[index % tintList.length];
                        return SizedBox(
                          width: 108,
                          child: Card(
                            color: isDark
                                ? BwpColors.darkSurface
                                : Colors.white,
                            clipBehavior: Clip.antiAlias,
                            child: InkWell(
                              onTap: () {
                                controller.setCategoryFilter(cat.id);
                                widget.onNavigateTab(1);
                              },
                              child: Padding(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 8,
                                  vertical: 10,
                                ),
                                child: Column(
                                  mainAxisAlignment: MainAxisAlignment.center,
                                  children: [
                                    Container(
                                      padding: const EdgeInsets.all(9),
                                      decoration: BoxDecoration(
                                        color: isDark
                                            ? palette.fg.withValues(alpha: 0.2)
                                            : palette.bg,
                                        borderRadius: BorderRadius.circular(12),
                                      ),
                                      child: Icon(
                                        cat.icon,
                                        size: 20,
                                        color: isDark
                                            ? BwpColors.cobaltLight
                                            : palette.fg,
                                      ),
                                    ),
                                    const SizedBox(height: 7),
                                    Text(
                                      cat.shortLabel,
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      textAlign: TextAlign.center,
                                      style: const TextStyle(
                                        fontSize: 12,
                                        fontWeight: FontWeight.w500,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ),
                        );
                      },
                    ),
                  ),
                  const SizedBox(height: 22),

                  // 5. Active Welfare Campaigns (Sliding Thumbnails + Rich Cards + View All)
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        'Active Welfare Campaigns',
                        style: Theme.of(context).textTheme.titleLarge?.copyWith(
                              fontSize: 17.5,
                              fontWeight: FontWeight.w600,
                            ),
                      ),
                      TextButton(
                        onPressed: () {
                          controller.setCategoryFilter('ALL');
                          widget.onNavigateTab(1);
                        },
                        child: const Text('View All'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  if (allCampaigns.isEmpty)
                    const Card(
                      child: Padding(
                        padding: EdgeInsets.all(16),
                        child: Text('Pull to refresh active campaigns.'),
                      ),
                    )
                  else ...[
                    SizedBox(
                      height: 356 * textScale,
                      child: PageView.builder(
                        controller: _campaignPageController,
                        padEnds: false,
                        itemCount: allCampaigns.length,
                        onPageChanged: (index) {
                          setState(() => _activeCampaignPage = index);
                        },
                        itemBuilder: (context, index) {
                          final cause = allCampaigns[index];
                          return Padding(
                            padding: EdgeInsets.only(
                              right: index == allCampaigns.length - 1 ? 0 : 12,
                            ),
                            child: _ActiveCampaignRichCard(
                              cause: cause,
                              resolvedImageUrl:
                                  controller.resolveMediaUrl(cause.imageUrl),
                              onOpenDetail: () => _openCauseDetail(cause),
                              onDonateNow: () =>
                                  _donateToCause(controller, cause),
                            ),
                          );
                        },
                      ),
                    ),
                    if (allCampaigns.length > 1) ...[
                      const SizedBox(height: 10),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: List.generate(
                          allCampaigns.length,
                          (idx) {
                            final active = idx == _activeCampaignPage;
                            return AnimatedContainer(
                              duration: const Duration(milliseconds: 220),
                              margin: const EdgeInsets.symmetric(horizontal: 3),
                              height: 6,
                              width: active ? 22 : 6,
                              decoration: BoxDecoration(
                                color: active
                                    ? BwpColors.skyAccent
                                    : scheme.outline.withValues(alpha: 0.5),
                                borderRadius: BorderRadius.circular(999),
                              ),
                            );
                          },
                        ),
                      ),
                    ],
                  ],
                  const SizedBox(height: 22),

                  // 6. Featured Campaigns
                  Text(
                    'Featured Campaigns',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                          fontSize: 17.5,
                          fontWeight: FontWeight.w600,
                        ),
                  ),
                  const SizedBox(height: 8),
                  SizedBox(
                    height: 204 * textScale,
                    child: ListView.separated(
                      scrollDirection: Axis.horizontal,
                      itemCount: displayFeatured.length,
                      separatorBuilder: (_, __) => const SizedBox(width: 12),
                      itemBuilder: (context, index) {
                        final cause = displayFeatured[index];
                        return SizedBox(
                          width: 228,
                          child: _CompactCampaignHighlightCard(
                            cause: cause,
                            resolvedImageUrl:
                                controller.resolveMediaUrl(cause.imageUrl),
                            onTap: () => _openCauseDetail(cause),
                          ),
                        );
                      },
                    ),
                  ),
                  const SizedBox(height: 22),

                  // 7. Urgent Campaigns
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        'Urgent Campaigns',
                        style: Theme.of(context).textTheme.titleLarge?.copyWith(
                              fontSize: 17.5,
                              fontWeight: FontWeight.w600,
                            ),
                      ),
                      TextButton(
                        onPressed: () {
                          controller.setCategoryFilter('ALL');
                          widget.onNavigateTab(1);
                        },
                        child: const Text('View All'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  ...displayUrgent.map(
                    (cause) => Padding(
                      padding: const EdgeInsets.only(bottom: 10),
                      child: _UrgentCampaignRowCard(
                        cause: cause,
                        resolvedImageUrl:
                            controller.resolveMediaUrl(cause.imageUrl),
                        onOpenDetail: () => _openCauseDetail(cause),
                        onDonateNow: () => _donateToCause(controller, cause),
                      ),
                    ),
                  ),
                  const SizedBox(height: 14),

                  // 8. Community Impact & Donation Statistics
                  Card(
                    color: isDark ? BwpColors.darkSurface : Colors.white,
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Row(
                                  children: [
                                    const Icon(
                                      Icons.insights_rounded,
                                      color: BwpColors.skyAccent,
                                      size: 20,
                                    ),
                                    const SizedBox(width: 8),
                                    Flexible(
                                      child: Text(
                                        'Community Impact & Ledger',
                                        overflow: TextOverflow.ellipsis,
                                        style: Theme.of(context)
                                            .textTheme
                                            .titleMedium,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                              TextButton(
                                onPressed: () => Navigator.of(context).push(
                                  MaterialPageRoute<void>(
                                    builder: (_) =>
                                        const TransparencyScreen(),
                                  ),
                                ),
                                child: const Text('Reports →'),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                          Row(
                            children: [
                              Expanded(
                                child: _ImpactMetricTile(
                                  label: l10n.t('collected_funds'),
                                  value: CurrencyFormatter.formatCompactPaise(
                                    collected,
                                  ),
                                  accent: BwpColors.royalBlue,
                                  tint: BwpColors.blueSoft,
                                ),
                              ),
                              const SizedBox(width: 8),
                              Expanded(
                                child: _ImpactMetricTile(
                                  label: l10n.t('utilized_funds'),
                                  value: CurrencyFormatter.formatCompactPaise(
                                    utilized,
                                  ),
                                  accent: BwpColors.tealDark,
                                  tint: BwpColors.skySoft,
                                ),
                              ),
                              const SizedBox(width: 8),
                              Expanded(
                                child: _ImpactMetricTile(
                                  label: l10n.t('remaining_funds'),
                                  value: CurrencyFormatter.formatCompactPaise(
                                    remaining,
                                  ),
                                  accent: BwpColors.saffron,
                                  tint: BwpColors.saffronSoft,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 14),
                          ClipRRect(
                            borderRadius: BorderRadius.circular(999),
                            child: LinearProgressIndicator(
                              value: utilizationRatio,
                              minHeight: 7,
                              backgroundColor: scheme.surfaceContainerHighest,
                              color: BwpColors.skyAccent,
                            ),
                          ),
                          const SizedBox(height: 6),
                          Text(
                            '${(utilizationRatio * 100).toStringAsFixed(1)}% deployed directly across verified welfare campaigns',
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ],
                      ),
                    ),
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

class _ActiveCampaignRichCard extends StatelessWidget {
  const _ActiveCampaignRichCard({
    required this.cause,
    required this.resolvedImageUrl,
    required this.onOpenDetail,
    required this.onDonateNow,
  });

  final WelfareCause cause;
  final String? resolvedImageUrl;
  final VoidCallback onOpenDetail;
  final VoidCallback onDonateNow;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final goal = cause.targetPaise > 0
        ? cause.targetPaise
        : cause.minAllocationPaise * 100;
    final progress =
        goal > 0 ? (cause.collectedPaise / goal).clamp(0.0, 1.0) : 0.0;
    final catLabel = CampaignCatalog.displayCategoryLabel(cause);

    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onOpenDetail,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Campaign Photo + Status & Category Overlay
            SizedBox(
              height: 150,
              width: double.infinity,
              child: Stack(
                fit: StackFit.expand,
                children: [
                  BwpCampaignImage(
                    cause: cause,
                    resolvedNetworkUrl: resolvedImageUrl,
                  ),
                  Positioned(
                    top: 10,
                    left: 10,
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 10,
                        vertical: 4,
                      ),
                      decoration: BoxDecoration(
                        color: BwpColors.royalBlue.withValues(alpha: 0.92),
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: Text(
                        catLabel,
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 11,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ),
                  ),
                  Positioned(
                    top: 10,
                    right: 10,
                    child: Container(
                      decoration: BoxDecoration(
                        color: Colors.white.withValues(alpha: 0.94),
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: BwpStatusPill.cause(cause),
                    ),
                  ),
                ],
              ),
            ),

            // Title, Description, Progress & Donate CTA
            Expanded(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(14, 12, 14, 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      cause.title,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                            fontSize: 15.5,
                            fontWeight: FontWeight.w600,
                          ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      cause.description,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                            fontSize: 12.5,
                            height: 1.4,
                          ),
                    ),
                    const Spacer(),
                    ClipRRect(
                      borderRadius: BorderRadius.circular(999),
                      child: LinearProgressIndicator(
                        value: progress,
                        minHeight: 6,
                        backgroundColor: scheme.surfaceContainerHighest,
                        color: BwpColors.skyAccent,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Flexible(
                          child: Text(
                            'Collected: ${CurrencyFormatter.formatCompactPaise(cause.collectedPaise)}',
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w600,
                              color: BwpColors.royalBlue,
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Text(
                          'Target: ${CurrencyFormatter.formatCompactPaise(goal)}',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    SizedBox(
                      width: double.infinity,
                      child: FilledButton(
                        onPressed: cause.isCompleted ? onOpenDetail : onDonateNow,
                        style: FilledButton.styleFrom(
                          minimumSize: const Size.fromHeight(40),
                          backgroundColor: BwpColors.royalBlue,
                        ),
                        child: Text(
                          cause.isCompleted ? 'View Report' : 'Donate Now',
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _CompactCampaignHighlightCard extends StatelessWidget {
  const _CompactCampaignHighlightCard({
    required this.cause,
    required this.resolvedImageUrl,
    required this.onTap,
  });

  final WelfareCause cause;
  final String? resolvedImageUrl;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final goal = cause.targetPaise > 0
        ? cause.targetPaise
        : cause.minAllocationPaise * 100;
    final progress =
        goal > 0 ? (cause.collectedPaise / goal).clamp(0.0, 1.0) : 0.0;

    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(
              height: 104,
              width: double.infinity,
              child: BwpCampaignImage(
                cause: cause,
                resolvedNetworkUrl: resolvedImageUrl,
              ),
            ),
            Expanded(
              child: Padding(
                padding: const EdgeInsets.all(10),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      cause.title,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontWeight: FontWeight.w500,
                        fontSize: 13.5,
                        height: 1.28,
                      ),
                    ),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        ClipRRect(
                          borderRadius: BorderRadius.circular(999),
                          child: LinearProgressIndicator(
                            value: progress,
                            minHeight: 5,
                            color: BwpColors.skyAccent,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          '${CurrencyFormatter.formatCompactPaise(cause.collectedPaise)} of ${CurrencyFormatter.formatCompactPaise(goal)}',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: Theme.of(context).textTheme.bodySmall?.copyWith(
                                fontSize: 11,
                              ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _UrgentCampaignRowCard extends StatelessWidget {
  const _UrgentCampaignRowCard({
    required this.cause,
    required this.resolvedImageUrl,
    required this.onOpenDetail,
    required this.onDonateNow,
  });

  final WelfareCause cause;
  final String? resolvedImageUrl;
  final VoidCallback onOpenDetail;
  final VoidCallback onDonateNow;

  @override
  Widget build(BuildContext context) {
    final goal = cause.targetPaise > 0
        ? cause.targetPaise
        : cause.minAllocationPaise * 100;
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onOpenDetail,
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              BwpCampaignImage(
                cause: cause,
                resolvedNetworkUrl: resolvedImageUrl,
                width: 84,
                height: 84,
                borderRadius: BorderRadius.circular(14),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        BwpStatusPill.cause(cause),
                        const SizedBox(width: 6),
                        Expanded(
                          child: Text(
                            CampaignCatalog.displayCategoryLabel(cause),
                            overflow: TextOverflow.ellipsis,
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(
                      cause.title,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontWeight: FontWeight.w600,
                        fontSize: 14.5,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Flexible(
                          child: Text(
                            '${CurrencyFormatter.formatCompactPaise(cause.collectedPaise)} / ${CurrencyFormatter.formatCompactPaise(goal)}',
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w500,
                              color: BwpColors.royalBlue,
                            ),
                          ),
                        ),
                        TextButton(
                          onPressed: onDonateNow,
                          style: TextButton.styleFrom(
                            padding: const EdgeInsets.symmetric(horizontal: 10),
                            minimumSize: const Size(0, 32),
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

class _ImpactMetricTile extends StatelessWidget {
  const _ImpactMetricTile({
    required this.label,
    required this.value,
    required this.accent,
    required this.tint,
  });

  final String label;
  final String value;
  final Color accent;
  final Color tint;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 12),
      decoration: BoxDecoration(
        color: tint.withValues(alpha: 0.72),
        borderRadius: BorderRadius.circular(14),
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
              color: accent,
            ),
          ),
          const SizedBox(height: 4),
          FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerLeft,
            child: Text(
              value,
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w600,
                color: accent,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
