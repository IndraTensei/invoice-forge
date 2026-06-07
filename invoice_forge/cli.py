#!/usr/bin/env python3
"""
invoice-forge — Generate beautiful PDF invoices from JSON/YAML data.

A universal CLI tool for freelancers, small businesses, and anyone who needs
to create professional invoices quickly from the command line.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ── Default template settings ──────────────────────────────────────────────

DEFAULT_CURRENCY = "USD"
DEFAULT_TAX_RATE = Decimal("0.0")
DEFAULT_DUE_DAYS = 30
DEFAULT_LANGUAGE = "en"

# Color themes
THEMES = {
    "classic": {
        "primary": colors.HexColor("#2C3E50"),
        "accent": colors.HexColor("#3498DB"),
        "light_bg": colors.HexColor("#ECF0F1"),
        "text": colors.HexColor("#2C3E50"),
        "text_light": colors.HexColor("#7F8C8D"),
        "white": colors.white,
        "line": colors.HexColor("#BDC3C7"),
    },
    "modern": {
        "primary": colors.HexColor("#1A1A2E"),
        "accent": colors.HexColor("#E94560"),
        "light_bg": colors.HexColor("#F5F5F5"),
        "text": colors.HexColor("#1A1A2E"),
        "text_light": colors.HexColor("#666666"),
        "white": colors.white,
        "line": colors.HexColor("#DDDDDD"),
    },
    "minimal": {
        "primary": colors.HexColor("#333333"),
        "accent": colors.HexColor("#333333"),
        "light_bg": colors.HexColor("#FAFAFA"),
        "text": colors.HexColor("#333333"),
        "text_light": colors.HexColor("#888888"),
        "white": colors.white,
        "line": colors.HexColor("#EEEEEE"),
    },
    "corporate": {
        "primary": colors.HexColor("#0D47A1"),
        "accent": colors.HexColor("#1565C0"),
        "light_bg": colors.HexColor("#E3F2FD"),
        "text": colors.HexColor("#212121"),
        "text_light": colors.HexColor("#616161"),
        "white": colors.white,
        "line": colors.HexColor("#BBDEFB"),
    },
}

# Currency symbols
CURRENCY_SYMBOLS = {
    "USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥",
    "INR": "₹", "CAD": "C$", "AUD": "A$", "CHF": "CHF ",
    "CNY": "¥", "KRW": "₩", "BRL": "R$", "SGD": "S$",
    "HKD": "HK$", "NOK": "kr", "SEK": "kr", "DKK": "kr",
    "NZD": "NZ$", "ZAR": "R", "MXN": "MX$", "PLN": "zł",
    "THB": "฿", "IDR": "Rp", "MYR": "RM", "PHP": "₱",
    "CZK": "Kč", "ILS": "₪", "AED": "د.إ", "SAR": "﷼",
}


def fmt_currency(amount, currency="USD"):
    """Format an amount with the appropriate currency symbol."""
    symbol = CURRENCY_SYMBOLS.get(currency, currency + " ")
    amt = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if currency in ("JPY", "KRW"):
        amt = int(amt)
        return f"{symbol}{amt:,}"
    return f"{symbol}{amt:,.2f}"


def load_data(path):
    """Load invoice data from JSON or YAML file."""
    with open(path, "r") as f:
        raw = f.read()
    if path.endswith((".yaml", ".yml")):
        if not HAS_YAML:
            print("Error: PyYAML is required for YAML files. Install with: pip install pyyaml")
            sys.exit(1)
        return yaml.safe_load(raw)
    return json.loads(raw)


def validate_data(data):
    """Validate and set defaults for invoice data."""
    required = ["seller", "client", "items"]
    for field in required:
        if field not in data:
            print(f"Error: Missing required field '{field}' in invoice data.")
            sys.exit(1)

    if not data["items"]:
        print("Error: Invoice must have at least one item.")
        sys.exit(1)

    # Set defaults
    data.setdefault("invoice_number", f"INV-{datetime.now().strftime('%Y%m%d')}-001")
    data.setdefault("date", datetime.now().strftime("%Y-%m-%d"))
    data.setdefault("due_date", (datetime.now() + timedelta(days=DEFAULT_DUE_DAYS)).strftime("%Y-%m-%d"))
    data.setdefault("currency", DEFAULT_CURRENCY)
    data.setdefault("tax_rate", float(DEFAULT_TAX_RATE))
    data.setdefault("tax_name", "Tax")
    data.setdefault("notes", "")
    data.setdefault("payment_terms", f"Due within {DEFAULT_DUE_DAYS} days")
    data.setdefault("theme", "classic")
    data.setdefault("page_size", "A4")
    data.setdefault("language", DEFAULT_LANGUAGE)

    # Validate items
    for i, item in enumerate(data["items"]):
        if "description" not in item:
            print(f"Error: Item {i+1} is missing 'description'.")
            sys.exit(1)
        item.setdefault("quantity", 1)
        item.setdefault("unit_price", 0.0)
        item.setdefault("discount", 0.0)

    return data


def build_invoice(data, output_path):
    """Build the PDF invoice from validated data."""
    theme_name = data.get("theme", "classic")
    theme = THEMES.get(theme_name, THEMES["classic"])
    currency = data.get("currency", "USD")
    page_size = A4 if data.get("page_size", "A4") == "A4" else LETTER

    doc = SimpleDocTemplate(
        output_path,
        pagesize=page_size,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = {
        "title": ParagraphStyle(
            "InvoiceTitle", fontSize=28, leading=34,
            textColor=theme["primary"], fontName="Helvetica-Bold",
            spaceAfter=2 * mm,
        ),
        "subtitle": ParagraphStyle(
            "InvoiceSubtitle", fontSize=10, leading=13,
            textColor=theme["text_light"], fontName="Helvetica",
        ),
        "section_header": ParagraphStyle(
            "SectionHeader", fontSize=11, leading=14,
            textColor=theme["accent"], fontName="Helvetica-Bold",
            spaceBefore=6 * mm, spaceAfter=3 * mm,
        ),
        "body": ParagraphStyle(
            "Body", fontSize=10, leading=13,
            textColor=theme["text"], fontName="Helvetica",
        ),
        "body_bold": ParagraphStyle(
            "BodyBold", fontSize=10, leading=13,
            textColor=theme["text"], fontName="Helvetica-Bold",
        ),
        "right": ParagraphStyle(
            "Right", fontSize=10, leading=13,
            textColor=theme["text"], fontName="Helvetica",
            alignment=TA_RIGHT,
        ),
        "right_bold": ParagraphStyle(
            "RightBold", fontSize=10, leading=13,
            textColor=theme["primary"], fontName="Helvetica-Bold",
            alignment=TA_RIGHT,
        ),
        "notes": ParagraphStyle(
            "Notes", fontSize=9, leading=12,
            textColor=theme["text_light"], fontName="Helvetica",
            spaceBefore=2 * mm,
        ),
        "total_label": ParagraphStyle(
            "TotalLabel", fontSize=12, leading=16,
            textColor=theme["white"], fontName="Helvetica-Bold",
            alignment=TA_RIGHT,
        ),
        "total_value": ParagraphStyle(
            "TotalValue", fontSize=14, leading=18,
            textColor=theme["white"], fontName="Helvetica-Bold",
            alignment=TA_RIGHT,
        ),
    }

    elements = []

    # ── Header: Title + Invoice Info ───────────────────────────────────────

    seller = data["seller"]
    client = data["client"]

    # Title row
    header_data = [
        [Paragraph("INVOICE", styles["title"])],
        [Paragraph(f"#{data['invoice_number']}", styles["subtitle"])],
    ]
    header_table = Table(header_data, colWidths=[doc.width * 0.6, doc.width * 0.4])
    header_table.setStyle(TableStyle([
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 4 * mm))

    # Date info row
    date_info = [
        [
            Paragraph(f"<b>Date:</b> {data['date']}", styles["body"]),
            Paragraph(f"<b>Due Date:</b> {data['due_date']}", styles["right"]),
        ]
    ]
    date_table = Table(date_info, colWidths=[doc.width * 0.5, doc.width * 0.5])
    date_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    elements.append(date_table)
    elements.append(Spacer(1, 6 * mm))
    elements.append(HRFlowable(width="100%", thickness=1, color=theme["accent"], spaceAfter=6 * mm))

    # ── Seller / Client Info ───────────────────────────────────────────────

    seller_lines = [f"<b>{seller.get('name', '')}</b>"]
    for key in ["email", "phone", "address", "tax_id", "website"]:
        if seller.get(key):
            seller_lines.append(seller[key])

    client_lines = ["<b>Bill To:</b>", f"<b>{client.get('name', '')}</b>"]
    for key in ["email", "phone", "address", "tax_id", "company"]:
        if client.get(key):
            client_lines.append(client[key])

    party_data = [
        [
            Paragraph("<br/>".join(seller_lines), styles["body"]),
            Paragraph("<br/>".join(client_lines), styles["right"]),
        ]
    ]
    party_table = Table(party_data, colWidths=[doc.width * 0.5, doc.width * 0.5])
    party_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, -1), theme["light_bg"]),
        ("BOX", (0, 0), (-1, -1), 0, theme["light_bg"]),
        ("LEFTPADDING", (0, 0), (-1, -1), 8 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 5 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5 * mm),
    ]))
    elements.append(party_table)
    elements.append(Spacer(1, 8 * mm))

    # ── Line Items Table ───────────────────────────────────────────────────

    table_header = [
        Paragraph("<b>#</b>", styles["body_bold"]),
        Paragraph("<b>Description</b>", styles["body_bold"]),
        Paragraph("<b>Qty</b>", styles["right_bold"]),
        Paragraph("<b>Unit Price</b>", styles["right_bold"]),
        Paragraph("<b>Amount</b>", styles["right_bold"]),
    ]
    table_data = [table_header]

    subtotal = Decimal("0")
    for idx, item in enumerate(data["items"], 1):
        qty = Decimal(str(item.get("quantity", 1)))
        price = Decimal(str(item.get("unit_price", 0)))
        discount = Decimal(str(item.get("discount", 0)))
        line_total = (qty * price) - discount
        subtotal += line_total

        table_data.append([
            Paragraph(str(idx), styles["body"]),
            Paragraph(item["description"], styles["body"]),
            Paragraph(str(qty), styles["right"]),
            Paragraph(fmt_currency(float(price), currency), styles["right"]),
            Paragraph(fmt_currency(float(line_total), currency), styles["right"]),
        ])

    items_table = Table(
        table_data,
        colWidths=[10 * mm, doc.width - 90 * mm, 20 * mm, 30 * mm, 30 * mm],
        repeatRows=1,
    )

    table_style = TableStyle([
        # Header
        ("BACKGROUND", (0, 0), (-1, 0), theme["primary"]),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        ("TOPPADDING", (0, 0), (-1, 0), 4 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 4 * mm),
        ("LEFTPADDING", (0, 0), (-1, 0), 3 * mm),
        ("RIGHTPADDING", (0, 0), (-1, 0), 3 * mm),
        # Body
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 10),
        ("TEXTCOLOR", (0, 1), (-1, -1), theme["text"]),
        ("TOPPADDING", (0, 1), (-1, -1), 3 * mm),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 3 * mm),
        ("LEFTPADDING", (0, 1), (-1, -1), 3 * mm),
        ("RIGHTPADDING", (0, 1), (-1, -1), 3 * mm),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        # Grid
        ("LINEBELOW", (0, 0), (-1, 0), 0, theme["primary"]),
        ("LINEBELOW", (0, 1), (-1, -1), 0.5, theme["line"]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ])

    # Alternate row colors
    for row_idx in range(1, len(table_data)):
        if row_idx % 2 == 0:
            table_style.add("BACKGROUND", (0, row_idx), (-1, row_idx), theme["light_bg"])

    items_table.setStyle(table_style)
    elements.append(items_table)
    elements.append(Spacer(1, 6 * mm))

    # ── Totals ─────────────────────────────────────────────────────────────

    tax_rate = Decimal(str(data.get("tax_rate", 0)))
    tax_amount = (subtotal * tax_rate / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total = subtotal + tax_amount

    totals_data = [
        ["", Paragraph("Subtotal:", styles["right_bold"]), Paragraph(fmt_currency(float(subtotal), currency), styles["right"])],
    ]
    if tax_rate > 0:
        totals_data.append([
            "",
            Paragraph(f"{data.get('tax_name', 'Tax')} ({tax_rate}%):", styles["right_bold"]),
            Paragraph(fmt_currency(float(tax_amount), currency), styles["right"]),
        ])
    totals_data.append([
        "",
        Paragraph("TOTAL:", styles["total_label"]),
        Paragraph(fmt_currency(float(total), currency), styles["total_value"]),
    ])

    totals_table = Table(
        totals_data,
        colWidths=[doc.width - 80 * mm, 45 * mm, 35 * mm],
    )
    totals_table.setStyle(TableStyle([
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -2), 2 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -2), 2 * mm),
        ("TOPPADDING", (0, -1), (-1, -1), 4 * mm),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 4 * mm),
        ("BACKGROUND", (0, -1), (-1, -1), theme["primary"]),
        ("LEFTPADDING", (0, -1), (-1, -1), 3 * mm),
        ("RIGHTPADDING", (0, -1), (-1, -1), 3 * mm),
        ("LINEABOVE", (1, -1), (-1, -1), 2, theme["accent"]),
    ]))
    elements.append(totals_table)

    # ── Notes & Payment Terms ──────────────────────────────────────────────

    if data.get("notes") or data.get("payment_terms"):
        elements.append(Spacer(1, 8 * mm))
        elements.append(HRFlowable(width="100%", thickness=0.5, color=theme["line"], spaceAfter=4 * mm))
        if data.get("payment_terms"):
            elements.append(Paragraph(f"<b>Payment Terms:</b> {data['payment_terms']}", styles["notes"]))
        if data.get("notes"):
            elements.append(Paragraph(f"<b>Notes:</b> {data['notes']}", styles["notes"]))

    # ── Footer ─────────────────────────────────────────────────────────────

    elements.append(Spacer(1, 10 * mm))
    elements.append(HRFlowable(width="100%", thickness=0.5, color=theme["line"], spaceAfter=3 * mm))
    footer_text = f"Generated with invoice-forge • {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    elements.append(Paragraph(footer_text, ParagraphStyle(
        "Footer", fontSize=8, leading=10,
        textColor=theme["text_light"], fontName="Helvetica",
        alignment=TA_CENTER,
    )))

    # ── Build PDF ──────────────────────────────────────────────────────────

    doc.build(elements)
    return output_path


def create_sample(output_path):
    """Create a sample invoice data file."""
    sample = {
        "invoice_number": "INV-2025-001",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "due_date": (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d"),
        "currency": "USD",
        "tax_rate": 8.5,
        "tax_name": "Sales Tax",
        "theme": "classic",
        "page_size": "A4",
        "payment_terms": "Due within 30 days",
        "notes": "Thank you for your business! Please include the invoice number with your payment.",
        "seller": {
            "name": "Acme Creative Studio",
            "email": "hello@acmecreative.com",
            "phone": "+1 (555) 123-4567",
            "address": "123 Innovation Drive, Suite 400\nSan Francisco, CA 94107",
            "tax_id": "TAX-987654321",
            "website": "https://acmecreative.com",
        },
        "client": {
            "name": "TechStart Inc.",
            "company": "TechStart Inc.",
            "email": "billing@techstart.io",
            "phone": "+1 (555) 987-6543",
            "address": "456 Enterprise Blvd\nNew York, NY 10001",
            "tax_id": "TAX-123456789",
        },
        "items": [
            {
                "description": "Brand Identity Design — Logo, color palette, typography, brand guidelines",
                "quantity": 1,
                "unit_price": 3500.00,
            },
            {
                "description": "Website UI/UX Design — 12 page designs, responsive layouts, prototype",
                "quantity": 1,
                "unit_price": 5200.00,
            },
            {
                "description": "Frontend Development — React, responsive implementation",
                "quantity": 80,
                "unit_price": 125.00,
            },
            {
                "description": "SEO Optimization — Keyword research, on-page SEO, performance audit",
                "quantity": 1,
                "unit_price": 1800.00,
                "discount": 200.00,
            },
        ],
    }

    with open(output_path, "w") as f:
        json.dump(sample, f, indent=2)

    return output_path


def main():
    parser = argparse.ArgumentParser(
        prog="invoice-forge",
        description="Generate beautiful PDF invoices from JSON/YAML data.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Examples:
  invoice-forge generate invoice.json
  invoice-forge generate invoice.yaml --output my-invoice.pdf --theme modern
  invoice-forge sample
  invoice-forge sample --format yaml
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # generate command
    gen_parser = subparsers.add_parser("generate", help="Generate a PDF invoice from data file")
    gen_parser.add_argument("input", help="Path to JSON or YAML invoice data file")
    gen_parser.add_argument("-o", "--output", help="Output PDF path (default: <invoice_number>.pdf)")
    gen_parser.add_argument(
        "-t", "--theme",
        choices=list(THEMES.keys()),
        help="Override color theme",
    )
    gen_parser.add_argument(
        "-c", "--currency",
        help="Override currency code (e.g., USD, EUR, GBP)",
    )

    # sample command
    sample_parser = subparsers.add_parser("sample", help="Create a sample invoice data file")
    sample_parser.add_argument(
        "-o", "--output", default="sample-invoice.json",
        help="Output path for sample file (default: sample-invoice.json)",
    )
    sample_parser.add_argument(
        "-f", "--format",
        choices=["json", "yaml"],
        default="json",
        help="Output format (default: json)",
    )

    args = parser.parse_args()

    if args.command == "generate":
        data = load_data(args.input)
        data = validate_data(data)

        # Apply CLI overrides
        if args.theme:
            data["theme"] = args.theme
        if args.currency:
            data["currency"] = args.currency

        output = args.output or f"{data['invoice_number']}.pdf"
        build_invoice(data, output)
        print(f"✅ Invoice generated: {output}")
        print(f"   Invoice #: {data['invoice_number']}")
        print(f"   Currency: {data['currency']}")

    elif args.command == "sample":
        output_path = args.output
        if args.format == "yaml":
            if not HAS_YAML:
                print("Error: PyYAML is required for YAML output. Install with: pip install pyyaml")
                sys.exit(1)
            if output_path == "sample-invoice.json":
                output_path = "sample-invoice.yaml"
            # Create sample and write as YAML
            json_path = "/tmp/_sample_invoice.json"
            create_sample(json_path)
            data = load_data(json_path)
            with open(output_path, "w") as f:
                yaml.dump(data, f, default_flow_style=False, sort_keys=False)
        else:
            create_sample(output_path)

        print(f"✅ Sample invoice data created: {output_path}")
        print(f"   Run: invoice-forge generate {output_path}")

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
