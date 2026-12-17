import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/models/bwp_models.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/utils/currency_formatter.dart';
import '../../core/widgets/bwp_widgets.dart';
import 'donation_checkout_screen.dart';
import 'receipt_screen.dart';

class MyGivingScreen extends StatefulWidget {
  const MyGivingScreen({super.key});

  @override
  State<MyGivingScreen> createState() => _MyGivingScreenState();
}

class _MyGivingScreenState extends State<MyGivingScreen> {
  DonationIntentStatus? _filterStatus;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final controller = context.watch<BwpAppController>();
    final causeNames = {for (final c in controller.causes) c.id: c.title};

    final paidDonations = controller.donations
        .where((d) => d.status == DonationIntentStatus.paid)
        .toList();
    final totalPaidPaise =
        paidDonations.fold<int>(0, (sum, d) => sum + d.amountPaise);

    final filtered = controller.donations.where((d) {
      if (_filterStatus != null && d.status != _filterStatus) return false;
      return true;
    }).toList();

    return Scaffold(
      appBar: AppBar(title: Text(l10n.myGiving)),
      body: RefreshIndicator(
        onRefresh: controller.refreshAllData,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Verified Giving Summary Card
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                gradient: const LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: [BwpColors.royalBlue, BwpColors.cobaltBlue, BwpColors.skyAccent],
                ),
                borderRadius: BorderRadius.circular(18),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Total Verified Giving',
                          style: TextStyle(
                            color: Colors.white70,
                            fontSize: 12.5,
                            fontWeight: FontWeight.w500,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          CurrencyFormatter.formatPaise(totalPaidPaise),
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 24,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          '${paidDonations.length} verified transactions • ${controller.mandates.where((m) => m.status == MandateStatus.active).length} active mandates',
                          style: const TextStyle(
                            color: Colors.white70,
                            fontSize: 12,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const Icon(
                    Icons.workspace_premium_rounded,
                    color: BwpColors.skyLight,
                    size: 42,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Status Filter Chips
            SizedBox(
              height: 40,
              child: ListView(
                scrollDirection: Axis.horizontal,
                children: [
                  FilterChip(
                    selected: _filterStatus == null,
                    label: const Text('All'),
                    onSelected: (_) => setState(() => _filterStatus = null),
                  ),
                  const SizedBox(width: 8),
                  FilterChip(
                    selected: _filterStatus == DonationIntentStatus.paid,
                    label: const Text('Verified Paid'),
                    onSelected: (_) => setState(
                      () => _filterStatus = DonationIntentStatus.paid,
                    ),
                  ),
                  const SizedBox(width: 8),
                  FilterChip(
                    selected:
                        _filterStatus == DonationIntentStatus.pendingPayment,
                    label: const Text('Pending'),
                    onSelected: (_) => setState(
                      () => _filterStatus = DonationIntentStatus.pendingPayment,
                    ),
                  ),
                  const SizedBox(width: 8),
                  FilterChip(
                    selected: _filterStatus == DonationIntentStatus.failed,
                    label: const Text('Failed'),
                    onSelected: (_) => setState(
                      () => _filterStatus = DonationIntentStatus.failed,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            if (filtered.isEmpty)
              BwpEmptyState(
                icon: Icons.volunteer_activism_outlined,
                title: 'No donations recorded yet',
                subtitle:
                    'Explore active BWP welfare causes and make your first verified contribution.',
                actionLabel: l10n.donateNow,
                onAction: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => const DonationCheckoutScreen(),
                  ),
                ),
              )
            else
              ...filtered.map(
                (intent) => Card(
                  margin: const EdgeInsets.only(bottom: 12),
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              CurrencyFormatter.formatPaise(intent.amountPaise),
                              style: const TextStyle(
                                fontSize: 17,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                            BwpStatusPill.donation(intent.status),
                          ],
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Date: ${intent.createdAt.toLocal().toString().substring(0, 16)}',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                        const SizedBox(height: 8),
                        ...intent.allocations.map(
                          (a) => Padding(
                            padding: const EdgeInsets.only(bottom: 2),
                            child: Text(
                              '• ${causeNames[a.causeId] ?? a.causeId.substring(0, 8)}: ${CurrencyFormatter.formatPaise(a.amountPaise)}',
                              style: const TextStyle(fontSize: 13),
                            ),
                          ),
                        ),
                        const SizedBox(height: 10),
                        if (intent.isVerifiedPaid)
                          SizedBox(
                            width: double.infinity,
                            child: FilledButton.tonalIcon(
                              onPressed: () => Navigator.of(context).push(
                                MaterialPageRoute<void>(
                                  builder: (_) => ReceiptScreen(intent: intent),
                                ),
                              ),
                              icon: const Icon(Icons.receipt_long_rounded),
                              label: Text(l10n.digitalReceipt),
                            ),
                          )
                        else
                          SizedBox(
                            width: double.infinity,
                            child: OutlinedButton.icon(
                              onPressed: () => controller
                                  .verifyPaymentStatusOnServer(intent.id),
                              icon: const Icon(Icons.sync_rounded),
                              label: const Text('Re-check Server Status'),
                            ),
                          ),
                      ],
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
