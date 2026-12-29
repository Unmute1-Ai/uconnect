import io, sys
sys.path.insert(0, ".")
from uconnect.cli import AliveCLI, orb_frame, render, waveform
from uconnect.core import GateResult, VoiceIdentity
from uconnect.payments import U1Rail, UConnectPayments

def test_orb_moves_and_has_seal():
    a, b = orb_frame(0.0), orb_frame(1.3)
    assert a != b and any("◉" in ln for ln in a)

def test_waveform_moves():
    assert waveform(0.0) != waveform(0.7)
    assert len(waveform(0.0)) == 42

def test_render_plain_no_color():
    s = render(0, "listening", color=False)
    assert "\033[" not in s and "UConnect" in s and "pay" in s

def test_cli_commands_stop_at_gate():
    out = io.StringIO(); cli = AliveCLI(out=out, color=False)
    cli.handle("text Justin running late")
    assert "readback" in out.getvalue() and cli.pending is not None
    cli.handle("approve")
    assert "gate PERMIT" in out.getvalue()

def test_cli_pay_flow_receipt():
    out = io.StringIO(); cli = AliveCLI(out=out, color=False)
    cli.handle("pay Justin 25")
    assert "Send $25.00 to Justin" in out.getvalue()
    cli.handle("approve")
    v = out.getvalue()
    assert "SETTLED_AFTER_PENDING" in v and "NO_EXTERNAL_SETTLEMENT" in v
    assert cli.rail.conserved()

def _payments():
    rail = U1Rail({"Matthew": 500_000})
    voice = VoiceIdentity(enrollment_label="matthew-voice-v1")
    return rail, UConnectPayments(rail, voice)

def test_readback_exact():
    _, p = _payments()
    ins = p.propose("Matthew", "Justin", 2500)
    assert ins.readback() == ("Send $25.00 to Justin from Matthew. "
                              "Say approve to send.")

def test_voice_approval_permit_and_receipt():
    rail, p = _payments()
    ins = p.propose("Matthew", "Justin", 2500)
    result, receipt = p.approve_and_send(
        ins, approved_recipient="Justin", approved_amount_minor=2500,
        voice_similarity=0.91)
    assert result is GateResult.PERMIT and receipt.status == "PENDING"
    settled = rail.batch()
    assert settled[0].status == "SETTLED_AFTER_PENDING"
    assert rail.balances["Justin"] == 2500 and rail.conserved()

def test_wrong_voice_denied():
    _, p = _payments()
    ins = p.propose("Matthew", "Justin", 2500)
    result, receipt = p.approve_and_send(
        ins, approved_recipient="Justin", approved_amount_minor=2500,
        voice_similarity=0.31)
    assert result is GateResult.DENY and receipt is None

def test_approval_drift_voids():
    _, p = _payments()
    ins = p.propose("Matthew", "Justin", 2500)
    result, receipt = p.approve_and_send(
        ins, approved_recipient="Justin", approved_amount_minor=25000,
        voice_similarity=0.91)
    assert result is GateResult.NEEDS_APPROVAL and receipt is None

def test_idempotent_and_conserved():
    rail, p = _payments()
    ins = p.propose("Matthew", "Justin", 2500)
    for _ in range(2):
        p.approve_and_send(ins, approved_recipient="Justin",
                           approved_amount_minor=2500, voice_similarity=0.91)
    assert len(rail.batch()) == 1
    assert rail.batch() == []                      # second batch: nothing
    assert rail.balances["Matthew"] == 500_000 - 2500
    assert rail.conserved()

def test_insufficient_balance():
    rail = U1Rail({"Matthew": 100})
    p = UConnectPayments(rail, VoiceIdentity(enrollment_label="v1"))
    ins = p.propose("Matthew", "Justin", 2500)
    try:
        p.approve_and_send(ins, approved_recipient="Justin",
                           approved_amount_minor=2500, voice_similarity=0.91)
        assert False
    except ValueError:
        assert rail.conserved()

if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"): fn(); print("ok", name)
