"""UConnect: no-interface assistant. Text it, call it, it reaches people
for you after your approval. Accessibility first, always."""
from .core import ApprovalGate, GateResult, OutboundAction, Vault, VaultItem, VoiceIdentity
from .providers import DEFAULT_PROVIDER, get_provider, provider_ready
from .reminders import Commitment, ReminderEngine
from .payments import PaymentInstruction, Receipt, U1Rail, UConnectPayments
__all__ = ["ApprovalGate", "GateResult", "OutboundAction", "Vault", "VaultItem",
           "VoiceIdentity", "DEFAULT_PROVIDER", "get_provider", "provider_ready",
           "Commitment", "ReminderEngine", "PaymentInstruction", "Receipt",
           "U1Rail", "UConnectPayments"]
