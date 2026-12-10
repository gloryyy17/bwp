import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../../core/constants/currency_formatter.dart';
import '../../../core/l10n/app_localizations.dart';
import '../../../core/models/domain_models.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/widgets/bwp_widgets.dart';
import '../../auth/auth_controller.dart';
import '../../donate/donation_receipt_screen.dart';
import '../../my_giving/my_giving_controller.dart';
import '../../my_giving/widgets/monthly_giving_chart.dart';

class MyGivingTab extends StatelessWidget {
  const MyGivingTab({
    super.key,
    required this.authController,
    required this.myGivingController,
    required this.onOpenTransparency,
    required this.onOpenAuth,
  });

  final AuthController authController;
  final MyGivingController myGivingController;
  final VoidCallback onOpenTransparency;
  final VoidCallback onOpenAuth;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final dateFmt = DateFormat('dd MMM yyyy');

    return ListenableBuilder(
      listenable: Listenable.merge([authController, myGivingController]),
      builder: (context, _) {
        final isAuthenticated = authController.isAuthenticated;
        final donations = myGivingController.donations;
        final series = myGivingController.monthlySeries;

        return RefreshIndicator(
          onRefresh: () => myGivingController.loadHistory(
            isAuthenticated: isAuthenticated,
          ),
          child: ListView(
            padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
            children: [
              Text(
                l10n.myGivingTitle,
                style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
              ),
              const SizedBox(height: 4),
              Text(
                l10n.myGivingSubtitle,
                style: const TextStyle(
                  fontSize: 13.5,
                  color: BwpColors.textSecondary,
                ),
              ),
              const SizedBox(height: 16),
              if (!isAuthenticated)
                BwpStateCard(
                  icon: Icons.receipt_long_outlined,
                  title: l10n.myGivingTitle,
                  subtitle: l10n.myGivingRequiresAuth,
                  actionLabel: l10n.signInRegister,
                  onAction: onOpenAuth,
                )
              else if (myGivingController.isLoading && donations.isEmpty)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 32),
                  child: Center(child: CircularProgressIndicator()),
                )
              else ...[
                Row(
                  children: [
                    Expanded(
                      child: _MetricCard(
                        label: l10n.totalDonatedLabel,
                        value: CurrencyFormatter.formatPaise(
                          myGivingController.totalVerifiedPaise,
                        ),
                        accent: BwpColors.maroon,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: _MetricCard(
                        label: l10n.verifiedCountLabel,
                        value: '${myGivingController.verifiedCount}',
                        accent: BwpColors.sage,
                      ),
                    ),
                  ],
                ),
                if (series.isNotEmpty) ...[
                  const SizedBox(height: 16),
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            l10n.monthlyGivingTitle,
                            style: const TextStyle(
                              fontSize: 15,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                          const SizedBox(height: 12),
                          MonthlyGivingChart(points: series),
                        ],
                      ),
                    ),
                  ),
                ],
                const SizedBox(height: 18),
                SectionHeader(title: l10n.donationHistoryTitle),
                const SizedBox(height: 8),
                if (myGivingController.errorMessage != null)
                  BwpStateCard(
                    icon: Icons.info_outline_rounded,
                    title: l10n.donationHistoryTitle,
                    subtitle: myGivingController.errorMessage!,
                    actionLabel: l10n.retry,
                    onAction: () => myGivingController.loadHistory(
                      isAuthenticated: isAuthenticated,
                    ),
                  )
                else if (donations.isEmpty)
                  BwpStateCard(
                    icon: Icons.volunteer_activism_outlined,
                    title: l10n.donationHistoryTitle,
                    subtitle: l10n.noDonationsYet,
                  )
                else
                  ...donations.map(
                    (item) => Padding(
                      padding: const EdgeInsets.only(bottom: 10),
                      child: Card(
                        child: ListTile(
                          title: Text(
                            item.causeTitle ?? item.causeId,
                            style: const TextStyle(fontWeight: FontWeight.w700),
                          ),
                          subtitle: Text(
                            '${dateFmt.format(item.createdAt.toLocal())} • ${item.status.apiValue}',
                          ),
                          trailing: Text(
                            CurrencyFormatter.formatPaise(item.amountPaise),
                            style: const TextStyle(
                              fontWeight: FontWeight.w800,
                              fontSize: 15,
                              color: BwpColors.maroon,
                            ),
                          ),
                          onTap: () => Navigator.of(context).push(
                            MaterialPageRoute<void>(
                              builder: (_) =>
                                  DonationReceiptScreen(record: item),
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),
              ],
              const SizedBox(height: 16),
              Card(
                child: ListTile(
                  contentPadding: const EdgeInsets.all(16),
                  leading: const CircleAvatar(
                    backgroundColor: BwpColors.sageSoft,
                    child: Icon(
                      Icons.account_balance_outlined,
                      color: BwpColors.sage,
                    ),
                  ),
                  title: Text(
                    l10n.transparencyShortcut,
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                  subtitle: Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Text(l10n.transparencySubtitle),
                  ),
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: onOpenTransparency,
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}

class _MetricCard extends StatelessWidget {
  const _MetricCard({
    required this.label,
    required this.value,
    required this.accent,
  });

  final String label;
  final String value;
  final Color accent;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              label,
              style: const TextStyle(
                fontSize: 12,
                color: BwpColors.textSecondary,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              value,
              style: TextStyle(
                fontSize: 21,
                fontWeight: FontWeight.w800,
                color: accent,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
