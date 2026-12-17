import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:uuid/uuid.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/models/bwp_models.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/utils/currency_formatter.dart';
import '../../core/widgets/bwp_widgets.dart';
import '../kyc/kyc_screen.dart';
import 'receipt_screen.dart';

class DonationCheckoutScreen extends StatefulWidget {
  const DonationCheckoutScreen({super.key, this.initialCause});

  final WelfareCause? initialCause;

  @override
  State<DonationCheckoutScreen> createState() => _DonationCheckoutScreenState();
}

class _DonationCheckoutScreenState extends State<DonationCheckoutScreen>
    with WidgetsBindingObserver {
  static const List<int> _presetPaise = [
    10100, // ₹101
    50100, // ₹501
    100100, // ₹1,001
    250100, // ₹2,501
    500100, // ₹5,001
  ];

  final _customAmountCtrl = TextEditingController(text: '501');
  final Uuid _uuid = const Uuid();
  late String _idempotencyKey;
  final Map<String, int> _allocationsPaise = {};

  PaymentProvider _selectedProvider = PaymentProvider.razorpay;
  DonationIntentItem? _createdIntent;
  PaymentAttemptItem? _activeAttempt;
  bool _verifying = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _idempotencyKey = 'bwp-${_uuid.v4()}';
    WidgetsBinding.instance.addPostFrameCallback((_) => _initAllocations());
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed &&
        _createdIntent != null &&
        !_createdIntent!.isVerifiedPaid &&
        !_verifying) {
      _pollServerVerification();
    }
  }

  void _initAllocations() {
    final controller = context.read<BwpAppController>();
    final activeCauses =
        controller.causes.where((c) => c.status == CauseStatus.active).toList();
    if (widget.initialCause != null) {
      final cause = widget.initialCause!;
      final amt =
          cause.minAllocationPaise > 50100 ? cause.minAllocationPaise : 50100;
      setState(() {
        _allocationsPaise[cause.id] = amt;
        _customAmountCtrl.text = (amt / 100).toStringAsFixed(0);
      });
    } else if (controller.basketPaise.isNotEmpty) {
      setState(() {
        _allocationsPaise.addAll(controller.basketPaise);
        final total =
            _allocationsPaise.values.fold<int>(0, (s, v) => s + v);
        _customAmountCtrl.text = (total / 100).toStringAsFixed(
          total % 100 == 0 ? 0 : 2,
        );
      });
    } else if (activeCauses.isNotEmpty) {
      final first = activeCauses.first;
      final defaultAmt =
          first.minAllocationPaise > 50100 ? first.minAllocationPaise : 50100;
      setState(() {
        _allocationsPaise[first.id] = defaultAmt;
        _customAmountCtrl.text = (defaultAmt / 100).toStringAsFixed(0);
      });
    }
    if (controller.isDevMockActive) {
      setState(() => _selectedProvider = PaymentProvider.mock);
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _customAmountCtrl.dispose();
    super.dispose();
  }

  int get _totalAllocatedPaise =>
      _allocationsPaise.values.fold<int>(0, (sum, v) => sum + v);

  void _applyTotalAcrossSelected(int totalPaise) {
    if (_allocationsPaise.isEmpty) return;
    final keys = _allocationsPaise.keys.toList();
    final perCause = totalPaise ~/ keys.length;
    final remainder = totalPaise % keys.length;
    setState(() {
      for (var i = 0; i < keys.length; i++) {
        _allocationsPaise[keys[i]] = perCause + (i == 0 ? remainder : 0);
      }
      _customAmountCtrl.text = (totalPaise / 100).toStringAsFixed(
        totalPaise % 100 == 0 ? 0 : 2,
      );
    });
  }

  void _toggleCause(WelfareCause cause) {
    setState(() {
      if (_allocationsPaise.containsKey(cause.id)) {
        if (_allocationsPaise.length > 1) {
          _allocationsPaise.remove(cause.id);
        }
      } else {
        _allocationsPaise[cause.id] = cause.minAllocationPaise < 10000
            ? 10000
            : cause.minAllocationPaise;
      }
      final total = _totalAllocatedPaise;
      _customAmountCtrl.text = (total / 100).toStringAsFixed(
        total % 100 == 0 ? 0 : 2,
      );
    });
  }

  Future<void> _initiateUpiDonation() async {
    final controller = context.read<BwpAppController>();
    final causesMap = {for (final c in controller.causes) c.id: c};

    if (_allocationsPaise.isEmpty) {
      _showMsg('Select at least one active welfare cause.');
      return;
    }

    for (final entry in _allocationsPaise.entries) {
      final cause = causesMap[entry.key];
      if (cause == null) continue;
      if (entry.value < cause.minAllocationPaise) {
        _showMsg(
          '${cause.title} requires at least ${CurrencyFormatter.formatPaise(cause.minAllocationPaise)}.',
        );
        return;
      }
    }

    final allocations = _allocationsPaise.entries
        .map((e) => (causeId: e.key, amountPaise: e.value))
        .toList();

    final intent = await controller.createDonationIntent(
      idempotencyKey: _idempotencyKey,
      allocations: allocations,
    );
    if (intent == null) {
      if (mounted && controller.errorMessage != null) {
        _showMsg(controller.errorMessage!);
      }
      return;
    }

    final attempt = await controller.createPaymentAttempt(
      donationIntentId: intent.id,
      provider: _selectedProvider,
    );
    if (!mounted) return;
    if (attempt == null) {
      if (controller.errorMessage != null) _showMsg(controller.errorMessage!);
      return;
    }

    setState(() {
      _createdIntent = intent;
      _activeAttempt = attempt;
    });

    if (_selectedProvider != PaymentProvider.mock) {
      await _launchUpiIntent(attempt);
    }
  }

  Future<void> _launchUpiIntent(PaymentAttemptItem attempt) async {
    final controller = context.read<BwpAppController>();
    final upiVpa = controller.activeUpiVpa.trim();
    if (upiVpa.isEmpty || !upiVpa.contains('@')) {
      _showMsg(
        'Configure a valid merchant UPI ID (VPA) in Profile → Server & UPI Settings before launching UPI apps.',
      );
      return;
    }
    final rupees = (attempt.amountPaise / 100.0).toStringAsFixed(2);
    final uri = Uri(
      scheme: 'upi',
      host: 'pay',
      queryParameters: {
        'pa': upiVpa,
        'pn': controller.config.upiPayeeName,
        'tr': attempt.providerOrderId ?? attempt.id,
        'tn': 'BWP Welfare Donation',
        'am': rupees,
        'cu': 'INR',
      },
    );
    try {
      final launched = await launchUrl(uri, mode: LaunchMode.externalApplication);
      if (!launched && mounted) {
        _showMsg(
          'No UPI app found on device for order ${attempt.providerOrderId}.',
        );
      }
    } catch (_) {
      if (mounted) {
        _showMsg(
          'Unable to launch UPI app directly. Please retry or check UPI VPA.',
        );
      }
    }
  }

  Future<void> _pollServerVerification() async {
    if (_createdIntent == null) return;
    setState(() => _verifying = true);
    final controller = context.read<BwpAppController>();
    final updated =
        await controller.verifyPaymentStatusOnServer(_createdIntent!.id);
    if (!mounted) return;
    setState(() {
      _verifying = false;
      if (updated != null) {
        _createdIntent = updated;
      }
    });
    if (updated?.status == DonationIntentStatus.paid) {
      _showMsg('Payment verified & credited to BWP ledger!');
    }
  }

  void _showMsg(String msg) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final controller = context.watch<BwpAppController>();
    final user = controller.user;
    final activeCauses =
        controller.causes.where((c) => c.status == CauseStatus.active).toList();
    final isKycApproved = user?.isKycApproved ?? false;

    return Scaffold(
      appBar: AppBar(title: Text(l10n.donateNow)),
      body: !isKycApproved
          ? Padding(
              padding: const EdgeInsets.all(20),
              child: BwpEmptyState(
                icon: Icons.verified_user_outlined,
                title: 'KYC Approval Required',
                subtitle:
                    'BWP enforces server-side KYC approval before accepting donations to ensure 100% auditable giving.',
                actionLabel: 'Complete KYC Now',
                onAction: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(builder: (_) => const KycScreen()),
                ),
              ),
            )
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                if (_createdIntent != null) ...[
                  _VerificationStatusCard(
                    intent: _createdIntent!,
                    attempt: _activeAttempt,
                    verifying: _verifying,
                    onRetryUpi: _activeAttempt == null
                        ? null
                        : () => _launchUpiIntent(_activeAttempt!),
                    onOpenReceipt: _createdIntent!.isVerifiedPaid
                        ? () => Navigator.of(context).push(
                              MaterialPageRoute<void>(
                                builder: (_) =>
                                    ReceiptScreen(intent: _createdIntent!),
                              ),
                            )
                        : null,
                  ),
                  const SizedBox(height: 16),
                ],

                if (_createdIntent == null) ...[
                  // 1. Amount Selection + Custom Amount
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Select Donation Amount (INR)',
                            style: Theme.of(context).textTheme.titleMedium,
                          ),
                          const SizedBox(height: 10),
                          Wrap(
                            spacing: 8,
                            runSpacing: 8,
                            children: _presetPaise.map((paise) {
                              final selected = _totalAllocatedPaise == paise;
                              return ChoiceChip(
                                selected: selected,
                                label: Text(CurrencyFormatter.formatPaise(paise)),
                                onSelected: (_) =>
                                    _applyTotalAcrossSelected(paise),
                              );
                            }).toList(),
                          ),
                          const SizedBox(height: 12),
                          TextField(
                            controller: _customAmountCtrl,
                            keyboardType: const TextInputType.numberWithOptions(
                              decimal: true,
                            ),
                            decoration: InputDecoration(
                              labelText: 'Custom Total Amount (₹)',
                              prefixText: '₹ ',
                              suffixIcon: TextButton(
                                onPressed: () {
                                  final parsed =
                                      CurrencyFormatter.parseRupeesToPaise(
                                    _customAmountCtrl.text,
                                  );
                                  if (parsed == null) {
                                    _showMsg('Enter a valid INR amount.');
                                    return;
                                  }
                                  _applyTotalAcrossSelected(parsed);
                                },
                                child: const Text('Apply Split'),
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 14),

                  // 2. Multi-Cause Allocation
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Text(
                                  l10n.t('multi_cause_split'),
                                  style:
                                      Theme.of(context).textTheme.titleMedium,
                                ),
                              ),
                              TextButton(
                                onPressed: () {
                                  final total = _totalAllocatedPaise > 0
                                      ? _totalAllocatedPaise
                                      : 50000;
                                  _applyTotalAcrossSelected(total);
                                },
                                child: const Text('Equal Split'),
                              ),
                            ],
                          ),
                          const SizedBox(height: 6),
                          Text(
                            'Allocate your donation across one or more verified BWP causes (integer paise precision).',
                            style: Theme.of(context).textTheme.bodyMedium,
                          ),
                          const SizedBox(height: 10),
                          ...activeCauses.map((cause) {
                            final isSelected =
                                _allocationsPaise.containsKey(cause.id);
                            final currentPaise =
                                _allocationsPaise[cause.id] ?? 0;
                            return Container(
                              margin: const EdgeInsets.only(bottom: 10),
                              padding: const EdgeInsets.all(12),
                              decoration: BoxDecoration(
                                borderRadius: BorderRadius.circular(14),
                                border: Border.all(
                                  color: isSelected
                                      ? BwpColors.royalBlue
                                      : Theme.of(context).colorScheme.outline,
                                ),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Row(
                                    children: [
                                      Checkbox(
                                        value: isSelected,
                                        onChanged: (_) => _toggleCause(cause),
                                      ),
                                      Expanded(
                                        child: Text(
                                          cause.title,
                                          style: const TextStyle(
                                            fontWeight: FontWeight.w500,
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                  if (isSelected) ...[
                                    Padding(
                                      padding: const EdgeInsets.symmetric(
                                        horizontal: 10,
                                      ),
                                      child: Row(
                                        mainAxisAlignment:
                                            MainAxisAlignment.spaceBetween,
                                        children: [
                                          Text(
                                            'Min ${CurrencyFormatter.formatPaise(cause.minAllocationPaise)}',
                                            style: Theme.of(context)
                                                .textTheme
                                                .bodySmall,
                                          ),
                                          Text(
                                            CurrencyFormatter.formatPaise(
                                              currentPaise,
                                            ),
                                            style: const TextStyle(
                                              fontWeight: FontWeight.w600,
                                              color: BwpColors.royalBlue,
                                            ),
                                          ),
                                        ],
                                      ),
                                    ),
                                    Slider(
                                      value: currentPaise
                                          .clamp(
                                            cause.minAllocationPaise,
                                            500000,
                                          )
                                          .toDouble(),
                                      min: cause.minAllocationPaise.toDouble(),
                                      max: 500000,
                                      divisions: 49,
                                      onChanged: (val) {
                                        setState(() {
                                          _allocationsPaise[cause.id] =
                                              (val ~/ 100) * 100;
                                          final sum = _totalAllocatedPaise;
                                          _customAmountCtrl.text =
                                              (sum / 100).toStringAsFixed(0);
                                        });
                                      },
                                    ),
                                  ],
                                ],
                              ),
                            );
                          }),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 14),

                  // 3. Payment Provider Selection
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Payment Gateway & UPI',
                            style: Theme.of(context).textTheme.titleMedium,
                          ),
                          const SizedBox(height: 10),
                          DropdownButtonFormField<PaymentProvider>(
                            initialValue: _selectedProvider,
                            decoration: const InputDecoration(
                              labelText: 'Select Provider',
                              prefixIcon: Icon(Icons.account_balance_rounded),
                            ),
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
                              if (val != null) {
                                setState(() => _selectedProvider = val);
                              }
                            },
                          ),
                          const SizedBox(height: 10),
                          Text(
                            l10n.t('server_verified_only'),
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 18),

                  FilledButton.icon(
                    onPressed: controller.isBusy ? null : _initiateUpiDonation,
                    icon: const Icon(Icons.lock_rounded),
                    label: Text(
                      controller.isBusy
                          ? 'Creating Secure Order...'
                          : 'Proceed to Pay ${CurrencyFormatter.formatPaise(_totalAllocatedPaise)}',
                    ),
                  ),
                ],
              ],
            ),
    );
  }
}

class _VerificationStatusCard extends StatelessWidget {
  const _VerificationStatusCard({
    required this.intent,
    required this.attempt,
    required this.verifying,
    this.onRetryUpi,
    this.onOpenReceipt,
  });

  final DonationIntentItem intent;
  final PaymentAttemptItem? attempt;
  final bool verifying;
  final VoidCallback? onRetryUpi;
  final VoidCallback? onOpenReceipt;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  'Payment Verification',
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                BwpStatusPill.donation(intent.status),
              ],
            ),
            const SizedBox(height: 10),
            Text(
              'Amount: ${CurrencyFormatter.formatPaise(intent.amountPaise)}',
              style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600),
            ),
            if (attempt?.providerOrderId != null) ...[
              const SizedBox(height: 4),
              Text(
                'Order ID: ${attempt!.providerOrderId}',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
            const SizedBox(height: 14),
            if (onOpenReceipt != null)
              FilledButton.icon(
                onPressed: onOpenReceipt,
                icon: const Icon(Icons.workspace_premium_rounded),
                label: const Text('View Verified Digital Receipt & PDF'),
              )
            else ...[
              if (onRetryUpi != null)
                FilledButton.icon(
                  onPressed: onRetryUpi,
                  icon: const Icon(Icons.open_in_new_rounded),
                  label: const Text('Open UPI App'),
                ),
              const SizedBox(height: 10),
              Text(
                verifying
                    ? 'Checking server verification...'
                    : 'Status updates automatically after payment gateway confirmation.',
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
          ],
        ),
      ),
    );
  }
}
