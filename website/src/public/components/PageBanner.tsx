import { SmartImage } from "./SmartImage";

interface PageBannerProps {
  eyebrow: string;
  title: string;
  subtitle: string;
  imageUrl: string;
  imageAlt: string;
}

export function PageBanner({
  eyebrow,
  title,
  subtitle,
  imageUrl,
  imageAlt,
}: PageBannerProps) {
  return (
    <section className="bwp-page-banner">
      <SmartImage
        src={imageUrl}
        alt={imageAlt}
        loading="eager"
        className="bwp-page-banner-img"
      />
      <div className="bwp-page-banner-overlay" aria-hidden="true" />
      <div className="bwp-container">
        <div className="bwp-page-banner-inner">
          <span className="bwp-eyebrow" style={{ color: "#E8F3FC" }}>
            {eyebrow}
          </span>
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
      </div>
    </section>
  );
}
