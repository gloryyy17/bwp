import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type { AccountStatus, AdminUserItem, AuthSession } from "../types";

interface UsersPageProps {
  session: AuthSession;
}

const PAGE_SIZE = 50;

export function UsersPage({ session }: UsersPageProps) {
  const [users, setUsers] = useState<AdminUserItem[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadUsers = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.listAdminUsers(
        session.accessToken,
        search,
        PAGE_SIZE,
        page * PAGE_SIZE
      );
      setUsers(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load donors and accounts");
    } finally {
      setLoading(false);
    }
  }, [session.accessToken, search, page]);

  useEffect(() => {
    void loadUsers();
  }, [loadUsers]);

  async function handleToggleStatus(user: AdminUserItem) {
    const nextStatus: AccountStatus =
      user.account_status === "ACTIVE" ? "SUSPENDED" : "ACTIVE";
    if (!window.confirm(`Change ${user.email} to ${nextStatus}?`)) return;
    setError(null);
    try {
      await apiClient.updateUserAccountStatus(
        session.accessToken,
        user.id,
        nextStatus,
        `Admin toggled status to ${nextStatus}`
      );
      await loadUsers();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update account status");
    }
  }

  return (
    <div>
      <h1>Donors &amp; Accounts</h1>
      <p style={{ marginTop: 0, marginBottom: 14, color: "var(--text-muted)", fontSize: 13.5 }}>
        Active donors and admin accounts only. Registered organizations appear in the Organizations
        section.
      </p>
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      <div className="card">
        <label htmlFor="donor-search">Search Donors by Name or Email</label>
        <input
          id="donor-search"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(0);
          }}
          placeholder="Search name or email..."
        />

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Donor Name</th>
                <th>Email</th>
                <th>Roles</th>
                <th>KYC</th>
                <th>Account</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={6}>Loading donors...</td>
                </tr>
              ) : users.length === 0 ? (
                <tr>
                  <td colSpan={6}>No matching donor accounts found.</td>
                </tr>
              ) : (
                users.map((u) => (
                  <tr key={u.id}>
                    <td>{u.full_name}</td>
                    <td>{u.email}</td>
                    <td>{u.roles.join(", ") || "NONE"}</td>
                    <td>
                      <span className="badge">{u.kyc_status}</span>
                    </td>
                    <td>
                      <span className="badge">{u.account_status}</span>
                    </td>
                    <td>
                      <button
                        type="button"
                        className={`btn ${u.account_status === "ACTIVE" ? "danger" : "success"}`}
                        disabled={u.id === session.userId}
                        onClick={() => void handleToggleStatus(u)}
                      >
                        {u.account_status === "ACTIVE" ? "Suspend" : "Activate"}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="pagination-bar">
          <span style={{ fontSize: 13, color: "#456073" }}>
            Showing {users.length} of {total} accounts
          </span>
          <div style={{ display: "flex", gap: 8 }}>
            <button
              type="button"
              className="btn secondary"
              disabled={page === 0 || loading}
              onClick={() => setPage((p) => Math.max(0, p - 1))}
            >
              Previous
            </button>
            <button
              type="button"
              className="btn secondary"
              disabled={(page + 1) * PAGE_SIZE >= total || loading}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
