import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type { AccountStatus, AdminUserItem, AuthSession } from "../types";

interface UsersPageProps {
  session: AuthSession;
}

export function UsersPage({ session }: UsersPageProps) {
  const [users, setUsers] = useState<AdminUserItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  const loadUsers = useCallback(async () => {
    setError(null);
    try {
      const res = await apiClient.listAdminUsers(session.accessToken);
      setUsers(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load users");
    }
  }, [session.accessToken]);

  useEffect(() => {
    void loadUsers();
  }, [loadUsers]);

  async function handleToggleStatus(user: AdminUserItem) {
    const nextStatus: AccountStatus =
      user.account_status === "ACTIVE" ? "SUSPENDED" : "ACTIVE";
    const adminPassword = window.prompt(
      `Confirm your Admin password to change ${user.email} to ${nextStatus}:`
    );
    if (!adminPassword) return;
    setError(null);
    try {
      const reauth = await apiClient.reauth(session.accessToken, adminPassword);
      await apiClient.updateUserAccountStatus(
        session.accessToken,
        user.id,
        nextStatus,
        `Admin toggled status to ${nextStatus}`,
        reauth.reauth_token
      );
      await loadUsers();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update user status");
    }
  }

  return (
    <div>
      <h1>Users</h1>
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Email</th>
              <th>Roles</th>
              <th>KYC</th>
              <th>Account</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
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
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
