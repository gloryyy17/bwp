import { useEffect, useState } from "react";
import { formatPaiseToInr, type CauseItem, type TransparencySummary } from "../../types";
import { MicroGivingSection } from "../components/MicroGivingSection";
import { SmartImage } from "../components/SmartImage";
import { TransparencySection } from "../components/TransparencySection";
import {
  CORE_PROGRAMS,
  DONATION_BANNER_MEDIA,
  GALLERY_PHOTOS,
  GET_INVOLVED_OPTIONS,
  HERO_SLIDES,
  INTRO_MEDIA,
  MISSION_VISION_MEDIA,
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
  onOpenLightbox,
}: HomePageProps) {
  const [heroIndex, setHeroIndex] = useState(0);
  const [heroPaused, setHeroPaused] = useState(false);

  useEffect(() => {
    if (heroPaused) return;
    const timer = window.setInterval(() => {
      setHeroIndex((prev) => (prev + 1) % HERO_SLIDES.length);
    }, 3500);
    return () => window.clearInterval(timer);
  }, [heroPaused]);

  const totalCollected = summary?.total_collected_paise ?? 0;
  const totalUtilized = summary?.total_utilized_paise ?? 0;
  const activeCausesCount = causes.length;
  const verifiedReportsCount = summary?.recent_verified_reports.length ?? 0;

  // Dynamic category count from backend causes + core program areas
  const backendCategories = new Set(causes.map((c) => c.category.toUpperCase()));
  const featuredCauses = causes.slice(0, 5);
  const homeGallery = GALLERY_PHOTOS.slice(0, 6);

  return (
    <>
      {/* SECTION 2: HERO EXPERIENCE (Seamless Cross-Fade Slideshow) */}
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
        <div className="bwp-container">
          <div className="bwp-hero-content">
            <div className="bwp-hero-tag">
              <span className="bwp-hero-tag-dot" aria-hidden="true" />
              Buddhist Welfare Program &bull; Community Welfare Platform
            </div>
            <h1>Together, We Build a Better Tomorrow.</h1>
            <p className="bwp-hero-sub">
              Empowering communities through education, welfare, cultural development and
              sustainable initiatives.
            </p>
            <div className="bwp-cta-row">
              <a
                href="/programs"
                className="bwp-btn bwp-btn-white"
                onClick={(e) => {
                  e.preventDefault();
                  onNavigate("/programs");
                }}
              >
                Explore Our Work
              </a>
              <a
                href="/donate"
                className="bwp-btn bwp-btn-ghost-white"
                onClick={(e) => {
                  e.preventDefault();
                  onNavigate("/donate");
                }}
              >
                Support Our Mission
              </a>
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

      {/* SECTION 3: INTRODUCTION TO BWP */}
      <section className="bwp-section bwp-section-white" id="about">
        <div className="bwp-container">
          <div className="bwp-intro-grid">
            <div className="bwp-intro-media">
              <SmartImage
                src={INTRO_MEDIA.imageUrl}
                alt={INTRO_MEDIA.imageAlt}
                className="bwp-intro-img"
              />
            </div>

            <div>
              <span className="bwp-eyebrow">About Buddhist Welfare Program</span>
              <h2>Building Stronger Communities Through Collective Action.</h2>
              <p className="bwp-lead">
                Buddhist Welfare Program (BWP) is a referral-based, KYC-verified welfare donation
                platform built to support approved community development initiatives, particularly
                within underserved and rural Buddhist communities across India.
              </p>
              <p>
                Rather than functioning solely as a donation collection channel, BWP is a structured,
                community-oriented initiative focused on long-term progress—connecting verified
                community members with transparent fundraising and public fund utilization records.
              </p>

              <div className="bwp-intro-pillars">
                <div className="bwp-intro-pillar">
                  <strong>Community-Led Welfare</strong>
                  <span>Long-term development across education, health, and livelihoods.</span>
                </div>
                <div className="bwp-intro-pillar">
                  <strong>Verified Accountability</strong>
                  <span>KYC-reviewed participation and public aggregate fund reporting.</span>
                </div>
              </div>

              <div className="bwp-cta-row">
                <a
                  href="/about"
                  className="bwp-btn bwp-btn-primary"
                  onClick={(e) => {
                    e.preventDefault();
                    onNavigate("/about");
                  }}
                >
                  Learn More About BWP
                </a>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 4: OUR CORE PROGRAMS */}
      <section className="bwp-section" id="programs">
        <div className="bwp-container">
          <div className="bwp-section-header-row">
            <div className="bwp-section-header">
              <span className="bwp-eyebrow">Our Core Programs</span>
              <h2>Creating Change Across Multiple Areas.</h2>
              <p>
                Eight interconnected pillars supporting education, digital access, healthcare,
                sustainable agriculture, cultural heritage, and vihar communities.
              </p>
            </div>
            <a
              href="/programs"
              className="bwp-btn bwp-btn-outline"
              onClick={(e) => {
                e.preventDefault();
                onNavigate("/programs");
              }}
            >
              View All Programs
            </a>
          </div>

          <div className="bwp-programs-grid">
            {CORE_PROGRAMS.map((program) => {
              const hasActiveBackendCause = program.categoryKeys.some((k) =>
                backendCategories.has(k)
              );
              return (
                <article key={program.slug} className="bwp-program-card">
                  <div className="bwp-program-img-wrap">
                    <SmartImage
                      src={program.imageUrl}
                      alt={program.imageAlt}
                      className="bwp-program-img"
                    />
                  </div>
                  <div className="bwp-program-body">
                    {hasActiveBackendCause && (
                      <span className="bwp-badge" style={{ alignSelf: "flex-start", marginBottom: 8 }}>
                        Active Cause Live
                      </span>
                    )}
                    <h3>{program.title}</h3>
                    <p>{program.shortDescription}</p>
                    <button
                      type="button"
                      className="bwp-text-link"
                      onClick={() => onNavigate("/programs")}
                    >
                      Explore Program &rarr;
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        </div>
      </section>

      {/* SECTION 5: OUR MISSION AND VISION */}
      <section className="bwp-section bwp-section-tint" id="mission-vision">
        <div className="bwp-container">
          <div className="bwp-section-header">
            <span className="bwp-eyebrow">Purpose &amp; Direction</span>
            <h2>Guided by Compassion and Long-Term Stewardship.</h2>
          </div>

          <div className="bwp-mv-stack">
            <div className="bwp-mv-row">
              <div className="bwp-mv-media">
                <SmartImage
                  src={MISSION_VISION_MEDIA.missionUrl}
                  alt={MISSION_VISION_MEDIA.missionAlt}
                  className="bwp-mv-img"
                />
              </div>
              <div className="bwp-mv-content">
                <span className="bwp-eyebrow">Our Mission</span>
                <h3>Dignified Community Welfare Through Structured Support</h3>
                <p>
                  To create a trustworthy, referral-based and KYC-verified platform that channels
                  community contributions toward approved initiatives in education, healthcare,
                  digital access, agriculture, and vihar support—while keeping fund utilization open
                  to public inspection.
                </p>
              </div>
            </div>

            <div className="bwp-mv-row bwp-mv-row-reverse">
              <div className="bwp-mv-media">
                <SmartImage
                  src={MISSION_VISION_MEDIA.visionUrl}
                  alt={MISSION_VISION_MEDIA.visionAlt}
                  className="bwp-mv-img"
                />
              </div>
              <div className="bwp-mv-content">
                <span className="bwp-eyebrow">Our Vision</span>
                <h3>Empowered, Educated, and Sustainable Communities</h3>
                <p>
                  To see rural and underserved Buddhist communities thrive with equitable access to
                  modern schools, technology, healthcare, cultural preservation, and self-reliant
                  livelihoods built on collective solidarity.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 6: OUR IMPACT */}
      <section className="bwp-impact-banner" id="impact">
        <div className="bwp-container">
          <span className="bwp-eyebrow">Our Impact</span>
          <h2>Every Contribution Moves Us Forward.</h2>
          <p className="bwp-lead" style={{ maxWidth: 680 }}>
            All figures below reflect verified data from the BWP platform. When live backend totals
            are unavailable, verified placeholders are shown without estimated or fabricated numbers.
          </p>

          <div className="bwp-impact-grid">
            <div className="bwp-impact-card">
              <div className="bwp-impact-value">
                {summary ? formatPaiseToInr(totalCollected) : loading ? "Syncing..." : "Pending Sync"}
              </div>
              <div className="bwp-impact-label">Total Funds Collected</div>
              <div className="bwp-impact-sub">Verified completed payments</div>
            </div>

            <div className="bwp-impact-card">
              <div className="bwp-impact-value">
                {summary ? formatPaiseToInr(totalUtilized) : loading ? "Syncing..." : "Pending Sync"}
              </div>
              <div className="bwp-impact-label">Total Funds Utilized</div>
              <div className="bwp-impact-sub">Verified expenditure reports</div>
            </div>

            <div className="bwp-impact-card">
              <div className="bwp-impact-value">
                {causes.length > 0 ? activeCausesCount : loading ? "..." : "8 Areas"}
              </div>
              <div className="bwp-impact-label">Active Welfare Causes</div>
              <div className="bwp-impact-sub">
                {causes.length > 0 ? "Live approved causes" : "Core program categories"}
              </div>
            </div>

            <div className="bwp-impact-card">
              <div className="bwp-impact-value">
                {summary ? verifiedReportsCount : loading ? "..." : "Verified"}
              </div>
              <div className="bwp-impact-label">Supported Initiatives</div>
              <div className="bwp-impact-sub">Published utilization reports</div>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 7: FUND TRANSPARENCY */}
      <section className="bwp-section bwp-section-white" id="transparency">
        <div className="bwp-container">
          <div className="bwp-section-header">
            <span className="bwp-eyebrow">Fund Transparency</span>
            <h2>Open Financial Accountability.</h2>
            <p>
              Track aggregate verified collections, utilization, and available balances across
              approved welfare causes.
            </p>
          </div>

          <TransparencySection
            summary={summary}
            loading={loading}
            compact
            onViewFullReport={() => onNavigate("/transparency")}
          />
        </div>
      </section>

      {/* SECTION 8: FEATURED INITIATIVES */}
      <section className="bwp-section" id="initiatives">
        <div className="bwp-container">
          <div className="bwp-section-header-row">
            <div className="bwp-section-header">
              <span className="bwp-eyebrow">Featured Initiatives</span>
              <h2>Where Your Support Makes a Difference.</h2>
              <p>
                Approved welfare initiatives currently active on the BWP platform.
              </p>
            </div>
            <a
              href="/programs"
              className="bwp-btn bwp-btn-outline"
              onClick={(e) => {
                e.preventDefault();
                onNavigate("/programs");
              }}
            >
              Explore All Initiatives
            </a>
          </div>

          {featuredCauses.length > 0 ? (
            <div className="bwp-initiatives-grid">
              {featuredCauses.map((cause, idx) => {
                const isWide = idx < 2;
                const pct =
                  cause.goal_paise > 0
                    ? Math.min(Math.round((cause.total_collected_paise * 100) / cause.goal_paise), 100)
                    : 0;
                return (
                  <article
                    key={cause.id}
                    className={`bwp-initiative-card ${isWide ? "featured-wide" : ""}`}
                  >
                    <SmartImage
                      src={cause.image_url || getCategoryFallbackImage(cause.category)}
                      fallbackSrc={getCategoryFallbackImage(cause.category)}
                      alt={cause.title}
                      className="bwp-initiative-img"
                    />
                    <div className="bwp-initiative-body">
                      <span className="bwp-badge" style={{ alignSelf: "flex-start" }}>
                        {cause.category_label || cause.category}
                      </span>
                      <h3>{cause.title}</h3>
                      <p>{cause.description}</p>
                      <div className="bwp-initiative-progress">
                        <div className="bwp-progress-track" aria-hidden="true">
                          <div className="bwp-progress-fill" style={{ width: `${pct}%` }} />
                        </div>
                        <div className="bwp-initiative-metrics">
                          <span>Raised: {formatPaiseToInr(cause.total_collected_paise)}</span>
                          <span>Goal: {formatPaiseToInr(cause.goal_paise)}</span>
                        </div>
                      </div>
                      <button
                        type="button"
                        className="bwp-btn bwp-btn-outline bwp-btn-sm"
                        style={{ alignSelf: "flex-start" }}
                        onClick={() => onNavigate("/programs")}
                      >
                        Learn More
                      </button>
                    </div>
                  </article>
                );
              })}
            </div>
          ) : (
            <div className="bwp-initiatives-grid">
              {CORE_PROGRAMS.slice(0, 5).map((prog, idx) => (
                <article
                  key={prog.slug}
                  className={`bwp-initiative-card ${idx < 2 ? "featured-wide" : ""}`}
                >
                  <SmartImage
                    src={prog.imageUrl}
                    alt={prog.imageAlt}
                    className="bwp-initiative-img"
                  />
                  <div className="bwp-initiative-body">
                    <span className="bwp-badge" style={{ alignSelf: "flex-start" }}>
                      Program Focus
                    </span>
                    <h3>{prog.title}</h3>
                    <p>{prog.shortDescription}</p>
                    <button
                      type="button"
                      className="bwp-btn bwp-btn-outline bwp-btn-sm"
                      style={{ alignSelf: "flex-start" }}
                      onClick={() => onNavigate("/programs")}
                    >
                      Learn More
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* SECTION 9: MICRO-GIVING CAMPAIGN */}
      <MicroGivingSection onNavigate={onNavigate} />

      {/* SECTION 10: GALLERY */}
      <section className="bwp-section bwp-section-white" id="gallery">
        <div className="bwp-container">
          <div className="bwp-section-header-row">
            <div className="bwp-section-header">
              <span className="bwp-eyebrow">Visual Stories</span>
              <h2>Moments of Community and Change.</h2>
              <p>
                Highlights of Buddhist heritage, community education, healthcare outreach, and
                sustainable rural development.
              </p>
            </div>
            <a
              href="/gallery"
              className="bwp-btn bwp-btn-outline"
              onClick={(e) => {
                e.preventDefault();
                onNavigate("/gallery");
              }}
            >
              View All Photos
            </a>
          </div>

          <div className="bwp-marquee-wrap" aria-label="Continuous community photo reel">
            <div className="bwp-marquee-track">
              {[...GALLERY_PHOTOS, ...GALLERY_PHOTOS].map((photo, i) => (
                <button
                  key={`${photo.id}-${i}`}
                  type="button"
                  className="bwp-marquee-item"
                  onClick={() => onOpenLightbox(i % GALLERY_PHOTOS.length)}
                  aria-label={`View ${photo.title}`}
                >
                  <SmartImage src={photo.imageUrl} alt={photo.title} />
                  <span>{photo.title}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="bwp-gallery-masonry bwp-reveal">
            {homeGallery.map((photo, index) => (
              <button
                key={photo.id}
                type="button"
                className={`bwp-gallery-tile aspect-${photo.aspect}`}
                onClick={() => onOpenLightbox(index)}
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

      {/* SECTION 11: GET INVOLVED */}
      <section className="bwp-section" id="get-involved">
        <div className="bwp-container">
          <div className="bwp-section-header">
            <span className="bwp-eyebrow">Get Involved</span>
            <h2>Be a Part of the Change.</h2>
            <p>
              Whether you contribute through the verified donor platform, volunteer on the ground,
              or partner institutionally, your participation strengthens communities.
            </p>
          </div>

          <div className="bwp-involve-grid">
            {GET_INVOLVED_OPTIONS.map((opt) => (
              <article key={opt.id} className="bwp-involve-card">
                <SmartImage
                  src={opt.imageUrl}
                  alt={opt.imageAlt}
                  className="bwp-involve-img"
                />
                <div className="bwp-involve-body">
                  <h3>{opt.title}</h3>
                  <p>{opt.description}</p>
                  <button
                    type="button"
                    className="bwp-btn bwp-btn-primary"
                    style={{ alignSelf: "flex-start" }}
                    onClick={() => onNavigate(opt.route)}
                  >
                    {opt.ctaLabel}
                  </button>
                </div>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* SECTION 12: DONATION BANNER */}
      <section className="bwp-donation-banner" aria-label="Support BWP">
        <SmartImage
          src={DONATION_BANNER_MEDIA.imageUrl}
          alt={DONATION_BANNER_MEDIA.imageAlt}
          className="bwp-donation-banner-bg"
        />
        <div className="bwp-donation-banner-overlay" aria-hidden="true" />
        <div className="bwp-container">
          <div className="bwp-donation-banner-content">
            <h2>Your Support Can Help Build a Stronger Future.</h2>
            <p>
              Join us in supporting education, community welfare and sustainable development
              initiatives through our transparent, KYC-verified donation journey.
            </p>
            <a
              href="/donate"
              className="bwp-btn bwp-btn-white"
              onClick={(e) => {
                e.preventDefault();
                onNavigate("/donate");
              }}
            >
              DONATE NOW
            </a>
          </div>
        </div>
      </section>

      {/* SECTION 13: CONTACT STRIP */}
      <section className="bwp-section bwp-section-tint" id="contact-preview">
        <div className="bwp-container">
          <div className="bwp-contact-strip">
            <div>
              <span className="bwp-eyebrow">Reach Out</span>
              <h2>Connect With Buddhist Welfare Program.</h2>
              <p>
                Have questions about our welfare programs, donor KYC onboarding, or community
                partnerships? Our team is here to assist.
              </p>
              <a
                href="/contact"
                className="bwp-btn bwp-btn-primary"
                onClick={(e) => {
                  e.preventDefault();
                  onNavigate("/contact");
                }}
              >
                Contact Us
              </a>
            </div>

            <div className="bwp-contact-meta-grid">
              <div className="bwp-contact-box">
                <strong>Email</strong>
                <a href="mailto:contact@buddhistwelfareprogram.org">
                  contact@buddhistwelfareprogram.org
                </a>
              </div>
              <div className="bwp-contact-box">
                <strong>Focus Region</strong>
                <span>Underserved &amp; Rural Communities, India</span>
              </div>
              <div className="bwp-contact-box">
                <strong>Donor Access</strong>
                <span>Referral-Based &amp; KYC-Verified Mobile App</span>
              </div>
              <div className="bwp-contact-box">
                <strong>Public Accountability</strong>
                <span>Aggregate Ledger &amp; Utilization Reports</span>
              </div>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
