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


def build_session():
    """Build the LiveKit AgentSession. Imported lazily so core logic
    and tests run without livekit-agents installed."""
    from livekit.agents import Agent, AgentSession  # noqa
    provider = get_provider()
    # Provider plugins are wired per deployment:
    #   nvidia (default): Nemotron ASR + Magpie TTS NIM endpoints,
    #     TitaNet for speaker verification before voice approvals.
    #     Nemotron Voice Agent blueprint supports LiveKit.
    #   fallbacks: openai / elevenlabs plugins from livekit-agents.
    raise NotImplementedError(
        f"Wire {provider.name} plugins ({provider.asr} / {provider.tts}) "
        f"with {provider.env_key} set, plus LiveKit server URL/keys. "
        "See README honest gaps.")


if __name__ == "__main__":
    try:
        from livekit.agents import cli, WorkerOptions  # noqa
    except ImportError:
        raise SystemExit(
            "livekit-agents not installed. Run: pip install -r requirements.txt")
    raise SystemExit("Scaffold: wire provider plugins in build_session() first. "
                     "See README.")
