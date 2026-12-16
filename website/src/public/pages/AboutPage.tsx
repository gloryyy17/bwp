import { PageBanner } from "../components/PageBanner";
import { SmartImage } from "../components/SmartImage";
import { HERO_MEDIA, INTRO_MEDIA, MISSION_VISION_MEDIA } from "../data/content";
import type { PublicRoute } from "../types";

interface AboutPageProps {
  onNavigate: (route: PublicRoute) => void;
}

export function AboutPage({ onNavigate }: AboutPageProps) {
  return (
    <>
      <PageBanner
        eyebrow="About Us"
        title="Compassion, Community, and Long-Term Welfare."
        subtitle="Buddhist Welfare Program (BWP) is a community-oriented welfare initiative focused on education, healthcare, cultural development, and sustainable living."
        imageUrl={HERO_MEDIA.imageUrl}
        imageAlt={HERO_MEDIA.imageAlt}
      />

      <section className="bwp-section bwp-section-white">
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
              <span className="bwp-eyebrow">Who We Are</span>
              <h2>A Structured Welfare Initiative Built on Trust.</h2>
              <p className="bwp-lead">
                BWP (Buddhist Welfare Program) is a referral-based, KYC-verified welfare donation
                platform intended to support approved welfare initiatives, particularly within
                underserved and rural Buddhist communities in India.
              </p>
              <p>
                BWP is not simply a donation collection organization. It is a community-oriented
                welfare initiative designed around long-term development—giving community members
                a structured way to contribute toward vetted causes and access transparent information
                about fundraising and fund utilization.
              </p>
              <div className="bwp-cta-row">
                <a
                  href="/programs"
                  className="bwp-btn bwp-btn-primary"
                  onClick={(e) => {
                    e.preventDefault();
                    onNavigate("/programs");
                  }}
                >
                  Explore Our Programs
                </a>
                <a
                  href="/transparency"
                  className="bwp-btn bwp-btn-outline"
                  onClick={(e) => {
                    e.preventDefault();
                    onNavigate("/transparency");
                  }}
                >
                  View Fund Transparency
                </a>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="bwp-section bwp-section-tint">
        <div className="bwp-container">
          <div className="bwp-section-header">
            <span className="bwp-eyebrow">Core Values</span>
            <h2>Principles That Guide Every Initiative.</h2>
          </div>

          <div className="bwp-values-grid">
            <article className="bwp-value-card">
              <h3>Compassion in Action (Karuna)</h3>
              <p>
                Every program—from rural schools and healthcare camps to vihar care—is rooted in
                dignified service for underserved families and elders.
              </p>
            </article>
            <article className="bwp-value-card">
              <h3>Public Financial Clarity</h3>
              <p>
                Aggregate collected, utilized, and remaining balances are published openly alongside
                verified utilization reports while protecting donor privacy.
              </p>
            </article>
            <article className="bwp-value-card">
              <h3>KYC &amp; Referral Integrity</h3>
              <p>
                Donor onboarding uses referral verification and KYC review so participation remains
                authentic, accountable, and compliant.
              </p>
            </article>
          </div>
        </div>
      </section>

      <section className="bwp-section bwp-section-white">
        <div className="bwp-container">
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
                <h3>Connecting Community Generosity to Verified Development</h3>
                <p>
                  To establish a transparent, community-driven welfare ecosystem where every
                  contribution supports approved initiatives in education, digital access,
                  healthcare, agriculture, vihar upkeep, and sustainable livelihoods.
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
                <h3>Self-Reliant, Educated, and Resilient Communities</h3>
                <p>
                  To nurture thriving rural and underserved Buddhist communities where children have
                  educational opportunity, elders receive compassionate care, and local culture
                  flourishes alongside modern skills.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
