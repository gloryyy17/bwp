import { useState, type FormEvent } from "react";
import { apiClient } from "../api/client";
import type { AdminRole, AuthSession } from "../types";

interface LoginMfaPageProps {
  onAuthenticated: (session: AuthSession) => void;
  onBackToHome?: () => void;
  allowPreview?: boolean;
}

const PREVIEW_ROLES: Array<{ label: string; roles: AdminRole[] }> = [
  { label: "Super Admin", roles: ["SUPER_ADMIN"] },
  { label: "KYC Reviewer", roles: ["KYC_REVIEWER"] },
  { label: "Content Admin", roles: ["CONTENT_ADMIN"] },
  { label: "Finance Admin", roles: ["FINANCE_ADMIN"] },
];

export function LoginMfaPage({
  onAuthenticated,
  onBackToHome,
  allowPreview = import.meta.env.DEV,
}: LoginMfaPageProps) {
  const [step, setStep] = useState<"credentials" | "mfa">("credentials");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [challengeId, setChallengeId] = useState("");
  const [mockOtpPreview, setMockOtpPreview] = useState<string | null>(null);
  const [otp, setOtp] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [previewRoleIdx, setPreviewRoleIdx] = useState(0);

  async function handleCredentialsSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const res = await apiClient.login(email.trim(), password);
      if (!res.mfa_required || !res.challenge_id) {
        setError("Server rejected MFA challenge initialization.");
        return;
      }
      setChallengeId(res.challenge_id);
      setMockOtpPreview(res.mock_otp_preview ?? null);
      if (res.mock_otp_preview) {
        setOtp(res.mock_otp_preview);
      }
      setStep("mfa");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleMfaSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const session = await apiClient.verifyMfa(challengeId, otp.trim());
      onAuthenticated(session);
    } catch (err) {
      setError(err instanceof Error ? err.message : "MFA verification failed");
    } finally {
      setBusy(false);
    }
  }

  function handlePreviewEnter() {
    if (!allowPreview) return;
    const selected = PREVIEW_ROLES[previewRoleIdx] ?? PREVIEW_ROLES[0];
    onAuthenticated({
      accessToken: "dev-preview-token",
      userId: "00000000-0000-0000-0000-000000000001",
      email: "preview@bwp.local",
      fullName: `DEV Preview (${selected.label})`,
      roles: selected.roles,
    });
  }

  return (
    <div className="login-wrapper">
      <div className="login-box">
        <div className="brand-header">
          <svg width="42" height="42" viewBox="0 0 40 40" fill="none" aria-hidden="true">
            <rect width="40" height="40" rx="12" fill="#151E3F" />
            <circle cx="20" cy="20" r="13" stroke="#449DD1" strokeWidth="2" />
            <path
              d="M20 10C22.4 14 25 16.5 25 20.2C25 23.2 22.8 25.5 20 25.5C17.2 25.5 15 23.2 15 20.2C15 16.5 17.6 14 20 10Z"
              fill="#FF6B1A"
            />
          </svg>
          <div>
            <h2 style={{ margin: 0 }}>BWP Operations Console</h2>
            <div style={{ fontSize: 13, color: "#456073" }}>
              Buddhist Welfare Program — Admin MFA Sign-In
            </div>
          </div>
        </div>

        {onBackToHome && (
          <div style={{ marginBottom: 12 }}>
            <button type="button" className="btn secondary" onClick={onBackToHome}>
              &larr; Back to BWP Home
            </button>
          </div>
        )}

        {error && (
          <div className="error-banner" role="alert">
            {error}
          </div>
        )}

        {step === "credentials" ? (
          <form onSubmit={handleCredentialsSubmit}>
            <label htmlFor="login-email">Email</label>
            <input
              id="login-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="admin@bwp.org"
            />

            <label htmlFor="login-password">Password</label>
            <input
              id="login-password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />

            <button className="btn" type="submit" disabled={busy} style={{ width: "100%" }}>
              {busy ? "Verifying..." : "Continue to MFA"}
            </button>
          </form>
        ) : (
          <form onSubmit={handleMfaSubmit}>
            <p style={{ marginTop: 0, fontSize: 14 }}>
              Enter your 6-digit MFA code for challenge <code>{challengeId}</code>.
            </p>
            {mockOtpPreview && (
              <div
                style={{
                  background: "#eef8ff",
                  border: "1px solid #449dd1",
                  borderRadius: 6,
                  padding: "8px 10px",
                  marginBottom: 12,
                  fontSize: 13,
                }}
              >
                DEV OTP Preview: <strong>{mockOtpPreview}</strong>
              </div>
            )}
            <label htmlFor="login-otp">MFA Verification Code</label>
            <input
              id="login-otp"
              type="text"
              required
              value={otp}
              onChange={(e) => setOtp(e.target.value)}
              placeholder="6-digit OTP"
            />

            <div className="row">
              <button
                type="button"
                className="btn secondary"
                onClick={() => {
                  setStep("credentials");
                  setError(null);
                  setMockOtpPreview(null);
                }}
              >
                Back
              </button>
              <button className="btn" type="submit" disabled={busy}>
                {busy ? "Verifying OTP..." : "Verify MFA"}
              </button>
            </div>
          </form>
        )}

        {allowPreview && (
          <div className="preview-box">
            <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 8 }}>
              DEV Preview Mode (UI-Only — Disabled in Production Builds)
            </div>
            <label htmlFor="preview-role-select">Preview Role</label>
            <select
              id="preview-role-select"
              value={previewRoleIdx}
              onChange={(e) => setPreviewRoleIdx(Number(e.target.value))}
            >
              {PREVIEW_ROLES.map((r, idx) => (
                <option key={r.label} value={idx}>
                  {r.label}
                </option>
              ))}
            </select>
            <button
              type="button"
              className="btn secondary"
              style={{ width: "100%" }}
              onClick={handlePreviewEnter}
            >
              Enter Preview Mode
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
