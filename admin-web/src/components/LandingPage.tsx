import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import { formatPaiseToInr, type CauseItem, type TransparencySummary } from "../types";

interface LandingPageProps {
  onAdminLoginClick: () => void;
}

function BwpLogo({ size = 40 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      aria-label="Buddhist Welfare Program Logo"
    >
      <rect width="40" height="40" rx="12" fill="#151E3F" />
      <circle cx="20" cy="20" r="13" stroke="#449DD1" strokeWidth="2" />
      <path
        d="M20 10C22.4 14 25 16.5 25 20.2C25 23.2 22.8 25.5 20 25.5C17.2 25.5 15 23.2 15 20.2C15 16.5 17.6 14 20 10Z"
        fill="#FF6B1A"
      />
      <path
        d="M12.5 21.5C14.8 21.2 17.2 22.5 19 25.2C16.2 26 13.4 24.4 12.5 21.5Z"
        fill="#449DD1"
      />
      <path
        d="M27.5 21.5C25.2 21.2 22.8 22.5 21 25.2C23.8 26 26.6 24.4 27.5 21.5Z"
        fill="#449DD1"
      />
    </svg>
  );
}

export function LandingPage({ onAdminLoginClick }: LandingPageProps) {
  const [causes, setCauses] = useState<CauseItem[]>([]);
  const [summary, setSummary] = useState<TransparencySummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [lastSyncedAt, setLastSyncedAt] = useState<string | null>(null);

  const loadLivePublicData = useCallback(async () => {
    try {
      const [liveCauses, liveSummary] = await Promise.all([
        apiClient.listPublicCauses("en"),
        apiClient.getTransparencySummary(),
      ]);
      setCauses(liveCauses.filter((c) => c.status === "ACTIVE"));
      setSummary(liveSummary);
      setLastSyncedAt(new Date().toLocaleTimeString());
    } catch {
      // Offline or test environments keep clean placeholder state until backend connects.
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadLivePublicData();
    const timer = window.setInterval(() => {
      void loadLivePublicData();
    }, 10000);
    return () => window.clearInterval(timer);
  }, [loadLivePublicData]);

  const totalCollected = summary?.total_collected_paise ?? 0;
  const totalUtilized = summary?.total_utilized_paise ?? 0;
  const totalRemaining = summary?.total_remaining_paise ?? 0;

  return (
    <div className="landing-page">
      <header className="landing-header">
        <div className="landing-container landing-nav">
          <div className="landing-brand">
            <BwpLogo size={42} />
            <div>
              <div className="landing-brand-title">Buddhist Welfare Program</div>
              <div className="landing-brand-sub">Transparent Sangha &amp; Community Giving</div>
            </div>
          </div>

          <nav className="landing-links" aria-label="Primary Navigation">
            <a href="#about">About BWP</a>
            <a href="#causes">Active Causes</a>
            <a href="#transparency">Public Transparency</a>
            <a href="#governance">Governance</a>
            <button
              type="button"
              className="btn landing-login-btn"
              onClick={onAdminLoginClick}
            >
              Admin Log In
            </button>
          </nav>
        </div>
      </header>

      <main>
        <section className="landing-hero" id="about">
          <div className="landing-container landing-hero-grid">
            <div>
              <div className="landing-eyebrow">
                PUBLIC WELFARE INFRASTRUCTURE • LIVE SYNC{" "}
                {lastSyncedAt ? `(${lastSyncedAt})` : ""}
              </div>
              <h1>About Buddhist Welfare Program (BWP)</h1>
              <p className="landing-lead">
                Buddhist Welfare Program (BWP) is a transparent, community-driven social welfare
                initiative rooted in compassion (<em>Karuna</em>), service (<em>Seva</em>), and
                verifiable financial accountability across monastic healthcare, rural education,
                daily annadaan, and elder care.
              </p>
              <div className="landing-cta-row">
                <a className="btn landing-primary-cta" href="#transparency">
                  Explore Live Funds
                </a>
                <button
                  type="button"
                  className="btn secondary"
                  onClick={onAdminLoginClick}
                >
                  Admin Operations Portal
                </button>
              </div>
            </div>

            <div className="landing-hero-card">
              <h3>Platform Integrity Pillars</h3>
              <ul className="landing-pillar-list">
                <li>
                  <strong>Real-Time Fund Sync</strong> — Any cause fund or image update in the
                  Admin Console reflects immediately on web and Android APK.
                </li>
                <li>
                  <strong>Admin-Verified KYC &amp; Referrals</strong> — Donor accounts use
                  Admin-issued referrals and private KYC verification.
                </li>
                <li>
                  <strong>Append-Only Ledger</strong> — Server-verified UPI payments and immutable
                  ledger adjustments denominated in INR paise.
                </li>
                <li>
                  <strong>1 Rupee per Day Seva</strong> — Accessible recurring community giving
                  for sustainable welfare impact.
                </li>
              </ul>
            </div>
          </div>
        </section>

        <section className="landing-section" id="causes">
          <div className="landing-container">
            <div className="landing-section-head">
              <h2>Active Welfare Programs</h2>
              <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                <p style={{ margin: 0 }}>
                  Live synced from FastAPI backend ({causes.length} active causes).
                </p>
                <button
                  type="button"
                  className="btn secondary"
                  onClick={() => void loadLivePublicData()}
                >
                  Refresh Live Data
                </button>
              </div>
            </div>

            {loading && causes.length === 0 ? (
              <div className="card">Loading live welfare causes from backend...</div>
            ) : (
              <div className="landing-cause-grid">
                {causes.map((cause) => {
                  const pct =
                    cause.goal_paise > 0
                      ? Math.min(Math.round((cause.total_collected_paise * 100) / cause.goal_paise), 100)
                      : 0;
                  return (
                    <article key={cause.id} className="landing-cause-card">
                      {cause.image_url ? (
                        <img
                          className="landing-cause-img"
                          src={cause.image_url}
                          alt={cause.title}
                        />
                      ) : (
                        <div
                          className="landing-cause-img"
                          style={{
                            display: "flex",
                            alignItems: "center",
                            justifyContent: "center",
                            background: "linear-gradient(135deg, #151E3F, #030027)",
                            color: "#D8E9F4",
                            fontWeight: 700,
                          }}
                        >
                          {cause.category_label || cause.category}
                        </div>
                      )}
                      <div className="landing-cause-body">
                        <span className="badge">{cause.category_label || cause.category}</span>
                        <h3>{cause.title}</h3>
                        <p>{cause.description}</p>
                        <div className="landing-progress-track" aria-hidden="true">
                          <div className="landing-progress-fill" style={{ width: `${pct}%` }} />
                        </div>
                        <div className="landing-cause-metrics">
                          <span>Collected: {formatPaiseToInr(cause.total_collected_paise)}</span>
                          <span>Goal: {formatPaiseToInr(cause.goal_paise)}</span>
                        </div>
                        <div className="landing-cause-metrics" style={{ marginTop: 4 }}>
                          <span>Utilized: {formatPaiseToInr(cause.total_utilized_paise)}</span>
                          <span>Remaining: {formatPaiseToInr(cause.available_balance_paise)}</span>
                        </div>
                      </div>
                    </article>
                  );
                })}
              </div>
            )}
          </div>
        </section>

        <section className="landing-section landing-transparency" id="transparency">
          <div className="landing-container">
            <div className="landing-section-head">
              <h2>Public Transparency &amp; Fund Utilization</h2>
              <p>Live audited figures synced across PostgreSQL/SQLite, Admin Console, and Android APK.</p>
            </div>

            <div className="landing-stats-grid">
              <div className="landing-stat-card">
                <div className="landing-stat-value">{formatPaiseToInr(totalCollected)}</div>
                <div className="landing-stat-label">Total Verified Funds Collected</div>
              </div>
              <div className="landing-stat-card">
                <div className="landing-stat-value">{formatPaiseToInr(totalUtilized)}</div>
                <div className="landing-stat-label">Direct Program &amp; Verified Utilization</div>
              </div>
              <div className="landing-stat-card">
                <div className="landing-stat-value">{formatPaiseToInr(totalRemaining)}</div>
                <div className="landing-stat-label">Available Welfare Fund Reserve</div>
              </div>
            </div>

            <div className="card" style={{ marginTop: 24 }}>
              <h3 style={{ marginTop: 0 }}>Program-Wise Fund Utilization Breakdown</h3>
              <table>
                <thead>
                  <tr>
                    <th>Program</th>
                    <th>Collected</th>
                    <th>Utilized</th>
                    <th>Remaining</th>
                    <th>Funding Goal</th>
                  </tr>
                </thead>
                <tbody>
                  {(summary?.cause_breakdowns ?? []).map((row) => (
                    <tr key={row.cause_id}>
                      <td>{row.title}</td>
                      <td>{formatPaiseToInr(row.collected_paise)}</td>
                      <td>{formatPaiseToInr(row.utilized_paise)}</td>
                      <td>{formatPaiseToInr(row.remaining_paise)}</td>
                      <td>{formatPaiseToInr(row.goal_paise)}</td>
                    </tr>
                  ))}
                  {(summary?.cause_breakdowns ?? []).length === 0 && (
                    <tr>
                      <td colSpan={5}>No public fund data loaded yet.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </section>

        <section className="landing-section" id="governance">
          <div className="landing-container landing-gov-grid">
            <div className="card">
              <h3>Security &amp; Audit Architecture</h3>
              <p>
                Donor KYC records live in a private vault and are unlocked only with 5-minute
                HMAC-signed presigned URLs for Admin &amp; KYC Reviewer inspection.
              </p>
            </div>
            <div className="card">
              <h3>Connected Operations Console</h3>
              <p>
                Authorized BWP personnel sign in with Email, Password, and Mandatory MFA to update
                cause images, manage fund allocations, issue referral codes, and verify KYC.
              </p>
              <button
                type="button"
                className="btn"
                onClick={onAdminLoginClick}
              >
                Open BWP Admin Console
              </button>
            </div>
          </div>
        </section>
      </main>

      <footer className="landing-footer">
        <div className="landing-container landing-footer-inner">
          <div>
            <strong>Buddhist Welfare Program (BWP)</strong> — Live Unified Platform
          </div>
          <div>Admin Web Dashboard + FastAPI Backend + Android APK</div>
        </div>
      </footer>
    </div>
  );
}
