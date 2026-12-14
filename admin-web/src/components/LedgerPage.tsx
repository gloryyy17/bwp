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

export function LedgerPage({ session }: LedgerPageProps) {
  const [entryType, setEntryType] = useState<LedgerEntryType | "">("");
  const [entries, setEntries] = useState<AdminLedgerEntry[]>([]);
  const [error, setError] = useState<string | null>(null);

  const loadLedger = useCallback(async () => {
    setError(null);
    try {
      const res = await apiClient.listAdminLedger(
        session.accessToken,
        entryType || undefined
      );
      setEntries(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load ledger");
    }
  }, [session.accessToken, entryType]);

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
            onChange={(e) => setEntryType(e.target.value as LedgerEntryType | "")}
          >
            <option value="">ALL TYPES</option>
            <option value="CREDIT">CREDIT</option>
            <option value="REVERSAL">REVERSAL</option>
            <option value="ADJUSTMENT">ADJUSTMENT</option>
          </select>
        </div>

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
            {entries.length === 0 ? (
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
    </div>
  );
}
