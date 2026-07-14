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
    Image,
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

# ── i18n Translations ──────────────────────────────────────────────────────

I18N = {
    "en": {
        "invoice": "INVOICE",
        "date": "Date",
        "due_date": "Due Date",
        "bill_to": "Bill To",
        "description": "Description",
        "qty": "Qty",
        "unit_price": "Unit Price",
        "amount": "Amount",
        "subtotal": "Subtotal",
        "tax": "Tax",
        "total": "TOTAL",
        "discount": "Discount",
        "amount_paid": "Amount Paid",
        "balance_due": "Balance Due",
        "payment_terms": "Payment Terms",
        "notes": "Notes",
        "no": "#",
        "generated_with": "Generated with invoice-forge",
        "seller": "Seller",
        "client": "Client",
        "currency": "Currency",
        "theme": "Theme",
        "page_size": "Page Size",
        "tax_rate": "Tax Rate",
        "items": "Items",
        "status": "Status",
        "overdue": "OVERDUE",
        "due_in": "Due in",
        "days": "days",
        "valid_invoice_data": "Invoice data is valid",
        "errors_found": "errors found",
        "warnings": "warnings",
        "warning": "Warning",
        "error": "Error",
        "file": "File",
        "invoice_number": "Invoice #",
        "total_amount": "Total Amount",
        "no_invoice_files": "No invoice files found in",
        "found_invoices": "Found invoice(s)",
    },
    "de": {
        "invoice": "RECHNUNG",
        "date": "Datum",
        "due_date": "Faelligkeitsdatum",
        "bill_to": "Rechnung an",
        "description": "Beschreibung",
        "qty": "Menge",
        "unit_price": "Stueckpreis",
        "amount": "Betrag",
        "subtotal": "Zwischensumme",
        "tax": "Steuer",
        "total": "GESAMT",
        "discount": "Rabatt",
        "amount_paid": "Bezahlt",
        "balance_due": "Restbetrag",
        "payment_terms": "Zahlungsbedingungen",
        "notes": "Anmerkungen",
        "no": "Nr.",
        "generated_with": "Erstellt mit invoice-forge",
        "seller": "Vaeufer",
        "client": "Kunde",
        "currency": "Waehrung",
        "theme": "Design",
        "page_size": "Seitengroesse",
        "tax_rate": "Steuersatz",
        "items": "Positionen",
        "status": "Status",
        "overdue": "UEBERFAELLIG",
        "due_in": "Faellig in",
        "days": "Tagen",
        "valid_invoice_data": "Rechnungsdaten sind gueltig",
        "errors_found": "Fehler gefunden",
        "warnings": "Warnungen",
        "warning": "Warnung",
        "error": "Fehler",
        "file": "Datei",
        "invoice_number": "Rechnungsnr.",
        "total_amount": "Gesamtbetrag",
        "no_invoice_files": "Keine Rechnungsdateien gefunden in",
        "found_invoices": "Rechnung(en) gefunden",
    },
    "fr": {
        "invoice": "FACTURE",
        "date": "Date",
        "due_date": "Date d'echeance",
        "bill_to": "Facturer a",
        "description": "Description",
        "qty": "Quantite",
        "unit_price": "Prix unitaire",
        "amount": "Montant",
        "subtotal": "Sous-total",
        "tax": "Taxe",
        "total": "TOTAL",
        "discount": "Remise",
        "amount_paid": "Montant paye",
        "balance_due": "Reste a payer",
        "payment_terms": "Conditions de paiement",
        "notes": "Notes",
        "no": "No.",
        "generated_with": "Genere avec invoice-forge",
        "seller": "Vendeur",
        "client": "Client",
        "currency": "Devise",
        "theme": "Theme",
        "page_size": "Taille de page",
        "tax_rate": "Taux de taxe",
        "items": "Articles",
        "status": "Statut",
        "overdue": "EN RETARD",
        "due_in": "Echeance dans",
        "days": "jours",
        "valid_invoice_data": "Les donnees de facture sont valides",
        "errors_found": "erreurs trouvees",
        "warnings": "avertissements",
        "warning": "Avertissement",
        "error": "Erreur",
        "file": "Fichier",
        "invoice_number": "Facture No.",
        "total_amount": "Montant total",
        "no_invoice_files": "Aucun fichier de facture trouve dans",
        "found_invoices": "Facture(s) trouvee(s)",
    },
    "es": {
        "invoice": "FACTURA",
        "date": "Fecha",
        "due_date": "Fecha de vencimiento",
        "bill_to": "Facturar a",
        "description": "Descripcion",
        "qty": "Cantidad",
        "unit_price": "Precio unitario",
        "amount": "Importe",
        "subtotal": "Subtotal",
        "tax": "Impuesto",
        "total": "TOTAL",
        "discount": "Descuento",
        "amount_paid": "Monto pagado",
        "balance_due": "Saldo pendiente",
        "payment_terms": "Condiciones de pago",
        "notes": "Notas",
        "no": "No.",
        "generated_with": "Generado con invoice-forge",
        "seller": "Vendedor",
        "client": "Cliente",
        "currency": "Moneda",
        "theme": "Tema",
        "page_size": "Tamano de pagina",
        "tax_rate": "Tasa de impuesto",
        "items": "Articulos",
        "status": "Estado",
        "overdue": "VENCIDA",
        "due_in": "Vence en",
        "days": "dias",
        "valid_invoice_data": "Los datos de la factura son validos",
        "errors_found": "errores encontrados",
        "warnings": "advertencias",
        "warning": "Advertencia",
        "error": "Error",
        "file": "Archivo",
        "invoice_number": "Factura No.",
        "total_amount": "Importe total",
        "no_invoice_files": "No se encontraron archivos de factura en",
        "found_invoices": "Factura(s) encontrada(s)",
    },
}

SUPPORTED_LANGUAGES = list(I18N.keys())


def t(key, lang="en"):
    """Translate a key to the given language."""
    return I18N.get(lang, I18N["en"]).get(key, I18N["en"].get(key, key))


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
    "USD": "$", "EUR": "\u20ac", "GBP": "\u00a3", "JPY": "\u00a5",
    "INR": "\u20b9", "CAD": "C$", "AUD": "A$", "CHF": "CHF ",
    "CNY": "\u00a5", "KRW": "\u20a9", "BRL": "R$", "SGD": "S$",
    "HKD": "HK$", "NOK": "kr", "SEK": "kr", "DKK": "kr",
    "NZD": "NZ$", "ZAR": "R", "MXN": "MX$", "PLN": "z\u0142",
    "THB": "\u0e3f", "IDR": "Rp", "MYR": "RM", "PHP": "\u20b1",
    "CZK": "K\u010d", "ILS": "\u20aa", "AED": "\u062f.\u0625", "SAR": "\ufdfc",
}


def fmt_currency(amount, currency="USD"):
    """Format an amount with the appropriate currency symbol."""
    symbol = CURRENCY_SYMBOLS.get(currency, currency + " ")
    amt = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if currency in ("JPY", "KRW"):
        amt = int(amt)
        return f"{symbol}{amt:,}"
    return f"{symbol}{amt:,.2f}"


def parse_invoice_discount(discount, subtotal):
    """Resolve an invoice-level discount into a Decimal amount.

    Accepts either a flat number (e.g. 200) or a percentage string
    (e.g. "10%" or "10.5%"). If the resolved amount exceeds the subtotal,
    it is clamped to the subtotal.
    """
    if discount is None:
        return Decimal("0")
    if isinstance(discount, str):
        s = discount.strip()
        if s.endswith("%"):
            try:
                pct = Decimal(s[:-1])
            except Exception:
                return Decimal("0")
            return (subtotal * pct / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        try:
            return Decimal(s)
        except Exception:
            return Decimal("0")
    try:
        return Decimal(str(discount))
    except Exception:
        return Decimal("0")


def compute_invoice_totals(data):
    """Compute subtotal, discount, tax, total, paid and balance.

    Returns a dict of Decimal values so callers (PDF, list, validate) stay
    consistent. The discount resolution supports flat numbers and percentages.
    """
    currency = data.get("currency", DEFAULT_CURRENCY)
    subtotal = Decimal("0")
    for item in data.get("items", []):
        qty = Decimal(str(item.get("quantity", 1)))
        price = Decimal(str(item.get("unit_price", 0)))
        item_discount = Decimal(str(item.get("discount", 0)))
        subtotal += (qty * price) - item_discount

    discount = parse_invoice_discount(data.get("discount"), subtotal)
    if discount < 0:
        discount = Decimal("0")
    if discount > subtotal:
        discount = subtotal

    tax_rate = Decimal(str(data.get("tax_rate", 0)))
    tax_amount = ((subtotal - discount) * tax_rate / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total = (subtotal - discount) + tax_amount

    amount_paid = Decimal(str(data.get("amount_paid", 0)))
    if amount_paid < 0:
        amount_paid = Decimal("0")
    balance = total - amount_paid
    if balance < 0:
        balance = Decimal("0")

    return {
        "currency": currency,
        "subtotal": subtotal,
        "discount": discount,
        "tax_rate": tax_rate,
        "tax_amount": tax_amount,
        "total": total,
        "amount_paid": amount_paid,
        "balance": balance,
    }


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


def validate_data(data, strict=False):
    """Validate and set defaults for invoice data.

    Args:
        data: Invoice data dict
        strict: If True, do not set defaults (for validate command)

    Returns:
        tuple: (data, errors, warnings) where errors/warnings are lists of strings
    """
    errors = []
    warnings = []

    # Check required fields
    required = ["seller", "client", "items"]
    for field in required:
        if field not in data:
            errors.append(f"Missing required field: '{field}'")

    if "items" in data and not data["items"]:
        errors.append("Invoice must have at least one item")

    if errors:
        if not strict:
            print(f"Error: {errors[0]}")
            sys.exit(1)
        return data, errors, warnings

    # Validate seller
    if "seller" in data and "name" not in data["seller"]:
        warnings.append("Seller should have a 'name' field")

    # Validate client
    if "client" in data and "name" not in data["client"]:
        warnings.append("Client should have a 'name' field")

    # Validate items
    for i, item in enumerate(data["items"]):
        if "description" not in item:
            errors.append(f"Item {i+1} is missing 'description'")
        if "quantity" in item and item["quantity"] < 0:
            warnings.append(f"Item {i+1} has negative quantity")
        if "unit_price" in item and item["unit_price"] < 0:
            warnings.append(f"Item {i+1} has negative unit_price")

    # Validate currency
    if "currency" in data and data["currency"] not in CURRENCY_SYMBOLS:
        warnings.append(f"Unknown currency code: {data['currency']}")

    # Validate theme
    if "theme" in data and data["theme"] not in THEMES:
        warnings.append(f"Unknown theme: {data['theme']}. Available: {', '.join(THEMES.keys())}")

    # Validate language
    if "language" in data and data["language"] not in SUPPORTED_LANGUAGES:
        warnings.append(f"Unsupported language: {data['language']}. Supported: {', '.join(SUPPORTED_LANGUAGES)}")

    # Validate discount (flat number or percentage string)
    if "discount" in data and data["discount"] is not None:
        d = data["discount"]
        if isinstance(d, str):
            if not d.strip().endswith("%"):
                warnings.append(f"Unrecognized discount value: '{d}'. Use a number or a percentage like '10%'.")
            else:
                try:
                    float(d.strip()[:-1])
                except ValueError:
                    warnings.append(f"Invalid discount percentage: '{d}'. Use a number followed by '%'.")
        elif isinstance(d, bool) or not isinstance(d, (int, float)):
            warnings.append(f"Invalid discount type: '{d}'. Use a number or percentage string.")
        elif d < 0:
            warnings.append("Discount cannot be negative.")

    # Validate amount_paid
    if "amount_paid" in data and data["amount_paid"] is not None:
        ap = data["amount_paid"]
        if isinstance(ap, bool) or not isinstance(ap, (int, float)):
            warnings.append(f"Invalid amount_paid type: '{ap}'. Use a number.")
        elif ap < 0:
            warnings.append("amount_paid cannot be negative.")

    # Validate dates
    for date_field in ["date", "due_date"]:
        if date_field in data:
            try:
                datetime.strptime(data[date_field], "%Y-%m-%d")
            except (ValueError, TypeError):
                errors.append(f"Invalid date format for '{date_field}': {data[date_field]}. Use YYYY-MM-DD.")

    # Set defaults (only in non-strict mode)
    if not strict:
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

        for item in data["items"]:
            item.setdefault("quantity", 1)
            item.setdefault("unit_price", 0.0)
            item.setdefault("discount", 0.0)

    return data, errors, warnings


def build_invoice(data, output_path):
    """Build the PDF invoice from validated data."""
    theme_name = data.get("theme", "classic")
    theme = THEMES.get(theme_name, THEMES["classic"])
    currency = data.get("currency", "USD")
    page_size = A4 if data.get("page_size", "A4") == "A4" else LETTER
    lang = data.get("language", "en")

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

    # Optional seller logo (right side of the title row)
    logo_flowable = None
    logo_path = seller.get("logo")
    if logo_path and os.path.isfile(logo_path):
        try:
            from reportlab.lib.utils import ImageReader
            iw, ih = ImageReader(logo_path).getSize()
            max_w = 40 * mm
            scale = max_w / iw
            logo_h = ih * scale
            if logo_h > 25 * mm:
                scale = 25 * mm / ih
                logo_h = 25 * mm
            logo_flowable = Image(logo_path, width=iw * scale, height=logo_h)
        except Exception:
            logo_flowable = None

    # Title row
    if logo_flowable is not None:
        header_data = [
            [Paragraph(t("invoice", lang), styles["title"]), logo_flowable],
            [Paragraph(f"#{data['invoice_number']}", styles["subtitle"]), ""],
        ]
    else:
        header_data = [
            [Paragraph(t("invoice", lang), styles["title"])],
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
            Paragraph(f"<b>{t('date', lang)}:</b> {data['date']}", styles["body"]),
            Paragraph(f"<b>{t('due_date', lang)}:</b> {data['due_date']}", styles["right"]),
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

    client_lines = [f"<b>{t('bill_to', lang)}:</b>", f"<b>{client.get('name', '')}</b>"]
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
        Paragraph(f"<b>{t('no', lang)}</b>", styles["body_bold"]),
        Paragraph(f"<b>{t('description', lang)}</b>", styles["body_bold"]),
        Paragraph(f"<b>{t('qty', lang)}</b>", styles["right_bold"]),
        Paragraph(f"<b>{t('unit_price', lang)}</b>", styles["right_bold"]),
        Paragraph(f"<b>{t('amount', lang)}</b>", styles["right_bold"]),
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

    totals = compute_invoice_totals(data)
    subtotal = totals["subtotal"]
    tax_rate = totals["tax_rate"]
    tax_amount = totals["tax_amount"]
    total = totals["total"]

    totals_data = []
    totals_data.append([
        "",
        Paragraph(f"{t('subtotal', lang)}:", styles["right_bold"]),
        Paragraph(fmt_currency(float(subtotal), currency), styles["right"]),
    ])
    if totals["discount"] > 0:
        totals_data.append([
            "",
            Paragraph(f"{t('discount', lang)}:", styles["right_bold"]),
            Paragraph("-" + fmt_currency(float(totals["discount"]), currency), styles["right"]),
        ])
    if tax_rate > 0:
        totals_data.append([
            "",
            Paragraph(f"{data.get('tax_name', t('tax', lang))} ({tax_rate}%):", styles["right_bold"]),
            Paragraph(fmt_currency(float(tax_amount), currency), styles["right"]),
        ])
    totals_data.append([
        "",
        Paragraph(f"{t('total', lang)}:", styles["total_label"]),
        Paragraph(fmt_currency(float(total), currency), styles["total_value"]),
    ])
    if totals["amount_paid"] > 0:
        totals_data.append([
            "",
            Paragraph(f"{t('amount_paid', lang)}:", styles["right_bold"]),
            Paragraph("-" + fmt_currency(float(totals["amount_paid"]), currency), styles["right"]),
        ])
        totals_data.append([
            "",
            Paragraph(f"{t('balance_due', lang)}:", styles["total_label"]),
            Paragraph(fmt_currency(float(totals["balance"]), currency), styles["total_value"]),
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
            elements.append(Paragraph(f"<b>{t('payment_terms', lang)}:</b> {data['payment_terms']}", styles["notes"]))
        if data.get("notes"):
            elements.append(Paragraph(f"<b>{t('notes', lang)}:</b> {data['notes']}", styles["notes"]))

    # ── Footer ─────────────────────────────────────────────────────────────

    elements.append(Spacer(1, 10 * mm))
    elements.append(HRFlowable(width="100%", thickness=0.5, color=theme["line"], spaceAfter=3 * mm))
    footer_text = f"{t('generated_with', lang)} \u2022 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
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
        "language": "en",
        "payment_terms": "Due within 30 days",
        "notes": "Thank you for your business! Please include the invoice number with your payment.",
        "seller": {
            "name": "Acme Creative Studio",
            "email": "hello@acmecreative.com",
            "phone": "+1 (555) 123-4567",
            "address": "123 Innovation Drive, Suite 400\nSan Francisco, CA 94107",
            "tax_id": "TAX-987654321",
            "website": "https://acmecreative.com",
            "logo": "",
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
                "description": "Brand Identity Design - Logo, color palette, typography, brand guidelines",
                "quantity": 1,
                "unit_price": 3500.00,
            },
            {
                "description": "Website UI/UX Design - 12 page designs, responsive layouts, prototype",
                "quantity": 1,
                "unit_price": 5200.00,
            },
            {
                "description": "Frontend Development - React, responsive implementation",
                "quantity": 80,
                "unit_price": 125.00,
            },
            {
                "description": "SEO Optimization - Keyword research, on-page SEO, performance audit",
                "quantity": 1,
                "unit_price": 1800.00,
                "discount": 200.00,
            },
        ],
    }

    with open(output_path, "w") as f:
        json.dump(sample, f, indent=2)

    return output_path


def cmd_list(args):
    """List invoice files in a directory."""
    directory = args.directory
    lang = "en"

    if not os.path.isdir(directory):
        print(f"Error: '{directory}' is not a directory.")
        sys.exit(1)

    # Find all JSON and YAML files
    files = []
    for fname in sorted(os.listdir(directory)):
        if fname.endswith((".json", ".yaml", ".yml")):
            fpath = os.path.join(directory, fname)
            if os.path.isfile(fpath):
                files.append(fpath)

    if not files:
        print(f"{t('no_invoice_files', lang)} '{directory}'.")
        return

    # Parse each file and extract info
    invoices = []
    for fpath in files:
        try:
            data = load_data(fpath)
            data, errors, warnings = validate_data(data, strict=True)
            if not errors:
                # Calculate total
                currency = data.get("currency", "USD")
                totals = compute_invoice_totals(data)
                total = totals["total"]
                balance = totals["balance"]
                balance_str = fmt_currency(float(balance), currency) if totals["amount_paid"] > 0 else "-"

                # Check if overdue
                status = ""
                due_date_str = data.get("due_date", "")
                if due_date_str:
                    try:
                        due = datetime.strptime(due_date_str, "%Y-%m-%d")
                        now = datetime.now()
                        delta = (due - now).days
                        if delta < 0:
                            status = t("overdue", lang)
                        else:
                            status = f"{t('due_in', lang)} {delta} {t('days', lang)}"
                    except ValueError:
                        pass

                invoices.append({
                    "file": os.path.basename(fpath),
                    "invoice_number": data.get("invoice_number", "N/A"),
                    "date": data.get("date", "N/A"),
                    "due_date": due_date_str or "N/A",
                    "client": data.get("client", {}).get("name", "N/A"),
                    "total": fmt_currency(float(total), currency),
                    "balance": balance_str,
                    "currency": currency,
                    "status": status,
                    "warnings": len(warnings),
                })
        except Exception:
            # Skip files that can't be parsed
            pass

    if not invoices:
        print(f"{t('no_invoice_files', lang)} '{directory}'.")
        return

    print(f"\n{t('found_invoices', lang)}: {len(invoices)}\n")

    # Print table header
    col_widths = {
        "file": max(15, max(len(inv["file"]) for inv in invoices)),
        "number": max(15, max(len(inv["invoice_number"]) for inv in invoices)),
        "date": 12,
        "due": 12,
        "client": max(15, max(len(inv["client"]) for inv in invoices)),
        "total": max(15, max(len(inv["total"]) for inv in invoices)),
        "balance": max(15, max(len(inv["balance"]) for inv in invoices)),
        "status": 18,
    }

    header = (
        f"{'File':<{col_widths['file']}}  "
        f"{'Invoice #':<{col_widths['number']}}  "
        f"{'Date':<{col_widths['date']}}  "
        f"{'Due Date':<{col_widths['due']}}  "
        f"{'Client':<{col_widths['client']}}  "
        f"{'Total':>{col_widths['total']}}  "
        f"{'Balance':>{col_widths['balance']}}  "
        f"{'Status':<{col_widths['status']}}"
    )
    print(header)
    print("-" * len(header))

    for inv in invoices:
        line = (
            f"{inv['file']:<{col_widths['file']}}  "
            f"{inv['invoice_number']:<{col_widths['number']}}  "
            f"{inv['date']:<{col_widths['date']}}  "
            f"{inv['due_date']:<{col_widths['due']}}  "
            f"{inv['client']:<{col_widths['client']}}  "
            f"{inv['total']:>{col_widths['total']}}  "
            f"{inv['balance']:>{col_widths['balance']}}  "
            f"{inv['status']:<{col_widths['status']}}"
        )
        print(line)

    print()


def cmd_validate(args):
    """Validate an invoice data file without generating a PDF."""
    lang = args.language if args.language else "en"
    fpath = args.input

    if not os.path.isfile(fpath):
        print(f"{t('error', lang)}: {t('file', lang)} '{fpath}' not found.")
        sys.exit(1)

    try:
        data = load_data(fpath)
    except Exception as e:
        print(f"{t('error', lang)}: Could not parse file: {e}")
        sys.exit(1)

    data, errors, warnings = validate_data(data, strict=True)

    print(f"\n{t('file', lang)}: {fpath}")
    print(f"{t('invoice_number', lang)}: {data.get('invoice_number', 'N/A')}")
    print(f"{t('seller', lang)}: {data.get('seller', {}).get('name', 'N/A')}")
    print(f"{t('client', lang)}: {data.get('client', {}).get('name', 'N/A')}")
    print(f"{t('currency', lang)}: {data.get('currency', 'N/A')}")
    print(f"{t('theme', lang)}: {data.get('theme', 'N/A')}")
    print(f"{t('items', lang)}: {len(data.get('items', []))}")

    if errors:
        print(f"\n{len(errors)} {t('errors_found', lang)}:")
        for err in errors:
            print(f"  - {err}")

    if warnings:
        print(f"\n{len(warnings)} {t('warnings', lang)}:")
        for warn in warnings:
            print(f"  - {warn}")

    if not errors and not warnings:
        print(f"\n{t('valid_invoice_data', lang)}.")
    elif not errors:
        print(f"\n{t('valid_invoice_data', lang)} ({len(warnings)} {t('warnings', lang)}).")

    print()

    sys.exit(1 if errors else 0)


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
  invoice-forge validate invoice.json
  invoice-forge list ./invoices/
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
    gen_parser.add_argument(
        "-l", "--language",
        choices=SUPPORTED_LANGUAGES,
        help="Override language for invoice labels (en, de, fr, es)",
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
    sample_parser.add_argument(
        "-l", "--language",
        choices=SUPPORTED_LANGUAGES,
        default="en",
        help="Language for sample invoice labels (default: en)",
    )

    # validate command
    val_parser = subparsers.add_parser("validate", help="Validate an invoice data file without generating PDF")
    val_parser.add_argument("input", help="Path to JSON or YAML invoice data file")
    val_parser.add_argument(
        "-l", "--language",
        choices=SUPPORTED_LANGUAGES,
        help="Language for validation messages (default: en)",
    )

    # list command
    list_parser = subparsers.add_parser("list", help="List and summarize invoice files in a directory")
    list_parser.add_argument(
        "directory",
        nargs="?",
        default=".",
        help="Directory to scan for invoice files (default: current directory)",
    )

    args = parser.parse_args()

    if args.command == "generate":
        data = load_data(args.input)
        data, _, _ = validate_data(data)

        # Apply CLI overrides
        if args.theme:
            data["theme"] = args.theme
        if args.currency:
            data["currency"] = args.currency
        if args.language:
            data["language"] = args.language

        output = args.output or f"{data['invoice_number']}.pdf"
        build_invoice(data, output)
        print(f"Invoice generated: {output}")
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
            data["language"] = args.language
            with open(output_path, "w") as f:
                yaml.dump(data, f, default_flow_style=False, sort_keys=False)
        else:
            create_sample(output_path)
            # Update language if specified
            if args.language != "en":
                data = load_data(output_path)
                data["language"] = args.language
                with open(output_path, "w") as f:
                    json.dump(data, f, indent=2)

        print(f"Sample invoice data created: {output_path}")
        print(f"   Run: invoice-forge generate {output_path}")

    elif args.command == "validate":
        cmd_validate(args)

    elif args.command == "list":
        cmd_list(args)

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
