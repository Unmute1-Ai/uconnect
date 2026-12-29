"""UConnect core gates. Intelligence proposes. Authority decides.
Interpretation is never authorization. No secrets ever stored here:
vault and voice enrollment are label/reference only."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum

class GateResult(Enum):
    PERMIT = "PERMIT"
    DENY = "DENY"
    NEEDS_APPROVAL = "NEEDS_APPROVAL"
    NEEDS_ENROLLMENT = "NEEDS_ENROLLMENT"

@dataclass
class VaultItem:
    label: str          # e.g. "passport scan", "voice enrollment reference"
    kind: str           # document | secret | photo | voice_reference
    reference: str      # opaque vault pointer, never the value itself
    def surface(self) -> dict:
        return {"label": self.label, "kind": self.kind, "reference": self.reference}

class Vault:
    """Labels only on any surface. Values live in the user's vault, not here."""
    def __init__(self): self._items: list[VaultItem] = []
    def add(self, item: VaultItem) -> None:
        if any(i.label == item.label for i in self._items):
            raise ValueError(f"duplicate vault label: {item.label}")
        self._items.append(item)
    def surface(self) -> list[dict]:
        return [i.surface() for i in self._items]

@dataclass
class VoiceIdentity:
    """Voice identity gate stub. Real check: TitaNet speaker embedding
    cosine similarity vs enrolled reference (label only here)."""
    enrollment_label: str | None = None   # e.g. "matthew-voice-enrollment-v1"
    threshold: float = 0.72
    def enrolled(self) -> bool: return self.enrollment_label is not None
    def verify(self, similarity: float | None) -> GateResult:
        if not self.enrolled(): return GateResult.NEEDS_ENROLLMENT
        if similarity is None: return GateResult.DENY
        return GateResult.PERMIT if similarity >= self.threshold else GateResult.DENY

@dataclass
class OutboundAction:
    kind: str                 # send_text | place_call | booking | payment | commitment
    recipient: str            # exact recipient, as approved
    wording: str              # exact wording, as approved
    approved: bool = False
    approved_recipient: str | None = None
    approved_wording: str | None = None
    def approve(self) -> None:
        self.approved = True
        self.approved_recipient, self.approved_wording = self.recipient, self.wording

class ApprovalGate:
    """Nothing goes out in the user's name on interpretation.
    Exact recipient + exact wording + explicit approval, every time.
    Any change after approval voids it."""
    def check(self, action: OutboundAction, voice: VoiceIdentity,
              voice_similarity: float | None = None,
              via_voice: bool = False) -> GateResult:
        if not action.recipient.strip() or not action.wording.strip():
            return GateResult.DENY
        if via_voice:
            v = voice.verify(voice_similarity)
            if v is not GateResult.PERMIT: return v
        if not action.approved: return GateResult.NEEDS_APPROVAL
        if action.approved_recipient != action.recipient: return GateResult.NEEDS_APPROVAL
        if action.approved_wording != action.wording: return GateResult.NEEDS_APPROVAL
        return GateResult.PERMIT
