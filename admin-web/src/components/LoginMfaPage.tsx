import { useState } from "react";
import { apiClient } from "../api/client";
import { ROLE_LABELS, type AdminRole, type AuthSession } from "../types";

interface LoginMfaPageProps {
  onAuthenticated: (session: AuthSession) => void;
  onBackToHome?: () => void;
  allowPreview?: boolean;
}

const PREVIEW_ROLES: AdminRole[] = [
  "SUPER_ADMIN",
  "KYC_REVIEWER",
  "CONTENT_ADMIN",
  "FINANCE_ADMIN",
];

export function LoginMfaPage({
  onAuthenticated,
  onBackToHome,
  allowPreview = true,
}: LoginMfaPageProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [challengeId, setChallengeId] = useState<string | null>(null);
  const [otpCode, setOtpCode] = useState("");
  const [previewRole, setPreviewRole] = useState<AdminRole>("SUPER_ADMIN");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleLoginSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const challenge = await apiClient.login(email.trim(), password);
      setChallengeId(challenge.challenge_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleMfaSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!challengeId) return;
    setError(null);
    setLoading(true);
    try {
      const session = await apiClient.verifyMfa(challengeId, otpCode.trim());
      onAuthenticated(session);
    } catch (err) {
      setError(err instanceof Error ? err.message : "MFA verification failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-wrap card">
      {onBackToHome && (
        <button
          type="button"
          className="btn secondary"
          style={{ marginBottom: 14 }}
          onClick={onBackToHome}
        >
          Back to Home
        </button>
      )}
      <h1>BWP Admin Console</h1>
      <p>Sign in with your administrator credentials and MFA verification code.</p>
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}

      {!challengeId ? (
        <form onSubmit={handleLoginSubmit}>
          <label htmlFor="login-email">Email</label>
          <input
            id="login-email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="admin@example.org"
          />

          <label htmlFor="login-password">Password</label>
          <input
            id="login-password"
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />

          <button className="btn" type="submit" disabled={loading}>
            {loading ? "Signing in..." : "Continue to MFA"}
          </button>
        </form>
      ) : (
        <form onSubmit={handleMfaSubmit}>
          <label htmlFor="mfa-otp">MFA Verification Code</label>
          <input
            id="mfa-otp"
            type="text"
            inputMode="numeric"
            required
            value={otpCode}
            onChange={(e) => setOtpCode(e.target.value)}
            placeholder="6-digit OTP"
          />
          <div className="row">
            <button className="btn" type="submit" disabled={loading}>
              {loading ? "Verifying..." : "Verify MFA"}
            </button>
            <button
              className="btn secondary"
              type="button"
              onClick={() => {
                setChallengeId(null);
                setOtpCode("");
                setError(null);
              }}
            >
              Back
            </button>
          </div>
        </form>
      )}

      {import.meta.env.DEV && allowPreview && (
        <div style={{ marginTop: 20, paddingTop: 14, borderTop: "1px solid #e5e7eb" }}>
          <small style={{ color: "#4b5563", display: "block", marginBottom: 8 }}>
            Local UI Preview (use when Person A&apos;s <code>/api/v1/auth/*</code> is not running):
          </small>
          <label htmlFor="preview-role">Preview Role</label>
          <select
            id="preview-role"
            value={previewRole}
            onChange={(e) => setPreviewRole(e.target.value as AdminRole)}
          >
            {PREVIEW_ROLES.map((role) => (
              <option key={role} value={role}>
                {ROLE_LABELS[role]}
              </option>
            ))}
          </select>
          <button
            type="button"
            className="btn secondary"
            onClick={() =>
              onAuthenticated({
                accessToken: "preview-dev-token",
                userId: "00000000-0000-4000-8000-000000000001",
                email: `${previewRole.toLowerCase()}@bwp.local`,
                fullName: `Synthetic ${previewRole}`,
                roles: [previewRole],
              })
            }
          >
            Enter Preview Mode
          </button>
        </div>
      )}
    </div>
  );
}
