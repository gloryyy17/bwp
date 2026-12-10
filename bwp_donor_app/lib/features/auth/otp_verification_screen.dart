import 'package:flutter/material.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/theme/app_theme.dart';
import 'auth_controller.dart';

class OtpVerificationScreen extends StatefulWidget {
  const OtpVerificationScreen({
    super.key,
    required this.controller,
  });

  final AuthController controller;

  @override
  State<OtpVerificationScreen> createState() => _OtpVerificationScreenState();
}

class _OtpVerificationScreenState extends State<OtpVerificationScreen> {
  final _formKey = GlobalKey<FormState>();
  final _otpController = TextEditingController();

  @override
  void dispose() {
    _otpController.dispose();
    super.dispose();
  }

  Future<void> _verify() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    final ok = await widget.controller.verifyOtp(_otpController.text);
    if (ok && mounted) {
      Navigator.of(context).pop();
    }
  }

  Future<void> _resend() async {
    final destination = widget.controller.pendingOtpDestination;
    if (destination == null) return;
    await widget.controller.requestOtp(
      destination: destination,
      purpose: widget.controller.pendingOtpPurpose,
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return ListenableBuilder(
      listenable: widget.controller,
      builder: (context, _) {
        final destination =
            widget.controller.pendingOtpDestination ?? 'your email/phone';
        return Scaffold(
          appBar: AppBar(title: Text(l10n.otpTitle)),
          body: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(20),
                  child: Form(
                    key: _formKey,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        const Icon(
                          Icons.mark_email_read_outlined,
                          size: 40,
                          color: BwpColors.saffronDark,
                        ),
                        const SizedBox(height: 12),
                        Text(
                          '${l10n.otpSubtitle} $destination',
                          textAlign: TextAlign.center,
                          style: const TextStyle(
                            fontSize: 14,
                            color: BwpColors.textSecondary,
                            height: 1.4,
                          ),
                        ),
                        const SizedBox(height: 18),
                        TextFormField(
                          controller: _otpController,
                          keyboardType: TextInputType.number,
                          maxLength: 6,
                          textAlign: TextAlign.center,
                          style: const TextStyle(
                            fontSize: 22,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 6,
                          ),
                          decoration: InputDecoration(
                            labelText: l10n.otpCodeLabel,
                            counterText: '',
                          ),
                          validator: (v) {
                            final code = v?.trim() ?? '';
                            if (code.length != 6 || int.tryParse(code) == null) {
                              return 'Enter the 6-digit numeric OTP';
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
                        const SizedBox(height: 18),
                        FilledButton(
                          onPressed: widget.controller.isBusy ? null : _verify,
                          child: Text(l10n.verifyOtpAction),
                        ),
                        const SizedBox(height: 8),
                        TextButton(
                          onPressed: widget.controller.isBusy ? null : _resend,
                          child: Text(l10n.resendOtpAction),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
