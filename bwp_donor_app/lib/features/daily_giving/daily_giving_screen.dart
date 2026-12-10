import 'package:flutter/material.dart';

import '../../core/constants/currency_formatter.dart';
import '../../core/l10n/app_localizations.dart';
import '../../core/models/domain_models.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/bwp_widgets.dart';
import '../auth/auth_controller.dart';
import 'daily_giving_controller.dart';

class DailyGivingScreen extends StatefulWidget {
  const DailyGivingScreen({
    super.key,
    required this.controller,
    required this.authController,
    required this.onOpenAuth,
  });

  final DailyGivingController controller;
  final AuthController authController;
  final VoidCallback onOpenAuth;

  @override
  State<DailyGivingScreen> createState() => _DailyGivingScreenState();
}

class _DailyGivingScreenState extends State<DailyGivingScreen> {
  MandateFrequency _selectedFrequency = MandateFrequency.monthly;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      widget.controller.loadDailyGiving(
        isAuthenticated: widget.authController.isAuthenticated,
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.dailyRupeeBannerTitle)),
      body: ListenableBuilder(
        listenable: Listenable.merge([widget.controller, widget.authController]),
        builder: (context, _) {
          final stats = widget.controller.stats;
          final mandates = widget.controller.mandates;
          final isAuth = widget.authController.isAuthenticated;
          final kycApproved = widget.authController.kycStatus?.canDonate ?? false;

          return RefreshIndicator(
            onRefresh: () => widget.controller.loadDailyGiving(
              isAuthenticated: isAuth,
            ),
            child: ListView(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 28),
              children: [
                _HeroBanner(
                  title: l10n.dailyRupeeBannerTitle,
                  subtitle: l10n.dailyRupeeBannerSubtitle,
                ),
                const SizedBox(height: 16),
                if (widget.controller.isLoading && stats == null)
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: 20),
                    child: Center(child: CircularProgressIndicator()),
                  )
                else if (stats == null)
                  BwpStateCard(
                    icon: Icons.groups_outlined,
                    title: l10n.collectiveMembersLabel,
                    subtitle:
                        widget.controller.errorMessage ?? l10n.awaitingServerTotals,
                    actionLabel: l10n.retry,
                    onAction: () => widget.controller.loadDailyGiving(
                      isAuthenticated: isAuth,
                    ),
                  )
                else
                  Row(
                    children: [
                      Expanded(
                        child: _StatCard(
                          label: l10n.collectiveMembersLabel,
                          value: '${stats.activeMembersCount}',
                          icon: Icons.groups_rounded,
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: _StatCard(
                          label: l10n.dailyPoolLabel,
                          value: CurrencyFormatter.formatPaise(
                            stats.dailyPoolPaise,
                          ),
                          icon: Icons.savings_outlined,
                        ),
                      ),
                    ],
                  ),
                const SizedBox(height: 18),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text(
                          l10n.setupMandateTitle,
                          style: const TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        const SizedBox(height: 12),
                        Text(
                          l10n.mandateFrequencyLabel,
                          style: const TextStyle(
                            fontSize: 12.5,
                            color: BwpColors.textSecondary,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: MandateFrequency.values.map((freq) {
                            final selected = _selectedFrequency == freq;
                            return ChoiceChip(
                              label: Text(
                                '${freq.apiValue} • ${CurrencyFormatter.formatPaise(freq.dailyRupeeAmountPaise)}',
                              ),
                              selected: selected,
                              onSelected: (_) =>
                                  setState(() => _selectedFrequency = freq),
                            );
                          }).toList(),
                        ),
                        if (widget.controller.errorMessage != null &&
                            stats != null) ...[
                          const SizedBox(height: 10),
                          Text(
                            widget.controller.errorMessage!,
                            style: const TextStyle(
                              color: BwpColors.error,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ],
                        if (widget.controller.infoMessage != null) ...[
                          const SizedBox(height: 10),
                          Text(
                            widget.controller.infoMessage!,
                            style: const TextStyle(
                              color: BwpColors.sage,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ],
                        const SizedBox(height: 16),
                        if (!isAuth)
                          OutlinedButton(
                            onPressed: widget.onOpenAuth,
                            child: Text(l10n.signInRegister),
                          )
                        else
                          FilledButton(
                            onPressed: widget.controller.isMutating
                                ? null
                                : () => widget.controller.createMandate(
                                      frequency: _selectedFrequency,
                                      isAuthenticated: isAuth,
                                      kycApproved: kycApproved,
                                    ),
                            child: Text(l10n.activateDailyGivingAction),
                          ),
                      ],
                    ),
                  ),
                ),
                if (mandates.isNotEmpty) ...[
                  const SizedBox(height: 20),
                  SectionHeader(title: l10n.myMandatesTitle),
                  const SizedBox(height: 8),
                  ...mandates.map(
                    (mandate) => Padding(
                      padding: const EdgeInsets.only(bottom: 10),
                      child: Card(
                        child: Padding(
                          padding: const EdgeInsets.all(14),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  Expanded(
                                    child: Text(
                                      '${mandate.frequency.apiValue} • ${CurrencyFormatter.formatPaise(mandate.amountPaise)}',
                                      style: const TextStyle(
                                        fontWeight: FontWeight.w700,
                                        fontSize: 15,
                                      ),
                                    ),
                                  ),
                                  BwpStatusPill(
                                    label: mandate.status.apiValue,
                                    color:
                                        mandate.status == MandateStatus.active
                                            ? BwpColors.success
                                            : BwpColors.warning,
                                    backgroundColor:
                                        mandate.status == MandateStatus.active
                                            ? BwpColors.sageSoft
                                            : BwpColors.saffronSoft,
                                  ),
                                ],
                              ),
                              const SizedBox(height: 10),
                              Row(
                                children: [
                                  if (mandate.status == MandateStatus.active)
                                    TextButton(
                                      onPressed: widget.controller.isMutating
                                          ? null
                                          : () => widget.controller.updateStatus(
                                                mandateId: mandate.id,
                                                newStatus: MandateStatus.paused,
                                              ),
                                      child: Text(l10n.pauseAction),
                                    ),
                                  if (mandate.status == MandateStatus.paused)
                                    TextButton(
                                      onPressed: widget.controller.isMutating
                                          ? null
                                          : () => widget.controller.updateStatus(
                                                mandateId: mandate.id,
                                                newStatus: MandateStatus.active,
                                              ),
                                      child: Text(l10n.resumeAction),
                                    ),
                                  if (mandate.status == MandateStatus.active ||
                                      mandate.status == MandateStatus.paused)
                                    TextButton(
                                      onPressed: widget.controller.isMutating
                                          ? null
                                          : () => widget.controller.updateStatus(
                                                mandateId: mandate.id,
                                                newStatus:
                                                    MandateStatus.cancelled,
                                              ),
                                      child: Text(
                                        l10n.cancelAction,
                                        style: const TextStyle(
                                          color: BwpColors.error,
                                        ),
                                      ),
                                    ),
                                ],
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                ],
              ],
            ),
          );
        },
      ),
    );
  }
}

class _HeroBanner extends StatelessWidget {
  const _HeroBanner({
    required this.title,
    required this.subtitle,
  });

  final String title;
  final String subtitle;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [BwpColors.sage, Color(0xFF1F5446)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(18),
      ),
      child: Row(
        children: [
          Container(
            width: 56,
            height: 56,
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.18),
              borderRadius: BorderRadius.circular(16),
            ),
            alignment: Alignment.center,
            child: const Text(
              '₹1',
              style: TextStyle(
                color: Colors.white,
                fontSize: 22,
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
                    color: Colors.white,
                    fontSize: 18,
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  subtitle,
                  style: TextStyle(
                    color: Colors.white.withValues(alpha: 0.92),
                    fontSize: 13,
                    height: 1.4,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _StatCard extends StatelessWidget {
  const _StatCard({
    required this.label,
    required this.value,
    required this.icon,
  });

  final String label;
  final String value;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: BwpColors.sage, size: 22),
            const SizedBox(height: 8),
            Text(
              value,
              style: const TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.w800,
                color: BwpColors.textPrimary,
              ),
            ),
            const SizedBox(height: 2),
            Text(
              label,
              style: const TextStyle(
                fontSize: 12,
                color: BwpColors.textSecondary,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
