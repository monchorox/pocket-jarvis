import os
from pathlib import Path
from dotenv import load_dotenv

from memory import format_memory_for_prompt
from presets import PRESETS

ENV_PATH = Path(__file__).parent / ".env"
load_dotenv(ENV_PATH)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
JARVIS_MODEL = os.getenv("JARVIS_MODEL", "gemini-3.8-live").strip()
JARVIS_PRESET = os.getenv("JARVIS_PRESET", "jarvis").strip()
JARVIS_VOICE = os.getenv("JARVIS_VOICE", "").strip()
JARVIS_VOICE_FX = os.getenv("JARVIS_VOICE_FX", "jarvis").strip().lower()
JARVIS_SFX = os.getenv("JARVIS_SFX", "on").strip().lower()
JARVIS_AUDIO_MODE = os.getenv("JARVIS_AUDIO_MODE", "speakers").strip().lower()
JARVIS_SILENCE_SAVER = os.getenv("JARVIS_SILENCE_SAVER", "on").strip().lower()
JARVIS_VAD_THRESHOLD = int(os.getenv("JARVIS_VAD_THRESHOLD", "200").strip() or "200")
JARVIS_MONITOR_MINUTES = int(os.getenv("JARVIS_MONITOR_MINUTES", "30").strip() or "30")
JARVIS_WORKSPACE = os.getenv("JARVIS_WORKSPACE", r"C:\r").strip()
JARVIS_CUSTOM_PROMPT = os.getenv("JARVIS_CUSTOM_PROMPT", "").strip()

# Gemini Live API native PCM audio formats
INPUT_SAMPLE_RATE = 16000
OUTPUT_SAMPLE_RATE = 24000
CHANNELS = 1
CHUNK_FRAMES = 1024  # ~64ms at 16kHz


def resolve_persona(preset_id: str | None = None, voice_override: str | None = None) -> tuple[str, str, str]:
    """Return (preset_id, voice_name, system_instruction)."""
    pid = (preset_id or JARVIS_PRESET or "jarvis").strip()
    preset = PRESETS.get(pid) or PRESETS["jarvis"]
    voice = (voice_override or JARVIS_VOICE or preset.default_voice).strip()

    if JARVIS_CUSTOM_PROMPT:
        instruction = JARVIS_CUSTOM_PROMPT.format(workspace=JARVIS_WORKSPACE)
    else:
        instruction = preset.system_prompt.format(workspace=JARVIS_WORKSPACE)

    mem_block = format_memory_for_prompt()
    if mem_block:
        instruction = f"{instruction}\n{mem_block}"

    return preset.id, voice, instruction
