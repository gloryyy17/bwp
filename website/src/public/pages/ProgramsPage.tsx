import { useState } from "react";
import { formatPaiseToInr, type CauseItem } from "../../types";
import { PageBanner } from "../components/PageBanner";
import { SmartImage } from "../components/SmartImage";
import {
  CORE_PROGRAMS,
  DONATION_BANNER_MEDIA,
  getCategoryFallbackImage,
} from "../data/content";
import type { PublicRoute } from "../types";

interface ProgramsPageProps {
  causes: CauseItem[];
  loading: boolean;
  onNavigate: (route: PublicRoute) => void;
}

export function ProgramsPage({ causes, loading, onNavigate }: ProgramsPageProps) {
  const [selectedSlug, setSelectedSlug] = useState<string>(CORE_PROGRAMS[0].slug);

  const selectedProgram =
    CORE_PROGRAMS.find((p) => p.slug === selectedSlug) ?? CORE_PROGRAMS[0];

  const matchingCauses = causes.filter((c) =>
    selectedProgram.categoryKeys.some((k) => c.category.toUpperCase().includes(k))
  );

  return (
    <>
      <PageBanner
        eyebrow="Our Programs"
        title="Eight Pillars of Community Development."
        subtitle="Explore BWP's primary areas of work—from schools and IT access to healthcare, sustainable farming, and vihar support."
        imageUrl={DONATION_BANNER_MEDIA.imageUrl}
        imageAlt={DONATION_BANNER_MEDIA.imageAlt}
      />

      <section className="bwp-section bwp-section-white">
        <div className="bwp-container">
          <div className="bwp-section-header">
            <span className="bwp-eyebrow">Program Directory</span>
            <h2>Select a Program Area to Inspect Details</h2>
            <p>
              Click any program card below to view its objectives and any currently active
              backend-managed welfare initiatives in that area.
            </p>
          </div>

          <div className="bwp-programs-grid">
            {CORE_PROGRAMS.map((program) => {
              const isSelected = program.slug === selectedProgram.slug;
              return (
                <article
                  key={program.slug}
                  className="bwp-program-card"
                  style={
                    isSelected
                      ? { borderColor: "#2878B9", boxShadow: "0 0 0 2px rgba(40,120,185,0.25)" }
                      : undefined
                  }
                >
                  <div className="bwp-program-img-wrap">
                    <SmartImage
                      src={program.imageUrl}
                      alt={program.imageAlt}
                      className="bwp-program-img"
                    />
                  </div>
                  <div className="bwp-program-body">
                    <h3>{program.title}</h3>
                    <p>{program.shortDescription}</p>
                    <button
                      type="button"
                      className="bwp-text-link"
                      onClick={() => setSelectedSlug(program.slug)}
                    >
                      {isSelected ? "Viewing Program Details" : "View Program Details →"}
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        </div>
      </section>

      <section className="bwp-section bwp-section-tint">
        <div className="bwp-container">
          <div className="bwp-intro-grid">
            <div className="bwp-intro-media">
              <SmartImage
                src={selectedProgram.imageUrl}
                alt={selectedProgram.imageAlt}
                className="bwp-intro-img"
              />
            </div>

            <div>
              <span className="bwp-eyebrow">Program Focus</span>
              <h2>{selectedProgram.title}</h2>
              <p className="bwp-lead">{selectedProgram.fullDescription}</p>
              <ul style={{ paddingLeft: 20, color: "#12263A", marginBottom: 24 }}>
                {selectedProgram.objectives.map((obj) => (
                  <li key={obj} style={{ marginBottom: 8 }}>
                    {obj}
                  </li>
                ))}
              </ul>
              <a
                href="/donate"
                className="bwp-btn bwp-btn-primary"
                onClick={(e) => {
                  e.preventDefault();
                  onNavigate("/donate");
                }}
              >
                Support {selectedProgram.title}
              </a>
            </div>
          </div>

          <div style={{ marginTop: 48 }}>
            <h3>
              Active Initiatives in {selectedProgram.title} ({matchingCauses.length})
            </h3>
            {matchingCauses.length > 0 ? (
              <div className="bwp-involve-grid" style={{ marginTop: 20 }}>
                {matchingCauses.map((cause) => {
                  const pct =
                    cause.goal_paise > 0
                      ? Math.min(Math.round((cause.total_collected_paise * 100) / cause.goal_paise), 100)
                      : 0;
                  return (
                    <article key={cause.id} className="bwp-involve-card">
                      <SmartImage
                        src={cause.image_url || getCategoryFallbackImage(cause.category)}
                        fallbackSrc={getCategoryFallbackImage(cause.category)}
                        alt={cause.title}
                        className="bwp-involve-img"
                      />
                      <div className="bwp-involve-body">
                        <span className="bwp-badge" style={{ alignSelf: "flex-start" }}>
                          {cause.category_label || cause.category}
                        </span>
                        <h3 style={{ marginTop: 10 }}>{cause.title}</h3>
                        <p>{cause.description}</p>
                        <div className="bwp-progress-track" aria-hidden="true">
                          <div className="bwp-progress-fill" style={{ width: `${pct}%` }} />
                        </div>
                        <div className="bwp-initiative-metrics" style={{ marginBottom: 14 }}>
                          <span>Raised: {formatPaiseToInr(cause.total_collected_paise)}</span>
                          <span>Goal: {formatPaiseToInr(cause.goal_paise)}</span>
                        </div>
                        <button
                          type="button"
                          className="bwp-btn bwp-btn-primary bwp-btn-sm"
                          style={{ alignSelf: "flex-start" }}
                          onClick={() => onNavigate("/donate")}
                        >
                          Contribute via Donor App
                        </button>
                      </div>
                    </article>
                  );
                })}
              </div>
            ) : (
              <div className="bwp-empty-state" style={{ marginTop: 14 }}>
                {loading
                  ? "Checking live causes from the backend..."
                  : "No live causes are currently listed under this specific category filter, or the backend API is offline."}
              </div>
            )}
          </div>
        </div>
      </section>
    </>
  );
}
