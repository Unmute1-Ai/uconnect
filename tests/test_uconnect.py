import os, sys
from datetime import datetime, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from uconnect import (ApprovalGate, GateResult, OutboundAction, Vault,
                      VaultItem, VoiceIdentity, get_provider, ReminderEngine)

gate = ApprovalGate()
enrolled = VoiceIdentity(enrollment_label="matthew-voice-enrollment-v1")

def test_no_approval_no_send():
    a = OutboundAction("send_text", "Justin", "Running 10 minutes late")
    assert gate.check(a, enrolled) is GateResult.NEEDS_APPROVAL

def test_exact_approval_permits():
    a = OutboundAction("send_text", "Justin", "Running 10 minutes late")
    a.approve()
    assert gate.check(a, enrolled) is GateResult.PERMIT

def test_wording_change_voids_approval():
    a = OutboundAction("place_call", "Dentist office", "Confirm Tuesday 2pm")
    a.approve(); a.wording = "Cancel Tuesday"
    assert gate.check(a, enrolled) is GateResult.NEEDS_APPROVAL

def test_recipient_change_voids_approval():
    a = OutboundAction("send_text", "Justin", "On my way")
    a.approve(); a.recipient = "Someone else"
    assert gate.check(a, enrolled) is GateResult.NEEDS_APPROVAL

def test_empty_recipient_or_wording_denied():
    a = OutboundAction("send_text", "", "hi"); a.approve()
    assert gate.check(a, enrolled) is GateResult.DENY

def test_voice_gate_enrollment_and_threshold():
    a = OutboundAction("send_text", "Justin", "On my way"); a.approve()
    assert gate.check(a, VoiceIdentity(), 0.99, via_voice=True) is GateResult.NEEDS_ENROLLMENT
    assert gate.check(a, enrolled, 0.40, via_voice=True) is GateResult.DENY
    assert gate.check(a, enrolled, None, via_voice=True) is GateResult.DENY
    assert gate.check(a, enrolled, 0.91, via_voice=True) is GateResult.PERMIT

def test_vault_labels_only():
    v = Vault()
    v.add(VaultItem("passport scan", "document", "vault://docs/passport"))
    v.add(VaultItem("voice enrollment reference", "voice_reference", "vault://voice/v1"))
    surface = v.surface()
    assert surface[0]["label"] == "passport scan"
    assert all(set(i) == {"label", "kind", "reference"} for i in surface)

def test_nvidia_is_default_provider():
    p = get_provider()
    assert p.name == "nvidia" and "Nemotron" in p.asr
    assert "Magpie" in p.tts and "TitaNet" in p.speaker_id
    assert get_provider("openai").name == "openai"

def test_reminder_fires_at_lead_time_unprompted():
    r = ReminderEngine(lead=timedelta(minutes=30))
    due = datetime(2026, 12, 29, 15, 0)
    r.capture("Call the dentist back", due, topic="health", source="call")
    assert r.ping(due - timedelta(minutes=31)) == []
    pinged = r.ping(due - timedelta(minutes=30))
    assert [c.text for c in pinged] == ["Call the dentist back"]
    assert r.ping(due) == []  # already reminded, no repeat

def test_reminder_one_ping_no_stacking():
    r = ReminderEngine(lead=timedelta(minutes=30), min_gap=timedelta(minutes=15))
    t = datetime(2026, 12, 29, 15, 0)
    r.capture("First", t + timedelta(minutes=30))
    assert len(r.ping(t)) == 1
    r.capture("Second", t + timedelta(minutes=35))
    assert r.ping(t + timedelta(minutes=5)) == []       # gap suppresses
    assert len(r.ping(t + timedelta(minutes=16))) == 1  # then it lands

def test_reminder_muted_topic_stays_silent():
    r = ReminderEngine()
    r.mute("work")
    t = datetime(2026, 12, 29, 15, 0)
    r.capture("Standup notes", t, topic="work")
    r.capture("Pick up kids", t, topic="family")
    pinged = r.ping(t)
    assert [c.topic for c in pinged] == ["family"]
    r.unmute("work")
    assert [c.topic for c in r.ping(t + timedelta(minutes=20))] == ["work"]

def test_reminder_complete():
    r = ReminderEngine()
    t = datetime(2026, 12, 29, 15, 0)
    r.capture("Send invoice", t)
    assert r.complete("Send invoice") is True
    assert r.ping(t) == []
