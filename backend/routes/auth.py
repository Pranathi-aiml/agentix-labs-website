"""User registration, login, email verification, and protected user dashboard routes."""

import hmac
import re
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
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from models import UserProfile
from supabase_client import SupabaseError, get_supabase_client

auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
PHONE_CHARS_REGEX = re.compile(r"^[+()\d\s-]+$")


def ensure_user_csrf():
    """Return the session CSRF token for user-facing auth/profile forms."""
    token = session.get("user_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["user_csrf_token"] = token
    return token


def is_valid_user_csrf(submitted):
    expected = session.get("user_csrf_token", "")
    if not expected or not submitted:
        return False
    return hmac.compare_digest(str(expected), str(submitted))


def user_page_required(view):
    """Redirect unauthenticated visitors away from protected user pages."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login_page"))
        return view(*args, **kwargs)
    return wrapped


def user_api_required(view):
    """Return 401 JSON for unauthenticated requests to protected user APIs."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"ok": False, "error": "Authentication required. Please sign in."}), 401
        return view(*args, **kwargs)
    return wrapped


def _validate_phone_optional(phone):
    cleaned = (phone or "").strip()
    if not cleaned:
        return "", None
    digits = re.sub(r"\D", "", cleaned)
    if not PHONE_CHARS_REGEX.match(cleaned) or not (8 <= len(digits) <= 15):
        return cleaned, "Please enter a valid phone number (8 to 15 digits) or leave it blank."
    return cleaned, None


@auth_bp.route("/register", methods=["GET"])
def register_page():
    if session.get("user_id"):
        return redirect(url_for("auth.dashboard_page"))
    sb = get_supabase_client(current_app)
    return render_template(
        "register.html",
        csrf_token=ensure_user_csrf(),
        supabase_configured=sb.auth_configured,
    )


@auth_bp.route("/login", methods=["GET"])
def login_page():
    if session.get("user_id"):
        return redirect(url_for("auth.dashboard_page"))
    sb = get_supabase_client(current_app)
    return render_template(
        "login.html",
        csrf_token=ensure_user_csrf(),
        supabase_configured=sb.auth_configured,
    )


@auth_bp.route("/auth/callback", methods=["GET"])
def auth_callback_page():
    """Landing view after clicking a Supabase email verification link."""
    return render_template("auth_callback.html")


@auth_bp.route("/dashboard", methods=["GET"])
@user_page_required
def dashboard_page():
    """Protected user dashboard."""
    sb = get_supabase_client(current_app)
    return render_template(
        "user_dashboard.html",
        csrf_token=ensure_user_csrf(),
        user_email=session.get("user_email", ""),
        supabase_configured=sb.auth_configured,
    )


@auth_bp.route("/logout", methods=["POST"])
def logout_form():
    if not is_valid_user_csrf(request.form.get("csrf_token", "")):
        return jsonify({"ok": False, "error": "Invalid CSRF token."}), 403
    _perform_logout()
    return redirect(url_for("auth.login_page"))


def _perform_logout():
    sb = get_supabase_client(current_app)
    access_token = session.get("supabase_access_token")
    if sb.auth_configured and access_token:
        try:
            sb.sign_out(access_token)
        except SupabaseError:
            pass
    for key in ("user_id", "user_email", "user_full_name", "user_role", "supabase_access_token", "supabase_refresh_token"):
        session.pop(key, None)


@auth_bp.route("/api/auth/session", methods=["GET"])
def auth_session_status():
    """Safe public session indicator for frontend navbar state."""
    return jsonify(
        {
            "ok": True,
            "authenticated": bool(session.get("user_id")),
            "user": (
                {
                    "id": session.get("user_id"),
                    "email": session.get("user_email"),
                    "full_name": session.get("user_full_name"),
                }
                if session.get("user_id")
                else None
            ),
        }
    )


@auth_bp.route("/api/auth/register", methods=["POST"])
def api_register():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"ok": False, "error": "Invalid JSON request payload."}), 400

    full_name = (payload.get("full_name") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    phone, phone_err = _validate_phone_optional(payload.get("phone"))
    password = payload.get("password") or ""
    confirm_password = payload.get("confirm_password") or ""

    errors = {}
    if len(full_name) < 2 or len(full_name) > 120:
        errors["full_name"] = "Please enter your full name (2 to 120 characters)."
    if not EMAIL_REGEX.match(email) or len(email) > 160:
        errors["email"] = "Please enter a valid email address."
    if phone_err:
        errors["phone"] = phone_err
    if len(password) < 8:
        errors["password"] = "Password must be at least 8 characters long."
    if password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."

    if errors:
        return jsonify({"ok": False, "error": "Please fix the highlighted fields.", "errors": errors}), 400

    sb = get_supabase_client(current_app)
    if sb.auth_configured:
        redirect_url = request.host_url.rstrip("/") + "/auth/callback"
        try:
            res = sb.sign_up(
                email=email,
                password=password,
                full_name=full_name,
                phone=phone,
                redirect_to=redirect_url,
            )
        except SupabaseError as exc:
            msg = exc.message or "Registration failed."
            status = 409 if "already" in msg.lower() else (exc.status_code if 400 <= exc.status_code < 500 else 502)
            return jsonify({"ok": False, "error": msg}), status

        user_obj = (res or {}).get("user") or res or {}
        user_id = user_obj.get("id")
        identities = user_obj.get("identities")
        if isinstance(identities, list) and len(identities) == 0:
            return jsonify({"ok": False, "error": "An account with this email is already registered."}), 409

        access_token = (res or {}).get("access_token")
        profile_payload = {
            "id": user_id,
            "full_name": full_name,
            "email": email,
            "phone": phone,
        }
        if user_id and access_token:
            try:
                sb.upsert_own_profile(profile_payload, access_token)
            except SupabaseError:
                pass
        elif user_id and sb.service_configured:
            try:
                sb.admin_upsert_profile(profile_payload)
            except SupabaseError:
                pass

        needs_verification = not bool(access_token)
        if access_token and user_id:
            session["user_id"] = user_id
            session["user_email"] = email
            session["user_full_name"] = full_name
            session["user_role"] = "user"
            session["supabase_access_token"] = access_token
            session["supabase_refresh_token"] = (res or {}).get("refresh_token") or ""
            ensure_user_csrf()

        return (
            jsonify(
                {
                    "ok": True,
                    "requires_verification": needs_verification,
                    "message": (
                        "Registration successful! Please check your email and click the verification link before signing in."
                        if needs_verification
                        else "Registration successful! Redirecting to your dashboard."
                    ),
                }
            ),
            201,
        )

    # Local SQLite fallback when Supabase credentials are not configured
    existing = UserProfile.query.filter_by(email=email).first()
    if existing is not None:
        return jsonify({"ok": False, "error": "An account with this email is already registered."}), 409

    profile = UserProfile(
        full_name=full_name,
        email=email,
        phone=phone,
        password_hash=generate_password_hash(password),
        email_verified=True,
        role="user",
    )
    try:
        db.session.add(profile)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Unable to register user right now."}), 500

    return (
        jsonify(
            {
                "ok": True,
                "requires_verification": False,
                "local_fallback": True,
                "message": "Account created in local development database (Supabase not configured yet). You can now sign in.",
            }
        ),
        201,
    )


@auth_bp.route("/api/auth/login", methods=["POST"])
def api_login():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"ok": False, "error": "Invalid JSON request payload."}), 400

    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""

    if not EMAIL_REGEX.match(email) or not password:
        return jsonify({"ok": False, "error": "Please enter a valid email and password."}), 400

    sb = get_supabase_client(current_app)
    if sb.auth_configured:
        try:
            res = sb.sign_in_with_password(email, password)
        except SupabaseError as exc:
            msg = exc.message or "Invalid email or password."
            needs_confirm = "confirm" in msg.lower() or "verified" in msg.lower()
            return (
                jsonify(
                    {
                        "ok": False,
                        "needs_verification": needs_confirm,
                        "error": (
                            "Please verify your email address before signing in."
                            if needs_confirm
                            else "Invalid email or password."
                        ),
                    }
                ),
                401,
            )

        user_obj = (res or {}).get("user") or {}
        access_token = (res or {}).get("access_token")
        user_id = user_obj.get("id")
        if not user_id or not access_token:
            return jsonify({"ok": False, "error": "Authentication failed."}), 401

        meta = user_obj.get("user_metadata") or {}
        full_name = meta.get("full_name") or email.split("@")[0]

        # Ensure RLS-protected profile exists for this authenticated user
        try:
            profile = sb.get_own_profile(user_id, access_token)
            if not profile:
                profile = sb.upsert_own_profile(
                    {
                        "id": user_id,
                        "full_name": full_name,
                        "email": email,
                        "phone": meta.get("phone") or "",
                    },
                    access_token,
                )
            if profile:
                full_name = profile.get("full_name") or full_name
        except SupabaseError:
            pass

        session["user_id"] = user_id
        session["user_email"] = email
        session["user_full_name"] = full_name
        session["user_role"] = "user"
        session["supabase_access_token"] = access_token
        session["supabase_refresh_token"] = (res or {}).get("refresh_token") or ""
        ensure_user_csrf()

        return jsonify({"ok": True, "redirect": "/dashboard"})

    # Local SQLite fallback
    user = UserProfile.query.filter_by(email=email).first()
    if user is None or not check_password_hash(user.password_hash, password):
        return jsonify({"ok": False, "error": "Invalid email or password."}), 401

    session["user_id"] = user.id
    session["user_email"] = user.email
    session["user_full_name"] = user.full_name
    session["user_role"] = user.role
    ensure_user_csrf()
    return jsonify({"ok": True, "redirect": "/dashboard"})


@auth_bp.route("/api/auth/resend-verification", methods=["POST"])
def api_resend_verification():
    sb = get_supabase_client(current_app)
    if not sb.auth_configured:
        return jsonify({"ok": False, "error": "Supabase Auth is not configured."}), 400

    payload = request.get_json(silent=True) or {}
    email = (payload.get("email") or "").strip().lower()
    if not EMAIL_REGEX.match(email):
        return jsonify({"ok": False, "error": "Please enter a valid email address."}), 400

    redirect_url = request.host_url.rstrip("/") + "/auth/callback"
    try:
        sb.resend_verification(email, redirect_to=redirect_url)
    except SupabaseError as exc:
        return jsonify({"ok": False, "error": exc.message}), 400

    return jsonify({"ok": True, "message": "Verification email sent. Please check your inbox."})


@auth_bp.route("/api/auth/forgot-password", methods=["POST"])
def api_forgot_password():
    payload = request.get_json(silent=True) or {}
    email = (payload.get("email") or "").strip().lower()
    if not EMAIL_REGEX.match(email):
        return jsonify({"ok": False, "error": "Please enter a valid email address."}), 400

    sb = get_supabase_client(current_app)
    if sb.auth_configured:
        redirect_url = request.host_url.rstrip("/") + "/auth/callback"
        try:
            sb.reset_password_for_email(email, redirect_to=redirect_url)
        except SupabaseError as exc:
            return jsonify({"ok": False, "error": exc.message}), 400
        return jsonify(
            {
                "ok": True,
                "message": "If an account exists for this email, a password reset link has been sent.",
            }
        )

    return jsonify(
        {
            "ok": True,
            "local_fallback": True,
            "message": "Supabase Auth is not configured in backend\\.env yet. Password reset emails are sent once Supabase credentials are added.",
        }
    )


@auth_bp.route("/api/auth/logout", methods=["POST"])
def api_logout():
    _perform_logout()
    return jsonify({"ok": True, "redirect": "/login"})


@auth_bp.route("/api/user/profile", methods=["GET"])
@user_api_required
def api_get_profile():
    user_id = session["user_id"]
    sb = get_supabase_client(current_app)

    if sb.auth_configured and session.get("supabase_access_token"):
        try:
            profile = sb.get_own_profile(user_id, session["supabase_access_token"])
            if not profile:
                return jsonify({"ok": False, "error": "Profile not found."}), 404
            return jsonify({"ok": True, "profile": profile, "source": "supabase"})
        except SupabaseError as exc:
            if exc.status_code == 401:
                _perform_logout()
            return jsonify({"ok": False, "error": exc.message}), exc.status_code

    profile = db.session.get(UserProfile, user_id)
    if profile is None:
        return jsonify({"ok": False, "error": "Profile not found."}), 404
    return jsonify({"ok": True, "profile": profile.to_dict(), "source": "sqlite"})


@auth_bp.route("/api/user/profile", methods=["PUT"])
@user_api_required
def api_update_profile():
    if not is_valid_user_csrf(request.headers.get("X-CSRF-Token", "")):
        return jsonify({"ok": False, "error": "Invalid or missing CSRF token."}), 403

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"ok": False, "error": "Invalid JSON payload."}), 400

    full_name = (payload.get("full_name") or "").strip()
    phone, phone_err = _validate_phone_optional(payload.get("phone"))

    errors = {}
    if len(full_name) < 2 or len(full_name) > 120:
        errors["full_name"] = "Full name must be between 2 and 120 characters."
    if phone_err:
        errors["phone"] = phone_err
    if errors:
        return jsonify({"ok": False, "error": "Validation failed.", "errors": errors}), 400

    user_id = session["user_id"]
    sb = get_supabase_client(current_app)

    if sb.auth_configured and session.get("supabase_access_token"):
        try:
            updated = sb.update_own_profile(
                user_id,
                {"full_name": full_name, "phone": phone},
                session["supabase_access_token"],
            )
            session["user_full_name"] = full_name
            return jsonify({"ok": True, "profile": updated, "message": "Profile updated in Supabase."})
        except SupabaseError as exc:
            return jsonify({"ok": False, "error": exc.message}), exc.status_code

    profile = db.session.get(UserProfile, user_id)
    if profile is None:
        return jsonify({"ok": False, "error": "Profile not found."}), 404
    profile.full_name = full_name
    profile.phone = phone
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Failed to update profile."}), 500

    session["user_full_name"] = full_name
    return jsonify({"ok": True, "profile": profile.to_dict(), "message": "Profile updated."})
