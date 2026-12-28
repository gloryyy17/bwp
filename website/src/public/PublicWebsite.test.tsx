import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { PublicWebsite } from "./PublicWebsite";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  window.history.pushState({}, "", "/");
});

describe("BWP Public Website (Figma Design)", () => {
  it("renders all Figma homepage sections and interactive micro-giving tabs", async () => {
    vi.spyOn(window, "scrollTo").mockImplementation(() => {});
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify([]), { status: 200 })
    );

    render(<PublicWebsite />);

    const adminLink = screen.getByRole("link", { name: "Admin Login" });
    expect(adminLink.getAttribute("href")).toBe("https://bwp-admin-web.onrender.com/");
    expect(screen.getByText("Together, We Can Build a Better Tomorrow.")).toBeTruthy();
    expect(screen.getByText("Creating Change Through Collective Action.")).toBeTruthy();
    expect(screen.getByText("Our Six Development Sectors")).toBeTruthy();
    expect(screen.getAllByText("Education & Schools").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Art, Culture & Monasteries").length).toBeGreaterThan(0);
    expect(screen.getByText("₹360")).toBeTruthy();
    expect(screen.getByText("₹720")).toBeTruthy();
    expect(screen.getByText("₹1,080")).toBeTruthy();

    fireEvent.click(screen.getByRole("tab", { name: "Monthly" }));
    expect(screen.getByText("₹30")).toBeTruthy();
    expect(screen.getByText("₹60")).toBeTruthy();
    expect(screen.getByText("₹90")).toBeTruthy();

    expect(screen.getByText("Featured Social Projects")).toBeTruthy();
    expect(screen.getByText("Stories from Donors & Partners")).toBeTruthy();
    expect(screen.getByText("Be the Reason Someone's Tomorrow Is Better.")).toBeTruthy();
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

    render(<PublicWebsite />);

    await waitFor(() =>
      expect(screen.getAllByText("Community Education & Nalanda Scholarship").length).toBeGreaterThan(0)
    );

    fireEvent.click(screen.getAllByRole("link", { name: "About Us" })[0]);
    expect(screen.getByText("Compassion, Community, and Long-Term Welfare.")).toBeTruthy();

    fireEvent.click(screen.getAllByRole("link", { name: "Fund Transparency" })[0]);
    expect(screen.getByText("Open Financial Records & Utilization.")).toBeTruthy();

    fireEvent.click(screen.getAllByRole("link", { name: "Gallery" })[0]);
    expect(screen.getByRole("button", { name: "Monasteries & Vihars" })).toBeTruthy();

    fireEvent.click(screen.getAllByRole("link", { name: "Donate Now" })[0]);
    expect(screen.getByText("Transparent, Verified Community Giving.")).toBeTruthy();
  });
});
