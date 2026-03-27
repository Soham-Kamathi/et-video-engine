import asyncio
import os
import uuid
from typing import List, Tuple
import edge_tts
from mutagen.mp3 import MP3
from schemas import Scene, MistralModel

# Voice mapping based on preference
# Voice mapping with Gendered options for more natural news delivery
VOICE_MAP = {
    'en-IN-W': 'en-IN-NeerjaNeural',     # English (India) - Female (Natural/Melodic)
    'en-IN-M': 'en-IN-PrabhatNeural',    # English (India) - Male
    'hi-IN-W': 'hi-IN-SwaraNeural',      # Hindi (India) - Female
    'hi-IN-M': 'hi-IN-MadhurNeural',     # Hindi (India) - Male
    'en-US-W': 'en-US-AvaNeural',        # English (US) - Female
    'en-US-M': 'en-US-ChristopherNeural',# English (US) - Male
    'en-GB-W': 'en-GB-SoniaNeural',      # English (UK) - Female
    'en-GB-M': 'en-GB-RyanNeural',       # English (UK) - Male
}

import random
import re

def _humanize_text(text: str) -> str:
    """Wrap text in basic SSML-like pauses for more natural breathing room."""
    # Add a short break after commas and a longer one after periods/questions
    text = text.replace(", ", ", <break time='250ms' /> ")
    text = re.sub(r'([\.!\?])\s+', r'\1 <break time="450ms" /> ', text)
    return text

async def generate_scene_audio(scene: Scene, voice_pref: str, output_dir: str) -> Tuple[str, float]:
    """Generate TTS audio for a single scene and return (file path, duration)."""
    if not scene.narration:
        return ("", 0.0)
        
    voice = VOICE_MAP.get(voice_pref, VOICE_MAP['en-IN-W'])
    
    # We use a static UUID prefix based on the scene ID to make it predictable for Remotion
    filename = f"scene_{scene.id}.mp3"
    filepath = os.path.join(output_dir, filename)
    
    # Randomize rate and pitch slightly (+/- 2%) to avoid mechanical monotony
    rate_var = 5 + random.randint(-2, 2)
    pitch_var = random.randint(-1, 2)
    
    # Apply pauses
    human_text = _humanize_text(scene.narration)
    
    # edge-tts is async
    communicate = edge_tts.Communicate(
        human_text, 
        voice, 
        rate=f"{rate_var:+}%", 
        pitch=f"{pitch_var:+}Hz"
    )
    await communicate.save(filepath)
    
    # Get exact duration
    audio = MP3(filepath)
    duration = float(audio.info.length)
    
    return (filepath, duration)

async def process_video_audio(scenes: List[Scene], voice_pref: str, job_id: str) -> List[Tuple[str, float]]:
    """
    Generate audio for all scenes concurrently.
    Returns a list of tuples: (relative_audio_file_path, exact_duration_seconds).
    """
    # Create the output directory for this job in the frontend public folder
    # so Remotion and the web preview can easily serve them
    public_dir = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "public", "audio", job_id)
    os.makedirs(public_dir, exist_ok=True)
    
    tasks = []
    for scene in scenes:
        tasks.append(generate_scene_audio(scene, voice_pref, public_dir))
        
    # Run all TTS generation in parallel
    results = await asyncio.gather(*tasks)
    
    # Convert absolute paths to relative URLs, preserving durations
    relative_results = []
    for filepath, duration in results:
        if filepath:
            rel_path = f"/audio/{job_id}/{os.path.basename(filepath)}"
            relative_results.append((rel_path, duration))
        else:
            relative_results.append(("", 0.0))
            
    return relative_results
