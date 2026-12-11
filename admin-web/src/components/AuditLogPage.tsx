import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type { AdminAuditEvent, AuthSession } from "../types";

interface AuditLogPageProps {
  session: AuthSession;
}

export function AuditLogPage({ session }: AuditLogPageProps) {
  const [entityType, setEntityType] = useState("");
  const [action, setAction] = useState("");
  const [events, setEvents] = useState<AdminAuditEvent[]>([]);
  const [error, setError] = useState<string | null>(null);

  const loadEvents = useCallback(async () => {
    setError(null);
    try {
      const res = await apiClient.listAdminAuditEvents(
        session.accessToken,
        entityType.trim() || undefined,
        action.trim() || undefined
      );
      setEvents(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load audit log");
    }
  }, [session.accessToken, entityType, action]);

  useEffect(() => {
    void loadEvents();
  }, [loadEvents]);

  return (
    <div>
      <h1>Audit Log</h1>
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      <div className="card">
        <div className="row" style={{ alignItems: "flex-end" }}>
          <div className="col">
            <label htmlFor="audit-entity">Entity Type</label>
            <input
              id="audit-entity"
              value={entityType}
              onChange={(e) => setEntityType(e.target.value)}
              placeholder="kyc_submission, cause, user..."
            />
          </div>
          <div className="col">
            <label htmlFor="audit-action">Action</label>
            <input
              id="audit-action"
              value={action}
              onChange={(e) => setAction(e.target.value)}
              placeholder="KYC_APPROVE..."
            />
          </div>
          <div>
            <button type="button" className="btn" onClick={() => void loadEvents()}>
              Filter
            </button>
          </div>
        </div>

        <table>
          <thead>
            <tr>
              <th>Action</th>
              <th>Entity</th>
              <th>Actor</th>
              <th>New Values</th>
              <th>Timestamp</th>
            </tr>
          </thead>
          <tbody>
            {events.length === 0 ? (
              <tr>
                <td colSpan={5}>No audit events found.</td>
              </tr>
            ) : (
              events.map((ev) => (
                <tr key={ev.id}>
                  <td>
                    <span className="badge">{ev.action}</span>
                  </td>
                  <td>
                    {ev.entity_type}:{ev.entity_id}
                  </td>
                  <td>{ev.actor_user_id ?? "system"}</td>
                  <td>
                    <code>{JSON.stringify(ev.new_values ?? {})}</code>
                  </td>
                  <td>{new Date(ev.created_at).toLocaleString()}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
