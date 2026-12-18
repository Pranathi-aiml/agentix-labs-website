"""Company branding settings API routes (public read + admin update + official logo assets)."""

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import SQLAlchemyError

from config import PROJECT_ROOT
from database import db
from models import SiteBranding
from routes.admin import admin_api_required, csrf_api_required

branding_bp = Blueprint("branding", __name__)


def resolve_brand_assets():
    """Return official Agentix Labs logo and favicon paths."""
    logo_rel = "images/agentix-labs-logo.png"
    logo_exists = (PROJECT_ROOT / logo_rel).exists()
    return {
        "logo_url": logo_rel,
        "logo_dark_url": logo_rel,
        "favicon_url": logo_rel,
        "official_logo_present": logo_exists,
    }


def _get_or_create_branding():
    """Return the singleton SiteBranding record."""
    record = SiteBranding.query.first()
    if record is None:
        record = SiteBranding(company_name="AGENTIX LABS", tagline="Powering with AI.")
        db.session.add(record)
        db.session.commit()
    return record


@branding_bp.route("/api/branding", methods=["GET"])
def get_public_branding():
    """Return public branding, logo asset URLs, and contact settings."""
    record = _get_or_create_branding()
    data = record.to_dict()
    data.update(resolve_brand_assets())
    return jsonify({"ok": True, "branding": data})


@branding_bp.route("/api/admin/branding", methods=["GET"])
@admin_api_required
def get_admin_branding():
    """Return branding settings for the admin dashboard."""
    record = _get_or_create_branding()
    data = record.to_dict()
    data.update(resolve_brand_assets())
    return jsonify({"ok": True, "branding": data})


@branding_bp.route("/api/admin/branding", methods=["PUT"])
@admin_api_required
@csrf_api_required
def update_branding():
    """Update public company branding and contact settings."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"ok": False, "error": "Invalid JSON payload."}), 400

    company_name = (payload.get("company_name") or "").strip()
    tagline = (payload.get("tagline") or "").strip()
    contact_email = (payload.get("contact_email") or "").strip()
    contact_phone = (payload.get("contact_phone") or "").strip()
    office_address = (payload.get("office_address") or "").strip()
    linkedin_url = (payload.get("linkedin_url") or "").strip()
    instagram_url = (payload.get("instagram_url") or "").strip()
    x_url = (payload.get("x_url") or "").strip()

    errors = {}
    if len(company_name) < 2 or len(company_name) > 120:
        errors["company_name"] = "Company name must be between 2 and 120 characters."
    if len(tagline) < 4 or len(tagline) > 220:
        errors["tagline"] = "Tagline must be between 4 and 220 characters."
    if len(contact_email) < 5 or "@" not in contact_email or len(contact_email) > 160:
        errors["contact_email"] = "Please enter a valid public contact email."
    if len(contact_phone) < 5 or len(contact_phone) > 40:
        errors["contact_phone"] = "Please enter a valid contact phone number."
    for key, val in [("linkedin_url", linkedin_url), ("instagram_url", instagram_url), ("x_url", x_url)]:
        if val and not (val.startswith("https://") or val.startswith("http://")):
            errors[key] = "Social URLs must start with http:// or https://."

    if errors:
        return jsonify({"ok": False, "error": "Validation failed.", "errors": errors}), 400

    record = _get_or_create_branding()
    record.company_name = company_name
    record.tagline = tagline
    record.contact_email = contact_email
    record.contact_phone = contact_phone
    record.office_address = office_address or "Karimnagar, Telangana, India"
    record.linkedin_url = linkedin_url
    record.instagram_url = instagram_url
    record.x_url = x_url

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Failed to save branding settings."}), 500

    return jsonify({"ok": True, "branding": record.to_dict()})
