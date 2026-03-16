from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from ..models import User, License, Subscription, db, SubscriptionPlan

billing_bp = Blueprint('billing', __name__)

@billing_bp.route('/redeem', methods=['POST'])
@jwt_required()
def redeem_license():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    license_key = data.get('license_key')

    license = License.query.filter_by(license_key=license_key, is_active=True).first()
    if not license:
        return jsonify({"msg": "Invalid or inactive license key"}), 400

    user = User.query.get(current_user_id)
    subscription = user.subscription

    # Update subscription
    subscription.plan = license.plan
    if license.plan == SubscriptionPlan.PRO.value:
        subscription.max_videos_per_month = 10 # Config?
    elif license.plan == SubscriptionPlan.PREMIUM.value:
        subscription.max_videos_per_month = 50

    # Mark license as redeemed
    license.is_active = False
    license.redeemed_by = current_user_id
    
    db.session.commit()
    return jsonify({"msg": f"Subscription upgraded to {license.plan} plan!"}), 200

@billing_bp.route('/change-plan', methods=['POST']) # Admin or user check? simple for now
@jwt_required()
def change_plan():
    # External stripe logic would go here
    return jsonify({"msg": "Plan changed (SIMULATED)"}), 200
