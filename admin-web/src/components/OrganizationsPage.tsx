import { useCallback, useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { apiClient } from "../api/client";
import type {
  AuthSession,
  OrganizationDocumentItem,
  OrganizationDocumentKind,
  OrganizationItem,
  OrganizationReviewAction,
  OrganizationStatus,
} from "../types";

interface OrganizationsPageProps {
  session: AuthSession;
}

const PAGE_SIZE = 50;
const DOCUMENT_KINDS: OrganizationDocumentKind[] = ["CERTIFICATE", "LOGO", "PAN_CARD"];

const KIND_LABELS: Record<OrganizationDocumentKind, string> = {
  CERTIFICATE: "Certificate of Organization",
  LOGO: "Organization Logo",
  PAN_CARD: "PAN Card Detail",
};

function findDoc(
  org: OrganizationItem,
  kind: OrganizationDocumentKind
): OrganizationDocumentItem | undefined {
  return org.documents.find((d) => d.document_kind === kind);
}

function isPreviewableDocument(
  doc: OrganizationDocumentItem | undefined,
  kind: OrganizationDocumentKind
): boolean {
  if (!doc) return false;
  const mime = doc.content_type.toLowerCase();
  return kind === "LOGO" || mime.startsWith("image/") || mime === "application/pdf";
}

function isPdfDocument(doc: OrganizationDocumentItem | undefined): boolean {
  return (doc?.content_type ?? "").toLowerCase() === "application/pdf";
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  const kb = bytes / 1024;
  if (kb < 1024) return `${kb.toFixed(kb >= 100 ? 0 : 1)} KB`;
  return `${(kb / 1024).toFixed(2)} MB`;
}

function formatTimestamp(iso: string | null | undefined): string {
  if (!iso) return "—";
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return iso;
  return parsed.toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function extensionForMime(contentType: string | undefined): string {
  switch ((contentType ?? "").toLowerCase()) {
    case "application/pdf":
      return "pdf";
    case "image/jpeg":
      return "jpg";
    case "image/png":
      return "png";
    default:
      return "bin";
  }
}

export function OrganizationsPage({ session }: OrganizationsPageProps) {
  const [organizations, setOrganizations] = useState<OrganizationItem[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<OrganizationStatus | "">("");
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  // Selected organization verification review + moderation edit state
  const [reviewRemarks, setReviewRemarks] = useState("");
  const [editStatus, setEditStatus] = useState<OrganizationStatus>("PENDING");
  const [editPhone, setEditPhone] = useState("");
  const [editConcernedPerson, setEditConcernedPerson] = useState("");
  const [editAddress, setEditAddress] = useState("");
  const [editCity, setEditCity] = useState("");
  const [editState, setEditState] = useState("");
  const [editCountry, setEditCountry] = useState("");
  const [editPanNumber, setEditPanNumber] = useState("");
  const [docPreviews, setDocPreviews] = useState<Partial<Record<OrganizationDocumentKind, string>>>({});

  const selectedOrg = organizations.find((o) => o.id === selectedId) ?? null;

  const loadOrganizations = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const res = await apiClient.listOrganizations(
        session.accessToken,
        search,
        PAGE_SIZE,
        offset,
        statusFilter
      );
      setOrganizations(res.items);
      setTotal(res.total);
      setSelectedId((prev) => {
        if (prev && res.items.some((o) => o.id === prev)) return prev;
        return res.items[0]?.id ?? null;
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load registered organizations");
    } finally {
      setLoading(false);
    }
  }, [session.accessToken, search, offset, statusFilter]);

  useEffect(() => {
    void loadOrganizations();
  }, [loadOrganizations]);

  useEffect(() => {
    if (!selectedOrg) return;
    setEditStatus(selectedOrg.status);
    setEditPhone(selectedOrg.phone);
    setEditConcernedPerson(selectedOrg.concerned_person);
    setEditAddress(selectedOrg.address);
    setEditCity(selectedOrg.city ?? "");
    setEditState(selectedOrg.state ?? "");
    setEditCountry(selectedOrg.country);
    setEditPanNumber(selectedOrg.pan_number ?? "");
    setReviewRemarks(selectedOrg.review_remarks ?? "");
  }, [selectedOrg]);

  // Build a stable cache key for previewable documents belonging to the selected org
  const previewKey = selectedOrg
    ? DOCUMENT_KINDS.map((kind) => {
        const doc = findDoc(selectedOrg, kind);
        return isPreviewableDocument(doc, kind) && doc ? `${kind}:${doc.id}:${doc.updated_at}` : "";
      })
        .filter(Boolean)
        .join("|")
    : "";

  // Load authenticated blob previews for LOGO, images, and PDF certificates with cleanup
  useEffect(() => {
    let active = true;
    const createdUrls: string[] = [];
    setDocPreviews({});

    if (!selectedOrg || !previewKey) {
      return undefined;
    }

    const targets = DOCUMENT_KINDS.filter((kind) =>
      isPreviewableDocument(findDoc(selectedOrg, kind), kind)
    );

    Promise.all(
      targets.map(async (kind) => {
        try {
          const blob = await apiClient.downloadOrganizationDocument(
            session.accessToken,
            selectedOrg.id,
            kind
          );
          if (!active) return null;
          const url = URL.createObjectURL(blob);
          createdUrls.push(url);
          return [kind, url] as const;
        } catch {
          return null;
        }
      })
    ).then((entries) => {
      if (!active) return;
      const next: Partial<Record<OrganizationDocumentKind, string>> = {};
      for (const entry of entries) {
        if (entry) {
          next[entry[0]] = entry[1];
        }
      }
      setDocPreviews(next);
    });

    return () => {
      active = false;
      if (typeof URL.revokeObjectURL === "function") {
        for (const url of createdUrls) {
          URL.revokeObjectURL(url);
        }
      }
    };
  }, [session.accessToken, selectedOrg?.id, previewKey]);

  async function handleReviewOrganization(action: OrganizationReviewAction) {
    if (!selectedOrg) return;
    const cleanedRemarks = reviewRemarks.trim();
    if ((action === "REJECT" || action === "SUSPEND") && !cleanedRemarks) {
      setError("Remarks are required when rejecting or suspending an organization.");
      return;
    }
    setError(null);
    setStatusMessage(null);
    setBusy(true);
    try {
      const updated = await apiClient.reviewOrganization(session.accessToken, selectedOrg.id, {
        action,
        remarks: cleanedRemarks || null,
      });
      setStatusMessage(
        `Organization "${updated.organization_name}" marked as ${updated.status}.`
      );
      await loadOrganizations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to review organization");
    } finally {
      setBusy(false);
    }
  }

  async function handleUpdateSelected(e: FormEvent) {
    e.preventDefault();
    if (!selectedOrg) return;
    setError(null);
    setStatusMessage(null);
    setBusy(true);
    try {
      await apiClient.updateOrganization(session.accessToken, selectedOrg.id, {
        phone: editPhone.trim(),
        concerned_person: editConcernedPerson.trim(),
        address: editAddress.trim(),
        city: editCity.trim() || null,
        state: editState.trim() || null,
        country: editCountry.trim(),
        pan_number: editPanNumber.trim() || null,
        status: editStatus,
      });
      setStatusMessage(`Updated details for "${selectedOrg.organization_name}".`);
      await loadOrganizations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update organization");
    } finally {
      setBusy(false);
    }
  }

  async function handleReplaceDocument(
    e: ChangeEvent<HTMLInputElement>,
    kind: OrganizationDocumentKind
  ) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file || !selectedOrg) return;
    setError(null);
    setStatusMessage(null);
    setBusy(true);
    try {
      await apiClient.uploadOrganizationDocument(session.accessToken, selectedOrg.id, kind, file);
      setStatusMessage(`Uploaded ${KIND_LABELS[kind]} for "${selectedOrg.organization_name}".`);
      await loadOrganizations();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to upload ${KIND_LABELS[kind]}`);
    } finally {
      setBusy(false);
    }
  }

  async function handleDownloadDocument(kind: OrganizationDocumentKind) {
    if (!selectedOrg) return;
    setError(null);
    try {
      const blob = await apiClient.downloadOrganizationDocument(
        session.accessToken,
        selectedOrg.id,
        kind
      );
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.target = "_blank";
      const doc = findDoc(selectedOrg, kind);
      const ext = extensionForMime(doc?.content_type);
      const fallbackName = `${selectedOrg.organization_name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}-${kind.toLowerCase()}.${ext}`;
      link.download = doc?.original_filename || fallbackName;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => {
        if (typeof URL.revokeObjectURL === "function") {
          URL.revokeObjectURL(url);
        }
      }, 5000);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Download failed");
    }
  }

  return (
    <div>
      <div className="overview-chart-header">
        <div>
          <h1 style={{ marginBottom: 4 }}>Registered Organizations</h1>
          <p style={{ margin: 0, fontSize: 13.5, color: "var(--text-muted)" }}>
            Review and manage organizations registered from the APK, along with their encrypted
            certificates, logos, and PAN card documents.
          </p>
        </div>
        <div className="badge" aria-label="Total registered organizations">
          {total} Registered
        </div>
      </div>

      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      {statusMessage && (
        <div className="card" style={{ borderColor: "#2563eb" }}>
          <strong>{statusMessage}</strong>
        </div>
      )}

      <div className="card">
        <div className="row" style={{ alignItems: "flex-end", marginBottom: 12 }}>
          <div className="col" style={{ maxWidth: 420 }}>
            <label htmlFor="org-search">Search Registered Organizations</label>
            <input
              id="org-search"
              placeholder="Search name, email, person, city, state, country, PAN..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setOffset(0);
              }}
              style={{ marginBottom: 0 }}
            />
          </div>
          <div className="col" style={{ maxWidth: 220 }}>
            <label htmlFor="org-status-filter">Status Filter</label>
            <select
              id="org-status-filter"
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value as OrganizationStatus | "");
                setOffset(0);
              }}
              style={{ marginBottom: 0 }}
            >
              <option value="">All Statuses</option>
              <option value="PENDING">PENDING</option>
              <option value="APPROVED">APPROVED</option>
              <option value="REJECTED">REJECTED</option>
              <option value="SUSPENDED">SUSPENDED</option>
              <option value="ACTIVE">ACTIVE</option>
            </select>
          </div>
        </div>

        {loading && organizations.length === 0 ? (
          <p>Loading organizations...</p>
        ) : organizations.length === 0 ? (
          <p>No organizations have registered from the APK yet.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Organization Name</th>
                  <th>Email</th>
                  <th>Phone No</th>
                  <th>Concerned Person</th>
                  <th>Location</th>
                  <th>PAN Number</th>
                  <th>Documents</th>
                  <th>Status</th>
                  <th>Registered At</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {organizations.map((org) => {
                  const hasCert = Boolean(findDoc(org, "CERTIFICATE"));
                  const hasLogo = Boolean(findDoc(org, "LOGO"));
                  const hasPan = Boolean(findDoc(org, "PAN_CARD"));
                  const location = [org.city, org.state, org.country].filter(Boolean).join(", ");
                  return (
                    <tr key={org.id}>
                      <td>
                        <strong>{org.organization_name}</strong>
                      </td>
                      <td>{org.email}</td>
                      <td>{org.phone}</td>
                      <td>{org.concerned_person}</td>
                      <td>{location}</td>
                      <td>{org.pan_number || "—"}</td>
                      <td style={{ whiteSpace: "nowrap" }}>
                        <span className="badge" style={{ marginRight: 4 }}>
                          {hasCert ? "Cert ✓" : "Cert —"}
                        </span>
                        <span className="badge" style={{ marginRight: 4 }}>
                          {hasLogo ? "Logo ✓" : "Logo —"}
                        </span>
                        <span className="badge">{hasPan ? "PAN ✓" : "PAN —"}</span>
                      </td>
                      <td>
                        <span className="badge">{org.status}</span>
                      </td>
                      <td style={{ whiteSpace: "nowrap" }}>{formatTimestamp(org.created_at)}</td>
                      <td>
                        <button
                          type="button"
                          className="btn secondary"
                          onClick={() => setSelectedId(org.id)}
                        >
                          {selectedId === org.id ? "Viewing" : "View Details"}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {total > PAGE_SIZE && (
          <div className="pagination-bar">
            <span style={{ fontSize: 13 }}>
              Showing {offset + 1}–{Math.min(offset + PAGE_SIZE, total)} of {total}
            </span>
            <div style={{ display: "flex", gap: 8 }}>
              <button
                type="button"
                className="btn secondary"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
              >
                Previous
              </button>
              <button
                type="button"
                className="btn secondary"
                disabled={offset + PAGE_SIZE >= total}
                onClick={() => setOffset(offset + PAGE_SIZE)}
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>

      {selectedOrg && (
        <div className="card">
          <div className="overview-chart-header">
            <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
              {docPreviews.LOGO && (
                <img
                  src={docPreviews.LOGO}
                  alt={`${selectedOrg.organization_name} logo`}
                  className="org-logo-thumb"
                />
              )}
              <div>
                <h3 style={{ margin: 0 }}>{selectedOrg.organization_name}</h3>
                <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
                  {selectedOrg.email} •{" "}
                  {[selectedOrg.city, selectedOrg.state, selectedOrg.country]
                    .filter(Boolean)
                    .join(", ")}
                </div>
              </div>
            </div>
            <span className="badge">{selectedOrg.status}</span>
          </div>

          <div className="org-meta-grid" aria-label="Submitted organization details">
            <div className="org-meta-item">
              <div className="org-meta-label">Organization Name</div>
              <div className="org-meta-value">{selectedOrg.organization_name}</div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">Email</div>
              <div className="org-meta-value">{selectedOrg.email}</div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">Phone Number</div>
              <div className="org-meta-value">{selectedOrg.phone}</div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">Concerned Person</div>
              <div className="org-meta-value">{selectedOrg.concerned_person}</div>
            </div>
            <div className="org-meta-item org-meta-wide">
              <div className="org-meta-label">Address</div>
              <div className="org-meta-value">{selectedOrg.address}</div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">City</div>
              <div className="org-meta-value">{selectedOrg.city || "—"}</div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">State</div>
              <div className="org-meta-value">{selectedOrg.state || "—"}</div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">Country</div>
              <div className="org-meta-value">{selectedOrg.country}</div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">PAN Number</div>
              <div className="org-meta-value">{selectedOrg.pan_number || "—"}</div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">Status</div>
              <div className="org-meta-value">{selectedOrg.status}</div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">Owner User ID</div>
              <div className="org-meta-value org-mono">{selectedOrg.owner_user_id || "—"}</div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">Created By User ID</div>
              <div className="org-meta-value org-mono">{selectedOrg.created_by_user_id}</div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">Created At</div>
              <div className="org-meta-value">{formatTimestamp(selectedOrg.created_at)}</div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">Updated At</div>
              <div className="org-meta-value">{formatTimestamp(selectedOrg.updated_at)}</div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">Reviewed By</div>
              <div className="org-meta-value">
                {selectedOrg.reviewed_by_name || selectedOrg.reviewed_by || "—"}
              </div>
            </div>
            <div className="org-meta-item">
              <div className="org-meta-label">Reviewed At</div>
              <div className="org-meta-value">{formatTimestamp(selectedOrg.reviewed_at)}</div>
            </div>
            <div className="org-meta-item org-meta-wide">
              <div className="org-meta-label">Review Remarks</div>
              <div className="org-meta-value">{selectedOrg.review_remarks || "—"}</div>
            </div>
          </div>

          <hr style={{ border: "none", borderTop: "1px solid var(--border-subtle)", margin: "18px 0" }} />

          <h4 style={{ marginTop: 0 }}>Verification Review Decision</h4>
          <div>
            <label htmlFor="org-review-remarks">
              Verification Remarks (required for Reject / Suspend)
            </label>
            <textarea
              id="org-review-remarks"
              rows={2}
              value={reviewRemarks}
              onChange={(e) => setReviewRemarks(e.target.value)}
              placeholder="Enter verification notes, approval comments, or rejection/suspension reason..."
            />
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 10 }}>
            <button
              type="button"
              className="btn success"
              disabled={busy || selectedOrg.status === "APPROVED"}
              onClick={() => void handleReviewOrganization("APPROVE")}
            >
              Approve Organization
            </button>
            <button
              type="button"
              className="btn danger"
              disabled={busy || selectedOrg.status === "REJECTED"}
              onClick={() => void handleReviewOrganization("REJECT")}
            >
              Reject Organization
            </button>
            <button
              type="button"
              className="btn secondary"
              disabled={busy || selectedOrg.status === "SUSPENDED"}
              onClick={() => void handleReviewOrganization("SUSPEND")}
            >
              Suspend Organization
            </button>
          </div>

          <hr style={{ border: "none", borderTop: "1px solid var(--border-subtle)", margin: "18px 0" }} />

          <h4 style={{ marginTop: 0 }}>Edit Organization Details</h4>
          <form onSubmit={(e) => void handleUpdateSelected(e)}>
            <div className="row">
              <div className="col">
                <label htmlFor="edit-org-phone">Phone No</label>
                <input
                  id="edit-org-phone"
                  value={editPhone}
                  onChange={(e) => setEditPhone(e.target.value)}
                  required
                />
              </div>
              <div className="col">
                <label htmlFor="edit-org-person">Concerned Person</label>
                <input
                  id="edit-org-person"
                  value={editConcernedPerson}
                  onChange={(e) => setEditConcernedPerson(e.target.value)}
                  required
                />
              </div>
              <div className="col">
                <label htmlFor="edit-org-pan">PAN Card Number</label>
                <input
                  id="edit-org-pan"
                  value={editPanNumber}
                  onChange={(e) => setEditPanNumber(e.target.value.toUpperCase())}
                />
              </div>
            </div>

            <div className="row">
              <div className="col">
                <label htmlFor="edit-org-city">City</label>
                <input
                  id="edit-org-city"
                  value={editCity}
                  onChange={(e) => setEditCity(e.target.value)}
                />
              </div>
              <div className="col">
                <label htmlFor="edit-org-state">State</label>
                <input
                  id="edit-org-state"
                  value={editState}
                  onChange={(e) => setEditState(e.target.value)}
                />
              </div>
              <div className="col">
                <label htmlFor="edit-org-country">Country</label>
                <input
                  id="edit-org-country"
                  value={editCountry}
                  onChange={(e) => setEditCountry(e.target.value)}
                  required
                />
              </div>
              <div className="col">
                <label htmlFor="edit-org-status">Status</label>
                <select
                  id="edit-org-status"
                  value={editStatus}
                  onChange={(e) => setEditStatus(e.target.value as OrganizationStatus)}
                >
                  <option value="PENDING">PENDING</option>
                  <option value="APPROVED">APPROVED</option>
                  <option value="REJECTED">REJECTED</option>
                  <option value="ACTIVE">ACTIVE</option>
                  <option value="SUSPENDED">SUSPENDED</option>
                </select>
              </div>
            </div>

            <div>
              <label htmlFor="edit-org-address">Address of Organization</label>
              <textarea
                id="edit-org-address"
                rows={2}
                value={editAddress}
                onChange={(e) => setEditAddress(e.target.value)}
                required
              />
            </div>

            <button type="submit" className="btn" disabled={busy}>
              {busy ? "Updating..." : "Save Organization Details"}
            </button>
          </form>

          <hr
            style={{ border: "none", borderTop: "1px solid var(--border-subtle)", margin: "18px 0" }}
          />

          <h4 style={{ marginTop: 0 }}>Uploaded Organization Documents &amp; Logo</h4>
          <div className="row">
            {DOCUMENT_KINDS.map((kind) => {
              const doc = findDoc(selectedOrg, kind);
              const previewUrl = docPreviews[kind];
              return (
                <div key={kind} className="col card org-doc-card">
                  <div className="org-doc-header">
                    <strong>{KIND_LABELS[kind]}</strong>
                    <span className={`badge ${doc ? "org-doc-badge-ok" : "org-doc-badge-missing"}`}>
                      {doc ? "Uploaded" : "Missing"}
                    </span>
                  </div>

                  {previewUrl &&
                    (isPdfDocument(doc) ? (
                      <iframe
                        src={previewUrl}
                        title={`${selectedOrg.organization_name} ${KIND_LABELS[kind]} PDF preview`}
                        className="org-doc-preview"
                        style={{ height: 220, background: "#ffffff" }}
                      />
                    ) : (
                      <img
                        src={previewUrl}
                        alt={`${selectedOrg.organization_name} ${KIND_LABELS[kind]} preview`}
                        className="org-doc-preview"
                      />
                    ))}

                  {doc ? (
                    <dl className="org-doc-meta">
                      <div>
                        <dt>Filename</dt>
                        <dd>{doc.original_filename || `${kind.toLowerCase()}.${extensionForMime(doc.content_type)}`}</dd>
                      </div>
                      <div>
                        <dt>MIME Type</dt>
                        <dd>{doc.content_type}</dd>
                      </div>
                      <div>
                        <dt>Size</dt>
                        <dd>{formatFileSize(doc.size_bytes)}</dd>
                      </div>
                      <div>
                        <dt>Uploaded</dt>
                        <dd>{formatTimestamp(doc.created_at)}</dd>
                      </div>
                      <div>
                        <dt>Updated</dt>
                        <dd>{formatTimestamp(doc.updated_at)}</dd>
                      </div>
                    </dl>
                  ) : (
                    <div style={{ fontSize: 12.5, color: "var(--text-muted)", margin: "8px 0 12px" }}>
                      Not uploaded yet
                    </div>
                  )}

                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
                    {doc && (
                      <button
                        type="button"
                        className="btn secondary"
                        onClick={() => void handleDownloadDocument(kind)}
                      >
                        Download / View
                      </button>
                    )}
                    <label style={{ margin: 0, cursor: "pointer" }}>
                      <span className="badge">{doc ? "Replace File" : "Upload File"}</span>
                      <input
                        type="file"
                        aria-label={`Upload ${KIND_LABELS[kind]}`}
                        accept={
                          kind === "LOGO"
                            ? "image/jpeg,image/png"
                            : ".pdf,application/pdf,image/jpeg,image/png"
                        }
                        style={{ display: "none" }}
                        onChange={(e) => void handleReplaceDocument(e, kind)}
                      />
                    </label>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
