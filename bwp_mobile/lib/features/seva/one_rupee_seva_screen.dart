import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/models/bwp_models.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/utils/currency_formatter.dart';
import '../../core/widgets/bwp_widgets.dart';
import '../kyc/kyc_screen.dart';

class OneRupeeSevaScreen extends StatefulWidget {
  const OneRupeeSevaScreen({super.key});

  @override
  State<OneRupeeSevaScreen> createState() => _OneRupeeSevaScreenState();
}

class _OneRupeeSevaScreenState extends State<OneRupeeSevaScreen> {
  // ₹1/day plans mapped to backend MandateFrequency & exact integer paise
  static const List<
      ({
        String title,
        String subtitle,
        int paise,
        MandateFrequency frequency,
        String impact,
      })> _plans = [
    (
      title: '₹30 / Month',
      subtitle: '₹1 per day • Monthly auto-seva',
      paise: 3000,
      frequency: MandateFrequency.monthly,
      impact: 'Provides 1 rural student monthly study supplies',
    ),
    (
      title: '₹90 / Quarter',
      subtitle: '₹1 per day • Quarterly auto-seva',
      paise: 9000,
      frequency: MandateFrequency.quarterly,
      impact: 'Funds essential geriatric medicines at a vihara clinic',
    ),
    (
      title: '₹365 / Year',
      subtitle: '₹1 per day • Full year Sankalpa',
      paise: 36500,
      frequency: MandateFrequency.yearly,
      impact: 'Sustains warm annadaan meals for 12 community elders',
    ),
    (
      title: '₹7 / Week',
      subtitle: '₹1 per day • Weekly micro-pledge',
      paise: 700,
      frequency: MandateFrequency.weekly,
      impact: 'Supports daily monastery drinking water & care',
    ),
  ];

  int _selectedPlanIdx = 0;
  PaymentProvider _provider = PaymentProvider.razorpay;

  Future<void> _activateMandate() async {
    final controller = context.read<BwpAppController>();
    final plan = _plans[_selectedPlanIdx];
    final provider = controller.isDevMockActive ? PaymentProvider.mock : _provider;
    final created = await controller.createMandate(
      provider: provider,
      amountPaise: plan.paise,
      frequency: plan.frequency,
    );
    if (!mounted) return;
    if (created != null) {
      await controller.markTodaySevaCheckedIn();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'Activated ${plan.title} recurring seva mandate (${created.providerMandateId}).',
          ),
        ),
      );
    } else if (controller.errorMessage != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(controller.errorMessage!)),
      );
    }
  }

  Future<void> _confirmCancelMandate(RecurringMandateItem mandate) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Cancel Recurring Mandate?'),
        content: const Text(
          'Cancelled mandates cannot be reactivated later. If you only want a temporary break, choose Pause instead.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Keep Mandate'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: BwpColors.error),
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Cancel Permanently'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    await context.read<BwpAppController>().updateMandateStatus(
          mandateId: mandate.id,
          newStatus: MandateStatus.cancelled,
        );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final controller = context.watch<BwpAppController>();
    final user = controller.user;
    final selectedPlan = _plans[_selectedPlanIdx];

    return Scaffold(
      appBar: AppBar(title: Text(l10n.oneRupeeDay)),
      body: RefreshIndicator(
        onRefresh: controller.refreshAllData,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Hero Banner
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
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text(
                        '₹1 / DAY DHAMMA SEVA',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 12.5,
                          fontWeight: FontWeight.w600,
                          letterSpacing: 0.5,
                        ),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 10,
                          vertical: 4,
                        ),
                        decoration: BoxDecoration(
                          color: Colors.black.withValues(alpha: 0.18),
                          borderRadius: BorderRadius.circular(999),
                        ),
                        child: Text(
                          '${controller.sevaStreakDays} Day Streak',
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 12,
                            fontWeight: FontWeight.w500,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  const Text(
                    'Small Daily Compassion, Lasting Sangha Impact',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 19,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    'Commit ₹1 per day via an audited recurring mandate. Pause or cancel anytime with zero lock-in.',
                    style: TextStyle(
                      color: Colors.white.withValues(alpha: 0.92),
                      fontSize: 13,
                    ),
                  ),
                  const SizedBox(height: 12),
                  OutlinedButton.icon(
                    onPressed: controller.markTodaySevaCheckedIn,
                    style: OutlinedButton.styleFrom(
                      foregroundColor: Colors.white,
                      side: const BorderSide(color: Colors.white70),
                    ),
                    icon: const Icon(Icons.check_circle_outline_rounded),
                    label: const Text('Log Today\'s ₹1 Seva Sankalpa'),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),

            // Plan Selection
            Text(
              'Choose Your ₹1/Day Cadence',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 10),
            ...List.generate(_plans.length, (i) {
              final p = _plans[i];
              final selected = _selectedPlanIdx == i;
              return Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Card(
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(18),
                    side: BorderSide(
                      color: selected
                          ? BwpColors.royalBlue
                          : Theme.of(context).colorScheme.outlineVariant,
                      width: selected ? 2 : 1,
                    ),
                  ),
                  child: ListTile(
                    onTap: () => setState(() => _selectedPlanIdx = i),
                    leading: Icon(
                      selected
                          ? Icons.radio_button_checked_rounded
                          : Icons.radio_button_unchecked_rounded,
                      color: selected
                          ? BwpColors.royalBlue
                          : Theme.of(context).colorScheme.onSurfaceVariant,
                    ),
                    title: Text(
                      p.title,
                      style: const TextStyle(fontWeight: FontWeight.w600),
                    ),
                    subtitle: Text('${p.subtitle}\n${p.impact}'),
                    isThreeLine: true,
                  ),
                ),
              );
            }),

            if (user != null && !user.isKycApproved)
              Card(
                color: BwpColors.warningSoft,
                child: ListTile(
                  leading: const Icon(
                    Icons.verified_user_outlined,
                    color: BwpColors.warning,
                  ),
                  title: const Text(
                    'KYC Approval Needed for Mandates',
                    style: TextStyle(
                      color: Color(0xFF78350F),
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                  trailing: TextButton(
                    onPressed: () => Navigator.of(context).push(
                      MaterialPageRoute<void>(builder: (_) => const KycScreen()),
                    ),
                    child: const Text('Verify'),
                  ),
                ),
              )
            else ...[
              const SizedBox(height: 6),
              DropdownButtonFormField<PaymentProvider>(
                initialValue: _provider,
                decoration: const InputDecoration(labelText: 'Mandate Provider'),
                items: PaymentProvider.values
                    .where(
                      (p) =>
                          p != PaymentProvider.mock ||
                          controller.config.allowDevMockTools,
                    )
                    .map(
                      (p) => DropdownMenuItem(
                        value: p,
                        child: Text(p.displayName),
                      ),
                    )
                    .toList(),
                onChanged: (val) {
                  if (val != null) setState(() => _provider = val);
                },
              ),
              const SizedBox(height: 12),
              FilledButton.icon(
                onPressed: controller.isBusy ? null : _activateMandate,
                icon: const Icon(Icons.autorenew_rounded),
                label: Text('Start ${selectedPlan.title} Mandate'),
              ),
            ],

            const SizedBox(height: 22),
            Text(
              '${l10n.recurringMandates} (${controller.mandates.length})',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 10),
            if (controller.mandates.isEmpty)
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text('No recurring mandates active yet.'),
                ),
              )
            else
              ...controller.mandates.map(
                (m) => Card(
                  margin: const EdgeInsets.only(bottom: 10),
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              '${CurrencyFormatter.formatPaise(m.amountPaise)} • ${m.frequency.label}',
                              style: const TextStyle(
                                fontWeight: FontWeight.w600,
                                fontSize: 15,
                              ),
                            ),
                            BwpStatusPill(
                              label: m.status.apiValue,
                              color: switch (m.status) {
                                MandateStatus.active => BwpColors.success,
                                MandateStatus.paused => BwpColors.warning,
                                MandateStatus.cancelled => BwpColors.error,
                                _ => BwpColors.info,
                              },
                            ),
                          ],
                        ),
                        const SizedBox(height: 4),
                        Text(
                          '${m.provider.displayName} • ${m.providerMandateId}',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                        if (m.status != MandateStatus.cancelled) ...[
                          const SizedBox(height: 12),
                          Row(
                            children: [
                              if (m.status == MandateStatus.paused ||
                                  m.status == MandateStatus.created)
                                Expanded(
                                  child: OutlinedButton.icon(
                                    onPressed: controller.isBusy
                                        ? null
                                        : () => controller.updateMandateStatus(
                                              mandateId: m.id,
                                              newStatus: MandateStatus.active,
                                            ),
                                    icon: const Icon(Icons.play_arrow_rounded),
                                    label: const Text('Resume'),
                                  ),
                                )
                              else
                                Expanded(
                                  child: OutlinedButton.icon(
                                    onPressed: controller.isBusy
                                        ? null
                                        : () => controller.updateMandateStatus(
                                              mandateId: m.id,
                                              newStatus: MandateStatus.paused,
                                            ),
                                    icon: const Icon(Icons.pause_rounded),
                                    label: const Text('Pause'),
                                  ),
                                ),
                              const SizedBox(width: 10),
                              Expanded(
                                child: OutlinedButton.icon(
                                  onPressed: controller.isBusy
                                      ? null
                                      : () => _confirmCancelMandate(m),
                                  style: OutlinedButton.styleFrom(
                                    foregroundColor: BwpColors.error,
                                  ),
                                  icon: const Icon(Icons.cancel_outlined),
                                  label: const Text('Cancel'),
                                ),
                              ),
                            ],
                          ),
                        ],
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
