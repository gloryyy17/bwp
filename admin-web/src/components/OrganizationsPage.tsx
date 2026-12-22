import { useCallback, useEffect, useMemo, useState, type ChangeEvent, type FormEvent } from "react";
import { apiClient } from "../api/client";
import type {
  AuthSession,
  OrganizationDocumentItem,
  OrganizationDocumentKind,
  OrganizationItem,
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

const CONTENT_TYPE_EXTENSIONS: Record<string, string> = {
  "application/pdf": "pdf",
  "image/jpeg": "jpg",
  "image/png": "png",
};

function findDoc(
  org: OrganizationItem,
  kind: OrganizationDocumentKind
): OrganizationDocumentItem | undefined {
  return org.documents.find((d) => d.document_kind === kind);
}

function formatFileSize(sizeBytes: number): string {
  if (sizeBytes < 1024) return `${sizeBytes} B`;
  if (sizeBytes < 1024 * 1024) return `${Math.max(1, Math.round(sizeBytes / 1024))} KB`;
  return `${(sizeBytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatTimestamp(iso: string): string {
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return iso;
  return parsed.toLocaleString();
}

export function OrganizationsPage({ session }: OrganizationsPageProps) {
  const [organizations, setOrganizations] = useState<OrganizationItem[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  // Selected organization moderation/edit state
  const [editStatus, setEditStatus] = useState<OrganizationStatus>("ACTIVE");
  const [editPhone, setEditPhone] = useState("");
  const [editConcernedPerson, setEditConcernedPerson] = useState("");
  const [editAddress, setEditAddress] = useState("");
  const [editCountry, setEditCountry] = useState("");
  const [editPanNumber, setEditPanNumber] = useState("");

  // Authenticated blob URL previews keyed by document kind
  const [previewUrls, setPreviewUrls] = useState<Partial<Record<OrganizationDocumentKind, string>>>(
    {}
  );

  const selectedOrg = organizations.find((o) => o.id === selectedId) ?? null;

  const loadOrganizations = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const res = await apiClient.listOrganizations(session.accessToken, search, PAGE_SIZE, offset);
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
  }, [session.accessToken, search, offset]);

  useEffect(() => {
    void loadOrganizations();
  }, [loadOrganizations]);

  useEffect(() => {
    if (!selectedOrg) return;
    setEditStatus(selectedOrg.status);
    setEditPhone(selectedOrg.phone);
    setEditConcernedPerson(selectedOrg.concerned_person);
    setEditAddress(selectedOrg.address);
    setEditCountry(selectedOrg.country);
    setEditPanNumber(selectedOrg.pan_number ?? "");
  }, [selectedOrg]);

  // Stable key capturing uploaded image document IDs/timestamps for the selected organization
  const selectedImageDocsKey = useMemo(() => {
    if (!selectedOrg) return "";
    return DOCUMENT_KINDS.map((kind) => {
      const doc = findDoc(selectedOrg, kind);
      if (!doc || !doc.content_type.startsWith("image/")) return `${kind}:none`;
      return `${kind}:${doc.id}:${doc.updated_at}`;
    }).join("|");
  }, [selectedOrg]);

  useEffect(() => {
    let active = true;
    const createdUrls: string[] = [];
    setPreviewUrls({});

    if (!selectedOrg) {
      return undefined;
    }

    const imageKinds = DOCUMENT_KINDS.filter((kind) => {
      const doc = findDoc(selectedOrg, kind);
      return Boolean(doc && doc.content_type.startsWith("image/"));
    });

    if (imageKinds.length === 0) {
      return undefined;
    }

    void Promise.all(
      imageKinds.map(async (kind) => {
        try {
          const blob = await apiClient.downloadOrganizationDocument(
            session.accessToken,
            selectedOrg.id,
            kind
          );
          if (!active) return null;
          const objectUrl = URL.createObjectURL(blob);
          createdUrls.push(objectUrl);
          return [kind, objectUrl] as const;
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
      setPreviewUrls(next);
    });

    return () => {
      active = false;
      if (typeof URL.revokeObjectURL === "function") {
        for (const url of createdUrls) {
          URL.revokeObjectURL(url);
        }
      }
    };
  }, [session.accessToken, selectedOrg?.id, selectedImageDocsKey]);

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
      const ext = CONTENT_TYPE_EXTENSIONS[doc?.content_type ?? ""] ?? "bin";
      link.download = `${selectedOrg.organization_name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}-${kind.toLowerCase()}.${ext}`;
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
            Review organizations submitted from the mobile APK, inspect uploaded documents, and
            moderate organization status.
          </p>
        </div>
        <span className="badge" data-testid="organizations-total-badge">
          {total} Registered
        </span>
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
              placeholder="Search name, email, person, country, PAN..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setOffset(0);
              }}
              style={{ marginBottom: 0 }}
            />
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
                  <th>Country</th>
                  <th>PAN Card</th>
                  <th>Documents</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {organizations.map((org) => {
                  const hasCert = Boolean(findDoc(org, "CERTIFICATE"));
                  const hasLogo = Boolean(findDoc(org, "LOGO"));
                  const hasPan = Boolean(findDoc(org, "PAN_CARD"));
                  return (
                    <tr key={org.id}>
                      <td>
                        <strong>{org.organization_name}</strong>
                      </td>
                      <td>{org.email}</td>
                      <td>{org.phone}</td>
                      <td>{org.concerned_person}</td>
                      <td>{org.country}</td>
                      <td>{org.pan_number || "—"}</td>
                      <td>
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
              {previewUrls.LOGO && (
                <img
                  src={previewUrls.LOGO}
                  alt={`${selectedOrg.organization_name} logo`}
                  style={{
                    width: 64,
                    height: 64,
                    objectFit: "contain",
                    borderRadius: 12,
                    border: "1px solid #93c5fd",
                    background: "#ffffff",
                    padding: 4,
                  }}
                />
              )}
              <div>
                <h3 style={{ margin: 0 }}>{selectedOrg.organization_name}</h3>
                <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
                  {selectedOrg.email} • {selectedOrg.country}
                </div>
              </div>
            </div>
            <span className="badge">{selectedOrg.status}</span>
          </div>

          <div className="overview-summary-metrics" style={{ marginBottom: 18 }}>
            <div>
              <div className="stat-label">Organization Name</div>
              <div>{selectedOrg.organization_name}</div>
            </div>
            <div>
              <div className="stat-label">Status</div>
              <div>{selectedOrg.status}</div>
            </div>
            <div>
              <div className="stat-label">Email</div>
              <div>{selectedOrg.email}</div>
            </div>
            <div>
              <div className="stat-label">Phone</div>
              <div>{selectedOrg.phone}</div>
            </div>
            <div>
              <div className="stat-label">Concerned Person</div>
              <div>{selectedOrg.concerned_person}</div>
            </div>
            <div>
              <div className="stat-label">Address</div>
              <div>{selectedOrg.address}</div>
            </div>
            {selectedOrg.city && (
              <div>
                <div className="stat-label">City</div>
                <div>{selectedOrg.city}</div>
              </div>
            )}
            {selectedOrg.state && (
              <div>
                <div className="stat-label">State</div>
                <div>{selectedOrg.state}</div>
              </div>
            )}
            <div>
              <div className="stat-label">Country</div>
              <div>{selectedOrg.country}</div>
            </div>
            <div>
              <div className="stat-label">PAN Number</div>
              <div>{selectedOrg.pan_number || "—"}</div>
            </div>
            <div>
              <div className="stat-label">Owner User ID</div>
              <div style={{ wordBreak: "break-all" }}>{selectedOrg.owner_user_id || "—"}</div>
            </div>
            <div>
              <div className="stat-label">Created By User ID</div>
              <div style={{ wordBreak: "break-all" }}>{selectedOrg.created_by_user_id}</div>
            </div>
            <div>
              <div className="stat-label">Created At</div>
              <div>{formatTimestamp(selectedOrg.created_at)}</div>
            </div>
            <div>
              <div className="stat-label">Updated At</div>
              <div>{formatTimestamp(selectedOrg.updated_at)}</div>
            </div>
          </div>

          <hr
            style={{ border: "none", borderTop: "1px solid var(--border-subtle)", margin: "18px 0" }}
          />

          <h4 style={{ marginTop: 0 }}>Admin Moderation &amp; Contact Updates</h4>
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
                <label htmlFor="edit-org-country">Country</label>
                <input
                  id="edit-org-country"
                  value={editCountry}
                  onChange={(e) => setEditCountry(e.target.value)}
                  required
                />
              </div>
            </div>

            <div className="row">
              <div className="col">
                <label htmlFor="edit-org-pan">PAN Card Number</label>
                <input
                  id="edit-org-pan"
                  value={editPanNumber}
                  onChange={(e) => setEditPanNumber(e.target.value.toUpperCase())}
                />
              </div>
              <div className="col">
                <label htmlFor="edit-org-status">Status</label>
                <select
                  id="edit-org-status"
                  value={editStatus}
                  onChange={(e) => setEditStatus(e.target.value as OrganizationStatus)}
                >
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
              const inlinePreview = previewUrls[kind];
              return (
                <div key={kind} className="col card" style={{ marginBottom: 0 }}>
                  <div className="overview-chart-header" style={{ marginBottom: 8 }}>
                    <strong>{KIND_LABELS[kind]}</strong>
                    <span className="badge">{doc ? "Uploaded" : "Not Uploaded"}</span>
                  </div>

                  {doc ? (
                    <div style={{ fontSize: 12.5, color: "var(--text-muted)", marginBottom: 10 }}>
                      <div>
                        <strong>File:</strong> {doc.original_filename || kind}
                      </div>
                      <div>
                        <strong>Type:</strong> {doc.content_type}
                      </div>
                      <div>
                        <strong>Size:</strong> {formatFileSize(doc.size_bytes)}
                      </div>
                    </div>
                  ) : (
                    <div style={{ fontSize: 12.5, color: "var(--text-muted)", marginBottom: 10 }}>
                      Not uploaded yet
                    </div>
                  )}

                  {inlinePreview && (
                    <div style={{ marginBottom: 10 }}>
                      <img
                        src={inlinePreview}
                        alt={`${selectedOrg.organization_name} ${KIND_LABELS[kind]} preview`}
                        style={{
                          width: "100%",
                          maxHeight: 150,
                          objectFit: "contain",
                          borderRadius: 10,
                          border: "1px solid var(--border-subtle)",
                          background: "#ffffff",
                          padding: 6,
                        }}
                      />
                    </div>
                  )}

                  {doc && !doc.content_type.startsWith("image/") && (
                    <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 10 }}>
                      Document preview available via Download / View.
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
