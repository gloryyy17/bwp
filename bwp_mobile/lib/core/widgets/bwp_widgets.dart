import 'package:flutter/material.dart';

import '../models/bwp_models.dart';
import '../theme/bwp_colors.dart';

class BwpStatusPill extends StatelessWidget {
  const BwpStatusPill({
    super.key,
    required this.label,
    required this.color,
    this.icon,
  });

  final String label;
  final Color color;
  final IconData? icon;

  factory BwpStatusPill.kyc(KycStatus status) {
    return switch (status) {
      KycStatus.approved => const BwpStatusPill(
          label: 'APPROVED',
          color: BwpColors.success,
          icon: Icons.verified_rounded,
        ),
      KycStatus.submitted => const BwpStatusPill(
          label: 'IN REVIEW',
          color: BwpColors.info,
          icon: Icons.hourglass_top_rounded,
        ),
      KycStatus.correctionRequired => const BwpStatusPill(
          label: 'CORRECTION NEEDED',
          color: BwpColors.warning,
          icon: Icons.edit_document,
        ),
      KycStatus.rejected => const BwpStatusPill(
          label: 'REJECTED',
          color: BwpColors.error,
          icon: Icons.cancel_rounded,
        ),
      KycStatus.pending => const BwpStatusPill(
          label: 'KYC PENDING',
          color: BwpColors.warning,
          icon: Icons.badge_outlined,
        ),
    };
  }

  factory BwpStatusPill.donation(DonationIntentStatus status) {
    return switch (status) {
      DonationIntentStatus.paid => const BwpStatusPill(
          label: 'VERIFIED PAID',
          color: BwpColors.success,
          icon: Icons.check_circle_rounded,
        ),
      DonationIntentStatus.pendingPayment => const BwpStatusPill(
          label: 'AWAITING GATEWAY',
          color: BwpColors.info,
          icon: Icons.sync_rounded,
        ),
      DonationIntentStatus.failed => const BwpStatusPill(
          label: 'FAILED',
          color: BwpColors.error,
          icon: Icons.error_outline_rounded,
        ),
      DonationIntentStatus.refunded => const BwpStatusPill(
          label: 'REFUNDED',
          color: BwpColors.warning,
          icon: Icons.replay_rounded,
        ),
      DonationIntentStatus.cancelled => const BwpStatusPill(
          label: 'CANCELLED',
          color: BwpColors.lightTextSecondary,
          icon: Icons.block_rounded,
        ),
      DonationIntentStatus.created => const BwpStatusPill(
          label: 'INTENT CREATED',
          color: BwpColors.saffron,
          icon: Icons.receipt_long_rounded,
        ),
    };
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.14),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: color.withValues(alpha: 0.35)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (icon != null) ...[
            Icon(icon, size: 14, color: color),
            const SizedBox(width: 5),
          ],
          Text(
            label,
            style: TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w800,
              letterSpacing: 0.3,
              color: color,
            ),
          ),
        ],
      ),
    );
  }
}

class BwpDevModeBanner extends StatelessWidget {
  const BwpDevModeBanner({super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
      color: BwpColors.sanghaMaroon,
      child: const Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(Icons.science_rounded, size: 15, color: BwpColors.saffronSoft),
          SizedBox(width: 8),
          Flexible(
            child: Text(
              'DEV SANDBOX MODE • Contract simulation only (not live money)',
              style: TextStyle(
                color: Colors.white,
                fontSize: 11.5,
                fontWeight: FontWeight.w700,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class BwpEmptyState extends StatelessWidget {
  const BwpEmptyState({
    super.key,
    required this.icon,
    required this.title,
    required this.subtitle,
    this.actionLabel,
    this.onAction,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(28),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              padding: const EdgeInsets.all(18),
              decoration: BoxDecoration(
                color: scheme.primaryContainer.withValues(alpha: 0.45),
                shape: BoxShape.circle,
              ),
              child: Icon(icon, size: 36, color: scheme.primary),
            ),
            const SizedBox(height: 16),
            Text(
              title,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 6),
            Text(
              subtitle,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            if (actionLabel != null && onAction != null) ...[
              const SizedBox(height: 16),
              OutlinedButton(
                onPressed: onAction,
                child: Text(actionLabel!),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
