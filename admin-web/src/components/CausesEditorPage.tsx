import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import {
  formatPaiseToInr,
  type AuthSession,
  type CauseAdminDetail,
  type CauseItem,
  type CauseStatus,
  type ContentLocale,
} from "../types";

interface CausesEditorPageProps {
  session: AuthSession;
}

const LOCALES: ContentLocale[] = ["en", "mr", "hi"];

export function CausesEditorPage({ session }: CausesEditorPageProps) {
  const [causes, setCauses] = useState<CauseItem[]>([]);
  const [selected, setSelected] = useState<CauseAdminDetail | null>(null);
  const [activeLocale, setActiveLocale] = useState<ContentLocale>("en");
  const [trTitle, setTrTitle] = useState("");
  const [trDesc, setTrDesc] = useState("");
  const [trCategory, setTrCategory] = useState("");
  const [newTitle, setNewTitle] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [newCategory, setNewCategory] = useState("Education");
  const [newMinPaise, setNewMinPaise] = useState(10000);
  const [impactTitle, setImpactTitle] = useState("");
  const [impactDesc, setImpactDesc] = useState("");
  const [impactPaise, setImpactPaise] = useState(25000);
  const [reportTitle, setReportTitle] = useState("");
  const [reportDesc, setReportDesc] = useState("");
  const [reportPaise, setReportPaise] = useState(10000);
  const [reportEvidence, setReportEvidence] = useState("reports/synthetic-receipt.pdf");
  const [error, setError] = useState<string | null>(null);

  const isAdmin = session.roles.includes("SUPER_ADMIN");

  const loadCauses = useCallback(async () => {
    setError(null);
    try {
      const res = await apiClient.listCauses(session.accessToken, "en");
      setCauses(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load causes");
    }
  }, [session.accessToken]);

  useEffect(() => {
    void loadCauses();
  }, [loadCauses]);

  function syncTranslationForm(detail: CauseAdminDetail, locale: ContentLocale) {
    const found = detail.translations.find((t) => t.locale === locale);
    setTrTitle(found?.title ?? "");
    setTrDesc(found?.description ?? "");
    setTrCategory(found?.category_label ?? detail.category);
  }

  async function handleSelectCause(causeId: string) {
    setError(null);
    try {
      const detail = await apiClient.getCauseAdminDetail(
        session.accessToken,
        causeId,
        activeLocale
      );
      setSelected(detail);
      syncTranslationForm(detail, activeLocale);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load cause detail");
    }
  }

  async function handleCreateCause(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const created = await apiClient.createCause(session.accessToken, {
        organization_user_id: session.userId,
        title: newTitle.trim(),
        description: newDesc.trim(),
        category: newCategory.trim(),
        min_allocation_paise: Number(newMinPaise),
        status: "ACTIVE",
      });
      setNewTitle("");
      setNewDesc("");
      setSelected(created);
      syncTranslationForm(created, activeLocale);
      await loadCauses();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create cause");
    }
  }

  async function handleStatusChange(status: CauseStatus) {
    if (!selected) return;
    setError(null);
    try {
      const updated = await apiClient.updateCause(session.accessToken, selected.id, {
        status,
      });
      setSelected(updated);
      await loadCauses();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update cause status");
    }
  }

  async function handleSaveTranslation(e: React.FormEvent) {
    e.preventDefault();
    if (!selected) return;
    setError(null);
    try {
      await apiClient.upsertCauseTranslation(
        session.accessToken,
        selected.id,
        activeLocale,
        {
          title: trTitle.trim(),
          description: trDesc.trim(),
          category_label: trCategory.trim(),
        }
      );
      await handleSelectCause(selected.id);
      await loadCauses();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save translation");
    }
  }

  async function handleCreateImpact(e: React.FormEvent) {
    e.preventDefault();
    if (!selected) return;
    setError(null);
    try {
      await apiClient.createImpactExample(session.accessToken, selected.id, {
        locale: activeLocale,
        title: impactTitle.trim(),
        description: impactDesc.trim(),
        amount_paise: Number(impactPaise),
      });
      setImpactTitle("");
      setImpactDesc("");
      await handleSelectCause(selected.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add impact example");
    }
  }

  async function handleDecideImpact(exampleId: string, status: "APPROVED" | "REJECTED") {
    if (!selected) return;
    setError(null);
    try {
      await apiClient.decideImpactExample(session.accessToken, exampleId, status);
      await handleSelectCause(selected.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to decide impact example");
    }
  }

  async function handleCreateReport(e: React.FormEvent) {
    e.preventDefault();
    if (!selected) return;
    setError(null);
    try {
      await apiClient.createUtilizationReport(session.accessToken, selected.id, {
        report_title: reportTitle.trim(),
        description: reportDesc.trim(),
        amount_spent_paise: Number(reportPaise),
        evidence_reference: reportEvidence.trim(),
      });
      setReportTitle("");
      setReportDesc("");
      await handleSelectCause(selected.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit utilization report");
    }
  }

  async function handleDecideReport(reportId: string, status: "VERIFIED" | "REJECTED") {
    if (!selected) return;
    setError(null);
    try {
      await apiClient.decideUtilizationReport(session.accessToken, reportId, status);
      await handleSelectCause(selected.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to verify utilization report");
    }
  }

  return (
    <div>
      <h1>Causes & Localized Content (en / mr / hi)</h1>
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}

      <div className="row">
        <div className="col card">
          <h2>Causes</h2>
          {causes.length > 0 && (
            <div className="cause-cards-grid">
              {causes.map((c) => {
                const progressPct = Math.min(
                  100,
                  Math.max(25, c.available_locales.length * 33)
                );
                return (
                  <div className="cause-card" key={`card-${c.id}`}>
                    <div className="cause-card-banner">
                      <svg
                        className="cause-card-graphic"
                        width="110"
                        height="110"
                        viewBox="0 0 110 110"
                        fill="none"
                        aria-hidden="true"
                      >
                        <circle cx="72" cy="38" r="34" fill="#1E6FA8" />
                        <circle cx="42" cy="74" r="22" fill="#FFFFFF" />
                      </svg>
                      <span className="badge">{c.category}</span>
                    </div>
                    <div className="cause-card-body">
                      <strong>{c.title}</strong>
                      <small>{formatPaiseToInr(c.min_allocation_paise)}</small>
                      <div className="progress-track" aria-label="Localization completeness">
                        <div
                          className="progress-fill"
                          style={{ width: `${progressPct}%` }}
                        />
                      </div>
                      <div className="row" style={{ alignItems: "center", justifyContent: "space-between" }}>
                        <span className="badge">{c.status}</span>
                        <button
                          type="button"
                          className="btn secondary"
                          onClick={() => handleSelectCause(c.id)}
                        >
                          Edit
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
          <table>
            <thead>
              <tr>
                <th>Title</th>
                <th>Min Allocation</th>
                <th>Status</th>
                <th>Edit</th>
              </tr>
            </thead>
            <tbody>
              {causes.map((c) => (
                <tr key={c.id}>
                  <td>{c.title}</td>
                  <td>{formatPaiseToInr(c.min_allocation_paise)}</td>
                  <td>
                    <span className="badge">{c.status}</span>
                  </td>
                  <td>
                    <button
                      type="button"
                      className="btn secondary"
                      onClick={() => handleSelectCause(c.id)}
                    >
                      Edit
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          <h3>Create Cause</h3>
          <form onSubmit={handleCreateCause}>
            <label htmlFor="cause-title">Title (EN)</label>
            <input
              id="cause-title"
              required
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
            />
            <label htmlFor="cause-desc">Description (EN)</label>
            <textarea
              id="cause-desc"
              required
              rows={2}
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
            />
            <label htmlFor="cause-cat">Category</label>
            <input
              id="cause-cat"
              required
              value={newCategory}
              onChange={(e) => setNewCategory(e.target.value)}
            />
            <label htmlFor="cause-paise">Min Allocation (paise)</label>
            <input
              id="cause-paise"
              type="number"
              min={100}
              required
              value={newMinPaise}
              onChange={(e) => setNewMinPaise(Number(e.target.value))}
            />
            <button className="btn" type="submit">
              Create Cause
            </button>
          </form>
        </div>

        <div className="col card">
          <h2>Content & Impact Editor</h2>
          {!selected ? (
            <p>Select a cause to edit translations (en/mr/hi) and impact examples.</p>
          ) : (
            <div>
              <div className="row" style={{ alignItems: "center", justifyContent: "space-between" }}>
                <strong>{selected.title}</strong>
                <select
                  aria-label="Cause Status"
                  style={{ width: 140, margin: 0 }}
                  value={selected.status}
                  onChange={(e) => handleStatusChange(e.target.value as CauseStatus)}
                >
                  <option value="ACTIVE">ACTIVE</option>
                  <option value="PAUSED">PAUSED</option>
                  <option value="CLOSED">CLOSED</option>
                </select>
              </div>

              <div className="row" style={{ marginTop: 12, marginBottom: 12 }}>
                {LOCALES.map((loc) => (
                  <button
                    key={loc}
                    type="button"
                    className={`btn ${activeLocale === loc ? "" : "secondary"}`}
                    onClick={() => {
                      setActiveLocale(loc);
                      syncTranslationForm(selected, loc);
                    }}
                  >
                    {loc.toUpperCase()}
                  </button>
                ))}
              </div>

              <form onSubmit={handleSaveTranslation}>
                <label htmlFor="tr-title">Localized Title ({activeLocale})</label>
                <input
                  id="tr-title"
                  required
                  value={trTitle}
                  onChange={(e) => setTrTitle(e.target.value)}
                />
                <label htmlFor="tr-desc">Localized Description ({activeLocale})</label>
                <textarea
                  id="tr-desc"
                  required
                  rows={3}
                  value={trDesc}
                  onChange={(e) => setTrDesc(e.target.value)}
                />
                <label htmlFor="tr-cat">Localized Category ({activeLocale})</label>
                <input
                  id="tr-cat"
                  required
                  value={trCategory}
                  onChange={(e) => setTrCategory(e.target.value)}
                />
                <button className="btn" type="submit">
                  Save {activeLocale.toUpperCase()} Translation
                </button>
              </form>

              <hr style={{ margin: "18px 0" }} />
              <h3>Impact Examples</h3>
              <ul>
                {selected.all_impact_examples.map((ex) => (
                  <li key={ex.id} style={{ marginBottom: 8 }}>
                    <strong>[{ex.locale.toUpperCase()}]</strong> {ex.title} —{" "}
                    {formatPaiseToInr(ex.amount_paise)}{" "}
                    <span className="badge">{ex.status}</span>
                    {isAdmin && ex.status === "PENDING" && (
                      <span style={{ marginLeft: 8 }}>
                        <button
                          type="button"
                          className="btn success"
                          onClick={() => handleDecideImpact(ex.id, "APPROVED")}
                        >
                          Approve
                        </button>{" "}
                        <button
                          type="button"
                          className="btn danger"
                          onClick={() => handleDecideImpact(ex.id, "REJECTED")}
                        >
                          Reject
                        </button>
                      </span>
                    )}
                  </li>
                ))}
              </ul>

              <form onSubmit={handleCreateImpact}>
                <label htmlFor="imp-title">New Impact Example Title ({activeLocale})</label>
                <input
                  id="imp-title"
                  required
                  value={impactTitle}
                  onChange={(e) => setImpactTitle(e.target.value)}
                />
                <label htmlFor="imp-desc">Description</label>
                <input
                  id="imp-desc"
                  required
                  value={impactDesc}
                  onChange={(e) => setImpactDesc(e.target.value)}
                />
                <label htmlFor="imp-paise">Amount (paise)</label>
                <input
                  id="imp-paise"
                  type="number"
                  min={100}
                  required
                  value={impactPaise}
                  onChange={(e) => setImpactPaise(Number(e.target.value))}
                />
                <button className="btn" type="submit">
                  Submit Impact Example (Pending)
                </button>
              </form>

              <hr style={{ margin: "18px 0" }} />
              <h3>Utilization Reports</h3>
              <p style={{ fontSize: 13 }}>
                Collected: {formatPaiseToInr(selected.total_collected_paise)} | Utilized:{" "}
                {formatPaiseToInr(selected.total_utilized_paise)} | Available:{" "}
                {formatPaiseToInr(selected.available_balance_paise)}
              </p>
              <ul>
                {selected.all_utilization_reports.map((rep) => (
                  <li key={rep.id} style={{ marginBottom: 8 }}>
                    <strong>{rep.report_title}</strong> —{" "}
                    {formatPaiseToInr(rep.amount_spent_paise)}{" "}
                    <span className="badge">{rep.status}</span>
                    {isAdmin && rep.status === "SUBMITTED" && (
                      <span style={{ marginLeft: 8 }}>
                        <button
                          type="button"
                          className="btn success"
                          onClick={() => handleDecideReport(rep.id, "VERIFIED")}
                        >
                          Verify
                        </button>{" "}
                        <button
                          type="button"
                          className="btn danger"
                          onClick={() => handleDecideReport(rep.id, "REJECTED")}
                        >
                          Reject
                        </button>
                      </span>
                    )}
                  </li>
                ))}
              </ul>
              <form onSubmit={handleCreateReport}>
                <label htmlFor="rep-title">Report Title</label>
                <input
                  id="rep-title"
                  required
                  value={reportTitle}
                  onChange={(e) => setReportTitle(e.target.value)}
                />
                <label htmlFor="rep-desc">Description</label>
                <input
                  id="rep-desc"
                  required
                  value={reportDesc}
                  onChange={(e) => setReportDesc(e.target.value)}
                />
                <label htmlFor="rep-paise">Amount Spent (paise)</label>
                <input
                  id="rep-paise"
                  type="number"
                  min={100}
                  required
                  value={reportPaise}
                  onChange={(e) => setReportPaise(Number(e.target.value))}
                />
                <label htmlFor="rep-evidence">Private Evidence Key</label>
                <input
                  id="rep-evidence"
                  required
                  value={reportEvidence}
                  onChange={(e) => setReportEvidence(e.target.value)}
                />
                <button className="btn" type="submit">
                  Submit Utilization Report
                </button>
              </form>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
