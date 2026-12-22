import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/models/bwp_models.dart';
import '../../core/platform/android_platform_bridge.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/widgets/bwp_widgets.dart';

class KycScreen extends StatefulWidget {
  const KycScreen({super.key});

  @override
  State<KycScreen> createState() => _KycScreenState();
}

class _KycScreenState extends State<KycScreen> {
  KycDocumentType _docType = KycDocumentType.pan;
  PickedKycDocument? _pickedFile;
  final TextEditingController _refController = TextEditingController();
  List<KycSubmissionItem> _reviewerQueue = const [];
  bool _loadingQueue = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadReviewerQueue());
  }

  @override
  void dispose() {
    _refController.dispose();
    super.dispose();
  }

  Future<void> _loadReviewerQueue() async {
    final controller = context.read<BwpAppController>();
    if (!(controller.user?.isAdmin ?? false)) return;
    setState(() => _loadingQueue = true);
    try {
      final items = await controller.repo.listKycQueue();
      if (mounted) setState(() => _reviewerQueue = items);
    } catch (_) {
      // Ignore non-reviewer errors.
    } finally {
      if (mounted) setState(() => _loadingQueue = false);
    }
  }

  Future<void> _pickDocument() async {
    final controller = context.read<BwpAppController>();
    PickedKycDocument? picked;
    try {
      picked = await controller.platformBridge.pickKycDocument();
    } on PlatformException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(e.message ?? 'Could not read the selected KYC document.'),
        ),
      );
      return;
    }
    if (!mounted) return;
    if (picked != null && controller.user != null) {
      setState(() {
        _pickedFile = picked;
        _refController.text = picked!.toPrivateVaultReference(
          userId: controller.user!.id,
          documentType: _docType.apiValue,
        );
      });
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'No document selected (or running outside Android device picker).',
          ),
        ),
      );
    }
  }

  Future<void> _submitKyc() async {
    final controller = context.read<BwpAppController>();
    final pickedBytes = _pickedFile?.bytes;
    if (!controller.repo.isDevMock && (pickedBytes == null || pickedBytes.isEmpty)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Please select a PDF, JPEG, or PNG document from your device before submitting.',
          ),
        ),
      );
      return;
    }
    final ref = _refController.text.trim();
    if (ref.length < 4) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Select a KYC document or provide a valid encrypted vault reference.',
          ),
        ),
      );
      return;
    }
    final ok = await controller.submitKyc(
      documentType: _docType,
      documentReference: ref,
      fileBytes: pickedBytes,
      contentType: _pickedFile?.mimeType,
    );
    if (!mounted) return;
    if (ok) {
      setState(() {
        _pickedFile = null;
        _refController.clear();
      });
      await _loadReviewerQueue();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('KYC submitted for confidential review.')),
      );
    } else if (controller.errorMessage != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(controller.errorMessage!)),
      );
    }
  }

  Future<void> _decideSubmission(
    KycSubmissionItem item,
    String action,
  ) async {
    String? remarks;
    if (action != 'APPROVE') {
      remarks = await _askRemarks(action);
      if (remarks == null || remarks.trim().isEmpty) return;
    } else {
      remarks = 'Verified by BWP Reviewer';
    }
    if (!mounted) return;
    final controller = context.read<BwpAppController>();
    final ok = await controller.reviewKyc(
      submissionId: item.id,
      action: action,
      remarks: remarks,
    );
    if (!mounted) return;
    if (ok) {
      await _loadReviewerQueue();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('KYC decision recorded: $action')),
      );
    } else if (controller.errorMessage != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(controller.errorMessage!)),
      );
    }
  }

  Future<String?> _askRemarks(String action) async {
    final ctrl = TextEditingController();
    return showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Remarks for $action'),
        content: TextField(
          controller: ctrl,
          maxLines: 3,
          decoration: const InputDecoration(
            labelText: 'Required review remarks',
            hintText: 'e.g., Document cropped or expired',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, ctrl.text.trim()),
            child: const Text('Submit Decision'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final controller = context.watch<BwpAppController>();
    final user = controller.user;
    final overview = controller.kycOverview;
    final status = overview?.kycStatus ?? user?.kycStatus ?? KycStatus.pending;

    final canSubmit = status != KycStatus.approved && status != KycStatus.submitted;

    return Scaffold(
      appBar: AppBar(title: Text(l10n.kycVerification)),
      body: RefreshIndicator(
        onRefresh: () async {
          await controller.refreshAllData();
          await _loadReviewerQueue();
        },
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Private KYC Status Banner
            Card(
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          'Verification Status',
                          style: Theme.of(context).textTheme.titleMedium,
                        ),
                        BwpStatusPill.kyc(status),
                      ],
                    ),
                    const SizedBox(height: 10),
                    Text(
                      switch (status) {
                        KycStatus.approved =>
                          'Your KYC is approved. You can initiate verified donations and ₹1/day recurring mandates.',
                        KycStatus.submitted =>
                          'Your private KYC document is queued for verification by a BWP Administrator.',
                        KycStatus.correctionRequired =>
                          'Correction requested. Review the remarks below and upload an updated document.',
                        KycStatus.rejected =>
                          'Your previous KYC submission was rejected. You may submit a corrected document.',
                        KycStatus.pending =>
                          'Upload a government ID (PAN, Masked Aadhaar, Passport, Voter ID, or Trust Registration) to enable donations.',
                      },
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                    const SizedBox(height: 10),
                    const Row(
                      children: [
                        Icon(
                          Icons.lock_outline_rounded,
                          size: 16,
                          color: BwpColors.royalBlue,
                        ),
                        SizedBox(width: 6),
                        Expanded(
                          child: Text(
                            'Private KYC vault: documents are hashed locally and never stored in public storage.',
                            style: TextStyle(
                              fontSize: 12,
                              color: BwpColors.royalBlue,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Submission Form
            if (canSubmit)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(18),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Text(
                        'Submit Private KYC Document',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      const SizedBox(height: 12),
                      DropdownButtonFormField<KycDocumentType>(
                        initialValue: _docType,
                        decoration: const InputDecoration(
                          labelText: 'Document Type',
                        ),
                        items: KycDocumentType.values
                            .map(
                              (type) => DropdownMenuItem(
                                value: type,
                                child: Text(type.label),
                              ),
                            )
                            .toList(),
                        onChanged: (val) {
                          if (val != null) {
                            setState(() {
                              _docType = val;
                              if (_pickedFile != null && user != null) {
                                _refController.text =
                                    _pickedFile!.toPrivateVaultReference(
                                  userId: user.id,
                                  documentType: val.apiValue,
                                );
                              }
                            });
                          }
                        },
                      ),
                      const SizedBox(height: 12),
                      OutlinedButton.icon(
                        onPressed: _pickDocument,
                        icon: const Icon(Icons.upload_file_rounded),
                        label: Text(
                          _pickedFile == null
                              ? 'Select PDF / Image from Device'
                              : 'Selected: ${_pickedFile!.fileName}',
                        ),
                      ),
                      if (_pickedFile != null) ...[
                        const SizedBox(height: 8),
                        Text(
                          'SHA-256: ${_pickedFile!.sha256.substring(0, 20)}… (${(_pickedFile!.sizeBytes / 1024).toStringAsFixed(1)} KB)',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                      const SizedBox(height: 12),
                      TextField(
                        controller: _refController,
                        decoration: const InputDecoration(
                          labelText: 'Private Vault Reference',
                          hintText: 'kyc-vault/<user>/<doc>.enc',
                          prefixIcon: Icon(Icons.enhanced_encryption_outlined),
                        ),
                      ),
                      const SizedBox(height: 16),
                      FilledButton.icon(
                        onPressed: controller.isBusy ? null : _submitKyc,
                        icon: const Icon(Icons.verified_user_rounded),
                        label: Text(
                          controller.isBusy
                              ? 'Submitting...'
                              : 'Submit for Verification',
                        ),
                      ),
                    ],
                  ),
                ),
              ),

            // Submission & Review Audit Trail
            if (overview != null && overview.submissions.isNotEmpty) ...[
              const SizedBox(height: 18),
              Text(
                'Submission History',
                style: Theme.of(context).textTheme.titleMedium,
              ),
              const SizedBox(height: 8),
              ...overview.submissions.map(
                (sub) => Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Card(
                    child: ListTile(
                      leading: const Icon(Icons.description_outlined),
                      title: Text(sub.documentType.label),
                      subtitle: Text(
                        '${sub.documentReference}\nSubmitted ${sub.submittedAt.toLocal().toString().substring(0, 16)}',
                      ),
                      trailing: BwpStatusPill.kyc(sub.status),
                      isThreeLine: true,
                    ),
                  ),
                ),
              ),
            ],

            if (overview != null && overview.reviewEvents.isNotEmpty) ...[
              const SizedBox(height: 12),
              Text(
                'Reviewer Audit Trail',
                style: Theme.of(context).textTheme.titleMedium,
              ),
              const SizedBox(height: 8),
              ...overview.reviewEvents.map(
                (ev) => Card(
                  margin: const EdgeInsets.only(bottom: 8),
                  child: ListTile(
                    leading: const Icon(Icons.fact_check_outlined),
                    title: Text('Decision: ${ev.action}'),
                    subtitle: Text(ev.remarks ?? 'No remarks'),
                  ),
                ),
              ),
            ],

            // Admin KYC Approval Queue (Admin RBAC Gated)
            if (user?.isAdmin ?? false) ...[
              const SizedBox(height: 20),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    'Admin KYC Approval Queue',
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                  IconButton(
                    onPressed: _loadReviewerQueue,
                    icon: const Icon(Icons.refresh_rounded),
                  ),
                ],
              ),
              if (_loadingQueue)
                const Padding(
                  padding: EdgeInsets.all(16),
                  child: Center(child: CircularProgressIndicator()),
                )
              else if (_reviewerQueue.isEmpty)
                const Card(
                  child: Padding(
                    padding: EdgeInsets.all(16),
                    child: Text('No pending KYC submissions in queue.'),
                  ),
                )
              else
                ..._reviewerQueue.map(
                  (item) => Card(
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
                                item.documentType.label,
                                style: const TextStyle(
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                              BwpStatusPill.kyc(item.status),
                            ],
                          ),
                          const SizedBox(height: 4),
                          Text(
                            'Ref: ${item.documentReference}',
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                          const SizedBox(height: 12),
                          Row(
                            children: [
                              Expanded(
                                child: OutlinedButton(
                                  onPressed: () => _decideSubmission(
                                    item,
                                    'REQUEST_CORRECTION',
                                  ),
                                  child: const Text('Correction'),
                                ),
                              ),
                              const SizedBox(width: 8),
                              Expanded(
                                child: OutlinedButton(
                                  onPressed: () =>
                                      _decideSubmission(item, 'REJECT'),
                                  child: const Text('Reject'),
                                ),
                              ),
                              const SizedBox(width: 8),
                              Expanded(
                                child: FilledButton(
                                  onPressed: () =>
                                      _decideSubmission(item, 'APPROVE'),
                                  child: const Text('Approve'),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
            ],
          ],
        ),
      ),
    );
  }
}
