import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type { AuthSession, KycQueueItem, KycReviewDetail, KycStatus } from "../types";

interface KycReviewPageProps {
  session: AuthSession;
}

async function detectDocumentMimeType(blob: Blob): Promise<string> {
  const normalized = (blob.type || "").split(";")[0]?.trim().toLowerCase() ?? "";
  if (
    normalized === "application/pdf" ||
    normalized === "image/jpeg" ||
    normalized === "image/png"
  ) {
    return normalized;
  }

  if (typeof blob.slice === "function") {
    try {
      const header = new Uint8Array(await blob.slice(0, 8).arrayBuffer());
      if (
        header.length >= 5 &&
        header[0] === 0x25 &&
        header[1] === 0x50 &&
        header[2] === 0x44 &&
        header[3] === 0x46 &&
        header[4] === 0x2d
      ) {
        return "application/pdf";
      }
      if (header.length >= 3 && header[0] === 0xff && header[1] === 0xd8 && header[2] === 0xff) {
        return "image/jpeg";
      }
      if (
        header.length >= 8 &&
        header[0] === 0x89 &&
        header[1] === 0x50 &&
        header[2] === 0x4e &&
        header[3] === 0x47 &&
        header[4] === 0x0d &&
        header[5] === 0x0a &&
        header[6] === 0x1a &&
        header[7] === 0x0a
      ) {
        return "image/png";
      }
    } catch {
      // Keep reported MIME type if binary header inspection fails.
    }
  }

  return normalized || "application/octet-stream";
}

function formatDocumentLoadError(err: unknown): string {
  const raw = err instanceof Error ? err.message : "Failed to load KYC document";
  if (/no securely stored document/i.test(raw)) {
    return `${raw} Ask the applicant to re-upload a PDF, JPEG, or PNG document from the BWP mobile app.`;
  }
  if (/unavailable|decrypt|storage/i.test(raw)) {
    return `${raw} Document decryption or private storage failed. Retry or check backend storage configuration.`;
  }
  return raw;
}

export function KycReviewPage({ session }: KycReviewPageProps) {
  const [statusFilter, setStatusFilter] = useState<KycStatus>("SUBMITTED");
  const [search, setSearch] = useState("");
  const [queue, setQueue] = useState<KycQueueItem[]>([]);
  const [loadingQueue, setLoadingQueue] = useState(false);
  const [queueError, setQueueError] = useState<string | null>(null);
  const [selected, setSelected] = useState<KycReviewDetail | null>(null);
  const [remarks, setRemarks] = useState("");
  const [documentUrl, setDocumentUrl] = useState<string | null>(null);
  const [documentMimeType, setDocumentMimeType] = useState<string>("");
  const [loadingDocument, setLoadingDocument] = useState(false);
  const [documentError, setDocumentError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const clearPreview = useCallback(() => {
    setDocumentUrl(null);
    setDocumentMimeType("");
    setDocumentError(null);
  }, []);

  const loadQueue = useCallback(async () => {
    setLoadingQueue(true);
    setQueueError(null);
    setError(null);
    try {
      const response = await apiClient.listKycQueue(session.accessToken, statusFilter);
      setQueue(response.items);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to load KYC queue";
      setQueueError(msg);
      setError(msg);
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
    return () => {
      if (typeof URL.revokeObjectURL === "function") {
        URL.revokeObjectURL(documentUrl);
      }
    };
  }, [documentUrl]);

  async function openSubmission(submissionId: string) {
    setError(null);
    setMessage(null);
    clearPreview();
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
    setDocumentError(null);
    setLoadingDocument(true);
    try {
      const rawDocument = await apiClient.downloadKycDocument(
        session.accessToken,
        selected.submission_id
      );
      const detectedMime = await detectDocumentMimeType(rawDocument);
      const previewBlob =
        rawDocument.type === detectedMime || detectedMime === "application/octet-stream"
          ? rawDocument
          : new Blob([rawDocument], { type: detectedMime });
      setDocumentMimeType(detectedMime);
      setDocumentUrl(URL.createObjectURL(previewBlob));
    } catch (err) {
      setDocumentUrl(null);
      setDocumentMimeType("");
      setDocumentError(formatDocumentLoadError(err));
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
      clearPreview();
      setSelected(null);
      await loadQueue();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit decision");
    } finally {
      setBusy(false);
    }
  }

  const isPdf = documentMimeType === "application/pdf";
  const isImage = documentMimeType === "image/jpeg" || documentMimeType === "image/png";

  return (
    <div>
      <h1>KYC Verification Queue</h1>
      <p style={{ marginTop: 0, marginBottom: 14, color: "var(--text-muted)", fontSize: 13.5 }}>
        Donor KYC verification only — organization verification and approvals are managed in
        Registered Organizations.
      </p>
      {error && (
        <div className="error-banner" role="alert" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
          <span>{error}</span>
          {queueError && (
            <button type="button" className="btn secondary" onClick={() => void loadQueue()}>
              Retry Queue
            </button>
          )}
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
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center", marginBottom: 12 }}>
            <button
              type="button"
              className="btn"
              disabled={loadingDocument}
              onClick={() => void loadDocument()}
            >
              {loadingDocument
                ? "Loading secure document..."
                : documentUrl
                  ? "Reload protected document"
                  : "Load protected document"}
            </button>
            {documentUrl && (
              <button
                type="button"
                className="btn secondary"
                onClick={clearPreview}
              >
                Hide preview
              </button>
            )}
          </div>

          {documentError && (
            <div
              className="error-banner"
              role="alert"
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: 12,
                marginBottom: 14,
              }}
            >
              <span>{documentError}</span>
              <button
                type="button"
                className="btn secondary"
                disabled={loadingDocument}
                onClick={() => void loadDocument()}
              >
                Retry
              </button>
            </div>
          )}

          {documentUrl && (
            <div
              style={{
                border: "1px solid #d5e2f5",
                borderRadius: 8,
                padding: 12,
                marginBottom: 14,
                background: "#f8fafc",
              }}
            >
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  marginBottom: 10,
                }}
              >
                <strong>Protected Document Preview ({documentMimeType || "unknown"})</strong>
                <a href={documentUrl} target="_blank" rel="noopener noreferrer">
                  Open document in a new tab
                </a>
              </div>
              {isPdf ? (
                <iframe
                  title="KYC PDF Preview"
                  src={documentUrl}
                  style={{
                    width: "100%",
                    height: 520,
                    border: "1px solid #cbd5e1",
                    borderRadius: 6,
                    background: "#ffffff",
                  }}
                />
              ) : isImage ? (
                <img
                  src={documentUrl}
                  alt={`KYC ${selected.document_type} preview`}
                  style={{
                    maxWidth: "100%",
                    maxHeight: 520,
                    objectFit: "contain",
                    display: "block",
                    borderRadius: 6,
                    border: "1px solid #cbd5e1",
                    background: "#ffffff",
                  }}
                />
              ) : (
                <p style={{ margin: 0 }}>
                  Inline preview is unavailable for {documentMimeType || "this file type"}. Use the
                  link above to open or download it.
                </p>
              )}
            </div>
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
