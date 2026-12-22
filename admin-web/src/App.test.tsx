import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { apiClient } from "./api/client";
import { LoginMfaPage } from "./components/LoginMfaPage";
import { getPermittedSections } from "./components/Sidebar";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("Cause media URLs", () => {
  it("resolves relative API image paths on the configured API origin", () => {
    expect(apiClient.resolveMediaUrl("/api/v1/media/cause-image.png")).toBe(
      `${window.location.origin}/api/v1/media/cause-image.png`
    );
  });

  it("preserves absolute image URLs", () => {
    expect(apiClient.resolveMediaUrl("https://cdn.example.org/cause.png")).toBe(
      "https://cdn.example.org/cause.png"
    );
  });
});

describe("Login heading", () => {
  it("shows Super Admin", () => {
    render(<LoginMfaPage onAuthenticated={vi.fn()} />);
    expect(screen.getByRole("heading", { name: "Super Admin" })).toBeTruthy();
  });
});

describe("Role-based sidebar", () => {
  it("restricts KYC_REVIEWER to Overview and KYC Review", () => {
    const sections = getPermittedSections(["KYC_REVIEWER"]).map((s) => s.id);
    expect(sections).toEqual(["overview", "kyc"]);
  });

  it("restricts CONTENT_ADMIN to Overview and Causes", () => {
    const sections = getPermittedSections(["CONTENT_ADMIN"]).map((s) => s.id);
    expect(sections).toEqual(["overview", "causes"]);
  });

  it("grants SUPER_ADMIN all 9 sections", () => {
    const sections = getPermittedSections(["SUPER_ADMIN"]).map((s) => s.id);
    expect(sections).toEqual([
      "overview",
      "kyc",
      "causes",
      "donations",
      "organizations",
      "users",
      "referrals",
      "ledger",
      "audit",
    ]);
  });
});

describe("Backend login and KYC review flow", () => {
  it("authenticates a Super Admin and loads a KYC submission", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/auth/login")) {
        return new Response(
          JSON.stringify({
            access_token: "jwt-token",
            refresh_token: "refresh-token",
            expires_in_seconds: 1800,
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "u-1",
            email: "admin@example.org",
            full_name: "Synthetic Super Admin",
            roles: ["SUPER_ADMIN"],
          }),
          { status: 200 }
        );
      }
      if (url.includes("/kyc/queue")) {
        return new Response(
          JSON.stringify([
            {
              submission_id: "sub-1",
              user_id: "u-2",
              user_full_name: "Synthetic Donor",
              user_email: "donor@example.org",
              document_type: "PAN",
              status: "SUBMITTED",
              submitted_at: "2026-12-10T10:00:00Z",
            },
          ]),
          { status: 200 }
        );
      }
      if (url.endsWith("/kyc/submissions/sub-1")) {
        return new Response(
          JSON.stringify({
            submission_id: "sub-1",
            user_id: "u-2",
            user_full_name: "Synthetic Donor",
            user_email: "donor@example.org",
            user_kyc_status: "SUBMITTED",
            document_type: "PAN",
            document_reference: "secure-document-id",
            status: "SUBMITTED",
            submitted_at: "2026-12-10T10:00:00Z",
            reviewed_at: null,
            review_history: [],
          }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify({}), { status: 200 });
    });

    render(<App />);
    expect(
      screen.getByTitle("Buddhist Welfare Program official website")
    ).toBeTruthy();
    fireEvent.click(screen.getAllByRole("button", { name: "Admin Log In" })[0]);

    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "admin@example.org" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "pass123" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => screen.getByRole("button", { name: "KYC Review" }));
    expect(screen.getByRole("button", { name: "Donors & Accounts" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Donations & Contributions" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Causes & Content" })).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "KYC Review" }));
    await waitFor(() => screen.getByRole("button", { name: "Review" }));
    fireEvent.click(screen.getByRole("button", { name: "Review" }));

    await waitFor(() => screen.getByRole("button", { name: "Load protected document" }));
    expect(fetchMock).toHaveBeenCalled();
  });
});

describe("Admin user status API", () => {
  it("uses the backend auth route and reason payload", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response(JSON.stringify({}), { status: 200 }));

    await apiClient.updateUserAccountStatus(
      "admin-token",
      "user-1",
      "SUSPENDED",
      "Policy review"
    );

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/auth/users/user-1/status",
      expect.objectContaining({ method: "PATCH" })
    );
    const options = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(JSON.parse(options.body as string)).toEqual({
      account_status: "SUSPENDED",
      reason: "Policy review",
    });
    expect(new Headers(options.headers).get("Authorization")).toBe(
      "Bearer admin-token"
    );
  });
});

describe("Admin ledger API", () => {
  it("uses the backend payments ledger route and list response", async () => {
    const entry = {
      id: "ledger-1",
      donation_intent_id: "intent-1",
      payment_attempt_id: null,
      original_entry_id: null,
      entry_type: "REVERSAL",
      amount_paise: 2500,
      reference: "refund-1",
      adjustment_reason: null,
      created_at: "2026-01-01T00:00:00Z",
    };
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response(JSON.stringify([entry]), { status: 200 }));

    const result = await apiClient.listAdminLedger("admin-token", "REVERSAL");

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/payments/ledger?entry_type=REVERSAL&limit=200",
      expect.objectContaining({ headers: expect.any(Headers) })
    );
    expect(result).toEqual({ items: [entry], total: 1 });
  });
});

describe("Admin M7 Part 2 pages", () => {
  it("renders Overview, Users, Referrals, Read-Only Ledger, and Audit Log for ADMIN", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/auth/login")) {
        return new Response(
          JSON.stringify({
            access_token: "admin-jwt",
            refresh_token: "refresh-token",
            expires_in_seconds: 1800,
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "admin-1",
            email: "admin@example.org",
            full_name: "Synthetic Admin",
            roles: ["SUPER_ADMIN"],
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/admin/overview")) {
        return new Response(
          JSON.stringify({
            total_users: 12,
            pending_kyc_count: 3,
            active_causes_count: 6,
            total_donated_paise: 150000,
            total_utilized_paise: 45000,
            total_remaining_paise: 105000,
            total_audit_events: 8,
          }),
          { status: 200 }
        );
      }
      if (url.includes("/admin/statistics")) {
        return new Response(
          JSON.stringify({
            months: [
              {
                period: "2026-11",
                donations_paise: 50000,
                refunds_paise: 0,
                net_donations_paise: 50000,
                utilization_paise: 15000,
                verified_donation_count: 2,
              },
              {
                period: "2026-12",
                donations_paise: 100000,
                refunds_paise: 0,
                net_donations_paise: 100000,
                utilization_paise: 30000,
                verified_donation_count: 3,
              },
            ],
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/admin/users")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                id: "u-9",
                full_name: "Synthetic Donor",
                email: "donor9@example.org",
                kyc_status: "APPROVED",
                account_status: "ACTIVE",
                roles: ["DONOR"],
                created_at: "2026-12-10T10:00:00Z",
              },
            ],
            total: 1,
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/admin/referrals")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                id: "r-1",
                code: "SYNTH100",
                owner_user_id: "u-9",
                owner_email: "donor9@example.org",
                is_active: true,
                redemption_count: 4,
                created_at: "2026-12-10T10:00:00Z",
              },
            ],
            total: 1,
          }),
          { status: 200 }
        );
      }
      if (url.includes("/payments/ledger")) {
        return new Response(
          JSON.stringify([
            {
              id: "l-1",
              donation_intent_id: "d-1",
              payment_attempt_id: null,
              original_entry_id: null,
              entry_type: "CREDIT",
              amount_paise: 50000,
              reference: "LEDGER-SYNTH-1",
              adjustment_reason: null,
              created_at: "2026-12-10T10:00:00Z",
            },
          ]),
          { status: 200 }
        );
      }
      if (url.includes("/admin/audit-events")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                id: "a-1",
                actor_user_id: "admin-1",
                entity_type: "kyc_submission",
                entity_id: "sub-1",
                action: "KYC_APPROVE",
                old_values: { submission_status: "SUBMITTED" },
                new_values: { submission_status: "APPROVED" },
                ip_address: "127.0.0.1",
                created_at: "2026-12-10T10:00:00Z",
              },
            ],
            total: 1,
          }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify({}), { status: 200 });
    });

    render(<App />);
    expect(
      screen.getByTitle("Buddhist Welfare Program official website")
    ).toBeTruthy();
    fireEvent.click(screen.getAllByRole("button", { name: "Admin Log In" })[0]);

    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "admin@example.org" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "pass123" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => screen.getAllByText(/₹1,500/i)[0]);
    expect(screen.getByText(/30% Utilized/i)).toBeTruthy();
    expect(
      screen.getByRole("img", { name: "Monthly donations and utilization chart" })
    ).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Donors & Accounts" }));
    await waitFor(() => screen.getByText("donor9@example.org"));

    fireEvent.click(screen.getByRole("button", { name: "Referrals" }));
    await waitFor(() => screen.getByText("SYNTH100"));

    fireEvent.click(screen.getByRole("button", { name: "Ledger (Read-Only)" }));
    await waitFor(() => screen.getByText("LEDGER-SYNTH-1"));

    fireEvent.click(screen.getByRole("button", { name: "Audit Log" }));
    await waitFor(() => screen.getByText("KYC_APPROVE"));
  });
});

describe("Super Admin access control", () => {
  it("rejects a non-Super Admin role after authenticating", async () => {
    const onAuthenticated = vi.fn();
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            access_token: "donor-jwt",
            refresh_token: "refresh-token",
            expires_in_seconds: 1800,
          }),
          { status: 200 }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            id: "donor-1",
            email: "donor@example.org",
            full_name: "Synthetic Donor",
            roles: ["DONOR"],
          }),
          { status: 200 }
        )
      );

    render(<LoginMfaPage onAuthenticated={onAuthenticated} />);
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "donor@example.org" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "pass123" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() =>
      expect(screen.getByRole("alert").textContent).toContain("Only Super Admin")
    );
    expect(onAuthenticated).not.toHaveBeenCalled();
  });
});

describe("Protected KYC document access", () => {
  it("sends the Super Admin bearer token and avoids caching the document", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(new Uint8Array([37, 80, 68, 70]), {
        status: 200,
        headers: { "Content-Type": "application/pdf" },
      })
    );

    const document = await apiClient.downloadKycDocument("admin-jwt", "sub-1");

    expect(document.type).toBe("application/pdf");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/kyc/submissions/sub-1/document",
      expect.objectContaining({
        cache: "no-store",
        headers: expect.objectContaining({
          Accept: "application/octet-stream",
          Authorization: "Bearer admin-jwt",
        }),
      })
    );
  });
});

describe("Donations & Contributions view and logout", () => {
  it("loads /admin/donations and sends refresh_token to /auth/logout on Sign Out", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/auth/login")) {
        return new Response(
          JSON.stringify({
            access_token: "admin-jwt",
            refresh_token: "refresh-token-123",
            expires_in_seconds: 1800,
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "admin-1",
            email: "admin@example.org",
            full_name: "Synthetic Admin",
            roles: ["SUPER_ADMIN"],
          }),
          { status: 200 }
        );
      }
      if (url.includes("/admin/donations")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                id: "don-1",
                donor_user_id: "u-9",
                donor_full_name: "Synthetic Donor",
                donor_email: "donor9@example.org",
                idempotency_key: "idem-001",
                amount_paise: 25000,
                currency: "INR",
                status: "PAID",
                payment_attempt_id: "att-1",
                payment_provider: "MOCK",
                payment_status: "SUCCEEDED",
                verified_payment_id: "ver-1",
                allocations: [
                  { cause_id: "c-1", cause_title: "Vihara Healthcare", amount_paise: 25000 },
                ],
                created_at: "2026-12-10T10:00:00Z",
              },
            ],
            total: 1,
          }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify({ message: "ok" }), { status: 200 });
    });

    render(<App />);
    fireEvent.click(screen.getAllByRole("button", { name: "Admin Log In" })[0]);
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "admin@example.org" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "pass123" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => screen.getByRole("button", { name: "Donations & Contributions" }));
    fireEvent.click(screen.getByRole("button", { name: "Donations & Contributions" }));
    await waitFor(() => screen.getByText(/Vihara Healthcare/i));
    expect(screen.getByText("₹250")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Sign Out" }));
    await waitFor(() =>
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/v1/auth/logout",
        expect.objectContaining({
          method: "POST",
          body: JSON.stringify({ refresh_token: "refresh-token-123" }),
        })
      )
    );
  });
});

describe("Organizations APK directory and review view", () => {
  it("renders APK-registered organizations without admin creation form and previews image documents", async () => {
    const origCreateObjectUrl = URL.createObjectURL;
    const origRevokeObjectUrl = URL.revokeObjectURL;
    const createObjectUrlMock = vi.fn(() => "blob:mock-org-preview");
    const revokeObjectUrlMock = vi.fn();
    Object.defineProperty(URL, "createObjectURL", {
      configurable: true,
      writable: true,
      value: createObjectUrlMock,
    });
    Object.defineProperty(URL, "revokeObjectURL", {
      configurable: true,
      writable: true,
      value: revokeObjectUrlMock,
    });

    try {
      const orgsState = [
      {
        id: "org-1",
        owner_user_id: "apk-user-99",
        organization_name: "Sangha Seva Trust",
        email: "trust@sangha.org",
        phone: "+919800001111",
        concerned_person: "Rahul Kamble",
        address: "101 Dhamma Marg",
        city: "Pune",
        state: "Maharashtra",
        country: "India",
        pan_number: "AABCS1429B",
        status: "ACTIVE",
        created_by_user_id: "apk-user-99",
        created_at: "2026-12-21T10:00:00Z",
        updated_at: "2026-12-21T10:30:00Z",
        documents: [
          {
            id: "doc-cert",
            organization_id: "org-1",
            document_kind: "CERTIFICATE",
            content_type: "application/pdf",
            size_bytes: 20480,
            original_filename: "trust-cert.pdf",
            created_at: "2026-12-21T10:05:00Z",
            updated_at: "2026-12-21T10:05:00Z",
          },
          {
            id: "doc-logo",
            organization_id: "org-1",
            document_kind: "LOGO",
            content_type: "image/png",
            size_bytes: 4096,
            original_filename: "sangha-logo.png",
            created_at: "2026-12-21T10:06:00Z",
            updated_at: "2026-12-21T10:06:00Z",
          },
          {
            id: "doc-pan",
            organization_id: "org-1",
            document_kind: "PAN_CARD",
            content_type: "image/jpeg",
            size_bytes: 8192,
            original_filename: "sangha-pan.jpg",
            created_at: "2026-12-21T10:07:00Z",
            updated_at: "2026-12-21T10:07:00Z",
          },
        ],
      },
    ];

    let searchEmpty = false;

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      const method = init?.method ?? "GET";
      if (url.endsWith("/auth/login")) {
        return new Response(
          JSON.stringify({
            access_token: "admin-jwt",
            refresh_token: "refresh-token-org",
            expires_in_seconds: 1800,
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "admin-1",
            email: "admin@example.org",
            full_name: "Synthetic Admin",
            roles: ["SUPER_ADMIN"],
          }),
          { status: 200 }
        );
      }
      if (url.includes("/admin/organizations/") && url.includes("/documents/") && method === "GET") {
        return new Response(new Blob(["img-bytes"], { type: "image/png" }), { status: 200 });
      }
      if (url.includes("/admin/organizations/org-1") && method === "PATCH") {
        orgsState[0] = { ...orgsState[0], status: "SUSPENDED" };
        return new Response(JSON.stringify(orgsState[0]), { status: 200 });
      }
      if (url.includes("/admin/organizations") && method === "GET") {
        if (searchEmpty) {
          return new Response(JSON.stringify({ items: [], total: 0 }), { status: 200 });
        }
        return new Response(
          JSON.stringify({ items: orgsState, total: orgsState.length }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify({}), { status: 200 });
    });

    const rendered = render(<App />);
    fireEvent.click(screen.getAllByRole("button", { name: "Admin Log In" })[0]);
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "admin@example.org" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "pass123" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => screen.getByRole("button", { name: "Organizations" }));
    fireEvent.click(screen.getByRole("button", { name: "Organizations" }));

    await waitFor(() => screen.getAllByText("Sangha Seva Trust")[0]);
    expect(screen.queryByText("Register New Organization")).toBeNull();
    expect(screen.queryByRole("button", { name: /Registration Form/i })).toBeNull();
    expect(screen.queryByRole("button", { name: "Register Organization" })).toBeNull();

    expect(screen.getByTestId("organizations-total-badge").textContent).toBe("1 Registered");
    expect(screen.getAllByText("AABCS1429B").length).toBe(2);
    expect(screen.getByText("Pune")).toBeTruthy();
    expect(screen.getByText("Maharashtra")).toBeTruthy();
    expect(screen.getAllByText("apk-user-99").length).toBe(2);
    expect(screen.getByText("trust-cert.pdf")).toBeTruthy();
    expect(screen.getByText("sangha-logo.png")).toBeTruthy();
    expect(screen.getByText("sangha-pan.jpg")).toBeTruthy();

    await waitFor(() => {
      expect(screen.getByAltText("Sangha Seva Trust logo")).toBeTruthy();
      expect(screen.getByAltText("Sangha Seva Trust PAN Card Detail preview")).toBeTruthy();
    });
      expect(createObjectUrlMock).toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText("Status"), {
      target: { value: "SUSPENDED" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save Organization Details" }));
    await waitFor(() => screen.getByText(/Updated details for "Sangha Seva Trust"/i));

    searchEmpty = true;
    fireEvent.change(screen.getByLabelText("Search Registered Organizations"), {
      target: { value: "missing" },
    });
    await waitFor(() => screen.getByText("No organizations have registered from the APK yet."));

      rendered.unmount();
      expect(revokeObjectUrlMock).toHaveBeenCalledWith("blob:mock-org-preview");
    } finally {
      Object.defineProperty(URL, "createObjectURL", {
        configurable: true,
        writable: true,
        value: origCreateObjectUrl,
      });
      Object.defineProperty(URL, "revokeObjectURL", {
        configurable: true,
        writable: true,
        value: origRevokeObjectUrl,
      });
    }
  });
});
