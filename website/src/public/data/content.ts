import type {
  FeaturedProjectFallback,
  GalleryPhoto,
  ProgramArea,
  TestimonialItem,
} from "../types";

export const BWP_LOGO_SRC = "/bwp-logo.png";

export const HERO_MEDIA = {
  imageUrl: "/images/figma/hero-community.png",
  imageAlt:
    "Community members, teachers, and children planting trees near a bright rural school",
};

export const HERO_SLIDES = [
  {
    imageUrl: "/images/figma/hero-community.png",
    imageAlt:
      "Community members, teachers, and children planting trees near a bright rural school",
    caption: "Community Development & Rural Upliftment",
  },
  {
    imageUrl: "/images/figma/sector-education.png",
    imageAlt: "Students learning in a rural school classroom",
    caption: "Education & Schools",
  },
  {
    imageUrl: "/images/figma/sector-farming.png",
    imageAlt: "Farmers tending sustainable green terraced farmland at sunrise",
    caption: "Farming & Agriculture",
  },
  {
    imageUrl: "/images/figma/sector-monasteries.png",
    imageAlt: "Historic monastery courtyard in warm morning sunlight",
    caption: "Art, Culture & Monasteries",
  },
];

export const INTRO_MEDIA = {
  imageUrl: "/images/figma/about-collaborators.png",
  imageAlt: "Volunteers and community educators collaborating around project plans",
};

export const MISSION_VISION_MEDIA = {
  missionUrl: "/images/figma/about-collaborators.png",
  missionAlt: "Volunteers and community educators collaborating around project plans",
  visionUrl: "/images/figma/sector-monasteries.png",
  visionAlt: "Historic monastery courtyard symbolizing long-term community harmony",
};

export const DONATION_BANNER_MEDIA = {
  imageUrl: "/images/figma/hero-community.png",
  imageAlt: "Community members collaborating for sustainable development",
};

export const CORE_PROGRAMS: ProgramArea[] = [
  {
    slug: "education-and-schools",
    title: "Education & Schools",
    shortDescription:
      "Strengthening rural classrooms, digital libraries, teacher training, and scholarships for underserved students.",
    fullDescription:
      "Education is the cornerstone of long-term community upliftment. BWP supports rural classrooms, digital libraries, teacher training, and student scholarships so underserved learners have consistent access to quality education.",
    objectives: [
      "Strengthen rural classrooms with solar and digital learning kits",
      "Support textbooks, digital libraries, and teacher training",
      "Provide structured scholarships for underserved students",
    ],
    categoryKeys: ["EDUCATION", "SCHOOLS"],
    imageUrl: "/images/figma/sector-education.png",
    imageAlt: "Students learning in a rural school classroom",
  },
  {
    slug: "hospitals-and-healthcare",
    title: "Hospitals & Healthcare",
    shortDescription:
      "Expanding primary care clinics, maternal health camps, diagnostic equipment, and essential medicine access.",
    fullDescription:
      "Dignified living requires accessible healthcare. BWP supports primary care clinics, maternal and pediatric health camps, diagnostic equipment, and essential medicines for families and elderly monastics.",
    objectives: [
      "Expand primary care clinics and mobile maternal health camps",
      "Provide diagnostic equipment and essential medicine access",
      "Support elder healthcare and preventive screening drives",
    ],
    categoryKeys: ["HEALTHCARE", "HEALTH", "ELDER_CARE"],
    imageUrl: "/images/figma/sector-healthcare.png",
    imageAlt: "Doctor consulting with a family in a community health clinic",
  },
  {
    slug: "it-companies-and-technology",
    title: "IT Companies & Technology",
    shortDescription:
      "Building community coding labs, rural digital literacy programs, and civic technology partnerships.",
    fullDescription:
      "Access to technology opens pathways to modern education and employment. BWP works to establish community coding labs, rural digital literacy programs, and civic technology partnerships.",
    objectives: [
      "Establish community coding labs and computer access centers",
      "Run rural digital literacy programs for youth",
      "Foster civic technology partnerships for local governance",
    ],
    categoryKeys: ["IT_INFRASTRUCTURE", "DIGITAL", "TECHNOLOGY"],
    imageUrl: "/images/figma/sector-it.png",
    imageAlt: "Young adults collaborating on laptops in a digital hub",
  },
  {
    slug: "entrepreneurship-and-business",
    title: "Entrepreneurship & Business",
    shortDescription:
      "Supporting women-led enterprises, vocational skill incubators, and fair market access for artisans.",
    fullDescription:
      "Long-term welfare enables families to stand on their own feet. BWP supports women-led micro-enterprises, vocational skill incubators, and fair market access for rural artisans.",
    objectives: [
      "Support women-led enterprises and self-help cooperatives",
      "Provide vocational skill incubators and mentorship",
      "Connect local artisans to fair, sustainable markets",
    ],
    categoryKeys: ["LIVELIHOOD", "ENTREPRENEURSHIP", "SKILL_DEVELOPMENT"],
    imageUrl: "/images/figma/sector-enterprise.png",
    imageAlt: "Female rural entrepreneur in her textile workshop",
  },
  {
    slug: "farming-and-agriculture",
    title: "Farming & Agriculture",
    shortDescription:
      "Funding solar irrigation, organic seed banks, soil conservation, and climate-resilient farming cooperatives.",
    fullDescription:
      "Many underserved communities live in rural agricultural regions. BWP funds solar drip irrigation, organic seed banks, soil conservation, and climate-resilient farming cooperatives.",
    objectives: [
      "Fund water-saving solar drip irrigation for smallholders",
      "Establish organic seed banks and soil conservation programs",
      "Strengthen climate-resilient farming cooperatives",
    ],
    categoryKeys: ["FARMING", "AGRICULTURE", "ENVIRONMENT"],
    imageUrl: "/images/figma/sector-farming.png",
    imageAlt: "Farmers tending sustainable green terraced farmland at sunrise",
  },
  {
    slug: "art-culture-and-monasteries",
    title: "Art, Culture & Monasteries",
    shortDescription:
      "Preserving living heritage, traditional crafts, monastic education centers, and community cultural spaces.",
    fullDescription:
      "Cultural identity strengthens community cohesion. BWP preserves living Buddhist heritage, traditional crafts, monastic education centers, daily annadaan, and welcoming community cultural spaces.",
    objectives: [
      "Preserve living heritage, traditional crafts, and monastic sites",
      "Support monastic education centers and daily nutrition kitchens",
      "Maintain peaceful community cultural and meditation spaces",
    ],
    categoryKeys: ["ART_CULTURE", "CULTURE", "ART", "MONASTERIES", "VIHAR", "FOOD_SEVA"],
    imageUrl: "/images/figma/sector-monasteries.png",
    imageAlt: "Historic monastery courtyard in warm morning sunlight",
  },
];

export const FEATURED_PROJECTS_FALLBACK: FeaturedProjectFallback[] = [
  {
    id: "proj-solar-classrooms",
    title: "Solar Digital Classrooms",
    category: "Education & Schools",
    filterKey: "Education",
    description:
      "Equipping 12 rural primary schools with solar power, tablets, and bilingual learning kits.",
    imageUrl: "/images/figma/project-solar.png",
    raisedLabel: "Verified Sync",
    goalLabel: "Active Program",
    progressPct: 75,
  },
  {
    id: "proj-maternal-health",
    title: "Mobile Maternal Health Unit",
    category: "Hospitals & Healthcare",
    filterKey: "Healthcare",
    description:
      "Bringing prenatal screenings, vaccinations, and pediatric care to 18 remote hill villages.",
    imageUrl: "/images/figma/project-maternal.png",
    raisedLabel: "Verified Sync",
    goalLabel: "Active Program",
    progressPct: 68,
  },
  {
    id: "proj-solar-irrigation",
    title: "Solar Drip Irrigation Co-op",
    category: "Farming & Agriculture",
    filterKey: "Agriculture",
    description:
      "Installing water-saving solar pumps for 45 smallholder farming families to secure year-round harvests.",
    imageUrl: "/images/figma/project-irrigation.png",
    raisedLabel: "Verified Sync",
    goalLabel: "Active Program",
    progressPct: 80,
  },
];

export const TESTIMONIALS: TestimonialItem[] = [
  {
    id: "t-1",
    quote:
      "Contributing ₹360 a year felt small, yet seeing our village school receive solar reading lamps made the collective impact unmistakable.",
    author: "Ananya Deshmukh",
    role: "Monthly Donor",
  },
  {
    id: "t-2",
    quote:
      "Having transparent fund utilization reports alongside local vihar and school initiatives gives our entire community confidence to participate.",
    author: "Rajesh Kamble",
    role: "Community Partner",
  },
  {
    id: "t-3",
    quote:
      "The ₹1 a day model makes structured welfare accessible to everyday families while supporting real grassroots development.",
    author: "Dr. Meera Sonawane",
    role: "Healthcare Volunteer",
  },
];

export const GALLERY_PHOTOS: GalleryPhoto[] = [
  {
    id: "gal-1",
    title: "Community Tree Planting & Schools",
    caption: "Community members, teachers, and children planting trees near a rural school.",
    category: "Education",
    imageUrl: "/images/figma/hero-community.png",
    aspect: "wide",
  },
  {
    id: "gal-2",
    title: "Collective Action Network",
    caption: "Volunteers and community educators collaborating around local development plans.",
    category: "Community & Healthcare",
    imageUrl: "/images/figma/about-collaborators.png",
    aspect: "square",
  },
  {
    id: "gal-3",
    title: "Rural Classroom Learning",
    caption: "Students learning together in a rural school classroom.",
    category: "Education",
    imageUrl: "/images/figma/sector-education.png",
    aspect: "square",
  },
  {
    id: "gal-4",
    title: "Primary Healthcare Outreach",
    caption: "Doctor consulting with a family in a community health clinic.",
    category: "Community & Healthcare",
    imageUrl: "/images/figma/sector-healthcare.png",
    aspect: "wide",
  },
  {
    id: "gal-5",
    title: "Digital Literacy Hub",
    caption: "Young adults collaborating on laptops in a community digital hub.",
    category: "Education",
    imageUrl: "/images/figma/sector-it.png",
    aspect: "square",
  },
  {
    id: "gal-6",
    title: "Women-Led Enterprise",
    caption: "Female rural entrepreneur in her textile workshop.",
    category: "Art & Culture",
    imageUrl: "/images/figma/sector-enterprise.png",
    aspect: "tall",
  },
  {
    id: "gal-7",
    title: "Sustainable Terraced Farming",
    caption: "Farmers tending sustainable green terraced farmland at sunrise.",
    category: "Agriculture & Nature",
    imageUrl: "/images/figma/sector-farming.png",
    aspect: "wide",
  },
  {
    id: "gal-8",
    title: "Monastery Courtyard & Heritage",
    caption: "Historic monastery courtyard in warm morning sunlight.",
    category: "Monasteries & Vihars",
    imageUrl: "/images/figma/sector-monasteries.png",
    aspect: "tall",
  },
  {
    id: "gal-9",
    title: "Solar Digital Classrooms",
    caption: "Equipping rural primary schools with solar power and digital learning kits.",
    category: "Education",
    imageUrl: "/images/figma/project-solar.png",
    aspect: "square",
  },
];

export function getCategoryFallbackImage(category: string): string {
  const normalized = category.toUpperCase();
  const match = CORE_PROGRAMS.find((p) =>
    p.categoryKeys.some((k) => normalized.includes(k))
  );
  return match?.imageUrl ?? HERO_MEDIA.imageUrl;
}
