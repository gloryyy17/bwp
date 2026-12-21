import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type { AuthSession, KycQueueItem, KycReviewDetail, KycStatus } from "../types";

interface KycReviewPageProps {
  session: AuthSession;
}

export function KycReviewPage({ session }: KycReviewPageProps) {
  const [statusFilter, setStatusFilter] = useState<KycStatus>("SUBMITTED");
  const [search, setSearch] = useState("");
  const [queue, setQueue] = useState<KycQueueItem[]>([]);
  const [loadingQueue, setLoadingQueue] = useState(false);
  const [selected, setSelected] = useState<KycReviewDetail | null>(null);
  const [remarks, setRemarks] = useState("");
  const [documentUrl, setDocumentUrl] = useState<string | null>(null);
  const [loadingDocument, setLoadingDocument] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const loadQueue = useCallback(async () => {
    setLoadingQueue(true);
    setError(null);
    try {
      const response = await apiClient.listKycQueue(session.accessToken, statusFilter);
      setQueue(response.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load KYC queue");
    } finally {
      setLoadingQueue(false);
    }
  }, [session.accessToken, statusFilter]);

  const filteredQueue = queue.filter((item) => {
    const term = search.trim().toLowerCase();
    if (!term) return true;
    return (
      item.user_full_name.toLowerCase().includes(term) ||
      item.user_email.toLowerCase().includes(term) ||
      item.document_type.toLowerCase().includes(term)
    );
  });

  useEffect(() => {
    void loadQueue();
  }, [loadQueue]);

  useEffect(() => {
    if (!documentUrl) return;
    return () => URL.revokeObjectURL(documentUrl);
  }, [documentUrl]);

  async function openSubmission(submissionId: string) {
    setError(null);
    setMessage(null);
    setDocumentUrl(null);
    try {
      const detail = await apiClient.getKycReview(session.accessToken, submissionId);
      setSelected(detail);
      setRemarks("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load KYC submission");
    }
  }

  async function loadDocument() {
    if (!selected) return;
    setError(null);
    setLoadingDocument(true);
    try {
      const document = await apiClient.downloadKycDocument(
        session.accessToken,
        selected.submission_id
      );
      setDocumentUrl(URL.createObjectURL(document));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load KYC document");
    } finally {
      setLoadingDocument(false);
    }
  }

  async function handleDecision(action: "APPROVE" | "REJECT" | "REQUEST_CORRECTION") {
    if (!selected) return;
    if ((action === "REJECT" || action === "REQUEST_CORRECTION") && !remarks.trim()) {
      setError("Remarks are mandatory when rejecting or requesting correction.");
      return;
    }
    setError(null);
    setBusy(true);
    try {
      await apiClient.decideKyc(session.accessToken, selected.submission_id, action, remarks.trim());
      setMessage(`KYC decision (${action}) saved for ${selected.user_full_name}.`);
      setDocumentUrl(null);
      setSelected(null);
      await loadQueue();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit decision");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <h1>KYC Verification Queue</h1>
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
        <div className="row" style={{ alignItems: "center", justifyContent: "space-between" }}>
          <h3 style={{ margin: 0 }}>Submissions ({filteredQueue.length})</h3>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
            <input
              aria-label="Search KYC Queue"
              style={{ width: 220, margin: 0 }}
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search donor or email..."
            />
            <select
              aria-label="KYC Status Filter"
              style={{ width: 220, margin: 0 }}
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value as KycStatus)}
            >
              <option value="SUBMITTED">SUBMITTED (Pending Review)</option>
              <option value="CORRECTION_REQUIRED">CORRECTION_REQUIRED</option>
              <option value="APPROVED">APPROVED</option>
              <option value="REJECTED">REJECTED</option>
            </select>
          </div>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Donor Name</th>
                <th>Email</th>
                <th>Document</th>
                <th>Status</th>
                <th>Submitted</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {loadingQueue ? (
                <tr>
                  <td colSpan={6}>Loading KYC submissions...</td>
                </tr>
              ) : filteredQueue.length === 0 ? (
                <tr>
                  <td colSpan={6}>No submissions matching {statusFilter}.</td>
                </tr>
              ) : (
                filteredQueue.map((item) => (
                  <tr key={item.submission_id}>
                    <td>{item.user_full_name}</td>
                    <td>{item.user_email}</td>
                    <td>{item.document_type}</td>
                    <td>
                      <span className="badge">{item.status}</span>
                    </td>
                    <td>{new Date(item.submitted_at).toLocaleString()}</td>
                    <td>
                      <button
                        type="button"
                        className="btn"
                        onClick={() => void openSubmission(item.submission_id)}
                      >
                        Review
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {selected && (
        <div className="card">
          <h3>Reviewing: {selected.user_full_name}</h3>
          <p>
            Donor: <strong>{selected.user_email}</strong>
          </p>
          <p>
            Document Type: <strong>{selected.document_type}</strong> | Current Status:{" "}
            <span className="badge">{selected.status}</span>
          </p>
          <p>Submitted: {new Date(selected.submitted_at).toLocaleString()}</p>
          <button
            type="button"
            className="btn"
            disabled={loadingDocument}
            onClick={() => void loadDocument()}
          >
            {loadingDocument ? "Loading secure document..." : "Load protected document"}
          </button>
          {documentUrl && (
            <p>
              <a href={documentUrl} target="_blank" rel="noopener noreferrer">
                Open document in a new tab
              </a>
            </p>
          )}

          <label htmlFor="kyc-remarks">Reviewer Remarks (required for Reject / Correction)</label>
          <textarea
            id="kyc-remarks"
            rows={2}
            value={remarks}
            onChange={(event) => setRemarks(event.target.value)}
            placeholder="Reason or verification notes..."
          />

          <div className="row">
            <button
              type="button"
              className="btn success"
              disabled={busy}
              onClick={() => void handleDecision("APPROVE")}
            >
              Approve KYC
            </button>
            <button
              type="button"
              className="btn secondary"
              disabled={busy}
              onClick={() => void handleDecision("REQUEST_CORRECTION")}
            >
              Request Correction
            </button>
            <button
              type="button"
              className="btn danger"
              disabled={busy}
              onClick={() => void handleDecision("REJECT")}
            >
              Reject KYC
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
