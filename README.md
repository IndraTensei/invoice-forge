# invoice-forge

> **Generate beautiful PDF invoices from JSON/YAML data -- right from your terminal.**

`invoice-forge` is a CLI tool for freelancers, small businesses, and anyone who needs to create professional invoices quickly. Define your invoice in a simple JSON or YAML file, pick a theme, and get a polished PDF in seconds.

No web services. No subscriptions. No data leaves your machine.

![CLI demo](https://img.shields.io/badge/cli-powered-blue?style=flat-square)
![Python](https://img.shields.io/badge/python-3.8%2B-brightgreen?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-yellow?style=flat-square)

---

## Features

- **PDF Generation** -- Clean, professional invoices as PDF files
- **4 Color Themes** -- Classic, Modern, Minimal, Corporate
- **25+ Currencies** -- USD, EUR, GBP, JPY, INR, and many more with proper symbols
- **Tax & Discounts** -- Configurable tax rates and per-item discounts
- **Invoice-level Discounts** -- Flat amount or percentage (e.g. `"discount": "10%"`) applied before tax
- **Partial Payments** -- Track `amount_paid` and see the remaining `Balance Due`
- **Logo Support** -- Display your company logo in the invoice header via `seller.logo`
- **JSON & YAML** -- Define invoices in either format
- **A4 & Letter** -- Support for both page sizes
- **Multi-language Labels** -- English, German, French, Spanish invoice labels
- **Validate Command** -- Check invoice data files without generating a PDF
- **List Command** -- Scan a directory and summarize all invoice files
- **Private** -- Everything runs locally, no data leaves your machine
- **Fast** -- Generate an invoice in under a second

---

## Installation

### From PyPI (recommended)

```bash
pip install invoice-forge
```

### From Source

```bash
git clone https://github.com/IndraTensei/invoice-forge.git
cd invoice-forge
pip install -e .
```

### Optional: YAML Support

```bash
pip install invoice-forge[yaml]
# or
pip install pyyaml
```

---

## Quick Start

### 1. Create a sample invoice file

```bash
invoice-forge sample
```

This creates `sample-invoice.json` with example data.

### 2. Generate the PDF

```bash
invoice-forge generate sample-invoice.json
```

Done! You'll get `INV-2025-001.pdf` in your current directory.

### 3. Customize the theme

```bash
invoice-forge generate sample-invoice.json --theme modern --output my-invoice.pdf
```

---

## Invoice Data Format

### JSON Example

```json
{
  "invoice_number": "INV-2025-001",
  "date": "2025-01-15",
  "due_date": "2025-02-14",
  "currency": "USD",
  "tax_rate": 8.5,
  "tax_name": "Sales Tax",
  "theme": "classic",
  "page_size": "A4",
  "language": "en",
  "payment_terms": "Due within 30 days",
  "notes": "Thank you for your business!",
  "seller": {
    "name": "Your Company",
    "email": "you@example.com",
    "phone": "+1 555-0123",
    "address": "123 Main St\nCity, State 12345",
    "tax_id": "TAX-12345"
  },
  "client": {
    "name": "Client Name",
    "company": "Client Company",
    "email": "client@example.com",
    "address": "456 Oak Ave\nCity, State 67890"
  },
  "items": [
    {
      "description": "Web Development",
      "quantity": 40,
      "unit_price": 150.00
    },
    {
      "description": "UI/UX Design",
      "quantity": 1,
      "unit_price": 2500.00,
      "discount": 200.00
    }
  ],
  "discount": "10%",
  "amount_paid": 0.00,
  "logo": "path/to/logo.png"
}
```

The `discount` field accepts either a flat number (e.g. `200`) or a percentage
string (e.g. `"10%"`). Percentages are resolved against the subtotal and never
exceed it. The `amount_paid` field records money already received; the invoice
then shows an `Amount Paid` line and a remaining `Balance Due`. The optional
`logo` field on the `seller` object points to a local image file (PNG/JPG) that
is rendered in the header.

### YAML Example

```yaml
invoice_number: INV-2025-001
date: "2025-01-15"
currency: EUR
tax_rate: 19.0
tax_name: VAT
theme: corporate
language: de

seller:
  name: Your Company
  email: you@example.com

client:
  name: Client Name
  email: client@example.com

items:
  - description: Consulting
    quantity: 10
    unit_price: 200.00
```

---

## Themes

| Theme | Description |
|-------|-------------|
| `classic` | Blue accents on dark slate (default) |
| `modern` | Bold red accents on deep navy |
| `minimal` | Clean grayscale, no color |
| `corporate` | Professional blue tones |

```bash
# Use a different theme
invoice-forge generate invoice.json --theme corporate
```

---

## Multi-language Support

Invoice labels (INVOICE, Date, Due Date, Bill To, Subtotal, Tax, Total, etc.) are automatically translated based on the `language` field in your data file or the `--language` CLI flag.

| Code | Language |
|------|----------|
| `en` | English (default) |
| `de` | German |
| `fr` | French |
| `es` | Spanish |

```bash
# Generate a German invoice
invoice-forge generate invoice.json --language de

# Or set it in the data file
# "language": "fr"
```

---

## Supported Currencies

`USD` `EUR` `GBP` `JPY` `INR` `CAD` `AUD` `CHF` `CNY` `KRW` `BRL` `SGD` `HKD` `NOK` `SEK` `DKK` `NZD` `ZAR` `MXN` `PLN` `THB` `IDR` `MYR` `PHP` `CZK` `ILS` `AED` `SAR`

---

## CLI Reference

### `invoice-forge sample`

Create a sample invoice data file.

```bash
invoice-forge sample                          # Creates sample-invoice.json
invoice-forge sample --output my-invoice.yaml --format yaml
invoice-forge sample -o data.json
invoice-forge sample --language de
```

| Flag | Description | Default |
|------|-------------|---------|
| `-o, --output` | Output file path | `sample-invoice.json` |
| `-f, --format` | Output format: `json` or `yaml` | `json` |
| `-l, --language` | Language for labels: `en`, `de`, `fr`, `es` | `en` |

### `invoice-forge generate`

Generate a PDF invoice from a data file.

```bash
invoice-forge generate invoice.json
invoice-forge generate invoice.yaml -o output.pdf --theme modern
invoice-forge generate invoice.json --currency EUR
invoice-forge generate invoice.json --language fr
```

| Flag | Description | Default |
|------|-------------|---------|
| `input` | Path to JSON/YAML invoice data | (required) |
| `-o, --output` | Output PDF path | `<invoice_number>.pdf` |
| `-t, --theme` | Color theme override | from data file |
| `-c, --currency` | Currency code override | from data file |
| `-l, --language` | Language override | from data file |

### `invoice-forge validate`

Validate an invoice data file without generating a PDF. Checks for missing fields, invalid dates, unknown currencies/themes, and other issues.

```bash
invoice-forge validate invoice.json
invoice-forge validate invoice.yaml --language de
```

| Flag | Description | Default |
|------|-------------|---------|
| `input` | Path to JSON/YAML invoice data | (required) |
| `-l, --language` | Language for messages | `en` |

Exit code 0 means valid (possibly with warnings). Exit code 1 means errors found.

### `invoice-forge list`

Scan a directory for invoice files and display a summary table.

```bash
invoice-forge list                  # Scan current directory
invoice-forge list ./invoices/      # Scan specific directory
```

Shows file name, invoice number, dates, client, total amount, and overdue status for each invoice file found.

---

## Running Tests

```bash
pip install -e ".[dev]"
pytest tests/
```

---

## Contributing

Contributions are welcome! Here's how:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m "feat: add amazing feature"`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

Please make sure your code follows the existing style and includes tests where applicable.

---

## License

This project is licensed under the MIT License -- see the [LICENSE](LICENSE) file for details.

---

## Acknowledgments

- Built with [ReportLab](https://www.reportlab.com/) for PDF generation
- Inspired by the need for a simple, private, offline invoice generator
