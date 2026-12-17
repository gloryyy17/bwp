import 'package:flutter/material.dart';

import '../models/bwp_models.dart';
import '../theme/bwp_colors.dart';
import '../utils/campaign_catalog.dart';
import '../utils/currency_formatter.dart';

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
          color: BwpColors.cobaltBlue,
          icon: Icons.receipt_long_rounded,
        ),
    };
  }

  factory BwpStatusPill.cause(WelfareCause cause) {
    if (cause.isCompleted) {
      return const BwpStatusPill(
        label: 'Completed',
        color: BwpColors.success,
        icon: Icons.check_circle_outline_rounded,
      );
    }
    if (cause.isUrgent) {
      return const BwpStatusPill(
        label: 'Urgent',
        color: BwpColors.error,
        icon: Icons.priority_high_rounded,
      );
    }
    if (cause.status == CauseStatus.paused) {
      return const BwpStatusPill(
        label: 'Paused',
        color: BwpColors.warning,
        icon: Icons.pause_circle_outline_rounded,
      );
    }
    return const BwpStatusPill(
      label: 'Active',
      color: BwpColors.skyAccent,
      icon: Icons.bolt_rounded,
    );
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
          Flexible(
            child: Text(
              label,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.w600,
                letterSpacing: 0.2,
                color: color,
              ),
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
      color: BwpColors.royalBlue,
      child: const Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(Icons.science_rounded, size: 15, color: BwpColors.skyLight),
          SizedBox(width: 8),
          Flexible(
            child: Text(
              'DEV SANDBOX MODE • Contract simulation only (not live money)',
              style: TextStyle(
                color: Colors.white,
                fontSize: 11.5,
                fontWeight: FontWeight.w500,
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
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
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

/// High-contrast campaign image loader that renders a verified live image URL
/// (when provided by Admin Web/backend) with an instant category-matched local
/// asset fallback so no campaign card ever shows broken images or icons.
class BwpCampaignImage extends StatelessWidget {
  const BwpCampaignImage({
    super.key,
    required this.cause,
    this.resolvedNetworkUrl,
    this.height,
    this.width,
    this.borderRadius,
  });

  final WelfareCause cause;
  final String? resolvedNetworkUrl;
  final double? height;
  final double? width;
  final BorderRadius? borderRadius;

  @override
  Widget build(BuildContext context) {
    final fallbackAsset = CampaignCatalog.assetForCause(cause);
    final url = resolvedNetworkUrl?.trim() ?? '';

    Widget img;
    if (url.isNotEmpty) {
      img = Image.network(
        url,
        width: width ?? double.infinity,
        height: height,
        fit: BoxFit.cover,
        errorBuilder: (_, __, ___) => Image.asset(
          fallbackAsset,
          width: width ?? double.infinity,
          height: height,
          fit: BoxFit.cover,
        ),
      );
    } else {
      img = Image.asset(
        fallbackAsset,
        width: width ?? double.infinity,
        height: height,
        fit: BoxFit.cover,
      );
    }

    if (borderRadius != null) {
      return ClipRRect(borderRadius: borderRadius!, child: img);
    }
    return img;
  }
}

/// Broad, edge-to-edge horizontal moving announcement & total-funds ticker
/// spanning the full screen width without outer card padding.
class BwpBroadTickerStrip extends StatefulWidget {
  const BwpBroadTickerStrip({
    super.key,
    required this.collectedPaise,
    required this.utilizedPaise,
    required this.remainingPaise,
    this.activeCampaignCount = 7,
    this.onTap,
  });

  final int collectedPaise;
  final int utilizedPaise;
  final int remainingPaise;
  final int activeCampaignCount;
  final VoidCallback? onTap;

  @override
  State<BwpBroadTickerStrip> createState() => _BwpBroadTickerStripState();
}

class _BwpBroadTickerStripState extends State<BwpBroadTickerStrip>
    with SingleTickerProviderStateMixin {
  late final AnimationController _marqueeCtrl;

  @override
  void initState() {
    super.initState();
    _marqueeCtrl = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 18),
      lowerBound: 0.0,
      upperBound: 0.25,
    )..repeat();
  }

  @override
  void dispose() {
    _marqueeCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final collected = CurrencyFormatter.formatPaise(widget.collectedPaise);
    final utilized = CurrencyFormatter.formatPaise(widget.utilizedPaise);
    final remaining = CurrencyFormatter.formatPaise(widget.remainingPaise);

    final segment = Padding(
      padding: const EdgeInsets.symmetric(horizontal: 20),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 8,
            height: 8,
            decoration: const BoxDecoration(
              color: BwpColors.skyLight,
              shape: BoxShape.circle,
            ),
          ),
          const SizedBox(width: 10),
          Text(
            'TOTAL WELFARE FUNDS: $collected   •   UTILIZED: $utilized   •   AVAILABLE CORPUS: $remaining   •   ${widget.activeCampaignCount} ACTIVE SECTORS   •   100% AUDITED PUBLIC LEDGER',
            style: const TextStyle(
              color: Colors.white,
              fontSize: 12.5,
              fontWeight: FontWeight.w500,
              letterSpacing: 0.2,
            ),
          ),
        ],
      ),
    );

    return Material(
      color: BwpColors.royalBlue,
      child: InkWell(
        onTap: widget.onTap,
        child: Container(
          width: double.infinity,
          height: 48,
          decoration: const BoxDecoration(
            color: BwpColors.royalBlue,
            border: Border(
              top: BorderSide(color: BwpColors.royalBlueDark, width: 1),
              bottom: BorderSide(color: BwpColors.skyAccent, width: 2.5),
            ),
          ),
          child: Row(
            children: [
              Container(
                height: double.infinity,
                padding: const EdgeInsets.symmetric(horizontal: 14),
                color: BwpColors.skyAccent,
                alignment: Alignment.center,
                child: const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(
                      Icons.account_balance_wallet_rounded,
                      size: 16,
                      color: Colors.white,
                    ),
                    SizedBox(width: 6),
                    Text(
                      'LIVE FUNDS',
                      style: TextStyle(
                        color: Colors.white,
                        fontSize: 11,
                        fontWeight: FontWeight.w600,
                        letterSpacing: 0.5,
                      ),
                    ),
                  ],
                ),
              ),
              Expanded(
                child: ClipRect(
                  child: OverflowBox(
                    minWidth: 0,
                    maxWidth: double.infinity,
                    alignment: Alignment.centerLeft,
                    child: AnimatedBuilder(
                      animation: _marqueeCtrl,
                      builder: (context, child) {
                        return FractionalTranslation(
                          translation: Offset(-_marqueeCtrl.value, 0),
                          child: child,
                        );
                      },
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: List.generate(4, (_) => segment),
                      ),
                    ),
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
