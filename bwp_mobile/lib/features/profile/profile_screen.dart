import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/models/bwp_models.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/widgets/bwp_widgets.dart';
import '../auth/otp_verification_sheet.dart';
import '../donations/my_giving_screen.dart';
import '../kyc/kyc_screen.dart';
import '../referrals/referrals_screen.dart';
import '../seva/one_rupee_seva_screen.dart';
import '../transparency/transparency_screen.dart';
import 'notifications_screen.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final controller = context.watch<BwpAppController>();
    final user = controller.user;

    return Scaffold(
      appBar: AppBar(title: Text(l10n.navProfile)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (user != null)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Row(
                  children: [
                    CircleAvatar(
                      radius: 28,
                      backgroundColor: BwpColors.royalBlue,
                      child: Text(
                        user.fullName.isNotEmpty
                            ? user.fullName[0].toUpperCase()
                            : 'B',
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 20,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            user.fullName,
                            style: Theme.of(context).textTheme.titleLarge,
                          ),
                          const SizedBox(height: 2),
                          Text(
                            user.email,
                            style: Theme.of(context).textTheme.bodyMedium,
                          ),
                          const SizedBox(height: 8),
                          BwpStatusPill.kyc(user.kycStatus),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          const SizedBox(height: 14),

          // Account Modules
          Card(
            child: Column(
              children: [
                ListTile(
                  leading: const Icon(Icons.verified_user_outlined),
                  title: Text(l10n.kycVerification),
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(builder: (_) => const KycScreen()),
                  ),
                ),
                const Divider(height: 1),
                ListTile(
                  leading: const Icon(Icons.receipt_long_outlined),
                  title: Text(l10n.myGiving),
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const MyGivingScreen(),
                    ),
                  ),
                ),
                const Divider(height: 1),
                ListTile(
                  leading: const Icon(Icons.spa_outlined),
                  title: Text(l10n.oneRupeeDay),
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const OneRupeeSevaScreen(),
                    ),
                  ),
                ),
                const Divider(height: 1),
                ListTile(
                  leading: const Icon(Icons.insights_outlined),
                  title: const Text('Public Transparency Reports'),
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const TransparencyScreen(),
                    ),
                  ),
                ),
                const Divider(height: 1),
                ListTile(
                  leading: const Icon(Icons.group_add_outlined),
                  title: Text(l10n.referrals),
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const ReferralsScreen(),
                    ),
                  ),
                ),
                const Divider(height: 1),
                ListTile(
                  leading: const Icon(Icons.mark_email_read_outlined),
                  title: Text(l10n.verifyOtp),
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: () => showModalBottomSheet<bool>(
                    context: context,
                    isScrollControlled: true,
                    builder: (_) => OtpVerificationSheet(
                      initialDestination: user?.email ?? '',
                      initialPurpose: OtpPurpose.emailVerification,
                    ),
                  ),
                ),
                const Divider(height: 1),
                ListTile(
                  leading: const Icon(Icons.notifications_outlined),
                  title: Text(l10n.notifications),
                  trailing: controller.unreadNotificationCount > 0
                      ? CircleAvatar(
                          radius: 11,
                          backgroundColor: BwpColors.royalBlue,
                          child: Text(
                            '${controller.unreadNotificationCount}',
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 11,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        )
                      : const Icon(Icons.chevron_right_rounded),
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const NotificationsScreen(),
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),

          // Settings: Language & Theme
          Text(l10n.settings, style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    l10n.t('language_label'),
                    style: const TextStyle(fontWeight: FontWeight.w500),
                  ),
                  const SizedBox(height: 10),
                  SegmentedButton<BwpLanguage>(
                    showSelectedIcon: false,
                    segments: BwpLanguage.values
                        .map(
                          (lang) => ButtonSegment(
                            value: lang,
                            label: Text(lang.nativeName),
                          ),
                        )
                        .toList(),
                    selected: {controller.language},
                    onSelectionChanged: (set) =>
                        controller.setLanguage(set.first),
                  ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 12),
          Card(
            child: ListTile(
              leading: const Icon(Icons.dns_outlined),
              title: const Text('Server & UPI Settings'),
              subtitle: Text(
                'API: ${controller.activeApiUrl}\nUPI: ${controller.activeUpiVpa.isEmpty ? "Not configured" : controller.activeUpiVpa}',
              ),
              isThreeLine: true,
              trailing: const Icon(Icons.chevron_right_rounded),
              onTap: () => _openServerAndUpiDialog(context, controller),
            ),
          ),

          if (controller.config.allowDevMockTools) ...[
            const SizedBox(height: 12),
            Card(
              child: SwitchListTile(
                secondary: const Icon(Icons.science_outlined),
                title: const Text('Dev Offline Contract Mode'),
                subtitle: Text('API: ${controller.activeApiUrl}'),
                value: controller.isDevMockActive,
                onChanged: (v) => controller.setDevMockMode(v),
              ),
            ),
          ],

          const SizedBox(height: 18),
          OutlinedButton.icon(
            onPressed: controller.logout,
            style: OutlinedButton.styleFrom(
              foregroundColor: BwpColors.error,
            ),
            icon: const Icon(Icons.logout_rounded),
            label: Text(l10n.logout),
          ),
        ],
      ),
    );
  }

  void _openServerAndUpiDialog(
    BuildContext context,
    BwpAppController controller,
  ) {
    final apiCtrl = TextEditingController(text: controller.activeApiUrl);
    final upiCtrl = TextEditingController(text: controller.activeUpiVpa);
    bool scanning = false;
    String? scanMessage;

    showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('Backend & Merchant UPI'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              TextField(
                controller: apiCtrl,
                decoration: InputDecoration(
                  labelText: 'FastAPI Server URL',
                  hintText: controller.config.apiBaseUrl,
                ),
              ),
              const SizedBox(height: 8),
              ActionChip(
                label: Text(scanning ? 'Scanning Wi-Fi...' : 'Auto-Find on Wi-Fi'),
                onPressed: scanning
                    ? null
                    : () async {
                        setDialogState(() {
                          scanning = true;
                          scanMessage = null;
                        });
                        final found = await controller.autoDiscoverBackendUrl();
                        if (ctx.mounted) {
                          setDialogState(() {
                            scanning = false;
                            if (found != null) {
                              apiCtrl.text = found;
                              scanMessage = 'Found: $found';
                            } else {
                              scanMessage = 'No BWP server found on Wi-Fi.';
                            }
                          });
                        }
                      },
              ),
              if (scanMessage != null) ...[
                const SizedBox(height: 6),
                Text(
                  scanMessage!,
                  style: const TextStyle(fontSize: 12),
                ),
              ],
              const SizedBox(height: 12),
              TextField(
                controller: upiCtrl,
                decoration: const InputDecoration(
                  labelText: 'Verified Merchant UPI VPA',
                  hintText: 'merchant@okicici',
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
              onPressed: () async {
                await controller.setApiBaseUrl(apiCtrl.text);
                await controller.setUpiVpa(upiCtrl.text);
                await controller.refreshAllData();
                if (ctx.mounted) Navigator.pop(ctx);
              },
              child: const Text('Save & Sync'),
            ),
          ],
        ),
      ),
    );
  }
}
