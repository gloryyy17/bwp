import { useState, type FormEvent } from "react";
import { apiClient } from "../api/client";
import type { AuthSession } from "../types";

interface LoginMfaPageProps {
  onAuthenticated: (session: AuthSession) => void;
  onBackToHome?: () => void;
}

export function LoginMfaPage({ onAuthenticated, onBackToHome }: LoginMfaPageProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleCredentialsSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const tokens = await apiClient.login(email.trim(), password);
      const user = await apiClient.getCurrentUser(tokens.access_token);
      if (!user.roles.includes("SUPER_ADMIN")) {
        throw new Error("Only Super Admin accounts can access KYC records.");
      }
      onAuthenticated({
        accessToken: tokens.access_token,
        refreshToken: tokens.refresh_token,
        userId: user.id,
        email: user.email,
        fullName: user.full_name,
        roles: user.roles,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-wrapper">
      <div className="login-box">
        <div className="brand-header">
          <img
            src="/logo.png"
            alt="BWP official logo"
            style={{ width: 92, height: 56, objectFit: "contain" }}
          />
          <div>
            <h2 style={{ margin: 0 }}>Super Admin</h2>
            <div style={{ fontSize: 13, color: "#456073" }}>
              Sign in with your Super Admin account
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

        <form onSubmit={handleCredentialsSubmit}>
          <label htmlFor="login-email">Email</label>
          <input
            id="login-email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="superadmin@example.org"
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
            {busy ? "Signing in..." : "Sign in"}
          </button>
        </form>
      </div>
    </div>
  );
}
