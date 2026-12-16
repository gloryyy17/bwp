import { useState } from "react";
import { PageBanner } from "../components/PageBanner";
import { SmartImage } from "../components/SmartImage";
import { GALLERY_PHOTOS, HERO_MEDIA } from "../data/content";
import type { GalleryPhoto } from "../types";

interface GalleryPageProps {
  onOpenLightbox: (index: number, filteredPhotos?: GalleryPhoto[]) => void;
}

const CATEGORIES: GalleryPhoto["category"][] = [
  "All",
  "Education",
  "Monasteries & Vihars",
  "Community & Healthcare",
  "Agriculture & Nature",
  "Art & Culture",
];

export function GalleryPage({ onOpenLightbox }: GalleryPageProps) {
  const [selectedCategory, setSelectedCategory] =
    useState<GalleryPhoto["category"]>("All");

  const filtered =
    selectedCategory === "All"
      ? GALLERY_PHOTOS
      : GALLERY_PHOTOS.filter((p) => p.category === selectedCategory);

  return (
    <>
      <PageBanner
        eyebrow="Photo Gallery"
        title="Moments of Community and Change."
        subtitle="Visual stories from Buddhist heritage sites, community learning spaces, rural agriculture, and healthcare outreach."
        imageUrl={HERO_MEDIA.imageUrl}
        imageAlt={HERO_MEDIA.imageAlt}
      />

      <section className="bwp-section bwp-section-white">
        <div className="bwp-container">
          <div className="bwp-filter-bar" role="group" aria-label="Filter gallery by category">
            {CATEGORIES.map((cat) => (
              <button
                key={cat}
                type="button"
                className={`bwp-filter-btn ${selectedCategory === cat ? "active" : ""}`}
                onClick={() => setSelectedCategory(cat)}
              >
                {cat}
              </button>
            ))}
          </div>

          <div className="bwp-gallery-masonry">
            {filtered.map((photo, index) => (
              <button
                key={photo.id}
                type="button"
                className={`bwp-gallery-tile aspect-${photo.aspect}`}
                onClick={() => onOpenLightbox(index, filtered)}
                aria-label={`Open photo: ${photo.title}`}
              >
                <SmartImage src={photo.imageUrl} alt={photo.title} />
                <div className="bwp-gallery-caption">
                  <strong>{photo.title}</strong>
                  <span>{photo.category}</span>
                </div>
              </button>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
