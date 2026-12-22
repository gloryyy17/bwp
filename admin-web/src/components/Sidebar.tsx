import type { AdminRole, AuthSession, NavSection } from "../types";

export interface NavItem {
  id: NavSection;
  label: string;
  allowedRoles: AdminRole[];
}

export const NAV_ITEMS: NavItem[] = [
  {
    id: "overview",
    label: "Overview",
    allowedRoles: ["SUPER_ADMIN", "ADMIN", "KYC_REVIEWER", "CONTENT_ADMIN", "FINANCE_ADMIN"],
  },
  {
    id: "kyc",
    label: "KYC Review",
    allowedRoles: ["SUPER_ADMIN", "ADMIN", "KYC_REVIEWER"],
  },
  {
    id: "causes",
    label: "Causes & Content",
    allowedRoles: ["SUPER_ADMIN", "ADMIN", "CONTENT_ADMIN"],
  },
  {
    id: "donations",
    label: "Donations & Contributions",
    allowedRoles: ["SUPER_ADMIN", "ADMIN", "FINANCE_ADMIN"],
  },
  {
    id: "organizations",
    label: "Organizations",
    allowedRoles: ["SUPER_ADMIN", "ADMIN"],
  },
  {
    id: "users",
    label: "Donors & Accounts",
    allowedRoles: ["SUPER_ADMIN", "ADMIN"],
  },
  {
    id: "referrals",
    label: "Referrals",
    allowedRoles: ["SUPER_ADMIN", "ADMIN"],
  },
  {
    id: "ledger",
    label: "Ledger (Read-Only)",
    allowedRoles: ["SUPER_ADMIN", "ADMIN", "FINANCE_ADMIN"],
  },
  {
    id: "audit",
    label: "Audit Log",
    allowedRoles: ["SUPER_ADMIN", "ADMIN", "FINANCE_ADMIN"],
  },
];

export function getPermittedSections(roles: AdminRole[]): NavItem[] {
  const roleSet = new Set(roles);
  return NAV_ITEMS.filter((item) =>
    item.allowedRoles.some((allowed) => roleSet.has(allowed))
  );
}

interface SidebarProps {
  session: AuthSession;
  activeSection: NavSection;
  onSelect: (section: NavSection) => void;
  onLogout: () => void;
}

export function Sidebar({
  session,
  activeSection,
  onSelect,
  onLogout,
}: SidebarProps) {
  const permitted = getPermittedSections(session.roles);

  return (
    <aside className="sidebar" aria-label="Admin Navigation">
      <div className="brand-header">
        <img
          src="/logo.png"
          alt="BWP official logo"
          style={{ width: 76, height: 48, objectFit: "contain" }}
        />
        <h2 style={{ margin: 0 }}>BWP Admin</h2>
      </div>
      <div style={{ fontSize: 12, color: "#456073", marginBottom: 12 }}>
        <div style={{ fontWeight: 600 }}>{session.fullName}</div>
        <div>{session.roles.join(", ")}</div>
      </div>

      {permitted.map((item) => (
        <button
          key={item.id}
          type="button"
          className={`nav-btn ${activeSection === item.id ? "active" : ""}`}
          onClick={() => onSelect(item.id)}
        >
          {item.label}
        </button>
      ))}

      <div style={{ marginTop: "auto" }}>
        <button type="button" className="nav-btn" onClick={onLogout}>
          Sign Out
        </button>
      </div>
    </aside>
  );
}
