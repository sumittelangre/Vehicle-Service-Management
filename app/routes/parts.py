from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Part, ServicePart
from app.utils.decorators import admin_required
from app.utils.validators import validate_part

bp = Blueprint("parts", __name__, url_prefix="/parts")

LOW_STOCK_LIMIT = 5  # stock at or below this number is shown in red


@bp.route("/")
@admin_required
def index():
    search = request.args.get("q", "").strip()
    query = Part.query
    if search:
        query = query.filter(or_(Part.part_name.ilike(f"%{search}%"),
                                 Part.part_number.ilike(f"%{search}%")))
    page_number = request.args.get("page", 1, type=int)
    page = query.order_by(Part.part_name).paginate(page=page_number, per_page=10, error_out=False)
    return render_template("parts/list.html", page=page, q=search, low_limit=LOW_STOCK_LIMIT)


@bp.route("/add", methods=["GET", "POST"])
@admin_required
def add():
    form, errors = {"stock_quantity": 0}, {}
    if request.method == "POST":
        form = request.form
        data, errors = validate_part(request.form)
        if not errors:
            db.session.add(Part(**data))
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                errors["part_number"] = "This part number is already used."
            else:
                flash("Part added.", "success")
                return redirect(url_for("parts.index"))
    return render_template("parts/form.html", form=form, errors=errors, part=None)


@bp.route("/<int:part_id>/edit", methods=["GET", "POST"])
@admin_required
def edit(part_id):
    part = db.get_or_404(Part, part_id)
    form, errors = part.__dict__, {}
    if request.method == "POST":
        form = request.form
        data, errors = validate_part(request.form, part)
        if not errors:
            for field, value in data.items():
                setattr(part, field, value)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                errors["part_number"] = "This part number is already used."
            else:
                flash("Part updated.", "success")
                return redirect(url_for("parts.index"))
    return render_template("parts/form.html", form=form, errors=errors, part=part)


@bp.route("/<int:part_id>/delete", methods=["POST"])
@admin_required
def delete(part_id):
    part = db.get_or_404(Part, part_id)
    if ServicePart.query.filter_by(part_id=part.id).first():
        flash("This part has been used in a service, so it cannot be deleted.", "danger")
        return redirect(url_for("parts.index"))
    db.session.delete(part)
    db.session.commit()
    flash("Part deleted.", "success")
    return redirect(url_for("parts.index"))