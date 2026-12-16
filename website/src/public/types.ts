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

export interface InvolvementOption {
  id: string;
  title: string;
  description: string;
  ctaLabel: string;
  route: PublicRoute;
  imageUrl: string;
  imageAlt: string;
}
