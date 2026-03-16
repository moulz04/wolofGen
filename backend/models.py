from .extensions import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from enum import Enum

class UserRole(Enum):
    USER = 'user'
    ADMIN = 'admin'

class SubscriptionPlan(Enum):
    FREE = 'free'
    PRO = 'pro'
    PREMIUM = 'premium'

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=True) # password_hash NULL for Google OAuth
    google_id = db.Column(db.String(128), unique=True, nullable=True)
    role = db.Column(db.String(20), default=UserRole.USER.value)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    videos = db.relationship('Video', backref='owner', lazy=True)
    subscription = db.relationship('Subscription', backref='user', uselist=False, lazy=True)
    licenses = db.relationship('License', backref='assigned_user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Video(db.Model):
    __tablename__ = 'videos'
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(256), nullable=False)
    title = db.Column(db.String(256), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    file_path = db.Column(db.String(512), nullable=False)
    status = db.Column(db.String(50), default='uploaded') # uploaded, processing, transcribed, translated, completed, error
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    subtitles = db.relationship('Subtitle', backref='video', cascade="all, delete-orphan", lazy=True)

class Subtitle(db.Model):
    __tablename__ = 'subtitles'
    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.Integer, db.ForeignKey('videos.id'), nullable=False)
    srt_content = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(10), default='wo') # wolof
    file_path = db.Column(db.String(512), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Subscription(db.Model):
    __tablename__ = 'subscriptions'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    plan = db.Column(db.String(20), default=SubscriptionPlan.FREE.value)
    videos_processed_this_month = db.Column(db.Integer, default=0)
    max_videos_per_month = db.Column(db.Integer, default=1) # Free plan limit
    start_date = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)

class License(db.Model):
    __tablename__ = 'licenses'
    id = db.Column(db.Integer, primary_key=True)
    license_key = db.Column(db.String(128), unique=True, nullable=False)
    plan = db.Column(db.String(20), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    redeemed_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Translation(db.Model):
    __tablename__ = 'translations'
    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.Integer, db.ForeignKey('videos.id'), nullable=False)
    original_text = db.Column(db.Text, nullable=False)
    translated_text = db.Column(db.Text, nullable=False)
    lang_from = db.Column(db.String(10), nullable=False)
    lang_to = db.Column(db.String(10), default='wo') # wolof
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
