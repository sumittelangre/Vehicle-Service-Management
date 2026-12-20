from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import FUEL_TYPES, VEHICLE_TYPES, Customer, Vehicle
from app.utils.decorators import admin_required
from app.utils.validators import normalize_registration, validate_vehicle

bp = Blueprint("vehicles", __name__, url_prefix="/vehicles")


def form_choices():
    """Dropdown options for the add/edit form."""
    customers = Customer.query.order_by(Customer.name).all()
    return {
        "customer_options": [(c.id, f"{c.name} ({c.phone})") for c in customers],
        "type_options": [(item, item) for item in VEHICLE_TYPES],
        "fuel_options": [(item, item) for item in FUEL_TYPES],
    }


@bp.route("/")
@login_required
def index():
    search = request.args.get("q", "").strip()
    query = Vehicle.query.join(Customer)
    if search:
        registration_part = normalize_registration(search)
        query = query.filter(or_(Vehicle.registration_number.like(f"%{registration_part}%"),
                                 Customer.name.ilike(f"%{search}%")))
    page_number = request.args.get("page", 1, type=int)
    page = query.order_by(Vehicle.registration_number).paginate(page=page_number, per_page=10, error_out=False)
    return render_template("vehicles/list.html", page=page, q=search)


@bp.route("/<int:vehicle_id>")
@login_required
def detail(vehicle_id):
    vehicle = db.get_or_404(Vehicle, vehicle_id)
    return render_template("vehicles/detail.html", vehicle=vehicle)


@bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    form, errors = {"customer_id": request.args.get("customer_id", "")}, {}
    if request.method == "POST":
        form = request.form
        data, errors = validate_vehicle(request.form)
        if not errors:
            vehicle = Vehicle(**data)
            db.session.add(vehicle)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                errors["registration_number"] = "A vehicle with this registration number already exists."
            else:
                flash("Vehicle added.", "success")
                return redirect(url_for("vehicles.detail", vehicle_id=vehicle.id))
    return render_template("vehicles/form.html", form=form, errors=errors, vehicle=None, **form_choices())


@bp.route("/<int:vehicle_id>/edit", methods=["GET", "POST"])
@login_required
def edit(vehicle_id):
    vehicle = db.get_or_404(Vehicle, vehicle_id)
    form, errors = vehicle.__dict__, {}
    if request.method == "POST":
        form = request.form
        data, errors = validate_vehicle(request.form, vehicle)
        if not errors:
            for field, value in data.items():
                setattr(vehicle, field, value)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                errors["registration_number"] = "A vehicle with this registration number already exists."
            else:
                flash("Vehicle updated.", "success")
                return redirect(url_for("vehicles.detail", vehicle_id=vehicle.id))
    return render_template("vehicles/form.html", form=form, errors=errors, vehicle=vehicle, **form_choices())


@bp.route("/<int:vehicle_id>/delete", methods=["POST"])
@admin_required
def delete(vehicle_id):
    vehicle = db.get_or_404(Vehicle, vehicle_id)
    if vehicle.bookings:
        flash("This vehicle has service records, so it cannot be deleted.", "danger")
        return redirect(url_for("vehicles.detail", vehicle_id=vehicle.id))
    db.session.delete(vehicle)
    db.session.commit()
    flash("Vehicle deleted.", "success")
    return redirect(url_for("vehicles.index"))