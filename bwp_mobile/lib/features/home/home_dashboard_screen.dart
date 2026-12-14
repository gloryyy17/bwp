import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/utils/currency_formatter.dart';
import '../../core/widgets/bwp_logo.dart';
import '../../core/widgets/bwp_widgets.dart';
import '../causes/cause_detail_screen.dart';
import '../donations/donation_checkout_screen.dart';
import '../donations/my_giving_screen.dart';
import '../kyc/kyc_screen.dart';
import '../profile/notifications_screen.dart';
import '../referrals/referrals_screen.dart';

class HomeDashboardScreen extends StatelessWidget {
  const HomeDashboardScreen({
    super.key,
    required this.onNavigateTab,
  });

  final void Function(int tabIndex) onNavigateTab;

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

    return Scaffold(
      appBar: AppBar(
        titleSpacing: 16,
        title: const BwpLogo(size: 36, showWordmark: true, compact: true),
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
                    width: 9,
                    height: 9,
                    decoration: const BoxDecoration(
                      color: BwpColors.saffron,
                      shape: BoxShape.circle,
                    ),
                  ),
                ),
            ],
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: controller.refreshAllData,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 6, 16, 28),
          children: [
            // Greeting + KYC Badge
            if (user != null)
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Namo Buddhaya, ${user.fullName.split(' ').first}',
                          style: Theme.of(context).textTheme.headlineSmall,
                        ),
                        const SizedBox(height: 2),
                        Text(
                          user.email,
                          style: Theme.of(context).textTheme.bodyMedium,
                        ),
                      ],
                    ),
                  ),
                  GestureDetector(
                    onTap: () => Navigator.of(context).push(
                      MaterialPageRoute<void>(builder: (_) => const KycScreen()),
                    ),
                    child: BwpStatusPill.kyc(user.kycStatus),
                  ),
                ],
              ),
            const SizedBox(height: 14),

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
                    const Icon(Icons.wifi_off_rounded, color: BwpColors.warning),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        l10n.t('offline_notice'),
                        style: const TextStyle(
                          color: Color(0xFF78350F),
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ],
                ),
              ),

            // KYC Gate Reminder Banner
            if (user != null && !user.isKycApproved)
              Card(
                color: scheme.secondaryContainer.withValues(alpha: 0.45),
                margin: const EdgeInsets.only(bottom: 14),
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Row(
                    children: [
                      Icon(Icons.verified_user_outlined, color: scheme.secondary),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          l10n.t('kyc_required_banner'),
                          style: const TextStyle(fontWeight: FontWeight.w600),
                        ),
                      ),
                      TextButton(
                        onPressed: () => Navigator.of(context).push(
                          MaterialPageRoute<void>(
                            builder: (_) => const KycScreen(),
                          ),
                        ),
                        child: const Text('Verify'),
                      ),
                    ],
                  ),
                ),
              ),

            // Fund Statistics Hero Card
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                gradient: const LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: [
                    BwpColors.sanghaMaroon,
                    Color(0xFF3E101C),
                  ],
                ),
                borderRadius: BorderRadius.circular(24),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text(
                        'BWP Public Welfare Ledger',
                        style: TextStyle(
                          color: BwpColors.saffronSoft,
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      GestureDetector(
                        onTap: () => onNavigateTab(3),
                        child: const Text(
                          'View Reports →',
                          style: TextStyle(
                            color: BwpColors.bodhiTealLight,
                            fontSize: 12.5,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Expanded(
                        child: _DashboardFundStat(
                          label: l10n.t('collected_funds'),
                          value: CurrencyFormatter.formatCompactPaise(collected),
                        ),
                      ),
                      Expanded(
                        child: _DashboardFundStat(
                          label: l10n.t('utilized_funds'),
                          value: CurrencyFormatter.formatCompactPaise(utilized),
                        ),
                      ),
                      Expanded(
                        child: _DashboardFundStat(
                          label: l10n.t('remaining_funds'),
                          value: CurrencyFormatter.formatCompactPaise(remaining),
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
                      backgroundColor: Colors.white.withValues(alpha: 0.16),
                      color: BwpColors.saffronLight,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    '${(utilizationRatio * 100).toStringAsFixed(1)}% directly deployed across verified welfare causes',
                    style: const TextStyle(color: Colors.white70, fontSize: 11.5),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // ₹1 / Day Seva Spotlight Card
            Card(
              child: InkWell(
                borderRadius: BorderRadius.circular(20),
                onTap: () => onNavigateTab(2),
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: BwpColors.saffronSoft,
                          borderRadius: BorderRadius.circular(16),
                        ),
                        child: const Icon(
                          Icons.spa_rounded,
                          color: BwpColors.saffron,
                          size: 28,
                        ),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              l10n.oneRupeeDay,
                              style: Theme.of(context).textTheme.titleMedium,
                            ),
                            const SizedBox(height: 3),
                            Text(
                              'Micro-seva starting at ₹30/month • Streak: ${controller.sevaStreakDays} days',
                              style: Theme.of(context).textTheme.bodyMedium,
                            ),
                          ],
                        ),
                      ),
                      const Icon(Icons.arrow_forward_ios_rounded, size: 16),
                    ],
                  ),
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Quick Actions Grid
            GridView.count(
              crossAxisCount: 2,
              crossAxisSpacing: 12,
              mainAxisSpacing: 12,
              childAspectRatio: 1.9,
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              children: [
                _QuickActionTile(
                  icon: Icons.volunteer_activism_outlined,
                  label: l10n.donateNow,
                  color: BwpColors.saffron,
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const DonationCheckoutScreen(),
                    ),
                  ),
                ),
                _QuickActionTile(
                  icon: Icons.receipt_long_outlined,
                  label: l10n.myGiving,
                  color: BwpColors.bodhiTeal,
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const MyGivingScreen(),
                    ),
                  ),
                ),
                _QuickActionTile(
                  icon: Icons.group_add_outlined,
                  label: l10n.referrals,
                  color: BwpColors.sanghaMaroon,
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const ReferralsScreen(),
                    ),
                  ),
                ),
                _QuickActionTile(
                  icon: Icons.verified_user_outlined,
                  label: l10n.kycVerification,
                  color: BwpColors.info,
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const KycScreen(),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 20),

            // Featured Welfare Causes
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  'Active Welfare Campaigns',
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                TextButton(
                  onPressed: () => onNavigateTab(1),
                  child: const Text('See All'),
                ),
              ],
            ),
            const SizedBox(height: 6),
            if (controller.causes.isEmpty)
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text('Pull to refresh active campaigns.'),
                ),
              )
            else
              ...controller.causes.take(3).map(
                    (cause) => Padding(
                      padding: const EdgeInsets.only(bottom: 10),
                      child: Card(
                        child: ListTile(
                          contentPadding: const EdgeInsets.all(14),
                          leading: _CauseThumbnail(
                            imageUrl: controller.resolveMediaUrl(cause.imageUrl),
                            fallbackColor: scheme.primaryContainer,
                            iconColor: scheme.primary,
                          ),
                          title: Text(
                            cause.title,
                            style: const TextStyle(fontWeight: FontWeight.w700),
                          ),
                          subtitle: Text(
                            '${cause.categoryLabel?.isNotEmpty == true ? cause.categoryLabel! : cause.category} • ${CurrencyFormatter.formatCompactPaise(cause.collectedPaise)} / ${CurrencyFormatter.formatCompactPaise(cause.targetPaise > 0 ? cause.targetPaise : cause.minAllocationPaise)}',
                          ),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () => Navigator.of(context).push(
                            MaterialPageRoute<void>(
                              builder: (_) => CauseDetailScreen(cause: cause),
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),
          ],
        ),
      ),
    );
  }
}

class _CauseThumbnail extends StatelessWidget {
  const _CauseThumbnail({
    required this.imageUrl,
    required this.fallbackColor,
    required this.iconColor,
  });

  final String? imageUrl;
  final Color fallbackColor;
  final Color iconColor;

  @override
  Widget build(BuildContext context) {
    if (imageUrl != null && imageUrl!.isNotEmpty) {
      return ClipRRect(
        borderRadius: BorderRadius.circular(12),
        child: Image.network(
          imageUrl!,
          width: 52,
          height: 52,
          fit: BoxFit.cover,
          errorBuilder: (_, __, ___) => _fallback(),
        ),
      );
    }
    return _fallback();
  }

  Widget _fallback() => Container(
        width: 52,
        height: 52,
        decoration: BoxDecoration(
          color: fallbackColor,
          borderRadius: BorderRadius.circular(12),
        ),
        child: Icon(Icons.favorite_outline_rounded, color: iconColor),
      );
}

class _DashboardFundStat extends StatelessWidget {
  const _DashboardFundStat({required this.label, required this.value});
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: const TextStyle(color: Colors.white70, fontSize: 11.5),
        ),
        const SizedBox(height: 4),
        Text(
          value,
          style: const TextStyle(
            color: Colors.white,
            fontSize: 17,
            fontWeight: FontWeight.w900,
          ),
        ),
      ],
    );
  }
}

class _QuickActionTile extends StatelessWidget {
  const _QuickActionTile({
    required this.icon,
    required this.label,
    required this.color,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final Color color;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(20),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          child: Row(
            children: [
              CircleAvatar(
                radius: 18,
                backgroundColor: color.withValues(alpha: 0.14),
                child: Icon(icon, size: 18, color: color),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  label,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 13,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
