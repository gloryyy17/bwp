import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import {
  formatPaiseToInr,
  type AdminLedgerEntry,
  type AuthSession,
  type LedgerEntryType,
} from "../types";

interface LedgerPageProps {
  session: AuthSession;
}

const PAGE_SIZE = 50;

export function LedgerPage({ session }: LedgerPageProps) {
  const [entryType, setEntryType] = useState<LedgerEntryType | "">("");
  const [entries, setEntries] = useState<AdminLedgerEntry[]>([]);
  const [page, setPage] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadLedger = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.listAdminLedger(
        session.accessToken,
        entryType || undefined,
        PAGE_SIZE,
        page * PAGE_SIZE
      );
      setEntries(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load ledger");
    } finally {
      setLoading(false);
    }
  }, [session.accessToken, entryType, page]);

  useEffect(() => {
    void loadLedger();
  }, [loadLedger]);

  return (
    <div>
      <h1>Append-Only Ledger (Read-Only)</h1>
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      <div className="card">
        <div className="row" style={{ alignItems: "center", justifyContent: "space-between" }}>
          <p style={{ margin: 0 }}>
            Immutable financial ledger entries denominated in paise.
          </p>
          <select
            aria-label="Ledger Entry Type Filter"
            style={{ width: 180, margin: 0 }}
            value={entryType}
            onChange={(e) => {
              setEntryType(e.target.value as LedgerEntryType | "");
              setPage(0);
            }}
          >
            <option value="">ALL TYPES</option>
            <option value="CREDIT">CREDIT</option>
            <option value="REVERSAL">REVERSAL</option>
            <option value="ADJUSTMENT">ADJUSTMENT</option>
          </select>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Reference</th>
                <th>Type</th>
                <th>Amount</th>
                <th>Reason</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={5}>Loading ledger entries...</td>
                </tr>
              ) : entries.length === 0 ? (
                <tr>
                  <td colSpan={5}>No ledger entries found.</td>
                </tr>
              ) : (
                entries.map((entry) => (
                  <tr key={entry.id}>
                    <td>
                      <code>{entry.reference}</code>
                    </td>
                    <td>
                      <span className="badge">{entry.entry_type}</span>
                    </td>
                    <td>{formatPaiseToInr(entry.amount_paise)}</td>
                    <td>{entry.adjustment_reason ?? "—"}</td>
                    <td>{new Date(entry.created_at).toLocaleString()}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="pagination-bar">
          <span style={{ fontSize: 13, color: "#456073" }}>
            Page {page + 1} ({entries.length} entries)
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
              disabled={entries.length < PAGE_SIZE || loading}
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
