from decimal import ROUND_HALF_UP, Decimal

from flask import current_app
from sqlalchemy import func

from app import db
from app.models import Invoice

TWO_PLACES = Decimal("0.01")


def calculate_totals(job):
    """Service cost: parts + labour + GST. Used by the booking page and the invoice."""
    parts_total = Decimal(job.parts_total).quantize(TWO_PLACES)
    labour_total = Decimal(job.labour_total).quantize(TWO_PLACES)
    subtotal = parts_total + labour_total
    gst_rate = Decimal(str(current_app.config["GST_RATE"]))
    tax = (subtotal * gst_rate / 100).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    return {
        "parts_total": parts_total,
        "labour_total": labour_total,
        "subtotal": subtotal,
        "tax": tax,
        "grand_total": subtotal + tax,
    }


def next_invoice_number():
    """INV-0001, INV-0002 ... (the database also enforces that numbers are unique)."""
    last_id = db.session.query(func.max(Invoice.id)).scalar() or 0
    return f"INV-{last_id + 1:04d}"


def create_invoice(job):
    """Build an invoice that keeps the totals as they are at this moment."""
    totals = calculate_totals(job)
    return Invoice(
        service_job_id=job.id,
        invoice_number=next_invoice_number(),
        parts_total=totals["parts_total"],
        labour_total=totals["labour_total"],
        tax=totals["tax"],
        grand_total=totals["grand_total"],
        payment_status="Pending",
    )