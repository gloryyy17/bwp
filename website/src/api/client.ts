import type { CauseItem, ContentLocale, TransparencySummary } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

async function requestJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
  });
  if (!res.ok) {
    throw new Error(`Request failed (${res.status})`);
  }
  return (await res.json()) as T;
}

export const apiClient = {
  getTransparencySummary(): Promise<TransparencySummary> {
    return requestJson<TransparencySummary>("/transparency/summary");
  },

  async listPublicCauses(locale: ContentLocale = "en"): Promise<CauseItem[]> {
    const res = await requestJson<CauseItem[] | { items: CauseItem[] }>(
      `/causes?locale=${locale}`
    );
    return Array.isArray(res) ? res : res.items;
  },
};
