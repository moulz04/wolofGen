from flask import Blueprint, request, jsonify, url_for, redirect
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from ..models import User, db, Subscription, SubscriptionPlan
from ..extensions import bcrypt
from datetime import datetime
import os
import requests

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')

    if User.query.filter_by(username=username).first():
        return jsonify({"msg": "Username already exists"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"msg": "Email already exists"}), 400

    new_user = User(username=username, email=email)
    new_user.set_password(password)
    
    # Check if first user ever, make admin
    if User.query.count() == 0:
        new_user.role = 'admin'

    db.session.add(new_user)
    db.session.flush() # Get user id

    # Create default FREE subscription
    new_subscription = Subscription(
        user_id=new_user.id,
        plan=SubscriptionPlan.FREE.value,
        max_videos_per_month=1 # Default limit for FREE
    )
    db.session.add(new_subscription)
    db.session.commit()

    return jsonify({"msg": "User created successfully"}), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    user = User.query.filter_by(email=email).first()
    if user and user.check_password(password):
        access_token = create_access_token(identity=str(user.id))
        refresh_token = create_refresh_token(identity=str(user.id))
        return jsonify({
            "access_token": access_token,
            "refresh_token": refresh_token,
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": user.role
            }
        }), 200

    return jsonify({"msg": "Bad email or password"}), 401

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def me():
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    if not user:
        return jsonify({"msg": "User not found"}), 404

    return jsonify({
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "subscription": {
            "plan": user.subscription.plan,
            "videos_processed": user.subscription.videos_processed_this_month,
            "max_videos": user.subscription.max_videos_per_month
        }
    }), 200

@auth_bp.route('/google-login')
def google_auth():
    google_client_id = os.getenv('GOOGLE_CLIENT_ID')
    redirect_uri = url_for('auth.google_callback', _external=True)
    google_auth_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?"
        f"client_id={google_client_id}&"
        f"response_type=code&"
        f"scope=openid%20email%20profile&"
        f"redirect_uri={redirect_uri}"
    )
    return jsonify({"auth_url": google_auth_url})

@auth_bp.route('/callback')
def google_callback():
    code = request.args.get('code')
    if not code:
        return "Error: No code provided", 400

    # Exchange code for tokens
    token_url = "https://oauth2.googleapis.com/token"
    data = {
        "code": code,
        "client_id": os.getenv('GOOGLE_CLIENT_ID'),
        "client_secret": os.getenv('GOOGLE_CLIENT_SECRET'),
        "redirect_uri": url_for('auth.google_callback', _external=True),
        "grant_type": "authorization_code",
    }
    
    token_res = requests.post(token_url, data=data)
    token_data = token_res.json()
    access_token = token_data.get('access_token')

    # Get user info from Google
    user_info_res = requests.get(
        "https://www.googleapis.com/oauth2/v3/userinfo",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    user_info = user_info_res.json()
    
    email = user_info.get('email')
    google_id = user_info.get('sub')
    username = user_info.get('name', email.split('@')[0])

    user = User.query.filter((User.email == email) | (User.google_id == google_id)).first()

    if not user:
        user = User(username=username, email=email, google_id=google_id)
        db.session.add(user)
        db.session.flush()

        # Default subscription
        sub = Subscription(user_id=user.id, plan=SubscriptionPlan.FREE.value, max_videos_per_month=1)
        db.session.add(sub)
        db.session.commit()
    else:
        if not user.google_id:
            user.google_id = google_id
            db.session.commit()

    # Generate JWT for our app
    jwt_access_token = create_access_token(identity=str(user.id))
    
    # Redirect to frontend with token (simple way for this demo)
    # In a real app, you might use a more secure way to pass the token
    frontend_url = f"http://localhost:5000/dashboard?token={jwt_access_token}&user={user.username}"
    return redirect(frontend_url)

@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    # logic for sending reset email...
    return jsonify({"msg": "Reset instructions sent to email"}), 200
