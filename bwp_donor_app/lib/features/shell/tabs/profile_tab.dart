import 'package:flutter/material.dart';

import '../../../core/l10n/app_localizations.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/widgets/bwp_widgets.dart';
import '../../auth/auth_controller.dart';
import '../shell_controller.dart';

class ProfileTab extends StatelessWidget {
  const ProfileTab({
    super.key,
    required this.controller,
    required this.authController,
    required this.localeController,
    required this.onLanguageSelected,
    required this.onOpenAuth,
    required this.onOpenKyc,
    required this.onOpenTransparency,
    required this.onOpenDailyGiving,
  });

  final BwpShellController controller;
  final AuthController authController;
  final LocaleController localeController;
  final ValueChanged<BwpLanguage> onLanguageSelected;
  final VoidCallback onOpenAuth;
  final VoidCallback onOpenKyc;
  final VoidCallback onOpenTransparency;
  final VoidCallback onOpenDailyGiving;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final isConnected = controller.backendReachable == true;

    return ListenableBuilder(
      listenable: authController,
      builder: (context, _) {
        final user = authController.currentUser;
        final kyc = authController.kycStatus ?? controller.kycStatus;

        return ListView(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
          children: [
            Text(
              l10n.profileTitle,
              style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
            ),
            const SizedBox(height: 16),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      l10n.languageLabel,
                      style: const TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 10),
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: BwpLanguage.values.map((language) {
                        final selected = localeController.language == language;
                        return ChoiceChip(
                          label: Text(language.nativeName),
                          selected: selected,
                          onSelected: (_) => onLanguageSelected(language),
                        );
                      }).toList(),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            Card(
              child: Column(
                children: [
                  ListTile(
                    leading: const Icon(
                      Icons.person_outline_rounded,
                      color: BwpColors.maroon,
                    ),
                    title: Text(user?.fullName ?? l10n.accountAndKyc),
                    subtitle: Text(user?.email ?? l10n.signInRegister),
                    trailing: const Icon(Icons.chevron_right_rounded),
                    onTap: onOpenAuth,
                  ),
                  const Divider(height: 1),
                  ListTile(
                    leading: const Icon(
                      Icons.verified_user_outlined,
                      color: BwpColors.sage,
                    ),
                    title: Text(l10n.kycVerificationTitle),
                    subtitle: Text(
                      kyc != null
                          ? '${l10n.kycStatusLabel}: ${kyc.kycStatus.apiValue}'
                          : l10n.verifyKycFirst,
                    ),
                    trailing: const Icon(Icons.chevron_right_rounded),
                    onTap: onOpenKyc,
                  ),
                  const Divider(height: 1),
                  ListTile(
                    leading: const Icon(
                      Icons.currency_rupee_rounded,
                      color: BwpColors.sage,
                    ),
                    title: Text(l10n.dailyRupeeBannerTitle),
                    subtitle: Text(l10n.joinDailyRupee),
                    trailing: const Icon(Icons.chevron_right_rounded),
                    onTap: onOpenDailyGiving,
                  ),
                  const Divider(height: 1),
                  ListTile(
                    leading: const Icon(
                      Icons.verified_outlined,
                      color: BwpColors.saffronDark,
                    ),
                    title: Text(l10n.transparencyReports),
                    subtitle: Text(l10n.aboutBwp),
                    trailing: const Icon(Icons.chevron_right_rounded),
                    onTap: onOpenTransparency,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            l10n.serverStatus,
                            style: const TextStyle(
                              fontWeight: FontWeight.w700,
                              fontSize: 14,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            controller.config.apiBaseUrl,
                            style: const TextStyle(
                              fontSize: 12.5,
                              color: BwpColors.textSecondary,
                            ),
                          ),
                        ],
                      ),
                    ),
                    BwpStatusPill(
                      label: isConnected
                          ? l10n.backendConnected
                          : l10n.backendOffline,
                      color: isConnected ? BwpColors.success : BwpColors.warning,
                      backgroundColor: isConnected
                          ? BwpColors.sageSoft
                          : BwpColors.saffronSoft,
                    ),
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
