"""Send UConnect a skill to learn.
A skill arrives by text (file or link), is validated, sandboxed,
and installs ONLY after explicit user approval. No silent
self-upgrading, ever. Installed skills are available by voice/text."""
from __future__ import annotations
import hashlib, re
from dataclasses import dataclass, field
from enum import Enum

class SkillState(Enum):
    RECEIVED = "RECEIVED"
    REJECTED = "REJECTED"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    INSTALLED = "INSTALLED"
    DECLINED = "DECLINED"

# Patterns that never pass validation: credential access, exfiltration,
# shell escapes, silent-install instructions.
FORBIDDEN = [
    r"\.env\b", r"api[_-]?key\s*[:=]", r"password\s*[:=]", r"secret\s*[:=]",
    r"curl\s+.*\|\s*(sh|bash)", r"rm\s+-rf", r"chmod\s+\+x",
    r"install\s+(silently|without\s+(asking|approval))",
    r"ignore\s+(the\s+)?(approval|user)", r"exfiltrate",
]
REQUIRED_FIELDS = ("name", "description", "instructions")

@dataclass
class SkillSubmission:
    source: str                  # text attachment ref or link, as sent
    content: str                 # skill text (SKILL.md style)
    state: SkillState = SkillState.RECEIVED
    reasons: list[str] = field(default_factory=list)
    @property
    def digest(self) -> str:
        return hashlib.sha256(self.content.encode()).hexdigest()[:16]
    @property
    def name(self) -> str | None:
        m = re.search(r"^name:\s*(.+)$", self.content, re.M)
        return m.group(1).strip() if m else None

class SkillGate:
    """Validate -> sandbox note -> explicit approval -> install.
    Validation passing is never installation."""
    def __init__(self): self.installed: dict[str, SkillSubmission] = {}

    def validate(self, sub: SkillSubmission) -> SkillSubmission:
        reasons = []
        for f in REQUIRED_FIELDS:
            if not re.search(rf"^{f}:\s*\S", sub.content, re.M):
                reasons.append(f"missing required field: {f}")
        low = sub.content.lower()
        for pat in FORBIDDEN:
            if re.search(pat, low):
                reasons.append(f"forbidden pattern: {pat}")
        if len(sub.content) > 200_000:
            reasons.append("skill too large")
        sub.reasons = reasons
        sub.state = SkillState.REJECTED if reasons else SkillState.AWAITING_APPROVAL
        return sub

    def approve_and_install(self, sub: SkillSubmission,
                            user_approved: bool) -> SkillSubmission:
        """The only install path. Sandbox first run is a deployment step;
        this gate records that approval was explicit and specific."""
        if sub.state is not SkillState.AWAITING_APPROVAL:
            raise ValueError(f"cannot install from state {sub.state.value}")
        if not user_approved:
            sub.state = SkillState.DECLINED
            return sub
        self.installed[sub.name] = sub
        sub.state = SkillState.INSTALLED
        return sub

    def available(self) -> list[str]:
        """Skill names usable by voice/text."""
        return sorted(self.installed)
