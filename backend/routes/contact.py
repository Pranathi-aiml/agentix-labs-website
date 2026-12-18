"""Public contact enquiry API routes with spam protection and Supabase/SQLite persistence."""

import hashlib
import re
import time
from collections import defaultdict, deque
from flask import Blueprint, current_app, jsonify, request
from sqlalchemy.exc import SQLAlchemyError

from database import db
from models import Enquiry
from supabase_client import SupabaseError, get_supabase_client

contact_bp = Blueprint("contact", __name__)

EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
PHONE_CHARS_REGEX = re.compile(r"^[+()\d\s-]+$")

# In-memory rate limiting & duplicate submission protection
_RATE_WINDOW_SECONDS = 600
_MAX_SUBMISSIONS_PER_WINDOW = 5
_DUPLICATE_COOLDOWN_SECONDS = 60
_ip_submissions = defaultdict(deque)
_recent_fingerprints = {}


def _check_spam_and_rate_limit(payload, client_ip):
    """Reject honeypot bots, rapid repeated submissions, and duplicate payloads."""
    if current_app.config.get("TESTING"):
        return None

    # Hidden honeypot field must stay empty
    if (payload.get("website_hp") or "").strip():
        return ("Unable to process submission.", 400)

    now = time.time()
    window = _ip_submissions[client_ip]
    while window and now - window[0] > _RATE_WINDOW_SECONDS:
        window.popleft()

    if len(window) >= _MAX_SUBMISSIONS_PER_WINDOW:
        return ("Too many enquiries submitted recently. Please wait a few minutes before trying again.", 429)

    fingerprint_raw = "|".join(
        [
            (payload.get("email") or "").strip().lower(),
            (payload.get("subject") or "").strip().lower(),
            (payload.get("message") or "").strip().lower(),
        ]
    )
    fp = hashlib.sha256(fingerprint_raw.encode("utf-8")).hexdigest()
    last_ts = _recent_fingerprints.get(fp)
    if last_ts and (now - last_ts) < _DUPLICATE_COOLDOWN_SECONDS:
        return ("Duplicate submission detected. Your enquiry was already received.", 429)

    return None


def _record_submission(payload, client_ip):
    if current_app.config.get("TESTING"):
        return
    now = time.time()
    _ip_submissions[client_ip].append(now)
    fingerprint_raw = "|".join(
        [
            (payload.get("email") or "").strip().lower(),
            (payload.get("subject") or "").strip().lower(),
            (payload.get("message") or "").strip().lower(),
        ]
    )
    fp = hashlib.sha256(fingerprint_raw.encode("utf-8")).hexdigest()
    _recent_fingerprints[fp] = now


def validate_enquiry_payload(data, allowed_services):
    """Validate incoming enquiry fields and return a dict of field errors."""
    errors = {}
    name = (data.get("name") or data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip()
    phone = (data.get("phone") or "").strip()
    subject = (data.get("subject") or "").strip()
    service = (data.get("service") or "").strip() or "other"
    message = (data.get("message") or "").strip()

    if len(name) < 2 or len(name) > 120:
        errors["name"] = "Please enter your full name (2 to 120 characters)."

    if not EMAIL_REGEX.match(email) or len(email) > 160:
        errors["email"] = "Please enter a valid email address."

    digits_only = re.sub(r"\D", "", phone)
    if not PHONE_CHARS_REGEX.match(phone) or not (8 <= len(digits_only) <= 15):
        errors["phone"] = "Please enter a valid phone number (8 to 15 digits)."

    if len(subject) < 2 or len(subject) > 180:
        errors["subject"] = "Please enter a subject (2 to 180 characters)."

    if service not in allowed_services:
        errors["service"] = "Please select a valid service."

    if len(message) < 10 or len(message) > 3000:
        errors["message"] = "Please enter at least 10 characters about your requirement."

    cleaned = {
        "name": name,
        "email": email,
        "phone": phone,
        "subject": subject,
        "service": service,
        "message": message,
    }
    return cleaned, errors


@contact_bp.route("/api/contact", methods=["POST"])
def submit_enquiry():
    """Validate and save a visitor enquiry into Supabase (when configured) or SQLite."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"ok": False, "error": "Invalid JSON request payload."}), 400

    client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "local").split(",")[0].strip()
    spam_err = _check_spam_and_rate_limit(payload, client_ip)
    if spam_err:
        return jsonify({"ok": False, "error": spam_err[0]}), spam_err[1]

    cleaned, errors = validate_enquiry_payload(
        payload,
        current_app.config["ALLOWED_SERVICES"],
    )
    if errors:
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "Please fix the highlighted fields and try again.",
                    "errors": errors,
                }
            ),
            400,
        )

    sb = get_supabase_client(current_app)
    if sb.auth_configured:
        try:
            saved_row = sb.insert_contact_enquiry(
                {
                    "full_name": cleaned["name"],
                    "email": cleaned["email"],
                    "phone": cleaned["phone"],
                    "subject": cleaned["subject"],
                    "service": cleaned["service"],
                    "message": cleaned["message"],
                    "status": "new",
                }
            )
            _record_submission(payload, client_ip)
            return (
                jsonify(
                    {
                        "ok": True,
                        "storage": "supabase",
                        "message": "Thank you! Your enquiry has been saved securely. Our team will contact you soon.",
                        "enquiry": saved_row,
                    }
                ),
                201,
            )
        except SupabaseError as exc:
            return (
                jsonify(
                    {
                        "ok": False,
                        "error": f"Unable to save enquiry to Supabase: {exc.message}",
                    }
                ),
                502,
            )

    enquiry = Enquiry(
        name=cleaned["name"],
        email=cleaned["email"],
        phone=cleaned["phone"],
        subject=cleaned["subject"],
        service=cleaned["service"],
        message=cleaned["message"],
        status="new",
    )

    try:
        db.session.add(enquiry)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "Unable to save your enquiry right now. Please try again shortly.",
                }
            ),
            500,
        )

    _record_submission(payload, client_ip)
    return (
        jsonify(
            {
                "ok": True,
                "storage": "sqlite",
                "message": "Thank you! Your enquiry has been saved. Our team will get back to you soon.",
                "enquiry": {
                    "id": enquiry.id,
                    "subject": enquiry.subject,
                    "service": enquiry.service,
                    "status": enquiry.status,
                    "created_at": enquiry.created_at.isoformat() if enquiry.created_at else None,
                },
            }
        ),
        201,
    )
