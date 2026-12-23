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
  | "donations"
  | "organizations"
  | "users"
  | "referrals"
  | "ledger"
  | "audit";

export interface AuthSession {
  accessToken: string;
  refreshToken?: string;
  userId: string;
  email: string;
  fullName: string;
  roles: AdminRole[];
}

export interface LoginTokenResponse {
  access_token: string;
  refresh_token: string;
  expires_in_seconds: number;
}

export interface AuthenticatedUser {
  id: string;
  full_name: string;
  email: string;
  roles: AdminRole[];
}

export type KycStatus =
  | "PENDING"
  | "SUBMITTED"
  | "APPROVED"
  | "REJECTED"
  | "CORRECTION_REQUIRED";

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
  document_reference: string;
  status: KycStatus;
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

export interface AdminStatisticsMonth {
  period: string;
  donations_paise: number;
  refunds_paise: number;
  net_donations_paise: number;
  utilization_paise: number;
  verified_donation_count: number;
}

export interface AdminStatisticsResponse {
  months: AdminStatisticsMonth[];
}

export interface AdminDonationAllocation {
  cause_id: string;
  cause_title: string;
  amount_paise: number;
}

export type DonationIntentStatus =
  | "CREATED"
  | "PENDING_PAYMENT"
  | "PAID"
  | "FAILED"
  | "CANCELLED"
  | "REFUNDED";

export interface AdminDonationItem {
  id: string;
  donor_user_id: string;
  donor_full_name: string;
  donor_email: string;
  idempotency_key: string;
  amount_paise: number;
  currency: string;
  status: DonationIntentStatus;
  payment_attempt_id: string | null;
  payment_provider: string | null;
  payment_status: string | null;
  verified_payment_id: string | null;
  allocations: AdminDonationAllocation[];
  created_at: string;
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

export type OrganizationStatus = "PENDING" | "APPROVED" | "REJECTED" | "ACTIVE" | "SUSPENDED";

export type OrganizationReviewAction = "APPROVE" | "REJECT" | "SUSPEND";

export type OrganizationDocumentKind = "CERTIFICATE" | "LOGO" | "PAN_CARD";

export interface OrganizationDocumentItem {
  id: string;
  organization_id: string;
  document_kind: OrganizationDocumentKind;
  content_type: string;
  size_bytes: number;
  original_filename: string | null;
  created_at: string;
  updated_at: string;
}

export interface OrganizationItem {
  id: string;
  owner_user_id: string | null;
  organization_name: string;
  email: string;
  phone: string;
  concerned_person: string;
  address: string;
  city?: string | null;
  state?: string | null;
  country: string;
  pan_number: string | null;
  status: OrganizationStatus;
  review_remarks?: string | null;
  reviewed_by?: string | null;
  reviewed_by_name?: string | null;
  reviewed_at?: string | null;
  created_by_user_id: string;
  created_at: string;
  updated_at: string;
  documents: OrganizationDocumentItem[];
}

export interface OrganizationUpdatePayload {
  organization_name?: string;
  email?: string;
  phone?: string;
  concerned_person?: string;
  address?: string;
  city?: string | null;
  state?: string | null;
  country?: string;
  pan_number?: string | null;
  status?: OrganizationStatus;
}

export interface OrganizationReviewPayload {
  action: OrganizationReviewAction;
  remarks?: string | null;
}

export function formatPaiseToInr(paise: number): string {
  const rupees = paise / 100;
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: paise % 100 === 0 ? 0 : 2,
  }).format(rupees);
}
