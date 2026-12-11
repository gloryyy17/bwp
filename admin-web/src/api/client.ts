import type {
  AccountStatus,
  AdminAuditEvent,
  AdminLedgerEntry,
  AdminOverview,
  AdminReferralItem,
  AdminUserItem,
  AuthSession,
  CauseAdminDetail,
  CauseItem,
  CauseStatus,
  CauseTranslation,
  ContentLocale,
  ImpactExample,
  ImpactExampleStatus,
  KYCFieldConfig,
  KYCQueueItem,
  KYCReviewAction,
  KYCStatus,
  KYCSubmissionReview,
  LedgerEntryType,
  UtilizationReport,
  UtilizationReportStatus,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let code = `HTTP_${res.status}`;
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.error?.message) {
        code = data.error.code ?? code;
        message = data.error.message;
      } else if (typeof data?.detail === "string") {
        message = data.detail;
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new ApiError(res.status, code, message);
  }

  return (await res.json()) as T;
}

export interface LoginChallengeResponse {
  challenge_id: string;
  mfa_required: boolean;
}

export const apiClient = {
  login(email: string, password: string): Promise<LoginChallengeResponse> {
    return request<LoginChallengeResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },

  verifyMfa(challengeId: string, otpCode: string): Promise<AuthSession> {
    return request<AuthSession>("/auth/mfa/verify", {
      method: "POST",
      body: JSON.stringify({ challenge_id: challengeId, otp_code: otpCode }),
    });
  },

  getKycQueue(
    token: string,
    status?: KYCStatus
  ): Promise<{ items: KYCQueueItem[]; total: number }> {
    const qs = status ? `?status=${encodeURIComponent(status)}` : "";
    return request(`/kyc/queue${qs}`, {}, token);
  },

  getKycSubmissionReview(
    token: string,
    submissionId: string
  ): Promise<KYCSubmissionReview> {
    return request(`/kyc/submissions/${submissionId}`, {}, token);
  },

  decideKycSubmission(
    token: string,
    submissionId: string,
    action: KYCReviewAction,
    remarks?: string
  ): Promise<{ status: KYCStatus }> {
    return request(
      `/kyc/submissions/${submissionId}/decide`,
      {
        method: "POST",
        body: JSON.stringify({ action, remarks: remarks || null }),
      },
      token
    );
  },

  getKycFields(token: string): Promise<{ fields: KYCFieldConfig[] }> {
    return request("/kyc/fields", {}, token);
  },

  updateKycFields(
    token: string,
    fields: KYCFieldConfig[],
    reauthToken?: string
  ): Promise<{ fields: KYCFieldConfig[] }> {
    return request(
      "/kyc/fields",
      {
        method: "PUT",
        headers: reauthToken ? { "X-Admin-Reauth-Token": reauthToken } : undefined,
        body: JSON.stringify({ fields }),
      },
      token
    );
  },

  listCauses(
    token: string,
    locale: ContentLocale,
    status?: CauseStatus
  ): Promise<{ items: CauseItem[]; total: number }> {
    const params = new URLSearchParams({ locale });
    if (status) params.set("status", status);
    return request(`/causes?${params.toString()}`, {}, token);
  },

  getCauseAdminDetail(
    token: string,
    causeId: string,
    locale: ContentLocale = "en"
  ): Promise<CauseAdminDetail> {
    return request(`/causes/${causeId}/admin?locale=${locale}`, {}, token);
  },

  createCause(
    token: string,
    payload: {
      organization_user_id: string;
      title: string;
      description: string;
      category: string;
      min_allocation_paise: number;
      status: CauseStatus;
    }
  ): Promise<CauseAdminDetail> {
    return request(
      "/causes",
      { method: "POST", body: JSON.stringify(payload) },
      token
    );
  },

  updateCause(
    token: string,
    causeId: string,
    payload: {
      title?: string;
      description?: string;
      category?: string;
      min_allocation_paise?: number;
      status?: CauseStatus;
      remarks?: string;
    }
  ): Promise<CauseAdminDetail> {
    return request(
      `/causes/${causeId}`,
      { method: "PATCH", body: JSON.stringify(payload) },
      token
    );
  },

  upsertCauseTranslation(
    token: string,
    causeId: string,
    locale: ContentLocale,
    payload: Omit<CauseTranslation, "locale">
  ): Promise<CauseTranslation> {
    return request(
      `/causes/${causeId}/translations/${locale}`,
      { method: "PUT", body: JSON.stringify(payload) },
      token
    );
  },

  createImpactExample(
    token: string,
    causeId: string,
    payload: {
      locale: ContentLocale;
      title: string;
      description: string;
      amount_paise: number;
    }
  ): Promise<ImpactExample> {
    return request(
      `/causes/${causeId}/impact-examples`,
      { method: "POST", body: JSON.stringify(payload) },
      token
    );
  },

  decideImpactExample(
    token: string,
    exampleId: string,
    status: ImpactExampleStatus,
    reauthToken?: string
  ): Promise<ImpactExample> {
    return request(
      `/causes/impact-examples/${exampleId}/decide`,
      {
        method: "POST",
        headers: reauthToken ? { "X-Admin-Reauth-Token": reauthToken } : undefined,
        body: JSON.stringify({ status }),
      },
      token
    );
  },

  createUtilizationReport(
    token: string,
    causeId: string,
    payload: {
      report_title: string;
      description: string;
      amount_spent_paise: number;
      evidence_reference: string;
    }
  ): Promise<UtilizationReport> {
    return request(
      `/causes/${causeId}/utilization-reports`,
      { method: "POST", body: JSON.stringify(payload) },
      token
    );
  },

  decideUtilizationReport(
    token: string,
    reportId: string,
    status: UtilizationReportStatus,
    reauthToken?: string
  ): Promise<UtilizationReport> {
    return request(
      `/causes/utilization-reports/${reportId}/decide`,
      {
        method: "POST",
        headers: reauthToken ? { "X-Admin-Reauth-Token": reauthToken } : undefined,
        body: JSON.stringify({ status }),
      },
      token
    );
  },

  getAdminOverview(token: string): Promise<AdminOverview> {
    return request("/admin/overview", {}, token);
  },

  listAdminUsers(
    token: string
  ): Promise<{ items: AdminUserItem[]; total: number }> {
    return request("/admin/users", {}, token);
  },

  updateUserAccountStatus(
    token: string,
    userId: string,
    accountStatus: AccountStatus,
    remarks?: string,
    reauthToken?: string
  ): Promise<AdminUserItem> {
    return request(
      `/admin/users/${userId}/status`,
      {
        method: "PATCH",
        headers: reauthToken ? { "X-Admin-Reauth-Token": reauthToken } : undefined,
        body: JSON.stringify({
          account_status: accountStatus,
          remarks: remarks || null,
        }),
      },
      token
    );
  },

  listAdminReferrals(
    token: string
  ): Promise<{ items: AdminReferralItem[]; total: number }> {
    return request("/admin/referrals", {}, token);
  },

  listAdminLedger(
    token: string,
    entryType?: LedgerEntryType
  ): Promise<{ items: AdminLedgerEntry[]; total: number }> {
    const qs = entryType ? `?entry_type=${encodeURIComponent(entryType)}` : "";
    return request(`/admin/ledger${qs}`, {}, token);
  },

  listAdminAuditEvents(
    token: string,
    entityType?: string,
    action?: string
  ): Promise<{ items: AdminAuditEvent[]; total: number }> {
    const params = new URLSearchParams();
    if (entityType) params.set("entity_type", entityType);
    if (action) params.set("action", action);
    const qs = params.toString() ? `?${params.toString()}` : "";
    return request(`/admin/audit-events${qs}`, {}, token);
  },
};
