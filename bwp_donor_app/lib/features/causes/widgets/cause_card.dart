import 'package:flutter/material.dart';

import '../../../core/constants/currency_formatter.dart';
import '../../../core/l10n/app_localizations.dart';
import '../../../core/models/domain_models.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/widgets/bwp_widgets.dart';

/// Shared campaign card used across HomeTab and CausesTab without duplicating layout.
class CauseCard extends StatelessWidget {
  const CauseCard({
    super.key,
    required this.cause,
    required this.onTapDetails,
    required this.onDonate,
  });

  final CauseItem cause;
  final VoidCallback onTapDetails;
  final VoidCallback onDonate;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final isActive = cause.status == CauseStatus.active;

    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: onTapDetails,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  BwpStatusPill(
                    label: cause.category,
                    color: BwpColors.saffronDark,
                    backgroundColor: BwpColors.saffronSoft,
                  ),
                  const Spacer(),
                  BwpStatusPill(
                    label: cause.status.apiValue,
                    color: isActive ? BwpColors.success : BwpColors.warning,
                    backgroundColor:
                        isActive ? BwpColors.sageSoft : BwpColors.saffronSoft,
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Text(
                cause.title,
                style: const TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w700,
                  color: BwpColors.textPrimary,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                cause.description,
                maxLines: 3,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  fontSize: 13.5,
                  color: BwpColors.textSecondary,
                  height: 1.4,
                ),
              ),
              const SizedBox(height: 12),
              if (cause.hasServerProgress) ...[
                _CampaignProgressBar(cause: cause),
                const SizedBox(height: 12),
              ] else ...[
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.symmetric(
                    horizontal: 10,
                    vertical: 7,
                  ),
                  decoration: BoxDecoration(
                    color: BwpColors.surfaceMuted,
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Text(
                    l10n.awaitingServerTotals,
                    style: const TextStyle(
                      fontSize: 11.5,
                      color: BwpColors.textSecondary,
                    ),
                  ),
                ),
                const SizedBox(height: 12),
              ],
              Row(
                children: [
                  Expanded(
                    child: Text(
                      '${l10n.minContribution}: ${CurrencyFormatter.formatPaise(cause.minAllocationPaise)}',
                      style: const TextStyle(
                        fontSize: 12.5,
                        fontWeight: FontWeight.w600,
                        color: BwpColors.textSecondary,
                      ),
                    ),
                  ),
                  TextButton(
                    onPressed: onTapDetails,
                    child: Text(l10n.viewDetailsAction),
                  ),
                  const SizedBox(width: 6),
                  FilledButton(
                    onPressed: isActive ? onDonate : null,
                    style: FilledButton.styleFrom(
                      minimumSize: const Size(0, 38),
                      padding: const EdgeInsets.symmetric(horizontal: 14),
                    ),
                    child: Text(l10n.donateToCause),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _CampaignProgressBar extends StatelessWidget {
  const _CampaignProgressBar({required this.cause});

  final CauseItem cause;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final ratio = cause.progressRatio ?? 0.0;
    final percent = (ratio * 100).round();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Text(
              '${l10n.raisedLabel}: ${CurrencyFormatter.formatPaise(cause.collectedPaise!)}',
              style: const TextStyle(
                fontSize: 12.5,
                fontWeight: FontWeight.w700,
                color: BwpColors.sage,
              ),
            ),
            const Spacer(),
            Text(
              '${l10n.goalLabel}: ${CurrencyFormatter.formatPaise(cause.targetPaise!)} ($percent%)',
              style: const TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w600,
                color: BwpColors.textSecondary,
              ),
            ),
          ],
        ),
        const SizedBox(height: 6),
        ClipRRect(
          borderRadius: BorderRadius.circular(6),
          child: LinearProgressIndicator(
            value: ratio,
            minHeight: 8,
            backgroundColor: BwpColors.surfaceMuted,
            color: BwpColors.sage,
          ),
        ),
      ],
    );
  }
}
