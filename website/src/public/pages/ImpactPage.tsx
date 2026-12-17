import { formatPaiseToInr, type CauseItem, type TransparencySummary } from "../../types";
import { PageBanner } from "../components/PageBanner";
import { SmartImage } from "../components/SmartImage";
import { MISSION_VISION_MEDIA, getCategoryFallbackImage } from "../data/content";
import type { PublicRoute } from "../types";

interface ImpactPageProps {
  causes: CauseItem[];
  summary: TransparencySummary | null;
  loading: boolean;
  onNavigate: (route: PublicRoute) => void;
}

export function ImpactPage({
  causes,
  summary,
  loading,
  onNavigate,
}: ImpactPageProps) {
  const reports = summary?.recent_verified_reports ?? [];

  return (
    <>
      <PageBanner
        eyebrow="Our Impact"
        title="Verified Progress Across Communities."
        subtitle="Every figure and utilization update published here is sourced directly from verified BWP records."
        imageUrl={MISSION_VISION_MEDIA.missionUrl}
        imageAlt={MISSION_VISION_MEDIA.missionAlt}
      />

      <section className="bwp-impact-banner">
        <div className="bwp-container">
          <div className="bwp-impact-grid" style={{ marginTop: 0 }}>
            <div className="bwp-impact-card">
              <div className="bwp-impact-value">
                {summary ? formatPaiseToInr(summary.total_collected_paise) : loading ? "Syncing..." : "Pending Sync"}
              </div>
              <div className="bwp-impact-label">Total Funds Collected</div>
              <div className="bwp-impact-sub">Aggregate verified donations</div>
            </div>
            <div className="bwp-impact-card">
              <div className="bwp-impact-value">
                {summary ? formatPaiseToInr(summary.total_utilized_paise) : loading ? "Syncing..." : "Pending Sync"}
              </div>
              <div className="bwp-impact-label">Total Funds Utilized</div>
              <div className="bwp-impact-sub">Verified utilization reports</div>
            </div>
            <div className="bwp-impact-card">
              <div className="bwp-impact-value">
                {summary ? formatPaiseToInr(summary.total_remaining_paise) : loading ? "Syncing..." : "Pending Sync"}
              </div>
              <div className="bwp-impact-label">Available Balance</div>
              <div className="bwp-impact-sub">Allocated for ongoing causes</div>
            </div>
            <div className="bwp-impact-card">
              <div className="bwp-impact-value">
                {summary ? causes.length : loading ? "..." : "Pending Sync"}
              </div>
              <div className="bwp-impact-label">Active Welfare Causes</div>
              <div className="bwp-impact-sub">Approved initiatives on platform</div>
            </div>
          </div>
        </div>
      </section>

      <section className="bwp-section bwp-section-white">
        <div className="bwp-container">
          <div className="bwp-section-header">
            <span className="bwp-eyebrow">Project Highlights</span>
            <h2>Active Community Initiatives</h2>
          </div>

          {causes.length > 0 ? (
            <div className="bwp-involve-grid">
              {causes.map((cause) => (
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
                    <div className="bwp-initiative-metrics" style={{ marginBottom: 14 }}>
                      <span>Collected: {formatPaiseToInr(cause.total_collected_paise)}</span>
                      <span>Utilized: {formatPaiseToInr(cause.total_utilized_paise)}</span>
                    </div>
                    <button
                      type="button"
                      className="bwp-btn bwp-btn-outline bwp-btn-sm"
                      style={{ alignSelf: "flex-start" }}
                      onClick={() => onNavigate("/transparency")}
                    >
                      View Fund Breakdown
                    </button>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="bwp-empty-state">
              {loading
                ? "Loading active initiatives..."
                : summary
                  ? "No active community initiatives are published yet. Approved initiatives will appear here automatically."
                  : "Live initiative highlights will appear here once connected to the BWP platform."}
            </div>
          )}
        </div>
      </section>

      <section className="bwp-section bwp-section-tint">
        <div className="bwp-container">
          <div className="bwp-section-header">
            <span className="bwp-eyebrow">Published Progress Updates</span>
            <h2>Verified Utilization Reports</h2>
          </div>

          {reports.length > 0 ? (
            <div className="bwp-reports-list">
              {reports.map((rep) => (
                <article key={rep.id} className="bwp-report-item" style={{ background: "#FFFFFF" }}>
                  <div className="bwp-report-top">
                    <span className="bwp-badge bwp-badge-verified">VERIFIED</span>
                    <span className="bwp-report-amount">
                      {formatPaiseToInr(rep.amount_spent_paise)}
                    </span>
                  </div>
                  <h4>{rep.report_title}</h4>
                  <p>{rep.description}</p>
                  <div className="bwp-report-meta">
                    <span>Evidence Ref: {rep.evidence_reference}</span>
                    {rep.verified_at && (
                      <span>Verified {new Date(rep.verified_at).toLocaleDateString("en-IN")}</span>
                    )}
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="bwp-empty-state">
              Verified utilization reports will appear here as they are approved and published.
            </div>
          )}
        </div>
      </section>
    </>
  );
}
