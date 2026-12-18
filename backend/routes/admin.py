"""Admin authentication, authorization, registered user management, and enquiry routes."""

import hmac
import secrets
from functools import wraps
from flask import (
    Blueprint,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import check_password_hash

from database import db
from models import AdminUser, Enquiry, UserProfile
from supabase_client import SupabaseError, get_supabase_client

admin_bp = Blueprint("admin", __name__)


def ensure_csrf_token():
    """Return the current session's CSRF token, creating one if absent."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def is_valid_csrf(submitted_token):
    """Verify submitted CSRF token against session token in constant time."""
    expected = session.get("csrf_token", "")
    if not expected or not submitted_token:
        return False
    return hmac.compare_digest(str(expected), str(submitted_token))


def admin_page_required(view):
    """Require an authenticated admin session for HTML admin pages."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_user_id"):
            return redirect(url_for("admin.login"))
        return view(*args, **kwargs)
    return wrapped


def admin_api_required(view):
    """Require an authenticated admin session for JSON API endpoints."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_user_id"):
            return jsonify({"ok": False, "error": "Admin authentication required."}), 401
        return view(*args, **kwargs)
    return wrapped


def csrf_api_required(view):
    """Require a valid X-CSRF-Token header for mutating admin API requests."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        token = request.headers.get("X-CSRF-Token", "")
        if not is_valid_csrf(token):
            return jsonify({"ok": False, "error": "Invalid or missing CSRF token."}), 403
        return view(*args, **kwargs)
    return wrapped


def _supabase_admin_guard(sb, action_desc):
    """Return a 503 response if Supabase is enabled without a server-side service role key."""
    if sb.auth_configured and not sb.service_configured:
        return (
            jsonify(
                {
                    "ok": False,
                    "error": f"SUPABASE_SERVICE_ROLE_KEY is required on the server to {action_desc}.",
                }
            ),
            503,
        )
    return None


@admin_bp.route("/admin/login", methods=["GET", "POST"])
def login():
    """Render and process administrator login."""
    if session.get("admin_user_id"):
        return redirect(url_for("admin.dashboard"))

    error = None
    if request.method == "POST":
        submitted_csrf = request.form.get("csrf_token", "")
        if not is_valid_csrf(submitted_csrf):
            error = "Your session expired. Please try signing in again."
            return render_template("admin_login.html", error=error, csrf_token=ensure_csrf_token()), 403

        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        user = AdminUser.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            session.clear()
            session["admin_user_id"] = user.id
            session["admin_username"] = user.username
            ensure_csrf_token()
            return redirect(url_for("admin.dashboard"))

        error = "Invalid username or password."
        return render_template("admin_login.html", error=error, csrf_token=ensure_csrf_token()), 401

    return render_template("admin_login.html", error=error, csrf_token=ensure_csrf_token())


@admin_bp.route("/admin/logout", methods=["POST"])
@admin_page_required
def logout():
    """Sign out the active administrator."""
    if not is_valid_csrf(request.form.get("csrf_token", "")):
        return jsonify({"ok": False, "error": "Invalid CSRF token."}), 403
    session.clear()
    return redirect(url_for("admin.login"))


@admin_bp.route("/admin/dashboard", methods=["GET"])
@admin_page_required
def dashboard():
    """Render the protected admin dashboard."""
    return render_template(
        "admin_dashboard.html",
        admin_username=session.get("admin_username", "admin"),
        csrf_token=ensure_csrf_token(),
        allowed_statuses=current_app.config["ALLOWED_ENQUIRY_STATUSES"],
        allowed_services=current_app.config["ALLOWED_SERVICES"],
        allowed_project_statuses=current_app.config["ALLOWED_PROJECT_STATUSES"],
    )


@admin_bp.route("/api/admin/enquiries", methods=["GET"])
@admin_api_required
def list_enquiries():
    """List, search, and filter customer enquiries from Supabase or SQLite."""
    q = (request.args.get("q") or "").strip()
    status_filter = (request.args.get("status") or "").strip()
    service_filter = (request.args.get("service") or "").strip()

    sb = get_supabase_client(current_app)
    guard_err = _supabase_admin_guard(sb, "read contact enquiries")
    if guard_err:
        return guard_err
    if sb.auth_configured and sb.service_configured:
        try:
            rows = sb.admin_list_enquiries(
                search=q,
                status=status_filter if status_filter in current_app.config["ALLOWED_ENQUIRY_STATUSES"] else "",
                service=service_filter if service_filter in current_app.config["ALLOWED_SERVICES"] else "",
            )
            all_rows = sb.admin_list_enquiries()
        except SupabaseError as exc:
            return jsonify({"ok": False, "error": exc.message}), exc.status_code

        counts = {s: 0 for s in current_app.config["ALLOWED_ENQUIRY_STATUSES"]}
        for row in all_rows:
            st = row.get("status")
            if st in counts:
                counts[st] += 1
        counts["total"] = len(all_rows)
        normalized = [
            {
                "id": r.get("id"),
                "name": r.get("full_name") or r.get("name") or "",
                "email": r.get("email") or "",
                "phone": r.get("phone") or "",
                "subject": r.get("subject") or "",
                "service": r.get("service") or "other",
                "message": r.get("message") or "",
                "status": r.get("status") or "new",
                "created_at": r.get("created_at"),
            }
            for r in rows
        ]
        return jsonify({"ok": True, "enquiries": normalized, "counts": counts, "source": "supabase"})

    query = Enquiry.query

    if status_filter and status_filter in current_app.config["ALLOWED_ENQUIRY_STATUSES"]:
        query = query.filter(Enquiry.status == status_filter)

    if service_filter and service_filter in current_app.config["ALLOWED_SERVICES"]:
        query = query.filter(Enquiry.service == service_filter)

    if q:
        pattern = f"%{q}%"
        query = query.filter(
            or_(
                Enquiry.name.ilike(pattern),
                Enquiry.email.ilike(pattern),
                Enquiry.phone.ilike(pattern),
                Enquiry.subject.ilike(pattern),
                Enquiry.message.ilike(pattern),
            )
        )

    enquiries = query.order_by(Enquiry.created_at.desc(), Enquiry.id.desc()).all()

    all_rows = Enquiry.query.with_entities(Enquiry.status).all()
    counts = {s: 0 for s in current_app.config["ALLOWED_ENQUIRY_STATUSES"]}
    for (row_status,) in all_rows:
        if row_status in counts:
            counts[row_status] += 1
    counts["total"] = len(all_rows)

    return jsonify(
        {
            "ok": True,
            "enquiries": [item.to_dict() for item in enquiries],
            "counts": counts,
            "source": "sqlite",
        }
    )


@admin_bp.route("/api/admin/enquiries/<int:enquiry_id>", methods=["PATCH"])
@admin_api_required
@csrf_api_required
def update_enquiry_status(enquiry_id):
    """Update the workflow status of an enquiry."""
    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip()
    if new_status not in current_app.config["ALLOWED_ENQUIRY_STATUSES"]:
        return jsonify({"ok": False, "error": "Invalid status value."}), 400

    sb = get_supabase_client(current_app)
    guard_err = _supabase_admin_guard(sb, "update enquiry status")
    if guard_err:
        return guard_err
    if sb.auth_configured and sb.service_configured:
        try:
            updated = sb.admin_update_enquiry_status(enquiry_id, new_status)
            if updated is None:
                return jsonify({"ok": False, "error": "Enquiry not found."}), 404
            return jsonify({"ok": True, "enquiry": updated})
        except SupabaseError as exc:
            return jsonify({"ok": False, "error": exc.message}), exc.status_code

    enquiry = db.session.get(Enquiry, enquiry_id)
    if enquiry is None:
        return jsonify({"ok": False, "error": "Enquiry not found."}), 404

    enquiry.status = new_status
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Failed to update enquiry status."}), 500

    return jsonify({"ok": True, "enquiry": enquiry.to_dict()})


@admin_bp.route("/api/admin/users", methods=["GET"])
@admin_api_required
def list_registered_users():
    """List registered user profiles for authorized administrators."""
    q = (request.args.get("q") or "").strip()
    sb = get_supabase_client(current_app)
    guard_err = _supabase_admin_guard(sb, "list registered users")
    if guard_err:
        return guard_err
    if sb.auth_configured and sb.service_configured:
        try:
            users = sb.admin_list_profiles(search=q)
            return jsonify({"ok": True, "users": users, "source": "supabase"})
        except SupabaseError as exc:
            return jsonify({"ok": False, "error": exc.message}), exc.status_code

    query = UserProfile.query
    if q:
        pattern = f"%{q}%"
        query = query.filter(
            or_(
                UserProfile.full_name.ilike(pattern),
                UserProfile.email.ilike(pattern),
                UserProfile.phone.ilike(pattern),
            )
        )
    users = query.order_by(UserProfile.created_at.desc()).all()
    return jsonify({"ok": True, "users": [u.to_dict() for u in users], "source": "sqlite"})


@admin_bp.route("/api/admin/users/<user_id>", methods=["PATCH"])
@admin_api_required
@csrf_api_required
def update_user_role(user_id):
    """Update a registered user's role ('user' or 'vip' / 'disabled') by admin."""
    data = request.get_json(silent=True) or {}
    role = (data.get("role") or "").strip()
    if role not in ("user", "verified_client", "suspended"):
        return jsonify({"ok": False, "error": "Invalid role value."}), 400

    sb = get_supabase_client(current_app)
    guard_err = _supabase_admin_guard(sb, "manage registered users")
    if guard_err:
        return guard_err
    if sb.auth_configured and sb.service_configured:
        try:
            updated = sb.admin_update_profile_role(user_id, role)
            if updated is None:
                return jsonify({"ok": False, "error": "User not found."}), 404
            return jsonify({"ok": True, "user": updated})
        except SupabaseError as exc:
            return jsonify({"ok": False, "error": exc.message}), exc.status_code

    user = db.session.get(UserProfile, user_id)
    if user is None:
        return jsonify({"ok": False, "error": "User not found."}), 404
    user.role = role
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Failed to update user."}), 500
    return jsonify({"ok": True, "user": user.to_dict()})
