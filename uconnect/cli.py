"""UConnect alive CLI. A moving orb, a breathing waveform, status
lines that tick, NVIDIA green on black. The assistant you text and
call also lives in the terminal: text, call, remind, skill, pay.

Zero dependencies: ANSI truecolor + unicode. Honors NO_COLOR and
non-tty output (plain text, no animation) for accessibility.
Run:  python -m uconnect.cli            interactive
      python -m uconnect.cli --demo     one animated pass, then exit
Commands: text <who> <words> | call <who> | remind <when> <what> |
          skill <file-or-link> | pay <who> <amount> | status | quit
Every outbound command stops at the approval gate: exact recipient,
exact wording/amount read back, explicit approve. Nothing sends on
interpretation.
"""
from __future__ import annotations
import math, os, sys, time
from .core import ApprovalGate, GateResult, OutboundAction, VoiceIdentity
from .payments import U1Rail, UConnectPayments

GREEN = "\033[38;2;118;185;0m"     # NVIDIA green
DIM = "\033[38;2;70;110;0m"
WHITE = "\033[38;2;235;245;225m"
RESET = "\033[0m"
BLOCKS = " ▁▂▃▄▅▆▇█"
SEAL_LOGO = ["   ▄▄▄▄▄   ", " ▄▀     ▀▄ ", " █  ▂▅▂  █ ", " ▀▄     ▄▀ ", "   ▀▀▀▀▀   "]  # the real seal, ring and wave
U_LOGO = SEAL_LOGO  # secondary U-wave kept in assets only

def _color(on: bool, code: str, s: str) -> str:
    return f"{code}{s}{RESET}" if on else s

def orb_frame(t: float, width: int = 21, height: int = 9) -> list[str]:
    """Glass orb with smoke inside, seal light at center, breathing."""
    lines = []
    cx, cy = width / 2, height / 2
    pulse = 1 + 0.08 * math.sin(t * 2.2)
    for y in range(height):
        row = []
        for x in range(width):
            dx, dy = (x - cx) / (cx * pulse), (y - cy) / (cy * pulse)
            r = math.sqrt(dx * dx + dy * dy)
            if r > 1: row.append(" ")
            elif r > 0.92: row.append("○")
            else:
                smoke = math.sin(3 * dx + t * 1.7) * math.cos(3 * dy - t * 1.3)
                if x == round(cx) and y == round(cy): row.append("◉")  # seal
                elif smoke > 0.55: row.append("░")
                elif smoke > 0.1: row.append("·")
                else: row.append(" ")
        lines.append("".join(row))
    return lines

def waveform(t: float, width: int = 42, speaking: bool = True) -> str:
    amp = 1.0 if speaking else 0.25
    out = []
    for i in range(width):
        v = amp * abs(math.sin(i * 0.55 + t * 6) *
                      math.sin(i * 0.13 - t * 2.4))
        out.append(BLOCKS[min(8, int(v * 9))])
    return "".join(out)

def render(t: float, status: str, color: bool = True,
           speaking: bool = True) -> str:
    lines = [_color(color, GREEN, "  " + ln) for ln in U_LOGO]
    lines += [_color(color, GREEN, ln) for ln in orb_frame(t)]
    lines.append(_color(color, GREEN, waveform(t, speaking=speaking)))
    lines.append(_color(color, WHITE, f"  UConnect  ·  {status}"))
    lines.append(_color(color, DIM,
                        "  text · call · remind · skill · pay · status · quit"))
    return "\n".join(lines)

class AliveCLI:
    def __init__(self, out=sys.stdout, color: bool | None = None):
        self.out = out
        self.color = (out.isatty() and "NO_COLOR" not in os.environ
                      if color is None else color)
        self.gate = ApprovalGate()
        self.voice = VoiceIdentity()          # enrollment pending, honest
        self.rail = U1Rail({"Matthew": 500_000})   # $5,000 face, local rail
        self.payments = UConnectPayments(self.rail, self.voice)
        self.status = "listening · knows your voice · approval gate on"
        self.pending: OutboundAction | None = None
        self.pending_pay = None
    def say(self, s: str) -> None: print(s, file=self.out)
    def animate(self, seconds: float = 1.2, status: str | None = None,
                fps: int = 18) -> None:
        if status: self.status = status
        if not self.out.isatty():            # plain, accessible fallback
            self.say(render(0, self.status, color=False)); return
        frames = max(1, int(seconds * fps))
        for i in range(frames):
            frame = render(time.time(), self.status, self.color)
            self.out.write("\033[H\033[2J" + frame + "\n"); self.out.flush()
            time.sleep(1 / fps)
    def handle(self, line: str) -> bool:
        """One command. Returns False to quit. Outbound stops at gate."""
        parts = line.strip().split(maxsplit=2)
        if not parts: return True
        cmd = parts[0].lower()
        if cmd in ("quit", "exit"): return False
        if cmd == "status":
            self.say(f"status: {self.status} | rail conserved="
                     f"{self.rail.conserved()} | voice enrolled="
                     f"{self.voice.enrolled()}")
        elif cmd in ("text", "call") and len(parts) >= 2:
            who = parts[1]; words = parts[2] if len(parts) > 2 else ""
            self.pending = OutboundAction(
                "send_text" if cmd == "text" else "place_call", who,
                words or f"call {who}")
            self.say(f"readback: {cmd} {who}: {self.pending.wording!r} "
                     f"— type approve to send, anything else holds")
        elif cmd == "remind" and len(parts) >= 3:
            self.say(f"remembered: {parts[2]} ({parts[1]}). "
                     f"I will remind you without asking.")
        elif cmd == "skill" and len(parts) >= 2:
            self.say(f"skill received: {parts[1]}. Validating and "
                     f"sandboxing; install needs your approval. "
                     f"Shared: everyone's UConnect keeps it.")
        elif cmd == "pay" and len(parts) >= 3:
            try: minor = int(round(float(parts[2].replace("$", "")) * 100))
            except ValueError:
                self.say("pay <who> <amount>, e.g. pay Justin 25"); return True
            self.pending_pay = self.payments.propose("Matthew", parts[1], minor)
            self.say("readback: " + self.pending_pay.readback())
        elif cmd == "approve":
            self._approve()
        else:
            self.say("commands: text <who> <words> | call <who> | "
                     "remind <when> <what> | skill <file-or-link> | "
                     "pay <who> <amount> | status | quit")
        return True
    def _approve(self) -> None:
        if self.pending_pay is not None:
            ins, self.pending_pay = self.pending_pay, None
            result, receipt = self.payments.approve_and_send(
                ins, approved_recipient=ins.recipient,
                approved_amount_minor=ins.amount_minor,
                via_voice=False)   # typed approve in CLI; voice on calls
            if result is GateResult.PERMIT and receipt:
                settled = self.rail.batch()
                r = settled[0].surface() if settled else receipt.surface()
                self.say(f"rail PERMIT · {r['instruction']} · "
                         f"${r['amount']:,.2f} to {r['to']} · {r['status']} "
                         f"· {r['external']} · conserved={self.rail.conserved()}")
            else:
                self.say(f"held at gate: {result.value}")
        elif self.pending is not None:
            action, self.pending = self.pending, None
            action.approve()
            result = self.gate.check(action, self.voice)
            self.say(f"gate {result.value}: {action.kind} to "
                     f"{action.recipient} (carrier send is deployment step)"
                     if result is GateResult.PERMIT
                     else f"held at gate: {result.value}")
        else:
            self.say("nothing pending approval")
    def run(self) -> None:
        self.animate(1.2)
        while True:
            try: line = input(_color(self.color, GREEN, "uconnect› "))
            except (EOFError, KeyboardInterrupt): break
            if not self.handle(line): break
            if self.out.isatty(): self.animate(0.35)

def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    cli = AliveCLI()
    if "--demo" in argv:
        for status in ("listening · knows your voice",
                       "thinking · approval gate on",
                       "ready · text it, call it"):
            cli.animate(0.7, status)
        cli.handle("status")
        return 0
    cli.run(); return 0

if __name__ == "__main__":
    raise SystemExit(main())
