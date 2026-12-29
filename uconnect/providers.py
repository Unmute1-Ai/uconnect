"""Pluggable speech providers. NVIDIA is the default.
No keys in code: env var names only. Hosted NIMs need an NVIDIA API key
(Matthew's step); self-hosted NIMs need a GPU. Neither is bundled."""
from __future__ import annotations
import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Provider:
    name: str
    asr: str
    tts: str
    speaker_id: str
    env_key: str        # name of env var holding the key, never the value
    note: str

PROVIDERS = {
    "nvidia": Provider(
        name="nvidia",
        asr="Nemotron ASR (NIM)",
        tts="Magpie TTS (NIM)",
        speaker_id="TitaNet speaker recognition (NIM)",
        env_key="NVIDIA_API_KEY",
        note="Default. Nemotron Voice Agent blueprint supports LiveKit/Pipecat. "
             "Hosted NIM API or self-hosted NIM containers on GPU."),
    "openai": Provider("openai", "Whisper", "OpenAI TTS", "none (use TitaNet)",
                       "OPENAI_API_KEY", "Fallback only."),
    "elevenlabs": Provider("elevenlabs", "Scribe", "ElevenLabs TTS",
                           "none (use TitaNet)", "ELEVENLABS_API_KEY",
                           "Fallback only."),
}
DEFAULT_PROVIDER = "nvidia"

def get_provider(name: str | None = None) -> Provider:
    key = (name or os.environ.get("UCONNECT_PROVIDER") or DEFAULT_PROVIDER).lower()
    if key not in PROVIDERS:
        raise ValueError(f"unknown provider {key!r}; choose from {sorted(PROVIDERS)}")
    return PROVIDERS[key]

def provider_ready(p: Provider) -> bool:
    """Presence check only. Never reads or returns the key value."""
    return bool(os.environ.get(p.env_key))
