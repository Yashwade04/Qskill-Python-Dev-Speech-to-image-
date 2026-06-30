# Multilingual Speech-to-Image Generation System

A premium, full-stack Python application that transcribes speech inputs (microphone recordings or uploaded files) in any language, translates them to English, automatically detects emotion, enhances the prompt according to custom style preferences, and uses MonsterAPI to generate creative image variations.

---

## Features
- **Multilingual Support:** Supports English, Hindi, Marathi, Tamil, Telugu, Bengali, Gujarati, and any language supported by OpenAI Whisper.
- **Dual Audio Input:** Accept audio via file uploads (WAV, MP3, M4A) or record directly using the browser microphone.
- **Language Detection & Translation:** Powered by `faster-whisper` for offline speech-to-text / language detection and `deep-translator` to translate it into English.
- **Speech Emotion Detection:** Uses a hybrid sentiment (textual keywords) and acoustic analysis (signal amplitude variance and energy from WAV) to extract emotional states (Happy, Sad, Angry, Calm, Excited) to contextually decorate generation prompts.
- **Image Prompts Enhancer:** Custom art styles (Realistic, Anime, Cartoon, Digital Art, Cyberpunk) combined with detected emotion to structure optimized positive and negative prompts.
- **MonsterAPI Integration:** Asynchronous task queueing, polling, and auto-download of generated images to the local server.
- **Theme Customisation:** Modern glassmorphism dark/light interface toggle persisted in browser local storage.
- **History Log:** View local database logs of previous generations on the dashboard.

---

## Tech Stack
- **Backend:** Python, Flask, requests, faster-whisper, deep-translator, numpy, python-dotenv
- **Frontend:** HTML, Vanilla CSS, JS, Bootstrap 5, Web Audio API, Canvas (Live Audio Waveform)

---

## Prerequisites & Installation

### 1. Install FFmpeg
Whisper and general audio decoding require FFmpeg.
- **Windows:**
  1. Download FFmpeg from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/).
  2. Extract files, copy the path of the `bin` directory.
  3. Search for "Edit the system environment variables" in Windows Start Menu, click "Environment Variables".
  4. Edit `Path` under "System variables" and append the path to the extracted `bin` directory.
- **macOS:**
  ```bash
  brew install ffmpeg
  ```
- **Linux:**
  ```bash
  sudo apt update && sudo apt install ffmpeg
  ```

### 2. Set Up Virtual Environment and Install Requirements
Navigate to the project folder and run:
```bash
# Create python virtual environment
python -m venv venv

# Activate virtual environment (Windows)
.\venv\Scripts\activate

# Activate virtual environment (macOS/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Setup API Keys
Create a `.env` file in the root `speech_to_image/` folder:
```env
MONSTER_API_KEY=your_monster_api_key_here
# Optional: Model configuration
WHISPER_MODEL_SIZE=tiny
WHISPER_DEVICE=cpu
```
*Note: If no `MONSTER_API_KEY` is provided, the application will run in **MOCK MODE**, generating simulated variations from Unsplash/Picsum. This is perfect for local feature testing!*

---

## Running the Application
Ensure your virtual environment is active and run:
```bash
python app.py
```
The server will start at `http://localhost:5000`.

---

## Project Structure
```
speech_to_image/
│
├── app.py                     # Main Flask Application
├── config.py                  # Configurations (directories, Whisper settings)
├── requirements.txt           # Package dependencies
├── history.json               # Auto-generated database history file
├── test_services.py           # Unit tests
│
├── services/
│   ├── speech_service.py      # Whisper transcript, audio analysis & emotion extraction
│   ├── translation_service.py # Translates foreign text to English
│   ├── prompt_service.py      # Combines translated text, style, and emotion into a prompt
│   └── monsterapi_service.py  # MonsterAPI queue tasking, polling, and downloading
│
├── templates/
│   ├── index.html             # Homepage dashboard
│   └── result.html            # Result display and download page
│
├── static/
│   ├── css/
│   │   └── styles.css         # Glassmorphism theme style rules
│   ├── js/
│   │   └── app.js             # Media recording, canvas visualizer, AJAX submit
│   └── generated_images/      # Saved outputs from MonsterAPI (git-ignored)
│
└── uploads/                   # Temporary directory for audio processing (cleaned up)
```

---

## Running Tests
To run the offline unit test suite:
```bash
python test_services.py
```
