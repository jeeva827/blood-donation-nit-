from datetime import datetime, timedelta
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from . import db, login_manager


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class User(UserMixin, TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(50), nullable=False, default='staff')  # donor, technician, inventory, hospital, admin
    full_name = db.Column(db.String(120))

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class Donor(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    blood_group = db.Column(db.String(5), nullable=False)  # e.g., A+, O-
    dob = db.Column(db.Date)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    last_donation_date = db.Column(db.Date)
    is_active = db.Column(db.Boolean, default=True)


class Donation(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey('donor.id'), nullable=False)
    collection_date = db.Column(db.Date, default=datetime.utcnow)
    volume_ml = db.Column(db.Integer, nullable=False)
    site = db.Column(db.String(120))

    donor = db.relationship('Donor', backref=db.backref('donations', lazy=True))


class Component(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    donation_id = db.Column(db.Integer, db.ForeignKey('donation.id'), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # RBC, Plasma, Platelets, Cryo
    blood_group = db.Column(db.String(5), nullable=False)
    lot_number = db.Column(db.String(50))
    storage_location = db.Column(db.String(120))
    expires_on = db.Column(db.Date, nullable=False)
    is_available = db.Column(db.Boolean, default=True)

    donation = db.relationship('Donation', backref=db.backref('components', lazy=True))


class Hospital(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    city = db.Column(db.String(100))
    contact_person = db.Column(db.String(120))
    contact_phone = db.Column(db.String(20))


class Request(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    hospital_id = db.Column(db.Integer, db.ForeignKey('hospital.id'), nullable=False)
    blood_group = db.Column(db.String(5), nullable=False)
    component_type = db.Column(db.String(20), nullable=False)
    quantity_units = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, fulfilled, partial, cancelled
    fulfilled_units = db.Column(db.Integer, default=0)

    hospital = db.relationship('Hospital', backref=db.backref('requests', lazy=True))


def calculate_expiry(collection_date: datetime, component_type: str) -> datetime:
    if component_type == 'Platelets':
        return (collection_date + timedelta(days=5)).date()
    if component_type == 'Plasma':
        return (collection_date + timedelta(days=365)).date()
    if component_type == 'Cryo':
        return (collection_date + timedelta(days=365)).date()
    return (collection_date + timedelta(days=42)).date()  # RBC default


class Issue(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey('request.id'), nullable=False)
    component_id = db.Column(db.Integer, db.ForeignKey('component.id'), nullable=False)
    issued_at = db.Column(db.DateTime, default=datetime.utcnow)

    request = db.relationship('Request', backref=db.backref('issues', lazy=True))
    component = db.relationship('Component')



