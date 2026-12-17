import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/state/bwp_app_controller.dart';
import '../../core/theme/bwp_colors.dart';
import '../../core/widgets/bwp_widgets.dart';

class ReferralsScreen extends StatefulWidget {
  const ReferralsScreen({super.key});

  @override
  State<ReferralsScreen> createState() => _ReferralsScreenState();
}

class _ReferralsScreenState extends State<ReferralsScreen> {
  final _redeemCtrl = TextEditingController();

  @override
  void dispose() {
    _redeemCtrl.dispose();
    super.dispose();
  }

  Future<void> _generateCode() async {
    final controller = context.read<BwpAppController>();
    final created = await controller.generateReferralCode();
    if (!mounted) return;
    if (created != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Generated referral code ${created.code}')),
      );
    } else if (controller.errorMessage != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(controller.errorMessage!)),
      );
    }
  }

  Future<void> _redeemCode() async {
    final code = _redeemCtrl.text.trim().toUpperCase();
    if (code.length < 4) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Enter a valid referral code.')),
      );
      return;
    }
    final controller = context.read<BwpAppController>();
    final ok = await controller.redeemReferralCode(code);
    if (!mounted) return;
    if (ok) {
      _redeemCtrl.clear();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Referral code $code redeemed!')),
      );
    } else if (controller.errorMessage != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(controller.errorMessage!)),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final controller = context.watch<BwpAppController>();
    final user = controller.user;
    final codes = controller.referralCodes;
    final totalMembersReferred =
        codes.fold<int>(0, (sum, c) => sum + c.redemptionCount);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.referrals)),
      body: RefreshIndicator(
        onRefresh: controller.refreshAllData,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Sangha Network Summary Banner
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                gradient: const LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: [BwpColors.royalBlue, BwpColors.cobaltBlue, BwpColors.skyAccent],
                ),
                borderRadius: BorderRadius.circular(18),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Sangha Referral Network',
                          style: TextStyle(
                            color: Colors.white,
                            fontSize: 17.5,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'New members register using a referral code issued by a BWP Administrator. Self-referrals and duplicate redemptions are blocked at ledger level.',
                          style: TextStyle(
                            color: Colors.white.withValues(alpha: 0.88),
                            fontSize: 12.5,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 14),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 14,
                      vertical: 12,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.white.withValues(alpha: 0.16),
                      borderRadius: BorderRadius.circular(16),
                    ),
                    child: Column(
                      children: [
                        Text(
                          '$totalMembersReferred',
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 21,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        const Text(
                          'Members',
                          style: TextStyle(color: Colors.white70, fontSize: 11),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),

            // Redeem Someone's Code
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Redeem Member Referral Code',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'Have an invite code like BWP-XXXXXXXX? Redeem it once on your account.',
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          child: TextField(
                            controller: _redeemCtrl,
                            textCapitalization: TextCapitalization.characters,
                            decoration: const InputDecoration(
                              hintText: 'BWP-XXXXXXXX',
                              prefixIcon: Icon(Icons.card_giftcard_rounded),
                            ),
                          ),
                        ),
                        const SizedBox(width: 10),
                        FilledButton(
                          onPressed: controller.isBusy ? null : _redeemCode,
                          style: FilledButton.styleFrom(
                            minimumSize: const Size(100, 52),
                          ),
                          child: const Text('Redeem'),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Admin Referral Codes Header
            if (user?.isAdmin ?? false) ...[
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    'Admin Referral Codes (${codes.length})',
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                  TextButton.icon(
                    onPressed: controller.isBusy ? null : _generateCode,
                    icon: const Icon(Icons.add_circle_outline_rounded),
                    label: const Text('Generate New'),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              if (codes.isEmpty)
                BwpEmptyState(
                  icon: Icons.group_add_outlined,
                  title: 'No referral codes yet',
                  subtitle:
                      'Generate a unique BWP-XXXXXXXX code to onboard new members.',
                  actionLabel: 'Generate Code',
                  onAction: _generateCode,
                )
              else
                ...codes.map(
                  (item) => Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: Card(
                      child: Padding(
                        padding: const EdgeInsets.all(14),
                        child: Row(
                          children: [
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Row(
                                    children: [
                                      Text(
                                        item.code,
                                        style: const TextStyle(
                                          fontSize: 15.5,
                                          fontWeight: FontWeight.w600,
                                          letterSpacing: 0.6,
                                        ),
                                      ),
                                      const SizedBox(width: 8),
                                      BwpStatusPill(
                                        label: item.isActive
                                            ? 'ACTIVE'
                                            : 'PAUSED',
                                        color: item.isActive
                                            ? BwpColors.success
                                            : BwpColors.warning,
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 4),
                                  Text(
                                    '${item.redemptionCount} member redemptions',
                                    style:
                                        Theme.of(context).textTheme.bodyMedium,
                                  ),
                                ],
                              ),
                            ),
                            IconButton(
                              tooltip: 'Copy Code',
                              onPressed: () {
                                Clipboard.setData(
                                  ClipboardData(text: item.code),
                                );
                                ScaffoldMessenger.of(context).showSnackBar(
                                  SnackBar(
                                    content: Text('Copied ${item.code}'),
                                  ),
                                );
                              },
                              icon: const Icon(Icons.copy_rounded),
                            ),
                            Switch(
                              value: item.isActive,
                              onChanged: controller.isBusy
                                  ? null
                                  : (_) => controller.toggleReferralCode(item),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
            ] else
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text(
                    'Referral codes are issued exclusively by BWP Administrators to onboard verified members.',
                  ),
                ),
              ),

            if (user != null) ...[
              const SizedBox(height: 16),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Member Governance & Roles',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      const SizedBox(height: 8),
                      Text(
                        'Your active BWP roles enforced server-side:',
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                      const SizedBox(height: 10),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: user.roles
                            .map(
                              (role) => Chip(
                                avatar: const Icon(
                                  Icons.shield_outlined,
                                  size: 16,
                                ),
                                label: Text(role),
                              ),
                            )
                            .toList(),
                      ),
                    ],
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
