import { useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type { AdminReferralItem, AuthSession } from "../types";

interface ReferralsPageProps {
  session: AuthSession;
}

export function ReferralsPage({ session }: ReferralsPageProps) {
  const [referrals, setReferrals] = useState<AdminReferralItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    apiClient
      .listAdminReferrals(session.accessToken)
      .then((res) => {
        if (active) setReferrals(res.items);
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to load referrals");
        }
      });
    return () => {
      active = false;
    };
  }, [session.accessToken]);

  return (
    <div>
      <h1>Referrals</h1>
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Code</th>
              <th>Owner</th>
              <th>Active</th>
              <th>Redemptions</th>
              <th>Created</th>
            </tr>
          </thead>
          <tbody>
            {referrals.length === 0 ? (
              <tr>
                <td colSpan={5}>No referral codes found.</td>
              </tr>
            ) : (
              referrals.map((r) => (
                <tr key={r.id}>
                  <td>
                    <code>{r.code}</code>
                  </td>
                  <td>{r.owner_email}</td>
                  <td>
                    <span className="badge">{r.is_active ? "ACTIVE" : "INACTIVE"}</span>
                  </td>
                  <td>{r.redemption_count}</td>
                  <td>{new Date(r.created_at).toLocaleString()}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
