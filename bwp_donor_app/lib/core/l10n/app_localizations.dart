import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

/// Supported languages for the BWP Donor Application: English, Marathi, Hindi.
enum BwpLanguage {
  en(Locale('en'), 'English', 'EN'),
  mr(Locale('mr'), 'मराठी', 'मराठी'),
  hi(Locale('hi'), 'हिन्दी', 'हिन्दी');

  const BwpLanguage(this.locale, this.nativeName, this.shortLabel);

  final Locale locale;
  final String nativeName;
  final String shortLabel;

  static BwpLanguage fromCode(String? code) {
    return BwpLanguage.values.firstWhere(
      (lang) => lang.locale.languageCode == code,
      orElse: () => BwpLanguage.en,
    );
  }
}

/// Manages active application locale without requiring app restart.
class LocaleController extends ChangeNotifier {
  LocaleController([BwpLanguage initial = BwpLanguage.en])
      : _language = initial;

  BwpLanguage _language;

  BwpLanguage get language => _language;
  Locale get locale => _language.locale;

  void setLanguage(BwpLanguage language) {
    if (_language == language) return;
    _language = language;
    notifyListeners();
  }
}

/// Localization lookup supporting English (`en`), Marathi (`mr`), and Hindi (`hi`).
class AppLocalizations {
  const AppLocalizations(this.locale);

  final Locale locale;

  static const supportedLocales = <Locale>[
    Locale('en'),
    Locale('mr'),
    Locale('hi'),
  ];

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  static AppLocalizations of(BuildContext context) {
    final instance = Localizations.of<AppLocalizations>(
      context,
      AppLocalizations,
    );
    assert(instance != null, 'AppLocalizations not found in widget tree.');
    return instance!;
  }

  String get _langCode => locale.languageCode;

  String _t(String key) {
    final map = _localizedValues[_langCode] ?? _localizedValues['en']!;
    return map[key] ?? _localizedValues['en']![key] ?? key;
  }

  String get appTitle => _t('appTitle');
  String get programFullName => _t('programFullName');

  // Bottom Navigation
  String get navHome => _t('navHome');
  String get navCauses => _t('navCauses');
  String get navDonate => _t('navDonate');
  String get navMyGiving => _t('navMyGiving');
  String get navProfile => _t('navProfile');

  // Common Status / Contract Notices
  String get mockModeBadge => _t('mockModeBadge');
  String get mockModeDisclaimer => _t('mockModeDisclaimer');
  String get retry => _t('retry');
  String get refresh => _t('refresh');
  String get comingNextStep => _t('comingNextStep');
  String get loading => _t('loading');
  String get backendConnected => _t('backendConnected');
  String get backendOffline => _t('backendOffline');
  String get serverStatus => _t('serverStatus');

  // Home Shell
  String get homeGreeting => _t('homeGreeting');
  String get homeSubtitle => _t('homeSubtitle');
  String get dailyRupeeBannerTitle => _t('dailyRupeeBannerTitle');
  String get dailyRupeeBannerSubtitle => _t('dailyRupeeBannerSubtitle');
  String get joinDailyRupee => _t('joinDailyRupee');
  String get welfareCategories => _t('welfareCategories');
  String get featuredCauses => _t('featuredCauses');
  String get viewAll => _t('viewAll');
  String get categoryHealthcare => _t('categoryHealthcare');
  String get categoryEducation => _t('categoryEducation');
  String get categoryFoodRelief => _t('categoryFoodRelief');
  String get categoryMonasticAid => _t('categoryMonasticAid');
  String get minContribution => _t('minContribution');

  // Causes Shell
  String get causesTitle => _t('causesTitle');
  String get causesSubtitle => _t('causesSubtitle');
  String get noCausesAvailable => _t('noCausesAvailable');
  String get donateToCause => _t('donateToCause');

  // Donate Shell
  String get donateTitle => _t('donateTitle');
  String get donateSubtitle => _t('donateSubtitle');
  String get verifyKycFirst => _t('verifyKycFirst');
  String get kycStatusLabel => _t('kycStatusLabel');
  String get nonTransactionalNotice => _t('nonTransactionalNotice');
  String get previewDonation => _t('previewDonation');
  String get selectedCause => _t('selectedCause');
  String get amountInRupees => _t('amountInRupees');

  // My Giving Shell
  String get myGivingTitle => _t('myGivingTitle');
  String get myGivingSubtitle => _t('myGivingSubtitle');
  String get transparencyShortcut => _t('transparencyShortcut');
  String get transparencySubtitle => _t('transparencySubtitle');
  String get myGivingRequiresAuth => _t('myGivingRequiresAuth');

  // Profile Shell
  String get profileTitle => _t('profileTitle');
  String get languageLabel => _t('languageLabel');
  String get accountAndKyc => _t('accountAndKyc');
  String get signInRegister => _t('signInRegister');
  String get transparencyReports => _t('transparencyReports');
  String get aboutBwp => _t('aboutBwp');

  // Auth, OTP, Referral & KYC (M8)
  String get loginTab => _t('loginTab');
  String get registerTab => _t('registerTab');
  String get fullNameLabel => _t('fullNameLabel');
  String get emailLabel => _t('emailLabel');
  String get phoneOptionalLabel => _t('phoneOptionalLabel');
  String get passwordLabel => _t('passwordLabel');
  String get referralCodeLabel => _t('referralCodeLabel');
  String get signInAction => _t('signInAction');
  String get createAccountAction => _t('createAccountAction');
  String get signOutAction => _t('signOutAction');
  String get otpTitle => _t('otpTitle');
  String get otpSubtitle => _t('otpSubtitle');
  String get otpCodeLabel => _t('otpCodeLabel');
  String get verifyOtpAction => _t('verifyOtpAction');
  String get resendOtpAction => _t('resendOtpAction');
  String get referralTitle => _t('referralTitle');
  String get referralSubtitle => _t('referralSubtitle');
  String get applyReferralAction => _t('applyReferralAction');
  String get kycVerificationTitle => _t('kycVerificationTitle');
  String get kycDocumentTypeLabel => _t('kycDocumentTypeLabel');
  String get kycDocumentRefLabel => _t('kycDocumentRefLabel');
  String get submitKycAction => _t('submitKycAction');
  String get kycHistoryTitle => _t('kycHistoryTitle');

  // Causes & Campaign Details
  String get searchCausesHint => _t('searchCausesHint');
  String get activeOnlyFilter => _t('activeOnlyFilter');
  String get campaignProgressLabel => _t('campaignProgressLabel');
  String get awaitingServerTotals => _t('awaitingServerTotals');
  String get raisedLabel => _t('raisedLabel');
  String get goalLabel => _t('goalLabel');
  String get viewDetailsAction => _t('viewDetailsAction');
  String get utilizationReportsTitle => _t('utilizationReportsTitle');
  String get noUtilizationReports => _t('noUtilizationReports');
  String get evidenceRefLabel => _t('evidenceRefLabel');

  // Secure Donate, UPI & Receipts
  String get proceedToUpiAction => _t('proceedToUpiAction');
  String get verifyPaymentAction => _t('verifyPaymentAction');
  String get openUpiAppAction => _t('openUpiAppAction');
  String get receiptTitle => _t('receiptTitle');
  String get verifiedReceiptBadge => _t('verifiedReceiptBadge');
  String get paymentPendingTitle => _t('paymentPendingTitle');
  String get paymentPendingSubtitle => _t('paymentPendingSubtitle');
  String get totalDonatedLabel => _t('totalDonatedLabel');
  String get verifiedCountLabel => _t('verifiedCountLabel');
  String get monthlyGivingTitle => _t('monthlyGivingTitle');
  String get donationHistoryTitle => _t('donationHistoryTitle');
  String get noDonationsYet => _t('noDonationsYet');

  // Public Transparency & About BWP (M6)
  String get fundsCollectedLabel => _t('fundsCollectedLabel');
  String get fundsUtilizedLabel => _t('fundsUtilizedLabel');
  String get fundsRemainingLabel => _t('fundsRemainingLabel');
  String get publishedReportsTab => _t('publishedReportsTab');
  String get aboutBwpMissionTitle => _t('aboutBwpMissionTitle');
  String get aboutBwpMissionBody => _t('aboutBwpMissionBody');
  String get immutableLedgerTitle => _t('immutableLedgerTitle');
  String get immutableLedgerBody => _t('immutableLedgerBody');

  // ₹1 a Day Micro-Giving (M9)
  String get collectiveMembersLabel => _t('collectiveMembersLabel');
  String get dailyPoolLabel => _t('dailyPoolLabel');
  String get setupMandateTitle => _t('setupMandateTitle');
  String get mandateFrequencyLabel => _t('mandateFrequencyLabel');
  String get activateDailyGivingAction => _t('activateDailyGivingAction');
  String get myMandatesTitle => _t('myMandatesTitle');
  String get pauseAction => _t('pauseAction');
  String get resumeAction => _t('resumeAction');
  String get cancelAction => _t('cancelAction');

  static const Map<String, Map<String, String>> _localizedValues = {
    'en': {
      'appTitle': 'BWP Donor',
      'programFullName': 'Buddhist Welfare Program',
      'navHome': 'Home',
      'navCauses': 'Causes',
      'navDonate': 'Donate',
      'navMyGiving': 'My Giving',
      'navProfile': 'Profile',
      'mockModeBadge': 'CONTRACT MOCK MODE',
      'mockModeDisclaimer':
          'Connected to non-transactional MOCK_MODE contract endpoints. No real payment or ledger write occurs.',
      'retry': 'Retry',
      'refresh': 'Refresh',
      'comingNextStep': 'Full workflow implemented in the next milestone.',
      'loading': 'Loading...',
      'backendConnected': 'API Connected',
      'backendOffline': 'API Unreachable',
      'serverStatus': 'Backend Status',
      'homeGreeting': 'Compassion in Action',
      'homeSubtitle':
          'Support verified Buddhist Welfare Program causes with transparent ledger tracking.',
      'dailyRupeeBannerTitle': '₹1 a Day Collective',
      'dailyRupeeBannerSubtitle':
          'Small daily generosity builds sustainable monastic care, education, and community relief.',
      'joinDailyRupee': 'Explore ₹1/Day',
      'welfareCategories': 'Welfare Categories',
      'featuredCauses': 'Verified Causes',
      'viewAll': 'View All',
      'categoryHealthcare': 'Healthcare',
      'categoryEducation': 'Education',
      'categoryFoodRelief': 'Food Relief',
      'categoryMonasticAid': 'Monastic Aid',
      'minContribution': 'Minimum allocation',
      'causesTitle': 'Welfare Causes',
      'causesSubtitle': 'Browse verified BWP programs eligible for donations.',
      'noCausesAvailable': 'No causes loaded from the server yet.',
      'donateToCause': 'Support Cause',
      'donateTitle': 'Make a Donation',
      'donateSubtitle': 'KYC-verified, cause-allocated UPI & gateway donations.',
      'verifyKycFirst': 'KYC status is checked from the backend before payment.',
      'kycStatusLabel': 'KYC Status',
      'nonTransactionalNotice':
          'Preview validates amount in integer paise only. It never creates a verified payment.',
      'previewDonation': 'Validate Preview',
      'selectedCause': 'Selected Cause',
      'amountInRupees': 'Amount (INR)',
      'myGivingTitle': 'My Giving',
      'myGivingSubtitle': 'Verified donation receipts, monthly trends & mandates.',
      'transparencyShortcut': 'Public Transparency Ledger',
      'transparencySubtitle':
          'View collected, utilized, and remaining funds plus verified reports.',
      'myGivingRequiresAuth':
          'Sign in to view your server-verified donation history and receipts.',
      'profileTitle': 'Donor Profile',
      'languageLabel': 'App Language',
      'accountAndKyc': 'Account, Referral & KYC',
      'signInRegister': 'Sign In / Register',
      'transparencyReports': 'Transparency & Utilization Reports',
      'aboutBwp': 'About Buddhist Welfare Program',
      'loginTab': 'Sign In',
      'registerTab': 'Register',
      'fullNameLabel': 'Full Name',
      'emailLabel': 'Email Address',
      'phoneOptionalLabel': 'Mobile Number (optional)',
      'passwordLabel': 'Password',
      'referralCodeLabel': 'Referral Code (optional)',
      'signInAction': 'Sign In',
      'createAccountAction': 'Create Donor Account',
      'signOutAction': 'Sign Out',
      'otpTitle': 'OTP Verification',
      'otpSubtitle': 'Enter the 6-digit verification code sent to',
      'otpCodeLabel': '6-Digit OTP Code',
      'verifyOtpAction': 'Verify OTP',
      'resendOtpAction': 'Resend OTP',
      'referralTitle': 'Referral Program',
      'referralSubtitle':
          'Redeem a community referral code (self-referral is blocked by policy).',
      'applyReferralAction': 'Redeem Code',
      'kycVerificationTitle': 'Donor KYC Verification',
      'kycDocumentTypeLabel': 'Document Type',
      'kycDocumentRefLabel': 'Document Number / Masked Reference',
      'submitKycAction': 'Submit for KYC Review',
      'kycHistoryTitle': 'KYC Submission History',
      'searchCausesHint': 'Search causes by title or category',
      'activeOnlyFilter': 'Active Only',
      'campaignProgressLabel': 'Donation Progress',
      'awaitingServerTotals':
          'Ledger totals shown once live campaign aggregation is active.',
      'raisedLabel': 'Raised',
      'goalLabel': 'Target',
      'viewDetailsAction': 'View Details',
      'utilizationReportsTitle': 'Verified Fund Utilization Reports',
      'noUtilizationReports':
          'No published utilization reports available for this cause yet.',
      'evidenceRefLabel': 'Evidence Ref',
      'proceedToUpiAction': 'Proceed with UPI / Gateway',
      'verifyPaymentAction': 'Verify Payment Status',
      'openUpiAppAction': 'Launch UPI App',
      'receiptTitle': 'Official Donation Receipt',
      'verifiedReceiptBadge': 'SERVER VERIFIED',
      'paymentPendingTitle': 'Awaiting Server Verification',
      'paymentPendingSubtitle':
          'Complete UPI payment in your app, then verify with the BWP backend before a receipt is issued.',
      'totalDonatedLabel': 'Verified Total Donated',
      'verifiedCountLabel': 'Verified Donations',
      'monthlyGivingTitle': 'Monthly Giving (INR)',
      'donationHistoryTitle': 'Donation History',
      'noDonationsYet':
          'No verified donations recorded on your account yet.',
      'fundsCollectedLabel': 'Collected',
      'fundsUtilizedLabel': 'Utilized',
      'fundsRemainingLabel': 'Remaining',
      'publishedReportsTab': 'Utilization Reports',
      'aboutBwpMissionTitle': 'About Buddhist Welfare Program (BWP)',
      'aboutBwpMissionBody':
          'BWP is a transparent, referral-based and KYC-reviewed charitable platform connecting donors with verified monastic healthcare, education, food relief, and community welfare programs.',
      'immutableLedgerTitle': 'Append-Only Financial Integrity',
      'immutableLedgerBody':
          'All verified donations and adjustments are recorded in integer paise on an immutable append-only ledger, with utilization evidence published for public verification.',
      'collectiveMembersLabel': 'Collective Members',
      'dailyPoolLabel': 'Daily Collective Pool',
      'setupMandateTitle': 'Set Up ₹1 a Day Mandate',
      'mandateFrequencyLabel': 'Billing Frequency',
      'activateDailyGivingAction': 'Activate Recurring Contribution',
      'myMandatesTitle': 'My Recurring Mandates',
      'pauseAction': 'Pause',
      'resumeAction': 'Resume',
      'cancelAction': 'Cancel',
    },
    'mr': {
      'appTitle': 'BWP दानकर्ता',
      'programFullName': 'बौद्ध कल्याण कार्यक्रम (BWP)',
      'navHome': 'मुख्यपृष्ठ',
      'navCauses': 'उपक्रम',
      'navDonate': 'दान करा',
      'navMyGiving': 'माझे दान',
      'navProfile': 'प्रोफाइल',
      'mockModeBadge': 'कॉन्ट्रॅक्ट मॉक मोड',
      'mockModeDisclaimer':
          'नॉन-ट्रान्झॅक्शनल MOCK_MODE एंडपॉईंटशी जोडलेले आहे. प्रत्यक्ष पेमेंट किंवा लेजर नोंद होत नाही.',
      'retry': 'पुन्हा प्रयत्न करा',
      'refresh': 'रिफ्रेश करा',
      'comingNextStep': 'पूर्ण कार्यप्रवाह पुढील टप्प्यात कार्यान्वित केला जाईल.',
      'loading': 'लोड होत आहे...',
      'backendConnected': 'API जोडलेले आहे',
      'backendOffline': 'API उपलब्ध नाही',
      'serverStatus': 'बॅकएंड स्थिती',
      'homeGreeting': 'करुणेची कृतीशील साथ',
      'homeSubtitle':
          'पारदर्शक लेजर नोंदीसह बौद्ध कल्याण कार्यक्रमाच्या प्रमाणित उपक्रमांना सहाय्य करा.',
      'dailyRupeeBannerTitle': 'रोज ₹१ सामूहिक उपक्रम',
      'dailyRupeeBannerSubtitle':
          'दररोजचे छोटे योगदान भिक्खू सेवा, शिक्षण आणि समाजकल्याणाला बळ देते.',
      'joinDailyRupee': 'रोज ₹१ उपक्रम पहा',
      'welfareCategories': 'कल्याण विभाग',
      'featuredCauses': 'प्रमाणित उपक्रम',
      'viewAll': 'सर्व पहा',
      'categoryHealthcare': 'आरोग्यसेवा',
      'categoryEducation': 'शिक्षण',
      'categoryFoodRelief': 'अन्नदान मदत',
      'categoryMonasticAid': 'विहार व भिक्खू सेवा',
      'minContribution': 'किमान योगदान',
      'causesTitle': 'कल्याणकारी उपक्रम',
      'causesSubtitle': 'दानासाठी पात्र असलेले प्रमाणित BWP उपक्रम पहा.',
      'noCausesAvailable': 'सर्व्हरवरून अद्याप उपक्रम लोड झालेले नाहीत.',
      'donateToCause': 'सहकार्य करा',
      'donateTitle': 'दान करा',
      'donateSubtitle': 'KYC-प्रमाणित, उपक्रम-निहाय UPI आणि पेमेंट प्रणाली.',
      'verifyKycFirst': 'पेमेंटपूर्वी सर्व्हरवरून KYC स्थिती तपासली जाते.',
      'kycStatusLabel': 'KYC स्थिती',
      'nonTransactionalNotice':
          'प्रिव्ह्यू केवळ पैशांमधील रक्कम तपासतो; कोणतेही खरे पेमेंट नोंदवले जात नाही.',
      'previewDonation': 'प्रिव्ह्यू तपासा',
      'selectedCause': 'निवडलेला उपक्रम',
      'amountInRupees': 'रक्कम (₹)',
      'myGivingTitle': 'माझे दान',
      'myGivingSubtitle': 'प्रमाणित दान पावत्या, मासिक आलेख व नियमित दान.',
      'transparencyShortcut': 'सार्वजनिक पारदर्शकता खातेवही',
      'transparencySubtitle':
          'एकूण जमा, खर्च झालेला आणि शिल्लक निधी व प्रमाणित अहवाल पहा.',
      'myGivingRequiresAuth':
          'तुमचा प्रमाणित दान इतिहास आणि पावत्या पाहण्यासाठी साइन इन करा.',
      'profileTitle': 'दानकर्ता प्रोफाइल',
      'languageLabel': 'अॅपची भाषा',
      'accountAndKyc': 'खाते, रेफरल आणि KYC',
      'signInRegister': 'साइन इन / नोंदणी',
      'transparencyReports': 'पारदर्शकता व निधी वापर अहवाल',
      'aboutBwp': 'बौद्ध कल्याण कार्यक्रमाविषयी',
      'loginTab': 'साइन इन',
      'registerTab': 'नोंदणी',
      'fullNameLabel': 'पूर्ण नाव',
      'emailLabel': 'ईमेल पत्ता',
      'phoneOptionalLabel': 'मोबाईल क्रमांक (ऐच्छिक)',
      'passwordLabel': 'पासवर्ड',
      'referralCodeLabel': 'रेफरल कोड (ऐच्छिक)',
      'signInAction': 'साइन इन करा',
      'createAccountAction': 'दानकर्ता खाते तयार करा',
      'signOutAction': 'साइन आउट',
      'otpTitle': 'OTP पडताळणी',
      'otpSubtitle': 'येथे पाठवलेला ६-अंकी पडताळणी कोड प्रविष्ट करा:',
      'otpCodeLabel': '६-अंकी OTP कोड',
      'verifyOtpAction': 'OTP तपासा',
      'resendOtpAction': 'OTP पुन्हा पाठवा',
      'referralTitle': 'रेफरल कार्यक्रम',
      'referralSubtitle':
          'समुदाय रेफरल कोड वापरा (स्वतःचा कोड वापरण्यास परवानगी नाही).',
      'applyReferralAction': 'कोड लागू करा',
      'kycVerificationTitle': 'दानकर्ता KYC पडताळणी',
      'kycDocumentTypeLabel': 'कागदपत्राचा प्रकार',
      'kycDocumentRefLabel': 'कागदपत्र क्रमांक / संदर्भ',
      'submitKycAction': 'KYC तपासणीसाठी पाठवा',
      'kycHistoryTitle': 'KYC अर्जांचा इतिहास',
      'searchCausesHint': 'शीर्षक किंवा विभागानुसार उपक्रम शोधा',
      'activeOnlyFilter': 'फक्त सक्रिय',
      'campaignProgressLabel': 'निधी संकलन प्रगती',
      'awaitingServerTotals':
          'थेट सर्व्हर लेजर उपलब्ध झाल्यावर निधीची आकडेवारी दिसेल.',
      'raisedLabel': 'संकलित',
      'goalLabel': 'उद्दिष्ट',
      'viewDetailsAction': 'तपशील पहा',
      'utilizationReportsTitle': 'प्रमाणित निधी वापर अहवाल',
      'noUtilizationReports':
          'या उपक्रमासाठी अद्याप निधी वापर अहवाल प्रसिद्ध केलेले नाहीत.',
      'evidenceRefLabel': 'पुरावा संदर्भ',
      'proceedToUpiAction': 'UPI / पेमेंटकडे पुढे जा',
      'verifyPaymentAction': 'पेमेंट स्थिती तपासा',
      'openUpiAppAction': 'UPI अॅप उघडा',
      'receiptTitle': 'अधिकृत दान पावती',
      'verifiedReceiptBadge': 'सर्व्हर प्रमाणित',
      'paymentPendingTitle': 'सर्व्हर पडताळणी प्रलंबित',
      'paymentPendingSubtitle':
          'तुमच्या UPI अॅपमध्ये पेमेंट पूर्ण करा आणि पावती मिळवण्यापूर्वी BWP सर्व्हरवर पडताळणी करा.',
      'totalDonatedLabel': 'एकूण प्रमाणित दान',
      'verifiedCountLabel': 'प्रमाणित दाने',
      'monthlyGivingTitle': 'मासिक दान (₹)',
      'donationHistoryTitle': 'दानाचा इतिहास',
      'noDonationsYet':
          'तुमच्या खात्यावर अद्याप कोणतेही प्रमाणित दान नोंदवलेले नाही.',
      'fundsCollectedLabel': 'एकूण संकलित',
      'fundsUtilizedLabel': 'वापरलेला निधी',
      'fundsRemainingLabel': 'शिल्लक निधी',
      'publishedReportsTab': 'निधी वापर अहवाल',
      'aboutBwpMissionTitle': 'बौद्ध कल्याण कार्यक्रमाविषयी (BWP)',
      'aboutBwpMissionBody':
          'BWP हा पारदर्शक, रेफरल-आधारित आणि KYC-प्रमाणित धर्मादाय मंच आहे, जो आरोग्यसेवा, शिक्षण, अन्नदान आणि विहार सेवा उपक्रमांशी दानकर्त्यांना जोडतो.',
      'immutableLedgerTitle': 'अपरिवर्तनीय लेजर पारदर्शकता',
      'immutableLedgerBody':
          'सर्व प्रमाणित दाने पैशांमध्ये अपरिवर्तनीय लेजरमध्ये नोंदवली जातात आणि निधी वापराचे पुरावे सार्वजनिक पडताळणीसाठी प्रसिद्ध केले जातात.',
      'collectiveMembersLabel': 'सामूहिक सदस्य',
      'dailyPoolLabel': 'दैनिक सामूहिक निधी',
      'setupMandateTitle': 'रोज ₹१ नियमित दान सुरू करा',
      'mandateFrequencyLabel': 'पेमेंट वारंवारता',
      'activateDailyGivingAction': 'नियमित दान सुरू करा',
      'myMandatesTitle': 'माझे नियमित दान आदेश',
      'pauseAction': 'थांबवा',
      'resumeAction': 'पुन्हा सुरू करा',
      'cancelAction': 'रद्द करा',
    },
    'hi': {
      'appTitle': 'BWP दानदाता',
      'programFullName': 'बौद्ध कल्याण कार्यक्रम (BWP)',
      'navHome': 'होम',
      'navCauses': 'उद्देश्य',
      'navDonate': 'दान करें',
      'navMyGiving': 'मेरा दान',
      'navProfile': 'प्रोफाइल',
      'mockModeBadge': 'कॉन्ट्रैक्ट मॉक मोड',
      'mockModeDisclaimer':
          'नॉन-ट्रांजैक्शनल MOCK_MODE एंडपॉइंट से जुड़ा है। कोई वास्तविक भुगतान या लेजर प्रविष्टि नहीं होती।',
      'retry': 'पुनः प्रयास करें',
      'refresh': 'रीफ्रेश करें',
      'comingNextStep': 'पूर्ण कार्यप्रवाह अगले चरण में जोड़ा जाएगा।',
      'loading': 'लोड हो रहा है...',
      'backendConnected': 'API जुड़ा हुआ है',
      'backendOffline': 'API उपलब्ध नहीं है',
      'serverStatus': 'बैकएंड स्थिति',
      'homeGreeting': 'करुणा से समाज सेवा',
      'homeSubtitle':
          'पारदर्शी लेजर ट्रैकिंग के साथ बौद्ध कल्याण कार्यक्रम के सत्यापित अभियानों का समर्थन करें।',
      'dailyRupeeBannerTitle': 'प्रतिदिन ₹1 सामूहिक पहल',
      'dailyRupeeBannerSubtitle':
          'प्रतिदिन का छोटा योगदान स्वास्थ्य, शिक्षा और सामुदायिक सहायता को सशक्त बनाता है।',
      'joinDailyRupee': '₹1/दिन पहल देखें',
      'welfareCategories': 'कल्याण श्रेणियाँ',
      'featuredCauses': 'सत्यापित उद्देश्य',
      'viewAll': 'सभी देखें',
      'categoryHealthcare': 'स्वास्थ्य सेवा',
      'categoryEducation': 'शिक्षा',
      'categoryFoodRelief': 'खाद्य सहायता',
      'categoryMonasticAid': 'भिक्षु एवं विहार सेवा',
      'minContribution': 'न्यूनतम आवंटन',
      'causesTitle': 'कल्याणकारी उद्देश्य',
      'causesSubtitle': 'दान के लिए पात्र सत्यापित BWP कार्यक्रम देखें।',
      'noCausesAvailable': 'सर्वर से अभी कोई उद्देश्य लोड नहीं हुआ है।',
      'donateToCause': 'सहयोग करें',
      'donateTitle': 'दान करें',
      'donateSubtitle': 'KYC-सत्यापित, उद्देश्य-आधारित UPI एवं भुगतान प्रवाह।',
      'verifyKycFirst': 'भुगतान से पहले सर्वर से KYC स्थिति जांची जाती है।',
      'kycStatusLabel': 'KYC स्थिति',
      'nonTransactionalNotice':
          'प्रीव्यू केवल पैसे (paise) में राशि की पुष्टि करता है; कोई सत्यापित भुगतान नहीं बनाता।',
      'previewDonation': 'प्रीव्यू जांचें',
      'selectedCause': 'चयनित उद्देश्य',
      'amountInRupees': 'राशि (₹)',
      'myGivingTitle': 'मेरा दान',
      'myGivingSubtitle': 'सत्यापित दान रसीदें, मासिक चार्ट और नियमित दान।',
      'transparencyShortcut': 'सार्वजनिक पारदर्शिता डैशबोर्ड',
      'transparencySubtitle':
          'एकत्रित, उपयोग किए गए और शेष धनराशि तथा सत्यापित रिपोर्ट देखें।',
      'myGivingRequiresAuth':
          'अपना सर्वर-सत्यापित दान इतिहास और रसीदें देखने के लिए साइन इन करें।',
      'profileTitle': 'दानदाता प्रोफाइल',
      'languageLabel': 'ऐप की भाषा',
      'accountAndKyc': 'खाता, रेफरल और KYC',
      'signInRegister': 'साइन इन / पंजीकरण',
      'transparencyReports': 'पारदर्शिता एवं उपयोग रिपोर्ट',
      'aboutBwp': 'बौद्ध कल्याण कार्यक्रम के बारे में',
      'loginTab': 'साइन इन',
      'registerTab': 'पंजीकरण',
      'fullNameLabel': 'पूरा नाम',
      'emailLabel': 'ईमेल पता',
      'phoneOptionalLabel': 'मोबाइल नंबर (वैकल्पिक)',
      'passwordLabel': 'पासवर्ड',
      'referralCodeLabel': 'रेफरल कोड (वैकल्पिक)',
      'signInAction': 'साइन इन करें',
      'createAccountAction': 'दानदाता खाता बनाएं',
      'signOutAction': 'साइन आउट',
      'otpTitle': 'OTP सत्यापन',
      'otpSubtitle': 'यहां भेजा गया 6-अंकीय सत्यापन कोड दर्ज करें:',
      'otpCodeLabel': '6-अंकीय OTP कोड',
      'verifyOtpAction': 'OTP सत्यापित करें',
      'resendOtpAction': 'OTP पुनः भेजें',
      'referralTitle': 'रेफरल कार्यक्रम',
      'referralSubtitle':
          'सामुदायिक रेफरल कोड भुनाएं (स्वयं का कोड मान्य नहीं है)।',
      'applyReferralAction': 'कोड लागू करें',
      'kycVerificationTitle': 'दानदाता KYC सत्यापन',
      'kycDocumentTypeLabel': 'दस्तावेज़ प्रकार',
      'kycDocumentRefLabel': 'दस्तावेज़ संख्या / संदर्भ',
      'submitKycAction': 'KYC समीक्षा के लिए जमा करें',
      'kycHistoryTitle': 'KYC आवेदन इतिहास',
      'searchCausesHint': 'शीर्षक या श्रेणी के अनुसार उद्देश्य खोजें',
      'activeOnlyFilter': 'केवल सक्रिय',
      'campaignProgressLabel': 'दान प्रगति',
      'awaitingServerTotals':
          'लाइव लेजर एकत्रीकरण सक्रिय होने पर धनराशि का विवरण दिखेगा।',
      'raisedLabel': 'एकत्रित',
      'goalLabel': 'लक्ष्य',
      'viewDetailsAction': 'विवरण देखें',
      'utilizationReportsTitle': 'सत्यापित निधि उपयोग रिपोर्ट',
      'noUtilizationReports':
          'इस उद्देश्य के लिए अभी कोई उपयोग रिपोर्ट प्रकाशित नहीं हुई है।',
      'evidenceRefLabel': 'प्रमाण संदर्भ',
      'proceedToUpiAction': 'UPI / गेटवे से आगे बढ़ें',
      'verifyPaymentAction': 'भुगतान स्थिति सत्यापित करें',
      'openUpiAppAction': 'UPI ऐप खोलें',
      'receiptTitle': 'आधिकारिक दान रसीद',
      'verifiedReceiptBadge': 'सर्वर सत्यापित',
      'paymentPendingTitle': 'सर्वर सत्यापन प्रतीक्षारत',
      'paymentPendingSubtitle':
          'अपने UPI ऐप में भुगतान पूरा करें, फिर रसीद जारी होने से पहले BWP सर्वर से सत्यापित करें।',
      'totalDonatedLabel': 'कुल सत्यापित दान',
      'verifiedCountLabel': 'सत्यापित दान संख्या',
      'monthlyGivingTitle': 'मासिक दान (₹)',
      'donationHistoryTitle': 'दान इतिहास',
      'noDonationsYet':
          'आपके खाते पर अभी तक कोई सत्यापित दान दर्ज नहीं हुआ है।',
      'fundsCollectedLabel': 'कुल एकत्रित',
      'fundsUtilizedLabel': 'उपयोग किया गया',
      'fundsRemainingLabel': 'शेष धनराशि',
      'publishedReportsTab': 'उपयोग रिपोर्ट',
      'aboutBwpMissionTitle': 'बौद्ध कल्याण कार्यक्रम (BWP) के बारे में',
      'aboutBwpMissionBody':
          'BWP एक पारदर्शी, रेफरल-आधारित और KYC-सत्यापित कल्याण मंच है जो दानदाताओं को स्वास्थ्य, शिक्षा, खाद्य सहायता और विहार सेवा कार्यक्रमों से जोड़ता है।',
      'immutableLedgerTitle': 'अपरिवर्तनीय लेजर अखंडता',
      'immutableLedgerBody':
          'सभी सत्यापित दान और समायोजन पैसे (paise) में अपरिवर्तनीय लेजर में दर्ज होते हैं और उपयोग प्रमाण सार्वजनिक रूप से प्रकाशित किए जाते हैं।',
      'collectiveMembersLabel': 'सामूहिक सदस्य',
      'dailyPoolLabel': 'दैनिक सामूहिक निधि',
      'setupMandateTitle': 'प्रतिदिन ₹1 नियमित दान सेट करें',
      'mandateFrequencyLabel': 'भुगतान आवृत्ति',
      'activateDailyGivingAction': 'नियमित योगदान सक्रिय करें',
      'myMandatesTitle': 'मेरे नियमित दान आदेश',
      'pauseAction': 'रोकें',
      'resumeAction': 'पुनः शुरू करें',
      'cancelAction': 'रद्द करें',
    },
  };
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  bool isSupported(Locale locale) {
    return ['en', 'mr', 'hi'].contains(locale.languageCode);
  }

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(AppLocalizations(locale));
  }

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}
