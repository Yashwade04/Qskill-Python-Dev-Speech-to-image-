import os
import math
import wave
import struct

def generate_tone_wav(filepath, duration=3.0, sample_rate=16000, profile="neutral"):
    """
    Programmatically generates a sample audio WAV file simulating different voice tones:
    - excited/happy: high frequency, quick oscillations, higher amplitude (loud).
    - calm: low frequency, steady volume, low amplitude (quiet).
    - neutral: moderate frequency and volume.
    """
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    
    with wave.open(filepath, 'wb') as w:
        # Mono, 16-bit PCM, 16000Hz sampling rate
        w.setparams((1, 2, sample_rate, 0, 'NONE', 'not compressed'))
        
        num_samples = int(duration * sample_rate)
        frames = bytearray()
        
        for i in range(num_samples):
            t = i / sample_rate
            
            if profile == "excited":
                # High pitch (600Hz) with amplitude modulation (vibrato/tremolo) and high volume
                amplitude = 0.8 * (0.6 + 0.4 * math.sin(2.0 * math.pi * 5.0 * t))
                frequency = 600.0 + 50.0 * math.sin(2.0 * math.pi * 3.0 * t)
            elif profile == "calm":
                # Low pitch (180Hz) with very steady, low volume
                amplitude = 0.25
                frequency = 180.0
            else: # neutral
                # Moderate pitch (300Hz) and volume
                amplitude = 0.5
                frequency = 300.0
                
            # Synthesize sine wave sample
            sample = int(32767.0 * amplitude * math.sin(2.0 * math.pi * frequency * t))
            # Pack as little-endian signed 16-bit integer
            frames.extend(struct.pack('<h', sample))
            
        w.writeframes(frames)
    print(f"Generated sample audio: {filepath} ({profile} profile)")

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    samples_dir = os.path.join(base_dir, "samples")
    
    # Generate the samples
    generate_tone_wav(os.path.join(samples_dir, "sample_excited.wav"), duration=3.5, profile="excited")
    generate_tone_wav(os.path.join(samples_dir, "sample_calm.wav"), duration=4.0, profile="calm")
    generate_tone_wav(os.path.join(samples_dir, "sample_neutral.wav"), duration=3.0, profile="neutral")
    
    print("\nSample generation complete. Files are saved in the 'samples/' directory.")

if __name__ == "__main__":
    main()
