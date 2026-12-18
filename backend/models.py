"""Database models for admins, registered user profiles, enquiries, projects, testimonials, and branding."""

from datetime import datetime, timezone
import uuid
from database import db


def utcnow():
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class AdminUser(db.Model):
    """Authenticated administrator account."""

    __tablename__ = "admin_users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class UserProfile(db.Model):
    """Local fallback profile storage when Supabase is not configured (passwords always hashed)."""

    __tablename__ = "profiles"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(32), default="", nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    email_verified = db.Column(db.Boolean, default=False, nullable=False)
    role = db.Column(db.String(32), default="user", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )

    def to_dict(self):
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "email_verified": self.email_verified,
            "role": self.role,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Enquiry(db.Model):
    """Customer enquiry submitted from the Contact Us page."""

    __tablename__ = "enquiries"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False)
    phone = db.Column(db.String(32), nullable=False)
    subject = db.Column(db.String(180), default="", nullable=False)
    service = db.Column(db.String(40), default="other", nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(32), default="new", nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "full_name": self.name,
            "email": self.email,
            "phone": self.phone,
            "subject": self.subject,
            "service": self.service,
            "message": self.message,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class PortfolioProject(db.Model):
    """Portfolio project managed via the admin dashboard."""

    __tablename__ = "portfolio_projects"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    category = db.Column(db.String(60), nullable=False)
    description = db.Column(db.Text, nullable=False)
    technologies = db.Column(db.String(255), default="", nullable=False)
    image_url = db.Column(db.String(255), default="images/preview-website.svg", nullable=False)
    project_url = db.Column(db.String(255), default="", nullable=False)
    status = db.Column(db.String(32), default="demonstration", nullable=False, index=True)
    is_published = db.Column(db.Boolean, default=True, nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )

    def to_dict(self):
        tech_list = [t.strip() for t in (self.technologies or "").split(",") if t.strip()]
        return {
            "id": self.id,
            "title": self.title,
            "category": self.category,
            "description": self.description,
            "technologies": tech_list,
            "technologies_raw": self.technologies,
            "image_url": self.image_url,
            "project_url": self.project_url,
            "status": self.status or "demonstration",
            "is_published": self.is_published,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Testimonial(db.Model):
    """Client review and testimonial managed via the admin dashboard."""

    __tablename__ = "testimonials"

    id = db.Column(db.Integer, primary_key=True)
    client_name = db.Column(db.String(120), nullable=False)
    client_designation = db.Column(db.String(120), default="", nullable=False)
    company_name = db.Column(db.String(140), default="", nullable=False)
    feedback = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, default=5, nullable=False)
    client_photo_url = db.Column(db.String(255), default="", nullable=False)
    review_date = db.Column(db.String(32), default="", nullable=False)
    is_approved = db.Column(db.Boolean, default=False, nullable=False, index=True)
    is_published = db.Column(db.Boolean, default=False, nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )

    def to_dict(self):
        return {
            "id": self.id,
            "client_name": self.client_name,
            "client_designation": self.client_designation,
            "company_name": self.company_name,
            "feedback": self.feedback,
            "rating": self.rating,
            "client_photo_url": self.client_photo_url,
            "review_date": self.review_date,
            "is_approved": self.is_approved,
            "is_published": self.is_published,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class SiteBranding(db.Model):
    """Public company branding and contact settings editable from the admin dashboard."""

    __tablename__ = "site_branding"

    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(120), default="AGENTIX LABS", nullable=False)
    tagline = db.Column(
        db.String(220),
        default="POWERING WITH AI",
        nullable=False,
    )
    contact_email = db.Column(db.String(160), default="contact.agentixlabs@gmail.com", nullable=False)
    contact_phone = db.Column(db.String(40), default="+91 9347176017", nullable=False)
    office_address = db.Column(db.String(220), default="Karimnagar, Telangana, India", nullable=False)
    linkedin_url = db.Column(db.String(255), default="", nullable=False)
    instagram_url = db.Column(
        db.String(255),
        default="https://www.instagram.com/agentix_labs?gwpx=MXB6enN3eDdlbnExZw==",
        nullable=False,
    )
    x_url = db.Column(db.String(255), default="", nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )

    def to_dict(self):
        return {
            "company_name": self.company_name,
            "tagline": self.tagline,
            "contact_email": self.contact_email,
            "contact_phone": self.contact_phone,
            "office_address": self.office_address,
            "linkedin_url": self.linkedin_url,
            "instagram_url": self.instagram_url,
            "x_url": self.x_url,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
