import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { LoginMfaPage } from "./components/LoginMfaPage";
import { getPermittedSections } from "./components/Sidebar";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("Login heading", () => {
  it("shows Super Admin Login", () => {
    render(<LoginMfaPage onAuthenticated={vi.fn()} allowPreview={false} />);
    expect(screen.getByRole("heading", { name: "Super Admin Login" })).toBeTruthy();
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

  it("grants SUPER_ADMIN all 7 sections", () => {
    const sections = getPermittedSections(["SUPER_ADMIN"]).map((s) => s.id);
    expect(sections).toEqual([
      "overview",
      "kyc",
      "causes",
      "users",
      "referrals",
      "ledger",
      "audit",
    ]);
  });
});

describe("Login + MFA + KYC Review flow", () => {
  it("authenticates via login + MFA and renders role-filtered sidebar and KYC review", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/auth/admin/login")) {
        return new Response(
          JSON.stringify({ challenge_id: "ch-1", mfa_required: true }),
          { status: 200 }
        );
      }
      if (url.endsWith("/auth/mfa/verify")) {
        return new Response(
          JSON.stringify({
            accessToken: "jwt-token",
            userId: "u-1",
            email: "reviewer@example.org",
            fullName: "Synthetic Reviewer",
            roles: ["KYC_REVIEWER"],
          }),
          { status: 200 }
        );
      }
      if (url.includes("/admin/kyc/queue")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                submission_id: "sub-1",
                user_id: "u-2",
                user_full_name: "Synthetic Donor",
                user_email: "donor@example.org",
                document_type: "PAN",
                status: "SUBMITTED",
                submitted_at: "2026-12-10T10:00:00Z",
              },
            ],
            total: 1,
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/kyc/fields")) {
        return new Response(JSON.stringify({ fields: [] }), { status: 200 });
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
            document_presigned_url: "https://private-kyc.bwp.local/kyc/pan.pdf?expires=300",
            presigned_url_expires_in_seconds: 300,
            status: "SUBMITTED",
            submitted_data: { pan_number: "ABCDE1234F" },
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
    expect(screen.getByText(/About Buddhist Welfare Program/i)).toBeTruthy();
    fireEvent.click(screen.getAllByRole("button", { name: "Admin Log In" })[0]);

    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "reviewer@example.org" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "pass123" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Continue to MFA" }));

    await waitFor(() => screen.getByLabelText("MFA Verification Code"));
    fireEvent.change(screen.getByLabelText("MFA Verification Code"), {
      target: { value: "123456" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Verify MFA" }));

    await waitFor(() => screen.getByRole("button", { name: "KYC Review" }));
    expect(screen.queryByRole("button", { name: "Users" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Causes & Content" })).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "KYC Review" }));
    await waitFor(() => screen.getByRole("button", { name: "Review" }));
    fireEvent.click(screen.getByRole("button", { name: "Review" }));

    await waitFor(() => screen.getByText(/Open 5-min Presigned Document/i));
    expect(fetchMock).toHaveBeenCalled();
  });
});

describe("Admin M7 Part 2 pages", () => {
  it("renders Overview, Users, Referrals, Read-Only Ledger, and Audit Log for ADMIN", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/auth/admin/login")) {
        return new Response(
          JSON.stringify({ challenge_id: "ch-2", mfa_required: true }),
          { status: 200 }
        );
      }
      if (url.endsWith("/auth/mfa/verify")) {
        return new Response(
          JSON.stringify({
            accessToken: "admin-jwt",
            userId: "admin-1",
            email: "admin@example.org",
            fullName: "Synthetic Admin",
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
            total_audit_events: 8,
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
      if (url.includes("/admin/ledger")) {
        return new Response(
          JSON.stringify({
            items: [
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
            ],
            total: 1,
          }),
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
    expect(screen.getByText(/About Buddhist Welfare Program/i)).toBeTruthy();
    fireEvent.click(screen.getAllByRole("button", { name: "Admin Log In" })[0]);

    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "admin@example.org" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "pass123" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Continue to MFA" }));

    await waitFor(() => screen.getByLabelText("MFA Verification Code"));
    fireEvent.change(screen.getByLabelText("MFA Verification Code"), {
      target: { value: "123456" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Verify MFA" }));

    await waitFor(() => screen.getByText(/₹1,500/i));

    fireEvent.click(screen.getByRole("button", { name: "Users" }));
    await waitFor(() => screen.getByText("donor9@example.org"));

    fireEvent.click(screen.getByRole("button", { name: "Referrals" }));
    await waitFor(() => screen.getByText("SYNTH100"));

    fireEvent.click(screen.getByRole("button", { name: "Ledger (Read-Only)" }));
    await waitFor(() => screen.getByText("LEDGER-SYNTH-1"));

    fireEvent.click(screen.getByRole("button", { name: "Audit Log" }));
    await waitFor(() => screen.getByText("KYC_APPROVE"));
  });
});

describe("Preview Mode DEV guard", () => {
  it("renders Preview Mode with Super Admin / KYC Reviewer / Content Admin / Finance Admin in DEV", () => {
    render(<App />);
    fireEvent.click(screen.getAllByRole("button", { name: "Admin Log In" })[0]);
    expect(screen.getByRole("button", { name: "Enter Preview Mode" })).toBeTruthy();
    const options = Array.from(
      screen.getByLabelText("Preview Role").querySelectorAll("option")
    ).map((o) => o.textContent);
    expect(options).toEqual([
      "Super Admin",
      "KYC Reviewer",
      "Content Admin",
      "Finance Admin",
    ]);
  });

  it("omits Preview Mode when allowPreview is false (production guard)", () => {
    render(<LoginMfaPage onAuthenticated={vi.fn()} allowPreview={false} />);
    expect(screen.queryByRole("button", { name: "Enter Preview Mode" })).toBeNull();
    expect(screen.queryByLabelText("Preview Role")).toBeNull();
  });
});
