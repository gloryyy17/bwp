import type {
  AccountStatus,
  AdminAuditEvent,
  AdminLedgerEntry,
  AdminOverview,
  AdminReferralItem,
  AdminUserItem,
  AuthSession,
  CauseItem,
  CauseStatus,
  CauseTranslation,
  ContentLocale,
  ImpactExample,
  KycFieldConfig,
  KycQueueItem,
  KycReviewDetail,
  KycStatus,
  LedgerEntryType,
  MfaChallengeResponse,
  TransparencySummary,
  UtilizationReport,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

async function requestJson<T>(
  path: string,
  options: RequestInit = {},
  token?: string,
  extraHeaders?: Record<string, string>
): Promise<T> {
  const headers = new Headers(options.headers);
  const isFormData = typeof FormData !== "undefined" && options.body instanceof FormData;
  if (!isFormData) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (extraHeaders) {
    for (const [k, v] of Object.entries(extraHeaders)) {
      headers.set(k, v);
    }
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errBody = (await res.json()) as {
        detail?: string;
        error?: { message?: string };
      };
      message = errBody?.error?.message ?? errBody?.detail ?? message;
    } catch {
      // Keep status message
    }
    throw new Error(message);
  }
  return (await res.json()) as T;
}

export const apiClient = {
  login(email: string, password: string): Promise<MfaChallengeResponse> {
    return requestJson<MfaChallengeResponse>("/auth/admin/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },

  verifyMfa(challengeId: string, otp: string): Promise<AuthSession> {
    return requestJson<AuthSession>("/auth/mfa/verify", {
      method: "POST",
      body: JSON.stringify({ challenge_id: challengeId, otp }),
    });
  },

  reauth(token: string, password: string): Promise<{ reauth_token: string; expires_in_seconds: number }> {
    return requestJson<{ reauth_token: string; expires_in_seconds: number }>(
      "/auth/admin/reauth",
      {
        method: "POST",
        body: JSON.stringify({ password }),
      },
      token
    );
  },

  getTransparencySummary(): Promise<TransparencySummary> {
    return requestJson<TransparencySummary>("/transparency/summary");
  },

  async listPublicCauses(locale: ContentLocale = "en"): Promise<CauseItem[]> {
    const res = await requestJson<CauseItem[] | { items: CauseItem[] }>(
      `/causes?locale=${locale}`
    );
    return Array.isArray(res) ? res : res.items;
  },

  getAdminOverview(token: string): Promise<AdminOverview> {
    return requestJson<AdminOverview>("/admin/overview", {}, token);
  },

  listKycQueue(
    token: string,
    statusFilter?: KycStatus
  ): Promise<{ items: KycQueueItem[]; total: number }> {
    const query = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : "";
    return requestJson(`/admin/kyc/queue${query}`, {}, token);
  },

  getKycReview(token: string, submissionId: string): Promise<KycReviewDetail> {
    return requestJson<KycReviewDetail>(`/kyc/submissions/${submissionId}`, {}, token);
  },

  decideKyc(
    token: string,
    submissionId: string,
    action: "APPROVE" | "REJECT" | "REQUEST_CORRECTION",
    remarks?: string
  ): Promise<unknown> {
    return requestJson(
      `/kyc/submissions/${submissionId}/review`,
      {
        method: "POST",
        body: JSON.stringify({ action, remarks: remarks || null }),
      },
      token
    );
  },

  getKycFields(token: string): Promise<{ fields: KycFieldConfig[] }> {
    return requestJson("/kyc/fields", {}, token);
  },

  updateKycFields(
    token: string,
    fields: KycFieldConfig[],
    reauthToken: string
  ): Promise<{ fields: KycFieldConfig[] }> {
    return requestJson(
      "/kyc/fields",
      {
        method: "PUT",
        body: JSON.stringify({ fields }),
      },
      token,
      { "X-Admin-Reauth-Token": reauthToken }
    );
  },

  async listCauses(
    token: string,
    locale: ContentLocale = "en"
  ): Promise<{ items: CauseItem[]; total: number }> {
    const res = await requestJson<CauseItem[] | { items: CauseItem[]; total: number }>(
      `/causes?locale=${locale}&include_all=true`,
      {},
      token
    );
    if (Array.isArray(res)) {
      return { items: res, total: res.length };
    }
    return res;
  },

  createCause(
    token: string,
    payload: {
      title: string;
      description: string;
      category: string;
      min_allocation_paise: number;
      goal_paise: number;
      image_url?: string | null;
    }
  ): Promise<CauseItem> {
    return requestJson<CauseItem>(
      "/causes",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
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
      goal_paise?: number;
      image_url?: string | null;
      status?: CauseStatus;
      status_remarks?: string;
    }
  ): Promise<CauseItem> {
    return requestJson<CauseItem>(
      `/causes/${causeId}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      },
      token
    );
  },

  uploadCauseImage(token: string, file: File): Promise<{ url: string }> {
    const formData = new FormData();
    formData.append("file", file);
    return requestJson<{ url: string }>(
      "/media/upload",
      {
        method: "POST",
        body: formData,
      },
      token
    );
  },

  updateCauseFunds(
    token: string,
    causeId: string,
    payload: {
      goal_paise?: number;
      target_collected_paise?: number;
      target_utilized_paise?: number;
      reason: string;
    }
  ): Promise<{
    cause_id: string;
    goal_paise: number;
    total_collected_paise: number;
    total_utilized_paise: number;
    available_balance_paise: number;
  }> {
    return requestJson(
      `/admin/causes/${causeId}/funds`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      token
    );
  },

  upsertTranslations(
    token: string,
    causeId: string,
    translations: CauseTranslation[]
  ): Promise<unknown> {
    return requestJson(
      `/causes/${causeId}/translations`,
      {
        method: "PUT",
        body: JSON.stringify({ translations }),
      },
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
    return requestJson<ImpactExample>(
      `/causes/${causeId}/impact-examples`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      token
    );
  },

  reviewImpactExample(
    token: string,
    exampleId: string,
    status: "APPROVED" | "REJECTED"
  ): Promise<ImpactExample> {
    return requestJson<ImpactExample>(
      `/causes/impact-examples/${exampleId}/review`,
      {
        method: "POST",
        body: JSON.stringify({ status }),
      },
      token
    );
  },

  submitUtilizationReport(
    token: string,
    causeId: string,
    payload: {
      report_title: string;
      description: string;
      amount_spent_paise: number;
      evidence_reference: string;
    }
  ): Promise<UtilizationReport> {
    return requestJson<UtilizationReport>(
      `/causes/${causeId}/utilization-reports`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      token
    );
  },

  verifyUtilizationReport(
    token: string,
    reportId: string,
    status: "VERIFIED" | "REJECTED"
  ): Promise<UtilizationReport> {
    return requestJson<UtilizationReport>(
      `/causes/utilization-reports/${reportId}/verify`,
      {
        method: "POST",
        body: JSON.stringify({ status }),
      },
      token
    );
  },

  listAdminUsers(token: string): Promise<{ items: AdminUserItem[]; total: number }> {
    return requestJson("/admin/users", {}, token);
  },

  updateUserAccountStatus(
    token: string,
    userId: string,
    accountStatus: AccountStatus,
    remarks: string,
    reauthToken: string
  ): Promise<AdminUserItem> {
    return requestJson(
      `/admin/users/${userId}/status`,
      {
        method: "PATCH",
        body: JSON.stringify({ account_status: accountStatus, remarks }),
      },
      token,
      { "X-Admin-Reauth-Token": reauthToken }
    );
  },

  listAdminReferrals(token: string): Promise<{ items: AdminReferralItem[]; total: number }> {
    return requestJson("/admin/referrals", {}, token);
  },

  createReferralCode(
    token: string,
    customCode?: string
  ): Promise<{ id: string; code: string; is_active: boolean }> {
    return requestJson(
      "/referrals/codes",
      {
        method: "POST",
        body: JSON.stringify({ custom_code: customCode?.trim() || null }),
      },
      token
    );
  },

  toggleReferralCode(
    token: string,
    codeId: string,
    isActive: boolean
  ): Promise<{ id: string; code: string; is_active: boolean }> {
    return requestJson(
      `/referrals/codes/${codeId}`,
      {
        method: "PATCH",
        body: JSON.stringify({ is_active: isActive }),
      },
      token
    );
  },

  listAdminLedger(
    token: string,
    entryType?: LedgerEntryType
  ): Promise<{ items: AdminLedgerEntry[]; total: number }> {
    const query = entryType ? `?entry_type=${encodeURIComponent(entryType)}` : "";
    return requestJson(`/admin/ledger${query}`, {}, token);
  },

  async listAdminAuditEvents(
    token: string,
    entityType?: string,
    action?: string
  ): Promise<{ items: AdminAuditEvent[]; total: number }> {
    const params = new URLSearchParams();
    if (entityType) params.set("entity_type", entityType);
    if (action) params.set("action", action);
    const qs = params.toString() ? `?${params.toString()}` : "";
    const res = await requestJson<
      AdminAuditEvent[] | { items: AdminAuditEvent[]; total: number }
    >(`/admin/audit-events${qs}`, {}, token);
    if (Array.isArray(res)) {
      return { items: res, total: res.length };
    }
    return res;
  },
};
