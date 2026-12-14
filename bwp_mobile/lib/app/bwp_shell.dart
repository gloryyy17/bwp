import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/l10n/app_localizations.dart';
import '../core/state/bwp_app_controller.dart';
import '../core/widgets/bwp_logo.dart';
import '../core/widgets/bwp_widgets.dart';
import '../features/auth/auth_screen.dart';
import '../features/causes/causes_screen.dart';
import '../features/home/home_dashboard_screen.dart';
import '../features/profile/profile_screen.dart';
import '../features/seva/one_rupee_seva_screen.dart';
import '../features/transparency/transparency_screen.dart';

class BwpRootGate extends StatelessWidget {
  const BwpRootGate({super.key});

  @override
  Widget build(BuildContext context) {
    final controller = context.watch<BwpAppController>();

    if (controller.isInitializing) {
      return Scaffold(
        body: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const BwpLogo(size: 76),
              const SizedBox(height: 18),
              Text(
                AppLocalizations.of(context).appTitle,
                style: Theme.of(context).textTheme.titleLarge,
              ),
              const SizedBox(height: 14),
              const CircularProgressIndicator(),
            ],
          ),
        ),
      );
    }

    final content = controller.isAuthenticated
        ? const BwpMainShell()
        : const AuthScreen();

    if (controller.isDevMockActive) {
      return Column(
        children: [
          const SafeArea(bottom: false, child: BwpDevModeBanner()),
          Expanded(child: content),
        ],
      );
    }
    return content;
  }
}

class BwpMainShell extends StatefulWidget {
  const BwpMainShell({super.key});

  @override
  State<BwpMainShell> createState() => _BwpMainShellState();
}

class _BwpMainShellState extends State<BwpMainShell> {
  int _tabIndex = 0;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final pages = [
      HomeDashboardScreen(
        onNavigateTab: (index) => setState(() => _tabIndex = index),
      ),
      const CausesScreen(),
      const OneRupeeSevaScreen(),
      const TransparencyScreen(),
      const ProfileScreen(),
    ];

    return Scaffold(
      body: IndexedStack(
        index: _tabIndex,
        children: pages,
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tabIndex,
        onDestinationSelected: (idx) => setState(() => _tabIndex = idx),
        destinations: [
          NavigationDestination(
            icon: const Icon(Icons.home_outlined),
            selectedIcon: const Icon(Icons.home_rounded),
            label: l10n.navHome,
          ),
          NavigationDestination(
            icon: const Icon(Icons.volunteer_activism_outlined),
            selectedIcon: const Icon(Icons.volunteer_activism_rounded),
            label: l10n.navCauses,
          ),
          NavigationDestination(
            icon: const Icon(Icons.spa_outlined),
            selectedIcon: const Icon(Icons.spa_rounded),
            label: l10n.navGive,
          ),
          NavigationDestination(
            icon: const Icon(Icons.insights_outlined),
            selectedIcon: const Icon(Icons.insights_rounded),
            label: l10n.navTransparency,
          ),
          NavigationDestination(
            icon: const Icon(Icons.person_outline_rounded),
            selectedIcon: const Icon(Icons.person_rounded),
            label: l10n.navProfile,
          ),
        ],
      ),
    );
  }
}
