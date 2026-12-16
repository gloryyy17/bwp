import { formatPaiseToInr, type TransparencySummary } from "../../types";

interface TransparencySectionProps {
  summary: TransparencySummary | null;
  loading: boolean;
  compact?: boolean;
  onViewFullReport?: () => void;
}

export function TransparencySection({
  summary,
  loading,
  compact = false,
  onViewFullReport,
}: TransparencySectionProps) {
  const totalCollected = summary?.total_collected_paise ?? 0;
  const totalUtilized = summary?.total_utilized_paise ?? 0;
  const totalRemaining = summary?.total_remaining_paise ?? 0;
  const utilizationRatio =
    totalCollected > 0 ? Math.min(Math.round((totalUtilized * 100) / totalCollected), 100) : 0;

  const breakdowns = summary?.cause_breakdowns ?? [];
  const reports = summary?.recent_verified_reports ?? [];
  const displayedBreakdowns = compact ? breakdowns.slice(0, 5) : breakdowns;
  const displayedReports = compact ? reports.slice(0, 3) : reports;

  return (
    <div className="bwp-transparency-wrap">
      <div className="bwp-kpi-grid">
        <div className="bwp-kpi-card">
          <div className="bwp-kpi-label">Total Funds Collected</div>
          <div className="bwp-kpi-value">
            {summary ? formatPaiseToInr(totalCollected) : loading ? "Syncing..." : "Pending Live Sync"}
          </div>
          <div className="bwp-kpi-note">Verified completed contributions only</div>
        </div>

        <div className="bwp-kpi-card">
          <div className="bwp-kpi-label">Total Funds Utilized</div>
          <div className="bwp-kpi-value">
            {summary ? formatPaiseToInr(totalUtilized) : loading ? "Syncing..." : "Pending Live Sync"}
          </div>
          <div className="bwp-kpi-note">
            {summary ? `${utilizationRatio}% of collected funds deployed` : "Verified utilization reports"}
          </div>
        </div>

        <div className="bwp-kpi-card">
          <div className="bwp-kpi-label">Available Balance</div>
          <div className="bwp-kpi-value">
            {summary ? formatPaiseToInr(totalRemaining) : loading ? "Syncing..." : "Pending Live Sync"}
          </div>
          <div className="bwp-kpi-note">Reserved for active welfare causes</div>
        </div>
      </div>

      <div className="bwp-transparency-grid">
        <div className="bwp-panel-card">
          <div className="bwp-panel-head">
            <div>
              <h3>Cause-Wise Fundraising &amp; Allocation</h3>
              <p>Aggregate public totals synced from verified ledger records.</p>
            </div>
            {compact && onViewFullReport && (
              <button
                type="button"
                className="bwp-btn bwp-btn-outline bwp-btn-sm"
                onClick={onViewFullReport}
              >
                Full Transparency Report
              </button>
            )}
          </div>

          {displayedBreakdowns.length > 0 ? (
            <div className="bwp-allocation-list">
              {displayedBreakdowns.map((item) => {
                const goalPct =
                  item.goal_paise > 0
                    ? Math.min(Math.round((item.collected_paise * 100) / item.goal_paise), 100)
                    : 0;
                return (
                  <div key={item.cause_id} className="bwp-allocation-row">
                    <div className="bwp-allocation-top">
                      <div>
                        <strong>{item.title}</strong>
                        <span className="bwp-cat-tag">{item.category}</span>
                      </div>
                      <span className="bwp-allocation-pct">{goalPct}% of goal</span>
                    </div>
                    <div className="bwp-progress-track" aria-hidden="true">
                      <div
                        className="bwp-progress-fill"
                        style={{ width: `${goalPct}%` }}
                      />
                    </div>
                    <div className="bwp-allocation-meta">
                      <span>Collected: {formatPaiseToInr(item.collected_paise)}</span>
                      <span>Utilized: {formatPaiseToInr(item.utilized_paise)}</span>
                      <span>Available: {formatPaiseToInr(item.remaining_paise)}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="bwp-empty-state">
              {loading
                ? "Loading verified cause-wise fund breakdown..."
                : "Verified cause-wise fundraising records will appear here once connected to the live API."}
            </div>
          )}
        </div>

        <div className="bwp-panel-card">
          <div className="bwp-panel-head">
            <div>
              <h3>Published Utilization Reports</h3>
              <p>Verified expenditure updates and supporting evidence references.</p>
            </div>
          </div>

          {displayedReports.length > 0 ? (
            <div className="bwp-reports-list">
              {displayedReports.map((rep) => (
                <article key={rep.id} className="bwp-report-item">
                  <div className="bwp-report-top">
                    <span className="bwp-badge bwp-badge-verified">VERIFIED</span>
                    <span className="bwp-report-amount">
                      {formatPaiseToInr(rep.amount_spent_paise)}
                    </span>
                  </div>
                  <h4>{rep.report_title}</h4>
                  <p>{rep.description}</p>
                  <div className="bwp-report-meta">
                    <span>Ref: {rep.evidence_reference}</span>
                    {rep.verified_at && (
                      <span>
                        Verified {new Date(rep.verified_at).toLocaleDateString("en-IN")}
                      </span>
                    )}
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="bwp-empty-state">
              {loading
                ? "Loading published utilization reports..."
                : "Verified utilization reports and supporting documentation will be listed here upon publication."}
            </div>
          )}

          <div className="bwp-privacy-notice">
            <strong>Donor Privacy &amp; Ledger Integrity:</strong> Public totals reflect aggregate
            verified financial records only. Pending or failed payments are excluded, and individual
            donor identities, phone numbers, referral codes, and KYC records are never exposed.
          </div>
        </div>
      </div>
    </div>
  );
}
