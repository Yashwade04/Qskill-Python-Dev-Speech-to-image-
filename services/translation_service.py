from deep_translator import GoogleTranslator

class TranslationService:
    def translate_to_english(self, text, source_lang='auto'):
        """
        Translates text from the detected source language into English.
        If the language is already English or translation fails, returns the original text.
        """
        if not text or not text.strip():
            return ""

        # Normalize source language code. Whisper and Google Translate both use standard ISO codes.
        if source_lang == 'en':
            return text

        try:
            # First attempt: translate using explicitly detected source language
            translator = GoogleTranslator(source=source_lang, target='en')
            translated = translator.translate(text)
            return translated if translated else text
        except Exception as e:
            print(f"Translation error with source '{source_lang}': {e}. Trying auto-detection fallback...")
            try:
                # Second attempt: fallback to auto-detect source language
                translator = GoogleTranslator(source='auto', target='en')
                translated = translator.translate(text)
                return translated if translated else text
            except Exception as e_fallback:
                print(f"Auto translation fallback failed: {e_fallback}. Returning original text.")
                return text
