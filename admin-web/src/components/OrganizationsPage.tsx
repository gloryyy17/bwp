import { useCallback, useEffect, useState, type ChangeEvent, type FormEvent } from "react";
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

  // Registration form fields
  const [showRegister, setShowRegister] = useState(true);
  const [organizationName, setOrganizationName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [concernedPerson, setConcernedPerson] = useState("");
  const [address, setAddress] = useState("");
  const [country, setCountry] = useState("India");
  const [panNumber, setPanNumber] = useState("");
  const [certificateFile, setCertificateFile] = useState<File | null>(null);
  const [logoFile, setLogoFile] = useState<File | null>(null);
  const [panCardFile, setPanCardFile] = useState<File | null>(null);

  // Selected organization edit state + authenticated logo preview
  const [editStatus, setEditStatus] = useState<OrganizationStatus>("ACTIVE");
  const [editPhone, setEditPhone] = useState("");
  const [editConcernedPerson, setEditConcernedPerson] = useState("");
  const [editAddress, setEditAddress] = useState("");
  const [editCountry, setEditCountry] = useState("");
  const [editPanNumber, setEditPanNumber] = useState("");
  const [logoPreviewUrl, setLogoPreviewUrl] = useState<string | null>(null);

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

  // Load authenticated logo blob preview when selected organization has a LOGO document
  const selectedLogoDocId = selectedOrg ? findDoc(selectedOrg, "LOGO")?.id : undefined;
  useEffect(() => {
    let active = true;
    let createdUrl: string | null = null;
    setLogoPreviewUrl(null);

    if (!selectedOrg || !selectedLogoDocId) {
      return undefined;
    }

    apiClient
      .downloadOrganizationDocument(session.accessToken, selectedOrg.id, "LOGO")
      .then((blob) => {
        if (!active) return;
        createdUrl = URL.createObjectURL(blob);
        setLogoPreviewUrl(createdUrl);
      })
      .catch(() => {
        if (active) setLogoPreviewUrl(null);
      });

    return () => {
      active = false;
      if (createdUrl) {
        URL.revokeObjectURL(createdUrl);
      }
    };
  }, [session.accessToken, selectedOrg?.id, selectedLogoDocId]);

  async function handleRegisterOrganization(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setStatusMessage(null);
    setBusy(true);
    try {
      const created = await apiClient.createOrganization(session.accessToken, {
        organization_name: organizationName.trim(),
        email: email.trim(),
        phone: phone.trim(),
        concerned_person: concernedPerson.trim(),
        address: address.trim(),
        country: country.trim(),
        pan_number: panNumber.trim() || null,
      });

      const uploads: Array<[OrganizationDocumentKind, File | null]> = [
        ["CERTIFICATE", certificateFile],
        ["LOGO", logoFile],
        ["PAN_CARD", panCardFile],
      ];
      for (const [kind, file] of uploads) {
        if (file) {
          await apiClient.uploadOrganizationDocument(session.accessToken, created.id, kind, file);
        }
      }

      setOrganizationName("");
      setEmail("");
      setPhone("");
      setConcernedPerson("");
      setAddress("");
      setCountry("India");
      setPanNumber("");
      setCertificateFile(null);
      setLogoFile(null);
      setPanCardFile(null);
      setSelectedId(created.id);
      setStatusMessage(`Registered organization "${created.organization_name}".`);
      await loadOrganizations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to register organization");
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
      const ext = doc?.content_type === "application/pdf" ? "pdf" : "png";
      link.download = `${selectedOrg.organization_name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}-${kind.toLowerCase()}.${ext}`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 5000);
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
            Register welfare partner organizations and manage certificates, logos, and PAN card
            details.
          </p>
        </div>
        <button
          type="button"
          className="btn secondary"
          onClick={() => setShowRegister((prev) => !prev)}
        >
          {showRegister ? "Hide Registration Form" : "+ Register Organization"}
        </button>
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

      {showRegister && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Register New Organization</h3>
          <form onSubmit={(e) => void handleRegisterOrganization(e)}>
            <div className="row">
              <div className="col">
                <label htmlFor="org-name">Organization Name *</label>
                <input
                  id="org-name"
                  required
                  value={organizationName}
                  onChange={(e) => setOrganizationName(e.target.value)}
                  placeholder="e.g. Sangha Seva Trust"
                />
              </div>
              <div className="col">
                <label htmlFor="org-email">Email *</label>
                <input
                  id="org-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="contact@organization.org"
                />
              </div>
              <div className="col">
                <label htmlFor="org-phone">Phone No *</label>
                <input
                  id="org-phone"
                  type="tel"
                  required
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+919876543210"
                />
              </div>
            </div>

            <div className="row">
              <div className="col">
                <label htmlFor="org-person">Concerned Person *</label>
                <input
                  id="org-person"
                  required
                  value={concernedPerson}
                  onChange={(e) => setConcernedPerson(e.target.value)}
                  placeholder="Authorized contact name"
                />
              </div>
              <div className="col">
                <label htmlFor="org-country">Country *</label>
                <input
                  id="org-country"
                  required
                  value={country}
                  onChange={(e) => setCountry(e.target.value)}
                />
              </div>
              <div className="col">
                <label htmlFor="org-pan">PAN Card Number</label>
                <input
                  id="org-pan"
                  value={panNumber}
                  onChange={(e) => setPanNumber(e.target.value.toUpperCase())}
                  placeholder="ABCDE1234F"
                />
              </div>
            </div>

            <div>
              <label htmlFor="org-address">Address of Organization *</label>
              <textarea
                id="org-address"
                required
                rows={2}
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                placeholder="Full registered address, city, state, postal code"
              />
            </div>

            <div className="row">
              <div className="col">
                <label htmlFor="org-cert-file">Upload Certificate of Organization (PDF/JPG/PNG)</label>
                <input
                  id="org-cert-file"
                  type="file"
                  accept=".pdf,application/pdf,image/jpeg,image/png"
                  onChange={(e) => setCertificateFile(e.target.files?.[0] ?? null)}
                />
              </div>
              <div className="col">
                <label htmlFor="org-logo-file">Upload Organization Logo (PNG/JPG)</label>
                <input
                  id="org-logo-file"
                  type="file"
                  accept="image/jpeg,image/png"
                  onChange={(e) => setLogoFile(e.target.files?.[0] ?? null)}
                />
              </div>
              <div className="col">
                <label htmlFor="org-pan-file">Upload PAN Card Detail (PDF/JPG/PNG)</label>
                <input
                  id="org-pan-file"
                  type="file"
                  accept=".pdf,application/pdf,image/jpeg,image/png"
                  onChange={(e) => setPanCardFile(e.target.files?.[0] ?? null)}
                />
              </div>
            </div>

            <button className="btn" type="submit" disabled={busy}>
              {busy ? "Saving..." : "Register Organization"}
            </button>
          </form>
        </div>
      )}

      <div className="card">
        <div className="row" style={{ alignItems: "flex-end", marginBottom: 12 }}>
          <div className="col" style={{ maxWidth: 360 }}>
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
          <div className="badge">{total} Registered</div>
        </div>

        {loading && organizations.length === 0 ? (
          <p>Loading organizations...</p>
        ) : organizations.length === 0 ? (
          <p>No organizations registered yet. Use the form above to register an organization.</p>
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
              {logoPreviewUrl && (
                <img
                  src={logoPreviewUrl}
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

          <hr style={{ border: "none", borderTop: "1px solid var(--border-subtle)", margin: "18px 0" }} />

          <h4 style={{ marginTop: 0 }}>Uploaded Organization Documents &amp; Logo</h4>
          <div className="row">
            {(["CERTIFICATE", "LOGO", "PAN_CARD"] as OrganizationDocumentKind[]).map((kind) => {
              const doc = findDoc(selectedOrg, kind);
              return (
                <div key={kind} className="col card" style={{ marginBottom: 0 }}>
                  <strong>{KIND_LABELS[kind]}</strong>
                  <div style={{ fontSize: 12.5, color: "var(--text-muted)", margin: "6px 0 10px" }}>
                    {doc
                      ? `${doc.original_filename || kind} (${doc.content_type}, ${Math.max(1, Math.round(doc.size_bytes / 1024))} KB)`
                      : "Not uploaded yet"}
                  </div>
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
