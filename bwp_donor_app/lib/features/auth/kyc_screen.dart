import 'package:flutter/material.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/models/domain_models.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/bwp_widgets.dart';
import 'auth_controller.dart';

class KycScreen extends StatefulWidget {
  const KycScreen({
    super.key,
    required this.controller,
  });

  final AuthController controller;

  @override
  State<KycScreen> createState() => _KycScreenState();
}

class _KycScreenState extends State<KycScreen> {
  final _formKey = GlobalKey<FormState>();
  final _docRefController = TextEditingController();
  KycDocumentType _selectedDocType = KycDocumentType.pan;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      widget.controller.refreshKycStatus();
    });
  }

  @override
  void dispose() {
    _docRefController.dispose();
    super.dispose();
  }

  Future<void> _submitKyc() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    await widget.controller.submitKyc(
      documentType: _selectedDocType,
      documentReference: _docRefController.text,
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return ListenableBuilder(
      listenable: widget.controller,
      builder: (context, _) {
        final kycStatus = widget.controller.kycStatus;
        final submissions = widget.controller.kycSubmissions;
        final statusColor = _statusColor(kycStatus?.kycStatus);
        final statusBg = _statusBackground(kycStatus?.kycStatus);

        return Scaffold(
          appBar: AppBar(
            title: Text(l10n.kycVerificationTitle),
            actions: [
              IconButton(
                tooltip: l10n.refresh,
                onPressed: widget.controller.refreshKycStatus,
                icon: const Icon(Icons.refresh_rounded),
              ),
            ],
          ),
          body: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              if (kycStatus?.isMock == true) ...[
                MockContractBanner(
                  badgeLabel: l10n.mockModeBadge,
                  message: kycStatus?.notice ?? l10n.mockModeDisclaimer,
                ),
                const SizedBox(height: 14),
              ],
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Row(
                    children: [
                      const Icon(
                        Icons.verified_user_outlined,
                        color: BwpColors.maroon,
                        size: 28,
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
                              kycStatus?.kycStatus.apiValue ?? 'UNKNOWN',
                              style: const TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w800,
                              ),
                            ),
                          ],
                        ),
                      ),
                      if (kycStatus != null)
                        BwpStatusPill(
                          label: kycStatus.canDonate ? 'ELIGIBLE' : 'REVIEW',
                          color: statusColor,
                          backgroundColor: statusBg,
                        ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 16),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Form(
                    key: _formKey,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        DropdownButtonFormField<KycDocumentType>(
                          value: _selectedDocType,
                          decoration: InputDecoration(
                            labelText: l10n.kycDocumentTypeLabel,
                          ),
                          items: KycDocumentType.values
                              .map(
                                (doc) => DropdownMenuItem(
                                  value: doc,
                                  child: Text(doc.displayLabel),
                                ),
                              )
                              .toList(),
                          onChanged: (doc) {
                            if (doc != null) {
                              setState(() => _selectedDocType = doc);
                            }
                          },
                        ),
                        const SizedBox(height: 14),
                        TextFormField(
                          controller: _docRefController,
                          textCapitalization: TextCapitalization.characters,
                          decoration: InputDecoration(
                            labelText: l10n.kycDocumentRefLabel,
                            hintText: _selectedDocType ==
                                    KycDocumentType.aadhaarMasked
                                ? 'XXXX-XXXX-1234'
                                : 'ABCDE1234F',
                          ),
                          validator: (v) {
                            final text = v?.trim() ?? '';
                            if (text.length < 5) {
                              return 'Enter a valid document reference';
                            }
                            return null;
                          },
                        ),
                        if (widget.controller.errorMessage != null) ...[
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
                        FilledButton(
                          onPressed:
                              widget.controller.isBusy ? null : _submitKyc,
                          child: Text(l10n.submitKycAction),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
              if (submissions.isNotEmpty) ...[
                const SizedBox(height: 20),
                SectionHeader(title: l10n.kycHistoryTitle),
                const SizedBox(height: 8),
                ...submissions.map(
                  (item) => Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: Card(
                      child: ListTile(
                        title: Text(
                          '${item.documentType.displayLabel} • ${item.documentReference}',
                          style: const TextStyle(fontWeight: FontWeight.w600),
                        ),
                        subtitle: item.reviewerRemarks != null
                            ? Text(item.reviewerRemarks!)
                            : null,
                        trailing: BwpStatusPill(
                          label: item.status.apiValue,
                          color: _statusColor(item.status),
                          backgroundColor: _statusBackground(item.status),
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
    );
  }

  Color _statusColor(KycStatus? status) {
    switch (status) {
      case KycStatus.approved:
        return BwpColors.success;
      case KycStatus.rejected:
        return BwpColors.error;
      case KycStatus.submitted:
      case KycStatus.correctionRequired:
      case KycStatus.pending:
      case null:
        return BwpColors.warning;
    }
  }

  Color _statusBackground(KycStatus? status) {
    switch (status) {
      case KycStatus.approved:
        return BwpColors.sageSoft;
      case KycStatus.rejected:
        return BwpColors.maroonSoft;
      case KycStatus.submitted:
      case KycStatus.correctionRequired:
      case KycStatus.pending:
      case null:
        return BwpColors.saffronSoft;
    }
  }
}
