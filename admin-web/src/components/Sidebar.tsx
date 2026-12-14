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
    id: "users",
    label: "Users",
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
        <svg width="34" height="34" viewBox="0 0 40 40" fill="none" aria-hidden="true">
          <rect width="40" height="40" rx="12" fill="#151E3F" />
          <circle cx="20" cy="20" r="13" stroke="#449DD1" strokeWidth="2" />
          <path
            d="M20 10C22.4 14 25 16.5 25 20.2C25 23.2 22.8 25.5 20 25.5C17.2 25.5 15 23.2 15 20.2C15 16.5 17.6 14 20 10Z"
            fill="#FF6B1A"
          />
          <path
            d="M12.5 21.5C14.8 21.2 17.2 22.5 19 25.2C16.2 26 13.4 24.4 12.5 21.5Z"
            fill="#449DD1"
          />
          <path
            d="M27.5 21.5C25.2 21.2 22.8 22.5 21 25.2C23.8 26 26.6 24.4 27.5 21.5Z"
            fill="#449DD1"
          />
        </svg>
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
