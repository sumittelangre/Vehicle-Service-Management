from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Customer
from app.utils.decorators import admin_required
from app.utils.validators import normalize_phone, validate_customer

bp = Blueprint("customers", __name__, url_prefix="/customers")


@bp.route("/")
@login_required
def index():
    search = request.args.get("q", "").strip()
    query = Customer.query
    if search:
        phone_part = normalize_phone(search)
        query = query.filter(or_(Customer.name.ilike(f"%{search}%"),
                                 Customer.phone.like(f"%{phone_part}%")))
    page_number = request.args.get("page", 1, type=int)
    page = query.order_by(Customer.name).paginate(page=page_number, per_page=10, error_out=False)
    return render_template("customers/list.html", page=page, q=search)


@bp.route("/<int:customer_id>")
@login_required
def detail(customer_id):
    customer = db.get_or_404(Customer, customer_id)
    return render_template("customers/detail.html", customer=customer)


@bp.route("/add", methods=["GET", "POST"])
@admin_required
def add():
    form, errors = {}, {}
    if request.method == "POST":
        form = request.form
        data, errors = validate_customer(request.form)
        if not errors:
            customer = Customer(**data)
            db.session.add(customer)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                errors["phone"] = "This phone number is already registered."
            else:
                flash("Customer added.", "success")
                return redirect(url_for("customers.detail", customer_id=customer.id))
    return render_template("customers/form.html", form=form, errors=errors, customer=None)


@bp.route("/<int:customer_id>/edit", methods=["GET", "POST"])
@admin_required
def edit(customer_id):
    customer = db.get_or_404(Customer, customer_id)
    form, errors = customer.__dict__, {}
    if request.method == "POST":
        form = request.form
        data, errors = validate_customer(request.form, customer)
        if not errors:
            for field, value in data.items():
                setattr(customer, field, value)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                errors["phone"] = "This phone number is already registered."
            else:
                flash("Customer updated.", "success")
                return redirect(url_for("customers.detail", customer_id=customer.id))
    return render_template("customers/form.html", form=form, errors=errors, customer=customer)


@bp.route("/<int:customer_id>/delete", methods=["POST"])
@admin_required
def delete(customer_id):
    customer = db.get_or_404(Customer, customer_id)
    if customer.vehicles or customer.bookings:
        flash("This customer has vehicles or service records, so it cannot be deleted.", "danger")
        return redirect(url_for("customers.detail", customer_id=customer.id))
    db.session.delete(customer)
    db.session.commit()
    flash("Customer deleted.", "success")
    return redirect(url_for("customers.index"))