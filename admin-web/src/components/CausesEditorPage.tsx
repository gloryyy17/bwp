import { useCallback, useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { apiClient } from "../api/client";
import {
  formatPaiseToInr,
  type AuthSession,
  type CauseItem,
  type CauseStatus,
  type ContentLocale,
} from "../types";

interface CausesEditorPageProps {
  session: AuthSession;
}

export function CausesEditorPage({ session }: CausesEditorPageProps) {
  const [causes, setCauses] = useState<CauseItem[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Create new cause toggle & fields
  const [showCreate, setShowCreate] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newCategory, setNewCategory] = useState("HEALTHCARE");
  const [newDescription, setNewDescription] = useState("");
  const [newGoalRupees, setNewGoalRupees] = useState("500000");
  const [newImageUrl, setNewImageUrl] = useState("");

  // Selected cause media, metadata & fund fields
  const [editTitle, setEditTitle] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [editCategory, setEditCategory] = useState("");
  const [editStatus, setEditStatus] = useState<CauseStatus>("ACTIVE");
  const [editImageUrl, setEditImageUrl] = useState("");
  const [editGoalRupees, setEditGoalRupees] = useState("");
  const [targetCollectedRupees, setTargetCollectedRupees] = useState("");
  const [targetUtilizedRupees, setTargetUtilizedRupees] = useState("");
  const [fundReason, setFundReason] = useState("Admin fund update synced across web & APK");

  // Localized copy editor
  const [locale, setLocale] = useState<ContentLocale>("en");
  const [trTitle, setTrTitle] = useState("");
  const [trDescription, setTrDescription] = useState("");
  const [trCategoryLabel, setTrCategoryLabel] = useState("");

  // Impact example form
  const [impactTitle, setImpactTitle] = useState("");
  const [impactDescription, setImpactDescription] = useState("");
  const [impactAmountRupees, setImpactAmountRupees] = useState("100");

  // Utilization report form
  const [reportTitle, setReportTitle] = useState("");
  const [reportDescription, setReportDescription] = useState("");
  const [reportSpentRupees, setReportSpentRupees] = useState("1000");
  const [reportEvidence, setReportEvidence] = useState("evidence-vault/receipt-2026.pdf");

  const selectedCause = causes.find((c) => c.id === selectedId) ?? null;

  const loadCauses = useCallback(async () => {
    setError(null);
    try {
      const res = await apiClient.listCauses(session.accessToken, "en");
      setCauses(res.items);
      if (!selectedId && res.items.length > 0) {
        setSelectedId(res.items[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load causes");
    }
  }, [session.accessToken, selectedId]);

  useEffect(() => {
    void loadCauses();
  }, [loadCauses]);

  useEffect(() => {
    if (!selectedCause) return;
    setEditTitle(selectedCause.title);
    setEditDescription(selectedCause.description);
    setEditCategory(selectedCause.category);
    setEditStatus(selectedCause.status);
    setEditImageUrl(selectedCause.image_url ?? "");
    setEditGoalRupees(String(Math.round(selectedCause.goal_paise / 100)));
    setTargetCollectedRupees(String(Math.round(selectedCause.total_collected_paise / 100)));
    setTargetUtilizedRupees(String(Math.round(selectedCause.total_utilized_paise / 100)));
  }, [selectedCause]);

  useEffect(() => {
    if (!selectedCause) return;
    const match = selectedCause.translations.find((t) => t.locale === locale);
    if (match) {
      setTrTitle(match.title);
      setTrDescription(match.description);
      setTrCategoryLabel(match.category_label);
    } else if (locale === "en") {
      setTrTitle(selectedCause.title);
      setTrDescription(selectedCause.description);
      setTrCategoryLabel(selectedCause.category);
    } else {
      setTrTitle("");
      setTrDescription("");
      setTrCategoryLabel("");
    }
  }, [selectedCause, locale]);

  async function handleImageFileUpload(e: ChangeEvent<HTMLInputElement>, target: "edit" | "new") {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setBusy(true);
    try {
      const uploaded = await apiClient.uploadCauseImage(session.accessToken, file);
      if (target === "new") {
        setNewImageUrl(uploaded.url);
      } else {
        setEditImageUrl(uploaded.url);
        if (selectedCause) {
          await apiClient.updateCause(session.accessToken, selectedCause.id, {
            image_url: uploaded.url,
          });
          setStatusMessage("Uploaded image and synced live to Web & Android APK.");
          await loadCauses();
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Image upload failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleCreateCause(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setStatusMessage(null);
    setBusy(true);
    try {
      const goalPaise = Math.max(100, Math.round(Number(newGoalRupees || "500000") * 100));
      const created = await apiClient.createCause(session.accessToken, {
        title: newTitle.trim(),
        category: newCategory.trim().toUpperCase(),
        description: newDescription.trim(),
        min_allocation_paise: 1000,
        goal_paise: goalPaise,
        image_url: newImageUrl.trim() || null,
      });
      setShowCreate(false);
      setNewTitle("");
      setNewDescription("");
      setNewImageUrl("");
      setSelectedId(created.id);
      setStatusMessage("Created new welfare cause and synced live.");
      await loadCauses();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create cause");
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveDetailsAndImage(e: FormEvent) {
    e.preventDefault();
    if (!selectedCause) return;
    setError(null);
    setStatusMessage(null);
    setBusy(true);
    try {
      const goalPaise = Math.max(100, Math.round(Number(editGoalRupees || "500000") * 100));
      await apiClient.updateCause(session.accessToken, selectedCause.id, {
        title: editTitle.trim(),
        description: editDescription.trim(),
        category: editCategory.trim().toUpperCase(),
        status: editStatus,
        goal_paise: goalPaise,
        image_url: editImageUrl.trim(),
      });
      setStatusMessage("Saved cause details & image — synced live to Web & Android APK.");
      await loadCauses();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save cause details");
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveFunds(e: FormEvent) {
    e.preventDefault();
    if (!selectedCause) return;
    setError(null);
    setStatusMessage(null);
    setBusy(true);
    try {
      await apiClient.updateCauseFunds(session.accessToken, selectedCause.id, {
        goal_paise: Math.max(100, Math.round(Number(editGoalRupees || "500000") * 100)),
        target_collected_paise: Math.max(
          0,
          Math.round(Number(targetCollectedRupees || "0") * 100)
        ),
        target_utilized_paise: Math.max(
          0,
          Math.round(Number(targetUtilizedRupees || "0") * 100)
        ),
        reason: fundReason.trim() || "Admin fund sync update",
      });
      setStatusMessage(
        "Audited funds updated in Ledger & Utilization Reports — synced live to Web & Android APK."
      );
      await loadCauses();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update cause funds");
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveTranslation(e: FormEvent) {
    e.preventDefault();
    if (!selectedCause) return;
    setError(null);
    setStatusMessage(null);
    setBusy(true);
    try {
      await apiClient.upsertTranslations(session.accessToken, selectedCause.id, [
        {
          locale,
          title: trTitle,
          description: trDescription,
          category_label: trCategoryLabel,
        },
      ]);
      setStatusMessage(`Saved ${locale.toUpperCase()} translation.`);
      await loadCauses();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save translation");
    } finally {
      setBusy(false);
    }
  }

  async function handleAddImpact(e: FormEvent) {
    e.preventDefault();
    if (!selectedCause) return;
    setError(null);
    setStatusMessage(null);
    setBusy(true);
    try {
      const created = await apiClient.createImpactExample(session.accessToken, selectedCause.id, {
        locale,
        title: impactTitle,
        description: impactDescription,
        amount_paise: Math.max(100, Math.round(Number(impactAmountRupees || "100") * 100)),
      });
      await apiClient.reviewImpactExample(session.accessToken, created.id, "APPROVED");
      setImpactTitle("");
      setImpactDescription("");
      setStatusMessage("Added and approved impact example.");
      await loadCauses();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add impact example");
    } finally {
      setBusy(false);
    }
  }

  async function handleAddUtilization(e: FormEvent) {
    e.preventDefault();
    if (!selectedCause) return;
    setError(null);
    setStatusMessage(null);
    setBusy(true);
    try {
      const created = await apiClient.submitUtilizationReport(
        session.accessToken,
        selectedCause.id,
        {
          report_title: reportTitle,
          description: reportDescription,
          amount_spent_paise: Math.max(100, Math.round(Number(reportSpentRupees || "1000") * 100)),
          evidence_reference: reportEvidence,
        }
      );
      await apiClient.verifyUtilizationReport(session.accessToken, created.id, "VERIFIED");
      setReportTitle("");
      setReportDescription("");
      setStatusMessage("Submitted and verified utilization report.");
      await loadCauses();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit utilization report");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
        <h1 style={{ margin: 0 }}>Causes, Images &amp; Live Funds Sync</h1>
        <button
          type="button"
          className="btn"
          onClick={() => setShowCreate((prev) => !prev)}
        >
          {showCreate ? "Close New Cause Form" : "+ New Welfare Cause"}
        </button>
      </div>

      {error && (
        <div className="error-banner" role="alert" style={{ marginTop: 12 }}>
          {error}
        </div>
      )}
      {statusMessage && (
        <div
          style={{
            background: "#eafaf1",
            border: "1px solid #27ae60",
            color: "#1e8449",
            padding: "10px 14px",
            borderRadius: 6,
            marginTop: 12,
            marginBottom: 14,
          }}
        >
          {statusMessage}
        </div>
      )}

      {showCreate && (
        <div className="card" style={{ marginTop: 14 }}>
          <h3>Create New Welfare Cause</h3>
          <form onSubmit={handleCreateCause}>
            <div className="row">
              <div className="col">
                <label htmlFor="new-cause-title">Title</label>
                <input
                  id="new-cause-title"
                  required
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                />
              </div>
              <div className="col">
                <label htmlFor="new-cause-cat">Category</label>
                <input
                  id="new-cause-cat"
                  required
                  value={newCategory}
                  onChange={(e) => setNewCategory(e.target.value)}
                />
              </div>
              <div className="col">
                <label htmlFor="new-cause-goal">Goal (INR ₹)</label>
                <input
                  id="new-cause-goal"
                  type="number"
                  min={100}
                  required
                  value={newGoalRupees}
                  onChange={(e) => setNewGoalRupees(e.target.value)}
                />
              </div>
            </div>
            <label htmlFor="new-cause-desc">Description</label>
            <textarea
              id="new-cause-desc"
              rows={2}
              required
              value={newDescription}
              onChange={(e) => setNewDescription(e.target.value)}
            />
            <div className="row" style={{ alignItems: "flex-end" }}>
              <div className="col">
                <label htmlFor="new-cause-img">Banner Image URL (or upload file)</label>
                <input
                  id="new-cause-img"
                  value={newImageUrl}
                  onChange={(e) => setNewImageUrl(e.target.value)}
                  placeholder="https://... or /api/v1/media/..."
                />
              </div>
              <div className="col">
                <label htmlFor="new-cause-upload">Upload Cause Image</label>
                <input
                  id="new-cause-upload"
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  onChange={(e) => void handleImageFileUpload(e, "new")}
                />
              </div>
            </div>
            <button type="submit" className="btn success" disabled={busy}>
              Create Cause
            </button>
          </form>
        </div>
      )}

      <div className="card" style={{ marginTop: 14 }}>
        <h3>All Welfare Causes ({causes.length})</h3>
        <table>
          <thead>
            <tr>
              <th>Banner</th>
              <th>Title</th>
              <th>Status</th>
              <th>Collected / Goal</th>
              <th>Utilized</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {causes.map((cause) => (
              <tr key={cause.id}>
                <td>
                  {cause.image_url ? (
                    <img
                      src={apiClient.resolveMediaUrl(cause.image_url) ?? undefined}
                      alt={cause.title}
                      style={{ width: 64, height: 40, objectFit: "cover", borderRadius: 6 }}
                    />
                  ) : (
                    <span className="badge">NO IMG</span>
                  )}
                </td>
                <td>
                  <strong>{cause.title}</strong>
                  <div style={{ fontSize: 12, color: "#456073" }}>{cause.category}</div>
                </td>
                <td>
                  <span className="badge">{cause.status}</span>
                </td>
                <td>
                  {formatPaiseToInr(cause.total_collected_paise)} /{" "}
                  {formatPaiseToInr(cause.goal_paise)}
                </td>
                <td>{formatPaiseToInr(cause.total_utilized_paise)}</td>
                <td>
                  <button
                    type="button"
                    className={`btn ${selectedId === cause.id ? "" : "secondary"}`}
                    onClick={() => setSelectedId(cause.id)}
                  >
                    {selectedId === cause.id ? "Editing" : "Manage"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selectedCause && (
        <>
          <div className="row">
            <div className="col card">
              <h3>1. Cause Banner Image &amp; Details</h3>
              {editImageUrl && (
                <div style={{ marginBottom: 12 }}>
                  <img
                    src={apiClient.resolveMediaUrl(editImageUrl) ?? undefined}
                    alt={editTitle}
                    style={{
                      width: "100%",
                      maxHeight: 190,
                      objectFit: "cover",
                      borderRadius: 8,
                      border: "1px solid #d5e2ea",
                    }}
                  />
                </div>
              )}
              <form onSubmit={handleSaveDetailsAndImage}>
                <label htmlFor="edit-cause-img-url">Banner Image URL</label>
                <input
                  id="edit-cause-img-url"
                  value={editImageUrl}
                  onChange={(e) => setEditImageUrl(e.target.value)}
                  placeholder="https://... or /api/v1/media/..."
                />
                <label htmlFor="edit-cause-upload">Upload New Image File (PNG/JPG/WEBP)</label>
                <input
                  id="edit-cause-upload"
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  onChange={(e) => void handleImageFileUpload(e, "edit")}
                />

                <label htmlFor="edit-cause-title">Title (EN)</label>
                <input
                  id="edit-cause-title"
                  required
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                />

                <div className="row">
                  <div className="col">
                    <label htmlFor="edit-cause-cat">Category</label>
                    <input
                      id="edit-cause-cat"
                      required
                      value={editCategory}
                      onChange={(e) => setEditCategory(e.target.value)}
                    />
                  </div>
                  <div className="col">
                    <label htmlFor="edit-cause-status">Status</label>
                    <select
                      id="edit-cause-status"
                      value={editStatus}
                      onChange={(e) => setEditStatus(e.target.value as CauseStatus)}
                    >
                      <option value="ACTIVE">ACTIVE</option>
                      <option value="PAUSED">PAUSED</option>
                      <option value="CLOSED">CLOSED</option>
                    </select>
                  </div>
                </div>

                <label htmlFor="edit-cause-desc">Description</label>
                <textarea
                  id="edit-cause-desc"
                  rows={2}
                  required
                  value={editDescription}
                  onChange={(e) => setEditDescription(e.target.value)}
                />

                <button type="submit" className="btn" disabled={busy}>
                  Save Image &amp; Details
                </button>
              </form>
            </div>

            <div className="col card">
              <h3>2. Real-Time Funds Control (INR ₹)</h3>
              <p style={{ marginTop: 0, fontSize: 13, color: "#456073" }}>
                Updates create audited Ledger &amp; Utilization Report records and immediately sync
                across Admin Web, Transparency Dashboard, and Android APK.
              </p>
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(3, 1fr)",
                  gap: 8,
                  marginBottom: 14,
                  background: "#f4f8fb",
                  padding: 10,
                  borderRadius: 6,
                }}
              >
                <div>
                  <div style={{ fontSize: 11, color: "#456073" }}>Collected</div>
                  <strong>{formatPaiseToInr(selectedCause.total_collected_paise)}</strong>
                </div>
                <div>
                  <div style={{ fontSize: 11, color: "#456073" }}>Utilized</div>
                  <strong>{formatPaiseToInr(selectedCause.total_utilized_paise)}</strong>
                </div>
                <div>
                  <div style={{ fontSize: 11, color: "#456073" }}>Remaining</div>
                  <strong>{formatPaiseToInr(selectedCause.available_balance_paise)}</strong>
                </div>
              </div>

              <form onSubmit={handleSaveFunds}>
                <label htmlFor="fund-goal">Funding Goal (INR ₹)</label>
                <input
                  id="fund-goal"
                  type="number"
                  min={100}
                  required
                  value={editGoalRupees}
                  onChange={(e) => setEditGoalRupees(e.target.value)}
                />

                <label htmlFor="fund-collected">Total Collected Funds (INR ₹)</label>
                <input
                  id="fund-collected"
                  type="number"
                  min={0}
                  required
                  value={targetCollectedRupees}
                  onChange={(e) => setTargetCollectedRupees(e.target.value)}
                />

                <label htmlFor="fund-utilized">Total Utilized Funds (INR ₹)</label>
                <input
                  id="fund-utilized"
                  type="number"
                  min={0}
                  required
                  value={targetUtilizedRupees}
                  onChange={(e) => setTargetUtilizedRupees(e.target.value)}
                />

                <label htmlFor="fund-reason">Mandatory Audit Reason</label>
                <input
                  id="fund-reason"
                  required
                  value={fundReason}
                  onChange={(e) => setFundReason(e.target.value)}
                />

                <button type="submit" className="btn success" disabled={busy}>
                  Apply Fund Update &amp; Sync Live
                </button>
              </form>
            </div>
          </div>

          <div className="row">
            <div className="col card">
              <h3>3. Localized Copy ({locale.toUpperCase()})</h3>
              <form onSubmit={handleSaveTranslation}>
                <label htmlFor="cause-locale-select">Language</label>
                <select
                  id="cause-locale-select"
                  value={locale}
                  onChange={(e) => setLocale(e.target.value as ContentLocale)}
                >
                  <option value="en">English (en)</option>
                  <option value="mr">Marathi (mr)</option>
                  <option value="hi">Hindi (hi)</option>
                </select>

                <label htmlFor="cause-tr-title">Localized Title</label>
                <input
                  id="cause-tr-title"
                  required
                  value={trTitle}
                  onChange={(e) => setTrTitle(e.target.value)}
                />

                <label htmlFor="cause-tr-cat">Localized Category Label</label>
                <input
                  id="cause-tr-cat"
                  required
                  value={trCategoryLabel}
                  onChange={(e) => setTrCategoryLabel(e.target.value)}
                />

                <label htmlFor="cause-tr-desc">Localized Description</label>
                <textarea
                  id="cause-tr-desc"
                  rows={2}
                  required
                  value={trDescription}
                  onChange={(e) => setTrDescription(e.target.value)}
                />

                <button type="submit" className="btn" disabled={busy}>
                  Save {locale.toUpperCase()} Copy
                </button>
              </form>
            </div>

            <div className="col card">
              <h3>4. Add Impact Example or Utilization Report</h3>
              <form onSubmit={handleAddImpact} style={{ marginBottom: 16 }}>
                <label htmlFor="impact-title">Impact Example Title</label>
                <input
                  id="impact-title"
                  required
                  value={impactTitle}
                  onChange={(e) => setImpactTitle(e.target.value)}
                  placeholder="10 Warm Vihara Meals"
                />
                <div className="row">
                  <div className="col">
                    <label htmlFor="impact-amount">Amount (INR ₹)</label>
                    <input
                      id="impact-amount"
                      type="number"
                      min={1}
                      required
                      value={impactAmountRupees}
                      onChange={(e) => setImpactAmountRupees(e.target.value)}
                    />
                  </div>
                  <div className="col">
                    <label htmlFor="impact-desc">Description</label>
                    <input
                      id="impact-desc"
                      required
                      value={impactDescription}
                      onChange={(e) => setImpactDescription(e.target.value)}
                    />
                  </div>
                </div>
                <button type="submit" className="btn secondary" disabled={busy}>
                  Add &amp; Approve Impact Example
                </button>
              </form>

              <hr style={{ border: "none", borderTop: "1px solid #d5e2ea", margin: "12px 0" }} />

              <form onSubmit={handleAddUtilization}>
                <label htmlFor="rep-title">New Verified Utilization Report Title</label>
                <input
                  id="rep-title"
                  required
                  value={reportTitle}
                  onChange={(e) => setReportTitle(e.target.value)}
                  placeholder="Q1 Medical Camp Procurement"
                />
                <div className="row">
                  <div className="col">
                    <label htmlFor="rep-amount">Spent (INR ₹)</label>
                    <input
                      id="rep-amount"
                      type="number"
                      min={1}
                      required
                      value={reportSpentRupees}
                      onChange={(e) => setReportSpentRupees(e.target.value)}
                    />
                  </div>
                  <div className="col">
                    <label htmlFor="rep-evidence">Evidence Ref</label>
                    <input
                      id="rep-evidence"
                      required
                      value={reportEvidence}
                      onChange={(e) => setReportEvidence(e.target.value)}
                    />
                  </div>
                </div>
                <label htmlFor="rep-desc">Report Description</label>
                <input
                  id="rep-desc"
                  required
                  value={reportDescription}
                  onChange={(e) => setReportDescription(e.target.value)}
                />
                <button type="submit" className="btn success" disabled={busy}>
                  Submit &amp; Verify Utilization Report
                </button>
              </form>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
