import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev_secret_key_speech_to_image_12345")
    
    # Upload limits and paths
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload
    ALLOWED_EXTENSIONS = {"wav", "mp3", "m4a", "webm", "ogg"}
    
    # MonsterAPI Config
    MONSTER_API_KEY = os.environ.get("MONSTER_API_KEY", "")
    MONSTER_API_URL = "https://api.monsterapi.ai"
    
    # Whisper Model settings
    # Options: tiny, base, small, medium, large-v3
    # "tiny" is selected by default for speed and low CPU resource consumption
    WHISPER_MODEL_SIZE = os.environ.get("WHISPER_MODEL_SIZE", "tiny")
    WHISPER_COMPUTE_TYPE = os.environ.get("WHISPER_COMPUTE_TYPE", "float32") # Use float32 on CPU
    WHISPER_DEVICE = os.environ.get("WHISPER_DEVICE", "cpu") # default to cpu, set to 'cuda' if GPU is available
    
    # Generated images storage
    GENERATED_FOLDER = os.path.join(BASE_DIR, "static", "generated_images")
    HISTORY_FILE = os.path.join(BASE_DIR, "history.json")
