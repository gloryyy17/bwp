import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type {
  AuthSession,
  KYCFieldConfig,
  KYCQueueItem,
  KYCReviewAction,
  KYCStatus,
  KYCSubmissionReview,
} from "../types";

interface KycReviewPageProps {
  session: AuthSession;
}

export function KycReviewPage({ session }: KycReviewPageProps) {
  const [statusFilter, setStatusFilter] = useState<KYCStatus>("SUBMITTED");
  const [queue, setQueue] = useState<KYCQueueItem[]>([]);
  const [selected, setSelected] = useState<KYCSubmissionReview | null>(null);
  const [remarks, setRemarks] = useState("");
  const [fields, setFields] = useState<KYCFieldConfig[]>([]);
  const [newFieldKey, setNewFieldKey] = useState("");
  const [newFieldLabel, setNewFieldLabel] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const isAdmin = session.roles.includes("SUPER_ADMIN");

  const loadQueue = useCallback(async () => {
    setError(null);
    try {
      const res = await apiClient.getKycQueue(session.accessToken, statusFilter);
      setQueue(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load KYC queue");
    }
  }, [session.accessToken, statusFilter]);

  const loadFields = useCallback(async () => {
    try {
      const res = await apiClient.getKycFields(session.accessToken);
      setFields(res.fields);
    } catch {
      // ignore if fields endpoint not populated
    }
  }, [session.accessToken]);

  useEffect(() => {
    void loadQueue();
    void loadFields();
  }, [loadQueue, loadFields]);

  async function handleInspect(submissionId: string) {
    setError(null);
    try {
      const detail = await apiClient.getKycSubmissionReview(
        session.accessToken,
        submissionId
      );
      setSelected(detail);
      setRemarks("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load submission");
    }
  }

  async function handleDecision(action: KYCReviewAction) {
    if (!selected) return;
    if (action !== "APPROVE" && !remarks.trim()) {
      setError("Remarks are required when rejecting or requesting correction.");
      return;
    }
    setError(null);
    setBusy(true);
    try {
      await apiClient.decideKycSubmission(
        session.accessToken,
        selected.submission_id,
        action,
        remarks.trim() || undefined
      );
      setSelected(null);
      setRemarks("");
      await loadQueue();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to record decision");
    } finally {
      setBusy(false);
    }
  }

  async function handleAddField(e: React.FormEvent) {
    e.preventDefault();
    if (!newFieldKey.trim() || !newFieldLabel.trim()) return;
    setError(null);
    const updated: KYCFieldConfig[] = [
      ...fields,
      {
        field_key: newFieldKey.trim(),
        label: newFieldLabel.trim(),
        field_type: "text",
        required: true,
        is_active: true,
        display_order: fields.length + 1,
      },
    ];
    try {
      const res = await apiClient.updateKycFields(session.accessToken, updated);
      setFields(res.fields);
      setNewFieldKey("");
      setNewFieldLabel("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update KYC fields");
    }
  }

  return (
    <div>
      <h1>KYC Review Queue</h1>
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}

      <div className="row">
        <div className="col card">
          <div className="row" style={{ alignItems: "center", justifyContent: "space-between" }}>
            <h2 style={{ margin: 0 }}>Submissions</h2>
            <select
              aria-label="KYC Status Filter"
              style={{ width: 180, margin: 0 }}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value as KYCStatus)}
            >
              <option value="SUBMITTED">SUBMITTED</option>
              <option value="CORRECTION_REQUIRED">CORRECTION_REQUIRED</option>
              <option value="APPROVED">APPROVED</option>
              <option value="REJECTED">REJECTED</option>
            </select>
          </div>

          <table>
            <thead>
              <tr>
                <th>Applicant</th>
                <th>Document</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {queue.length === 0 ? (
                <tr>
                  <td colSpan={4}>No submissions in this status.</td>
                </tr>
              ) : (
                queue.map((item) => (
                  <tr key={item.submission_id}>
                    <td>
                      <div>{item.user_full_name}</div>
                      <small>{item.user_email}</small>
                    </td>
                    <td>{item.document_type}</td>
                    <td>
                      <span className="badge">{item.status}</span>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn secondary"
                        onClick={() => handleInspect(item.submission_id)}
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

        <div className="col card">
          <h2>Submission Review</h2>
          {!selected ? (
            <p>Select a submission from the queue to inspect documents and decide.</p>
          ) : (
            <div>
              <p>
                <strong>Applicant:</strong> {selected.user_full_name} ({selected.user_email})
              </p>
              <p>
                <strong>Document Type:</strong> {selected.document_type} |{" "}
                <span className="badge">{selected.status}</span>
              </p>
              <p>
                <strong>Private Document (expires in {selected.presigned_url_expires_in_seconds}s):</strong>{" "}
                <a href={selected.document_presigned_url} target="_blank" rel="noreferrer">
                  Open 5-min Presigned Document
                </a>
              </p>

              <div>
                <strong>Submitted Fields:</strong>
                <pre style={{ background: "#f9fafb", padding: 10, borderRadius: 6 }}>
                  {JSON.stringify(selected.submitted_data, null, 2)}
                </pre>
              </div>

              <label htmlFor="kyc-remarks">Reviewer Remarks</label>
              <textarea
                id="kyc-remarks"
                rows={3}
                value={remarks}
                onChange={(e) => setRemarks(e.target.value)}
                placeholder="Required for Reject or Request Correction"
              />

              <div className="row">
                <button
                  type="button"
                  className="btn success"
                  disabled={busy}
                  onClick={() => handleDecision("APPROVE")}
                >
                  Approve
                </button>
                <button
                  type="button"
                  className="btn secondary"
                  disabled={busy}
                  onClick={() => handleDecision("REQUEST_CORRECTION")}
                >
                  Request Correction
                </button>
                <button
                  type="button"
                  className="btn danger"
                  disabled={busy}
                  onClick={() => handleDecision("REJECT")}
                >
                  Reject
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {isAdmin && (
        <div className="card">
          <h2>Configurable KYC Fields</h2>
          <ul>
            {fields.map((f) => (
              <li key={f.field_key}>
                <code>{f.field_key}</code> — {f.label} ({f.required ? "required" : "optional"})
              </li>
            ))}
          </ul>
          <form onSubmit={handleAddField} className="row" style={{ alignItems: "flex-end" }}>
            <div className="col">
              <label htmlFor="kyc-field-key">Field Key (snake_case)</label>
              <input
                id="kyc-field-key"
                value={newFieldKey}
                onChange={(e) => setNewFieldKey(e.target.value)}
                placeholder="pan_number"
              />
            </div>
            <div className="col">
              <label htmlFor="kyc-field-label">Label</label>
              <input
                id="kyc-field-label"
                value={newFieldLabel}
                onChange={(e) => setNewFieldLabel(e.target.value)}
                placeholder="PAN Number"
              />
            </div>
            <div>
              <button className="btn" type="submit">
                Add Field
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
