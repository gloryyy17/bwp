export type AdminRole =
  | "SUPER_ADMIN"
  | "KYC_REVIEWER"
  | "CONTENT_ADMIN"
  | "FINANCE_ADMIN";

export const ROLE_LABELS: Record<AdminRole, string> = {
  SUPER_ADMIN: "Super Admin",
  KYC_REVIEWER: "KYC Reviewer",
  CONTENT_ADMIN: "Content Admin",
  FINANCE_ADMIN: "Finance Admin",
};

export type ContentLocale = "en" | "mr" | "hi";

export type NavSection =
  | "overview"
  | "kyc"
  | "causes"
  | "users"
  | "referrals"
  | "ledger"
  | "audit";

export interface AuthSession {
  accessToken: string;
  userId: string;
  email: string;
  fullName: string;
  roles: AdminRole[];
}

export type KYCStatus =
  | "PENDING"
  | "SUBMITTED"
  | "APPROVED"
  | "REJECTED"
  | "CORRECTION_REQUIRED";

export type KYCReviewAction = "APPROVE" | "REJECT" | "REQUEST_CORRECTION";

export interface KYCFieldConfig {
  field_key: string;
  label: string;
  field_type: string;
  required: boolean;
  is_active: boolean;
  display_order: number;
  validation_regex?: string | null;
}

export interface KYCQueueItem {
  submission_id: string;
  user_id: string;
  user_full_name: string;
  user_email: string;
  document_type: string;
  status: KYCStatus;
  submitted_at: string;
}

export interface KYCReviewEvent {
  id: string;
  submission_id: string;
  reviewer_user_id: string;
  action: KYCReviewAction;
  remarks: string | null;
  created_at: string;
}

export interface KYCSubmissionReview {
  submission_id: string;
  user_id: string;
  user_full_name: string;
  user_email: string;
  user_kyc_status: KYCStatus;
  document_type: string;
  document_presigned_url: string;
  presigned_url_expires_in_seconds: number;
  status: KYCStatus;
  submitted_data: Record<string, unknown>;
  submitted_at: string;
  reviewed_at: string | null;
  review_history: KYCReviewEvent[];
}

export type CauseStatus = "ACTIVE" | "PAUSED" | "CLOSED";
export type ImpactExampleStatus = "PENDING" | "APPROVED" | "REJECTED";
export type UtilizationReportStatus = "SUBMITTED" | "VERIFIED" | "REJECTED";

export interface UtilizationReport {
  id: string;
  cause_id: string;
  report_title: string;
  description: string;
  amount_spent_paise: number;
  evidence_reference: string;
  status: UtilizationReportStatus;
  submitted_at: string;
  verified_at: string | null;
}

export interface ImpactExample {
  id: string;
  cause_id: string;
  locale: ContentLocale;
  title: string;
  description: string;
  amount_paise: number;
  status: ImpactExampleStatus;
  reviewed_at: string | null;
  created_at: string;
}

export interface CauseTranslation {
  locale: ContentLocale;
  title: string;
  description: string;
  category_label: string;
}

export interface CauseItem {
  id: string;
  organization_user_id: string;
  locale: ContentLocale;
  title: string;
  description: string;
  category: string;
  status: CauseStatus;
  min_allocation_paise: number;
  total_collected_paise: number;
  total_utilized_paise: number;
  available_balance_paise: number;
  available_locales: ContentLocale[];
  approved_impact_examples: ImpactExample[];
  verified_utilization_reports: UtilizationReport[];
  created_at: string;
  updated_at: string;
}

export interface CauseAdminDetail extends CauseItem {
  translations: CauseTranslation[];
  all_impact_examples: ImpactExample[];
  all_utilization_reports: UtilizationReport[];
}

export function formatPaiseToInr(paise: number): string {
  const rupees = paise / 100;
  return `₹${rupees.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} (${paise} paise)`;
}

export interface AdminOverview {
  total_users: number;
  pending_kyc_count: number;
  active_causes_count: number;
  total_donated_paise: number;
  total_audit_events: number;
}

export type AccountStatus = "ACTIVE" | "SUSPENDED";

export interface AdminUserItem {
  id: string;
  full_name: string;
  email: string;
  kyc_status: KYCStatus;
  account_status: AccountStatus;
  roles: string[];
  created_at: string;
}

export interface AdminReferralItem {
  id: string;
  code: string;
  owner_user_id: string;
  owner_email: string;
  is_active: boolean;
  redemption_count: number;
  created_at: string;
}

export type LedgerEntryType = "CREDIT" | "REVERSAL" | "ADJUSTMENT";

export interface AdminLedgerEntry {
  id: string;
  donation_intent_id: string;
  payment_attempt_id: string | null;
  original_entry_id: string | null;
  entry_type: LedgerEntryType;
  amount_paise: number;
  reference: string;
  adjustment_reason: string | null;
  created_at: string;
}

export interface AdminAuditEvent {
  id: string;
  actor_user_id: string | null;
  entity_type: string;
  entity_id: string;
  action: string;
  old_values: Record<string, unknown> | null;
  new_values: Record<string, unknown> | null;
  ip_address: string | null;
  created_at: string;
}
