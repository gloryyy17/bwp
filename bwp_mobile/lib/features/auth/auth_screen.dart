import 'dart:math' as math;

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
  final _addressCtrl = TextEditingController();
  final _cityCtrl = TextEditingController();
  final _stateCtrl = TextEditingController();
  final _countryCtrl = TextEditingController(text: 'India');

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
    _addressCtrl.dispose();
    _cityCtrl.dispose();
    _stateCtrl.dispose();
    _countryCtrl.dispose();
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
              Text(
                'Connect to the BWP FastAPI backend on the same Wi-Fi as your PC (active: ${controller.activeApiUrl}).',
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 6,
                children: [
                  ActionChip(
                    label: const Text('Auto-Find on Wi-Fi'),
                    onPressed: testing
                        ? null
                        : () async {
                            setDialogState(() {
                              testing = true;
                              healthMessage = 'Scanning Wi-Fi for BWP server...';
                            });
                            final found =
                                await controller.autoDiscoverBackendUrl();
                            if (ctx.mounted) {
                              setDialogState(() {
                                testing = false;
                                if (found != null) {
                                  urlCtrl.text = found;
                                  healthMessage = 'Connected ($found)';
                                } else {
                                  healthMessage =
                                      'No BWP server found on Wi-Fi.';
                                }
                              });
                            }
                          },
                  ),
                  ActionChip(
                    label: const Text('USB (127.0.0.1)'),
                    onPressed: () => urlCtrl.text = 'http://127.0.0.1:8000',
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
                decoration: InputDecoration(
                  labelText: 'FastAPI Base URL',
                  hintText: controller.config.apiBaseUrl,
                ),
              ),
              if (healthMessage != null) ...[
                const SizedBox(height: 10),
                Text(
                  healthMessage!,
                  style: TextStyle(
                    fontWeight: FontWeight.w600,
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
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      body: Stack(
        children: [
          // Soft light-lavender/periwinkle gradient backdrop matching clean reference layout
          Container(
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topCenter,
                end: Alignment.bottomCenter,
                colors: isDark
                    ? const [Color(0xFF0B1120), Color(0xFF101B36)]
                    : const [
                        Color(0xFFE3E7FE),
                        Color(0xFFEBEEFF),
                        Color(0xFFDFE4FE),
                      ],
              ),
            ),
          ),

          // Subtle circular Dharma wheel arcs in top-left and bottom-right corners
          Positioned.fill(
            child: IgnorePointer(
              child: CustomPaint(
                painter: _ChakraCornerWatermarkPainter(
                  color: isDark
                      ? Colors.white.withValues(alpha: 0.05)
                      : const Color(0xFFA7B1F5).withValues(alpha: 0.40),
                ),
              ),
            ),
          ),

          SafeArea(
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 460),
                child: SingleChildScrollView(
                  keyboardDismissBehavior:
                      ScrollViewKeyboardDismissBehavior.onDrag,
                  padding: EdgeInsets.fromLTRB(
                    24,
                    _isRegisterMode ? 24 : 52,
                    24,
                    28,
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      // Centered Buddhist Welfare emblem at the top (long-press for server diagnostics)
                      Center(
                        child: GestureDetector(
                          onLongPress: _openServerConnectionDialog,
                          child: BwpLogo(size: _isRegisterMode ? 62 : 72),
                        ),
                      ),
                      SizedBox(height: _isRegisterMode ? 20 : 32),

                      // Left-aligned heading
                      Text(
                        _isRegisterMode ? '1. Personal Information' : 'Login',
                        style: Theme.of(context)
                            .textTheme
                            .headlineMedium
                            ?.copyWith(
                              fontSize: 23,
                              fontWeight: FontWeight.w600,
                            ),
                      ),
                      if (_isRegisterMode) ...[
                        const SizedBox(height: 4),
                        Text(
                          l10n.createAccount,
                          style: TextStyle(
                            fontSize: 13.5,
                            fontWeight: FontWeight.w500,
                            color: isDark
                                ? BwpColors.cobaltLight
                                : BwpColors.cobaltBlue,
                          ),
                        ),
                      ],
                      const SizedBox(height: 20),

                      Form(
                        key: _formKey,
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            if (_isRegisterMode) ...[
                              const _ReferenceFieldLabel(label: 'Referral Code'),
                              _WhiteFieldBox(
                                child: TextFormField(
                                  controller: _referralCtrl,
                                  textInputAction: TextInputAction.next,
                                  textCapitalization:
                                      TextCapitalization.characters,
                                  decoration: _cleanFieldDecoration(
                                    context,
                                    hintText: 'Referral Code (Admin Issued)',
                                  ),
                                  validator: (v) {
                                    if (v == null || v.trim().length < 4) {
                                      return 'Admin referral code is required.';
                                    }
                                    return null;
                                  },
                                ),
                              ),
                              const SizedBox(height: 14),
                              const _ReferenceFieldLabel(label: 'Name'),
                              _WhiteFieldBox(
                                child: TextFormField(
                                  controller: _nameCtrl,
                                  textInputAction: TextInputAction.next,
                                  textCapitalization: TextCapitalization.words,
                                  decoration: _cleanFieldDecoration(
                                    context,
                                    hintText: 'Name',
                                  ),
                                  validator: (v) {
                                    if (v == null || v.trim().length < 2) {
                                      return 'Enter at least 2 characters.';
                                    }
                                    return null;
                                  },
                                ),
                              ),
                              const SizedBox(height: 14),
                            ],
                            const _ReferenceFieldLabel(label: 'Email'),
                            _WhiteFieldBox(
                              child: TextFormField(
                                controller: _emailCtrl,
                                textInputAction: TextInputAction.next,
                                keyboardType: TextInputType.emailAddress,
                                decoration: _cleanFieldDecoration(
                                  context,
                                  hintText: 'Email',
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
                            ),
                            if (_isRegisterMode) ...[
                              const SizedBox(height: 14),
                              const _ReferenceFieldLabel(
                                label: 'Mobile Number *',
                              ),
                              _WhiteFieldBox(
                                child: TextFormField(
                                  controller: _phoneCtrl,
                                  textInputAction: TextInputAction.next,
                                  keyboardType: TextInputType.phone,
                                  decoration: _cleanFieldDecoration(
                                    context,
                                    hintText: '+919876543210',
                                  ),
                                  validator: (v) {
                                    if (v == null || v.trim().isEmpty) {
                                      return 'Mobile number is mandatory.';
                                    }
                                    final digits =
                                        v.replaceAll(RegExp(r'\D'), '');
                                    if (digits.length < 10 ||
                                        digits.length > 15) {
                                      return 'Enter a valid 10 to 15 digit mobile number.';
                                    }
                                    return null;
                                  },
                                ),
                              ),
                            ],
                            const SizedBox(height: 14),
                            const _ReferenceFieldLabel(label: 'Password'),
                            _WhiteFieldBox(
                              child: TextFormField(
                                controller: _passwordCtrl,
                                obscureText: _obscurePassword,
                                textInputAction: _isRegisterMode
                                    ? TextInputAction.next
                                    : TextInputAction.done,
                                onFieldSubmitted: (_) {
                                  if (!_isRegisterMode && !controller.isBusy) {
                                    _submit();
                                  }
                                },
                                onChanged: (v) {
                                  if (_isRegisterMode) {
                                    setState(() {
                                      _passwordScore =
                                          PasswordValidator.strengthScore(v);
                                    });
                                  }
                                },
                                decoration: _cleanFieldDecoration(
                                  context,
                                  hintText: 'Password',
                                  suffixIcon: IconButton(
                                    onPressed: () => setState(
                                      () =>
                                          _obscurePassword = !_obscurePassword,
                                    ),
                                    icon: Icon(
                                      _obscurePassword
                                          ? Icons.visibility_outlined
                                          : Icons.visibility_off_outlined,
                                      color: BwpColors.royalBlue,
                                      size: 20,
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
                            ),
                            if (_isRegisterMode) ...[
                              const SizedBox(height: 10),
                              _PasswordStrengthPanel(
                                score: _passwordScore,
                                onSuggest: _suggestPassword,
                              ),
                              const SizedBox(height: 10),
                              const _ReferenceFieldLabel(label: 'Address'),
                              _WhiteFieldBox(
                                child: TextFormField(
                                  controller: _addressCtrl,
                                  textInputAction: TextInputAction.next,
                                  textCapitalization:
                                      TextCapitalization.sentences,
                                  decoration: _cleanFieldDecoration(
                                    context,
                                    hintText: 'Address',
                                  ),
                                ),
                              ),
                              const SizedBox(height: 14),
                              const _ReferenceFieldLabel(label: 'City'),
                              _WhiteFieldBox(
                                child: TextFormField(
                                  controller: _cityCtrl,
                                  textInputAction: TextInputAction.next,
                                  textCapitalization: TextCapitalization.words,
                                  decoration: _cleanFieldDecoration(
                                    context,
                                    hintText: 'City',
                                  ),
                                ),
                              ),
                              const SizedBox(height: 14),
                              Row(
                                children: [
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        const _ReferenceFieldLabel(
                                          label: 'State',
                                        ),
                                        _WhiteFieldBox(
                                          child: TextFormField(
                                            controller: _stateCtrl,
                                            textInputAction:
                                                TextInputAction.next,
                                            textCapitalization:
                                                TextCapitalization.words,
                                            decoration: _cleanFieldDecoration(
                                              context,
                                              hintText: 'State',
                                            ),
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                  const SizedBox(width: 14),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        const _ReferenceFieldLabel(
                                          label: 'Country',
                                        ),
                                        _WhiteFieldBox(
                                          child: TextFormField(
                                            controller: _countryCtrl,
                                            textInputAction:
                                                TextInputAction.done,
                                            textCapitalization:
                                                TextCapitalization.words,
                                            decoration: _cleanFieldDecoration(
                                              context,
                                              hintText: 'Country',
                                            ),
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                ],
                              ),
                            ],
                            const SizedBox(height: 22),

                            // Full-width deep blue Login / Register CTA button
                            Container(
                              decoration: BoxDecoration(
                                borderRadius: BorderRadius.circular(12),
                                boxShadow: [
                                  BoxShadow(
                                    color: BwpColors.royalBlue
                                        .withValues(alpha: 0.24),
                                    blurRadius: 12,
                                    offset: const Offset(0, 5),
                                  ),
                                ],
                              ),
                              child: FilledButton(
                                onPressed: controller.isBusy ? null : _submit,
                                style: FilledButton.styleFrom(
                                  backgroundColor: BwpColors.royalBlue,
                                  foregroundColor: Colors.white,
                                  minimumSize: const Size.fromHeight(48),
                                  elevation: 0,
                                  shape: RoundedRectangleBorder(
                                    borderRadius: BorderRadius.circular(12),
                                  ),
                                ),
                                child: controller.isBusy
                                    ? const SizedBox(
                                        height: 20,
                                        width: 20,
                                        child: CircularProgressIndicator(
                                          strokeWidth: 2.2,
                                          color: Colors.white,
                                        ),
                                      )
                                    : Text(
                                        _isRegisterMode
                                            ? l10n.createAccount
                                            : 'Login',
                                        style: const TextStyle(
                                          fontSize: 15,
                                          fontWeight: FontWeight.w600,
                                        ),
                                      ),
                              ),
                            ),
                            const SizedBox(height: 18),

                            // Register / Login toggle immediately below CTA button
                            Wrap(
                              alignment: WrapAlignment.center,
                              crossAxisAlignment: WrapCrossAlignment.center,
                              children: [
                                Text(
                                  _isRegisterMode
                                      ? 'Already a member? '
                                      : 'Not a member ? ',
                                  style: TextStyle(
                                    fontSize: 13.5,
                                    fontWeight: FontWeight.w500,
                                    color: isDark
                                        ? BwpColors.darkTextPrimary
                                        : BwpColors.lightTextPrimary,
                                  ),
                                ),
                                GestureDetector(
                                  onTap: () => setState(
                                    () => _isRegisterMode = !_isRegisterMode,
                                  ),
                                  child: Padding(
                                    padding: const EdgeInsets.symmetric(
                                      vertical: 4,
                                      horizontal: 2,
                                    ),
                                    child: Text(
                                      _isRegisterMode
                                          ? 'Login'
                                          : 'Register Now',
                                      style: TextStyle(
                                        fontSize: 13.5,
                                        fontWeight: FontWeight.w600,
                                        color: isDark
                                            ? BwpColors.cobaltLight
                                            : BwpColors.royalBlue,
                                      ),
                                    ),
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 16),

                            // Preserved Google Sign-In & OTP Verification subtly below
                            OutlinedButton.icon(
                              onPressed: controller.isBusy
                                  ? null
                                  : _handleGoogleSignIn,
                              style: OutlinedButton.styleFrom(
                                backgroundColor: isDark
                                    ? BwpColors.darkSurface
                                    : Colors.white.withValues(alpha: 0.85),
                                foregroundColor: isDark
                                    ? BwpColors.darkTextPrimary
                                    : BwpColors.royalBlue,
                                minimumSize: const Size.fromHeight(44),
                                side: BorderSide(
                                  color: BwpColors.royalBlue
                                      .withValues(alpha: 0.18),
                                ),
                              ),
                              icon: const Icon(
                                Icons.g_mobiledata_rounded,
                                size: 24,
                              ),
                              label: Text(l10n.googleSignIn),
                            ),
                            const SizedBox(height: 4),
                            TextButton.icon(
                              onPressed: () {
                                showModalBottomSheet<bool>(
                                  context: context,
                                  isScrollControlled: true,
                                  builder: (_) => OtpVerificationSheet(
                                    initialDestination: _emailCtrl.text.trim(),
                                    initialPurpose:
                                        OtpPurpose.emailVerification,
                                  ),
                                );
                              },
                              icon: const Icon(Icons.sms_outlined, size: 16),
                              label: Text(l10n.verifyOtp),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  InputDecoration _cleanFieldDecoration(
    BuildContext context, {
    required String hintText,
    Widget? suffixIcon,
  }) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    return InputDecoration(
      hintText: hintText,
      hintStyle: TextStyle(
        fontSize: 13.5,
        color: isDark ? BwpColors.darkTextSecondary : const Color(0xFF64748B),
        fontWeight: FontWeight.w400,
      ),
      filled: true,
      fillColor: isDark ? BwpColors.darkSurface : Colors.white,
      suffixIcon: suffixIcon,
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: BorderSide.none,
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: BorderSide.none,
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: BwpColors.royalBlue, width: 1.4),
      ),
      errorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: BwpColors.error, width: 1.2),
      ),
      focusedErrorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: BwpColors.error, width: 1.4),
      ),
    );
  }
}

class _ReferenceFieldLabel extends StatelessWidget {
  const _ReferenceFieldLabel({required this.label});
  final String label;

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    return Padding(
      padding: const EdgeInsets.only(left: 2, bottom: 5),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 13,
          fontWeight: FontWeight.w500,
          color: isDark ? BwpColors.cobaltLight : BwpColors.royalBlue,
        ),
      ),
    );
  }
}

class _WhiteFieldBox extends StatelessWidget {
  const _WhiteFieldBox({required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    return DecoratedBox(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(12),
        boxShadow: isDark
            ? null
            : [
                BoxShadow(
                  color: BwpColors.royalBlue.withValues(alpha: 0.05),
                  blurRadius: 8,
                  offset: const Offset(0, 2),
                ),
              ],
      ),
      child: child,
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
      4 => BwpColors.cobaltBlue,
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
            minHeight: 5,
            color: color,
          ),
        ),
        const SizedBox(height: 4),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Expanded(
              child: Text(
                label,
                style: TextStyle(
                  fontSize: 11.5,
                  fontWeight: FontWeight.w500,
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

/// Subtle circular Dharma wheel corner arcs in top-left and bottom-right corners.
class _ChakraCornerWatermarkPainter extends CustomPainter {
  const _ChakraCornerWatermarkPainter({required this.color});
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    _drawWheel(canvas, Offset(size.width * 0.08, size.height * 0.06), 195);
    _drawWheel(canvas, Offset(size.width * 0.94, size.height * 0.94), 195);
  }

  void _drawWheel(Canvas canvas, Offset center, double radius) {
    final rimPaint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 14;
    canvas.drawCircle(center, radius, rimPaint);

    final spokePaint = Paint()
      ..color = color
      ..strokeWidth = 6
      ..strokeCap = StrokeCap.round;

    final dotPaint = Paint()..color = color;

    const spokes = 20;
    for (var i = 0; i < spokes; i++) {
      final angle = (2 * math.pi / spokes) * i;
      final end = Offset(
        center.dx + (radius - 6) * math.cos(angle),
        center.dy + (radius - 6) * math.sin(angle),
      );
      canvas.drawLine(center, end, spokePaint);

      final halfAngle = angle + (math.pi / spokes);
      final dotCenter = Offset(
        center.dx + (radius - 10) * math.cos(halfAngle),
        center.dy + (radius - 10) * math.sin(halfAngle),
      );
      canvas.drawCircle(dotCenter, 7, dotPaint);
    }
  }

  @override
  bool shouldRepaint(covariant _ChakraCornerWatermarkPainter oldDelegate) =>
      oldDelegate.color != color;
}
