#!/usr/bin/env python3
"""Tests for invoice-forge features: discounts, partial payments, totals, validation."""

import json
import os
import tempfile

from decimal import Decimal

from invoice_forge.cli import (
    build_invoice,
    compute_invoice_totals,
    create_sample,
    parse_invoice_discount,
    validate_data,
)


def _sample_data():
    """Return a fresh copy of the generated sample invoice."""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "sample.json")
        create_sample(path)
        with open(path) as f:
            return json.load(f)


def test_parse_invoice_discount_flat():
    sub = Decimal("1000")
    assert parse_invoice_discount(200, sub) == Decimal("200")
    assert parse_invoice_discount(200.5, sub) == Decimal("200.50")


def test_parse_invoice_discount_percent():
    sub = Decimal("1000")
    assert parse_invoice_discount("10%", sub) == Decimal("100")
    assert parse_invoice_discount("12.5%", sub) == Decimal("125")


def test_parse_invoice_discount_none_and_invalid():
    sub = Decimal("1000")
    assert parse_invoice_discount(None, sub) == Decimal("0")
    assert parse_invoice_discount("garbage", sub) == Decimal("0")
    assert parse_invoice_discount("", sub) == Decimal("0")


def test_parse_invoice_discount_percent_over_subtotal():
    # parse_invoice_discount returns the raw resolved amount; clamping to
    # subtotal happens in compute_invoice_totals.
    sub = Decimal("100")
    assert parse_invoice_discount("200%", sub) == Decimal("200")


def test_compute_invoice_totals_clamps_discount_to_subtotal():
    data = {
        "items": [{"description": "A", "quantity": 1, "unit_price": 100.00}],
        "tax_rate": 0,
        "discount": "200%",
        "currency": "USD",
    }
    t = compute_invoice_totals(data)
    assert t["discount"] == Decimal("100.00")
    assert t["total"] == Decimal("0.00")


def test_compute_invoice_totals_basic():
    data = {
        "items": [
            {"description": "A", "quantity": 2, "unit_price": 100.00},
            {"description": "B", "quantity": 1, "unit_price": 50.00},
        ],
        "tax_rate": 10.0,
        "currency": "USD",
    }
    t = compute_invoice_totals(data)
    assert t["subtotal"] == Decimal("250.00")
    assert t["discount"] == Decimal("0")
    assert t["tax_amount"] == Decimal("25.00")
    assert t["total"] == Decimal("275.00")
    assert t["amount_paid"] == Decimal("0")
    assert t["balance"] == Decimal("275.00")


def test_compute_invoice_totals_with_flat_discount():
    data = {
        "items": [{"description": "A", "quantity": 1, "unit_price": 200.00}],
        "tax_rate": 10.0,
        "discount": 50,
        "currency": "USD",
    }
    t = compute_invoice_totals(data)
    assert t["discount"] == Decimal("50.00")
    assert t["tax_amount"] == Decimal("15.00")  # 10% of (200-50)
    assert t["total"] == Decimal("165.00")


def test_compute_invoice_totals_with_percent_discount():
    data = {
        "items": [{"description": "A", "quantity": 1, "unit_price": 200.00}],
        "tax_rate": 10.0,
        "discount": "25%",
        "currency": "USD",
    }
    t = compute_invoice_totals(data)
    assert t["discount"] == Decimal("50.00")
    assert t["tax_amount"] == Decimal("15.00")
    assert t["total"] == Decimal("165.00")


def test_compute_invoice_totals_partial_payment():
    data = {
        "items": [{"description": "A", "quantity": 1, "unit_price": 200.00}],
        "tax_rate": 0,
        "amount_paid": 75.50,
        "currency": "USD",
    }
    t = compute_invoice_totals(data)
    assert t["total"] == Decimal("200.00")
    assert t["amount_paid"] == Decimal("75.50")
    assert t["balance"] == Decimal("124.50")


def test_compute_invoice_totals_overpayment_clamped():
    data = {
        "items": [{"description": "A", "quantity": 1, "unit_price": 100.00}],
        "tax_rate": 0,
        "amount_paid": 500,
        "currency": "USD",
    }
    t = compute_invoice_totals(data)
    assert t["balance"] == Decimal("0")


def test_validate_warns_on_negative_discount():
    data = _sample_data()
    data["discount"] = -10
    _, errors, warnings = validate_data(data, strict=True)
    assert not errors
    assert any("negative" in w for w in warnings)


def test_validate_warns_on_bad_discount_string():
    data = _sample_data()
    data["discount"] = "abc"
    _, errors, warnings = validate_data(data, strict=True)
    assert not errors
    assert any("Unrecognized discount" in w for w in warnings)


def test_validate_warns_on_bad_amount_paid():
    data = _sample_data()
    data["amount_paid"] = "not-a-number"
    _, errors, warnings = validate_data(data, strict=True)
    assert not errors
    assert any("amount_paid" in w for w in warnings)


def test_generate_pdf_with_discount_and_payment(tmp_path):
    data = _sample_data()
    data["discount"] = "10%"
    data["amount_paid"] = 1000.00
    out = str(tmp_path / "inv.pdf")
    build_invoice(data, out)
    assert os.path.isfile(out)
    assert os.path.getsize(out) > 1000
    # Discount + payment reflected in totals
    t = compute_invoice_totals(data)
    assert t["discount"] > 0
    assert t["amount_paid"] == Decimal("1000.00")
    assert t["balance"] < t["total"]


def test_generate_pdf_with_logo(tmp_path):
    # Build a tiny valid PNG to use as a logo.
    try:
        from PIL import Image
    except ImportError:
        import pytest
        pytest.skip("Pillow not installed")
    logo = str(tmp_path / "logo.png")
    img = Image.new("RGB", (200, 80), (30, 60, 90))
    img.save(logo)
    data = _sample_data()
    data["seller"]["logo"] = logo
    out = str(tmp_path / "inv_logo.pdf")
    build_invoice(data, out)
    assert os.path.isfile(out)


def test_generate_pdf_no_logo_still_works(tmp_path):
    data = _sample_data()
    out = str(tmp_path / "inv_no_logo.pdf")
    build_invoice(data, out)
    assert os.path.isfile(out)
