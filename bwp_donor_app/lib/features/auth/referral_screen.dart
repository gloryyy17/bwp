import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/theme/app_theme.dart';
import 'auth_controller.dart';

class ReferralScreen extends StatefulWidget {
  const ReferralScreen({
    super.key,
    required this.controller,
  });

  final AuthController controller;

  @override
  State<ReferralScreen> createState() => _ReferralScreenState();
}

class _ReferralScreenState extends State<ReferralScreen> {
  final _formKey = GlobalKey<FormState>();
  final _codeController = TextEditingController();

  @override
  void dispose() {
    _codeController.dispose();
    super.dispose();
  }

  Future<void> _applyCode() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    await widget.controller.redeemReferralCode(_codeController.text);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return ListenableBuilder(
      listenable: widget.controller,
      builder: (context, _) {
        final ownCode = widget.controller.currentUser?.referralCode;
        return Scaffold(
          appBar: AppBar(title: Text(l10n.referralTitle)),
          body: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              if (ownCode != null && ownCode.isNotEmpty) ...[
                Card(
                  color: BwpColors.saffronSoft,
                  child: ListTile(
                    leading: const Icon(
                      Icons.card_giftcard_rounded,
                      color: BwpColors.saffronDark,
                    ),
                    title: const Text(
                      'Your BWP Referral Code',
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
                    subtitle: Text(
                      ownCode,
                      style: const TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 1.5,
                      ),
                    ),
                    trailing: IconButton(
                      icon: const Icon(Icons.copy_rounded),
                      onPressed: () {
                        Clipboard.setData(ClipboardData(text: ownCode));
                        ScaffoldMessenger.of(context).showSnackBar(
                          const SnackBar(content: Text('Referral code copied')),
                        );
                      },
                    ),
                  ),
                ),
                const SizedBox(height: 16),
              ],
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Form(
                    key: _formKey,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text(
                          l10n.referralSubtitle,
                          style: const TextStyle(
                            fontSize: 13.5,
                            color: BwpColors.textSecondary,
                            height: 1.4,
                          ),
                        ),
                        const SizedBox(height: 14),
                        TextFormField(
                          controller: _codeController,
                          textCapitalization: TextCapitalization.characters,
                          decoration: InputDecoration(
                            labelText: l10n.referralCodeLabel,
                            prefixIcon:
                                const Icon(Icons.confirmation_number_outlined),
                          ),
                          validator: (v) {
                            final code = v?.trim() ?? '';
                            if (code.length < 4) {
                              return 'Enter a valid referral code';
                            }
                            if (ownCode != null &&
                                ownCode.isNotEmpty &&
                                code.toUpperCase() == ownCode.toUpperCase()) {
                              return 'Self-referral is not allowed';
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
                              widget.controller.isBusy ? null : _applyCode,
                          child: Text(l10n.applyReferralAction),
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
