"""UConnect payments on the U1 rail.

Say who and how much. UConnect reads back the exact recipient and exact
amount, your voice approves, the rail settles with a receipt. No bank
form: everything is inside the instruction.

This is the local rail stub: signed-instruction shape, pending ->
batch settle, idempotent (same instruction settles once, second batch
moves nothing), conserved (total in = total held, always). External
settlement happens only when an honoring counterparty pays; until then
status carries NO_EXTERNAL_SETTLEMENT and face value is never cash.
"""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field
from .core import ApprovalGate, GateResult, OutboundAction, VoiceIdentity

@dataclass
class PaymentInstruction:
    sender: str
    recipient: str          # exact recipient, as read back
    amount_minor: int       # minor units, e.g. cents
    unit: str = "USD_AGREED_VALUE"
    memo: str = ""
    nonce: int = 1
    @property
    def amount(self) -> float: return self.amount_minor / 100
    @property
    def instruction_id(self) -> str:
        body = json.dumps([self.sender, self.recipient, self.amount_minor,
                           self.unit, self.memo, self.nonce], sort_keys=True)
        return "ins_" + hashlib.sha256(body.encode()).hexdigest()[:24]
    def readback(self) -> str:
        """Exact readback the user hears before approving. Nothing vague."""
        return (f"Send ${self.amount:,.2f} to {self.recipient} "
                f"from {self.sender}. Say approve to send.")

@dataclass
class Receipt:
    instruction_id: str
    sender: str
    recipient: str
    amount_minor: int
    unit: str
    status: str             # PENDING | SETTLED_AFTER_PENDING
    external: str = "NO_EXTERNAL_SETTLEMENT"
    def surface(self) -> dict:
        return {"instruction": self.instruction_id, "from": self.sender,
                "to": self.recipient, "amount": self.amount_minor / 100,
                "unit": self.unit, "status": self.status,
                "external": self.external}

class U1Rail:
    """Local rail ledger. Conserved and idempotent by construction."""
    def __init__(self, balances: dict[str, int] | None = None):
        self.balances: dict[str, int] = dict(balances or {})   # minor units
        self.pending: dict[str, PaymentInstruction] = {}
        self.settled: dict[str, Receipt] = {}
        self._opening_total = sum(self.balances.values())
    def total(self) -> int:
        return sum(self.balances.values()) + sum(
            i.amount_minor for i in self.pending.values())
    def conserved(self) -> bool:
        return self.total() == self._opening_total
    def submit(self, ins: PaymentInstruction) -> Receipt:
        """PERMIT path only; gate check happens in UConnectPayments."""
        if ins.instruction_id in self.settled:
            return self.settled[ins.instruction_id]      # idempotent replay
        if ins.instruction_id in self.pending:
            return self._receipt(ins, "PENDING")          # idempotent replay
        if self.balances.get(ins.sender, 0) < ins.amount_minor:
            raise ValueError("insufficient rail balance")
        self.balances[ins.sender] -= ins.amount_minor
        self.pending[ins.instruction_id] = ins
        return self._receipt(ins, "PENDING")
    def batch(self) -> list[Receipt]:
        """Settle everything pending, once. Second batch moves nothing."""
        out = []
        for iid, ins in list(self.pending.items()):
            self.balances[ins.recipient] = \
                self.balances.get(ins.recipient, 0) + ins.amount_minor
            r = self._receipt(ins, "SETTLED_AFTER_PENDING")
            self.settled[iid] = r
            del self.pending[iid]
            out.append(r)
        return out
    def _receipt(self, ins: PaymentInstruction, status: str) -> Receipt:
        return Receipt(ins.instruction_id, ins.sender, ins.recipient,
                       ins.amount_minor, ins.unit, status)

class UConnectPayments:
    """Voice-approved payment flow over the rail, behind the same
    approval gate as texts and calls. Interpretation is never
    authorization: exact recipient + exact amount read back, explicit
    approval, voice identity verified when approval is by voice."""
    def __init__(self, rail: U1Rail, voice: VoiceIdentity):
        self.rail, self.voice, self.gate = rail, voice, ApprovalGate()
    def propose(self, sender: str, recipient: str, amount_minor: int,
                memo: str = "", nonce: int = 1) -> PaymentInstruction:
        if amount_minor <= 0: raise ValueError("amount must be positive")
        if not recipient.strip(): raise ValueError("recipient required")
        return PaymentInstruction(sender, recipient.strip(), amount_minor,
                                  memo=memo, nonce=nonce)
    def approve_and_send(self, ins: PaymentInstruction, *,
                         approved_recipient: str, approved_amount_minor: int,
                         voice_similarity: float | None = None,
                         via_voice: bool = True) -> tuple[GateResult, Receipt | None]:
        """Approval must match the readback exactly. Any drift between
        what was read back and what was approved voids the send."""
        action = OutboundAction(
            kind="payment", recipient=ins.recipient,
            wording=f"${ins.amount:,.2f}")
        if (approved_recipient == ins.recipient
                and approved_amount_minor == ins.amount_minor):
            action.approve()
        result = self.gate.check(action, self.voice,
                                 voice_similarity=voice_similarity,
                                 via_voice=via_voice)
        if result is not GateResult.PERMIT:
            return result, None
        return result, self.rail.submit(ins)
