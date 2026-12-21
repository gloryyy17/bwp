import { useEffect, useState } from "react";
import { apiClient } from "../api/client";
import {
  formatPaiseToInr,
  type AdminOverview,
  type AdminStatisticsMonth,
  type AuthSession,
} from "../types";

interface OverviewPageProps {
  session: AuthSession;
}

export function OverviewPage({ session }: OverviewPageProps) {
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [months, setMonths] = useState<AdminStatisticsMonth[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      apiClient.getAdminOverview(session.accessToken),
      apiClient.getAdminStatistics(session.accessToken, 6).catch(() => ({ months: [] })),
    ])
      .then(([overviewRes, statsRes]) => {
        if (!active) return;
        setOverview(overviewRes);
        setMonths(Array.isArray(statsRes?.months) ? statsRes.months : []);
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to load overview");
        }
      });
    return () => {
      active = false;
    };
  }, [session.accessToken]);

  const totalDonatedPaise = overview?.total_donated_paise ?? 0;
  const derivedUtilizedPaise = months.reduce((sum, m) => sum + m.utilization_paise, 0);
  const totalUtilizedPaise = overview?.total_utilized_paise ?? derivedUtilizedPaise;
  const totalRemainingPaise =
    overview?.total_remaining_paise ?? Math.max(0, totalDonatedPaise - totalUtilizedPaise);
  const utilizationPct =
    totalDonatedPaise > 0
      ? Math.min(100, Math.round((totalUtilizedPaise / totalDonatedPaise) * 100))
      : 0;

  const maxMonthlyPaise = Math.max(
    100,
    ...months.map((m) => Math.max(m.donations_paise, m.utilization_paise, 0))
  );
  const hasAnyMonthlyActivity = months.some(
    (m) => m.donations_paise > 0 || m.utilization_paise > 0 || m.verified_donation_count > 0
  );

  const chartWidth = Math.max(520, months.length * 92);
  const chartHeight = 220;
  const padLeft = 64;
  const padRight = 18;
  const padTop = 18;
  const padBottom = 34;
  const plotWidth = chartWidth - padLeft - padRight;
  const plotHeight = chartHeight - padTop - padBottom;
  const yTicks = [0, 0.25, 0.5, 0.75, 1];

  return (
    <div>
      <h1>Platform Overview</h1>
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      {!overview ? (
        <div className="card">Loading overview metrics...</div>
      ) : (
        <>
          <div className="stats-grid">
            <div className="stat-card">
              <div className="stat-header">
                <div className="stat-label">Total Donors &amp; Users</div>
                <span className="stat-icon" aria-hidden="true">
                  <svg
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                  >
                    <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
                    <circle cx="9" cy="7" r="4" />
                  </svg>
                </span>
              </div>
              <div className="stat-value">{overview.total_users}</div>
              <span className="badge">Accounts</span>
            </div>
            <div className="stat-card">
              <div className="stat-header">
                <div className="stat-label">Pending KYC</div>
                <span className="stat-icon" aria-hidden="true">
                  <svg
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                  >
                    <path d="M9 12l2 2 4-4" />
                    <rect x="3" y="4" width="18" height="16" rx="3" />
                  </svg>
                </span>
              </div>
              <div className="stat-value">{overview.pending_kyc_count}</div>
              <span className="badge">Review Queue</span>
            </div>
            <div className="stat-card">
              <div className="stat-header">
                <div className="stat-label">Active Causes</div>
                <span className="stat-icon" aria-hidden="true">
                  <svg
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                  >
                    <path d="M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10z" />
                  </svg>
                </span>
              </div>
              <div className="stat-value">{overview.active_causes_count}</div>
              <span className="badge">Live</span>
            </div>
            <div className="stat-card">
              <div className="stat-header">
                <div className="stat-label">Total Donations &amp; Contributions</div>
                <span className="stat-icon" aria-hidden="true">
                  <svg
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                  >
                    <circle cx="12" cy="12" r="9" />
                    <path d="M9 12h6M12 9v6" />
                  </svg>
                </span>
              </div>
              <div className="stat-value">{formatPaiseToInr(overview.total_donated_paise)}</div>
              <span className="badge">Verified Ledger</span>
            </div>
            <div className="stat-card">
              <div className="stat-header">
                <div className="stat-label">Audit Events</div>
                <span className="stat-icon" aria-hidden="true">
                  <svg
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                  >
                    <path d="M12 2l7 4v6c0 5-3.5 9-7 10-3.5-1-7-5-7-10V6l7-4z" />
                  </svg>
                </span>
              </div>
              <div className="stat-value">{overview.total_audit_events}</div>
              <span className="badge">Immutable</span>
            </div>
          </div>

          <div className="card">
            <div className="overview-chart-header">
              <div>
                <h3 style={{ margin: 0 }}>Overall Fund Flow &amp; Monthly Usage</h3>
                <p style={{ margin: "4px 0 0", fontSize: 13, color: "var(--text-muted)" }}>
                  Total verified donations received compared against verified utilization across
                  welfare causes.
                </p>
              </div>
              <span className="badge">{utilizationPct}% Utilized</span>
            </div>

            <div
              className="overview-progress-track"
              role="progressbar"
              aria-label="Overall fund utilization progress"
              aria-valuenow={utilizationPct}
              aria-valuemin={0}
              aria-valuemax={100}
            >
              <div
                className="overview-progress-fill"
                style={{ width: `${utilizationPct}%` }}
              />
            </div>

            <div className="overview-summary-metrics">
              <div>
                <div className="stat-label">Total Funds Received</div>
                <strong>{formatPaiseToInr(totalDonatedPaise)}</strong>
              </div>
              <div>
                <div className="stat-label">Verified Utilization</div>
                <strong>{formatPaiseToInr(totalUtilizedPaise)}</strong>
              </div>
              <div>
                <div className="stat-label">Remaining Available</div>
                <strong>{formatPaiseToInr(totalRemainingPaise)}</strong>
              </div>
            </div>
          </div>

          {months.length > 0 && (
            <>
              <div className="card">
                <div className="overview-chart-header">
                  <h3 style={{ margin: 0 }}>
                    Monthly Funds Received vs. Utilization (Last 6 Months)
                  </h3>
                  <div className="overview-chart-legend">
                    <span className="legend-item">
                      <span
                        className="legend-swatch"
                        style={{ backgroundColor: "var(--brand-indigo)" }}
                      />
                      Funds Received
                    </span>
                    <span className="legend-item">
                      <span
                        className="legend-swatch"
                        style={{ backgroundColor: "var(--accent-bronze)" }}
                      />
                      Monthly Usage
                    </span>
                  </div>
                </div>

                {!hasAnyMonthlyActivity && (
                  <p style={{ margin: "0 0 8px", fontSize: 13, color: "var(--text-muted)" }}>
                    No verified donations or utilization recorded yet for the last 6 months.
                  </p>
                )}

                <div className="overview-chart-scroll">
                  <svg
                    className="overview-chart-svg"
                    viewBox={`0 0 ${chartWidth} ${chartHeight}`}
                    role="img"
                    aria-label="Monthly donations and utilization chart"
                  >
                    {yTicks.map((ratio) => {
                      const tickValPaise = Math.round(maxMonthlyPaise * ratio);
                      const y = padTop + plotHeight * (1 - ratio);
                      return (
                        <g key={ratio}>
                          <line
                            x1={padLeft}
                            y1={y}
                            x2={chartWidth - padRight}
                            y2={y}
                            stroke="#dce9f4"
                            strokeWidth="1"
                          />
                          <text
                            x={padLeft - 8}
                            y={y + 4}
                            textAnchor="end"
                            fontSize="10"
                            fill="#424763"
                          >
                            {formatPaiseToInr(tickValPaise)}
                          </text>
                        </g>
                      );
                    })}

                    {months.map((m, idx) => {
                      const slotWidth = plotWidth / months.length;
                      const groupCenter = padLeft + slotWidth * (idx + 0.5);
                      const barWidth = Math.min(26, Math.max(12, slotWidth * 0.28));
                      const gap = 4;

                      const donHeight = Math.max(
                        m.donations_paise > 0 ? 3 : 0,
                        (m.donations_paise / maxMonthlyPaise) * plotHeight
                      );
                      const utilHeight = Math.max(
                        m.utilization_paise > 0 ? 3 : 0,
                        (m.utilization_paise / maxMonthlyPaise) * plotHeight
                      );
                      const donY = padTop + plotHeight - donHeight;
                      const utilY = padTop + plotHeight - utilHeight;

                      return (
                        <g key={m.period}>
                          <rect
                            x={groupCenter - barWidth - gap / 2}
                            y={donY}
                            width={barWidth}
                            height={donHeight}
                            rx="4"
                            fill="#151e3f"
                          >
                            <title>
                              {`${m.period} • Funds Received: ${formatPaiseToInr(m.donations_paise)} (${m.verified_donation_count} donations)`}
                            </title>
                          </rect>
                          <rect
                            x={groupCenter + gap / 2}
                            y={utilY}
                            width={barWidth}
                            height={utilHeight}
                            rx="4"
                            fill="#ff6b1a"
                          >
                            <title>
                              {`${m.period} • Monthly Usage: ${formatPaiseToInr(m.utilization_paise)}`}
                            </title>
                          </rect>
                          <text
                            x={groupCenter}
                            y={chartHeight - 10}
                            textAnchor="middle"
                            fontSize="11"
                            fill="#030027"
                          >
                            {m.period}
                          </text>
                        </g>
                      );
                    })}
                  </svg>
                </div>
              </div>

              <div className="card">
                <h3 style={{ marginTop: 0 }}>Monthly Donations &amp; Utilization (Last 6 Months)</h3>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Month</th>
                        <th>Verified Donations</th>
                        <th>Refunds</th>
                        <th>Net Contributions</th>
                        <th>Verified Utilization</th>
                        <th>Donations Count</th>
                      </tr>
                    </thead>
                    <tbody>
                      {months.map((m) => (
                        <tr key={m.period}>
                          <td>{m.period}</td>
                          <td>{formatPaiseToInr(m.donations_paise)}</td>
                          <td>{formatPaiseToInr(m.refunds_paise)}</td>
                          <td>
                            <strong>{formatPaiseToInr(m.net_donations_paise)}</strong>
                          </td>
                          <td>{formatPaiseToInr(m.utilization_paise)}</td>
                          <td>{m.verified_donation_count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}
