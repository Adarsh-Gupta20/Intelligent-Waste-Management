import csv
import io
from collections import OrderedDict
from datetime import date, datetime
from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for
from flask_wtf import FlaskForm
from wtforms import (
    BooleanField,
    IntegerField,
    PasswordField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Length, NumberRange, Regexp

from extensions import db
from models import CollectionRequest, CollectionTask, Dustbin, User, utcnow
from utils.decorators import role_required
from utils.priority import (
    ACTIVE_REQUEST_STATUSES,
    PRIORITY_LEVELS,
    REQUEST_STATUSES,
    WASTE_CATEGORIES,
    priority_sort_key,
    validate_fill_level,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


class DustbinForm(FlaskForm):
    bin_code = StringField(
        "Bin Code",
        validators=[DataRequired(), Length(min=2, max=30)],
    )
    location = StringField(
        "Location",
        validators=[DataRequired(), Length(min=3, max=200)],
    )
    area = StringField(
        "Area / Zone",
        validators=[DataRequired(), Length(min=2, max=100)],
    )
    waste_type = SelectField(
        "Waste Category",
        choices=[(cat, cat) for cat in WASTE_CATEGORIES],
        validators=[DataRequired()],
    )
    fill_level = IntegerField(
        "Simulated Fill Level (%)",
        validators=[NumberRange(min=0, max=100, message="Fill level must be 0–100.")],
        default=0,
    )
    submit = SubmitField("Save Dustbin")


class WorkerForm(FlaskForm):
    full_name = StringField(
        "Full Name",
        validators=[DataRequired(), Length(min=2, max=120)],
    )
    email = StringField(
        "Email Address",
        validators=[
            DataRequired(),
            Length(max=150),
            Regexp(
                r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
                message="Please enter a valid email address.",
            ),
        ],
    )
    phone = StringField(
        "Phone Number",
        validators=[DataRequired(), Length(min=7, max=20)],
    )
    address = TextAreaField(
        "Address",
        validators=[DataRequired(), Length(min=4, max=255)],
    )
    password = PasswordField(
        "Initial Password",
        validators=[DataRequired(), Length(min=6, max=128)],
    )
    is_active = BooleanField("Active Account", default=True)
    submit = SubmitField("Add Collection Worker")


def _filter_requests_query():
    """Apply shared request filters from query parameters."""
    status_filter = request.args.get("status", "").strip()
    area_filter = request.args.get("area", "").strip()
    priority_filter = request.args.get("priority", "").strip()
    date_filter = request.args.get("date", "").strip()
    waste_filter = request.args.get("waste_type", "").strip()

    query = CollectionRequest.query
    if status_filter in REQUEST_STATUSES:
        query = query.filter(CollectionRequest.status == status_filter)
    if area_filter:
        query = query.filter(CollectionRequest.area.ilike(f"%{area_filter}%"))
    if priority_filter in PRIORITY_LEVELS:
        query = query.filter(CollectionRequest.priority == priority_filter)
    if waste_filter in WASTE_CATEGORIES:
        query = query.filter(CollectionRequest.waste_type == waste_filter)
    if date_filter:
        try:
            target_date = datetime.strptime(date_filter, "%Y-%m-%d").date()
            day_start = datetime.combine(target_date, datetime.min.time())
            day_end = datetime.combine(target_date, datetime.max.time())
            query = query.filter(
                db.or_(
                    CollectionRequest.preferred_date == target_date,
                    CollectionRequest.created_at.between(day_start, day_end),
                )
            )
        except ValueError:
            flash("Invalid date filter format. Expected YYYY-MM-DD.", "warning")

    filters = {
        "status": status_filter,
        "area": area_filter,
        "priority": priority_filter,
        "date": date_filter,
        "waste_type": waste_filter,
    }
    return query, filters


def build_analytics_data():
    """Aggregate real database statistics for admin dashboard and reports."""
    all_requests = CollectionRequest.query.all()
    all_dustbins = Dustbin.query.all()

    status_counts = {
        status: sum(1 for req in all_requests if req.status == status)
        for status in REQUEST_STATUSES
    }
    category_counts = {
        cat: sum(1 for req in all_requests if req.waste_type == cat)
        for cat in WASTE_CATEGORIES
    }
    dustbin_priority_counts = {
        level: sum(1 for b in all_dustbins if b.priority == level)
        for level in PRIORITY_LEVELS
    }

    # Monthly completed collections sorted chronologically
    monthly_map = OrderedDict()
    completed_requests = sorted(
        [r for r in all_requests if r.status == "Completed"],
        key=lambda r: (r.task.completed_at if r.task and r.task.completed_at else r.updated_at),
    )
    for req in completed_requests:
        completed_dt = (
            req.task.completed_at if req.task and req.task.completed_at else req.updated_at
        )
        month_key = completed_dt.strftime("%Y-%m")
        monthly_map[month_key] = monthly_map.get(month_key, 0) + 1

    monthly_labels = [
        datetime.strptime(k, "%Y-%m").strftime("%b %Y") for k in monthly_map.keys()
    ]
    monthly_values = list(monthly_map.values())

    return {
        "status_counts": status_counts,
        "category_counts": category_counts,
        "dustbin_priority_counts": dustbin_priority_counts,
        "monthly_labels": monthly_labels,
        "monthly_values": monthly_values,
        "has_requests": len(all_requests) > 0,
        "has_dustbins": len(all_dustbins) > 0,
        "has_completed": len(completed_requests) > 0,
    }


@admin_bp.route("/dashboard")
@role_required("admin")
def dashboard():
    total_citizens = User.query.filter_by(role="citizen").count()
    total_workers = User.query.filter_by(role="worker").count()
    all_dustbins = Dustbin.query.order_by(Dustbin.fill_level.desc()).all()
    critical_dustbins = [b for b in all_dustbins if b.is_critical]

    pending_requests_count = CollectionRequest.query.filter_by(status="Pending").count()
    assigned_requests_count = CollectionRequest.query.filter_by(status="Assigned").count()
    in_progress_count = CollectionRequest.query.filter_by(status="In Progress").count()
    completed_requests_count = CollectionRequest.query.filter_by(status="Completed").count()

    active_queue = sorted(
        CollectionRequest.query.filter(
            CollectionRequest.status.in_(ACTIVE_REQUEST_STATUSES)
        ).all(),
        key=priority_sort_key,
    )[:8]

    active_workers = (
        User.query.filter_by(role="worker", is_active=True)
        .order_by(User.full_name.asc())
        .all()
    )
    analytics = build_analytics_data()

    stats = {
        "total_citizens": total_citizens,
        "total_workers": total_workers,
        "total_dustbins": len(all_dustbins),
        "pending_requests": pending_requests_count,
        "assigned_requests": assigned_requests_count,
        "in_progress_requests": in_progress_count,
        "completed_requests": completed_requests_count,
        "critical_dustbins": len(critical_dustbins),
    }

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        critical_dustbins=critical_dustbins,
        active_queue=active_queue,
        active_workers=active_workers,
        analytics=analytics,
    )


@admin_bp.route("/dustbins", methods=["GET", "POST"])
@role_required("admin")
def manage_dustbins():
    form = DustbinForm()
    if form.validate_on_submit():
        code = form.bin_code.data.strip().upper()
        if Dustbin.query.filter_by(bin_code=code).first():
            flash(f"Dustbin with code '{code}' already exists.", "danger")
        else:
            try:
                level = validate_fill_level(form.fill_level.data)
                dustbin = Dustbin(
                    bin_code=code,
                    location=form.location.data.strip(),
                    area=form.area.data.strip(),
                    waste_type=form.waste_type.data,
                    fill_level=level,
                )
                db.session.add(dustbin)
                db.session.commit()
                flash(f"Dustbin {code} added successfully.", "success")
                return redirect(url_for("admin.manage_dustbins"))
            except ValueError as exc:
                flash(str(exc), "danger")

    dustbins = sorted(
        Dustbin.query.all(),
        key=lambda b: (-b.fill_level, b.bin_code),
    )
    active_workers = (
        User.query.filter_by(role="worker", is_active=True)
        .order_by(User.full_name.asc())
        .all()
    )
    return render_template(
        "admin/dustbins.html",
        form=form,
        dustbins=dustbins,
        active_workers=active_workers,
        waste_categories=WASTE_CATEGORIES,
    )


@admin_bp.route("/dustbins/<int:dustbin_id>/edit", methods=["POST"])
@role_required("admin")
def edit_dustbin(dustbin_id: int):
    dustbin = db.session.get(Dustbin, dustbin_id)
    if dustbin is None:
        abort(404)

    bin_code = request.form.get("bin_code", "").strip().upper()
    location = request.form.get("location", "").strip()
    area = request.form.get("area", "").strip()
    waste_type = request.form.get("waste_type", "").strip()
    raw_fill = request.form.get("fill_level", "")

    if not bin_code or not location or not area or waste_type not in WASTE_CATEGORIES:
        flash("Please provide valid dustbin details.", "danger")
        return redirect(url_for("admin.manage_dustbins"))

    duplicate = Dustbin.query.filter(
        Dustbin.bin_code == bin_code, Dustbin.id != dustbin.id
    ).first()
    if duplicate:
        flash(f"Another dustbin already uses code '{bin_code}'.", "danger")
        return redirect(url_for("admin.manage_dustbins"))

    try:
        level = validate_fill_level(raw_fill)
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("admin.manage_dustbins"))

    dustbin.bin_code = bin_code
    dustbin.location = location
    dustbin.area = area
    dustbin.waste_type = waste_type
    dustbin.fill_level = level
    dustbin.updated_at = utcnow()

    # Keep active linked collection request priority synchronized
    active_req = dustbin.active_request()
    if active_req is not None:
        active_req.priority = dustbin.priority
        active_req.updated_at = utcnow()

    db.session.commit()
    flash(
        f"Dustbin {dustbin.bin_code} updated ({dustbin.fill_level}% - {dustbin.priority}).",
        "success",
    )
    return redirect(url_for("admin.manage_dustbins"))


@admin_bp.route("/dustbins/<int:dustbin_id>/fill", methods=["POST"])
@role_required("admin")
def update_fill_level(dustbin_id: int):
    dustbin = db.session.get(Dustbin, dustbin_id)
    if dustbin is None:
        abort(404)

    raw_fill = request.form.get("fill_level", "")
    try:
        level = validate_fill_level(raw_fill)
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("admin.manage_dustbins"))

    dustbin.fill_level = level
    dustbin.updated_at = utcnow()

    active_req = dustbin.active_request()
    if active_req is not None:
        active_req.priority = dustbin.priority
        active_req.updated_at = utcnow()

    db.session.commit()
    flash(
        f"Simulated fill level for {dustbin.bin_code} updated to {dustbin.fill_level}% ({dustbin.priority} priority).",
        "success",
    )
    return redirect(url_for("admin.manage_dustbins"))


@admin_bp.route("/dustbins/<int:dustbin_id>/delete", methods=["POST"])
@role_required("admin")
def delete_dustbin(dustbin_id: int):
    dustbin = db.session.get(Dustbin, dustbin_id)
    if dustbin is None:
        abort(404)

    if not dustbin.can_delete():
        flash(
            f"Cannot delete dustbin {dustbin.bin_code} because it is referenced by existing collection requests.",
            "danger",
        )
        return redirect(url_for("admin.manage_dustbins"))

    code = dustbin.bin_code
    db.session.delete(dustbin)
    db.session.commit()
    flash(f"Dustbin {code} deleted successfully.", "info")
    return redirect(url_for("admin.manage_dustbins"))


@admin_bp.route("/dustbins/<int:dustbin_id>/create-task", methods=["POST"])
@role_required("admin")
def create_dustbin_task(dustbin_id: int):
    dustbin = db.session.get(Dustbin, dustbin_id)
    if dustbin is None:
        abort(404)

    if dustbin.has_active_request():
        flash(
            f"Duplicate prevented: Dustbin {dustbin.bin_code} already has an active collection task.",
            "warning",
        )
        return redirect(request.referrer or url_for("admin.manage_dustbins"))

    worker_id_raw = request.form.get("worker_id", "").strip()
    worker = None
    if worker_id_raw:
        try:
            worker = db.session.get(User, int(worker_id_raw))
        except ValueError:
            worker = None
        if worker is None or worker.role != "worker" or not worker.is_active:
            flash("Selected worker is invalid or inactive.", "danger")
            return redirect(request.referrer or url_for("admin.manage_dustbins"))

    collection_req = CollectionRequest(
        citizen_id=None,
        dustbin_id=dustbin.id,
        requester_name="System Monitor",
        contact_number="N/A",
        address=dustbin.location,
        area=dustbin.area,
        waste_type=dustbin.waste_type,
        description=f"Automated dustbin collection task for {dustbin.bin_code} (Fill level: {dustbin.fill_level}%).",
        preferred_date=date.today(),
        priority=dustbin.priority,
        status="Pending",
    )
    db.session.add(collection_req)
    db.session.flush()

    if worker is not None:
        collection_req.transition_to("Assigned")
        task = CollectionTask(request_id=collection_req.id, worker_id=worker.id)
        db.session.add(task)
        db.session.commit()
        flash(
            f"Collection task created for {dustbin.bin_code} and assigned to {worker.full_name}.",
            "success",
        )
    else:
        db.session.commit()
        flash(
            f"Pending collection task created for {dustbin.bin_code} ({dustbin.priority} priority).",
            "success",
        )

    return redirect(request.referrer or url_for("admin.manage_dustbins"))


@admin_bp.route("/users", methods=["GET", "POST"])
@role_required("admin")
def manage_users():
    form = WorkerForm()
    if form.validate_on_submit():
        normalized_email = form.email.data.strip().lower()
        if User.query.filter_by(email=normalized_email).first():
            flash("A user with this email address already exists.", "danger")
        else:
            worker = User(
                full_name=form.full_name.data.strip(),
                email=normalized_email,
                phone=form.phone.data.strip(),
                address=form.address.data.strip(),
                role="worker",
                is_active=form.is_active.data,
            )
            worker.set_password(form.password.data)
            db.session.add(worker)
            db.session.commit()
            flash(f"Worker account '{worker.full_name}' created.", "success")
            return redirect(url_for("admin.manage_users"))

    role_filter = request.args.get("role", "").strip()
    query = User.query
    if role_filter in ("citizen", "worker", "admin"):
        query = query.filter_by(role=role_filter)

    users = query.order_by(User.created_at.desc()).all()
    return render_template(
        "admin/users.html",
        form=form,
        users=users,
        role_filter=role_filter,
    )


@admin_bp.route("/users/<int:user_id>/edit", methods=["POST"])
@role_required("admin")
def edit_worker(user_id: int):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)

    if user.role != "worker":
        flash("Only worker accounts can be edited from this action.", "warning")
        return redirect(url_for("admin.manage_users"))

    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()
    address = request.form.get("address", "").strip()
    if not full_name or not phone or not address:
        flash("All worker profile fields are required.", "danger")
        return redirect(url_for("admin.manage_users"))

    user.full_name = full_name
    user.phone = phone
    user.address = address
    db.session.commit()
    flash(f"Worker '{user.full_name}' updated successfully.", "success")
    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/users/<int:user_id>/toggle-active", methods=["POST"])
@role_required("admin")
def toggle_user_status(user_id: int):
    from flask_login import current_user

    user = db.session.get(User, user_id)
    if user is None:
        abort(404)

    if user.id == current_user.id:
        flash("You cannot deactivate your own administrator account.", "warning")
        return redirect(url_for("admin.manage_users"))

    user.is_active = not user.is_active
    db.session.commit()
    state_label = "activated" if user.is_active else "deactivated"
    flash(f"User '{user.full_name}' has been {state_label}.", "info")
    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/requests")
@role_required("admin")
def manage_requests():
    query, filters = _filter_requests_query()
    requests_data = sorted(query.all(), key=priority_sort_key)

    active_workers = (
        User.query.filter_by(role="worker", is_active=True)
        .order_by(User.full_name.asc())
        .all()
    )
    areas = sorted(
        {
            row[0]
            for row in db.session.query(CollectionRequest.area).distinct().all()
            if row[0]
        }
    )

    return render_template(
        "admin/requests.html",
        requests_data=requests_data,
        active_workers=active_workers,
        filters=filters,
        statuses=REQUEST_STATUSES,
        priorities=PRIORITY_LEVELS,
        waste_categories=WASTE_CATEGORIES,
        areas=areas,
    )


@admin_bp.route("/requests/<int:request_id>/assign", methods=["POST"])
@role_required("admin")
def assign_request(request_id: int):
    collection_req = db.session.get(CollectionRequest, request_id)
    if collection_req is None:
        abort(404)

    worker_id_raw = request.form.get("worker_id", "").strip()
    try:
        worker_id = int(worker_id_raw)
    except ValueError:
        flash("Please select a valid worker.", "danger")
        return redirect(request.referrer or url_for("admin.manage_requests"))

    worker = db.session.get(User, worker_id)
    if worker is None or worker.role != "worker" or not worker.is_active:
        flash("Selected worker is invalid or inactive.", "danger")
        return redirect(request.referrer or url_for("admin.manage_requests"))

    try:
        collection_req.transition_to("Assigned")
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(request.referrer or url_for("admin.manage_requests"))

    if collection_req.task is not None:
        collection_req.task.worker_id = worker.id
        collection_req.task.assigned_at = utcnow()
    else:
        task = CollectionTask(request_id=collection_req.id, worker_id=worker.id)
        db.session.add(task)

    db.session.commit()
    flash(
        f"Request #{collection_req.id} assigned to {worker.full_name}.",
        "success",
    )
    return redirect(request.referrer or url_for("admin.manage_requests"))


@admin_bp.route("/requests/<int:request_id>/cancel", methods=["POST"])
@role_required("admin")
def cancel_request(request_id: int):
    collection_req = db.session.get(CollectionRequest, request_id)
    if collection_req is None:
        abort(404)

    try:
        collection_req.transition_to("Cancelled")
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(request.referrer or url_for("admin.manage_requests"))

    db.session.commit()
    flash(f"Request #{collection_req.id} has been cancelled.", "info")
    return redirect(request.referrer or url_for("admin.manage_requests"))


@admin_bp.route("/reports")
@role_required("admin")
def reports():
    query, filters = _filter_requests_query()
    history_records = query.order_by(CollectionRequest.created_at.desc()).all()
    analytics = build_analytics_data()

    areas = sorted(
        {
            row[0]
            for row in db.session.query(CollectionRequest.area).distinct().all()
            if row[0]
        }
    )

    return render_template(
        "admin/reports.html",
        history_records=history_records,
        filters=filters,
        analytics=analytics,
        statuses=REQUEST_STATUSES,
        priorities=PRIORITY_LEVELS,
        waste_categories=WASTE_CATEGORIES,
        areas=areas,
    )


@admin_bp.route("/reports/export")
@role_required("admin")
def export_reports_csv():
    query, _filters = _filter_requests_query()
    records = query.order_by(CollectionRequest.created_at.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Request ID",
            "Source Type",
            "Citizen / Requester",
            "Dustbin Code",
            "Address",
            "Area",
            "Waste Type",
            "Priority",
            "Status",
            "Assigned Worker",
            "Preferred Date",
            "Created At",
            "Completed At",
            "Remarks",
        ]
    )

    for req in records:
        requester = (
            req.citizen.full_name
            if req.citizen
            else (req.requester_name or "System Monitor")
        )
        bin_code = req.dustbin.bin_code if req.dustbin else "-"
        worker_name = req.task.worker.full_name if req.task and req.task.worker else "-"
        completed_at = (
            req.task.completed_at.strftime("%Y-%m-%d %H:%M")
            if req.task and req.task.completed_at
            else "-"
        )
        remarks = req.task.remarks if req.task and req.task.remarks else ""
        writer.writerow(
            [
                req.id,
                req.request_type_label,
                requester,
                bin_code,
                req.address,
                req.area,
                req.waste_type,
                req.priority,
                req.status,
                worker_name,
                req.preferred_date.strftime("%Y-%m-%d") if req.preferred_date else "-",
                req.created_at.strftime("%Y-%m-%d %H:%M"),
                completed_at,
                remarks,
            ]
        )

    csv_data = output.getvalue()
    output.close()

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=waste_collection_report.csv"
        },
    )
