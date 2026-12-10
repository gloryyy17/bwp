import 'package:flutter/material.dart';

import '../../core/l10n/app_localizations.dart';
import '../../core/storage/secure_token_storage.dart';
import '../../core/theme/app_theme.dart';
import '../auth/auth_controller.dart';
import '../auth/auth_screen.dart';
import '../auth/kyc_screen.dart';
import '../causes/cause_detail_screen.dart';
import '../daily_giving/daily_giving_controller.dart';
import '../daily_giving/daily_giving_screen.dart';
import '../donate/donation_controller.dart';
import '../my_giving/my_giving_controller.dart';
import '../transparency/transparency_controller.dart';
import '../transparency/transparency_screen.dart';
import 'shell_controller.dart';
import 'tabs/causes_tab.dart';
import 'tabs/donate_tab.dart';
import 'tabs/home_tab.dart';
import 'tabs/my_giving_tab.dart';
import 'tabs/profile_tab.dart';

/// Root 5-tab bottom navigation shell: Home, Causes, Donate, My Giving, Profile.
class BwpShellPage extends StatefulWidget {
  const BwpShellPage({
    super.key,
    required this.controller,
    required this.authController,
    required this.donationController,
    required this.myGivingController,
    required this.transparencyController,
    required this.dailyGivingController,
    required this.localeController,
    required this.tokenStorage,
  });

  final BwpShellController controller;
  final AuthController authController;
  final DonationController donationController;
  final MyGivingController myGivingController;
  final TransparencyController transparencyController;
  final DailyGivingController dailyGivingController;
  final LocaleController localeController;
  final TokenStorage tokenStorage;

  @override
  State<BwpShellPage> createState() => _BwpShellPageState();
}

class _BwpShellPageState extends State<BwpShellPage> {
  bool _lastAuthenticated = false;

  @override
  void initState() {
    super.initState();
    widget.authController.addListener(_handleAuthChanged);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      widget.controller.loadInitialData();
      widget.authController.restoreSession();
    });
  }

  @override
  void dispose() {
    widget.authController.removeListener(_handleAuthChanged);
    super.dispose();
  }

  void _handleAuthChanged() {
    final isAuth = widget.authController.isAuthenticated;
    if (isAuth != _lastAuthenticated) {
      _lastAuthenticated = isAuth;
      widget.myGivingController.loadHistory(isAuthenticated: isAuth);
    }
  }

  void _pushPage(Widget page) {
    Navigator.of(context).push(
      MaterialPageRoute<void>(builder: (_) => page),
    );
  }

  Future<void> _onLanguageSelected(BwpLanguage language) async {
    widget.localeController.setLanguage(language);
    await widget.tokenStorage.saveLanguageCode(language.locale.languageCode);
  }

  void _openDailyGiving() {
    _pushPage(
      DailyGivingScreen(
        controller: widget.dailyGivingController,
        authController: widget.authController,
        onOpenAuth: () => _pushPage(
          AuthScreen(controller: widget.authController),
        ),
      ),
    );
  }

  void _openTransparency() {
    _pushPage(
      TransparencyScreen(controller: widget.transparencyController),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);

    return ListenableBuilder(
      listenable: widget.controller,
      builder: (context, _) {
        final currentIndex = widget.controller.currentTabIndex;
        return Scaffold(
          appBar: AppBar(
            titleSpacing: 16,
            title: Row(
              children: [
                Container(
                  width: 34,
                  height: 34,
                  decoration: BoxDecoration(
                    color: BwpColors.saffronSoft,
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: const Icon(
                    Icons.temple_buddhist_rounded,
                    color: BwpColors.saffronDark,
                    size: 20,
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    l10n.programFullName,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ],
            ),
            actions: [
              PopupMenuButton<BwpLanguage>(
                tooltip: l10n.languageLabel,
                icon: const Icon(Icons.translate_rounded),
                onSelected: _onLanguageSelected,
                itemBuilder: (context) {
                  return BwpLanguage.values.map((language) {
                    return PopupMenuItem<BwpLanguage>(
                      value: language,
                      child: Row(
                        children: [
                          if (widget.localeController.language == language)
                            const Icon(
                              Icons.check_rounded,
                              size: 18,
                              color: BwpColors.saffronDark,
                            )
                          else
                            const SizedBox(width: 18),
                          const SizedBox(width: 8),
                          Text(language.nativeName),
                        ],
                      ),
                    );
                  }).toList();
                },
              ),
            ],
          ),
          body: IndexedStack(
            index: currentIndex,
            children: [
              HomeTab(
                controller: widget.controller,
                onOpenDailyGiving: _openDailyGiving,
                onOpenCauseDetail: (cause) => _pushPage(
                  CauseDetailScreen(
                    initialCause: cause,
                    apiClient: widget.controller.apiClient,
                    onDonate: widget.controller.startDonationForCause,
                  ),
                ),
              ),
              CausesTab(
                controller: widget.controller,
                onOpenCauseDetail: (cause) => _pushPage(
                  CauseDetailScreen(
                    initialCause: cause,
                    apiClient: widget.controller.apiClient,
                    onDonate: widget.controller.startDonationForCause,
                  ),
                ),
              ),
              DonateTab(
                controller: widget.controller,
                donationController: widget.donationController,
                onOpenKyc: () => _pushPage(
                  KycScreen(controller: widget.authController),
                ),
                onDonationVerified: () => widget.myGivingController.loadHistory(
                  isAuthenticated: widget.authController.isAuthenticated,
                ),
              ),
              MyGivingTab(
                authController: widget.authController,
                myGivingController: widget.myGivingController,
                onOpenTransparency: _openTransparency,
                onOpenAuth: () => _pushPage(
                  AuthScreen(controller: widget.authController),
                ),
              ),
              ProfileTab(
                controller: widget.controller,
                authController: widget.authController,
                localeController: widget.localeController,
                onLanguageSelected: _onLanguageSelected,
                onOpenAuth: () => _pushPage(
                  AuthScreen(controller: widget.authController),
                ),
                onOpenKyc: () => _pushPage(
                  KycScreen(controller: widget.authController),
                ),
                onOpenTransparency: _openTransparency,
                onOpenDailyGiving: _openDailyGiving,
              ),
            ],
          ),
          bottomNavigationBar: NavigationBar(
            selectedIndex: currentIndex,
            onDestinationSelected: widget.controller.selectTab,
            destinations: [
              NavigationDestination(
                icon: const Icon(Icons.home_outlined),
                selectedIcon: const Icon(Icons.home_rounded),
                label: l10n.navHome,
              ),
              NavigationDestination(
                icon: const Icon(Icons.category_outlined),
                selectedIcon: const Icon(Icons.category_rounded),
                label: l10n.navCauses,
              ),
              NavigationDestination(
                icon: const Icon(Icons.volunteer_activism_outlined),
                selectedIcon: const Icon(Icons.volunteer_activism_rounded),
                label: l10n.navDonate,
              ),
              NavigationDestination(
                icon: const Icon(Icons.history_outlined),
                selectedIcon: const Icon(Icons.history_rounded),
                label: l10n.navMyGiving,
              ),
              NavigationDestination(
                icon: const Icon(Icons.person_outline_rounded),
                selectedIcon: const Icon(Icons.person_rounded),
                label: l10n.navProfile,
              ),
            ],
          ),
        );
      },
    );
  }
}
