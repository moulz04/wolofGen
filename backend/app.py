import os
from datetime import timedelta
from flask import Flask, jsonify, request
from dotenv import load_dotenv
from flask_cors import CORS
from .extensions import db, migrate, jwt, cors, bcrypt
from .models import User, UserRole, SubscriptionPlan

load_dotenv()

def create_app():
    app = Flask(__name__, 
                static_folder='../frontend/static', 
                template_folder='../frontend/templates')
    
    # Configuration
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        # Fallback to a warning or a default postgres string (but not sqlite if the user insists on postgres)
        database_url = "postgresql://postgres:passer@localhost:5432/wolofsub"
    
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'default-dev-key')
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-dev-secret')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=7)
    app.config['UPLOAD_FOLDER'] = 'backend/uploads'
    app.config['SRT_FOLDER'] = 'backend/srt_files'

    # Ensure folders exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['SRT_FOLDER'], exist_ok=True)

    # Init extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(app)
    bcrypt.init_app(app)

    # Register Blueprints
    from .routes.auth import auth_bp
    from .routes.video import video_bp
    from .routes.admin import admin_bp
    from .routes.billing import billing_bp
    from .routes.subtitles import subtitles_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(video_bp, url_prefix='/api/videos')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(billing_bp, url_prefix='/api/billing')
    app.register_blueprint(subtitles_bp, url_prefix='/api/subtitles')

    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({"status": "healthy", "service": "WolofSub API"})

    @app.route('/')
    def index():
        from flask import render_template
        return render_template('base.html')

    @app.route('/login')
    def login_page():
        from flask import render_template
        return render_template('auth/login.html')

    @app.route('/register')
    def register_page():
        from flask import render_template
        return render_template('auth/register.html')

    @app.route('/dashboard')
    def dashboard_page():
        from flask import render_template
        return render_template('dashboard/user.html')

    @app.route('/admin')
    def admin_page():
        from flask import render_template
        return render_template('dashboard/admin.html')

    @app.route('/upload')
    def upload_page():
        from flask import render_template
        return render_template('videos/upload.html')

    return app

