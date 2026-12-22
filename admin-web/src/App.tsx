import { useState } from "react";
import { apiClient } from "./api/client";
import { AuditLogPage } from "./components/AuditLogPage";
import { CausesEditorPage } from "./components/CausesEditorPage";
import { DonationsPage } from "./components/DonationsPage";
import { KycReviewPage } from "./components/KycReviewPage";
import { LandingPage } from "./components/LandingPage";
import { LedgerPage } from "./components/LedgerPage";
import { LoginMfaPage } from "./components/LoginMfaPage";
import { OrganizationsPage } from "./components/OrganizationsPage";
import { OverviewPage } from "./components/OverviewPage";
import { ReferralsPage } from "./components/ReferralsPage";
import { getPermittedSections, Sidebar } from "./components/Sidebar";
import { UsersPage } from "./components/UsersPage";
import type { AuthSession, NavSection } from "./types";

export function App() {
  const [session, setSession] = useState<AuthSession | null>(null);
  const [showLogin, setShowLogin] = useState(false);
  const [activeSection, setActiveSection] = useState<NavSection>("overview");

  async function handleLogout() {
    const active = session;
    setSession(null);
    if (active?.refreshToken) {
      try {
        await apiClient.logout(active.accessToken, active.refreshToken);
      } catch {
        // Local session is already cleared even if token was already expired/revoked.
      }
    }
  }

  if (!session) {
    if (!showLogin) {
      return <LandingPage onAdminLoginClick={() => setShowLogin(true)} />;
    }
    return (
      <LoginMfaPage
        onBackToHome={() => setShowLogin(false)}
        onAuthenticated={(s) => {
          setSession(s);
          const permitted = getPermittedSections(s.roles);
          setActiveSection(permitted[0]?.id ?? "overview");
        }}
      />
    );
  }

  const permittedIds = new Set(getPermittedSections(session.roles).map((i) => i.id));
  const currentSection = permittedIds.has(activeSection)
    ? activeSection
    : (getPermittedSections(session.roles)[0]?.id ?? "overview");

  return (
    <div className="layout">
      <Sidebar
        session={session}
        activeSection={currentSection}
        onSelect={setActiveSection}
        onLogout={() => void handleLogout()}
      />
      <main className="main">
        {currentSection === "overview" && <OverviewPage session={session} />}
        {currentSection === "kyc" && <KycReviewPage session={session} />}
        {currentSection === "causes" && <CausesEditorPage session={session} />}
        {currentSection === "donations" && <DonationsPage session={session} />}
        {currentSection === "organizations" && <OrganizationsPage session={session} />}
        {currentSection === "users" && <UsersPage session={session} />}
        {currentSection === "referrals" && <ReferralsPage session={session} />}
        {currentSection === "ledger" && <LedgerPage session={session} />}
        {currentSection === "audit" && <AuditLogPage session={session} />}
      </main>
    </div>
  );
}

export default App;
