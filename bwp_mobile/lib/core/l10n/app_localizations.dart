import 'package:flutter/material.dart';

/// Supported languages for BWP: English, Marathi (मराठी), and Hindi (हिन्दी).
enum BwpLanguage {
  en('en', 'English', 'EN'),
  mr('mr', 'मराठी', 'MR'),
  hi('hi', 'हिन्दी', 'HI');

  const BwpLanguage(this.code, this.nativeName, this.shortCode);

  final String code;
  final String nativeName;
  final String shortCode;

  Locale get locale => Locale(code);

  static BwpLanguage fromCode(String? code) {
    return BwpLanguage.values.firstWhere(
      (lang) => lang.code == code,
      orElse: () => BwpLanguage.en,
    );
  }
}

/// Complete offline-capable localization provider for English, Marathi, and Hindi.
class AppLocalizations {
  AppLocalizations(this.locale);

  final Locale locale;

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  static const List<Locale> supportedLocales = [
    Locale('en'),
    Locale('mr'),
    Locale('hi'),
  ];

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations) ??
        AppLocalizations(const Locale('en'));
  }

  String get _lang =>
      const {'en', 'mr', 'hi'}.contains(locale.languageCode)
          ? locale.languageCode
          : 'en';

  String t(String key) {
    final map = _localizedValues[key];
    if (map == null) return key;
    return map[_lang] ?? map['en'] ?? key;
  }

  // Convenience getters for core labels
  String get appTitle => t('app_title');
  String get appTagline => t('app_tagline');
  String get navHome => t('nav_home');
  String get navCauses => t('nav_causes');
  String get navDonate => t('nav_donate');
  String get navGive => t('nav_give');
  String get navTransparency => t('nav_transparency');
  String get navProfile => t('nav_profile');
  String get signIn => t('sign_in');
  String get createAccount => t('create_account');
  String get googleSignIn => t('google_sign_in');
  String get verifyOtp => t('verify_otp');
  String get kycVerification => t('kyc_verification');
  String get donateNow => t('donate_now');
  String get oneRupeeDay => t('one_rupee_day');
  String get myGiving => t('my_giving');
  String get digitalReceipt => t('digital_receipt');
  String get recurringMandates => t('recurring_mandates');
  String get referrals => t('referrals');
  String get settings => t('settings');
  String get notifications => t('notifications');
  String get logout => t('logout');

  static const Map<String, Map<String, String>> _localizedValues = {
    'app_title': {
      'en': 'Buddhist Welfare Program',
      'mr': 'बौद्ध कल्याण कार्यक्रम (BWP)',
      'hi': 'बौद्ध कल्याण कार्यक्रम (BWP)',
    },
    'app_tagline': {
      'en': 'Compassion in Action • Transparent Sangha Welfare',
      'mr': 'करुणेची कृती • पारदर्शक संघ कल्याण',
      'hi': 'करुणा की सेवा • पारदर्शी संघ कल्याण',
    },
    'nav_home': {
      'en': 'Home',
      'mr': 'मुख्यपृष्ठ',
      'hi': 'होम',
    },
    'nav_causes': {
      'en': 'Causes',
      'mr': 'उपक्रम',
      'hi': 'अभियान',
    },
    'nav_donate': {
      'en': 'Donate',
      'mr': 'दान',
      'hi': 'दान करें',
    },
    'nav_give': {
      'en': '₹1 Seva',
      'mr': '₹१ सेवा',
      'hi': '₹1 सेवा',
    },
    'nav_transparency': {
      'en': 'Reports',
      'mr': 'पारदर्शकता',
      'hi': 'पारदर्शिता',
    },
    'nav_profile': {
      'en': 'Profile',
      'mr': 'प्रोफाइल',
      'hi': 'प्रोफ़ाइल',
    },
    'sign_in': {
      'en': 'Sign In',
      'mr': 'साइन इन करा',
      'hi': 'साइन इन करें',
    },
    'create_account': {
      'en': 'Register with Referral Code',
      'mr': 'रेफरल कोडसह नोंदणी करा',
      'hi': 'रेफरल कोड से पंजीकरण करें',
    },
    'google_sign_in': {
      'en': 'Continue with Google',
      'mr': 'Google सह साइन इन करा',
      'hi': 'Google से साइन इन करें',
    },
    'verify_otp': {
      'en': 'Verify OTP',
      'mr': 'OTP पडताळा',
      'hi': 'OTP सत्यापित करें',
    },
    'kyc_verification': {
      'en': 'KYC Verification',
      'mr': 'KYC पडताळणी',
      'hi': 'KYC सत्यापन',
    },
    'donate_now': {
      'en': 'Donate Now',
      'mr': 'आता दान करा',
      'hi': 'अभी दान करें',
    },
    'one_rupee_day': {
      'en': '₹1 / Day Seva',
      'mr': '₹१ / दिवस सेवा',
      'hi': '₹1 / दिन सेवा',
    },
    'my_giving': {
      'en': 'My Giving',
      'mr': 'माझे योगदान',
      'hi': 'मेरा योगदान',
    },
    'digital_receipt': {
      'en': 'Digital Receipt & Certificate',
      'mr': 'डिजिटल पावती व प्रमाणपत्र',
      'hi': 'डिजिटल रसीद और प्रमाणपत्र',
    },
    'recurring_mandates': {
      'en': 'Recurring Donations',
      'mr': 'नियमित दान (मँडेट्स)',
      'hi': 'नियमित दान (मैंडेट)',
    },
    'referrals': {
      'en': 'Referrals & Members',
      'mr': 'रेफरल व सदस्य',
      'hi': 'रेफरल और सदस्य',
    },
    'settings': {
      'en': 'Settings',
      'mr': 'सेटिंग्ज',
      'hi': 'सेटिंग्स',
    },
    'notifications': {
      'en': 'Notifications',
      'mr': 'सूचना',
      'hi': 'सूचनाएं',
    },
    'logout': {
      'en': 'Sign Out',
      'mr': 'लॉग आउट',
      'hi': 'साइन आउट',
    },
    'collected_funds': {
      'en': 'Collected',
      'mr': 'संकलित निधी',
      'hi': 'एकत्रित धनराशि',
    },
    'utilized_funds': {
      'en': 'Utilized',
      'mr': 'वापरलेला निधी',
      'hi': 'उपयोग की गई राशि',
    },
    'remaining_funds': {
      'en': 'Remaining',
      'mr': 'उर्वरित निधी',
      'hi': 'शेष धनराशि',
    },
    'kyc_required_banner': {
      'en': 'Complete KYC approval to unlock verified donations & mandates.',
      'mr': 'पडताळलेले दान आणि नियमित सेवा सुरू करण्यासाठी KYC पूर्ण करा.',
      'hi': 'सत्यापित दान और नियमित सेवा शुरू करने के लिए KYC पूर्ण करें।',
    },
    'kyc_approved_badge': {
      'en': 'KYC Verified Donor',
      'mr': 'KYC प्रमाणित दाता',
      'hi': 'KYC सत्यापित दाता',
    },
    'multi_cause_split': {
      'en': 'Multi-Cause Allocation',
      'mr': 'बहु-उपक्रम निधी वाटप',
      'hi': 'बहु-अभियान आवंटन',
    },
    'server_verified_only': {
      'en': 'Verified only by server-side gateway webhook & immutable ledger.',
      'mr': 'फक्त सर्व्हर-साइड गेटवे व अपरिवर्तनीय लेजरद्वारेच पडताळलेले.',
      'hi': 'केवल सर्वर-साइड गेटवे और अपरिवर्तनीय लेजर द्वारा सत्यापित।',
    },
    'offline_notice': {
      'en': 'Offline or backend unreachable. Check connection and retry.',
      'mr': 'ऑफलाइन किंवा सर्व्हर उपलब्ध नाही. कनेक्शन तपासून पुन्हा प्रयत्न करा.',
      'hi': 'ऑफ़लाइन या सर्वर उपलब्ध नहीं है। कनेक्शन जांचें और पुनः प्रयास करें।',
    },
    'theme_mode': {
      'en': 'Appearance',
      'mr': 'दिसणे (थीम)',
      'hi': 'थीम मोड',
    },
    'language_label': {
      'en': 'Language',
      'mr': 'भाषा',
      'hi': 'भाषा',
    },
  };
}

class _AppLocalizationsDelegate extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  bool isSupported(Locale locale) =>
      const {'en', 'mr', 'hi'}.contains(locale.languageCode);

  @override
  Future<AppLocalizations> load(Locale locale) async => AppLocalizations(locale);

  @override
  bool shouldReload(covariant LocalizationsDelegate<AppLocalizations> old) =>
      false;
}
