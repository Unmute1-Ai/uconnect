# Carrier Number Setup — UConnect

Goal: one real DID that rings into LiveKit SIP, with SMS landing in the same approval gate.

## Decision: Vonage vs Telnyx

| | Vonage | Telnyx |
|---|---|---|
| Startup credits | Yes — Startup Program, application already in | No |
| DID provisioning | Dashboard or API | API-first, fast |
| SIP trunking | Native | Native |
| US SMS | 10DLC or verified toll-free, days | Messaging profile, faster for dev |
| Best for | Production, cost at scale | Getting a test number this week |

**Recommendation:** Telnyx DID now for a live test number. Vonage when the startup credits clear — swap the trunk, keep the same LiveKit dispatch rule.

## Steps (Telnyx path)

1. Create Telnyx account, buy a US DID (~$1/mo).
2. Create a SIP Connection pointing at your LiveKit SIP endpoint (LiveKit Cloud gives you `sip.example.sip.twilio.com`-style host; self-hosted: your server's public IP or hostname on 5060).
3. Copy `config/sip-trunk.example.json` → `config/sip-trunk.json`, fill `numbers`, `auth_username`, `auth_password`, `allowed_numbers`.
4. `lk sip inbound create config/sip-trunk.json` — saves the trunk ID.
5. Patch the dispatch rule's `trunk_ids` with the returned ID.
6. Call the number. LiveKit rings the `uconnect` agent into a room prefixed `uconnect-`.
7. SMS: attach a Telnyx messaging profile to the DID, webhook to your SMS ingress (not built yet — arrives via carrier webhook into the same gate logic).

## 10DLC (US texting, required)

- Brand registration: legal name Unmute1AI Inc., EIN, business address.
- Campaign: "accessibility assistant, transactional + conversational, opt-in via contact save."
- Takes 1–5 business days after submission. File as soon as the DID exists.
- Toll-free alternative: verify the toll-free number instead — sometimes faster.

## Vonage swap (later)

Same template. Vonage number + SIP trunking credentials go in the same JSON fields. 10DLC or toll-free verification still required for US SMS. Startup Program API key step is Matthew's.

## What never gets committed

`config/sip-trunk.json` is gitignored. Real credentials live only in the local env and the carrier dashboard.
