import { useEffect, useState } from "react";
import { apiClient } from "../api/client";
import { formatPaiseToInr, type AdminOverview, type AuthSession } from "../types";

interface OverviewPageProps {
  session: AuthSession;
}

export function OverviewPage({ session }: OverviewPageProps) {
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    apiClient
      .getAdminOverview(session.accessToken)
      .then((res) => {
        if (active) setOverview(res);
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
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-header">
              <div className="stat-label">Total Users</div>
              <span className="stat-icon" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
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
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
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
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10z" />
                </svg>
              </span>
            </div>
            <div className="stat-value">{overview.active_causes_count}</div>
            <span className="badge">Live</span>
          </div>
          <div className="stat-card">
            <div className="stat-header">
              <div className="stat-label">Total Donations</div>
              <span className="stat-icon" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <circle cx="12" cy="12" r="9" />
                  <path d="M9 12h6M12 9v6" />
                </svg>
              </span>
            </div>
            <div className="stat-value">
              {formatPaiseToInr(overview.total_donated_paise)}
            </div>
            <span className="badge">Paise Ledger</span>
          </div>
          <div className="stat-card">
            <div className="stat-header">
              <div className="stat-label">Audit Events</div>
              <span className="stat-icon" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M12 2l7 4v6c0 5-3.5 9-7 10-3.5-1-7-5-7-10V6l7-4z" />
                </svg>
              </span>
            </div>
            <div className="stat-value">{overview.total_audit_events}</div>
            <span className="badge">Immutable</span>
          </div>
        </div>
      )}
    </div>
  );
}
