import os
import wave
import tempfile
import subprocess
import numpy as np
from config import Config

class SpeechService:
    _model = None

    @classmethod
    def get_model(cls):
        """Lazy load the Whisper model to conserve startup memory and speed up app launch."""
        if cls._model is None:
            from faster_whisper import WhisperModel
            print(f"Initializing Whisper model '{Config.WHISPER_MODEL_SIZE}' on {Config.WHISPER_DEVICE}...")
            cls._model = WhisperModel(
                Config.WHISPER_MODEL_SIZE,
                device=Config.WHISPER_DEVICE,
                compute_type=Config.WHISPER_COMPUTE_TYPE
            )
            print("Whisper model loaded successfully.")
        return cls._model

    def transcribe(self, audio_path):
        """
        Transcribes the speech in an audio file using Whisper.
        Returns:
            text (str): The transcribed text.
            language (str): The detected language code (e.g., 'en', 'hi', 'mr').
            probability (float): Language detection confidence.
        """
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        try:
            model = self.get_model()
            segments, info = model.transcribe(audio_path, beam_size=5)
            
            # Combine transcribed segments
            text_list = []
            for segment in segments:
                text_list.append(segment.text)
            text = " ".join(text_list).strip()

            return text, info.language, info.language_probability
        except Exception as e:
            print(f"Transcription error: {e}")
            raise RuntimeError(f"Failed to transcribe audio: {str(e)}")

    def convert_to_wav(self, input_path):
        """
        Converts any audio format to a standardized mono 16kHz WAV format using FFmpeg.
        Returns the path to the temporary WAV file, or None if conversion fails.
        """
        temp_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        temp_wav_path = temp_wav.name
        temp_wav.close()
        try:
            # Run FFmpeg command to decode and resample audio
            cmd = [
                "ffmpeg", "-y", "-i", input_path,
                "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
                temp_wav_path
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return temp_wav_path
        except Exception as e:
            print(f"FFmpeg conversion skipped/failed: {e}. Audio-based emotion detection falling back.")
            if os.path.exists(temp_wav_path):
                try:
                    os.remove(temp_wav_path)
                except:
                    pass
            return None

    def analyze_audio_emotion(self, wav_path):
        """
        Calculates basic audio features (RMS energy and standard deviation) of a WAV file.
        Returns:
            rms (float): Root mean square energy.
            std_val (float): Standard deviation of amplitude.
        """
        try:
            with wave.open(wav_path, 'rb') as w:
                num_frames = w.getnframes()
                if num_frames == 0:
                    return 0.0, 0.0

                frames = w.readframes(num_frames)
                sample_width = w.getsampwidth()

                if sample_width == 1:
                    dtype = np.uint8
                elif sample_width == 2:
                    dtype = np.int16
                elif sample_width == 4:
                    dtype = np.int32
                else:
                    return 0.0, 0.0

                data = np.frombuffer(frames, dtype=dtype)

                # Convert stereo/multi-channel to mono
                num_channels = w.getnchannels()
                if num_channels > 1:
                    data = data.reshape(-1, num_channels).mean(axis=1)

                # Normalize integer amplitude to standard float [-1.0, 1.0] range
                if dtype == np.int16:
                    data = data.astype(np.float32) / 32768.0
                elif dtype == np.int32:
                    data = data.astype(np.float32) / 2147483648.0
                elif dtype == np.uint8:
                    data = (data.astype(np.float32) - 128.0) / 128.0

                rms = np.sqrt(np.mean(data**2)) if len(data) > 0 else 0.0
                std_val = np.std(data) if len(data) > 0 else 0.0

                return rms, std_val
        except Exception as e:
            print(f"Error reading WAV frames: {e}")
            return 0.0, 0.0

    def analyze_text_emotion(self, text):
        """
        Rule-based text emotion analyzer. Scans for sentiment-bearing keywords.
        Returns:
            emotion (str): Detected text-based emotion.
        """
        text = text.lower()
        emotions = {
            "excited": ["happy", "excited", "thrilled", "joy", "awesome", "great", "wonderful", "amazing", "love", "fantastic", "cool", "beautiful", "play", "party", "celebrate", "laugh", "bright", "sunny"],
            "angry": ["angry", "mad", "hate", "furious", "annoyed", "stupid", "worst", "bad", "terrible", "horrible", "kill", "disgusting", "stop", "never", "shut up", "punch", "fight"],
            "sad": ["sad", "depressed", "cry", "lonely", "sorrow", "grief", "pain", "hurt", "unhappy", "die", "broke", "miss", "dark", "melancholy", "tears", "shadow", "rainy", "broken"],
            "calm": ["calm", "peace", "relax", "quiet", "soft", "gentle", "serene", "smooth", "meditate", "sleep", "rest", "nature", "zen", "silent", "whisper", "ocean", "breeze"]
        }

        scores = {emotion: 0 for emotion in emotions}
        for emotion, keywords in emotions.items():
            for word in keywords:
                if f" {word} " in f" {text} " or text.startswith(word) or text.endswith(word):
                    scores[emotion] += 2  # high weight for exact match
                elif word in text:
                    scores[emotion] += 1  # partial match

        max_emotion = max(scores, key=scores.get)
        if scores[max_emotion] > 0:
            return max_emotion
        return "neutral"

    def detect_emotion(self, audio_path, transcribed_text):
        """
        Hybrid Emotion Detection. Combines textual clues with physical speech patterns (energy).
        Returns:
            emotion (str): The final determined emotion ('happy', 'sad', 'angry', 'calm', 'excited', 'neutral').
        """
        # 1. Text-based keyword scanning
        text_emotion = self.analyze_text_emotion(transcribed_text)

        # 2. Audio-based energy analysis
        wav_path = self.convert_to_wav(audio_path)
        rms, std_val = 0.0, 0.0
        if wav_path:
            rms, std_val = self.analyze_audio_emotion(wav_path)
            try:
                os.remove(wav_path)
            except:
                pass

        # Heuristics for volume thresholds
        is_loud = rms > 0.05
        is_quiet = rms < 0.015 and rms > 0.001

        # Hybrid Decision Logic
        if text_emotion != "neutral":
            if text_emotion in ["excited", "angry"] and is_quiet:
                # Text sounds aggressive/excited but audio is extremely quiet
                return "calm"
            if text_emotion == "sad" and is_loud:
                # Text is sad but audio is loud/expressive
                return "excited"
            return text_emotion

        # Fallback to audio features alone if text is neutral
        if is_loud:
            # Loud volume without angry words defaults to excited
            return "excited"
        elif is_quiet:
            return "calm"

        return "neutral"
