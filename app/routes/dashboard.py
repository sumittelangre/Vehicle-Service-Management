from datetime import date

from flask import Blueprint, render_template
from flask_login import current_user, login_required

from app.models import Payment, ServiceBooking, ServiceJob
from app.utils.stats import monthly_revenue, payment_stats, service_stats

bp = Blueprint("dashboard", __name__)


@bp.route("/")
@login_required
def index():
    context = {
        "today": date.today(),
        "stats": service_stats(),
        "recent_bookings": ServiceBooking.query.order_by(ServiceBooking.id.desc()).limit(5).all(),
    }
    if current_user.is_admin:
        context["money"] = payment_stats()
        context["recent_payments"] = Payment.query.order_by(Payment.id.desc()).limit(5).all()
        context["monthly_revenue"] = monthly_revenue()
    else:
        context["my_jobs"] = (ServiceJob.query.join(ServiceBooking)
                              .filter(ServiceJob.assigned_staff == current_user.id,
                                      ServiceBooking.status.in_(["Confirmed", "In Service"]))
                              .order_by(ServiceBooking.preferred_date).all())
    return render_template("dashboard.html", **context)