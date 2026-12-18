"""Main Flask application for the Agentix Labs full-stack website."""

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from flask import Flask, jsonify, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config, INSTANCE_DIR, PROJECT_ROOT
from database import db, get_database_status, init_db
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.branding import branding_bp, resolve_brand_assets
from routes.contact import contact_bp
from routes.projects import projects_bp
from routes.testimonials import testimonials_bp


def create_app(config_class=Config):
    """Application factory configured to serve both frontend pages and REST APIs."""
    app = Flask(
        __name__,
        template_folder=str(BACKEND_DIR / "templates"),
        instance_path=str(INSTANCE_DIR),
        static_folder=None,
    )
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)
    app.config.from_object(config_class)

    db.init_app(app)
    init_db(app)

    app.register_blueprint(contact_bp)
    app.register_blueprint(projects_bp)
    app.register_blueprint(testimonials_bp)
    app.register_blueprint(branding_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_brand_assets():
        return {"brand_assets": resolve_brand_assets()}

    # ---------- Frontend HTML Pages ----------
    @app.route("/")
    @app.route("/index.html")
    def home_page():
        return send_from_directory(PROJECT_ROOT, "index.html")

    @app.route("/about")
    @app.route("/about.html")
    def about_page():
        return send_from_directory(PROJECT_ROOT, "about.html")

    @app.route("/services")
    @app.route("/services.html")
    def services_page():
        return send_from_directory(PROJECT_ROOT, "services.html")

    @app.route("/portfolio")
    @app.route("/portfolio.html")
    def portfolio_page():
        return send_from_directory(PROJECT_ROOT, "portfolio.html")

    @app.route("/contact")
    @app.route("/contact.html")
    def contact_page():
        return send_from_directory(PROJECT_ROOT, "contact.html")

    # ---------- Frontend Static Assets ----------
    @app.route("/style.css")
    def serve_css():
        return send_from_directory(PROJECT_ROOT, "style.css")

    @app.route("/script.js")
    def serve_js():
        return send_from_directory(PROJECT_ROOT, "script.js")

    @app.route("/images/<path:filename>")
    def serve_images(filename):
        return send_from_directory(PROJECT_ROOT / "images", filename)

    @app.route("/favicon.ico")
    def serve_favicon():
        return send_from_directory(PROJECT_ROOT / "images", "agentix-labs-logo.png", mimetype="image/png")

    @app.route("/api/health")
    def health_check():
        db_status = get_database_status(app, verify_connection=True)
        return jsonify({"ok": True, "status": "healthy", "database": db_status})

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port, debug=False)
