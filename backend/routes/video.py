import os
import threading
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
from ..models import User, Video, db, Subscription, SubscriptionPlan
from ..services.transcription import process_video_task

video_bp = Blueprint('video', __name__)

ALLOWED_EXTENSIONS = {'mp4', 'mov', 'mkv'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@video_bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_video():
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    subscription = user.subscription

    # Check monthly limit
    if subscription.videos_processed_this_month >= subscription.max_videos_per_month:
        return jsonify({"msg": f"Monthly limit of {subscription.max_videos_per_month} reached for {subscription.plan} plan."}), 403

    if 'video' not in request.files:
        return jsonify({"msg": "No file part"}), 400
    
    file = request.files['video']
    if file.filename == '':
        return jsonify({"msg": "No selected file"}), 400
    
    filename = secure_filename(file.filename)
    
    # Use provided title or fallback to filename
    title = request.form.get('title')
    if not title or title.strip() == '':
        title = filename.rsplit('.', 1)[0].replace('_', ' ').replace('-', ' ').capitalize()
    
    if file and allowed_file(file.filename):
        # Unique filename with timestamp to avoid collisions
        unique_filename = f"{current_user_id}_{int(datetime.now().timestamp())}_{filename}"
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(file_path)

        new_video = Video(
            filename=unique_filename,
            title=title,
            user_id=current_user_id,
            file_path=file_path,
            status='uploaded'
        )
        db.session.add(new_video)
        subscription.videos_processed_this_month += 1
        db.session.commit()

        # Trigger background processing
        # In a real SaaS, use Celery. Here we use a thread for simplicity.
        thread = threading.Thread(target=process_video_task, args=(current_app._get_current_object(), new_video.id))
        thread.start()

        return jsonify({
            "msg": "Video uploaded and processing started",
            "video_id": new_video.id,
            "status": "processing"
        }), 201

    return jsonify({"msg": "File format not supported"}), 400

@video_bp.route('/', methods=['GET'])
@jwt_required()
def list_videos():
    current_user_id = get_jwt_identity()
    # Pagination? simple for now
    videos = Video.query.filter_by(user_id=current_user_id).order_by(Video.created_at.desc()).all()
    
    result = []
    for video in videos:
        result.append({
            "id": video.id,
            "title": video.title,
            "filename": video.filename,
            "status": video.status,
            "created_at": video.created_at.isoformat()
        })
    
    return jsonify(result), 200

@video_bp.route('/<int:video_id>', methods=['GET'])
@jwt_required()
def get_video(video_id):
    current_user_id = get_jwt_identity()
    video = Video.query.get_or_404(video_id)
    
    if video.user_id != current_user_id:
        return jsonify({"msg": "Unauthorized"}), 403
    
    return jsonify({
        "id": video.id,
        "title": video.title,
        "status": video.status,
        "created_at": video.created_at.isoformat(),
        "subtitles": [
            {"id": s.id, "language": s.language, "created_at": s.created_at.isoformat()}
            for s in video.subtitles
        ]
    }), 200

@video_bp.route('/<int:video_id>', methods=['DELETE'])
@jwt_required()
def delete_video(video_id):
    current_user_id = get_jwt_identity()
    video = Video.query.get_or_404(video_id)
    
    if video.user_id != current_user_id:
        return jsonify({"msg": "Unauthorized"}), 403
    
    # Try to delete file
    try:
        if os.path.exists(video.file_path):
            os.remove(video.file_path)
    except:
        pass
        
    db.session.delete(video)
    db.session.commit()
    
    return jsonify({"msg": "Video deleted successfully"}), 200

from datetime import datetime
