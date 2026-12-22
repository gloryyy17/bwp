export type PublicRoute =
  | "/"
  | "/about"
  | "/programs"
  | "/impact"
  | "/transparency"
  | "/gallery"
  | "/contact"
  | "/donate";

export interface ProgramArea {
  slug: string;
  title: string;
  shortDescription: string;
  fullDescription: string;
  objectives: string[];
  categoryKeys: string[];
  imageUrl: string;
  imageAlt: string;
}

export interface GalleryPhoto {
  id: string;
  title: string;
  caption: string;
  category:
    | "All"
    | "Education"
    | "Monasteries & Vihars"
    | "Community & Healthcare"
    | "Agriculture & Nature"
    | "Art & Culture";
  imageUrl: string;
  aspect: "tall" | "wide" | "square";
}

export interface FeaturedProjectFallback {
  id: string;
  title: string;
  category: string;
  filterKey: "Education" | "Healthcare" | "Agriculture";
  description: string;
  imageUrl: string;
  raisedLabel: string;
  goalLabel: string;
  progressPct: number;
}

export interface TestimonialItem {
  id: string;
  quote: string;
  author: string;
  role: string;
}
