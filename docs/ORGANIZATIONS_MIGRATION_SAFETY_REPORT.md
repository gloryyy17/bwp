# Organizations Migration Safety Report (`c4e8a1b92d30`)

**Date:** 2026-12-22  
**Target Project:** Existing Supabase PostgreSQL `scwaolrnqowcuzjnebdt` (`aws-1-eu-west-1.pooler.supabase.com:5432`, `sslmode=require`)  
**Migration Evaluated:** `b6c4a9d21f70` -> `c4e8a1b92d30` (`alembic/versions/c4e8a1b92d30_add_organizations_and_documents.py`)  
**Execution Status:** **NOT EXECUTED YET** (`Safe Verification Only — Awaiting User Approval`)

---

## 1. Backup & Recovery Verification

Before touching any schema object, a full pre-migration snapshot of Supabase `public` (including all `25` existing tables, enums, triggers, functions, and live rows) was captured and verified using PostgreSQL 19.0 `pg_dump.exe` / `pg_restore.exe`:

| Artifact | Size | Verification |
| :--- | :--- | :--- |
| `supabase_pre_c4e8a1b92d30_20261222.dump` *(custom `-Fc`)* | `93,896` bytes | `pg_restore --list` exited `0` with **`229`** verified TOC entries |
| `supabase_pre_c4e8a1b92d30_20261222.sql` *(plain SQL `-Fp`)* | `66,750` bytes | Readable SQL dump saved in scratch backup folder |

### Recovery & Rollback Options
1. **Alembic Reversible Downgrade (Zero Impact on Existing `25` Tables):**
   - `downgrade()` of `c4e8a1b92d30` drops only `organization_documents`, `organizations`, `organization_document_kind_enum`, and `organization_status_enum`.
2. **Pre-Migration Archive Restore:**
   - Full `public` schema & row restore is available from `supabase_pre_c4e8a1b92d30_20261222.dump` via `pg_restore`.
3. **Supabase Managed Backups / PITR:**
   - Supabase automated daily backups / Point-in-Time Recovery (depending on project plan tier) remain intact; this migration makes no changes to Supabase-managed schemas (`auth`, `storage`, `vault`, etc.).

---

## 2. Live Supabase State vs. Required Schema (`scwaolrnqowcuzjnebdt`)

Inspected live Supabase `public` schema read-only:

- **Live `alembic_version`:** `b6c4a9d21f70` (`b6c4a9d21f70 (mergepoint)`)
- **Existing Tables (`25`):** All `25` existing BWP tables + `18` enums are intact (`extra_unexpected_tables: []`).
- **Live Non-Zero Row Counts Preserved:**
  - `users`: `1` row (`SUPER_ADMIN` login account)
  - `roles`: `1` row (`SUPER_ADMIN`)
  - `user_roles`: `1` row
  - `refresh_tokens`: `13` rows
  - `audit_events`: `14` rows
- **Missing Tables to Create (`2`):**
  - `organizations`
  - `organization_documents`

---

## 3. Single Alembic Migration Head Verification

- `python -m alembic heads`: **`c4e8a1b92d30 (head)`** (verified **1** unique head, no split branches or merge conflicts).
- `python -m alembic current` (live Supabase): **`b6c4a9d21f70 (mergepoint)`**.

---

## 4. Exact SQL Review of Pending Migration (`b6c4a9d21f70 -> c4e8a1b92d30`)

Verified via `python -m alembic upgrade b6c4a9d21f70:c4e8a1b92d30 --sql`:

- **Transaction Boundary:** Wrapped in `BEGIN; ... COMMIT;`.
- **Operations Executed:**
  1. `CREATE TYPE organization_status_enum AS ENUM ('ACTIVE', 'SUSPENDED');`
  2. `CREATE TYPE organization_document_kind_enum AS ENUM ('CERTIFICATE', 'LOGO', 'PAN_CARD');`
  3. `CREATE TABLE organizations (...)` with `PRIMARY KEY (id)`, `UNIQUE (email)`, `FOREIGN KEY (created_by_user_id) REFERENCES users (id) ON DELETE RESTRICT`, `FOREIGN KEY (owner_user_id) REFERENCES users (id) ON DELETE SET NULL`, and 4 indexes (`organization_name`, `country`, `status`, `created_at`).
  4. `CREATE TABLE organization_documents (...)` with `PRIMARY KEY (id)`, `CHECK (size_bytes > 0)`, `UNIQUE (object_key)`, `UNIQUE (organization_id, document_kind)`, `FOREIGN KEY (organization_id) REFERENCES organizations (id) ON DELETE RESTRICT`, `FOREIGN KEY (uploaded_by_user_id) REFERENCES users (id) ON DELETE RESTRICT`, and index `ix_organization_documents_organization_id`.
  5. `UPDATE alembic_version SET version_num='c4e8a1b92d30' WHERE alembic_version.version_num = 'b6c4a9d21f70';`

### Safety Assessment
- **Additive Only:** Zero `ALTER TABLE`, `DROP`, `TRUNCATE`, `DELETE`, or data transformations on any existing table.
- **Zero Impact on Existing Data & Keys:** Existing `users`, `roles`, `user_roles`, `refresh_tokens`, `audit_events`, KYC encryption key (`KYC_ENCRYPTION_KEY`), and private Supabase Storage bucket (`kyc-documents`) remain completely untouched.

---

## 5. Pending User Approval for Production Rollout

No production migration, Git commit/push, or Render deploy has been executed yet. Reply to approve:

1. Apply non-destructive migration `python -m alembic upgrade head` (`b6c4a9d21f70 -> c4e8a1b92d30`) on Supabase `scwaolrnqowcuzjnebdt` and verify `alembic check`.
2. Commit and push the verified Organizations backend + Admin Dashboard files to `origin/pratham`.
3. Redeploy `bwp-1` and `bwp-admin-web` on Render and verify live endpoints & UI.
