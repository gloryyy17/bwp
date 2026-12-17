import { formatPaiseToInr, type CauseItem } from "../../types";
import { PageBanner } from "../components/PageBanner";
import { SmartImage } from "../components/SmartImage";
import { DONATION_BANNER_MEDIA, getCategoryFallbackImage } from "../data/content";
import type { PublicRoute } from "../types";

interface DonatePageProps {
  causes: CauseItem[];
  loading: boolean;
  onNavigate: (route: PublicRoute) => void;
}

export function DonatePage({ causes, loading, onNavigate }: DonatePageProps) {
  return (
    <>
      <PageBanner
        eyebrow="Support BWP"
        title="Transparent, Verified Community Giving."
        subtitle="Understand how BWP's referral-based, KYC-verified donation workflow works and explore active welfare causes."
        imageUrl={DONATION_BANNER_MEDIA.imageUrl}
        imageAlt={DONATION_BANNER_MEDIA.imageAlt}
      />

      <section className="bwp-section bwp-section-white">
        <div className="bwp-container">
          <div className="bwp-section-header">
            <span className="bwp-eyebrow">How Donations Work</span>
            <h2>Four Steps to Contribute Safely</h2>
            <p>
              To maintain regulatory compliance and community trust, all donations are processed
              inside the approved BWP Donor Mobile Application after referral and KYC verification.
            </p>
          </div>

          <div className="bwp-steps-grid">
            <div className="bwp-step-card">
              <span className="bwp-step-num">1</span>
              <h3>Receive Referral</h3>
              <p>
                Obtain an authorized referral code from an existing verified BWP member or
                administrator.
              </p>
            </div>
            <div className="bwp-step-card">
              <span className="bwp-step-num">2</span>
              <h3>Complete KYC Review</h3>
              <p>
                Submit your KYC details in the BWP Donor Mobile App for secure admin/reviewer
                approval.
              </p>
            </div>
            <div className="bwp-step-card">
              <span className="bwp-step-num">3</span>
              <h3>Select Welfare Cause</h3>
              <p>
                Choose one or more active causes—or participate in the ₹1/day community micro-giving
                plan equivalent.
              </p>
            </div>
            <div className="bwp-step-card">
              <span className="bwp-step-num">4</span>
              <h3>Verified Receipt &amp; Ledger</h3>
              <p>
                Complete payment via approved UPI/payment gateway and track aggregate utilization
                publicly.
              </p>
            </div>
          </div>

          <div className="bwp-privacy-notice" style={{ marginTop: 28 }}>
            <strong>Eligibility &amp; Payment Controls:</strong> This public website does not
            bypass referral or KYC eligibility checks. To complete a donation, please sign in to the
            official BWP Donor Mobile Application. Need assistance obtaining a referral or completing
            KYC?{" "}
            <a
              href="/contact"
              onClick={(e) => {
                e.preventDefault();
                onNavigate("/contact");
              }}
            >
              Contact our support team
            </a>
            .
          </div>
        </div>
      </section>

      <section className="bwp-section bwp-section-tint">
        <div className="bwp-container">
          <div className="bwp-section-header">
            <span className="bwp-eyebrow">Active Causes</span>
            <h2>Approved Welfare Causes Open for Support</h2>
          </div>

          {causes.length > 0 ? (
            <div className="bwp-involve-grid">
              {causes.map((cause) => {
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
                        <span>Min: {formatPaiseToInr(cause.min_allocation_paise)}</span>
                      </div>
                      <a
                        href="/transparency"
                        className="bwp-btn bwp-btn-outline bwp-btn-sm"
                        style={{ alignSelf: "flex-start" }}
                        onClick={(e) => {
                          e.preventDefault();
                          onNavigate("/transparency");
                        }}
                      >
                        Inspect Fund Utilization
                      </a>
                    </div>
                  </article>
                );
              })}
            </div>
          ) : (
            <div className="bwp-empty-state">
              {loading
                ? "Loading active causes..."
                : "No active welfare causes are currently published. Approved causes will appear here automatically."}
            </div>
          )}
        </div>
      </section>
    </>
  );
}
