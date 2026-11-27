from datetime import date
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, ValidationError

from extensions import db
from models import CollectionRequest, Dustbin
from utils.decorators import role_required
from utils.priority import PRIORITY_LEVELS, REQUEST_STATUSES, WASTE_CATEGORIES

citizen_bp = Blueprint("citizen", __name__, url_prefix="/citizen")


class CitizenPickupForm(FlaskForm):
    requester_name = StringField(
        "Full Name",
        validators=[DataRequired(), Length(min=2, max=120)],
    )
    contact_number = StringField(
        "Contact Number",
        validators=[DataRequired(), Length(min=7, max=20)],
    )
    address = TextAreaField(
        "Pickup Address",
        validators=[DataRequired(), Length(min=5, max=255)],
    )
    area = StringField(
        "Area / Locality",
        validators=[DataRequired(), Length(min=2, max=100)],
    )
    waste_type = SelectField(
        "Waste Category",
        choices=[(cat, cat) for cat in WASTE_CATEGORIES],
        validators=[DataRequired()],
    )
    preferred_date = DateField(
        "Preferred Pickup Date",
        format="%Y-%m-%d",
        validators=[DataRequired()],
    )
    description = TextAreaField(
        "Description / Notes",
        validators=[DataRequired(), Length(min=5, max=1000)],
    )
    submit = SubmitField("Submit Pickup Request")

    def validate_preferred_date(self, field):
        if field.data and field.data < date.today():
            raise ValidationError("Preferred pickup date cannot be in the past.")


class OverflowReportForm(FlaskForm):
    dustbin_id = SelectField(
        "Select Public Dustbin",
        coerce=int,
        validators=[DataRequired()],
    )
    description = TextAreaField(
        "Observation / Overflow Details",
        validators=[DataRequired(), Length(min=5, max=1000)],
    )
    submit = SubmitField("Report Overflowing Dustbin")


@citizen_bp.route("/dashboard")
@role_required("citizen")
def dashboard():
    my_requests = (
        CollectionRequest.query.filter_by(citizen_id=current_user.id)
        .order_by(CollectionRequest.created_at.desc())
        .all()
    )

    stats = {
        "total": len(my_requests),
        "pending": sum(1 for r in my_requests if r.status == "Pending"),
        "active": sum(1 for r in my_requests if r.status in ("Assigned", "In Progress")),
        "completed": sum(1 for r in my_requests if r.status == "Completed"),
        "cancelled": sum(1 for r in my_requests if r.status == "Cancelled"),
    }

    status_chart = {
        status: sum(1 for r in my_requests if r.status == status)
        for status in REQUEST_STATUSES
    }
    category_chart = {
        cat: sum(1 for r in my_requests if r.waste_type == cat)
        for cat in WASTE_CATEGORIES
    }

    public_dustbins = Dustbin.query.order_by(Dustbin.fill_level.desc()).limit(6).all()

    return render_template(
        "citizen/dashboard.html",
        stats=stats,
        recent_requests=my_requests[:5],
        public_dustbins=public_dustbins,
        status_chart=status_chart,
        category_chart=category_chart,
    )


@citizen_bp.route("/requests")
@role_required("citizen")
def requests_list():
    status_filter = request.args.get("status", "").strip()
    query = CollectionRequest.query.filter_by(citizen_id=current_user.id)
    if status_filter in REQUEST_STATUSES:
        query = query.filter_by(status=status_filter)

    requests_data = query.order_by(CollectionRequest.created_at.desc()).all()
    return render_template(
        "citizen/requests.html",
        requests_data=requests_data,
        status_filter=status_filter,
        statuses=REQUEST_STATUSES,
    )


@citizen_bp.route("/requests/new", methods=["GET", "POST"])
@role_required("citizen")
def new_request():
    form = CitizenPickupForm()
    if request.method == "GET":
        form.requester_name.data = current_user.full_name
        form.contact_number.data = current_user.phone
        form.address.data = current_user.address
        form.preferred_date.data = date.today()

    if form.validate_on_submit():
        collection_req = CollectionRequest(
            citizen_id=current_user.id,
            dustbin_id=None,
            requester_name=form.requester_name.data.strip(),
            contact_number=form.contact_number.data.strip(),
            address=form.address.data.strip(),
            area=form.area.data.strip(),
            waste_type=form.waste_type.data,
            description=form.description.data.strip(),
            preferred_date=form.preferred_date.data,
            priority="Normal",
            status="Pending",
        )
        db.session.add(collection_req)
        db.session.commit()
        flash("Your waste collection request has been submitted.", "success")
        return redirect(url_for("citizen.requests_list"))

    return render_template("citizen/new_request.html", form=form)


@citizen_bp.route("/report-dustbin", methods=["GET", "POST"])
@role_required("citizen")
def report_dustbin():
    dustbins = Dustbin.query.order_by(Dustbin.area.asc(), Dustbin.bin_code.asc()).all()
    form = OverflowReportForm()
    form.dustbin_id.choices = [
        (
            b.id,
            f"{b.bin_code} — {b.location} ({b.area}) | {b.fill_level}% [{b.priority}]",
        )
        for b in dustbins
    ]

    if not dustbins:
        flash("No public dustbins are currently registered in the system.", "info")

    if form.validate_on_submit():
        dustbin = db.session.get(Dustbin, form.dustbin_id.data)
        if dustbin is None:
            flash("Selected dustbin was not found.", "danger")
            return redirect(url_for("citizen.report_dustbin"))

        if dustbin.has_active_request():
            flash(
                f"An active collection request already exists for dustbin {dustbin.bin_code}.",
                "warning",
            )
            return redirect(url_for("citizen.report_dustbin"))

        # Ensure citizen overflow report has at least High priority if bin is already Critical/High,
        # while honoring the dustbin's rule-based priority calculation.
        computed_priority = dustbin.priority
        if computed_priority not in PRIORITY_LEVELS:
            computed_priority = "High"

        report = CollectionRequest(
            citizen_id=current_user.id,
            dustbin_id=dustbin.id,
            requester_name=current_user.full_name,
            contact_number=current_user.phone,
            address=dustbin.location,
            area=dustbin.area,
            waste_type=dustbin.waste_type,
            description=form.description.data.strip(),
            preferred_date=date.today(),
            priority=computed_priority,
            status="Pending",
        )
        db.session.add(report)
        db.session.commit()
        flash(
            f"Overflow report submitted for dustbin {dustbin.bin_code}.",
            "success",
        )
        return redirect(url_for("citizen.requests_list"))

    return render_template("citizen/report_dustbin.html", form=form, dustbins=dustbins)


@citizen_bp.route("/requests/<int:request_id>/cancel", methods=["POST"])
@role_required("citizen")
def cancel_request(request_id: int):
    collection_req = db.session.get(CollectionRequest, request_id)
    if collection_req is None:
        abort(404)

    if collection_req.citizen_id != current_user.id:
        abort(403)

    if not collection_req.can_cancel():
        flash(
            f"Cannot cancel request #{collection_req.id} because its status is '{collection_req.status}'.",
            "warning",
        )
        return redirect(url_for("citizen.requests_list"))

    collection_req.transition_to("Cancelled")
    db.session.commit()
    flash(f"Request #{collection_req.id} has been cancelled.", "info")
    return redirect(url_for("citizen.requests_list"))
