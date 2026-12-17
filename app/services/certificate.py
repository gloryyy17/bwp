"""Donation certificate and acknowledgement receipt PDF generation."""

from html import escape
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _format_amount(amount_paise: int, currency: str) -> str:
    major, minor = divmod(amount_paise, 100)
    return f"{currency} {major:,}.{minor:02d}"


def _render_donation_document(
    *,
    document_title: str,
    subtitle: str,
    recipient_line: str,
    detail_values: list[tuple[str, str]],
    disclaimer: str,
) -> bytes:
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=22 * mm,
        leftMargin=22 * mm,
        topMargin=24 * mm,
        bottomMargin=20 * mm,
        title=document_title,
        author="Buddhist Welfare Program",
    )
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="DonationDocumentTitle",
            parent=styles["Title"],
            textColor=colors.HexColor("#174f71"),
            fontSize=22,
            leading=28,
            spaceAfter=12,
        )
    )
    styles.add(
        ParagraphStyle(
            name="DonationDocumentSubtitle",
            parent=styles["BodyText"],
            textColor=colors.HexColor("#4b5563"),
            fontSize=12,
            leading=18,
            alignment=1,
        )
    )
    rows = [
        [
            Paragraph(escape(label), styles["BodyText"]),
            Paragraph(escape(value), styles["BodyText"]),
        ]
        for label, value in detail_values
    ]
    table = Table(rows, colWidths=[60 * mm, 105 * mm], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef4f7")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1f2937")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story = [
        Paragraph(escape(document_title), styles["DonationDocumentTitle"]),
        Paragraph(escape(subtitle), styles["DonationDocumentSubtitle"]),
        Spacer(1, 16 * mm),
        Paragraph(escape(recipient_line), styles["BodyText"]),
        Spacer(1, 6 * mm),
        table,
        Spacer(1, 18 * mm),
        Paragraph(escape(disclaimer), styles["Italic"]),
    ]
    document.build(story)
    return buffer.getvalue()


def create_donation_certificate_pdf(
    *,
    certificate_id: str,
    donor_name: str,
    amount_paise: int,
    currency: str,
    verified_at: str,
    verification_reference: str,
    cause_allocations: list[tuple[str, int]],
) -> bytes:
    """Render a one-page, non-tax donation acknowledgement certificate."""
    details = [
        ("Certificate ID", certificate_id),
        ("Verified donation", _format_amount(amount_paise, currency)),
        ("Verified on", verified_at),
        ("Payment reference", verification_reference),
    ]
    details.extend(
        (f"Allocated to: {cause_name}", _format_amount(cause_amount, currency))
        for cause_name, cause_amount in cause_allocations
    )
    return _render_donation_document(
        document_title="Donation Acknowledgement Certificate",
        subtitle="Buddhist Welfare Program acknowledges this verified contribution.",
        recipient_line=f"This certificate is issued to {donor_name}.",
        detail_values=details,
        disclaimer=(
            "This document acknowledges a verified donation. It is not a tax-exemption receipt "
            "or a representation that the contribution is tax deductible."
        ),
    )


def create_donation_receipt_pdf(
    *,
    receipt_number: str,
    donor_name: str,
    amount_paise: int,
    currency: str,
    received_at: str,
    payment_method: str,
    payment_reference: str,
    cause_allocations: list[tuple[str, int]],
) -> bytes:
    """Render a standard donation receipt that makes no tax-exemption claims."""
    details = [
        ("Receipt number", receipt_number),
        ("Donation amount", _format_amount(amount_paise, currency)),
        ("Received on", received_at),
        ("Payment method", payment_method),
        ("Payment reference", payment_reference),
    ]
    details.extend(
        (f"Allocated to: {cause_name}", _format_amount(cause_amount, currency))
        for cause_name, cause_amount in cause_allocations
    )
    return _render_donation_document(
        document_title="Donation Receipt",
        subtitle="Buddhist Welfare Program confirms receipt of this verified donation.",
        recipient_line=f"Donor: {donor_name}",
        detail_values=details,
        disclaimer=(
            "This is a standard donation acknowledgement receipt, not a tax-exemption receipt."
        ),
    )
