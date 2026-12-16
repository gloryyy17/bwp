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

export function formatPaiseToInr(paise: number): string {
  const rupees = paise / 100;
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: paise % 100 === 0 ? 0 : 2,
  }).format(rupees);
}
