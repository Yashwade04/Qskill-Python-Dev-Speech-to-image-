import os
import unittest
from unittest.mock import patch, MagicMock

# Set mock credentials for testing environment
os.environ["MONSTER_API_KEY"] = "mock_api_key_for_testing"

from services.translation_service import TranslationService
from services.prompt_service import PromptService
from services.monsterapi_service import MonsterAPIService
from services.speech_service import SpeechService


class TestTranslationService(unittest.TestCase):
    def setUp(self):
        self.translator = TranslationService()

    @patch('services.translation_service.GoogleTranslator')
    def test_translate_to_english_from_foreign(self, mock_translator_class):
        # Mock translation instance and its translate method
        mock_translator_instance = MagicMock()
        mock_translator_instance.translate.return_value = "hello world"
        mock_translator_class.return_value = mock_translator_instance

        result = self.translator.translate_to_english("नमस्ते दुनिया", source_lang="hi")
        self.assertEqual(result, "hello world")
        mock_translator_class.assert_called_with(source= "hi", target="en")

    def test_translate_english_noop(self):
        # English to English should do nothing and return immediately
        result = self.translator.translate_to_english("hello world", source_lang="en")
        self.assertEqual(result, "hello world")

    @patch('services.translation_service.GoogleTranslator')
    def test_translate_fallback_on_exception(self, mock_translator_class):
        # Simulate translate raising exception, fallback to auto
        mock_translator_instance = MagicMock()
        mock_translator_instance.translate.side_effect = Exception("API Error")
        mock_translator_class.return_value = mock_translator_instance

        # We will mock the first call raising error, and the second call (fallback) returning the translation
        mock_translator_instance_fallback = MagicMock()
        mock_translator_instance_fallback.translate.return_value = "hello world fallback"
        
        # Configure the class mock to return the failing translator first, then the successful one
        mock_translator_class.side_effect = [mock_translator_instance, mock_translator_instance_fallback]

        result = self.translator.translate_to_english("नमस्ते दुनिया", source_lang="hi")
        self.assertEqual(result, "hello world fallback")


class TestPromptService(unittest.TestCase):
    def setUp(self):
        self.prompter = PromptService()

    def test_enhance_prompt_styles(self):
        # Test default/enhance style
        prompt, neg = self.prompter.enhance_prompt("a house", style="default")
        self.assertIn("a house", prompt)
        self.assertIn("masterpiece", prompt)
        self.assertIn("blurry", neg)

        # Test anime style
        prompt_anime, neg_anime = self.prompter.enhance_prompt("a house", style="anime")
        self.assertIn("anime style", prompt_anime)
        self.assertIn("studio ghibli", prompt_anime)
        self.assertIn("photorealistic", neg_anime)

        # Test cyberpunk style
        prompt_cyber, neg_cyber = self.prompter.enhance_prompt("a car", style="cyberpunk")
        self.assertIn("cyberpunk style", prompt_cyber)
        self.assertIn("neon", prompt_cyber)

    def test_enhance_prompt_emotions(self):
        # Test happy emotion
        prompt, _ = self.prompter.enhance_prompt("a portrait", style="default", emotion="happy")
        self.assertIn("joyful atmosphere", prompt)
        self.assertIn("warm sunshine", prompt)

        # Test sad emotion
        prompt, _ = self.prompter.enhance_prompt("a landscape", style="default", emotion="sad")
        self.assertIn("melancholic atmosphere", prompt)
        self.assertIn("somber mood", prompt)


class TestMonsterAPIService(unittest.TestCase):
    def setUp(self):
        self.api = MonsterAPIService()

    def test_mock_mode_is_active(self):
        # Since MONSTER_API_KEY is not set or is 'mock', mock mode should be True
        self.assertTrue(self.api.is_mock_mode)

    def test_mock_submit_task(self):
        process_id = self.api.submit_task("test prompt", samples=2)
        self.assertIsNotNone(process_id)
        self.assertIsInstance(process_id, str)

    def test_mock_poll_and_get_results(self):
        process_id = "test-mock-id"
        urls = self.api.poll_and_get_results(process_id)
        self.assertEqual(len(urls), 4)
        self.assertTrue(urls[0].startswith("https://picsum.photos"))


class TestSpeechService(unittest.TestCase):
    def setUp(self):
        self.speech = SpeechService()

    def test_text_emotion_detection(self):
        # Happy keywords
        self.assertEqual(self.speech.analyze_text_emotion("I am so excited and happy!"), "excited")
        
        # Angry keywords
        self.assertEqual(self.speech.analyze_text_emotion("I hate this angry bad thing"), "angry")
        
        # Sad keywords
        self.assertEqual(self.speech.analyze_text_emotion("It is a sad and lonely day"), "sad")
        
        # Calm keywords
        self.assertEqual(self.speech.analyze_text_emotion("Let's relax and listen to the soft breeze"), "calm")
        
        # Neutral fallback
        self.assertEqual(self.speech.analyze_text_emotion("The table is green"), "neutral")


if __name__ == '__main__':
    unittest.main()
