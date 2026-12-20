from datetime import date

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import login_required

from app import db
from app.models import (BOOKING_STATUSES, SERVICE_TYPES, Labour, Part, ServiceBooking,
                        ServiceJob, ServicePart, User, Vehicle)
from app.utils.billing import calculate_totals
from app.utils.decorators import admin_required
from app.utils.status import allowed_next, apply_status_change
from app.utils.validators import (normalize_registration, parse_date, to_int, validate_booking,
                                  validate_labour, validate_part_use)

bp = Blueprint("bookings", __name__, url_prefix="/bookings")


def flash_errors(errors):
    for message in errors.values():
        flash(message, "danger")


def back_to_booking(booking):
    return redirect(url_for("bookings.detail", booking_id=booking.id))


def work_is_open(booking):
    """Parts and labour can only be changed while the service is In Service."""
    if booking.status != "In Service":
        flash("Parts and labour can only be changed while the service is In Service.", "danger")
        return False
    return True


@bp.route("/")
@login_required
def index():
    status = request.args.get("status", "")
    date_text = request.args.get("date", "")
    search = request.args.get("q", "").strip()

    query = ServiceBooking.query.join(Vehicle)
    if status in BOOKING_STATUSES:
        query = query.filter(ServiceBooking.status == status)
    chosen_date = parse_date(date_text)
    if chosen_date:
        query = query.filter(ServiceBooking.preferred_date == chosen_date)
    if search:
        query = query.filter(Vehicle.registration_number.like(f"%{normalize_registration(search)}%"))

    page_number = request.args.get("page", 1, type=int)
    page = query.order_by(ServiceBooking.preferred_date.desc(), ServiceBooking.id.desc()).paginate(
        page=page_number, per_page=10, error_out=False)
    return render_template("bookings/list.html", page=page, status=status,
                           date_text=date_text if chosen_date else "",
                           q=search, statuses=BOOKING_STATUSES)


@bp.route("/add", methods=["GET", "POST"])
@admin_required
def add():
    form, errors = {"vehicle_id": request.args.get("vehicle_id", ""), "preferred_date": date.today().isoformat()}, {}
    if request.method == "POST":
        form = request.form
        data, errors = validate_booking(request.form)
        if not errors:
            booking = ServiceBooking(**data, status="Booked")
            booking.job = ServiceJob(status="Booked")
            db.session.add(booking)
            db.session.commit()
            flash("Booking created.", "success")
            return back_to_booking(booking)

    vehicles = Vehicle.query.order_by(Vehicle.registration_number).all()
    vehicle_options = [(v.id, f"{v.registration_number} - {v.brand} {v.model} ({v.customer.name})") for v in vehicles]
    return render_template("bookings/form.html", form=form, errors=errors, vehicle_options=vehicle_options,
                           service_options=[(item, item) for item in SERVICE_TYPES])


@bp.route("/<int:booking_id>")
@login_required
def detail(booking_id):
    booking = db.get_or_404(ServiceBooking, booking_id)
    available_parts = []
    if booking.status == "In Service":
        available_parts = Part.query.filter(Part.stock_quantity > 0).order_by(Part.part_name).all()
    return render_template(
        "bookings/detail.html", booking=booking, totals=calculate_totals(booking.job),
        next_statuses=allowed_next(booking.status), available_parts=available_parts,
        users=User.query.order_by(User.name).all(),
        gst_rate=current_app.config["GST_RATE"],
    )


@bp.route("/<int:booking_id>/status", methods=["POST"])
@login_required
def update_status(booking_id):
    booking = db.get_or_404(ServiceBooking, booking_id)
    error = apply_status_change(booking, request.form.get("status", ""))
    if error:
        flash(error, "danger")
    else:
        db.session.commit()
        flash(f"Status changed to {booking.status}.", "success")
    return back_to_booking(booking)


@bp.route("/<int:booking_id>/assign", methods=["POST"])
@admin_required
def assign_staff(booking_id):
    booking = db.get_or_404(ServiceBooking, booking_id)
    staff_id = to_int(request.form.get("staff_id"))
    user = User.query.filter_by(id=staff_id).first() if staff_id else None

    if booking.status in ("Cancelled", "Delivered"):
        flash("Staff cannot be changed for a cancelled or delivered booking.", "danger")
    elif user is None:
        flash("Select a staff member.", "danger")
    else:
        booking.job.assigned_staff = user.id
        db.session.commit()
        flash(f"Assigned to {user.name}.", "success")
    return back_to_booking(booking)


@bp.route("/<int:booking_id>/notes", methods=["POST"])
@login_required
def save_notes(booking_id):
    booking = db.get_or_404(ServiceBooking, booking_id)
    notes = request.form.get("service_notes", "").strip()
    if booking.status in ("Cancelled", "Delivered"):
        flash("Notes cannot be changed for a cancelled or delivered booking.", "danger")
    elif len(notes) > 2000:
        flash("Notes are too long (maximum 2000 characters).", "danger")
    else:
        booking.job.service_notes = notes or None
        db.session.commit()
        flash("Notes saved.", "success")
    return back_to_booking(booking)


@bp.route("/<int:booking_id>/parts", methods=["POST"])
@login_required
def add_part(booking_id):
    booking = db.get_or_404(ServiceBooking, booking_id)
    if work_is_open(booking):
        data, errors = validate_part_use(request.form)
        if errors:
            flash_errors(errors)
        else:
            part, quantity = data["part"], data["quantity"]
            part.stock_quantity -= quantity
            db.session.add(ServicePart(service_job_id=booking.job.id, part_id=part.id,
                                       quantity=quantity, unit_price=part.price))
            db.session.commit()
            flash(f"{quantity} x {part.part_name} added. Stock left: {part.stock_quantity}.", "success")
    return back_to_booking(booking)


@bp.route("/<int:booking_id>/parts/<int:item_id>/remove", methods=["POST"])
@login_required
def remove_part(booking_id, item_id):
    booking = db.get_or_404(ServiceBooking, booking_id)
    item = ServicePart.query.filter_by(id=item_id, service_job_id=booking.job.id).first_or_404()
    if work_is_open(booking):
        item.part.stock_quantity += item.quantity  # give the stock back
        db.session.delete(item)
        db.session.commit()
        flash("Part removed and stock restored.", "success")
    return back_to_booking(booking)


@bp.route("/<int:booking_id>/labour", methods=["POST"])
@login_required
def add_labour(booking_id):
    booking = db.get_or_404(ServiceBooking, booking_id)
    if work_is_open(booking):
        data, errors = validate_labour(request.form)
        if errors:
            flash_errors(errors)
        else:
            db.session.add(Labour(service_job_id=booking.job.id, **data))
            db.session.commit()
            flash("Labour charge added.", "success")
    return back_to_booking(booking)


@bp.route("/<int:booking_id>/labour/<int:item_id>/remove", methods=["POST"])
@login_required
def remove_labour(booking_id, item_id):
    booking = db.get_or_404(ServiceBooking, booking_id)
    item = Labour.query.filter_by(id=item_id, service_job_id=booking.job.id).first_or_404()
    if work_is_open(booking):
        db.session.delete(item)
        db.session.commit()
        flash("Labour charge removed.", "success")
    return back_to_booking(booking)