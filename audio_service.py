import os
from gtts import gTTS
from config import Config

def generate_audio(text: str, card_id: int) -> str:
    """
    Generate audio file for English word using Google TTS
    
    Args:
        text: English word to convert to speech
        card_id: ID of the card for filename
    
    Returns:
        Path to generated audio file
    """
    try:
        # Clean text for TTS
        clean_text = text.strip().lower()
        
        # Create filename
        filename = f"card_{card_id}_audio.mp3"
        filepath = os.path.join(Config.AUDIO_FOLDER, filename)
        
        # Generate audio
        tts = gTTS(text=clean_text, lang='en', slow=False)
        tts.save(filepath)
        
        return filepath
    except Exception as e:
        print(f"Error generating audio: {e}")
        raise

