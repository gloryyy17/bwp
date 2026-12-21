import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import {
  formatPaiseToInr,
  type AdminDonationItem,
  type AuthSession,
  type DonationIntentStatus,
} from "../types";

interface DonationsPageProps {
  session: AuthSession;
}

const PAGE_SIZE = 25;

export function DonationsPage({ session }: DonationsPageProps) {
  const [donations, setDonations] = useState<AdminDonationItem[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<DonationIntentStatus | "">("");
  const [page, setPage] = useState(0);
  const [loading, setLoading] = useState(false);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadDonations = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.listAdminDonations(session.accessToken, {
        search,
        statusFilter,
        limit: PAGE_SIZE,
        offset: page * PAGE_SIZE,
      });
      setDonations(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load donations");
    } finally {
      setLoading(false);
    }
  }, [session.accessToken, search, statusFilter, page]);

  useEffect(() => {
    void loadDonations();
  }, [loadDonations]);

  async function handleDownload(paymentAttemptId: string, kind: "certificate" | "receipt") {
    setError(null);
    setDownloadingId(`${paymentAttemptId}:${kind}`);
    try {
      const blob = await apiClient.downloadPaymentDocument(
        session.accessToken,
        paymentAttemptId,
        kind
      );
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `BWP-${kind}-${paymentAttemptId}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to download ${kind}`);
    } finally {
      setDownloadingId(null);
    }
  }

  return (
    <div>
      <h1>Donations &amp; Contributions</h1>
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}

      <div className="card">
        <div className="row" style={{ alignItems: "flex-end" }}>
          <div className="col">
            <label htmlFor="donation-search">Search Donor or Idempotency Key</label>
            <input
              id="donation-search"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(0);
              }}
              placeholder="Donor name, email, or key..."
            />
          </div>
          <div className="col">
            <label htmlFor="donation-status">Donation Status</label>
            <select
              id="donation-status"
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value as DonationIntentStatus | "");
                setPage(0);
              }}
            >
              <option value="">ALL STATUSES</option>
              <option value="PAID">PAID</option>
              <option value="PENDING_PAYMENT">PENDING_PAYMENT</option>
              <option value="CREATED">CREATED</option>
              <option value="FAILED">FAILED</option>
              <option value="REFUNDED">REFUNDED</option>
              <option value="CANCELLED">CANCELLED</option>
            </select>
          </div>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Donor</th>
                <th>Contribution</th>
                <th>Cause Allocations</th>
                <th>Status</th>
                <th>Payment</th>
                <th>Date</th>
                <th>Documents</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={7}>Loading donations and contributions...</td>
                </tr>
              ) : donations.length === 0 ? (
                <tr>
                  <td colSpan={7}>No matching donations or contributions found.</td>
                </tr>
              ) : (
                donations.map((item) => {
                  const canDownloadPdf =
                    item.status === "PAID" &&
                    item.payment_attempt_id !== null &&
                    item.verified_payment_id !== null;
                  return (
                    <tr key={item.id}>
                      <td>
                        <strong>{item.donor_full_name}</strong>
                        <div style={{ fontSize: 12, color: "#456073" }}>{item.donor_email}</div>
                      </td>
                      <td>
                        <strong>{formatPaiseToInr(item.amount_paise)}</strong>
                        <div style={{ fontSize: 12, color: "#456073" }}>{item.currency}</div>
                      </td>
                      <td>
                        {item.allocations.map((alloc) => (
                          <div key={alloc.cause_id} style={{ fontSize: 13 }}>
                            {alloc.cause_title}: {formatPaiseToInr(alloc.amount_paise)}
                          </div>
                        ))}
                      </td>
                      <td>
                        <span className="badge">{item.status}</span>
                      </td>
                      <td>
                        {item.payment_provider ? (
                          <span>
                            {item.payment_provider} ({item.payment_status})
                          </span>
                        ) : (
                          "—"
                        )}
                      </td>
                      <td>{new Date(item.created_at).toLocaleString()}</td>
                      <td>
                        {canDownloadPdf && item.payment_attempt_id ? (
                          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                            <button
                              type="button"
                              className="btn secondary"
                              disabled={downloadingId !== null}
                              onClick={() =>
                                void handleDownload(item.payment_attempt_id!, "receipt")
                              }
                            >
                              Receipt PDF
                            </button>
                            <button
                              type="button"
                              className="btn"
                              disabled={downloadingId !== null}
                              onClick={() =>
                                void handleDownload(item.payment_attempt_id!, "certificate")
                              }
                            >
                              Certificate PDF
                            </button>
                          </div>
                        ) : (
                          "—"
                        )}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        <div className="pagination-bar">
          <span style={{ fontSize: 13, color: "#456073" }}>
            Showing {donations.length} of {total} donations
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
