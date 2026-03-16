from flask import Blueprint, jsonify, Response, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from ..models import Subtitle, Video, db
import io

subtitles_bp = Blueprint('subtitles', __name__)

@subtitles_bp.route('/<int:subtitle_id>/preview', methods=['GET'])
@jwt_required()
def preview_subtitle(subtitle_id):
    current_user_id = get_jwt_identity()
    subtitle = Subtitle.query.get_or_404(subtitle_id)
    
    if subtitle.video.user_id != current_user_id:
        return jsonify({"msg": "Unauthorized"}), 403
    
    return jsonify({
        "subtitle_id": subtitle.id,
        "content": subtitle.srt_content,
        "language": subtitle.language
    }), 200

@subtitles_bp.route('/<int:subtitle_id>/download', methods=['GET'])
@jwt_required()
def download_subtitle(subtitle_id):
    current_user_id = get_jwt_identity()
    subtitle = Subtitle.query.get_or_404(subtitle_id)
    
    if subtitle.video.user_id != current_user_id:
        return jsonify({"msg": "Unauthorized"}), 403
    
    # Generate SRT file in-memory
    mem = io.BytesIO()
    mem.write(subtitle.srt_content.encode('utf-8'))
    mem.seek(0)
    
    filename = f"wolofsub_{subtitle.video.id}.srt"
    
    return Response(
        mem,
        mimetype="text/plain",
        headers={"Content-disposition": f"attachment; filename={filename}"}
    )
