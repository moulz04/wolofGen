import os
import time
import requests
from ..models import db, Video, Subtitle, Translation
from ..extensions import db
from datetime import datetime

# Mocked services for initial setup to avoid missing dependencies
# In production, replace with: import whisper; from moviepy.editor import VideoFileClip

def process_video_task(app, video_id):
    with app.app_context():
        video = Video.query.get(video_id)
        if not video:
            return

        try:
            video.status = 'processing'
            db.session.commit()

            # STAGE 1: Extract Audio
            # In production:
            # video_clip = VideoFileClip(video.file_path)
            # audio_path = video.file_path.replace('.mp4', '.mp3')
            # video_clip.audio.write_audiofile(audio_path)
            time.sleep(2) # Simulate work

            # STAGE 2: Transcribe with Whisper
            # In production:
            # model = whisper.load_model("base")
            # result = model.transcribe(audio_path)
            # original_text = result['text']
            original_text = "Hello, this is a sample transcription of the video content."
            time.sleep(3) # Simulate work

            # STAGE 3: Translate to Wolof
            # In production, call LibreTranslate API or use NLLB
            # wolof_text = translate_to_wolof(original_text)
            wolof_text = "Na nga def, lii danga ko wara firi ne wolof." # Sample Wolof
            time.sleep(2) # Simulate work

            # STAGE 4: Generate SRT and Save
            srt_content = generate_srt([{"start": 0, "end": 5, "text": wolof_text}])
            
            new_subtitle = Subtitle(
                video_id=video_id,
                srt_content=srt_content,
                language='wo'
            )
            db.session.add(new_subtitle)

            new_translation = Translation(
                video_id=video_id,
                original_text=original_text,
                translated_text=wolof_text,
                lang_from='en', # Detect from Whisper in real app
                lang_to='wo'
            )
            db.session.add(new_translation)

            video.status = 'completed'
            db.session.commit()

        except Exception as e:
            print(f"Error processing video {video_id}: {str(e)}")
            video.status = 'error'
            db.session.commit()

def generate_srt(segments):
    """Simple SRT generator from segments list"""
    srt = ""
    for i, seg in enumerate(segments, 1):
        start = format_srt_time(seg['start'])
        end = format_srt_time(seg['end'])
        srt += f"{i}\n{start} --> {end}\n{seg['text']}\n\n"
    return srt

def format_srt_time(seconds):
    td = float(seconds)
    hours = int(td // 3600)
    minutes = int((td % 3600) // 60)
    secs = int(td % 60)
    millis = int((td % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

def translate_to_wolof(text):
    # LibreTranslate API call example
    # url = os.getenv('LIBRETRANSLATE_API_URL', 'https://libretranslate.com')
    # response = requests.post(f"{url}/translate", json={
    #     "q": text, "source": "en", "target": "wo", "format": "text"
    # })
    # return response.json()['translatedText']
    return text # Fallback
