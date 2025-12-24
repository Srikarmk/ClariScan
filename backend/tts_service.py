"""
ElevenLabs Text-to-Speech service for generating audio from radiology summaries.
"""

import os
import time
from typing import Optional, Tuple
from elevenlabs.client import ElevenLabs
from elevenlabs import VoiceSettings


class TTSService:
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize ElevenLabs TTS service.
        
        Args:
            api_key: ElevenLabs API key (or set ELEVENLABS_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("ELEVENLABS_API_KEY")
        if not self.api_key:
            raise ValueError("ELEVENLABS_API_KEY not found")
        
        # Initialize ElevenLabs client
        self.client = ElevenLabs(api_key=self.api_key)
        
        # Get available voices and set default voice
        self.default_voice_id = self._get_default_voice()
        
        # Default voice settings - professional and clear
        self.voice_settings = VoiceSettings(
            stability=0.5,
            similarity_boost=0.75,
            style=0.0,
            use_speaker_boost=True
        )
    
    def _get_default_voice(self) -> str:
        """
        Get a valid voice ID from available voices.
        Tries to get the first available voice, or uses a common default.
        """
        try:
            # Get all available voices
            voices = self.client.voices.get_all()
            if voices and len(voices.voices) > 0:
                # Use the first available voice
                voice_id = voices.voices[0].voice_id
                voice_name = voices.voices[0].name
                print(f"Using voice: {voice_name} ({voice_id})")
                return voice_id
        except Exception as e:
            print(f"Warning: Could not fetch voices: {e}")
        
        # Fallback - use Roger which we know is available from the test
        # This is commonly available in free tier accounts
        fallback_voice = "CwhRBWXzGAHq8TQ4Fs17"  # Roger
        print(f"Warning: Could not fetch voices, using fallback voice ID: {fallback_voice}")
        print("If this fails, the service will automatically retry with available voices on first use.")
        return fallback_voice
    
    def text_to_speech(
        self,
        text: str,
        voice: Optional[str] = None,  # Voice ID (uses default if not provided)
        model: str = "eleven_monolingual_v1"
    ) -> Tuple[bytes, float, bool]:
        """
        Convert text to speech using ElevenLabs.
        
        Args:
            text: Text to convert to speech
            voice: Voice ID (uses default if not provided)
            model: ElevenLabs model to use
            
        Returns:
            Tuple of (audio_bytes, latency_ms, success)
        """
        start_time = time.time()
        
        # Use default voice if not specified
        voice_id = voice or self.default_voice_id
        
        try:
            # Generate audio using the client's text_to_speech service
            audio_generator = self.client.text_to_speech.convert(
                voice_id=voice_id,
                text=text,
                model_id=model,
                voice_settings=self.voice_settings
            )
            
            # Convert generator to bytes
            audio = b''.join(audio_generator)
            
            latency_ms = (time.time() - start_time) * 1000
            return audio, latency_ms, True
            
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            error_msg = str(e)
            print(f"ElevenLabs API error: {error_msg}")
            
            # If voice not found, try to get available voices and retry
            if "voice_not_found" in error_msg.lower() or "404" in error_msg or "voice" in error_msg.lower():
                try:
                    print("Voice not found, fetching available voices...")
                    voices = self.client.voices.get_all()
                    if voices and len(voices.voices) > 0:
                        available_voices = [f"{v.name} ({v.voice_id})" for v in voices.voices[:5]]
                        print(f"Available voices: {', '.join(available_voices)}")
                        # Update default voice and retry with the first available voice
                        new_voice_id = voices.voices[0].voice_id
                        if voice_id != new_voice_id:
                            print(f"Retrying with voice: {voices.voices[0].name} ({new_voice_id})")
                            self.default_voice_id = new_voice_id  # Update default for future calls
                            return self.text_to_speech(text, voice=new_voice_id, model=model)
                except Exception as retry_error:
                    print(f"Could not fetch voices for retry: {retry_error}")
            
            return b'', latency_ms, False
    
    def generate_summary_audio(
        self,
        summary: str,
        urgency_level: str
    ) -> Tuple[bytes, float, bool]:
        """
        Generate audio for radiology summary with urgency context.
        
        Args:
            summary: Plain language summary text
            urgency_level: One of Low, Moderate, Critical
            
        Returns:
            Tuple of (audio_bytes, latency_ms, success)
        """
        # Prefix with urgency level for context
        urgency_prefix = {
            "Critical": "URGENT FINDING: ",
            "Moderate": "Important finding: ",
            "Low": ""
        }.get(urgency_level, "")
        
        full_text = f"{urgency_prefix}{summary}"
        
        return self.text_to_speech(full_text)


# Example usage
if __name__ == "__main__":
    import tempfile
    import os
    
    service = TTSService()
    
    sample_text = """
    The CT scan shows a large bleeding area in the right side of the brain, 
    measuring about 4.5 by 3.2 centimeters. This is causing pressure and pushing 
    brain structures to the left by about 8 millimeters. This is a serious finding 
    that requires immediate neurosurgical evaluation.
    """
    
    print("Generating audio...")
    audio_bytes, latency, success = service.generate_summary_audio(
        sample_text,
        urgency_level="Critical"
    )
    
    if success:
        print(f"Success! Latency: {latency:.2f}ms")
        print(f"Audio size: {len(audio_bytes)} bytes")
        
        # Save to temp file for testing
        with tempfile.NamedTemporaryFile(mode='wb', suffix='.mp3', delete=False) as f:
            f.write(audio_bytes)
            print(f"Audio saved to: {f.name}")
    else:
        print("Failed to generate audio")
