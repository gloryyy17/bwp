import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/models/bwp_models.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/utils/currency_formatter.dart';
import '../../core/widgets/bwp_logo.dart';

class ReceiptScreen extends StatefulWidget {
  const ReceiptScreen({super.key, required this.intent});

  final DonationIntentItem intent;

  @override
  State<ReceiptScreen> createState() => _ReceiptScreenState();
}

class _ReceiptScreenState extends State<ReceiptScreen> {
  bool _generating = false;
  String? _savedPdfPath;

  String get _receiptNumber =>
      'BWP-RCPT-${widget.intent.id.replaceAll('-', '').substring(0, 10).toUpperCase()}';

  Future<void> _exportPdf({required bool shareAfter}) async {
    if (!widget.intent.isVerifiedPaid) return;
    setState(() => _generating = true);
    final controller = context.read<BwpAppController>();
    final user = controller.user;
    final causeNames = {for (final c in controller.causes) c.id: c.title};

    final allocationLines = widget.intent.allocations.map((a) {
      final name = causeNames[a.causeId] ?? 'Cause ${a.causeId.substring(0, 8)}';
      return '$name — ${CurrencyFormatter.formatPaise(a.amountPaise)}';
    }).toList();

    final path = await controller.platformBridge.generateReceiptPdf(
      receiptNumber: _receiptNumber,
      donorName: user?.fullName ?? 'BWP Donor',
      donorEmail: user?.email ?? '',
      amountDisplay: CurrencyFormatter.formatPaise(
        widget.intent.amountPaise,
        alwaysShowDecimals: true,
      ),
      dateDisplay: widget.intent.createdAt.toLocal().toString().substring(0, 19),
      paymentReference: widget.intent.id,
      status: widget.intent.status.apiValue,
      allocations: allocationLines,
    );

    if (!mounted) return;
    setState(() {
      _generating = false;
      _savedPdfPath = path;
    });

    if (path == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'PDF export requires an Android device runtime.',
          ),
        ),
      );
      return;
    }

    if (shareAfter) {
      await controller.platformBridge.sharePdfFile(
        filePath: path,
        title: 'BWP Receipt $_receiptNumber',
      );
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('PDF Receipt saved: $path')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final controller = context.watch<BwpAppController>();
    final user = controller.user;
    final causeNames = {for (final c in controller.causes) c.id: c.title};

    if (!widget.intent.isVerifiedPaid) {
      return Scaffold(
        appBar: AppBar(title: Text(l10n.digitalReceipt)),
        body: const Center(
          child: Padding(
            padding: EdgeInsets.all(24),
            child: Text(
              'Digital receipts and certificates are issued only after server-side payment verification (PAID).',
              textAlign: TextAlign.center,
            ),
          ),
        ),
      );
    }

    final qrPayload = jsonEncode({
      'org': 'BWP',
      'receipt': _receiptNumber,
      'intent_id': widget.intent.id,
      'amount_paise': widget.intent.amountPaise,
      'status': widget.intent.status.apiValue,
    });

    return Scaffold(
      appBar: AppBar(title: Text(l10n.digitalReceipt)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            clipBehavior: Clip.antiAlias,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                // Official Blue Certificate Header
                Container(
                  padding: const EdgeInsets.all(20),
                  color: BwpColors.royalBlue,
                  child: Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 4,
                        ),
                        decoration: BoxDecoration(
                          color: Colors.white,
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: const BwpLogo(size: 30, compact: true),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text(
                              'OFFICIAL SEVA CERTIFICATE',
                              style: TextStyle(
                                color: BwpColors.blueSoft,
                                fontSize: 11,
                                fontWeight: FontWeight.w600,
                                letterSpacing: 0.6,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              _receiptNumber,
                              style: const TextStyle(
                                color: Colors.white,
                                fontSize: 17,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const Icon(
                        Icons.verified_rounded,
                        color: BwpColors.skyLight,
                        size: 28,
                      ),
                    ],
                  ),
                ),

                Padding(
                  padding: const EdgeInsets.all(18),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'With deep gratitude, the Buddhist Welfare Program certifies the verified contribution below:',
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                      const SizedBox(height: 16),
                      _ReceiptRow(
                        label: 'Donor Name',
                        value: user?.fullName ?? 'Verified Donor',
                      ),
                      _ReceiptRow(
                        label: 'Email',
                        value: user?.email ?? '-',
                      ),
                      _ReceiptRow(
                        label: 'Verified Amount',
                        value: CurrencyFormatter.formatPaise(
                          widget.intent.amountPaise,
                          alwaysShowDecimals: true,
                        ),
                        highlight: true,
                      ),
                      _ReceiptRow(
                        label: 'Date',
                        value: widget.intent.createdAt
                            .toLocal()
                            .toString()
                            .substring(0, 19),
                      ),
                      _ReceiptRow(
                        label: 'Intent / Ledger Ref',
                        value: widget.intent.id,
                      ),
                      const Divider(height: 24),
                      Text(
                        'Allocated Causes',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      const SizedBox(height: 8),
                      ...widget.intent.allocations.map(
                        (a) => Padding(
                          padding: const EdgeInsets.only(bottom: 6),
                          child: Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Text(
                                  causeNames[a.causeId] ?? a.causeId,
                                  style: const TextStyle(
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                              ),
                              Text(
                                CurrencyFormatter.formatPaise(a.amountPaise),
                                style: const TextStyle(
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                      const Divider(height: 24),
                      Center(
                        child: Column(
                          children: [
                            Container(
                              padding: const EdgeInsets.all(10),
                              decoration: BoxDecoration(
                                color: Colors.white,
                                borderRadius: BorderRadius.circular(14),
                                border: Border.all(
                                  color: BwpColors.lightOutline,
                                ),
                              ),
                              child: QrImageView(
                                data: qrPayload,
                                version: QrVersions.auto,
                                size: 132,
                              ),
                            ),
                            const SizedBox(height: 8),
                            const Text(
                              'Scan to verify BWP ledger receipt metadata',
                              style: TextStyle(fontSize: 11.5),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  onPressed:
                      _generating ? null : () => _exportPdf(shareAfter: false),
                  icon: const Icon(Icons.picture_as_pdf_outlined),
                  label: const Text('Save PDF'),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: FilledButton.icon(
                  onPressed:
                      _generating ? null : () => _exportPdf(shareAfter: true),
                  icon: const Icon(Icons.share_rounded),
                  label: const Text('Share PDF'),
                ),
              ),
            ],
          ),
          if (_savedPdfPath != null) ...[
            const SizedBox(height: 8),
            Text(
              'Saved to: $_savedPdfPath',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
        ],
      ),
    );
  }
}

class _ReceiptRow extends StatelessWidget {
  const _ReceiptRow({
    required this.label,
    required this.value,
    this.highlight = false,
  });

  final String label;
  final String value;
  final bool highlight;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 124,
            child: Text(
              label,
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          ),
          Expanded(
            child: Text(
              value,
              style: TextStyle(
                fontWeight: FontWeight.w600,
                fontSize: highlight ? 16 : 13.5,
                color: highlight ? BwpColors.royalBlue : null,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
