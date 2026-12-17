import 'package:flutter/material.dart';

import '../models/bwp_models.dart';

/// Metadata for each of the 8 core BWP welfare campaign categories.
class BwpCategorySpec {
  const BwpCategorySpec({
    required this.id,
    required this.label,
    required this.shortLabel,
    required this.assetPath,
    required this.icon,
    required this.subtitle,
  });

  final String id;
  final String label;
  final String shortLabel;
  final String assetPath;
  final IconData icon;
  final String subtitle;
}

/// Central catalog mapping the 8 BWP campaign categories to their dedicated
/// optimized local images and structured fallback campaigns.
abstract final class CampaignCatalog {
  static const List<BwpCategorySpec> categories = [
    BwpCategorySpec(
      id: 'IT_TECHNOLOGY',
      label: 'IT & Technology Development',
      shortLabel: 'IT & Tech',
      assetPath: 'assets/images/campaigns/it_tech.jpg',
      icon: Icons.computer_rounded,
      subtitle: 'Digital labs, coding skills & tech infrastructure',
    ),
    BwpCategorySpec(
      id: 'EDUCATION',
      label: 'Schools & Education',
      shortLabel: 'Education',
      assetPath: 'assets/images/campaigns/education.jpg',
      icon: Icons.school_rounded,
      subtitle: 'Classrooms, textbooks & student scholarships',
    ),
    BwpCategorySpec(
      id: 'HEALTHCARE',
      label: 'Hospitals & Healthcare',
      shortLabel: 'Healthcare',
      assetPath: 'assets/images/campaigns/healthcare.jpg',
      icon: Icons.local_hospital_rounded,
      subtitle: 'Medical assistance, clinics & hospital care',
    ),
    BwpCategorySpec(
      id: 'ENTREPRENEURSHIP',
      label: 'Entrepreneurship & Startups',
      shortLabel: 'Business',
      assetPath: 'assets/images/campaigns/entrepreneurship.jpg',
      icon: Icons.storefront_rounded,
      subtitle: 'Small business grants, startups & skill training',
    ),
    BwpCategorySpec(
      id: 'FARMING',
      label: 'Farming Support',
      shortLabel: 'Farming',
      assetPath: 'assets/images/campaigns/farming.jpg',
      icon: Icons.eco_rounded,
      subtitle: 'Terrace farming, seeds & rural farmer tools',
    ),
    BwpCategorySpec(
      id: 'ART_CULTURE',
      label: 'Art & Culture',
      shortLabel: 'Art & Culture',
      assetPath: 'assets/images/campaigns/art_culture.jpg',
      icon: Icons.palette_rounded,
      subtitle: 'Heritage preservation, crafts & cultural events',
    ),
    BwpCategorySpec(
      id: 'AGRICULTURE',
      label: 'Agriculture & Food Seva',
      shortLabel: 'Agriculture',
      assetPath: 'assets/images/campaigns/agriculture.jpg',
      icon: Icons.agriculture_rounded,
      subtitle: 'Solar irrigation, harvest yield & nutrition',
    ),
    BwpCategorySpec(
      id: 'MONASTERY_CARE',
      label: 'Monastery & Vihar Development',
      shortLabel: 'Vihar',
      assetPath: 'assets/images/campaigns/monastery.jpg',
      icon: Icons.temple_buddhist_rounded,
      subtitle: 'Vihara restoration, meditation & community halls',
    ),
  ];

  static BwpCategorySpec specForCategory(String category, {String? title}) {
    final normalized = category.trim().toUpperCase();
    for (final spec in categories) {
      if (spec.id == normalized) return spec;
    }

    final combined = '$normalized ${(title ?? '').toUpperCase()}';
    if (combined.contains('IT') ||
        combined.contains('TECH') ||
        combined.contains('DIGITAL')) {
      return categories[0];
    }
    if (combined.contains('SCHOOL') ||
        combined.contains('EDU') ||
        combined.contains('SCHOLARSHIP') ||
        combined.contains('NALANDA')) {
      return categories[1];
    }
    if (combined.contains('HOSPITAL') ||
        combined.contains('HEALTH') ||
        combined.contains('MEDIC') ||
        combined.contains('CLINIC')) {
      return categories[2];
    }
    if (combined.contains('ENTREPRENEUR') ||
        combined.contains('BUSINESS') ||
        combined.contains('STARTUP')) {
      return categories[3];
    }
    if (combined.contains('AGRI') ||
        combined.contains('FOOD') ||
        combined.contains('ANNADAAN') ||
        combined.contains('NUTRITION') ||
        combined.contains('SOLAR')) {
      return categories[6];
    }
    if (combined.contains('FARM') || combined.contains('TERRACE')) {
      return categories[4];
    }
    if (combined.contains('ART') ||
        combined.contains('CULTURE') ||
        combined.contains('HERITAGE')) {
      return categories[5];
    }
    return categories[7];
  }

  static String assetForCause(WelfareCause cause) {
    if (cause.assetImagePath != null && cause.assetImagePath!.isNotEmpty) {
      return cause.assetImagePath!;
    }
    return specForCategory(cause.category, title: cause.title).assetPath;
  }

  static String displayCategoryLabel(WelfareCause cause) {
    if (cause.categoryLabel != null && cause.categoryLabel!.trim().isNotEmpty) {
      return cause.categoryLabel!;
    }
    return specForCategory(cause.category, title: cause.title).shortLabel;
  }

  /// Complete 7-sector structured welfare campaign catalog used in offline dev
  /// mode and to supplement unseeded categories when connected to a fresh DB.
  static List<WelfareCause> defaultStructuredCauses() {
    final now = DateTime(2026, 12, 12);
    return [
      WelfareCause(
        id: '00000000-0000-4000-8000-000000000105',
        organizationUserId: '00000000-0000-4000-8000-000000000202',
        title: 'Digital Literacy & Youth IT Computer Labs',
        description:
            'Setting up modern computer labs, high-speed internet classrooms, and coding bootcamps for community youth and students.',
        category: 'IT_TECHNOLOGY',
        categoryLabel: 'IT & Tech',
        status: CauseStatus.active,
        minAllocationPaise: 10000,
        createdAt: now.subtract(const Duration(days: 35)),
        updatedAt: now,
        organizationName: 'Bodhi Digital Innovation Trust',
        organizationLocation: 'Pune & Nagpur, Maharashtra',
        assetImagePath: 'assets/images/campaigns/it_tech.jpg',
        collectedPaise: 24500000,
        utilizedPaise: 17200000,
        targetPaise: 40000000,
        isFeatured: true,
      ),
      WelfareCause(
        id: '00000000-0000-4000-8000-000000000102',
        organizationUserId: '00000000-0000-4000-8000-000000000202',
        title: 'Nalanda Schools & Student Scholarship Drive',
        description:
            'Upgrading rural school classrooms, libraries, books, stationery kits, and full-year scholarships for first-generation learners.',
        category: 'EDUCATION',
        categoryLabel: 'Schools & Education',
        status: CauseStatus.active,
        minAllocationPaise: 5000,
        createdAt: now.subtract(const Duration(days: 40)),
        updatedAt: now,
        organizationName: 'Bodhi Vidya Foundation',
        organizationLocation: 'Aurangabad & Wardha, Maharashtra',
        assetImagePath: 'assets/images/campaigns/education.jpg',
        collectedPaise: 32500000,
        utilizedPaise: 24100000,
        targetPaise: 45000000,
        isFeatured: true,
      ),
      WelfareCause(
        id: '00000000-0000-4000-8000-000000000101',
        organizationUserId: '00000000-0000-4000-8000-000000000201',
        title: 'Karuna Community Hospitals & Medical Care',
        description:
            'Emergency medical assistance, diagnostic hospital equipment, free cataract surgeries, and essential medicines for families and elders.',
        category: 'HEALTHCARE',
        categoryLabel: 'Hospitals & Healthcare',
        status: CauseStatus.active,
        minAllocationPaise: 10000,
        createdAt: now.subtract(const Duration(days: 50)),
        updatedAt: now,
        organizationName: 'Sangha Karuna Trust',
        organizationLocation: 'Nagpur, Maharashtra',
        assetImagePath: 'assets/images/campaigns/healthcare.jpg',
        collectedPaise: 48500000,
        utilizedPaise: 36200000,
        targetPaise: 60000000,
        isFeatured: true,
        isUrgent: true,
      ),
      WelfareCause(
        id: '00000000-0000-4000-8000-000000000106',
        organizationUserId: '00000000-0000-4000-8000-000000000203',
        title: 'Small Business & Youth Entrepreneurship Hub',
        description:
            'Micro-enterprise seed support, artisanal startup incubation, vocational toolkits, and employment readiness workshops.',
        category: 'ENTREPRENEURSHIP',
        categoryLabel: 'Entrepreneurship',
        status: CauseStatus.active,
        minAllocationPaise: 10000,
        createdAt: now.subtract(const Duration(days: 28)),
        updatedAt: now,
        organizationName: 'Samruddhi Livelihood Mission',
        organizationLocation: 'Nashik & Thane, Maharashtra',
        assetImagePath: 'assets/images/campaigns/entrepreneurship.jpg',
        collectedPaise: 18400000,
        utilizedPaise: 12900000,
        targetPaise: 35000000,
      ),
      WelfareCause(
        id: '00000000-0000-4000-8000-000000000107',
        organizationUserId: '00000000-0000-4000-8000-000000000201',
        title: 'Sustainable Terrace Farming Relief',
        description:
            'Climate-resilient seeds, organic soil nourishment, and modern tools for smallholder farming families.',
        category: 'FARMING',
        categoryLabel: 'Farming',
        status: CauseStatus.active,
        minAllocationPaise: 5000,
        createdAt: now.subtract(const Duration(days: 22)),
        updatedAt: now,
        organizationName: 'Green Bodhi Farmers Collective',
        organizationLocation: 'Vidarbha & Marathwada',
        assetImagePath: 'assets/images/campaigns/farming.jpg',
        collectedPaise: 21800000,
        utilizedPaise: 16400000,
        targetPaise: 32000000,
        isUrgent: true,
      ),
      WelfareCause(
        id: '00000000-0000-4000-8000-000000000110',
        organizationUserId: '00000000-0000-4000-8000-000000000201',
        title: 'Solar Agriculture & Annadaan Harvest',
        description:
            'Solar water pumps, drip irrigation systems, and community harvest programs supporting rural food security.',
        category: 'AGRICULTURE',
        categoryLabel: 'Agriculture',
        status: CauseStatus.active,
        minAllocationPaise: 5000,
        createdAt: now.subtract(const Duration(days: 20)),
        updatedAt: now,
        organizationName: 'Sujata Krishi & Annadaan Trust',
        organizationLocation: 'Nagpur & Amravati, Maharashtra',
        assetImagePath: 'assets/images/campaigns/agriculture.jpg',
        collectedPaise: 19600000,
        utilizedPaise: 14800000,
        targetPaise: 30000000,
      ),
      WelfareCause(
        id: '00000000-0000-4000-8000-000000000108',
        organizationUserId: '00000000-0000-4000-8000-000000000202',
        title: 'Buddhist Heritage Art & Cultural Preservation',
        description:
            'Supporting traditional stone carving, mural painting fellowships, community cultural festivals, and heritage craft archives.',
        category: 'ART_CULTURE',
        categoryLabel: 'Art & Culture',
        status: CauseStatus.active,
        minAllocationPaise: 5000,
        createdAt: now.subtract(const Duration(days: 18)),
        updatedAt: now,
        organizationName: 'Ajanta Heritage Arts Guild',
        organizationLocation: 'Aurangabad & Bodh Gaya',
        assetImagePath: 'assets/images/campaigns/art_culture.jpg',
        collectedPaise: 14200000,
        utilizedPaise: 9600000,
        targetPaise: 25000000,
      ),
      WelfareCause(
        id: '00000000-0000-4000-8000-000000000109',
        organizationUserId: '00000000-0000-4000-8000-000000000203',
        title: 'Monastery & Vihara Meditation Hall Development',
        description:
            'Restoring heritage Buddhist Viharas, building serene Dhamma meditation halls, solar lighting, and community study rooms.',
        category: 'MONASTERY_CARE',
        categoryLabel: 'Monastery & Vihar',
        status: CauseStatus.active,
        minAllocationPaise: 10000,
        createdAt: now.subtract(const Duration(days: 14)),
        updatedAt: now,
        organizationName: 'Maitri Vihara Sangha Council',
        organizationLocation: 'Wardha, Bodh Gaya & Sarnath',
        assetImagePath: 'assets/images/campaigns/monastery.jpg',
        collectedPaise: 29500000,
        utilizedPaise: 21000000,
        targetPaise: 50000000,
        isFeatured: true,
      ),
    ];
  }
}
