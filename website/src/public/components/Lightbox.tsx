import { useEffect } from "react";
import type { GalleryPhoto } from "../types";
import { SmartImage } from "./SmartImage";

interface LightboxProps {
  photos: GalleryPhoto[];
  activeIndex: number | null;
  onClose: () => void;
  onChangeIndex: (nextIndex: number) => void;
}

export function Lightbox({
  photos,
  activeIndex,
  onClose,
  onChangeIndex,
}: LightboxProps) {
  useEffect(() => {
    if (activeIndex === null) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      if (e.key === "ArrowRight") onChangeIndex((activeIndex + 1) % photos.length);
      if (e.key === "ArrowLeft")
        onChangeIndex((activeIndex - 1 + photos.length) % photos.length);
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [activeIndex, photos.length, onClose, onChangeIndex]);

  if (activeIndex === null || !photos[activeIndex]) return null;
  const photo = photos[activeIndex];

  return (
    <div
      className="bwp-lightbox-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label={photo.title}
      onClick={onClose}
    >
      <div
        className="bwp-lightbox-dialog"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          type="button"
          className="bwp-lightbox-close"
          aria-label="Close photo preview"
          onClick={onClose}
        >
          &times;
        </button>

        <div className="bwp-lightbox-media">
          <SmartImage
            src={photo.imageUrl}
            alt={photo.title}
            loading="eager"
            className="bwp-lightbox-img"
          />
        </div>

        <div className="bwp-lightbox-footer">
          <div>
            <span className="bwp-badge">{photo.category}</span>
            <h3>{photo.title}</h3>
            <p>{photo.caption}</p>
          </div>
          <div className="bwp-lightbox-controls">
            <button
              type="button"
              className="bwp-btn bwp-btn-outline"
              onClick={() =>
                onChangeIndex((activeIndex - 1 + photos.length) % photos.length)
              }
            >
              Previous
            </button>
            <button
              type="button"
              className="bwp-btn bwp-btn-primary"
              onClick={() => onChangeIndex((activeIndex + 1) % photos.length)}
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
