import secrets
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from ..models import User, Video, License, db, Subscription, SubscriptionPlan
from functools import wraps

admin_bp = Blueprint('admin', __name__)

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        if user.role != 'admin':
            return jsonify({"msg": "Admin access required"}), 403
        return fn(*args, **kwargs)
    return wrapper

@admin_bp.route('/users', methods=['GET'])
@jwt_required()
@admin_required
def list_users():
    users = User.query.all()
    result = []
    for user in users:
        result.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "plan": user.subscription.plan if user.subscription else 'None'
        })
    return jsonify(result), 200

@admin_bp.route('/licenses/generate', methods=['POST'])
@jwt_required()
@admin_required
def generate_license():
    data = request.get_json()
    plan = data.get('plan', SubscriptionPlan.PRO.value)
    count = data.get('count', 1)
    
    generated_keys = []
    for _ in range(count):
        license_key = secrets.token_hex(16)
        new_license = License(
            license_key=license_key,
            plan=plan
        )
        db.session.add(new_license)
        generated_keys.append(license_key)
    
    db.session.commit()
    return jsonify({"msg": f"Generated {count} {plan} licenses", "keys": generated_keys}), 201

@admin_bp.route('/stats', methods=['GET'])
@jwt_required()
@admin_required
def get_stats():
    total_users = User.query.count()
    total_videos = Video.query.count()
    total_completed = Video.query.filter_by(status='completed').count()
    
    # Active users (those who uploaded a video recently)
    # Using simple query for now
    active_users = db.session.query(User.id).join(Video).distinct().count()

    return jsonify({
        "total_users": total_users,
        "total_videos": total_videos,
        "total_completed": total_completed,
        "active_users": active_users
    }), 200
