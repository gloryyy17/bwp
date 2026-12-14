import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/models/bwp_models.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/utils/password_validator.dart';
import '../../core/widgets/bwp_logo.dart';
import 'otp_verification_sheet.dart';

class AuthScreen extends StatefulWidget {
  const AuthScreen({super.key});

  @override
  State<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends State<AuthScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nameCtrl = TextEditingController();
  final _referralCtrl = TextEditingController();
  final _emailCtrl = TextEditingController();
  final _phoneCtrl = TextEditingController();
  final _passwordCtrl = TextEditingController();

  bool _isRegisterMode = false;
  bool _obscurePassword = true;
  int _passwordScore = 0;

  @override
  void dispose() {
    _nameCtrl.dispose();
    _referralCtrl.dispose();
    _emailCtrl.dispose();
    _phoneCtrl.dispose();
    _passwordCtrl.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    final controller = context.read<BwpAppController>();
    bool ok;
    if (_isRegisterMode) {
      ok = await controller.register(
        fullName: _nameCtrl.text,
        email: _emailCtrl.text,
        phone: _phoneCtrl.text.trim(),
        password: _passwordCtrl.text,
        referralCode: _referralCtrl.text.trim().toUpperCase(),
      );
      if (ok && mounted) {
        await showModalBottomSheet<bool>(
          context: context,
          isScrollControlled: true,
          builder: (_) => OtpVerificationSheet(
            initialDestination: _emailCtrl.text.trim().toLowerCase(),
            initialPurpose: OtpPurpose.emailVerification,
          ),
        );
      }
    } else {
      ok = await controller.login(
        email: _emailCtrl.text,
        password: _passwordCtrl.text,
      );
    }
    if (!ok && mounted && controller.errorMessage != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(controller.errorMessage!)),
      );
    }
  }

  Future<void> _handleGoogleSignIn() async {
    final controller = context.read<BwpAppController>();
    var picked = await controller.platformBridge.pickGoogleAccount();
    if (!mounted) return;

    // Fallback dialog when no Android Google account picker result is returned
    // (e.g. emulator without Google account or widget test).
    picked ??= await _askGoogleEmailFallback();
    if (picked == null || !mounted) return;

    final ok = await controller.signInWithGoogle(
      email: picked.email,
      fullName: picked.fullName,
    );
    if (!mounted) return;
    if (ok) return;

    final msg = controller.errorMessage ?? '';
    if (msg.contains('REFERRAL_AND_PHONE_REQUIRED')) {
      final extra = await _askPhoneAndReferralForGoogle(picked.email);
      if (extra == null || !mounted) return;
      final completed = await controller.signInWithGoogle(
        email: picked.email,
        fullName: picked.fullName,
        phone: extra.phone,
        referralCode: extra.referralCode,
      );
      if (!completed && mounted && controller.errorMessage != null) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(controller.errorMessage!)),
        );
      }
    } else if (msg.isNotEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(msg)),
      );
    }
  }

  Future<({String email, String fullName})?> _askGoogleEmailFallback() async {
    final emailCtrl = TextEditingController();
    final nameCtrl = TextEditingController();
    return showDialog<({String email, String fullName})>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Google Account'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              'Select or enter your Google account email to sign in with BWP.',
            ),
            const SizedBox(height: 12),
            TextField(
              controller: nameCtrl,
              decoration: const InputDecoration(labelText: 'Full Name'),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: emailCtrl,
              keyboardType: TextInputType.emailAddress,
              decoration: const InputDecoration(
                labelText: 'Google Email',
                hintText: 'name@gmail.com',
              ),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () {
              final em = emailCtrl.text.trim().toLowerCase();
              if (!em.contains('@')) return;
              Navigator.pop(ctx, (
                email: em,
                fullName: nameCtrl.text.trim().isEmpty
                    ? em.split('@').first
                    : nameCtrl.text.trim(),
              ));
            },
            child: const Text('Continue'),
          ),
        ],
      ),
    );
  }

  Future<({String phone, String referralCode})?> _askPhoneAndReferralForGoogle(
    String email,
  ) async {
    final phoneCtrl = TextEditingController();
    final refCtrl = TextEditingController();
    final formKey = GlobalKey<FormState>();

    return showDialog<({String phone, String referralCode})>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Complete Google Registration'),
        content: Form(
          key: formKey,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'New member ($email) requires a mobile number and an Admin-issued referral code.',
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: phoneCtrl,
                keyboardType: TextInputType.phone,
                decoration: const InputDecoration(
                  labelText: 'Mobile Number *',
                  hintText: '+919876543210',
                ),
                validator: (v) {
                  final digits = (v ?? '').replaceAll(RegExp(r'\D'), '');
                  if (digits.length < 10 || digits.length > 15) {
                    return 'Enter a valid 10-digit mobile number.';
                  }
                  return null;
                },
              ),
              const SizedBox(height: 10),
              TextFormField(
                controller: refCtrl,
                textCapitalization: TextCapitalization.characters,
                decoration: const InputDecoration(
                  labelText: 'Admin Referral Code *',
                  hintText: 'BWP-XXXXXXXX',
                ),
                validator: (v) {
                  if (v == null || v.trim().length < 4) {
                    return 'Enter your Admin referral code.';
                  }
                  return null;
                },
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () {
              if (!formKey.currentState!.validate()) return;
              Navigator.pop(ctx, (
                phone: phoneCtrl.text.trim(),
                referralCode: refCtrl.text.trim().toUpperCase(),
              ));
            },
            child: const Text('Register & Sign In'),
          ),
        ],
      ),
    );
  }

  void _suggestPassword() {
    final suggested = PasswordValidator.suggestStrongPassword();
    setState(() {
      _passwordCtrl.text = suggested;
      _obscurePassword = false;
      _passwordScore = PasswordValidator.strengthScore(suggested);
    });
    Clipboard.setData(ClipboardData(text: suggested));
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Strong password suggested & copied: $suggested'),
      ),
    );
  }

  void _openServerConnectionDialog() {
    final controller = context.read<BwpAppController>();
    final urlCtrl = TextEditingController(text: controller.activeApiUrl);
    String? healthMessage;
    bool testing = false;

    showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('Backend Server Connection'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Connect to Person A\'s FastAPI backend. Physical phones on Wi-Fi should use your PC\'s LAN IP (e.g. http://192.168.1.15:8000).',
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                children: [
                  ActionChip(
                    label: const Text('Wi-Fi LAN'),
                    onPressed: () => urlCtrl.text = 'http://192.168.1.15:8000',
                  ),
                  ActionChip(
                    label: const Text('Emulator'),
                    onPressed: () => urlCtrl.text = 'http://10.0.2.2:8000',
                  ),
                ],
              ),
              const SizedBox(height: 10),
              TextField(
                controller: urlCtrl,
                decoration: const InputDecoration(
                  labelText: 'FastAPI Base URL',
                  hintText: 'http://192.168.1.15:8000',
                ),
              ),
              if (healthMessage != null) ...[
                const SizedBox(height: 10),
                Text(
                  healthMessage!,
                  style: TextStyle(
                    fontWeight: FontWeight.w700,
                    color: healthMessage!.startsWith('Connected')
                        ? BwpColors.success
                        : BwpColors.error,
                  ),
                ),
              ],
            ],
          ),
          actions: [
            if (controller.config.allowDevMockTools)
              TextButton(
                onPressed: () async {
                  await controller.setDevMockMode(!controller.isDevMockActive);
                  if (ctx.mounted) Navigator.pop(ctx);
                },
                child: Text(
                  controller.isDevMockActive ? 'Use Live API' : 'Dev Sandbox',
                ),
              ),
            TextButton(
              onPressed: testing
                  ? null
                  : () async {
                      setDialogState(() {
                        testing = true;
                        healthMessage = null;
                      });
                      await controller.setApiBaseUrl(urlCtrl.text);
                      final ok = await controller.checkBackendHealth();
                      if (ctx.mounted) {
                        setDialogState(() {
                          testing = false;
                          healthMessage = ok
                              ? 'Connected (/health OK)'
                              : 'Cannot reach ${urlCtrl.text}';
                        });
                      }
                    },
              child: Text(testing ? 'Testing...' : 'Test /health'),
            ),
            FilledButton(
              onPressed: () async {
                await controller.setApiBaseUrl(urlCtrl.text);
                if (ctx.mounted) Navigator.pop(ctx);
              },
              child: const Text('Save'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final controller = context.watch<BwpAppController>();
    final scheme = Theme.of(context).colorScheme;

    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 14, 20, 28),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // Language & Server URL bar
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  SegmentedButton<BwpLanguage>(
                    showSelectedIcon: false,
                    segments: BwpLanguage.values
                        .map(
                          (lang) => ButtonSegment(
                            value: lang,
                            label: Text(lang.shortCode),
                          ),
                        )
                        .toList(),
                    selected: {controller.language},
                    onSelectionChanged: (set) =>
                        controller.setLanguage(set.first),
                  ),
                  TextButton.icon(
                    onPressed: _openServerConnectionDialog,
                    icon: Icon(
                      controller.isDevMockActive
                          ? Icons.science_rounded
                          : Icons.dns_outlined,
                      size: 18,
                    ),
                    label: Text(
                      controller.isDevMockActive
                          ? 'Dev Sandbox'
                          : 'Server URL',
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 16),

              // Original BWP Hero Header
              Container(
                padding: const EdgeInsets.all(22),
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                    colors: [
                      BwpColors.sanghaMaroon,
                      Color(0xFF47111F),
                    ],
                  ),
                  borderRadius: BorderRadius.circular(24),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const BwpLogo(size: 56),
                    const SizedBox(height: 16),
                    Text(
                      l10n.appTitle,
                      style: const TextStyle(
                        fontSize: 23,
                        fontWeight: FontWeight.w900,
                        color: Colors.white,
                        letterSpacing: -0.3,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      l10n.appTagline,
                      style: const TextStyle(
                        fontSize: 13,
                        color: BwpColors.saffronSoft,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                    const SizedBox(height: 14),
                    const Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: [
                        _HeroBadge(
                          icon: Icons.admin_panel_settings_outlined,
                          label: 'Admin-Verified KYC',
                        ),
                        _HeroBadge(
                          icon: Icons.card_membership_outlined,
                          label: 'Admin Referral Entry',
                        ),
                        _HeroBadge(
                          icon: Icons.receipt_long_outlined,
                          label: 'Audited Ledger',
                        ),
                      ],
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 20),

              // Mode Switcher: Sign In vs Register with Referral Code
              Container(
                padding: const EdgeInsets.all(4),
                decoration: BoxDecoration(
                  color: scheme.surfaceContainerHighest,
                  borderRadius: BorderRadius.circular(14),
                ),
                child: Row(
                  children: [
                    Expanded(
                      child: _ModeTab(
                        label: l10n.signIn,
                        selected: !_isRegisterMode,
                        onTap: () => setState(() => _isRegisterMode = false),
                      ),
                    ),
                    Expanded(
                      flex: 2,
                      child: _ModeTab(
                        label: l10n.createAccount,
                        selected: _isRegisterMode,
                        onTap: () => setState(() => _isRegisterMode = true),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 16),

              // Auth Form
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(18),
                  child: Form(
                    key: _formKey,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        if (_isRegisterMode) ...[
                          TextFormField(
                            controller: _referralCtrl,
                            textCapitalization: TextCapitalization.characters,
                            decoration: const InputDecoration(
                              labelText: 'Admin Referral Code *',
                              hintText: 'BWP-XXXXXXXX',
                              helperText:
                                  'Issued by an authorized BWP Administrator',
                              prefixIcon: Icon(Icons.card_giftcard_rounded),
                            ),
                            validator: (v) {
                              if (v == null || v.trim().length < 4) {
                                return 'Admin referral code is required.';
                              }
                              return null;
                            },
                          ),
                          const SizedBox(height: 14),
                          TextFormField(
                            controller: _nameCtrl,
                            textCapitalization: TextCapitalization.words,
                            decoration: const InputDecoration(
                              labelText: 'Full Name *',
                              prefixIcon: Icon(Icons.person_outline_rounded),
                            ),
                            validator: (v) {
                              if (v == null || v.trim().length < 2) {
                                return 'Enter at least 2 characters.';
                              }
                              return null;
                            },
                          ),
                          const SizedBox(height: 14),
                        ],
                        TextFormField(
                          controller: _emailCtrl,
                          keyboardType: TextInputType.emailAddress,
                          decoration: const InputDecoration(
                            labelText: 'Email Address *',
                            prefixIcon: Icon(Icons.mail_outline_rounded),
                          ),
                          validator: (v) {
                            if (v == null ||
                                !v.contains('@') ||
                                !v.contains('.')) {
                              return 'Enter a valid email address.';
                            }
                            return null;
                          },
                        ),
                        if (_isRegisterMode) ...[
                          const SizedBox(height: 14),
                          TextFormField(
                            controller: _phoneCtrl,
                            keyboardType: TextInputType.phone,
                            decoration: const InputDecoration(
                              labelText: 'Mobile Number *',
                              hintText: '+919876543210',
                              prefixIcon: Icon(Icons.phone_outlined),
                            ),
                            validator: (v) {
                              if (v == null || v.trim().isEmpty) {
                                return 'Mobile number is mandatory.';
                              }
                              final digits =
                                  v.replaceAll(RegExp(r'\D'), '');
                              if (digits.length < 10 || digits.length > 15) {
                                return 'Enter a valid 10 to 15 digit mobile number.';
                              }
                              return null;
                            },
                          ),
                        ],
                        const SizedBox(height: 14),
                        TextFormField(
                          controller: _passwordCtrl,
                          obscureText: _obscurePassword,
                          onChanged: (v) {
                            if (_isRegisterMode) {
                              setState(() {
                                _passwordScore =
                                    PasswordValidator.strengthScore(v);
                              });
                            }
                          },
                          decoration: InputDecoration(
                            labelText: 'Password *',
                            prefixIcon: const Icon(Icons.lock_outline_rounded),
                            suffixIcon: IconButton(
                              onPressed: () => setState(
                                () => _obscurePassword = !_obscurePassword,
                              ),
                              icon: Icon(
                                _obscurePassword
                                    ? Icons.visibility_outlined
                                    : Icons.visibility_off_outlined,
                              ),
                            ),
                          ),
                          validator: (v) {
                            if (_isRegisterMode) {
                              return PasswordValidator.validate(v);
                            }
                            if (v == null || v.isEmpty) {
                              return 'Password is required.';
                            }
                            return null;
                          },
                        ),
                        if (_isRegisterMode) ...[
                          const SizedBox(height: 10),
                          _PasswordStrengthPanel(
                            score: _passwordScore,
                            onSuggest: _suggestPassword,
                          ),
                        ],
                        const SizedBox(height: 18),
                        FilledButton(
                          onPressed: controller.isBusy ? null : _submit,
                          child: controller.isBusy
                              ? const SizedBox(
                                  height: 20,
                                  width: 20,
                                  child: CircularProgressIndicator(
                                    strokeWidth: 2.4,
                                    color: Colors.white,
                                  ),
                                )
                              : Text(
                                  _isRegisterMode
                                      ? l10n.createAccount
                                      : l10n.signIn,
                                ),
                        ),
                        const SizedBox(height: 12),
                        Row(
                          children: [
                            const Expanded(child: Divider()),
                            Padding(
                              padding:
                                  const EdgeInsets.symmetric(horizontal: 10),
                              child: Text(
                                'OR',
                                style: Theme.of(context).textTheme.bodySmall,
                              ),
                            ),
                            const Expanded(child: Divider()),
                          ],
                        ),
                        const SizedBox(height: 12),
                        OutlinedButton.icon(
                          onPressed:
                              controller.isBusy ? null : _handleGoogleSignIn,
                          icon: const Icon(Icons.g_mobiledata_rounded, size: 28),
                          label: Text(l10n.googleSignIn),
                        ),
                        const SizedBox(height: 6),
                        TextButton.icon(
                          onPressed: () {
                            showModalBottomSheet<bool>(
                              context: context,
                              isScrollControlled: true,
                              builder: (_) => OtpVerificationSheet(
                                initialDestination: _emailCtrl.text.trim(),
                                initialPurpose: OtpPurpose.emailVerification,
                              ),
                            );
                          },
                          icon: const Icon(Icons.sms_outlined, size: 18),
                          label: Text(l10n.verifyOtp),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 10),
              Text(
                'Connected API: ${controller.activeApiUrl}',
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _PasswordStrengthPanel extends StatelessWidget {
  const _PasswordStrengthPanel({
    required this.score,
    required this.onSuggest,
  });

  final int score;
  final VoidCallback onSuggest;

  @override
  Widget build(BuildContext context) {
    final color = switch (score) {
      <= 2 => BwpColors.error,
      3 => BwpColors.warning,
      4 => BwpColors.saffron,
      _ => BwpColors.success,
    };
    final label = switch (score) {
      0 => 'Enter strong password (8+ chars, A-Z, a-z, 0-9, symbol)',
      <= 2 => 'Weak — simple passwords are not accepted',
      3 => 'Fair — add numbers & special characters',
      4 => 'Good — almost strong',
      _ => 'Strong password',
    };

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(999),
          child: LinearProgressIndicator(
            value: score / 5.0,
            minHeight: 6,
            color: color,
          ),
        ),
        const SizedBox(height: 6),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Expanded(
              child: Text(
                label,
                style: TextStyle(
                  fontSize: 11.5,
                  fontWeight: FontWeight.w600,
                  color: score == 0 ? null : color,
                ),
              ),
            ),
            TextButton.icon(
              onPressed: onSuggest,
              icon: const Icon(Icons.auto_fix_high_rounded, size: 16),
              label: const Text('Suggest'),
            ),
          ],
        ),
      ],
    );
  }
}

class _HeroBadge extends StatelessWidget {
  const _HeroBadge({required this.icon, required this.label});
  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: BwpColors.saffronLight),
          const SizedBox(width: 6),
          Text(
            label,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 11.5,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }
}

class _ModeTab extends StatelessWidget {
  const _ModeTab({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 6),
        decoration: BoxDecoration(
          color: selected ? scheme.surface : Colors.transparent,
          borderRadius: BorderRadius.circular(11),
          boxShadow: selected
              ? [
                  BoxShadow(
                    color: Colors.black.withValues(alpha: 0.06),
                    blurRadius: 6,
                    offset: const Offset(0, 2),
                  ),
                ]
              : null,
        ),
        child: Text(
          label,
          textAlign: TextAlign.center,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: TextStyle(
            fontSize: 13,
            fontWeight: FontWeight.w700,
            color: selected ? scheme.primary : scheme.onSurfaceVariant,
          ),
        ),
      ),
    );
  }
}
