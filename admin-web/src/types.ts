export type AdminRole =
  | "SUPER_ADMIN"
  | "ADMIN"
  | "KYC_REVIEWER"
  | "CONTENT_ADMIN"
  | "FINANCE_ADMIN"
  | "ORGANIZATION"
  | "DONOR";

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

export interface MfaChallengeResponse {
  challenge_id: string;
  mfa_required: boolean;
  expires_in_seconds?: number;
  mock_otp_preview?: string | null;
}

export type KycStatus =
  | "PENDING"
  | "SUBMITTED"
  | "APPROVED"
  | "REJECTED"
  | "CORRECTION_REQUIRED";

export interface KycFieldConfig {
  field_key: string;
  label: string;
  field_type: string;
  required: boolean;
  is_active: boolean;
  display_order: number;
  validation_regex: string | null;
}

export interface KycQueueItem {
  submission_id: string;
  user_id: string;
  user_full_name: string;
  user_email: string;
  document_type: string;
  status: KycStatus;
  submitted_at: string;
}

export interface KycReviewEvent {
  id: string;
  submission_id: string;
  reviewer_user_id: string;
  action: "APPROVE" | "REJECT" | "REQUEST_CORRECTION";
  remarks: string | null;
  created_at: string;
}

export interface KycReviewDetail {
  submission_id: string;
  user_id: string;
  user_full_name: string;
  user_email: string;
  user_kyc_status: KycStatus;
  document_type: string;
  document_presigned_url: string;
  presigned_url_expires_in_seconds: number;
  status: KycStatus;
  submitted_data: Record<string, unknown>;
  submitted_at: string;
  reviewed_at: string | null;
  review_history: KycReviewEvent[];
}

export type ContentLocale = "en" | "mr" | "hi";
export type CauseStatus = "ACTIVE" | "PAUSED" | "CLOSED";

export interface CauseTranslation {
  locale: ContentLocale;
  title: string;
  description: string;
  category_label: string;
}

export interface ImpactExample {
  id: string;
  cause_id: string;
  locale: ContentLocale;
  title: string;
  description: string;
  amount_paise: number;
  status: "PENDING" | "APPROVED" | "REJECTED";
  reviewed_by_user_id: string | null;
  reviewed_at: string | null;
  created_at: string;
}

export interface UtilizationReport {
  id: string;
  cause_id: string;
  report_title: string;
  description: string;
  amount_spent_paise: number;
  evidence_reference: string;
  status: "SUBMITTED" | "VERIFIED" | "REJECTED";
  submitted_at: string;
  verified_at: string | null;
}

export interface CauseItem {
  id: string;
  organization_user_id: string;
  title: string;
  description: string;
  category: string;
  image_url: string | null;
  goal_paise: number;
  min_allocation_paise: number;
  category_label: string;
  locale: ContentLocale;
  status: CauseStatus;
  total_collected_paise: number;
  total_utilized_paise: number;
  available_balance_paise: number;
  translations: CauseTranslation[];
  approved_impact_examples: ImpactExample[];
  verified_utilization_reports: UtilizationReport[];
  created_at: string;
  updated_at: string;
}

export interface TransparencyBreakdown {
  cause_id: string;
  title: string;
  category: string;
  image_url: string | null;
  goal_paise: number;
  min_allocation_paise: number;
  collected_paise: number;
  utilized_paise: number;
  remaining_paise: number;
}

export interface TransparencySummary {
  total_collected_paise: number;
  total_utilized_paise: number;
  total_remaining_paise: number;
  cause_breakdowns: TransparencyBreakdown[];
  recent_verified_reports: UtilizationReport[];
}

export interface AdminOverview {
  total_users: number;
  pending_kyc_count: number;
  active_causes_count: number;
  total_donated_paise: number;
  total_utilized_paise?: number;
  total_remaining_paise?: number;
  total_audit_events: number;
}

export type AccountStatus = "ACTIVE" | "SUSPENDED";

export interface AdminUserItem {
  id: string;
  full_name: string;
  email: string;
  phone?: string | null;
  kyc_status: KycStatus;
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
  user_agent?: string | null;
  created_at: string;
}

export function formatPaiseToInr(paise: number): string {
  const rupees = paise / 100;
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: paise % 100 === 0 ? 0 : 2,
  }).format(rupees);
}
