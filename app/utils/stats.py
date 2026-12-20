from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import func

from app import db
from app.models import Customer, Invoice, Payment, ServiceBooking, Vehicle


def count_bookings(*statuses):
    return ServiceBooking.query.filter(ServiceBooking.status.in_(statuses)).count()


def service_stats():
    """Numbers shown on the dashboard for every user."""
    return {
        "customers": Customer.query.count(),
        "vehicles": Vehicle.query.count(),
        "today_bookings": ServiceBooking.query.filter(ServiceBooking.preferred_date == date.today()).count(),
        "pending_services": count_bookings("Booked", "Confirmed"),
        "in_service": count_bookings("In Service"),
        "completed": count_bookings("Completed", "Delivered"),
    }


def payment_stats():
    """Money figures (admin only)."""
    total_paid = db.session.query(func.coalesce(func.sum(Payment.amount), 0)).scalar()
    return {
        "pending_payments": Invoice.query.filter(Invoice.payment_status != "Paid").count(),
        "revenue": Decimal(str(total_paid)),
    }


def monthly_revenue(months=6):
    """Payments received in each of the last `months` months, oldest month first."""
    year, month = date.today().year, date.today().month
    keys = []
    for _ in range(months):
        keys.append((year, month))
        year, month = (year - 1, 12) if month == 1 else (year, month - 1)
    keys.reverse()

    totals = {key: Decimal("0") for key in keys}
    first_day = datetime(keys[0][0], keys[0][1], 1)
    for payment in Payment.query.filter(Payment.payment_date >= first_day):
        key = (payment.payment_date.year, payment.payment_date.month)
        if key in totals:
            totals[key] += payment.amount
    return [(date(y, m, 1).strftime("%b %Y"), totals[(y, m)]) for y, m in keys]