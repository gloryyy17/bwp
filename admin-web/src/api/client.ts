import type {
  AccountStatus,
  AdminAuditEvent,
  AdminDonationItem,
  AdminLedgerEntry,
  AdminOverview,
  AdminReferralItem,
  AdminStatisticsResponse,
  AdminUserItem,
  AuthenticatedUser,
  CauseItem,
  CauseStatus,
  CauseTranslation,
  ContentLocale,
  DonationIntentStatus,
  ImpactExample,
  KycQueueItem,
  KycReviewDetail,
  KycStatus,
  LedgerEntryType,
  LoginTokenResponse,
  OrganizationDocumentItem,
  OrganizationDocumentKind,
  OrganizationItem,
  OrganizationReviewPayload,
  OrganizationStatus,
  OrganizationUpdatePayload,
  TransparencySummary,
  UtilizationReport,
} from "../types";

export function resolveApiBase(rawBase?: string): string {
  const trimmed = (rawBase ?? "").trim().replace(/\/+$/, "");
  if (!trimmed) {
    return "/api/v1";
  }
  if (/\/api\/v1$/i.test(trimmed)) {
    return trimmed;
  }
  if (/^https?:\/\//i.test(trimmed)) {
    return `${trimmed}/api/v1`;
  }
  return trimmed;
}

const API_BASE = resolveApiBase(import.meta.env.VITE_API_BASE_URL);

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
  resolveMediaUrl(url: string | null | undefined): string | null {
    const trimmed = url?.trim();
    if (!trimmed) {
      return null;
    }
    if (/^https?:\/\//i.test(trimmed)) {
      return trimmed;
    }
    const apiOrigin = new URL(API_BASE, window.location.href).origin;
    return new URL(trimmed, apiOrigin).toString();
  },

  login(email: string, password: string): Promise<LoginTokenResponse> {
    return requestJson<LoginTokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },

  logout(accessToken: string, refreshToken: string): Promise<{ message: string }> {
    return requestJson<{ message: string }>(
      "/auth/logout",
      {
        method: "POST",
        body: JSON.stringify({ refresh_token: refreshToken }),
      },
      accessToken
    );
  },

  getCurrentUser(token: string): Promise<AuthenticatedUser> {
    return requestJson<AuthenticatedUser>("/auth/me", {}, token);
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

  getAdminStatistics(token: string, months = 6): Promise<AdminStatisticsResponse> {
    return requestJson<AdminStatisticsResponse>(`/admin/statistics?months=${months}`, {}, token);
  },

  listAdminDonations(
    token: string,
    params: {
      search?: string;
      statusFilter?: DonationIntentStatus | "";
      limit?: number;
      offset?: number;
    } = {}
  ): Promise<{ items: AdminDonationItem[]; total: number }> {
    const query = new URLSearchParams();
    if (params.search?.trim()) query.set("search", params.search.trim());
    if (params.statusFilter) query.set("status_filter", params.statusFilter);
    query.set("limit", String(params.limit ?? 50));
    query.set("offset", String(params.offset ?? 0));
    return requestJson<{ items: AdminDonationItem[]; total: number }>(
      `/admin/donations?${query.toString()}`,
      {},
      token
    );
  },

  async downloadPaymentDocument(
    token: string,
    paymentAttemptId: string,
    kind: "certificate" | "receipt"
  ): Promise<Blob> {
    const response = await fetch(`${API_BASE}/payments/attempts/${paymentAttemptId}/${kind}.pdf`, {
      headers: {
        Accept: "application/pdf",
        Authorization: `Bearer ${token}`,
      },
      cache: "no-store",
    });
    if (!response.ok) {
      let message = `Request failed (${response.status})`;
      try {
        const body = (await response.json()) as { detail?: string; error?: { message?: string } };
        message = body.error?.message ?? body.detail ?? message;
      } catch {
        // Keep status text
      }
      throw new Error(message);
    }
    return response.blob();
  },

  listKycQueue(
    token: string,
    statusFilter?: KycStatus,
    limit = 50,
    offset = 0
  ): Promise<{ items: KycQueueItem[]; total: number }> {
    const params = new URLSearchParams();
    if (statusFilter) params.set("status_filter", statusFilter);
    params.set("limit", String(limit));
    params.set("offset", String(offset));
    return requestJson<KycQueueItem[]>(`/kyc/queue?${params.toString()}`, {}, token).then(
      (items) => ({ items, total: items.length })
    );
  },

  getKycReview(token: string, submissionId: string): Promise<KycReviewDetail> {
    return requestJson<KycReviewDetail>(`/kyc/submissions/${submissionId}`, {}, token);
  },

  async downloadKycDocument(token: string, submissionId: string): Promise<Blob> {
    const response = await fetch(
      `${API_BASE}/kyc/submissions/${submissionId}/document`,
      {
        headers: {
          Accept: "application/octet-stream",
          Authorization: `Bearer ${token}`,
        },
        cache: "no-store",
      }
    );
    if (!response.ok) {
      let message = `Request failed (${response.status})`;
      try {
        const body = (await response.json()) as {
          detail?: string;
          error?: { message?: string };
        };
        message = body.error?.message ?? body.detail ?? message;
      } catch {
        // Keep the status message for non-JSON errors.
      }
      throw new Error(message);
    }
    return response.blob();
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

  listAdminUsers(
    token: string,
    search?: string,
    limit = 50,
    offset = 0
  ): Promise<{ items: AdminUserItem[]; total: number }> {
    const params = new URLSearchParams();
    if (search?.trim()) params.set("search", search.trim());
    params.set("limit", String(limit));
    params.set("offset", String(offset));
    const qs = params.toString();
    const path = search?.trim() || limit !== 50 || offset !== 0 ? `/admin/users?${qs}` : "/admin/users";
    return requestJson(path, {}, token);
  },

  updateUserAccountStatus(
    token: string,
    userId: string,
    accountStatus: AccountStatus,
    reason: string
  ): Promise<AdminUserItem> {
    return requestJson(
      `/auth/users/${userId}/status`,
      {
        method: "PATCH",
        body: JSON.stringify({ account_status: accountStatus, reason }),
      },
      token
    );
  },

  listAdminReferrals(
    token: string,
    search?: string,
    limit = 50,
    offset = 0
  ): Promise<{ items: AdminReferralItem[]; total: number }> {
    const params = new URLSearchParams();
    if (search?.trim()) params.set("search", search.trim());
    params.set("limit", String(limit));
    params.set("offset", String(offset));
    const qs = params.toString();
    const path =
      search?.trim() || limit !== 50 || offset !== 0 ? `/admin/referrals?${qs}` : "/admin/referrals";
    return requestJson(path, {}, token);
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

  async listAdminLedger(
    token: string,
    entryType?: LedgerEntryType,
    limit = 200,
    offset = 0
  ): Promise<{ items: AdminLedgerEntry[]; total: number }> {
    const params = new URLSearchParams();
    if (entryType) params.set("entry_type", entryType);
    params.set("limit", String(limit));
    if (offset > 0) params.set("offset", String(offset));
    const items = await requestJson<AdminLedgerEntry[]>(
      `/payments/ledger?${params.toString()}`,
      {},
      token
    );
    return { items, total: items.length };
  },

  async listAdminAuditEvents(
    token: string,
    entityType?: string,
    action?: string,
    limit = 50,
    offset = 0
  ): Promise<{ items: AdminAuditEvent[]; total: number }> {
    const params = new URLSearchParams();
    if (entityType) params.set("entity_type", entityType);
    if (action) params.set("action", action);
    if (limit !== 50) params.set("limit", String(limit));
    if (offset > 0) params.set("offset", String(offset));
    const qs = params.toString() ? `?${params.toString()}` : "";
    const res = await requestJson<
      AdminAuditEvent[] | { items: AdminAuditEvent[]; total: number }
    >(`/admin/audit-events${qs}`, {}, token);
    if (Array.isArray(res)) {
      return { items: res, total: res.length };
    }
    return res;
  },

  async listOrganizations(
    token: string,
    search?: string,
    limit = 50,
    offset = 0,
    statusFilter?: OrganizationStatus | ""
  ): Promise<{ items: OrganizationItem[]; total: number }> {
    const params = new URLSearchParams();
    if (search && search.trim()) params.set("search", search.trim());
    if (statusFilter) params.set("status", statusFilter);
    if (limit !== 50) params.set("limit", String(limit));
    if (offset > 0) params.set("offset", String(offset));
    const qs = params.toString() ? `?${params.toString()}` : "";
    return requestJson<{ items: OrganizationItem[]; total: number }>(
      `/admin/organizations${qs}`,
      {},
      token
    );
  },

  async reviewOrganization(
    token: string,
    organizationId: string,
    payload: OrganizationReviewPayload
  ): Promise<OrganizationItem> {
    return requestJson<OrganizationItem>(
      `/admin/organizations/${organizationId}/review`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      token
    );
  },

  async updateOrganization(
    token: string,
    organizationId: string,
    payload: OrganizationUpdatePayload
  ): Promise<OrganizationItem> {
    return requestJson<OrganizationItem>(
      `/admin/organizations/${organizationId}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      },
      token
    );
  },

  async uploadOrganizationDocument(
    token: string,
    organizationId: string,
    documentKind: OrganizationDocumentKind,
    file: File
  ): Promise<OrganizationDocumentItem> {
    const formData = new FormData();
    formData.append("file", file);
    return requestJson<OrganizationDocumentItem>(
      `/admin/organizations/${organizationId}/documents/${documentKind}`,
      {
        method: "POST",
        body: formData,
      },
      token
    );
  },

  async downloadOrganizationDocument(
    token: string,
    organizationId: string,
    documentKind: OrganizationDocumentKind
  ): Promise<Blob> {
    const res = await fetch(
      `${API_BASE}/admin/organizations/${organizationId}/documents/${documentKind}`,
      {
        cache: "no-store",
        headers: {
          Accept: "application/octet-stream",
          Authorization: `Bearer ${token}`,
        },
      }
    );
    if (!res.ok) {
      throw new Error(`Could not fetch organization ${documentKind.toLowerCase()} (${res.status})`);
    }
    return res.blob();
  },
};
