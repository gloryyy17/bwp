import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { KycReviewPage } from "./components/KycReviewPage";
import type { AuthSession } from "./types";

const SESSION: AuthSession = {
  accessToken: "admin-jwt",
  refreshToken: "refresh-jwt",
  userId: "admin-1",
  email: "admin@example.org",
  fullName: "Synthetic Super Admin",
  roles: ["SUPER_ADMIN"],
};

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("KycReviewPage inline document preview and decisions", () => {
  it("renders inline PDF, JPEG, and PNG previews, revokes object URLs, retries errors, and saves decisions", async () => {
    const originalCreateObjectURL = URL.createObjectURL;
    const originalRevokeObjectURL = URL.revokeObjectURL;
    let urlSeq = 0;
    const createObjectUrlSpy = vi.fn(() => `blob:kyc-preview-${++urlSeq}`);
    const revokeObjectUrlSpy = vi.fn();
    Object.defineProperty(URL, "createObjectURL", { value: createObjectUrlSpy, configurable: true });
    Object.defineProperty(URL, "revokeObjectURL", { value: revokeObjectUrlSpy, configurable: true });

    let docAttempt = 0;
    const pdfBytes = new Uint8Array([0x25, 0x50, 0x44, 0x46, 0x2d, 0x31, 0x2e, 0x37]);
    const recordedDecisions: Array<{ submissionId: string; body: Record<string, unknown> }> = [];

    try {
      vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
        const url = String(input);
        const method = init?.method ?? "GET";

        if (url.includes("/kyc/queue")) {
          return new Response(
            JSON.stringify([
              {
                submission_id: "sub-pdf",
                user_id: "u-1",
                user_full_name: "PDF Applicant",
                user_email: "pdf@example.org",
                document_type: "PAN",
                status: "SUBMITTED",
                submitted_at: "2026-12-22T10:00:00Z",
              },
              {
                submission_id: "sub-jpeg",
                user_id: "u-2",
                user_full_name: "JPEG Applicant",
                user_email: "jpeg@example.org",
                document_type: "AADHAAR_MASKED",
                status: "SUBMITTED",
                submitted_at: "2026-12-22T11:00:00Z",
              },
              {
                submission_id: "sub-png",
                user_id: "u-3",
                user_full_name: "PNG Applicant",
                user_email: "png@example.org",
                document_type: "VOTER_ID",
                status: "SUBMITTED",
                submitted_at: "2026-12-22T12:00:00Z",
              },
            ]),
            { status: 200 }
          );
        }

        const reviewMatch = url.match(/\/kyc\/submissions\/([^/]+)\/review$/);
        if (reviewMatch && method === "POST") {
          const body = JSON.parse(String(init?.body ?? "{}")) as Record<string, unknown>;
          recordedDecisions.push({ submissionId: reviewMatch[1], body });
          return new Response(JSON.stringify({ submission: { status: body.action } }), {
            status: 200,
          });
        }

        if (url.endsWith("/kyc/submissions/sub-pdf/document")) {
          docAttempt += 1;
          if (docAttempt === 1) {
            return new Response(
              JSON.stringify({
                error: { message: "No securely stored document exists for this submission." },
              }),
              { status: 404, headers: { "Content-Type": "application/json" } }
            );
          }
          return new Response(new Blob([pdfBytes], { type: "application/pdf" }), {
            status: 200,
            headers: { "Content-Type": "application/pdf" },
          });
        }

        if (url.endsWith("/kyc/submissions/sub-jpeg/document")) {
          return new Response(
            new Blob([new Uint8Array([0xff, 0xd8, 0xff, 0xe0, 0x00])], { type: "image/jpeg" }),
            {
              status: 200,
              headers: { "Content-Type": "image/jpeg" },
            }
          );
        }

        if (url.endsWith("/kyc/submissions/sub-png/document")) {
          return new Response(
            new Blob([new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])], {
              type: "image/png",
            }),
            {
              status: 200,
              headers: { "Content-Type": "image/png" },
            }
          );
        }

        const detailMatch = url.match(/\/kyc\/submissions\/([^/]+)$/);
        if (detailMatch) {
          const id = detailMatch[1];
          return new Response(
            JSON.stringify({
              submission_id: id,
              user_id: `u-${id}`,
              user_full_name: `User ${id}`,
              user_email: `${id}@example.org`,
              user_kyc_status: "SUBMITTED",
              document_type: "PAN",
              document_reference: "doc-uuid",
              status: "SUBMITTED",
              submitted_at: "2026-12-22T10:00:00Z",
              reviewed_at: null,
              review_history: [],
            }),
            { status: 200 }
          );
        }

        return new Response(JSON.stringify({}), { status: 200 });
      });

      render(<KycReviewPage session={SESSION} />);
      const reviewButtons = await waitFor(() => screen.getAllByRole("button", { name: "Review" }));
      expect(reviewButtons.length).toBe(3);

      // 1. Open PDF submission; first document attempt fails -> error + Retry shown, status unchanged
      fireEvent.click(reviewButtons[0]);
      await waitFor(() => screen.getByRole("button", { name: "Load protected document" }));
      fireEvent.click(screen.getByRole("button", { name: "Load protected document" }));

      await waitFor(() =>
        screen.getByText(/No securely stored document exists for this submission\./i)
      );
      expect(screen.getAllByText("SUBMITTED").length).toBe(4);

      // Retry succeeds -> inline PDF <iframe> preview rendered, status stays SUBMITTED
      fireEvent.click(screen.getByRole("button", { name: "Retry" }));
      const pdfFrame = await waitFor(() => screen.getByTitle("KYC PDF Preview"));
      expect(pdfFrame.getAttribute("src")).toBe("blob:kyc-preview-1");
      expect(screen.getAllByText("SUBMITTED").length).toBe(4);

      // Hide preview revokes blob:kyc-preview-1
      fireEvent.click(screen.getByRole("button", { name: "Hide preview" }));
      await waitFor(() => expect(revokeObjectUrlSpy).toHaveBeenCalledWith("blob:kyc-preview-1"));

      // Reject without remarks blocked client-side; Request Correction with remarks succeeds
      fireEvent.click(screen.getByRole("button", { name: "Request Correction" }));
      await waitFor(() =>
        screen.getByText(/Remarks are mandatory when rejecting or requesting correction/i)
      );
      fireEvent.change(screen.getByLabelText(/Reviewer Remarks/i), {
        target: { value: "Re-upload clearer scan" },
      });
      fireEvent.click(screen.getByRole("button", { name: "Request Correction" }));
      await waitFor(() =>
        expect(recordedDecisions).toEqual([
          {
            submissionId: "sub-pdf",
            body: { action: "REQUEST_CORRECTION", remarks: "Re-upload clearer scan" },
          },
        ])
      );

      // 2. Open JPEG submission -> inline <img> preview rendered, switch submission revokes URL
      fireEvent.click(screen.getAllByRole("button", { name: "Review" })[1]);
      await waitFor(() => screen.getByRole("button", { name: "Load protected document" }));
      fireEvent.click(screen.getByRole("button", { name: "Load protected document" }));
      const jpegImg = await waitFor(() => screen.getByAltText(/KYC PAN preview/i));
      expect(jpegImg.getAttribute("src")).toBe("blob:kyc-preview-2");

      // Approve JPEG submission with remarks
      fireEvent.change(screen.getByLabelText(/Reviewer Remarks/i), {
        target: { value: "Verified JPEG ID" },
      });
      fireEvent.click(screen.getByRole("button", { name: "Approve KYC" }));
      await waitFor(() => expect(revokeObjectUrlSpy).toHaveBeenCalledWith("blob:kyc-preview-2"));

      // 3. Open PNG submission -> inline <img> preview rendered, Reject with remarks
      fireEvent.click(screen.getAllByRole("button", { name: "Review" })[2]);
      await waitFor(() => screen.getByRole("button", { name: "Load protected document" }));
      fireEvent.click(screen.getByRole("button", { name: "Load protected document" }));
      const pngImg = await waitFor(() => screen.getByAltText(/KYC PAN preview/i));
      expect(pngImg.getAttribute("src")).toBe("blob:kyc-preview-3");

      fireEvent.change(screen.getByLabelText(/Reviewer Remarks/i), {
        target: { value: "Blurry PNG upload" },
      });
      fireEvent.click(screen.getByRole("button", { name: "Reject KYC" }));
      await waitFor(() => expect(revokeObjectUrlSpy).toHaveBeenCalledWith("blob:kyc-preview-3"));

      expect(recordedDecisions).toEqual([
        {
          submissionId: "sub-pdf",
          body: { action: "REQUEST_CORRECTION", remarks: "Re-upload clearer scan" },
        },
        {
          submissionId: "sub-jpeg",
          body: { action: "APPROVE", remarks: "Verified JPEG ID" },
        },
        {
          submissionId: "sub-png",
          body: { action: "REJECT", remarks: "Blurry PNG upload" },
        },
      ]);
    } finally {
      Object.defineProperty(URL, "createObjectURL", {
        value: originalCreateObjectURL,
        configurable: true,
      });
      Object.defineProperty(URL, "revokeObjectURL", {
        value: originalRevokeObjectURL,
        configurable: true,
      });
    }
  });
});
