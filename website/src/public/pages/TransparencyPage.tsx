import { formatPaiseToInr, type TransparencySummary } from "../../types";
import { PageBanner } from "../components/PageBanner";
import { TransparencySection } from "../components/TransparencySection";
import { MISSION_VISION_MEDIA } from "../data/content";
import type { PublicRoute } from "../types";

interface TransparencyPageProps {
  summary: TransparencySummary | null;
  loading: boolean;
  lastSyncedAt: string | null;
  onRefresh: () => void;
  onNavigate: (route: PublicRoute) => void;
}

export function TransparencyPage({
  summary,
  loading,
  lastSyncedAt,
  onRefresh,
  onNavigate,
}: TransparencyPageProps) {
  const breakdowns = summary?.cause_breakdowns ?? [];

  return (
    <>
      <PageBanner
        eyebrow="Fund Transparency"
        title="Open Financial Records & Utilization."
        subtitle="Aggregate verified figures synced directly from the BWP append-only ledger and verified utilization reports."
        imageUrl={MISSION_VISION_MEDIA.visionUrl}
        imageAlt={MISSION_VISION_MEDIA.visionAlt}
      />

      <section className="bwp-section bwp-section-white">
        <div className="bwp-container">
          <div className="bwp-section-header-row">
            <div className="bwp-section-header">
              <span className="bwp-eyebrow">Live Ledger Summary</span>
              <h2>Financial Overview</h2>
              <p>
                {lastSyncedAt
                  ? `Last synced at ${lastSyncedAt}. Pending and failed payments are excluded.`
                  : "Synced with BWP backend API (/api/v1/transparency/summary)."}
              </p>
            </div>
            <button
              type="button"
              className="bwp-btn bwp-btn-outline"
              onClick={onRefresh}
            >
              Refresh Live Data
            </button>
          </div>

          <TransparencySection summary={summary} loading={loading} />
        </div>
      </section>

      <section className="bwp-section bwp-section-tint">
        <div className="bwp-container">
          <div className="bwp-panel-card">
            <div className="bwp-panel-head">
              <div>
                <h3>Category-Wise &amp; Cause-Wise Ledger Table</h3>
                <p>Complete breakdown of collected, utilized, remaining, and target amounts.</p>
              </div>
              <a
                href="/donate"
                className="bwp-btn bwp-btn-primary bwp-btn-sm"
                onClick={(e) => {
                  e.preventDefault();
                  onNavigate("/donate");
                }}
              >
                Support a Cause
              </a>
            </div>

            <div style={{ overflowX: "auto" }}>
              <table>
                <thead>
                  <tr>
                    <th>Cause Title</th>
                    <th>Category</th>
                    <th>Collected</th>
                    <th>Utilized</th>
                    <th>Available Balance</th>
                    <th>Target Goal</th>
                  </tr>
                </thead>
                <tbody>
                  {breakdowns.map((row) => (
                    <tr key={row.cause_id}>
                      <td>
                        <strong>{row.title}</strong>
                      </td>
                      <td>{row.category}</td>
                      <td>{formatPaiseToInr(row.collected_paise)}</td>
                      <td>{formatPaiseToInr(row.utilized_paise)}</td>
                      <td>{formatPaiseToInr(row.remaining_paise)}</td>
                      <td>{formatPaiseToInr(row.goal_paise)}</td>
                    </tr>
                  ))}
                  {breakdowns.length === 0 && (
                    <tr>
                      <td colSpan={6}>
                        {loading
                          ? "Loading live cause breakdown..."
                          : "No public fund breakdown records available yet."}
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
