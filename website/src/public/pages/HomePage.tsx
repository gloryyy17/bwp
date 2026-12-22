import { useEffect, useState } from "react";
import { formatPaiseToInr, type CauseItem, type TransparencySummary } from "../../types";
import { MicroGivingSection } from "../components/MicroGivingSection";
import { SmartImage } from "../components/SmartImage";
import {
  CORE_PROGRAMS,
  FEATURED_PROJECTS_FALLBACK,
  HERO_SLIDES,
  INTRO_MEDIA,
  TESTIMONIALS,
  getCategoryFallbackImage,
} from "../data/content";
import type { PublicRoute } from "../types";

interface HomePageProps {
  causes: CauseItem[];
  summary: TransparencySummary | null;
  loading: boolean;
  onNavigate: (route: PublicRoute) => void;
  onOpenLightbox: (index: number) => void;
}

export function HomePage({
  causes,
  summary,
  loading,
  onNavigate,
}: HomePageProps) {
  const [heroIndex, setHeroIndex] = useState(0);
  const [heroPaused, setHeroPaused] = useState(false);
  const [projectFilter, setProjectFilter] = useState<
    "All" | "Education" | "Healthcare" | "Agriculture"
  >("All");
  const [testimonialIndex, setTestimonialIndex] = useState(0);

  useEffect(() => {
    if (heroPaused) return;
    const timer = window.setInterval(() => {
      setHeroIndex((prev) => (prev + 1) % HERO_SLIDES.length);
    }, 4500);
    return () => window.clearInterval(timer);
  }, [heroPaused]);

  const totalCollected = summary?.total_collected_paise ?? 0;
  const totalUtilized = summary?.total_utilized_paise ?? 0;
  const totalRemaining = summary?.total_remaining_paise ?? 0;
  const activeCausesCount = causes.length;
  const verifiedReportsCount = summary?.recent_verified_reports.length ?? 0;

  const backendCategories = new Set(causes.map((c) => c.category.toUpperCase()));

  // Filter live causes or fallback projects
  const filteredCauses = causes.filter((c) => {
    if (projectFilter === "All") return true;
    const cat = c.category.toUpperCase();
    if (projectFilter === "Education") return cat.includes("EDU");
    if (projectFilter === "Healthcare") return cat.includes("HEALTH") || cat.includes("ELDER");
    if (projectFilter === "Agriculture") return cat.includes("FARM") || cat.includes("AGRI");
    return true;
  });

  const filteredFallback = FEATURED_PROJECTS_FALLBACK.filter(
    (p) => projectFilter === "All" || p.filterKey === projectFilter
  );

  const activeTestimonial = TESTIMONIALS[testimonialIndex] ?? TESTIMONIALS[0];

  const tickerItems =
    summary && summary.cause_breakdowns.length > 0
      ? summary.cause_breakdowns.map((b) => ({
          label: `${b.title}:`,
          value: formatPaiseToInr(b.collected_paise),
        }))
      : [
          { label: "Education & Schools:", value: "Active" },
          { label: "Hospitals & Healthcare:", value: "Active" },
          { label: "Farming & Agriculture:", value: "Active" },
          { label: "KYC-Verified Community Platform", value: "" },
        ];

  return (
    <>
      {/* SECTION A: HERO */}
      <section
        className="bwp-hero"
        aria-label="Hero"
        onMouseEnter={() => setHeroPaused(true)}
        onMouseLeave={() => setHeroPaused(false)}
      >
        {HERO_SLIDES.map((slide, idx) => (
          <SmartImage
            key={slide.caption}
            src={slide.imageUrl}
            alt={slide.imageAlt}
            loading="eager"
            className={`bwp-hero-bg bwp-hero-slide ${idx === heroIndex ? "is-active" : ""}`}
          />
        ))}
        <div className="bwp-hero-overlay" aria-hidden="true" />

        <div className="bwp-container bwp-hero-stack">
          {/* Floating Horizontal Fund-Collected Ticker */}
          <div className="bwp-ticker-bar">
            <div className="bwp-ticker-pill">
              <span>Total Funds Collected:</span>
              <strong>
                {summary
                  ? formatPaiseToInr(totalCollected)
                  : loading
                    ? "Syncing..."
                    : "Pending Sync"}
              </strong>
            </div>

            <div className="bwp-ticker-marquee">
              <div className="bwp-ticker-track">
                {[...tickerItems, ...tickerItems].map((item, idx) => (
                  <span key={`${item.label}-${idx}`} className="bwp-ticker-item">
                    <span className="bwp-ticker-dot" aria-hidden="true" />
                    <span>{item.label}</span>
                    {item.value && <strong>{item.value}</strong>}
                  </span>
                ))}
              </div>
            </div>

            <a
              href="/transparency"
              className="bwp-ticker-link"
              onClick={(e) => {
                e.preventDefault();
                onNavigate("/transparency");
              }}
            >
              View Report &rarr;
            </a>
          </div>

          {/* Hero Grid: Left Copy + Right Glassmorphic Stat Cards */}
          <div className="bwp-hero-grid">
            <div className="bwp-hero-content">
              <div className="bwp-hero-tag">
                <span className="bwp-hero-tag-dot" aria-hidden="true" />
                BWP Social Development Platform
              </div>
              <h1>Together, We Can Build a Better Tomorrow.</h1>
              <p className="bwp-hero-sub">
                One small contribution can create a meaningful difference. Join us in transforming
                communities through education, healthcare, agriculture, entrepreneurship and
                cultural development.
              </p>
              <div className="bwp-cta-row">
                <a
                  href="/donate"
                  className="bwp-btn bwp-btn-white"
                  onClick={(e) => {
                    e.preventDefault();
                    onNavigate("/donate");
                  }}
                >
                  Donate Now &rarr;
                </a>
                <a
                  href="#about"
                  className="bwp-btn bwp-btn-ghost-white"
                  onClick={(e) => {
                    e.preventDefault();
                    document.getElementById("about")?.scrollIntoView({ behavior: "smooth" });
                  }}
                >
                  Explore Our Mission &darr;
                </a>
              </div>
            </div>

            <div className="bwp-hero-stats-col">
              <article className="bwp-glass-card bwp-glass-card-lg">
                <div>
                  <div className="bwp-glass-eyebrow">Verified Platform Metric</div>
                  <div className="bwp-glass-value">
                    {summary ? formatPaiseToInr(totalCollected) : loading ? "..." : "6 Sectors"}
                  </div>
                  <div className="bwp-glass-label">
                    {summary
                      ? "Total Verified Funds Collected"
                      : "Communities Supported Across 6 Sectors"}
                  </div>
                </div>
                <div className="bwp-glass-icon" aria-hidden="true">
                  &#127963;
                </div>
              </article>

              <div className="bwp-glass-row">
                <article className="bwp-glass-card">
                  <div className="bwp-glass-eyebrow-muted">Micro-Giving Model</div>
                  <div className="bwp-glass-value-sm">₹1 / day</div>
                  <div className="bwp-glass-label">Accessible community giving</div>
                </article>
                <article className="bwp-glass-card">
                  <div className="bwp-glass-eyebrow-muted">Active Causes</div>
                  <div className="bwp-glass-value-sm">
                    {summary ? activeCausesCount : loading ? "..." : "6 Pillars"}
                  </div>
                  <div className="bwp-glass-label">KYC-reviewed welfare causes</div>
                </article>
              </div>
            </div>
          </div>

          <div className="bwp-hero-slide-controls" aria-label="Hero slideshow controls">
            <span className="bwp-hero-slide-caption">
              {HERO_SLIDES[heroIndex]?.caption}
            </span>
            <div className="bwp-hero-dots">
              {HERO_SLIDES.map((slide, idx) => (
                <button
                  key={slide.caption}
                  type="button"
                  className={`bwp-hero-dot ${idx === heroIndex ? "active" : ""}`}
                  aria-label={`Show slide ${idx + 1}: ${slide.caption}`}
                  onClick={() => setHeroIndex(idx)}
                />
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* SECTION B: ABOUT BWP */}
      <section className="bwp-section bwp-section-white" id="about">
        <div className="bwp-container">
          <div className="bwp-about-grid">
            <div className="bwp-about-photo-card">
              <SmartImage
                src={INTRO_MEDIA.imageUrl}
                alt={INTRO_MEDIA.imageAlt}
                className="bwp-about-photo"
              />
              <div className="bwp-about-photo-footer">
                <strong>Collective Action Network</strong>
                <span>EST. BWP</span>
              </div>
            </div>

            <div>
              <span className="bwp-eyebrow-plain">About BWP</span>
              <h2>Creating Change Through Collective Action.</h2>
              <p className="bwp-lead">
                BWP connects compassionate individuals, grassroots NGOs, schools, hospitals, and
                local enterprises on one transparent social development platform—turning everyday
                contributions into measurable community resilience.
              </p>

              <div className="bwp-quad-grid">
                <article className="bwp-quad-card">
                  <h3>About Us</h3>
                  <p>
                    A unified bridge between donors, volunteers, and verified grassroots
                    organizations driving sustainable regional welfare.
                  </p>
                </article>
                <article className="bwp-quad-card">
                  <h3>Our Mission</h3>
                  <p>
                    Make structured social giving accessible at ₹1 per day while empowering local
                    institutions with transparent funding.
                  </p>
                </article>
                <article className="bwp-quad-card">
                  <h3>Our Vision</h3>
                  <p>
                    Self-reliant villages, towns, and cities where quality schooling, healthcare,
                    livelihoods, and heritage thrive together.
                  </p>
                </article>
                <article className="bwp-quad-card">
                  <h3>Our Objectives</h3>
                  <p>
                    Channel micro-donations across six core development sectors and verified
                    community organizations for direct local execution.
                  </p>
                </article>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION C: OUR SIX DEVELOPMENT SECTORS */}
      <section className="bwp-section bwp-section-tint" id="sectors">
        <div className="bwp-container">
          <div className="bwp-section-header-row">
            <div className="bwp-section-header">
              <span className="bwp-eyebrow-plain">Six Pillars of Development</span>
              <h2>Our Six Development Sectors</h2>
              <p>
                Choose a sector to explore ongoing grassroots initiatives or direct your
                contribution where it matters most to you.
              </p>
            </div>
            <a
              href="/donate"
              className="bwp-btn bwp-btn-outline-white-bg"
              onClick={(e) => {
                e.preventDefault();
                onNavigate("/donate");
              }}
            >
              View Sector Donation Guide &rarr;
            </a>
          </div>

          <div className="bwp-sectors-grid">
            {CORE_PROGRAMS.map((sector) => {
              const hasActiveCause = sector.categoryKeys.some((k) => backendCategories.has(k));
              return (
                <article key={sector.slug} className="bwp-sector-card">
                  <div className="bwp-sector-img-wrap">
                    <SmartImage
                      src={sector.imageUrl}
                      alt={sector.imageAlt}
                      className="bwp-sector-img"
                    />
                  </div>
                  <div className="bwp-sector-body">
                    {hasActiveCause && (
                      <span className="bwp-badge" style={{ marginBottom: 8 }}>
                        Active Cause Live
                      </span>
                    )}
                    <h3>{sector.title}</h3>
                    <p>{sector.shortDescription}</p>
                  </div>
                  <div className="bwp-sector-footer">
                    <button
                      type="button"
                      className="bwp-btn bwp-btn-soft bwp-btn-sm"
                      onClick={() => onNavigate("/programs")}
                    >
                      Explore Sector
                    </button>
                    <button
                      type="button"
                      className="bwp-btn bwp-btn-primary bwp-btn-sm"
                      onClick={() => onNavigate("/donate")}
                    >
                      Donate to Sector &rarr;
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        </div>
      </section>

      {/* SECTION D: OUR DONATION CONCEPT (MICRO-GIVING) */}
      <MicroGivingSection onNavigate={onNavigate} />

      {/* SECTION E: DONATION IMPACT */}
      <section className="bwp-impact-banner" id="impact">
        <div className="bwp-container">
          <h2>
            Your Contribution
            <br />
            Creates Real Impact.
          </h2>

          <div className="bwp-impact-grid-5">
            <article className="bwp-impact-card">
              <div className="bwp-impact-value">
                {summary ? formatPaiseToInr(totalCollected) : loading ? "..." : "₹0"}
              </div>
              <div className="bwp-impact-label">Total Verified Donations</div>
              <div className="bwp-impact-bar">
                <div style={{ width: "80%" }} />
              </div>
            </article>

            <article className="bwp-impact-card">
              <div className="bwp-impact-value">
                {summary ? formatPaiseToInr(totalUtilized) : loading ? "..." : "₹0"}
              </div>
              <div className="bwp-impact-label">Total Funds Utilized</div>
              <div className="bwp-impact-bar">
                <div style={{ width: "75%" }} />
              </div>
            </article>

            <article className="bwp-impact-card">
              <div className="bwp-impact-value">
                {summary ? formatPaiseToInr(totalRemaining) : loading ? "..." : "₹0"}
              </div>
              <div className="bwp-impact-label">Available Welfare Balance</div>
              <div className="bwp-impact-bar">
                <div style={{ width: "83%" }} />
              </div>
            </article>

            <article className="bwp-impact-card">
              <div className="bwp-impact-value">
                {summary ? activeCausesCount : loading ? "..." : "0"}
              </div>
              <div className="bwp-impact-label">Active Welfare Causes</div>
              <div className="bwp-impact-bar">
                <div style={{ width: "70%" }} />
              </div>
            </article>

            <article className="bwp-impact-card">
              <div className="bwp-impact-value">
                {summary ? verifiedReportsCount : loading ? "..." : "0"}
              </div>
              <div className="bwp-impact-label">Verified Reports Published</div>
              <div className="bwp-impact-bar">
                <div style={{ width: "85%" }} />
              </div>
            </article>
          </div>
        </div>
      </section>

      {/* SECTION F: FEATURED SOCIAL PROJECTS */}
      <section className="bwp-section bwp-section-white" id="projects">
        <div className="bwp-container">
          <div className="bwp-section-header-row">
            <h2>Featured Social Projects</h2>
            <div className="bwp-filter-pills" role="group" aria-label="Filter projects by sector">
              {(["All", "Education", "Healthcare", "Agriculture"] as const).map((tab) => (
                <button
                  key={tab}
                  type="button"
                  className={`bwp-filter-pill ${projectFilter === tab ? "active" : ""}`}
                  onClick={() => setProjectFilter(tab)}
                >
                  {tab}
                </button>
              ))}
            </div>
          </div>

          {filteredCauses.length > 0 ? (
            <div className="bwp-projects-grid">
              {filteredCauses.slice(0, 3).map((cause) => {
                const pct =
                  cause.goal_paise > 0
                    ? Math.min(Math.round((cause.total_collected_paise * 100) / cause.goal_paise), 100)
                    : 0;
                return (
                  <article key={cause.id} className="bwp-project-card">
                    <SmartImage
                      src={cause.image_url || getCategoryFallbackImage(cause.category)}
                      fallbackSrc={getCategoryFallbackImage(cause.category)}
                      alt={cause.title}
                      className="bwp-project-img"
                    />
                    <div className="bwp-project-body">
                      <span className="bwp-badge">{cause.category_label || cause.category}</span>
                      <h3>{cause.title}</h3>
                      <p>{cause.description}</p>
                    </div>
                    <div className="bwp-project-footer">
                      <div className="bwp-project-metrics">
                        <span className="raised">
                          Raised: {formatPaiseToInr(cause.total_collected_paise)}
                        </span>
                        <span>Goal: {formatPaiseToInr(cause.goal_paise)}</span>
                      </div>
                      <div className="bwp-progress-track" aria-hidden="true">
                        <div className="bwp-progress-fill" style={{ width: `${pct}%` }} />
                      </div>
                      <button
                        type="button"
                        className="bwp-btn bwp-btn-primary"
                        style={{ width: "100%" }}
                        onClick={() => onNavigate("/donate")}
                      >
                        Donate Now
                      </button>
                    </div>
                  </article>
                );
              })}
            </div>
          ) : (
            <div className="bwp-projects-grid">
              {filteredFallback.map((proj) => (
                <article key={proj.id} className="bwp-project-card">
                  <SmartImage
                    src={proj.imageUrl}
                    alt={proj.title}
                    className="bwp-project-img"
                  />
                  <div className="bwp-project-body">
                    <span className="bwp-badge">{proj.category}</span>
                    <h3>{proj.title}</h3>
                    <p>{proj.description}</p>
                  </div>
                  <div className="bwp-project-footer">
                    <div className="bwp-project-metrics">
                      <span className="raised">{proj.raisedLabel}</span>
                      <span>{proj.goalLabel}</span>
                    </div>
                    <div className="bwp-progress-track" aria-hidden="true">
                      <div
                        className="bwp-progress-fill"
                        style={{ width: `${proj.progressPct}%` }}
                      />
                    </div>
                    <button
                      type="button"
                      className="bwp-btn bwp-btn-primary"
                      style={{ width: "100%" }}
                      onClick={() => onNavigate("/donate")}
                    >
                      Donate Now
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* SECTION G: ORGANIZATION REGISTRATION */}
      <section className="bwp-section bwp-section-tint" id="organizations">
        <div className="bwp-container">
          <div className="bwp-org-banner">
            <div>
              <span className="bwp-eyebrow-plain">
                For NGOs, Schools, Hospitals &amp; Enterprises
              </span>
              <h2>Are You an Organization Making a Difference?</h2>
              <p>
                Register your organization on BWP to showcase verified community projects, receive
                sector-aligned support, and collaborate with volunteers nationwide.
              </p>
            </div>
            <div className="bwp-org-cta">
              <button
                type="button"
                className="bwp-btn bwp-btn-primary"
                onClick={() => onNavigate("/contact")}
              >
                Register Your Organization
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION H: TESTIMONIALS */}
      <section className="bwp-section bwp-section-white" id="testimonials">
        <div className="bwp-container bwp-container-narrow">
          <div className="bwp-section-header-row">
            <h2>Stories from Donors &amp; Partners</h2>
            <div className="bwp-circle-nav">
              <button
                type="button"
                className="bwp-circle-btn"
                aria-label="Previous testimonial"
                onClick={() =>
                  setTestimonialIndex(
                    (prev) => (prev - 1 + TESTIMONIALS.length) % TESTIMONIALS.length
                  )
                }
              >
                &larr;
              </button>
              <button
                type="button"
                className="bwp-circle-btn"
                aria-label="Next testimonial"
                onClick={() =>
                  setTestimonialIndex((prev) => (prev + 1) % TESTIMONIALS.length)
                }
              >
                &rarr;
              </button>
            </div>
          </div>

          <article className="bwp-testimonial-card">
            <blockquote>&ldquo;{activeTestimonial.quote}&rdquo;</blockquote>
            <div className="bwp-testimonial-author">
              <strong>{activeTestimonial.author}</strong>
              <span>{activeTestimonial.role}</span>
            </div>
          </article>
        </div>
      </section>

      {/* SECTION I: FINAL CALL TO ACTION */}
      <section className="bwp-section bwp-section-tint" id="final-cta">
        <div className="bwp-container bwp-container-narrow bwp-final-cta">
          <h2>Be the Reason Someone&apos;s Tomorrow Is Better.</h2>
          <p className="bwp-lead">
            Whether you contribute ₹1 a day or volunteer your expertise, your involvement strengthens
            communities across all six development sectors.
          </p>
          <div className="bwp-cta-row" style={{ justifyContent: "center" }}>
            <a
              href="/donate"
              className="bwp-btn bwp-btn-primary"
              onClick={(e) => {
                e.preventDefault();
                onNavigate("/donate");
              }}
            >
              Make a Donation
            </a>
            <a
              href="/contact"
              className="bwp-btn bwp-btn-outline-white-bg"
              onClick={(e) => {
                e.preventDefault();
                onNavigate("/contact");
              }}
            >
              Become a Volunteer
            </a>
          </div>
        </div>
      </section>
    </>
  );
}
