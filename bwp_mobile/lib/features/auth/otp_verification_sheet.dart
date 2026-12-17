import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/models/bwp_models.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';

/// Reusable OTP request + 6-digit verification modal aligned with
/// `POST /api/v1/auth/otp/request` and `POST /api/v1/auth/otp/verify`.
class OtpVerificationSheet extends StatefulWidget {
  const OtpVerificationSheet({
    super.key,
    required this.initialDestination,
    this.initialPurpose = OtpPurpose.emailVerification,
  });

  final String initialDestination;
  final OtpPurpose initialPurpose;

  @override
  State<OtpVerificationSheet> createState() => _OtpVerificationSheetState();
}

class _OtpVerificationSheetState extends State<OtpVerificationSheet> {
  late final TextEditingController _destinationController;
  final TextEditingController _otpController = TextEditingController();
  late OtpPurpose _purpose;
  OtpChallenge? _activeChallenge;
  bool _verified = false;
  String? _localError;

  @override
  void initState() {
    super.initState();
    _destinationController =
        TextEditingController(text: widget.initialDestination);
    _purpose = widget.initialPurpose;
  }

  @override
  void dispose() {
    _destinationController.dispose();
    _otpController.dispose();
    super.dispose();
  }

  Future<void> _sendOtp() async {
    final dest = _destinationController.text.trim();
    if (dest.length < 3) {
      setState(() => _localError = 'Enter a valid email or phone number.');
      return;
    }
    setState(() => _localError = null);
    final controller = context.read<BwpAppController>();
    final challenge = await controller.requestOtp(
      destination: dest,
      purpose: _purpose,
    );
    if (!mounted) return;
    if (challenge != null) {
      setState(() => _activeChallenge = challenge);
    } else {
      setState(() => _localError = controller.errorMessage);
    }
  }

  Future<void> _verifyCode() async {
    final code = _otpController.text.trim();
    if (!RegExp(r'^\d{6}$').hasMatch(code)) {
      setState(() => _localError = 'Enter the 6-digit numeric OTP.');
      return;
    }
    setState(() => _localError = null);
    final controller = context.read<BwpAppController>();
    final ok = await controller.verifyOtp(
      destination: _destinationController.text.trim(),
      purpose: _purpose,
      otpCode: code,
    );
    if (!mounted) return;
    if (ok) {
      setState(() => _verified = true);
    } else {
      setState(() => _localError = controller.errorMessage);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final busy = context.watch<BwpAppController>().isBusy;
    final scheme = Theme.of(context).colorScheme;

    return Padding(
      padding: EdgeInsets.fromLTRB(
        20,
        20,
        20,
        MediaQuery.of(context).viewInsets.bottom + 24,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              const Icon(Icons.mark_email_read_outlined, color: BwpColors.royalBlue),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  l10n.verifyOtp,
                  style: Theme.of(context).textTheme.titleLarge,
                ),
              ),
              IconButton(
                onPressed: () => Navigator.of(context).pop(_verified),
                icon: const Icon(Icons.close_rounded),
              ),
            ],
          ),
          const SizedBox(height: 12),
          if (_verified) ...[
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: BwpColors.successSoft,
                borderRadius: BorderRadius.circular(16),
              ),
              child: const Row(
                children: [
                  Icon(Icons.verified_rounded, color: BwpColors.success),
                  SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      'Verification complete! Your identity challenge is verified on BWP.',
                      style: TextStyle(
                        color: Color(0xFF14532D),
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: () => Navigator.of(context).pop(true),
              child: const Text('Continue'),
            ),
          ] else ...[
            DropdownButtonFormField<OtpPurpose>(
              initialValue: _purpose,
              decoration: const InputDecoration(labelText: 'Verification Purpose'),
              items: OtpPurpose.values
                  .map(
                    (p) => DropdownMenuItem(value: p, child: Text(p.label)),
                  )
                  .toList(),
              onChanged: (val) {
                if (val != null) setState(() => _purpose = val);
              },
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _destinationController,
              decoration: const InputDecoration(
                labelText: 'Email or Phone',
                prefixIcon: Icon(Icons.alternate_email_rounded),
              ),
            ),
            const SizedBox(height: 12),
            if (_activeChallenge != null) ...[
              if (_activeChallenge!.mockOtpPreview != null)
                Container(
                  margin: const EdgeInsets.only(bottom: 12),
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: scheme.primaryContainer.withValues(alpha: 0.6),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.developer_mode_rounded, size: 18),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          'Dev Mock OTP Preview: ${_activeChallenge!.mockOtpPreview}',
                          style: const TextStyle(fontWeight: FontWeight.w500),
                        ),
                      ),
                      TextButton(
                        onPressed: () {
                          _otpController.text =
                              _activeChallenge!.mockOtpPreview!;
                        },
                        child: const Text('Autofill'),
                      ),
                    ],
                  ),
                ),
              TextField(
                controller: _otpController,
                keyboardType: TextInputType.number,
                maxLength: 6,
                decoration: const InputDecoration(
                  labelText: '6-Digit OTP Code',
                  prefixIcon: Icon(Icons.pin_outlined),
                ),
              ),
            ],
            if (_localError != null) ...[
              const SizedBox(height: 6),
              Text(
                _localError!,
                style: TextStyle(color: scheme.error, fontSize: 13),
              ),
            ],
            const SizedBox(height: 14),
            if (_activeChallenge == null)
              FilledButton.icon(
                onPressed: busy ? null : _sendOtp,
                icon: const Icon(Icons.send_rounded),
                label: Text(busy ? 'Sending...' : 'Request OTP'),
              )
            else
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed: busy ? null : _sendOtp,
                      child: const Text('Resend'),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    flex: 2,
                    child: FilledButton(
                      onPressed: busy ? null : _verifyCode,
                      child: Text(busy ? 'Verifying...' : 'Verify OTP'),
                    ),
                  ),
                ],
              ),
          ],
        ],
      ),
    );
  }
}
