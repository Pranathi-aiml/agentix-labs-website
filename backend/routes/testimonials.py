"""Client testimonial API routes (public approved+published listing + admin CRUD)."""

from datetime import date
from flask import Blueprint, jsonify, request
from sqlalchemy.exc import SQLAlchemyError

from database import db
from models import Testimonial
from routes.admin import admin_api_required, csrf_api_required

testimonials_bp = Blueprint("testimonials", __name__)


def validate_testimonial_payload(data):
    """Validate and normalize testimonial create/update payloads."""
    errors = {}
    client_name = (data.get("client_name") or "").strip()
    client_designation = (data.get("client_designation") or "").strip()
    company_name = (data.get("company_name") or "").strip()
    feedback = (data.get("feedback") or "").strip()
    client_photo_url = (data.get("client_photo_url") or "").strip()
    review_date = (data.get("review_date") or "").strip() or date.today().isoformat()
    is_approved = bool(data.get("is_approved", False))
    is_published = bool(data.get("is_published", False))

    try:
        rating = int(data.get("rating", 5))
    except (TypeError, ValueError):
        rating = 0

    if len(client_name) < 2 or len(client_name) > 120:
        errors["client_name"] = "Client name must be between 2 and 120 characters."

    if len(client_designation) > 120:
        errors["client_designation"] = "Designation must be 120 characters or fewer."

    if len(company_name) > 140:
        errors["company_name"] = "Company name must be 140 characters or fewer."

    if len(feedback) < 10 or len(feedback) > 1500:
        errors["feedback"] = "Client feedback must be at least 10 characters."

    if not (1 <= rating <= 5):
        errors["rating"] = "Rating must be between 1 and 5."

    if client_photo_url and not (
        client_photo_url.startswith("https://")
        or client_photo_url.startswith("http://")
        or client_photo_url.startswith("/")
        or client_photo_url.startswith("images/")
    ):
        errors["client_photo_url"] = "Client photo path must be a valid URL or images/ path."

    # Only approved reviews can be published publicly
    if is_published and not is_approved:
        errors["is_published"] = "Approve the review before publishing it publicly."

    cleaned = {
        "client_name": client_name,
        "client_designation": client_designation,
        "company_name": company_name,
        "feedback": feedback,
        "rating": rating,
        "client_photo_url": client_photo_url,
        "review_date": review_date[:32],
        "is_approved": is_approved,
        "is_published": is_published,
    }
    return cleaned, errors


@testimonials_bp.route("/api/testimonials", methods=["GET"])
def list_public_testimonials():
    """Return only approved and published testimonials."""
    items = (
        Testimonial.query.filter_by(is_approved=True, is_published=True)
        .order_by(Testimonial.review_date.desc(), Testimonial.id.desc())
        .all()
    )
    return jsonify({"ok": True, "testimonials": [t.to_dict() for t in items]})


@testimonials_bp.route("/api/admin/testimonials", methods=["GET"])
@admin_api_required
def list_all_testimonials():
    """Return all testimonials for admin review and management."""
    items = Testimonial.query.order_by(
        Testimonial.created_at.desc(),
        Testimonial.id.desc(),
    ).all()
    return jsonify({"ok": True, "testimonials": [t.to_dict() for t in items]})


@testimonials_bp.route("/api/admin/testimonials", methods=["POST"])
@admin_api_required
@csrf_api_required
def create_testimonial():
    """Create a client testimonial."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"ok": False, "error": "Invalid JSON payload."}), 400

    cleaned, errors = validate_testimonial_payload(payload)
    if errors:
        return jsonify({"ok": False, "error": "Validation failed.", "errors": errors}), 400

    item = Testimonial(**cleaned)
    try:
        db.session.add(item)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Failed to save testimonial."}), 500

    return jsonify({"ok": True, "testimonial": item.to_dict()}), 201


@testimonials_bp.route("/api/admin/testimonials/<int:testimonial_id>", methods=["PUT"])
@admin_api_required
@csrf_api_required
def update_testimonial(testimonial_id):
    """Update an existing testimonial."""
    item = db.session.get(Testimonial, testimonial_id)
    if item is None:
        return jsonify({"ok": False, "error": "Testimonial not found."}), 404

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"ok": False, "error": "Invalid JSON payload."}), 400

    cleaned, errors = validate_testimonial_payload(payload)
    if errors:
        return jsonify({"ok": False, "error": "Validation failed.", "errors": errors}), 400

    for key, value in cleaned.items():
        setattr(item, key, value)

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Failed to update testimonial."}), 500

    return jsonify({"ok": True, "testimonial": item.to_dict()})


@testimonials_bp.route("/api/admin/testimonials/<int:testimonial_id>", methods=["PATCH"])
@admin_api_required
@csrf_api_required
def patch_testimonial_status(testimonial_id):
    """Quickly approve/unapprove or publish/unpublish a testimonial."""
    item = db.session.get(Testimonial, testimonial_id)
    if item is None:
        return jsonify({"ok": False, "error": "Testimonial not found."}), 404

    payload = request.get_json(silent=True) or {}
    if "is_approved" in payload:
        item.is_approved = bool(payload["is_approved"])
        if not item.is_approved:
            item.is_published = False
    if "is_published" in payload:
        want_publish = bool(payload["is_published"])
        if want_publish and not item.is_approved:
            return jsonify({"ok": False, "error": "Approve the review before publishing it."}), 400
        item.is_published = want_publish

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Failed to update testimonial status."}), 500

    return jsonify({"ok": True, "testimonial": item.to_dict()})


@testimonials_bp.route("/api/admin/testimonials/<int:testimonial_id>", methods=["DELETE"])
@admin_api_required
@csrf_api_required
def delete_testimonial(testimonial_id):
    """Delete a testimonial."""
    item = db.session.get(Testimonial, testimonial_id)
    if item is None:
        return jsonify({"ok": False, "error": "Testimonial not found."}), 404

    try:
        db.session.delete(item)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Failed to delete testimonial."}), 500

    return jsonify({"ok": True, "deleted_id": testimonial_id})
