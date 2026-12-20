from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import PAYMENT_METHODS, PAYMENT_STATUSES, Invoice, Payment, ServiceBooking
from app.utils.billing import create_invoice
from app.utils.decorators import admin_required
from app.utils.validators import validate_payment

bp = Blueprint("invoices", __name__, url_prefix="/invoices")


def show_invoice(invoice):
    return redirect(url_for("invoices.detail", invoice_id=invoice.id))


@bp.route("/")
@admin_required
def index():
    search = request.args.get("q", "").strip()
    payment_status = request.args.get("payment_status", "")

    query = Invoice.query
    if search:
        query = query.filter(Invoice.invoice_number.ilike(f"%{search}%"))
    if payment_status in PAYMENT_STATUSES:
        query = query.filter(Invoice.payment_status == payment_status)

    page_number = request.args.get("page", 1, type=int)
    page = query.order_by(Invoice.id.desc()).paginate(page=page_number, per_page=10, error_out=False)
    return render_template("invoices/list.html", page=page, q=search, payment_status=payment_status,
                           statuses=PAYMENT_STATUSES)


@bp.route("/<int:invoice_id>")
@admin_required
def detail(invoice_id):
    invoice = db.get_or_404(Invoice, invoice_id)
    return render_template("invoices/detail.html", invoice=invoice, methods=PAYMENT_METHODS)


@bp.route("/generate/<int:booking_id>", methods=["POST"])
@admin_required
def generate(booking_id):
    booking = db.get_or_404(ServiceBooking, booking_id)
    job = booking.job

    if job.invoice:
        flash("An invoice already exists for this service.", "warning")
        return show_invoice(job.invoice)
    if booking.status != "Completed":
        flash("An invoice can be generated only for a completed service.", "danger")
        return redirect(url_for("bookings.detail", booking_id=booking.id))

    invoice = create_invoice(job)
    if invoice.grand_total <= 0:
        flash("The invoice total must be more than zero.", "danger")
        return redirect(url_for("bookings.detail", booking_id=booking.id))

    db.session.add(invoice)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("Could not create the invoice number. Please try again.", "danger")
        return redirect(url_for("bookings.detail", booking_id=booking.id))

    flash(f"Invoice {invoice.invoice_number} generated.", "success")
    return show_invoice(invoice)


@bp.route("/<int:invoice_id>/pay", methods=["POST"])
@admin_required
def pay(invoice_id):
    invoice = db.get_or_404(Invoice, invoice_id)
    if invoice.payment_status == "Paid":
        flash("This invoice is already paid.", "warning")
        return show_invoice(invoice)

    data, errors = validate_payment(request.form)
    if errors:
        for message in errors.values():
            flash(message, "danger")
    else:
        db.session.add(Payment(invoice_id=invoice.id, amount=invoice.balance, **data))
        invoice.payment_status = "Paid"
        db.session.commit()
        flash("Payment recorded. The invoice is now Paid.", "success")
    return show_invoice(invoice)