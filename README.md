# UConnect

![UConnect logo: the real Unmute1AI seal](assets/uconnect-seal-logo.png)

Logo: the real Unmute1AI seal, `assets/uconnect-seal-logo.png` / `.svg`.
Favicon: `assets/favicon.ico` / `assets/favicon.svg` (seal). PNG sizes
16–1024 in `assets/`. The U sound-wave mark is secondary only:
`assets/uconnect-uwave-secondary.svg`.

**The assistant everyone wants and needs. No interface. Text it, call it,
it knows your voice, and it reaches people for you.**

Accessibility first, always. The goal is not to make people fit into the
technology. The goal is to make technology work for people, without costing
independence, dignity, or autonomy.

Unmute1AI is an NVIDIA Inception member. Membership is not partnership.
Logo in `assets/` is original UConnect artwork in green-on-black theme
colors. No NVIDIA logo or trademark is used.

## The product

- **One number per person.** Save UConnect as a contact. That number is
  the whole interface. Add it to a group thread and it works in the group.
- **Text and call, both ways.** You reach it; it reaches people,
  businesses, and group threads for you.
- **It knows your voice.** Voice identity (TitaNet speaker recognition)
  is the gate for voice approvals. Enrollment reference lives in the
  vault; only its label ever appears on a surface.
- **Vault.** Web login stores documents, secrets, and photo reference.
  Surfaces show labels only. Secrets never appear in conversation.
- **Approval gate.** Nothing goes out in your name on interpretation.
  Exact recipient, exact wording, your explicit approval, every time.
  Anything new comes back to you first.
  *Intelligence proposes. Authority decides. Interpretation is never
  authorization.*
- **Remembers and reminds without asking.** Commitments from calls and
  texts are captured and reminded at the right time, unprompted.
  One ping, no stacking. Mute any topic.
- **Send it skills to learn.** Text it a skill file or link. It
  validates, sandboxes, and asks your approval before installing.
  No silent self-upgrading, ever. Installed skills work by voice/text.
  Skill knowledge is shared: one person teaches it, everyone's UConnect
  keeps it. Personal memory stays personal.
- **Video later.** Visual presence for video calls is a rollout phase,
  with live captions and signing space kept clear.
- **Payments on the U1 rail.** Say who and how much. UConnect reads
  back the exact recipient and exact amount, your voice approves, the
  rail settles with a receipt. No bank form; everything is inside the
  instruction. Conserved and idempotent; external settlement only when
  an honoring counterparty pays (`NO_EXTERNAL_SETTLEMENT` until then).
- **Alive CLI.** A terminal face that moves: breathing glass orb with
  smoke and seal light, live waveform, status lines, NVIDIA green on
  black. Commands for text, call, remind, skill, and pay, all behind
  the approval gate. Plain-text fallback for non-tty / `NO_COLOR`.
- **Pricing.** Basics free, extras $10/month.

## This build

Open-source voice on LiveKit Agents (Apache-2.0), self-hostable.
**NVIDIA is the default speech provider:**

| Layer | Default |
|---|---|
| ASR | Nemotron ASR (NIM) |
| TTS | Magpie TTS (NIM) |
| Voice identity | TitaNet speaker recognition (NIM) |
| Agent runtime | LiveKit Agents (Nemotron Voice Agent blueprint supports LiveKit/Pipecat) |

OpenAI and ElevenLabs are pluggable fallbacks (`UCONNECT_PROVIDER`).
Core gates have zero dependencies and are fully tested without any keys.

```
uconnect/core.py       approval gate, voice identity gate, vault labels
uconnect/providers.py  NVIDIA default, pluggable fallbacks, env names only
uconnect/reminders.py  proactive memory + reminders, one ping, mute topics
uconnect/skills.py     skill ingestion: validate, sandbox, approval, install
uconnect/payments.py   U1 rail payments: readback, voice approval, receipt
uconnect/cli.py        alive animated CLI: orb, waveform, commands
agent.py               LiveKit worker scaffold + system prompt
config/                SIP trunk template for a carrier DID
tests/                 28 tests, no keys needed
```

## Run

```bash
cd ~/workspace/uconnect-livekit
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest tests/ -q     # or run test files directly
cp .env.example .env                     # fill values locally, never commit
python agent.py dev                      # after provider wiring, see gaps
.venv/bin/python -m uconnect.cli         # alive CLI (try: pay Justin 25)
.venv/bin/python -m uconnect.cli --demo  # one animated pass
```

The worker dials out to the LiveKit server. This build exposes no ports,
deploys nothing, and sends nothing.

## Honest gaps

- **A real phone number still needs a carrier.** No open-source project
  mints PSTN numbers. Route: Vonage Startup Program credits (application
  in, API key step is Matthew's) or a Telnyx DID, then SIP trunk into
  LiveKit using `config/sip-trunk.example.json`. US texting needs 10DLC
  or verified toll-free registration, which takes days.
- **Keys are Matthew's step.** `NVIDIA_API_KEY` for hosted NIMs, or a GPU
  for self-hosted NIM containers. LiveKit server URL/keys likewise.
  No keys exist in this repo; `.env.example` holds names only.
- **Provider plugins not yet wired** to a live NIM endpoint.
  `build_session()` in `agent.py` names the exact wiring step.
- **Voice enrollment not done.** Gate logic is tested with similarity
  scores; real TitaNet enrollment/verification needs the NIM endpoint
  and Matthew's enrolled reference in the vault.
- **SMS path** arrives via carrier webhook into the same gate logic;
  not yet built. Group threads ride the carrier messaging profile.
- **Skill sandbox** is a validation gate plus approval here; the
  sandboxed first-run environment is a deployment step.
- **Not phone-tested.** Tests passing is not Matthew's confirmation.

## License

MIT. See `LICENSE`. Built by Unmute1AI, Inc. Accessibility first, always.
