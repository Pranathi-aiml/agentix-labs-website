"""Portfolio project API routes (public listing, admin CRUD, and image uploads)."""

import uuid
from pathlib import Path
from flask import Blueprint, current_app, jsonify, request
from sqlalchemy.exc import SQLAlchemyError

from config import UPLOAD_DIR
from database import db
from models import PortfolioProject
from routes.admin import admin_api_required, csrf_api_required

projects_bp = Blueprint("projects", __name__)

DEFAULT_PROJECT_IMAGES = {
    "Website": "images/preview-website.svg",
    "Landing Page": "images/preview-website.svg",
    "AI Solution": "images/preview-ai.svg",
    "Digital Marketing": "images/preview-automation.svg",
    "Automation": "images/preview-automation.svg",
}


def validate_project_payload(data, allowed_statuses):
    """Validate and normalize portfolio project create/update payloads."""
    errors = {}
    title = (data.get("title") or "").strip()
    category = (data.get("category") or "").strip()
    description = (data.get("description") or "").strip()
    technologies = (data.get("technologies") or "").strip()
    project_url = (data.get("project_url") or "").strip()
    image_url = (data.get("image_url") or "").strip()
    status = (data.get("status") or "demonstration").strip()
    is_published = bool(data.get("is_published", True))

    if len(title) < 2 or len(title) > 140:
        errors["title"] = "Project title must be between 2 and 140 characters."

    if len(category) < 2 or len(category) > 60:
        errors["category"] = "Category must be between 2 and 60 characters."

    if len(description) < 10 or len(description) > 2000:
        errors["description"] = "Description must be at least 10 characters."

    if status not in allowed_statuses:
        errors["status"] = "Invalid project status."

    if project_url and not (
        project_url.startswith("https://")
        or project_url.startswith("http://")
        or project_url.startswith("/")
    ):
        errors["project_url"] = "Project URL must start with http://, https://, or /."

    if not image_url:
        image_url = DEFAULT_PROJECT_IMAGES.get(category, "images/preview-website.svg")

    cleaned = {
        "title": title,
        "category": category,
        "description": description,
        "technologies": technologies,
        "image_url": image_url,
        "project_url": project_url,
        "status": status,
        "is_published": is_published,
    }
    return cleaned, errors


@projects_bp.route("/api/projects", methods=["GET"])
def list_public_projects():
    """Return published portfolio projects for the public Our Work and Home pages."""
    projects = (
        PortfolioProject.query.filter_by(is_published=True)
        .order_by(PortfolioProject.created_at.desc(), PortfolioProject.id.desc())
        .all()
    )
    return jsonify({"ok": True, "projects": [p.to_dict() for p in projects]})


@projects_bp.route("/api/admin/projects", methods=["GET"])
@admin_api_required
def list_all_projects():
    """Return all portfolio projects for the admin dashboard."""
    projects = PortfolioProject.query.order_by(
        PortfolioProject.created_at.desc(),
        PortfolioProject.id.desc(),
    ).all()
    return jsonify({"ok": True, "projects": [p.to_dict() for p in projects]})


@projects_bp.route("/api/admin/projects", methods=["POST"])
@admin_api_required
@csrf_api_required
def create_project():
    """Create a new portfolio project."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"ok": False, "error": "Invalid JSON payload."}), 400

    cleaned, errors = validate_project_payload(
        payload,
        current_app.config["ALLOWED_PROJECT_STATUSES"],
    )
    if errors:
        return jsonify({"ok": False, "error": "Validation failed.", "errors": errors}), 400

    project = PortfolioProject(**cleaned)
    try:
        db.session.add(project)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Failed to save project."}), 500

    return jsonify({"ok": True, "project": project.to_dict()}), 201


@projects_bp.route("/api/admin/projects/<int:project_id>", methods=["PUT"])
@admin_api_required
@csrf_api_required
def update_project(project_id):
    """Update an existing portfolio project."""
    project = db.session.get(PortfolioProject, project_id)
    if project is None:
        return jsonify({"ok": False, "error": "Project not found."}), 404

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"ok": False, "error": "Invalid JSON payload."}), 400

    cleaned, errors = validate_project_payload(
        payload,
        current_app.config["ALLOWED_PROJECT_STATUSES"],
    )
    if errors:
        return jsonify({"ok": False, "error": "Validation failed.", "errors": errors}), 400

    for key, value in cleaned.items():
        setattr(project, key, value)

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Failed to update project."}), 500

    return jsonify({"ok": True, "project": project.to_dict()})


@projects_bp.route("/api/admin/projects/<int:project_id>", methods=["PATCH"])
@admin_api_required
@csrf_api_required
def toggle_project_publish(project_id):
    """Publish, unpublish, or update status of a portfolio project."""
    project = db.session.get(PortfolioProject, project_id)
    if project is None:
        return jsonify({"ok": False, "error": "Project not found."}), 404

    payload = request.get_json(silent=True) or {}
    if "is_published" in payload:
        project.is_published = bool(payload["is_published"])
    if "status" in payload:
        new_status = (payload.get("status") or "").strip()
        if new_status not in current_app.config["ALLOWED_PROJECT_STATUSES"]:
            return jsonify({"ok": False, "error": "Invalid project status."}), 400
        project.status = new_status

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Failed to update project."}), 500

    return jsonify({"ok": True, "project": project.to_dict()})


@projects_bp.route("/api/admin/projects/<int:project_id>", methods=["DELETE"])
@admin_api_required
@csrf_api_required
def delete_project(project_id):
    """Delete a portfolio project."""
    project = db.session.get(PortfolioProject, project_id)
    if project is None:
        return jsonify({"ok": False, "error": "Project not found."}), 404

    try:
        db.session.delete(project)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Failed to delete project."}), 500

    return jsonify({"ok": True, "deleted_id": project_id})


@projects_bp.route("/api/admin/upload", methods=["POST"])
@admin_api_required
@csrf_api_required
def upload_image():
    """Upload an image file for portfolio projects or client photos."""
    file = request.files.get("image")
    if file is None or not file.filename:
        return jsonify({"ok": False, "error": "Please select an image file to upload."}), 400

    ext = Path(file.filename).suffix.lower()
    if ext not in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]:
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "Unsupported image type. Allowed: PNG, JPG, JPEG, WEBP, SVG.",
                }
            ),
            400,
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}{ext}"
    dest = UPLOAD_DIR / safe_name
    file.save(dest)

    return jsonify({"ok": True, "url": f"images/uploads/{safe_name}"}), 201
