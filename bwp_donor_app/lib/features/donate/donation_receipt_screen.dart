import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../core/constants/currency_formatter.dart';
import '../../core/l10n/app_localizations.dart';
import '../../core/models/domain_models.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/bwp_widgets.dart';

/// Displays an official donation receipt strictly for server-verified PAID records.
class DonationReceiptScreen extends StatelessWidget {
  const DonationReceiptScreen({
    super.key,
    required this.record,
  });

  final DonationIntentRecord record;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final dateFmt = DateFormat('dd MMM yyyy, hh:mm a');
    final verifiedDate = record.verifiedAt ?? record.createdAt;

    return Scaffold(
      appBar: AppBar(title: Text(l10n.receiptTitle)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (!record.isVerifiedPaid)
            BwpStateCard(
              icon: Icons.hourglass_top_rounded,
              title: l10n.paymentPendingTitle,
              subtitle: l10n.paymentPendingSubtitle,
            )
          else
            Card(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const CircleAvatar(
                          backgroundColor: BwpColors.sageSoft,
                          child: Icon(
                            Icons.verified_rounded,
                            color: BwpColors.success,
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                l10n.programFullName,
                                style: const TextStyle(
                                  fontWeight: FontWeight.w800,
                                  fontSize: 15,
                                ),
                              ),
                              const SizedBox(height: 2),
                              BwpStatusPill(
                                label: l10n.verifiedReceiptBadge,
                                color: BwpColors.success,
                                backgroundColor: BwpColors.sageSoft,
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 20),
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(16),
                      decoration: BoxDecoration(
                        color: BwpColors.surfaceMuted,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Column(
                        children: [
                          Text(
                            CurrencyFormatter.formatPaise(
                              record.amountPaise,
                              showZeroPaise: true,
                            ),
                            style: const TextStyle(
                              fontSize: 28,
                              fontWeight: FontWeight.w800,
                              color: BwpColors.maroon,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            record.causeTitle ?? record.causeId,
                            textAlign: TextAlign.center,
                            style: const TextStyle(
                              fontWeight: FontWeight.w600,
                              color: BwpColors.textPrimary,
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 18),
                    _ReceiptRow(
                      label: 'Donation Intent ID',
                      value: record.id,
                    ),
                    _ReceiptRow(
                      label: 'Verification Ref',
                      value: record.verificationReference ?? '-',
                    ),
                    if (record.providerPaymentId != null)
                      _ReceiptRow(
                        label: 'Gateway Payment ID',
                        value: record.providerPaymentId!,
                      ),
                    if (record.ledgerReference != null)
                      _ReceiptRow(
                        label: 'Ledger Reference',
                        value: record.ledgerReference!,
                      ),
                    _ReceiptRow(
                      label: 'Verified At',
                      value: dateFmt.format(verifiedDate.toLocal()),
                    ),
                    _ReceiptRow(
                      label: 'Idempotency Key',
                      value: record.idempotencyKey,
                    ),
                  ],
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _ReceiptRow extends StatelessWidget {
  const _ReceiptRow({
    required this.label,
    required this.value,
  });

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 7),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 130,
            child: Text(
              label,
              style: const TextStyle(
                fontSize: 12.5,
                color: BwpColors.textSecondary,
              ),
            ),
          ),
          Expanded(
            child: Text(
              value,
              textAlign: TextAlign.end,
              style: const TextStyle(
                fontSize: 12.5,
                fontWeight: FontWeight.w600,
                color: BwpColors.textPrimary,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
