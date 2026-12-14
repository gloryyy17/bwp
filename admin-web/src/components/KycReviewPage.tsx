import { useCallback, useEffect, useState, type FormEvent } from "react";
import { apiClient } from "../api/client";
import type {
  AuthSession,
  KycFieldConfig,
  KycQueueItem,
  KycReviewDetail,
  KycStatus,
} from "../types";

interface KycReviewPageProps {
  session: AuthSession;
}

export function KycReviewPage({ session }: KycReviewPageProps) {
  const [statusFilter, setStatusFilter] = useState<KycStatus>("SUBMITTED");
  const [queue, setQueue] = useState<KycQueueItem[]>([]);
  const [selected, setSelected] = useState<KycReviewDetail | null>(null);
  const [remarks, setRemarks] = useState("");
  const [fields, setFields] = useState<KycFieldConfig[]>([]);
  const [newFieldKey, setNewFieldKey] = useState("");
  const [newFieldLabel, setNewFieldLabel] = useState("");
  const [newFieldRequired, setNewFieldRequired] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const canConfigureFields =
    session.roles.includes("SUPER_ADMIN") || session.roles.includes("ADMIN");

  const loadQueue = useCallback(async () => {
    setError(null);
    try {
      const res = await apiClient.listKycQueue(session.accessToken, statusFilter);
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
      // Optional during initial preview
    }
  }, [session.accessToken]);

  useEffect(() => {
    void loadQueue();
    void loadFields();
  }, [loadQueue, loadFields]);

  async function openSubmission(submissionId: string) {
    setError(null);
    setMessage(null);
    try {
      const detail = await apiClient.getKycReview(session.accessToken, submissionId);
      setSelected(detail);
      setRemarks("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load KYC submission");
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
      setMessage(`KYC decision (${action}) saved for ${selected.user_full_name}. Synced to APK.`);
      setSelected(null);
      await loadQueue();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit decision");
    } finally {
      setBusy(false);
    }
  }

  async function handleAddField(e: FormEvent) {
    e.preventDefault();
    if (!newFieldKey.trim() || !newFieldLabel.trim()) return;
    const adminPassword = window.prompt(
      "Re-authenticate with your Admin password to update KYC fields:"
    );
    if (!adminPassword) return;
    setError(null);
    try {
      const reauth = await apiClient.reauth(session.accessToken, adminPassword);
      const updated = [
        ...fields,
        {
          field_key: newFieldKey.trim().toLowerCase(),
          label: newFieldLabel.trim(),
          field_type: "text",
          required: newFieldRequired,
          is_active: true,
          display_order: fields.length + 1,
          validation_regex: null,
        },
      ];
      const res = await apiClient.updateKycFields(
        session.accessToken,
        updated,
        reauth.reauth_token
      );
      setFields(res.fields);
      setNewFieldKey("");
      setNewFieldLabel("");
      setMessage("Updated dynamic KYC fields.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save KYC fields");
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
          <h3 style={{ margin: 0 }}>Submissions ({queue.length})</h3>
          <select
            aria-label="KYC Status Filter"
            style={{ width: 220, margin: 0 }}
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as KycStatus)}
          >
            <option value="SUBMITTED">SUBMITTED (Pending Review)</option>
            <option value="CORRECTION_REQUIRED">CORRECTION_REQUIRED</option>
            <option value="APPROVED">APPROVED</option>
            <option value="REJECTED">REJECTED</option>
          </select>
        </div>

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
            {queue.length === 0 ? (
              <tr>
                <td colSpan={6}>No submissions matching {statusFilter}.</td>
              </tr>
            ) : (
              queue.map((item) => (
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

      {selected && (
        <div className="card">
          <h3>Reviewing: {selected.user_full_name}</h3>
          <p>
            Document Type: <strong>{selected.document_type}</strong> | Current Status:{" "}
            <span className="badge">{selected.status}</span>
          </p>
          <p>
            <a href={selected.document_presigned_url} target="_blank" rel="noreferrer">
              Open 5-min Presigned Document ({selected.presigned_url_expires_in_seconds}s TTL)
            </a>
          </p>
          <pre
            style={{
              background: "#f4f8fb",
              padding: 12,
              borderRadius: 6,
              fontSize: 13,
              overflowX: "auto",
            }}
          >
            {JSON.stringify(selected.submitted_data, null, 2)}
          </pre>

          <label htmlFor="kyc-remarks">Reviewer Remarks (required for Reject / Correction)</label>
          <textarea
            id="kyc-remarks"
            rows={2}
            value={remarks}
            onChange={(e) => setRemarks(e.target.value)}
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

      {canConfigureFields && (
        <div className="card">
          <h3>Configurable KYC Fields ({fields.length})</h3>
          <form onSubmit={handleAddField} className="row" style={{ alignItems: "flex-end" }}>
            <div className="col">
              <label htmlFor="kyc-field-key">Field Key</label>
              <input
                id="kyc-field-key"
                value={newFieldKey}
                onChange={(e) => setNewFieldKey(e.target.value)}
                placeholder="pan_number"
                style={{ marginBottom: 0 }}
              />
            </div>
            <div className="col">
              <label htmlFor="kyc-field-label">Label</label>
              <input
                id="kyc-field-label"
                value={newFieldLabel}
                onChange={(e) => setNewFieldLabel(e.target.value)}
                placeholder="PAN Number"
                style={{ marginBottom: 0 }}
              />
            </div>
            <div>
              <label style={{ display: "flex", alignItems: "center", gap: 6 }}>
                <input
                  type="checkbox"
                  checked={newFieldRequired}
                  onChange={(e) => setNewFieldRequired(e.target.checked)}
                  style={{ width: "auto", margin: 0 }}
                />
                Required
              </label>
            </div>
            <div>
              <button type="submit" className="btn">
                Save KYC Fields
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
