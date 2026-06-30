import os
import json
import uuid
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for
from werkzeug.utils import secure_filename

from config import Config
from services.speech_service import SpeechService
from services.translation_service import TranslationService
from services.prompt_service import PromptService
from services.monsterapi_service import MonsterAPIService

app = Flask(__name__)
app.config.from_object(Config)

# Ensure required directories exist
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
os.makedirs(app.config["GENERATED_FOLDER"], exist_ok=True)

# Initialize Services
speech_service = SpeechService()
translation_service = TranslationService()
prompt_service = PromptService()
monsterapi_service = MonsterAPIService()

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]

def load_history():
    if not os.path.exists(app.config["HISTORY_FILE"]):
        return {}
    try:
        with open(app.config["HISTORY_FILE"], "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading history: {e}")
        return {}

def save_history(history_data):
    try:
        with open(app.config["HISTORY_FILE"], "w", encoding="utf-8") as f:
            json.dump(history_data, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving history: {e}")

@app.route("/")
def index():
    # Load recent generation history to display on home page
    history = load_history()
    # Sort history by timestamp descending
    sorted_history = sorted(
        history.values(),
        key=lambda x: x.get("timestamp", ""),
        reverse=True
    )
    return render_template("index.html", history=sorted_history[:12]) # Show latest 12 items

@app.route("/result/<result_id>")
def result(result_id):
    history = load_history()
    item = history.get(result_id)
    if not item:
        return redirect(url_for("index"))
    return render_template("result.html", result=item)

@app.route("/api/history")
def api_history():
    history = load_history()
    sorted_history = sorted(
        history.values(),
        key=lambda x: x.get("timestamp", ""),
        reverse=True
    )
    return jsonify(sorted_history)

@app.route("/generate", methods=["POST"])
def generate():
    """
    Step-by-step endpoint to handle audio input, speech-to-text, translation, 
    prompt enhancement, and image generation via MonsterAPI.
    """
    # 1. Check if audio file is provided
    if 'audio' not in request.files:
        return jsonify({"success": False, "error": "No audio file provided."}), 400
    
    file = request.files['audio']
    if file.filename == '':
        return jsonify({"success": False, "error": "Empty audio file."}), 400
    
    if not file or not allowed_file(file.filename):
        return jsonify({"success": False, "error": f"Invalid file extension. Allowed: {app.config['ALLOWED_EXTENSIONS']}"}), 400

    # Get settings from request form
    style = request.form.get("style", "default")
    samples = request.form.get("samples", 1)
    try:
        samples = int(samples)
        samples = max(1, min(4, samples))  # Limit variations between 1 and 4
    except ValueError:
        samples = 1

    # Save uploaded audio file locally
    filename = secure_filename(f"{uuid.uuid4()}_{file.filename}")
    temp_audio_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(temp_audio_path)

    try:
        # Step 2: Speech-to-text conversion & Step 3: Language detection
        print(f"Starting transcription for {filename}...")
        transcribed_text, detected_lang, lang_prob = speech_service.transcribe(temp_audio_path)
        print(f"Transcription: '{transcribed_text}', Lang: '{detected_lang}' ({lang_prob:.2f})")

        if not transcribed_text or not transcribed_text.strip():
            raise ValueError("No speech could be detected in the audio file. Please try speaking louder/clearer.")

        # Step 4: Translation to English if necessary
        print(f"Translating language '{detected_lang}' to English...")
        translated_text = translation_service.translate_to_english(transcribed_text, source_lang=detected_lang)
        print(f"Translated Text: '{translated_text}'")

        # Step 5: Speech emotion detection
        print("Detecting emotion from audio & text...")
        emotion = speech_service.detect_emotion(temp_audio_path, transcribed_text)
        print(f"Detected Emotion: '{emotion}'")

        # Step 6: Prompt enhancement using style and emotion
        print(f"Enhancing prompt for style '{style}' and emotion '{emotion}'...")
        enhanced_prompt, negative_prompt = prompt_service.enhance_prompt(translated_text, style=style, emotion=emotion)
        print(f"Enhanced Prompt: '{enhanced_prompt}'")
        print(f"Negative Prompt: '{negative_prompt}'")

        # Step 7: Send prompt to MonsterAPI
        print("Submitting task to MonsterAPI...")
        process_id = monsterapi_service.submit_task(
            prompt=enhanced_prompt,
            negative_prompt=negative_prompt,
            samples=samples
        )

        # Step 8: Poll MonsterAPI for completed result
        print(f"Polling MonsterAPI process: {process_id}...")
        image_urls = monsterapi_service.poll_and_get_results(process_id)
        print(f"Received image URLs: {image_urls}")

        # Step 9: Download images to local storage
        print("Downloading images...")
        local_image_paths = monsterapi_service.download_images(
            urls=image_urls,
            output_dir=app.config["GENERATED_FOLDER"],
            prefix=process_id
        )
        print(f"Downloaded images local paths: {local_image_paths}")

        # Save record to history
        result_id = str(uuid.uuid4())
        history_item = {
            "id": result_id,
            "original_text": transcribed_text,
            "detected_lang": detected_lang,
            "lang_prob": float(lang_prob),
            "translated_text": translated_text,
            "emotion": emotion,
            "prompt": enhanced_prompt,
            "negative_prompt": negative_prompt,
            "style": style,
            "images": local_image_paths,
            "timestamp": datetime.now().isoformat()
        }

        history = load_history()
        history[result_id] = history_item
        save_history(history)

        return jsonify({
            "success": True,
            "result_id": result_id,
            "redirect_url": url_for("result", result_id=result_id)
        })

    except Exception as e:
        print(f"Error processing generation request: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
    
    finally:
        # Cleanup temporary uploaded audio file to conserve space
        if os.path.exists(temp_audio_path):
            try:
                os.remove(temp_audio_path)
                print(f"Cleaned up temp upload file: {temp_audio_path}")
            except Exception as e:
                print(f"Failed to delete temp file {temp_audio_path}: {e}")

if __name__ == "__main__":
    # In production environments, run via WSGI server (like gunicorn)
    app.run(host="0.0.0.0", port=5000, debug=True)
