import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { PublicWebsite } from "./PublicWebsite";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  window.history.pushState({}, "", "/");
});

describe("BWP Public Website", () => {
  it("renders all key homepage sections and micro-giving calculator", async () => {
    vi.spyOn(window, "scrollTo").mockImplementation(() => {});
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify([]), { status: 200 })
    );

    render(<PublicWebsite />);

    expect(screen.queryByRole("button", { name: "Admin Log In" })).toBeNull();
    expect(screen.getByText("Together, We Build a Better Tomorrow.")).toBeTruthy();
    expect(screen.getByText("Building Stronger Communities Through Collective Action.")).toBeTruthy();
    expect(screen.getByText("Creating Change Across Multiple Areas.")).toBeTruthy();
    expect(screen.getAllByText("Education & Schools").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Monasteries & Vihar Support").length).toBeGreaterThan(0);
    expect(screen.getByText("Small Contributions. Collective Change.")).toBeTruthy();
    expect(screen.getByText("₹30")).toBeTruthy();
    expect(screen.getByText("₹365")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "₹5 / day" }));
    expect(screen.getByText("₹150")).toBeTruthy();
    expect(screen.getByText("₹1,825")).toBeTruthy();
  });

  it("navigates across inner pages and displays live transparency data", async () => {
    vi.spyOn(window, "scrollTo").mockImplementation(() => {});
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/causes")) {
        return new Response(
          JSON.stringify([
            {
              id: "c-1",
              organization_user_id: "org-1",
              title: "Community Education & Nalanda Scholarship",
              description: "Books and tuition kits",
              category: "EDUCATION",
              image_url: null,
              goal_paise: 100000,
              min_allocation_paise: 5000,
              category_label: "Education",
              locale: "en",
              status: "ACTIVE",
              total_collected_paise: 50000,
              total_utilized_paise: 25000,
              available_balance_paise: 25000,
              translations: [],
              approved_impact_examples: [],
              verified_utilization_reports: [],
              created_at: "2026-12-10T10:00:00Z",
              updated_at: "2026-12-10T10:00:00Z",
            },
          ]),
          { status: 200 }
        );
      }
      if (url.includes("/transparency/summary")) {
        return new Response(
          JSON.stringify({
            total_collected_paise: 50000,
            total_utilized_paise: 25000,
            total_remaining_paise: 25000,
            cause_breakdowns: [
              {
                cause_id: "c-1",
                title: "Community Education & Nalanda Scholarship",
                category: "EDUCATION",
                image_url: null,
                goal_paise: 100000,
                min_allocation_paise: 5000,
                collected_paise: 50000,
                utilized_paise: 25000,
                remaining_paise: 25000,
              },
            ],
            recent_verified_reports: [],
          }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify({}), { status: 200 });
    });

    render(<PublicWebsite onAdminLoginClick={vi.fn()} />);

    await waitFor(() =>
      expect(screen.getAllByText("Community Education & Nalanda Scholarship").length).toBeGreaterThan(0)
    );

    fireEvent.click(screen.getAllByRole("link", { name: "About Us" })[0]);
    expect(screen.getByText("Compassion, Community, and Long-Term Welfare.")).toBeTruthy();

    fireEvent.click(screen.getAllByRole("link", { name: "Fund Transparency" })[0]);
    expect(screen.getByText("Open Financial Records & Utilization.")).toBeTruthy();

    fireEvent.click(screen.getAllByRole("link", { name: "Gallery" })[0]);
    expect(screen.getByRole("button", { name: "Monasteries & Vihars" })).toBeTruthy();

    fireEvent.click(screen.getAllByRole("link", { name: "DONATE NOW" })[0]);
    expect(screen.getByText("Transparent, Verified Community Giving.")).toBeTruthy();
  });
});
