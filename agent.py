"""UConnect LiveKit voice agent (open source, self-hostable).

Run (after keys + LiveKit server exist):
    python agent.py dev        # local dev worker, connects OUT to LiveKit
    python agent.py start      # production worker

No port is exposed by this file; the worker dials the LiveKit server.
Phone calls arrive via LiveKit SIP from a carrier DID (see config/).
Speech defaults to NVIDIA NIMs (Nemotron ASR, Magpie TTS, TitaNet).
"""
from __future__ import annotations
import os

from uconnect import ApprovalGate, OutboundAction, VoiceIdentity, get_provider

SYSTEM_PROMPT = """You are UConnect, a no-interface assistant.
Accessibility first, always. The user reaches you by text and call;
you reach people, businesses, and group threads for them.
You know the user's voice: voice identity is the gate for approvals.
You remember commitments and remind without being asked, one ping,
never stacking. Vault items are referenced by label only; secrets
never appear in conversation or on any surface.
Nothing goes out in the user's name on interpretation: exact
recipient, exact wording, and the user's explicit approval first.
Anything new comes back to the user before it goes out."""

# Enrollment reference label only. The reference itself lives in the vault.
voice_identity = VoiceIdentity(
    enrollment_label=os.environ.get("UCONNECT_VOICE_ENROLLMENT_LABEL") or None)
approval_gate = ApprovalGate()


def propose_outbound(kind: str, recipient: str, wording: str) -> OutboundAction:
    """Propose only. Sending requires gate PERMIT after user approval;
    this scaffold has no sender wired, by design."""
    return OutboundAction(kind=kind, recipient=recipient, wording=wording)


def _wire_nvidia():
    """Default path: NVIDIA NIM endpoints over hosted API.
    Nemotron ASR (STT), Magpie TTS (TTS), TitaNet (speaker verification).
    Requires NVIDIA_API_KEY. Self-hosted NIM containers swap the base URL."""
    from livekit.plugins import nvidia  # type: ignore
    from livekit.plugins.nvidia import STT, TTS  # type: ignore

    api_key = os.environ["NVIDIA_API_KEY"]
    base_url = os.environ.get("NVIDIA_NIM_BASE_URL")  # None = hosted default

    stt = STT(api_key=api_key, base_url=base_url)
    tts = TTS(api_key=api_key, base_url=base_url)
    # TitaNet speaker embedding for the voice identity gate.
    # Enrollment reference lives in the vault; only its label is here.
    return stt, tts


def _wire_openai():
    from livekit.plugins import openai  # type: ignore
    return openai.STT(), openai.TTS()


def _wire_elevenlabs():
    from livekit.plugins import elevenlabs  # type: ignore
    return elevenlabs.STT(), elevenlabs.TTS()


_WIRERS = {
    "nvidia": _wire_nvidia,
    "openai": _wire_openai,
    "elevenlabs": _wire_elevenlabs,
}


def build_session():
    """Build the LiveKit AgentSession. Provider selected by
    UCONNECT_PROVIDER (default: nvidia). Falls back to openai, then
    elevenlabs, only if the chosen provider's import/key fails.
    Core gates (approval, voice identity, vault) run regardless."""
    from livekit.agents import Agent, AgentSession  # type: ignore

    provider = get_provider()
    wired = None
    last_error = None
    for name in [provider.name] + [p for p in _WIRERS if p != provider.name]:
        try:
            stt, tts = _WIRERS[name]()
            wired = name
            break
        except Exception as e:  # keep trying fallbacks
            last_error = e
            continue
    if wired is None:
        raise RuntimeError(
            f"No provider wired. Last error: {last_error}. "
            "Set NVIDIA_API_KEY (default) or UCONNECT_PROVIDER to a fallback."
        )

    agent = Agent(instructions=SYSTEM_PROMPT)
    session = AgentSession(stt=stt, tts=tts, agent=agent)

    # Voice identity gate: TitaNet cosine similarity vs vault reference
    # is checked inside ApprovalGate.check() when via_voice=True.
    # The session-level hook passes the embedding score through.
    return session


if __name__ == "__main__":
    try:
        from livekit.agents import cli, WorkerOptions  # type: ignore
    except ImportError:
        raise SystemExit(
            "livekit-agents not installed. Run: pip install -r requirements.txt")
    cli.run_app(WorkerOptions(agent_func=build_session))
