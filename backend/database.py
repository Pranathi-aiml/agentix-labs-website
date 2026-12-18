"""SQLAlchemy database instance, safe migrations, Supabase/SQLite diagnostics, and seeding."""

import shutil
from pathlib import Path
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.security import generate_password_hash

db = SQLAlchemy()


def get_database_status(app, verify_connection=False):
    """Return safe database and Supabase status details without exposing secrets."""
    supabase_url_set = bool(app.config.get("SUPABASE_URL"))
    supabase_anon_set = bool(app.config.get("SUPABASE_ANON_KEY"))
    supabase_service_set = bool(app.config.get("SUPABASE_SERVICE_ROLE_KEY"))
    db_uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    is_postgres = db_uri.startswith("postgresql")

    missing_supabase = []
    if not supabase_url_set:
        missing_supabase.append("SUPABASE_URL")
    if not supabase_anon_set:
        missing_supabase.append("SUPABASE_ANON_KEY")
    if not supabase_service_set:
        missing_supabase.append("SUPABASE_SERVICE_ROLE_KEY")

    status = {
        "backend": "supabase" if (supabase_url_set and supabase_anon_set) else ("postgresql" if is_postgres else "sqlite"),
        "supabase_configured": supabase_url_set and supabase_anon_set,
        "supabase_url_configured": supabase_url_set,
        "supabase_anon_key_configured": supabase_anon_set,
        "supabase_service_role_configured": supabase_service_set,
        "database_url_configured": is_postgres,
        "missing_supabase_vars": missing_supabase,
    }

    if verify_connection:
        try:
            with app.app_context():
                db.session.execute(text("SELECT 1"))
            status["local_db_connected"] = True
        except SQLAlchemyError as exc:
            status["local_db_connected"] = False
            status["local_db_error"] = str(exc.__class__.__name__)

        if supabase_url_set and supabase_anon_set:
            from supabase_client import get_supabase_client

            sb = get_supabase_client(app)
            status["supabase_health"] = sb.check_table_health()

    return status


def _preserve_legacy_sqlite_file(app):
    """Preserve existing SQLite records when upgrading without deleting older DB files."""
    db_uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if not db_uri.startswith("sqlite:///"):
        return

    target_path = Path(db_uri[len("sqlite:///"):])
    legacy_path = target_path.parent / "agentic_labs.db"
    if target_path.name == "agentix_labs.db" and not target_path.exists() and legacy_path.exists():
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(legacy_path, target_path)


def _apply_safe_migrations():
    """Add missing columns safely without dropping or overwriting existing records."""
    inspector = inspect(db.engine)
    tables = set(inspector.get_table_names())

    if "portfolio_projects" in tables:
        columns = {col["name"] for col in inspector.get_columns("portfolio_projects")}
        if "status" not in columns:
            db.session.execute(
                text(
                    "ALTER TABLE portfolio_projects "
                    "ADD COLUMN status VARCHAR(32) NOT NULL DEFAULT 'demonstration'"
                )
            )
            db.session.commit()

    if "enquiries" in tables:
        columns = {col["name"] for col in inspector.get_columns("enquiries")}
        if "subject" not in columns:
            db.session.execute(
                text(
                    "ALTER TABLE enquiries "
                    "ADD COLUMN subject VARCHAR(180) NOT NULL DEFAULT ''"
                )
            )
            db.session.commit()


def _seed_initial_data(app):
    """Seed initial admin user, default branding, and actual Agentix Labs projects when absent."""
    from models import AdminUser, PortfolioProject, SiteBranding

    if AdminUser.query.first() is None:
        username = app.config.get("ADMIN_USERNAME", "admin").strip() or "admin"
        raw_password = app.config.get("ADMIN_PASSWORD", "ChangeMe123!")
        db.session.add(
            AdminUser(
                username=username,
                password_hash=generate_password_hash(raw_password),
            )
        )

    branding = SiteBranding.query.first()
    if branding is None:
        db.session.add(
            SiteBranding(
                company_name="AGENTIX LABS",
                tagline="Powering with AI.",
                contact_email="contact.agentixlabs@gmail.com",
                contact_phone="+91 9347176017",
                office_address="Karimnagar, Telangana, India",
                instagram_url="https://www.instagram.com/agentix_labs?gwpx=MXB6enN3eDdlbnExZw==",
            )
        )
    else:
        if branding.tagline in (
            "Making Digital Growth Accessible to Every Business in Tier 2 and Tier 3 cities.",
            "POWERING WITH AI",
        ):
            branding.tagline = "Powering with AI."
        if branding.contact_email == "hello@your-domain.com":
            branding.contact_email = "contact.agentixlabs@gmail.com"
        if branding.contact_phone == "+91 00000 00000":
            branding.contact_phone = "+91 9347176017"
        if branding.office_address == "[Add office address / city]":
            branding.office_address = "Karimnagar, Telangana, India"
        if not branding.instagram_url:
            branding.instagram_url = "https://www.instagram.com/agentix_labs?gwpx=MXB6enN3eDdlbnExZw=="

    if not app.config.get("TESTING"):
        project_images = {
            "ProofDesk": "images/project-proofdesk.jpg",
            "Language Translation Tool": "images/project-translation.jpg",
            "AI Chatbot": "images/project-chatbot.svg",
        }
        if PortfolioProject.query.count() == 0:
            db.session.add_all(
                [
                    PortfolioProject(
                        title="ProofDesk",
                        category="Web Platform",
                        description="Structured proof-review and document verification workspace built to streamline approvals, feedback tracking, and organized team handoffs.",
                        technologies="Python, Flask, HTML5, CSS3, JavaScript",
                        image_url=project_images["ProofDesk"],
                        status="completed",
                        is_published=True,
                    ),
                    PortfolioProject(
                        title="Language Translation Tool",
                        category="AI Solution",
                        description="Multilingual AI translation interface enabling fast, clear text conversion across regional and international languages for everyday business communication.",
                        technologies="Python, AI API, REST API, JavaScript",
                        image_url=project_images["Language Translation Tool"],
                        status="completed",
                        is_published=True,
                    ),
                    PortfolioProject(
                        title="AI Chatbot",
                        category="AI Solution",
                        description="Intelligent conversational assistant designed to answer common customer enquiries, guide visitors to services, and capture leads around the clock.",
                        technologies="Python, Flask, LLM Integration, JavaScript",
                        image_url=project_images["AI Chatbot"],
                        status="completed",
                        is_published=True,
                    ),
                ]
            )
        else:
            for proj in PortfolioProject.query.filter(
                PortfolioProject.title.in_(list(project_images.keys()))
            ).all():
                if proj.image_url in (
                    "images/preview-website.svg",
                    "images/preview-automation.svg",
                    "images/preview-ai.svg",
                ):
                    proj.image_url = project_images[proj.title]

    try:
        db.session.commit()
    except IntegrityError:
        # Another worker seeded the initial rows concurrently
        db.session.rollback()


def init_db(app):
    """Create/migrate database tables and seed initial admin + branding records."""
    backend_instance = Path(__file__).resolve().parent / "instance"
    backend_instance.mkdir(parents=True, exist_ok=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    _preserve_legacy_sqlite_file(app)

    with app.app_context():
        db.create_all()
        _apply_safe_migrations()
        _seed_initial_data(app)

    db_status = get_database_status(app, verify_connection=False)
    if db_status["supabase_configured"]:
        app.logger.info("Supabase Auth & REST configured.")
    else:
        missing = ", ".join(db_status["missing_supabase_vars"])
        app.logger.info(
            "Supabase credentials missing (%s). Using local SQLite fallback for local development.",
            missing,
        )
