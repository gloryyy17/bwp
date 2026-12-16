import type { GalleryPhoto, InvolvementOption, ProgramArea } from "../types";

export const BWP_LOGO_SRC = "/bwp-logo.png";

export const HERO_MEDIA = {
  imageUrl: "/images/mahabodhi-hero.jpg",
  imageAlt:
    "Mahabodhi Temple at Bodh Gaya surrounded by serene greenery and community gathering",
};

export const HERO_SLIDES = [
  {
    imageUrl: "/images/mahabodhi-hero.jpg",
    imageAlt:
      "Mahabodhi Temple at Bodh Gaya surrounded by serene greenery and community gathering",
    caption: "Mahabodhi Temple, Bodh Gaya",
  },
  {
    imageUrl:
      "https://images.unsplash.com/photo-1509099836639-18ba1795216d?auto=format&fit=crop&w=1400&q=80",
    imageAlt: "Students learning together in a community classroom",
    caption: "Community Education & Youth Learning",
  },
  {
    imageUrl: "/images/sanchi-stupa.jpg",
    imageAlt: "Historic Buddhist Stupa at Sanchi representing community unity",
    caption: "Cultural Heritage & Rural Outreach",
  },
  {
    imageUrl: "/images/vipassana-pagoda.jpg",
    imageAlt: "Global Vipassana Pagoda representing peace and community harmony",
    caption: "Monasteries & Vihar Support",
  },
];

export const INTRO_MEDIA = {
  imageUrl:
    "https://images.unsplash.com/photo-1509099836639-18ba1795216d?auto=format&fit=crop&w=1400&q=80",
  imageAlt:
    "Students learning together in a community classroom supported by educational initiatives",
};

export const MISSION_VISION_MEDIA = {
  missionUrl:
    "https://images.unsplash.com/photo-1488521787991-ed7bbaae773c?auto=format&fit=crop&w=1400&q=80",
  missionAlt: "Community members and children smiling together during a welfare outreach program",
  visionUrl: "/images/vipassana-pagoda.jpg",
  visionAlt: "Peaceful Buddhist pagoda architecture symbolizing long-term community harmony",
};

export const MICRO_GIVING_MEDIA = {
  imageUrl:
    "https://images.unsplash.com/photo-1593113598332-cd288d649433?auto=format&fit=crop&w=1400&q=80",
  imageAlt: "Volunteers and community members organizing essential supplies together",
};

export const DONATION_BANNER_MEDIA = {
  imageUrl: "/images/sanchi-stupa.jpg",
  imageAlt: "Historic Buddhist Stupa at Sanchi representing community unity and social upliftment",
};

export const CORE_PROGRAMS: ProgramArea[] = [
  {
    slug: "education-and-schools",
    title: "Education & Schools",
    shortDescription:
      "Textbooks, learning kits, school infrastructure support, and scholarships for first-generation learners in rural communities.",
    fullDescription:
      "Education is the cornerstone of long-term community upliftment. BWP supports community schools, study centers, textbooks, and student scholarships so children and youth in underserved areas have consistent access to quality learning.",
    objectives: [
      "Support school supplies, textbooks, and student learning kits",
      "Assist community study centers and residential education",
      "Encourage first-generation learners through structured scholarships",
    ],
    categoryKeys: ["EDUCATION", "SCHOOLS"],
    imageUrl:
      "https://images.unsplash.com/photo-1503676260728-1c00da094a0b?auto=format&fit=crop&w=1200&q=80",
    imageAlt: "Students engaged in classroom learning with books and study materials",
  },
  {
    slug: "it-infrastructure",
    title: "IT Infrastructure",
    shortDescription:
      "Bridging the rural digital divide through computer labs, internet connectivity, and foundational digital literacy.",
    fullDescription:
      "Access to technology opens pathways to modern education and employment. BWP works to establish community computer labs, digital classrooms, and basic IT training facilities in underserved regions.",
    objectives: [
      "Equip community centers and schools with computers and connectivity",
      "Provide foundational digital literacy for students and youth",
      "Support transparent digital record-keeping for local initiatives",
    ],
    categoryKeys: ["IT_INFRASTRUCTURE", "DIGITAL", "TECHNOLOGY"],
    imageUrl:
      "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=1200&q=80",
    imageAlt: "Youth learning digital skills on computers in a community training room",
  },
  {
    slug: "art-and-culture",
    title: "Art & Culture",
    shortDescription:
      "Preserving Buddhist heritage, community cultural gatherings, traditional arts, and Pali-literary education.",
    fullDescription:
      "Cultural identity strengthens community cohesion. BWP supports traditional arts, heritage preservation, community cultural programs, and educational workshops that keep timeless values alive for younger generations.",
    objectives: [
      "Preserve Buddhist art, heritage sites, and cultural traditions",
      "Support community cultural gatherings and youth workshops",
      "Encourage literature, language, and historical awareness",
    ],
    categoryKeys: ["ART_CULTURE", "CULTURE", "ART"],
    imageUrl: "/images/nalanda-heritage.jpg",
    imageAlt: "Historic Nalanda ruins representing centuries of Buddhist scholarship and heritage",
  },
  {
    slug: "healthcare",
    title: "Healthcare",
    shortDescription:
      "Primary medical camps, essential medicines, elder care, and hospital access support for vulnerable families.",
    fullDescription:
      "Dignified living requires accessible healthcare. BWP supports primary health checkup camps, essential medicine distribution, cataract and preventive care, and medical assistance for elderly monastics and rural families.",
    objectives: [
      "Organize primary healthcare and preventive screening camps",
      "Provide essential medicines and elder healthcare support",
      "Assist community clinics and hospital outreach initiatives",
    ],
    categoryKeys: ["HEALTHCARE", "HEALTH", "ELDER_CARE"],
    imageUrl:
      "https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=1200&q=80",
    imageAlt: "Healthcare professional consulting with community members during a medical camp",
  },
  {
    slug: "farming-and-agriculture",
    title: "Farming & Agriculture",
    shortDescription:
      "Sustainable farming practices, water conservation, soil health, and rural agricultural resilience.",
    fullDescription:
      "Many underserved Buddhist communities live in rural agricultural regions. BWP supports sustainable farming awareness, seed and tool assistance, water conservation, and eco-friendly cultivation methods.",
    objectives: [
      "Promote sustainable and climate-resilient farming techniques",
      "Support rural water conservation and soil stewardship",
      "Strengthen food security and smallholder farmer livelihoods",
    ],
    categoryKeys: ["FARMING", "AGRICULTURE", "ENVIRONMENT"],
    imageUrl:
      "https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=1200&q=80",
    imageAlt: "Lush green agricultural fields in rural India under clear morning light",
  },
  {
    slug: "monasteries-and-vihar-support",
    title: "Monasteries & Vihar Support",
    shortDescription:
      "Upkeep of local vihars, meditation spaces, daily annadaan nutrition, and monastic community welfare.",
    fullDescription:
      "Vihars and monasteries serve as spiritual, educational, and community anchors. BWP supports essential vihar maintenance, daily annadaan kitchens, solar water heating, and peaceful spaces for community gathering and study.",
    objectives: [
      "Support upkeep and essential facilities at community vihars",
      "Sustain daily annadaan and nutrition kitchens for visitors and elders",
      "Provide winter care and living support for resident monastics",
    ],
    categoryKeys: ["MONASTERIES", "VIHAR", "FOOD_SEVA"],
    imageUrl: "/images/vipassana-pagoda.jpg",
    imageAlt: "Serene Buddhist pagoda and vihar grounds for meditation and community gathering",
  },
  {
    slug: "entrepreneurship-and-livelihood",
    title: "Entrepreneurship & Livelihood",
    shortDescription:
      "Vocational skill training, micro-enterprise guidance, and self-reliance programs for youth and women.",
    fullDescription:
      "Long-term welfare means enabling families to stand on their own feet. BWP supports vocational training, craft and small-business skill building, and community self-help initiatives.",
    objectives: [
      "Provide vocational and practical livelihood skill training",
      "Support women-led self-help groups and rural artisans",
      "Encourage ethical local entrepreneurship and financial literacy",
    ],
    categoryKeys: ["LIVELIHOOD", "ENTREPRENEURSHIP", "SKILL_DEVELOPMENT"],
    imageUrl:
      "https://images.unsplash.com/photo-1556761175-5973dc0f32e7?auto=format&fit=crop&w=1200&q=80",
    imageAlt: "Community members collaborating in a livelihood and entrepreneurship workshop",
  },
  {
    slug: "other-welfare-initiatives",
    title: "Other Welfare Initiatives",
    shortDescription:
      "Targeted community relief, clean drinking water, winter care, and approved local welfare drives.",
    fullDescription:
      "Community needs evolve across seasons and regions. BWP maintains a flexible, KYC- and admin-reviewed category for approved local welfare drives, seasonal relief, and essential civic infrastructure.",
    objectives: [
      "Respond to verified seasonal needs such as winter care and relief",
      "Support clean drinking water and sanitation improvements",
      "Fund approved community-proposed welfare initiatives",
    ],
    categoryKeys: ["OTHER", "WELFARE", "RELIEF"],
    imageUrl:
      "https://images.unsplash.com/photo-1469571486292-0ba58a3f068b?auto=format&fit=crop&w=1200&q=80",
    imageAlt: "Hands joining together in solidarity for community welfare and support",
  },
];

export const GALLERY_PHOTOS: GalleryPhoto[] = [
  {
    id: "gal-1",
    title: "Mahabodhi Temple Heritage",
    caption: "Peaceful grounds of Mahabodhi Temple, Bodh Gaya — an enduring symbol of compassion and wisdom.",
    category: "Monasteries & Vihars",
    imageUrl: "/images/mahabodhi-hero.jpg",
    aspect: "tall",
  },
  {
    id: "gal-2",
    title: "Community Classroom Learning",
    caption: "Supporting young learners with books, mentorship, and structured educational access.",
    category: "Education",
    imageUrl:
      "https://images.unsplash.com/photo-1509099836639-18ba1795216d?auto=format&fit=crop&w=1200&q=80",
    aspect: "wide",
  },
  {
    id: "gal-3",
    title: "Sanchi Stupa Heritage",
    caption: "A timeless landmark of Buddhist heritage, community dignity, and collective harmony.",
    category: "Art & Culture",
    imageUrl: "/images/sanchi-stupa.jpg",
    aspect: "square",
  },
  {
    id: "gal-4",
    title: "Sustainable Rural Agriculture",
    caption: "Empowering rural farming families with sustainable cultivation and water stewardship.",
    category: "Agriculture & Nature",
    imageUrl:
      "https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=1200&q=80",
    aspect: "wide",
  },
  {
    id: "gal-5",
    title: "Community Health Outreach",
    caption: "Primary medical checkups and essential medicine support for rural elders and families.",
    category: "Community & Healthcare",
    imageUrl:
      "https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=1200&q=80",
    aspect: "square",
  },
  {
    id: "gal-6",
    title: "Nalanda Educational Heritage",
    caption: "Inspired by India's historic centers of learning to nurture modern rural scholarship.",
    category: "Education",
    imageUrl: "/images/nalanda-heritage.jpg",
    aspect: "tall",
  },
  {
    id: "gal-7",
    title: "Global Vipassana Pagoda",
    caption: "Supporting serene spaces for meditation, community reflection, and vihar care.",
    category: "Monasteries & Vihars",
    imageUrl: "/images/vipassana-pagoda.jpg",
    aspect: "square",
  },
  {
    id: "gal-8",
    title: "Community Food & Supply Drive",
    caption: "Volunteers organizing essential nutrition and community welfare kits together.",
    category: "Community & Healthcare",
    imageUrl:
      "https://images.unsplash.com/photo-1593113598332-cd288d649433?auto=format&fit=crop&w=1200&q=80",
    aspect: "wide",
  },
  {
    id: "gal-9",
    title: "Digital Literacy & Youth Skills",
    caption: "Equipping young community members with computer access and practical IT skills.",
    category: "Education",
    imageUrl:
      "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=1200&q=80",
    aspect: "square",
  },
];

export const GET_INVOLVED_OPTIONS: InvolvementOption[] = [
  {
    id: "donate",
    title: "Support Through Donations",
    description:
      "Contribute to approved welfare causes through our referral-based, KYC-verified donor platform with transparent fund tracking.",
    ctaLabel: "Learn How to Donate",
    route: "/donate",
    imageUrl:
      "https://images.unsplash.com/photo-1532629345422-7515f3d16bb6?auto=format&fit=crop&w=1200&q=80",
    imageAlt: "Hands offering support for community welfare initiatives",
  },
  {
    id: "volunteer",
    title: "Volunteer With Us",
    description:
      "Lend your time and skills to community education, healthcare camps, vihar support, and rural development drives.",
    ctaLabel: "Connect With Our Team",
    route: "/contact",
    imageUrl:
      "https://images.unsplash.com/photo-1559027615-cd4628902d4a?auto=format&fit=crop&w=1200&q=80",
    imageAlt: "Community volunteers working together outdoors",
  },
  {
    id: "partner",
    title: "Partner With BWP",
    description:
      "Collaborate as an educational institution, healthcare provider, or community organization to expand sustainable impact.",
    ctaLabel: "Explore Partnerships",
    route: "/contact",
    imageUrl:
      "https://images.unsplash.com/photo-1521737604893-d14cc237f11d?auto=format&fit=crop&w=1200&q=80",
    imageAlt: "Organizational partners collaborating on community welfare programs",
  },
];

export function getCategoryFallbackImage(category: string): string {
  const normalized = category.toUpperCase();
  const match = CORE_PROGRAMS.find((p) =>
    p.categoryKeys.some((k) => normalized.includes(k))
  );
  return match?.imageUrl ?? HERO_MEDIA.imageUrl;
}
