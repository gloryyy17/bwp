import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../core/constants/currency_formatter.dart';
import '../../../core/l10n/app_localizations.dart';
import '../../../core/models/domain_models.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/widgets/bwp_widgets.dart';
import '../../donate/donation_controller.dart';
import '../../donate/donation_receipt_screen.dart';
import '../shell_controller.dart';

class DonateTab extends StatefulWidget {
  const DonateTab({
    super.key,
    required this.controller,
    required this.donationController,
    this.onOpenKyc,
    this.onDonationVerified,
  });

  final BwpShellController controller;
  final DonationController donationController;
  final VoidCallback? onOpenKyc;
  final VoidCallback? onDonationVerified;

  @override
  State<DonateTab> createState() => _DonateTabState();
}

class _DonateTabState extends State<DonateTab> {
  final TextEditingController _amountController =
      TextEditingController(text: '500');
  CauseItem? _overrideCause;

  static const _quickRupeeAmounts = [100, 500, 1000, 2500];

  @override
  void dispose() {
    _amountController.dispose();
    super.dispose();
  }

  CauseItem? get _activeCause {
    if (_overrideCause != null) return _overrideCause;
    if (widget.controller.selectedCauseForDonation != null) {
      return widget.controller.selectedCauseForDonation;
    }
    if (widget.controller.causes.isNotEmpty) {
      return widget.controller.causes.first;
    }
    return null;
  }

  Future<void> _handlePreview(CauseItem cause) async {
    final rupees = int.tryParse(_amountController.text.trim());
    await widget.donationController.submitPreview(
      cause: cause,
      rupees: rupees ?? 0,
    );
  }

  Future<void> _handleLiveDonation(CauseItem cause, bool kycApproved) async {
    final rupees = int.tryParse(_amountController.text.trim()) ?? 0;
    final intent = await widget.donationController.initiateLiveDonation(
      cause: cause,
      rupees: rupees,
      kycApproved: kycApproved,
    );
    if (intent != null && intent.upiUri != null && intent.upiUri!.isNotEmpty) {
      await _launchUpi(intent.upiUri!);
    }
  }

  Future<void> _launchUpi(String upiUri) async {
    final uri = Uri.tryParse(upiUri);
    if (uri == null) return;
    await launchUrl(uri, mode: LaunchMode.externalApplication);
  }

  Future<void> _verifyPayment() async {
    final verified = await widget.donationController.verifyActivePayment();
    if (!mounted || verified == null) return;
    if (verified.isVerifiedPaid) {
      widget.onDonationVerified?.call();
      await Navigator.of(context).push(
        MaterialPageRoute<void>(
          builder: (_) => DonationReceiptScreen(record: verified),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final cause = _activeCause;
    final kyc = widget.controller.kycStatus;
    final kycApproved = kyc?.canDonate ?? false;
    final isMock = widget.controller.config.mockMode;

    return ListenableBuilder(
      listenable: widget.donationController,
      builder: (context, _) {
        final activeIntent = widget.donationController.activeIntent;
        final previewResult = widget.donationController.previewResponse;
        final error = widget.donationController.errorMessage;
        final isBusy = widget.donationController.isBusy;

        return ListView(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
          children: [
            Text(
              l10n.donateTitle,
              style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
            ),
            const SizedBox(height: 4),
            Text(
              l10n.donateSubtitle,
              style: const TextStyle(
                fontSize: 13.5,
                color: BwpColors.textSecondary,
              ),
            ),
            const SizedBox(height: 16),
            Card(
              child: InkWell(
                borderRadius: BorderRadius.circular(16),
                onTap: widget.onOpenKyc,
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Row(
                    children: [
                      const Icon(
                        Icons.verified_user_outlined,
                        color: BwpColors.sage,
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              l10n.kycStatusLabel,
                              style: const TextStyle(
                                fontSize: 12,
                                color: BwpColors.textSecondary,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              kyc != null
                                  ? '${kyc.kycStatus.apiValue}${kyc.isMock ? ' (Mock Contract)' : ''}'
                                  : l10n.verifyKycFirst,
                              style: const TextStyle(
                                fontSize: 14,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                          ],
                        ),
                      ),
                      if (kyc != null)
                        BwpStatusPill(
                          label: kycApproved ? 'ELIGIBLE' : 'LOCKED',
                          color:
                              kycApproved ? BwpColors.success : BwpColors.warning,
                          backgroundColor: kycApproved
                              ? BwpColors.sageSoft
                              : BwpColors.saffronSoft,
                        ),
                    ],
                  ),
                ),
              ),
            ),
            const SizedBox(height: 16),
            if (cause == null)
              BwpStateCard(
                icon: Icons.volunteer_activism_outlined,
                title: l10n.noCausesAvailable,
                subtitle: l10n.comingNextStep,
                actionLabel: l10n.refresh,
                onAction: widget.controller.loadInitialData,
              )
            else
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        l10n.selectedCause,
                        style: const TextStyle(
                          fontSize: 12.5,
                          fontWeight: FontWeight.w600,
                          color: BwpColors.textSecondary,
                        ),
                      ),
                      const SizedBox(height: 8),
                      DropdownButtonFormField<String>(
                        value: cause.id,
                        isExpanded: true,
                        items: widget.controller.causes
                            .map(
                              (item) => DropdownMenuItem<String>(
                                value: item.id,
                                child: Text(
                                  item.title,
                                  overflow: TextOverflow.ellipsis,
                                ),
                              ),
                            )
                            .toList(),
                        onChanged: (selectedId) {
                          if (selectedId == null) return;
                          final match = widget.controller.causes.firstWhere(
                            (item) => item.id == selectedId,
                          );
                          setState(() => _overrideCause = match);
                          widget.donationController.resetFlow();
                        },
                      ),
                      const SizedBox(height: 14),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: _quickRupeeAmounts.map((amt) {
                          return ActionChip(
                            label: Text('₹$amt'),
                            onPressed: () {
                              _amountController.text = '$amt';
                              widget.donationController.resetFlow();
                            },
                          );
                        }).toList(),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _amountController,
                        keyboardType: TextInputType.number,
                        decoration: InputDecoration(
                          labelText: l10n.amountInRupees,
                          prefixText: '₹ ',
                          helperText:
                              '${l10n.minContribution}: ${CurrencyFormatter.formatPaise(cause.minAllocationPaise)}',
                        ),
                      ),
                      const SizedBox(height: 14),
                      if (isMock) ...[
                        MockContractBanner(
                          badgeLabel: l10n.mockModeBadge,
                          message: l10n.nonTransactionalNotice,
                        ),
                        const SizedBox(height: 14),
                        SizedBox(
                          width: double.infinity,
                          child: FilledButton(
                            onPressed: isBusy ? null : () => _handlePreview(cause),
                            child: isBusy
                                ? const _ButtonSpinner()
                                : Text(l10n.previewDonation),
                          ),
                        ),
                      ] else ...[
                        SizedBox(
                          width: double.infinity,
                          child: FilledButton.icon(
                            onPressed: isBusy
                                ? null
                                : () => _handleLiveDonation(cause, kycApproved),
                            icon: const Icon(Icons.account_balance_wallet_outlined),
                            label: isBusy
                                ? const _ButtonSpinner()
                                : Text(l10n.proceedToUpiAction),
                          ),
                        ),
                      ],
                      if (error != null) ...[
                        const SizedBox(height: 12),
                        Text(
                          error,
                          style: const TextStyle(
                            color: BwpColors.error,
                            fontSize: 13,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ],
                      if (previewResult != null) ...[
                        const SizedBox(height: 14),
                        _PreviewResultCard(preview: previewResult),
                      ],
                      if (activeIntent != null) ...[
                        const SizedBox(height: 14),
                        _ActiveIntentCard(
                          intent: activeIntent,
                          isBusy: isBusy,
                          onLaunchUpi: activeIntent.upiUri != null
                              ? () => _launchUpi(activeIntent.upiUri!)
                              : null,
                          onVerify: _verifyPayment,
                        ),
                      ],
                    ],
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

class _ButtonSpinner extends StatelessWidget {
  const _ButtonSpinner();

  @override
  Widget build(BuildContext context) {
    return const SizedBox(
      width: 20,
      height: 20,
      child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
    );
  }
}

class _PreviewResultCard extends StatelessWidget {
  const _PreviewResultCard({required this.preview});

  final DonationPreviewResponse preview;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: BwpColors.surfaceMuted,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: BwpColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Preview Validated (${preview.simulatedProvider})',
            style: const TextStyle(
              fontWeight: FontWeight.w700,
              color: BwpColors.textPrimary,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            'Amount: ${CurrencyFormatter.formatPaise(preview.amountPaise)} (${preview.amountPaise} paise)',
            style: const TextStyle(fontSize: 13),
          ),
          Text(
            'Verified Payment Created: ${preview.createsVerifiedPayment}',
            style: const TextStyle(fontSize: 13),
          ),
          Text(
            'Ledger Entry Created: ${preview.createsLedgerEntry}',
            style: const TextStyle(fontSize: 13),
          ),
        ],
      ),
    );
  }
}

class _ActiveIntentCard extends StatelessWidget {
  const _ActiveIntentCard({
    required this.intent,
    required this.isBusy,
    required this.onLaunchUpi,
    required this.onVerify,
  });

  final DonationIntentRecord intent;
  final bool isBusy;
  final VoidCallback? onLaunchUpi;
  final VoidCallback onVerify;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: BwpColors.saffronSoft,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: BwpColors.saffron.withValues(alpha: 0.4)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  l10n.paymentPendingTitle,
                  style: const TextStyle(
                    fontWeight: FontWeight.w700,
                    color: BwpColors.saffronDark,
                  ),
                ),
              ),
              BwpStatusPill(
                label: intent.status.apiValue,
                color: intent.isVerifiedPaid
                    ? BwpColors.success
                    : BwpColors.warning,
                backgroundColor: Colors.white,
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            l10n.paymentPendingSubtitle,
            style: const TextStyle(fontSize: 12.5, height: 1.4),
          ),
          const SizedBox(height: 12),
          if (onLaunchUpi != null) ...[
            OutlinedButton.icon(
              onPressed: isBusy ? null : onLaunchUpi,
              icon: const Icon(Icons.open_in_new_rounded),
              label: Text(l10n.openUpiAppAction),
            ),
            const SizedBox(height: 8),
          ],
          FilledButton.icon(
            onPressed: isBusy ? null : onVerify,
            icon: const Icon(Icons.verified_outlined),
            label: Text(l10n.verifyPaymentAction),
          ),
        ],
      ),
    );
  }
}
