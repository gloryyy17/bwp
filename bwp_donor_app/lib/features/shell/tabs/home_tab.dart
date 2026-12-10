import 'package:flutter/material.dart';

import '../../../core/l10n/app_localizations.dart';
import '../../../core/models/domain_models.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/widgets/bwp_widgets.dart';
import '../../causes/widgets/cause_card.dart';
import '../shell_controller.dart';

class HomeTab extends StatelessWidget {
  const HomeTab({
    super.key,
    required this.controller,
    required this.onOpenDailyGiving,
    required this.onOpenCauseDetail,
  });

  final BwpShellController controller;
  final VoidCallback onOpenDailyGiving;
  final ValueChanged<CauseItem> onOpenCauseDetail;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final categories = [
      (
        'HEALTHCARE',
        Icons.medical_services_outlined,
        l10n.categoryHealthcare,
        BwpColors.maroon,
      ),
      (
        'EDUCATION',
        Icons.school_outlined,
        l10n.categoryEducation,
        BwpColors.saffronDark,
      ),
      (
        'FOOD_RELIEF',
        Icons.rice_bowl_outlined,
        l10n.categoryFoodRelief,
        BwpColors.sage,
      ),
      (
        'MONASTIC_AID',
        Icons.temple_buddhist_outlined,
        l10n.categoryMonasticAid,
        BwpColors.saffron,
      ),
    ];

    return RefreshIndicator(
      onRefresh: controller.loadInitialData,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
        children: [
          if (controller.config.mockMode) ...[
            MockContractBanner(
              badgeLabel: l10n.mockModeBadge,
              message: l10n.mockModeDisclaimer,
            ),
            const SizedBox(height: 16),
          ],
          _HeroMissionCard(
            title: l10n.homeGreeting,
            subtitle: l10n.homeSubtitle,
            backendReachable: controller.backendReachable,
            connectedLabel: l10n.backendConnected,
            offlineLabel: l10n.backendOffline,
          ),
          const SizedBox(height: 16),
          _DailyRupeeSpotlightCard(
            title: l10n.dailyRupeeBannerTitle,
            subtitle: l10n.dailyRupeeBannerSubtitle,
            ctaLabel: l10n.joinDailyRupee,
            onTap: onOpenDailyGiving,
          ),
          const SizedBox(height: 22),
          SectionHeader(title: l10n.welfareCategories),
          const SizedBox(height: 10),
          GridView.count(
            crossAxisCount: 2,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            mainAxisSpacing: 10,
            crossAxisSpacing: 10,
            childAspectRatio: 2.5,
            children: categories.map((item) {
              return Card(
                child: InkWell(
                  borderRadius: BorderRadius.circular(16),
                  onTap: () => controller.openCausesForCategory(item.$1),
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 12),
                    child: Row(
                      children: [
                        CircleAvatar(
                          radius: 16,
                          backgroundColor: item.$4.withValues(alpha: 0.12),
                          child: Icon(item.$2, size: 18, color: item.$4),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Text(
                            item.$3,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontSize: 13.5,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              );
            }).toList(),
          ),
          const SizedBox(height: 22),
          SectionHeader(
            title: l10n.featuredCauses,
            actionLabel: l10n.viewAll,
            onAction: () => controller.openCausesForCategory(null),
          ),
          const SizedBox(height: 8),
          if (controller.isLoading && controller.causes.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 28),
              child: Center(child: CircularProgressIndicator()),
            )
          else if (controller.errorMessage != null && controller.causes.isEmpty)
            BwpStateCard(
              icon: Icons.cloud_off_rounded,
              title: l10n.backendOffline,
              subtitle: controller.errorMessage!,
              actionLabel: l10n.retry,
              onAction: controller.loadInitialData,
            )
          else if (controller.causes.isEmpty)
            BwpStateCard(
              icon: Icons.volunteer_activism_outlined,
              title: l10n.noCausesAvailable,
              subtitle: l10n.comingNextStep,
              actionLabel: l10n.refresh,
              onAction: controller.loadInitialData,
            )
          else
            ...controller.causes.map(
              (cause) => Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: CauseCard(
                  cause: cause,
                  onTapDetails: () => onOpenCauseDetail(cause),
                  onDonate: () => controller.startDonationForCause(cause),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _HeroMissionCard extends StatelessWidget {
  const _HeroMissionCard({
    required this.title,
    required this.subtitle,
    required this.backendReachable,
    required this.connectedLabel,
    required this.offlineLabel,
  });

  final String title;
  final String subtitle;
  final bool? backendReachable;
  final String connectedLabel;
  final String offlineLabel;

  @override
  Widget build(BuildContext context) {
    final isConnected = backendReachable == true;
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [BwpColors.maroon, Color(0xFF8C283E)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (backendReachable != null)
            BwpStatusPill(
              label: isConnected ? connectedLabel : offlineLabel,
              icon: isConnected
                  ? Icons.verified_outlined
                  : Icons.warning_amber_rounded,
              color: isConnected ? BwpColors.success : BwpColors.warning,
              backgroundColor: Colors.white,
            ),
          const SizedBox(height: 12),
          Text(
            title,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 22,
              fontWeight: FontWeight.w800,
              letterSpacing: -0.3,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            subtitle,
            style: TextStyle(
              color: Colors.white.withValues(alpha: 0.9),
              fontSize: 13.5,
              height: 1.45,
            ),
          ),
        ],
      ),
    );
  }
}

class _DailyRupeeSpotlightCard extends StatelessWidget {
  const _DailyRupeeSpotlightCard({
    required this.title,
    required this.subtitle,
    required this.ctaLabel,
    required this.onTap,
  });

  final String title;
  final String subtitle;
  final String ctaLabel;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: BwpColors.sageSoft,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            Container(
              width: 48,
              height: 48,
              decoration: BoxDecoration(
                color: BwpColors.sage,
                borderRadius: BorderRadius.circular(14),
              ),
              alignment: Alignment.center,
              child: const Text(
                '₹1',
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 18,
                  fontWeight: FontWeight.w800,
                ),
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: const TextStyle(
                      fontSize: 15.5,
                      fontWeight: FontWeight.w700,
                      color: BwpColors.textPrimary,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    subtitle,
                    style: const TextStyle(
                      fontSize: 12.5,
                      color: BwpColors.textSecondary,
                      height: 1.35,
                    ),
                  ),
                  const SizedBox(height: 8),
                  TextButton.icon(
                    onPressed: onTap,
                    style: TextButton.styleFrom(
                      padding: EdgeInsets.zero,
                      minimumSize: Size.zero,
                      tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                      foregroundColor: BwpColors.sage,
                    ),
                    icon: const Icon(Icons.arrow_forward_rounded, size: 16),
                    label: Text(
                      ctaLabel,
                      style: const TextStyle(fontWeight: FontWeight.w700),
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
