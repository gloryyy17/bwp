import { useCallback, useEffect, useState, type FormEvent } from "react";
import { apiClient } from "../api/client";
import type { AdminReferralItem, AuthSession } from "../types";

interface ReferralsPageProps {
  session: AuthSession;
}

const PAGE_SIZE = 50;

export function ReferralsPage({ session }: ReferralsPageProps) {
  const [referrals, setReferrals] = useState<AdminReferralItem[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const [customCode, setCustomCode] = useState("");
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadReferrals = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.listAdminReferrals(
        session.accessToken,
        search,
        PAGE_SIZE,
        page * PAGE_SIZE
      );
      setReferrals(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load referrals");
    } finally {
      setLoading(false);
    }
  }, [session.accessToken, search, page]);

  useEffect(() => {
    void loadReferrals();
  }, [loadReferrals]);

  async function handleGenerateCode(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setBusy(true);
    try {
      const created = await apiClient.createReferralCode(
        session.accessToken,
        customCode.trim() || undefined
      );
      setCustomCode("");
      setMessage(`Issued Admin Referral Code: ${created.code}`);
      await loadReferrals();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate referral code");
    } finally {
      setBusy(false);
    }
  }

  async function handleToggle(item: AdminReferralItem) {
    setError(null);
    setMessage(null);
    try {
      await apiClient.toggleReferralCode(session.accessToken, item.id, !item.is_active);
      setMessage(`Updated referral code ${item.code}`);
      await loadReferrals();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update referral code");
    }
  }

  return (
    <div>
      <h1>Admin Referral Codes</h1>
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      {message && (
        <div
          style={{
            background: "#eafaf1",
            border: "1px solid #27ae60",
            color: "#1e8449",
            padding: "10px 14px",
            borderRadius: 6,
            marginBottom: 14,
          }}
        >
          {message}
        </div>
      )}

      <div className="card">
        <h3>Generate Official Admin Referral Code</h3>
        <form onSubmit={handleGenerateCode} className="row" style={{ alignItems: "flex-end" }}>
          <div className="col">
            <label htmlFor="custom-ref-code">
              Optional Custom Code (leave blank to auto-generate)
            </label>
            <input
              id="custom-ref-code"
              value={customCode}
              onChange={(e) => setCustomCode(e.target.value.toUpperCase())}
              placeholder="BWP-SANGHA26"
              style={{ marginBottom: 0 }}
            />
          </div>
          <div>
            <button type="submit" className="btn" disabled={busy}>
              {busy ? "Generating..." : "Generate Referral Code"}
            </button>
          </div>
        </form>
      </div>

      <div className="card">
        <p style={{ marginTop: 0 }}>
          Donors register in the Android APK using active Admin-issued referral codes.
        </p>
        <label htmlFor="referral-search">Search Code or Issuer Email</label>
        <input
          id="referral-search"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(0);
          }}
          placeholder="Search referral code or email..."
        />
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Issued By</th>
                <th>Status</th>
                <th>Redemptions</th>
                <th>Created</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={6}>Loading referral codes...</td>
                </tr>
              ) : referrals.length === 0 ? (
                <tr>
                  <td colSpan={6}>No referral codes found.</td>
                </tr>
              ) : (
                referrals.map((r) => (
                  <tr key={r.id}>
                    <td>
                      <code>{r.code}</code>
                    </td>
                    <td>{r.owner_email}</td>
                    <td>
                      <span className="badge">{r.is_active ? "ACTIVE" : "PAUSED"}</span>
                    </td>
                    <td>{r.redemption_count}</td>
                    <td>{new Date(r.created_at).toLocaleDateString()}</td>
                    <td>
                      <button
                        type="button"
                        className={`btn ${r.is_active ? "danger" : "success"}`}
                        onClick={() => void handleToggle(r)}
                      >
                        {r.is_active ? "Pause" : "Activate"}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="pagination-bar">
          <span style={{ fontSize: 13, color: "#456073" }}>
            Showing {referrals.length} of {total} referral codes
          </span>
          <div style={{ display: "flex", gap: 8 }}>
            <button
              type="button"
              className="btn secondary"
              disabled={page === 0 || loading}
              onClick={() => setPage((p) => Math.max(0, p - 1))}
            >
              Previous
            </button>
            <button
              type="button"
              className="btn secondary"
              disabled={(page + 1) * PAGE_SIZE >= total || loading}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
