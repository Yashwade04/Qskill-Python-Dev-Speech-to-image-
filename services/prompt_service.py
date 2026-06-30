class PromptService:
    # Stylistic presets for prompt expansion
    STYLES = {
        "realistic": {
            "positive": "photorealistic, hyperrealistic, 8k resolution, highly detailed, sharp focus, professional photography, soft studio lighting, shot on 35mm lens, natural colors",
            "negative": "illustration, anime, cartoon, drawing, painting, 3d render, deformed, pixelated, noise, blurry, low resolution, bad lighting, disfigured"
        },
        "anime": {
            "positive": "anime style, key visual, vibrant colors, studio ghibli aesthetic, makoto shinkai style, masterwork, digital art, cell shaded, high detail, beautiful eyes",
            "negative": "photorealistic, hyperrealistic, realistic, photo, 3d render, distorted, low quality, ugly, grainy, blurry, deformed face, bad anatomy"
        },
        "cartoon": {
            "positive": "cartoon style, whimsical, playful, vibrant colors, thick lines, Disney animation style, 3D Pixar style, cute, cheerful, high quality render, simple shapes, detailed background",
            "negative": "photorealistic, hyperrealistic, scary, dark, sad, realistic, photo, noise, grainy, complex textures, messy, ugly"
        },
        "digital_art": {
            "positive": "digital art, trending on ArtStation, concept art, fantasy illustration, dramatic lighting, highly detailed, smooth gradients, speedpainting style, masterpiece, atmospheric",
            "negative": "photorealistic, real photo, sketch, doodle, low quality, noise, bad anatomy, bad hands, low resolution, text, signature"
        },
        "cyberpunk": {
            "positive": "cyberpunk style, neon glow, futuristic city, neon pink and blue lighting, synthwave aesthetic, rainy night, reflections, high-tech, detailed mechanical elements, cyberpunk clothing",
            "negative": "vintage, historical, rustic, natural scenery, forest, bright daylight, pastel colors, low resolution, blurry"
        },
        "default": {
            "positive": "highly detailed, digital art, high resolution, 4k, masterpiece, beautiful composition",
            "negative": "blurry, low quality, distorted, extra limbs, bad anatomy, noise, low resolution, ugly"
        }
    }

    # Emotional prompt modifiers to alter the atmospheric rendering
    EMOTIONS = {
        "happy": "joyful atmosphere, bright warm sunshine, vibrant happy colors, cheerful mood",
        "sad": "melancholic atmosphere, muted dark colors, somber mood, rainy weather, soft diffuse lighting",
        "angry": "intense dynamic lighting, high contrast, dramatic shadows, fiery red accents, chaotic composition",
        "calm": "peaceful atmosphere, serene quiet setting, soft gentle lighting, pastel colors, zen mood",
        "excited": "vibrant energetic colors, dynamic action pose, sparkling particles, bright dramatic light rays",
        "neutral": ""
    }

    def enhance_prompt(self, base_text, style="default", emotion="neutral"):
        """
        Enhances a base prompt by appending positive modifiers matching a style and an emotion.
        Returns:
            enhanced_prompt (str): The expanded positive prompt.
            negative_prompt (str): The corresponding negative prompt to restrict output.
        """
        if not base_text or not base_text.strip():
            return "", ""

        # Normalize inputs
        style_key = style.lower().replace(" ", "_")
        style_info = self.STYLES.get(style_key, self.STYLES["default"])
        emotion_modifier = self.EMOTIONS.get(emotion.lower(), "")

        # Assemble positive elements
        components = [base_text.strip()]
        if emotion_modifier:
            components.append(emotion_modifier)
        components.append(style_info["positive"])

        enhanced_prompt = ", ".join(components)
        negative_prompt = style_info["negative"]

        return enhanced_prompt, negative_prompt
