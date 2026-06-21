# AGENTS.md — SunPath AI Build Specification

This file is the single source of truth for any coding agent building this project. It contains the full database schema, the full state machine logic, the discount formula, the GDPR data-handling rules, and the build order. Do not invent schema, formulas, or business logic that conflicts with this document. Where this document is silent, prefer the simplest correct implementation and leave a `// TODO(spec-gap):` comment rather than guessing on anything involving money, consent, or customer contact.

If you are an autonomous agent reading this for the first time: read this entire file before writing any code. Build in the order given in Section 11. Do not skip the guardrail logic in Sections 5 and 6 to "get something working faster" — those guardrails are the product, not polish.

---

## 0. Project Summary

SunPath AI is a decision-support system for solar installers. It does **not** contact customers fully autonomously. It is an AI co-pilot that:

1. Profiles a customer from intake data.
2. Computes a live, event-driven Ghost Risk score (likelihood the lead goes cold).
3. Drives a one-day-cadence, multi-channel follow-up sequence after a quote is sent.
4. Classifies inbound customer replies and routes them (objection handling, appointment booking, buying-signal escalation, human handoff).
5. Proposes discounts that are mathematically incapable of dropping company profit below €100 on a deal.
6. Logs every consent, every AI decision, and every state change for GDPR auditability.
7. Surfaces all of the above on an installer/sales-manager dashboard.

**The core IP is the state machine in Section 4, not the UI.** An agent that builds a polished dashboard around a single-shot "generate one ad" call has not built this product. If you find yourself about to skip the response-classification logic or the discount ceiling enforcement to ship something visual faster, stop — that is the wrong tradeoff for this project.

---

## 1. Tech Stack (fixed — do not substitute without asking)

| Layer | Choice |
|---|---|
| Frontend | Next.js 15 (App Router), TypeScript, TailwindCSS, shadcn/ui, Recharts |
| Backend | FastAPI (Python 3.11+) |
| Database | PostgreSQL 15+ |
| ORM | Prisma (used from a thin Node/TS service layer) **or** SQLAlchemy if backend is pure FastAPI — pick ONE and be consistent; do not mix ORMs across services |
| AI | Claude (Anthropic API) — model string to use: `claude-sonnet-4-6` unless the user specifies otherwise |
| Background jobs / scheduling | A real job scheduler is required (e.g. APScheduler if staying in Python, or a Postgres-backed queue like `pg-boss` if in Node). **Do not implement the Day 0–7 cadence with a naive `setTimeout` or a single cron that just fires once a day** — see Section 4.5 for why this must be event-driven, not purely batch.
| Calendar | InstallerAvailability table (Section 3) is source of truth; optional real calendar sync (Google Calendar API) is a v2 nice-to-have, not required for MVP |
| Maps & Property Data | Nominatim, OpenStreetMap, OSMnx |
| Deployment | Vercel (frontend), Railway (backend + Postgres) |
| Messaging providers | Email: any transactional provider (e.g. Postmark, SendGrid, Resend). SMS/WhatsApp: Twilio or equivalent. **Do not hardcode a provider name into core logic** — wrap each channel behind an interface (`EmailSender`, `SmsSender`, `WhatsAppSender`) so the provider is swappable. |

### Required environment variables

Create a `.env.example` at the project root with these keys (the user will supply real values — never commit real keys, never log them):

```
# Database
DATABASE_URL=postgresql://user:password@host:5432/sunpath

# AI
ANTHROPIC_API_KEY=

# Messaging
EMAIL_PROVIDER_API_KEY=
EMAIL_FROM_ADDRESS=
SMS_PROVIDER_ACCOUNT_SID=
SMS_PROVIDER_AUTH_TOKEN=
SMS_FROM_NUMBER=
WHATSAPP_PROVIDER_API_KEY=

# Maps
NOMINATIM_BASE_URL=https://nominatim.openstreetmap.org

# App config
APP_BASE_URL=
JWT_SECRET=
NODE_ENV=development

# Future CMP integration seam (leave blank until a real CMP is connected — see Section 7)
CMP_PROVIDER_NAME=
CMP_API_KEY=
```

**Agent instruction:** never invent a fallback that silently sends real email/SMS in development without these keys set. If a key is missing, the relevant `Sender` implementation should throw a clear startup error or fall back to a `ConsoleSender`/`LogOnlySender` stub that logs to console instead of sending — never fail silently and never substitute a different real provider than the one configured.

---

## 2. Repository Structure

```
sunpath/
├── AGENTS.md                      (this file)
├── .env.example
├── apps/
│   ├── web/                       (Next.js frontend)
│   │   ├── app/
│   │   │   ├── customers/[id]/page.tsx
│   │   │   ├── dashboard/page.tsx
│   │   │   ├── customers/new/page.tsx
│   │   │   └── api/...            (only if using Next API routes as a thin proxy — primary logic stays in backend/)
│   │   ├── components/
│   │   └── lib/
│   └── api/                       (FastAPI backend)
│       ├── main.py
│       ├── models/                (SQLAlchemy models — one file per table, matching Section 3)
│       ├── routers/
│       │   ├── customers.py
│       │   ├── quotes.py
│       │   ├── profiles.py
│       │   ├── strategy.py
│       │   ├── sequences.py       (Section 4 state machine lives here)
│       │   ├── discounts.py       (Section 5 guardrail logic — keep isolated, heavily tested)
│       │   ├── consent.py         (Section 7 GDPR logic)
│       │   ├── inbound.py         (webhook receivers for email/SMS/WhatsApp replies)
│       │   └── appointments.py
│       ├── services/
│       │   ├── ai_client.py       (single wrapped Anthropic client — see Section 6.4)
│       │   ├── senders/
│       │   │   ├── base.py        (Sender interface)
│       │   │   ├── email_sender.py
│       │   │   ├── sms_sender.py
│       │   │   ├── whatsapp_sender.py
│       │   │   └── log_only_sender.py
│       │   ├── ghost_risk.py      (Section 4.3/4.4 scoring — pure functions, unit-testable)
│       │   ├── discount_engine.py (Section 5 — pure function, unit-testable, no AI call)
│       │   ├── intent_classifier.py
│       │   └── scheduler.py       (drives the day-by-day cadence, Section 4.2)
│       └── tests/
│           ├── test_discount_engine.py   (MUST exist before this is considered done — see Section 5.5)
│           ├── test_ghost_risk.py
│           └── test_state_machine.py
└── docs/
    └── decisions.md               (agent appends a short note here any time it makes a judgment call not explicitly covered in this file)
```

---

## 3. Database Schema (authoritative — implement exactly)

Implement all tables below. Field names must match exactly so that frontend, backend, and AI prompt-building code stay consistent. Use UUIDs for all primary keys unless noted. All tables get `created_at` and `updated_at` timestamps even where not listed explicitly.

### 3.1 Customer
```
id                  uuid, pk
name                text
email               text
phone               text
address             text
city                text
country             text
house_size_m2        numeric
roof_size_m2          numeric
roof_orientation     text
annual_energy_usage  numeric
assigned_installer_id uuid, fk -> Installer.id
created_at           timestamptz
```

### 3.2 Quote
```
id                  uuid, pk
customer_id         uuid, fk -> Customer.id
system_size_kw       numeric
battery_included    boolean
quote_price          numeric            -- the price shown to the customer
cost_basis           numeric            -- REQUIRED. equipment + labor + overhead. Used ONLY by discount_engine.py. Never expose this field to the frontend customer-facing views or to the AI prompt layer — installer-only, internal margin data.
estimated_roi         numeric
payback_years         numeric
annual_savings        numeric
co2_offset            numeric
created_at            timestamptz
```
**Agent instruction:** `cost_basis` must never appear in any API response consumed by anything other than `discount_engine.py` and the installer-only quote-edit view. Do not include it in the payload sent to the AI client. This is a deliberate access-control boundary, not an oversight — treat a leak of this field into a customer-facing surface or an AI prompt as a bug severity equivalent to a security bug.

### 3.3 CustomerProfile
```
id                    uuid, pk
customer_id           uuid, fk -> Customer.id, unique
family_score          numeric (0-100)
investor_score        numeric (0-100)
environmentalist_score numeric (0-100)
skeptic_score         numeric (0-100)
confidence            numeric (0-100)
ghost_risk            numeric (0-100)   -- LIVE value, updated by ghost_risk.py on every event (Section 4.4)
close_probability     numeric (0-100)
current_state         text              -- one of the State Machine states, Section 4.1
updated_at            timestamptz
```

### 3.4 CustomerProfileHistory  *(new — required for the audit trail in Section 4.4)*
```
id              uuid, pk
customer_id     uuid, fk -> Customer.id
field_changed   text         -- e.g. "ghost_risk", "investor_score"
old_value       numeric
new_value       numeric
trigger_event   text         -- e.g. "email_opened", "reply_price_objection", "day_3_no_response"
created_at      timestamptz
```
**Agent instruction:** every write to `CustomerProfile.ghost_risk` or any `*_score` field MUST also insert a row here in the same transaction. This table is what makes "why did this jump to 80?" answerable in the dashboard (see Section 8.3). Do not implement score updates without this — it is not optional logging, it is a functional requirement.

### 3.5 InstallerNotes
```
id            uuid, pk
customer_id   uuid, fk -> Customer.id
note          text
created_at    timestamptz
```

### 3.6 Strategy
```
id                     uuid, pk
customer_id            uuid, fk -> Customer.id
recommended_strategy   text
option1                jsonb    -- { channel, angle, success_estimate, reason }
option2                jsonb
option3                jsonb    -- per original spec convention, option3 is the human-fallback option (e.g. physical visit / phone call)
created_at             timestamptz
```

### 3.7 Advertisements
```
id            uuid, pk
customer_id   uuid, fk -> Customer.id
type          text     -- facebook_ad | google_ad | email | whatsapp | landing_page | video_script
headline      text
description   text
cta           text
sequence_day  integer  -- nullable; which day of the cadence (Section 4.2) this was generated for, if applicable
generated_at  timestamptz
```

### 3.8 SequenceState  *(new — required, this is the state machine's backing table)*
```
id                  uuid, pk
customer_id         uuid, fk -> Customer.id, unique
current_state       text         -- enum, see Section 4.1
sequence_day        integer      -- 0-7, which day of the cadence we're on
last_touch_at        timestamptz
last_touch_channel   text
next_touch_due_at    timestamptz  -- drives the scheduler, Section 4.5
ghosted_at           timestamptz  -- nullable
won_lost             text         -- nullable: 'won' | 'lost'
won_lost_reason      text         -- nullable
updated_at           timestamptz
```

### 3.9 InboundMessage  *(new — required for the response branch, Section 4.3)*
```
id                  uuid, pk
customer_id         uuid, fk -> Customer.id
channel             text     -- email | sms | whatsapp
raw_content          text     -- store verbatim for audit, but see Section 7.3 before passing to AI
classified_intent    text     -- nullable until processed: price_objection | scheduling_request | technical_doubt | buying_signal | decline | unclear
extracted_entities   jsonb    -- e.g. { "requested_slot_type": "site_visit" }
received_at          timestamptz
processed_at         timestamptz  -- nullable until the classifier has run
```

### 3.10 InstallerAvailability  *(new — required for real appointment booking, Section 4.6)*
```
id              uuid, pk
installer_id    uuid, fk -> Installer.id
date            date
start_time      time
end_time        time
slot_type       text     -- phone_consult | site_visit
is_booked       boolean default false
```

### 3.11 AppointmentBooking  *(new)*
```
id                  uuid, pk
customer_id         uuid, fk -> Customer.id
availability_id     uuid, fk -> InstallerAvailability.id
slot_type           text
confirmed_at        timestamptz
calendar_invite_sent boolean default false
```

### 3.12 ConsentRecord  *(new — required, GDPR. See Section 7.1. Do not skip or simplify into a boolean on Customer.)*
```
id                  uuid, pk
customer_id         uuid, fk -> Customer.id
channel             text     -- email | sms | whatsapp | phone | postal
purpose             text     -- marketing_followup | appointment_logistics | service_communications
lawful_basis        text     -- consent | contract | legitimate_interest
consent_given_at    timestamptz
consent_source       text     -- e.g. "intake_form_v2"
withdrawn_at         timestamptz   -- nullable
cmp_reference_id     text          -- nullable, populated once a real CMP is integrated (Section 7.6)
```

### 3.13 DiscountOffer  *(new — required, Section 5. Every discount the system proposes or sends must be logged here, approved or not.)*
```
id                  uuid, pk
customer_id         uuid, fk -> Customer.id
quote_id            uuid, fk -> Quote.id
offer_type          text     -- non_price_incentive | price_discount
incentive_detail    text     -- e.g. "free_year_1_maintenance" or a € amount description
discount_amount      numeric  -- nullable, only for price_discount type
max_allowed_at_time  numeric  -- snapshot of what discount_engine.py computed as the ceiling at proposal time, for audit
proposed_by          text     -- always "ai_draft" at creation
approved_by_installer_id uuid -- nullable until approved
approved_at          timestamptz  -- nullable
sent_at              timestamptz  -- nullable
created_at           timestamptz
```
**Agent instruction:** there is no code path in this system where a `DiscountOffer` row transitions to `sent_at` being set without `approved_by_installer_id` and `approved_at` also being set first. Enforce this with a database constraint or a check in the service layer, not just a UI convention — see Section 5.5.

### 3.14 Installer
```
id        uuid, pk
name      text
email     text
phone     text
```

---

## 4. The Follow-Up State Machine

### 4.1 States (store in `SequenceState.current_state` and `CustomerProfile.current_state`)

```
QUOTE_SENT
AWAITING_RESPONSE
ENGAGED_NO_REPLY
OBJECTION_RAISED
APPOINTMENT_REQUESTED
APPOINTMENT_BOOKED
READY_TO_CLOSE
GHOSTED
HUMAN_HANDOFF
WON
LOST
```

Implement this as an actual enum/constant set shared between backend and frontend (e.g. a `states.py` and a generated TS type) — do not let these be loose strings scattered across files.

### 4.2 Day-by-day cadence (no-response branch)

This drives `next_touch_due_at` on `SequenceState`. Gaps are always **one day** between unanswered touches, per explicit product requirement — do not "improve" this into a slower 3/7/10-day cadence.

| Day | Trigger | Channel | Angle | Ghost Risk delta |
|---|---|---|---|---|
| 0 | Quote sent | Email | Personalized quote recap matched to dominant archetype score | baseline score set from intake (Section 4.3) |
| 1 | No open, no reply | SMS | Short, low-pressure: "Did the quote arrive OK?" | +8 if email also unopened |
| 2 | Still no response | Email | New angle: address the #1 stated concern from intake | +6 |
| 3 | Still no response | WhatsApp or SMS, whichever channel showed any prior engagement; if neither, use SMS | Social proof — a comparable local install, plain numbers | +6 |
| 4 | Still no response | Short video message (installer's own recorded voice if available; otherwise an AI-narrated avatar that is explicitly disclosed as AI-generated to the recipient — never present a synthetic voice/video as the installer without disclosure) | Personal, ~45 seconds, references their specific roof/quote numbers | +5 |
| 5 | Still no response | Email | Time-bound check-in; may include a non-price incentive offer per Section 5.3; only proposes a € discount if not already ruled out by margin | +5, mark "cooling" |
| 6 | Still no response | **Phone call task assigned to the human installer — not automated.** System provides AI-drafted talking points only. | n/a (human-led) | +10 |
| 7 | Still no response after the Day 6 human call attempt | — | Transition to `GHOSTED`. Stop sequence. Log for quarterly re-engagement only. | cap at 95 (never 100) |

**Agent instruction — do not skip this:** Day 6 must hard-stop full automation. Do not implement a Day 8, Day 9, etc. automated escalation "for completeness." If a human installer wants to keep going past Day 7, that is a manual action they take outside the automated sequence, not a system-driven step. This boundary exists for GDPR Article 22 reasons (Section 7.7) and is a deliberate design constraint, not a gap to fill in.

### 4.3 Ghost Risk — cold start (Day 0 only, before any behavioral data exists)

Implement in `services/ghost_risk.py` as a pure function `compute_cold_start_score(customer, quote, profile, installer_note_confidence) -> float`. Label this value in every API response and UI surface as an **estimate**, e.g. return it alongside a field like `is_estimate: true` until at least one live event has occurred.

```
score =
    0.25 * competitor_quotes_present   (0 or 100)
  + 0.20 * cost_concern_flag           (0 or 100)
  + 0.20 * skeptic_score               (already 0-100 from intake)
  + 0.20 * margin_tightness            (derived: lower (quote_price - cost_basis) ratio -> higher score)
  + 0.15 * (100 - installer_confidence) (installer confidence is 0-100, where 100 = very confident; invert it)
```
**Agent instruction:** these weights are explicitly labeled in this spec as a heuristic starting point, not a fitted model. Do not present them as more rigorous than that in any UI copy (e.g. avoid phrasing like "scientifically calculated risk" — use "estimated risk"). Do not silently change the weights without updating this file and `docs/decisions.md`.

### 4.4 Ghost Risk — live updates (from Day 0 onward, event-driven)

Implement in `services/ghost_risk.py` as `apply_event(current_score: float, event: str) -> float`, and every call to this function MUST also write a `CustomerProfileHistory` row (Section 3.4) in the same transaction.

```
email_or_sms_opened           -> score -= 4
link_clicked                  -> score -= 10
no_open_after_24h_on_a_touch  -> score += (per Day table above, Section 4.2)
reply_received_any_content    -> score -= 15
reply_classified_price_objection -> score += 10   (net effect after the -15 above is applied first)
reply_classified_buying_signal -> force score into 5-15 band, set current_state = READY_TO_CLOSE
appointment_booked             -> force score into 0-10 band, set current_state = APPOINTMENT_BOOKED
day_7_no_response              -> score = min(score, 95)   -- never let it reach 100
```
Clamp the score to [0, 100] after every operation except the explicit caps above, which are intentional exceptions to clamping.

### 4.5 Scheduler requirements

**Do not implement this as a single daily cron job that just checks "is it been N days."** Two separate mechanisms are required:

1. **A scheduled job** (e.g. runs hourly) that checks `SequenceState.next_touch_due_at <= now()` and, for any matching customer still in an unresponsive state, fires the next day's touch per the Section 4.2 table and recalculates `next_touch_due_at`.
2. **Event-driven triggers** (not on the schedule, fire immediately) for: inbound message received (Section 4.6), consent withdrawal (Section 7.2 — must take effect immediately, not at the next batch run), and explicit installer override actions. These cannot wait for the hourly job — a consent withdrawal that's still "pending" for up to an hour is a compliance gap.

### 4.6 Response branch — inbound message handling

Webhook endpoints in `routers/inbound.py` receive replies from each channel's provider and insert an `InboundMessage` row, then immediately call `services/intent_classifier.py`.

`intent_classifier.py` makes **one** Claude API call per inbound message that returns both the classification and a drafted response candidate in a single structured response (do not make two separate calls where one suffices — see Section 6.3 for the exact prompt contract).

Route by `classified_intent`:

| classified_intent | System action |
|---|---|
| `price_objection` | Set state `OBJECTION_RAISED`. Call `discount_engine.py` to compute current ceiling. Draft a reply (value reframe + non-price incentive, or discount only if margin allows). **Save as a pending `DiscountOffer`/draft message requiring installer approval — never auto-send.** |
| `scheduling_request` | Set state `APPOINTMENT_REQUESTED`. Query `InstallerAvailability` for the next 5 open slots matching the inferred `slot_type` from `extracted_entities`. Draft a reply containing 3 concrete slot options, not a vague "we'll be in touch." |
| `technical_doubt` | Set state `OBJECTION_RAISED`. Draft a reply using the customer's own stored property/weather data (Section 9), not generic boilerplate. |
| `buying_signal` | Set state `READY_TO_CLOSE`. Trigger an immediate installer notification (push + dashboard banner — this must not sit in a queue). Draft contract-next-steps message, queued for one-tap send. |
| `decline` | Set state `LOST`. Stop all sequence activity for this customer immediately. Record reason. No further automated contact of any kind. |
| `unclear` | Set state `HUMAN_HANDOFF`. **Do not let the AI draft a customer-facing reply for this category.** Notify installer to respond personally. |

Every branch above that updates `current_state` must also update the relevant `*_score` fields on `CustomerProfile` (e.g. a price objection should raise both `investor_score` and `skeptic_score`) and log to `CustomerProfileHistory`.

### 4.7 Appointment booking — implementation detail

1. On `scheduling_request`, query `InstallerAvailability where installer_id = customer.assigned_installer_id and is_booked = false and date >= today` ordered by date, limit 5, filtered by `slot_type`.
2. Draft reply includes the 3 best slots as both human-readable text and either an `.ics` attachment or a booking-confirmation link (`{APP_BASE_URL}/book/{availability_id}?customer={customer_id}` — this link should be a one-click confirm, not another form).
3. On confirmation (whichever channel the customer responds through, or the booking link), in one transaction: insert `AppointmentBooking`, set `InstallerAvailability.is_booked = true`, set `SequenceState.current_state = APPOINTMENT_BOOKED`, stop the automated sequence (clear `next_touch_due_at`), send a calendar invite via the email sender.

---

## 5. Discount Guardrail — Implement Exactly This Formula

This is the highest-risk piece of business logic in the system. Treat `discount_engine.py` as code that must never be wrong, the way you'd treat a payments calculation.

### 5.1 The formula

```python
def max_allowable_discount(quote_price: float, cost_basis: float, min_profit: float = 100.0) -> float:
    """
    Returns the maximum € amount that can be discounted from quote_price
    while guaranteeing at least `min_profit` euros of profit remain.
    Never returns a negative number — floors at 0.
    """
    max_discount = quote_price - cost_basis - min_profit
    return max(0.0, max_discount)
```

### 5.2 Enforcement rule — non-negotiable

**This ceiling is enforced in application code, before any AI-generated draft is created or shown to anyone, not as an instruction inside an AI prompt.** An AI prompt saying "don't discount more than X" is a suggestion a model can get wrong; a Python function that computes the number and a service-layer check that rejects anything above it is a guarantee. Implement it as the latter.

```python
# discounts.py router — pseudocode of the required flow
ceiling = max_allowable_discount(quote.quote_price, quote.cost_basis)
if ceiling <= 0:
    # No price discount possible. Fall through to non-price incentives only (Section 5.3).
    proposed_offer = build_non_price_incentive_offer(customer, profile)
else:
    proposed_discount = min(requested_or_calculated_discount, ceiling)  # hard clamp, always
    proposed_offer = build_price_discount_offer(customer, quote, proposed_discount)

# Regardless of branch: the offer is stored as a DiscountOffer row with approved_by_installer_id = NULL.
# It is NEVER sent until an installer explicitly approves it via the dashboard.
```

If you are implementing the AI drafting step and the model's output suggests a discount number, **the service layer must clamp or reject it against `ceiling` before storing it as a `DiscountOffer`** — never trust the number that comes back from the AI call directly into a customer-facing message.

### 5.3 Non-price incentive ladder (offered before any € discount, and always when `ceiling == 0`)

In priority order:
1. Free Year-1 maintenance visit
2. Extended workmanship warranty (+2 years)
3. Priority installation slot
4. Free smart monitoring add-on (if not already included in the quote)

Implement these as a simple ordered list/config, not hardcoded inline strings scattered through the codebase — a sales manager should be able to edit this ladder without a code change eventually (config table or JSON config file is fine for MVP).

### 5.4 Discount approval flow (mandatory human gate)

Every `DiscountOffer`, regardless of type, is created with `approved_by_installer_id = NULL`. The dashboard must show pending offers requiring one tap to approve before `sent_at` can be set. Do not build a "auto-approve if under X€" shortcut, even if it seems convenient — this gate is intentional (see Section 7.7 on Article 22).

### 5.5 Required tests

`tests/test_discount_engine.py` must include at minimum:
- `quote_price=5000, cost_basis=3500` → ceiling should be `1400` (5000 - 3500 - 100)
- `quote_price=5000, cost_basis=4950` → ceiling should be `0` (thin margin, no discount possible)
- `quote_price=5000, cost_basis=5200` → ceiling should be `0`, never negative (already underwater before any discount)
- A test asserting that no code path can produce a `DiscountOffer` with `discount_amount > max_allowed_at_time`
- A test asserting `sent_at` cannot be set while `approved_by_installer_id IS NULL` (constraint or service-layer check, your choice — but it must exist and be tested)

Do not consider Section 5 "done" until these tests exist and pass.

---

## 6. AI Integration

### 6.1 Single wrapped client

All Claude API calls go through `services/ai_client.py`. Do not call the Anthropic SDK directly from routers or other services — wrap it so prompt construction, model selection, and the data-minimization filtering in Section 7.3 happen in exactly one place.

```python
# services/ai_client.py — shape, not literal final code
class SunPathAIClient:
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6"):
        ...

    def generate_strategy(self, minimized_customer_payload: dict) -> dict:
        """Returns the structured strategy JSON per the contract in 6.2."""

    def classify_and_draft_reply(self, inbound_message: str, minimized_context: dict) -> dict:
        """Returns {classified_intent, extracted_entities, drafted_reply} per 6.3."""
```

### 6.2 Strategy-generation prompt contract

System prompt must instruct the model to return **JSON only**, matching this exact shape (extend cautiously, do not remove fields):

```json
{
  "customer_profile": { "family_score": 0, "investor_score": 0, "environmentalist_score": 0, "skeptic_score": 0, "confidence": 0 },
  "ghost_risk_assessment": { "estimated_score": 0, "reasoning": "string" },
  "top_3_strategies": [
    { "option": 1, "channel": "string", "approach": "string", "success_estimate": 0, "reason": "string" },
    { "option": 2, "channel": "string", "approach": "string", "success_estimate": 0, "reason": "string" },
    { "option": 3, "channel": "string", "approach": "string", "success_estimate": 0, "reason": "string" }
  ],
  "advertisements": {
    "facebook_ad": { "headline": "string", "description": "string", "cta": "string" },
    "google_ad": { "headline": "string", "description": "string", "cta": "string" },
    "email": { "subject": "string", "body": "string" },
    "landing_page": { "headline": "string", "body": "string" },
    "video_script": "string"
  },
  "explanation": { "why_this_strategy": "string", "why_this_customer": "string", "why_now": "string" }
}
```

**Agent instruction on ad copy claims:** the system prompt must explicitly instruct the model to hedge all numeric savings/ROI/CO2 claims to the specific customer's data (e.g. "based on your roof's [X]m² [orientation] exposure, estimated ~[Y]% return") and never state them as flat unqualified guarantees. Unqualified claims like "13% annual return" or "150 tons of CO2" presented as plain fact are a real regulatory exposure (EU/national consumer protection rules on solar marketing claims) — bake the hedging requirement into the prompt itself, do not rely on post-hoc review to catch it every time.

### 6.3 Reply-classification prompt contract

```json
{
  "classified_intent": "price_objection | scheduling_request | technical_doubt | buying_signal | decline | unclear",
  "extracted_entities": { "requested_slot_type": "phone_consult | site_visit | null", "stated_concern": "string or null" },
  "drafted_reply": "string — only populate if intent is NOT 'unclear' or 'decline'; leave empty string for those, per Section 4.6 human-handoff rule",
  "confidence": 0
}
```
If `confidence` is below a reasonable threshold (suggest 60/100 as a starting point, tune later), force `classified_intent` to `unclear` regardless of what the model returned, so it routes to human handoff rather than guessing.

### 6.4 Never send these fields to the AI client

Per Section 7.3 — `Quote.cost_basis`, full `Customer.address` (use city/region only), full `Customer.email`/`phone`, and raw `InstallerNotes.note` text (pass a pre-filtered structured summary instead). Build `minimized_customer_payload` in a dedicated function (`services/data_minimization.py`) that every caller of `ai_client.py` must use — do not let individual routers assemble their own ad-hoc payloads to the AI.

---

## 7. GDPR — Implement These as Functional Requirements, Not Documentation

### 7.1 ConsentRecord is the source of truth (Section 3.12)

Before any automated send in Section 4.2 or 4.6, the relevant service must check:
```sql
SELECT 1 FROM consent_record
WHERE customer_id = :id AND channel = :channel AND purpose = :purpose
AND consent_given_at IS NOT NULL AND withdrawn_at IS NULL
```
If no row, or `withdrawn_at` is set: do not send on that channel for that purpose. Fall back to the next channel in the cadence the customer *has* consented to; do not block the entire sequence over one missing channel consent.

### 7.2 Withdrawal must be event-driven, not batch

A `withdrawn_at` write must immediately cancel any pending scheduled touch on that channel (clear or update `next_touch_due_at` / cancel any already-queued job for that channel) — not wait for the next hourly scheduler run. Implement this as a direct trigger in the same request/transaction that records the withdrawal, per Section 4.5's event-driven requirement.

### 7.3 Data minimization at the AI layer (Section 6.4)

Already specified above — repeating here because it's a GDPR requirement, not just a prompt-engineering nicety. `data_minimization.py` is the enforcement point.

### 7.4 Retention

Default: customer + lead data retained 24 months from `last_touch_at` if no contract signed, then a scheduled job purges it. Implement this as an actual scheduled job, not a TODO — "we'll add deletion later" is not acceptable for a GDPR-scoped system.

### 7.5 Erasure cascade

A single "delete this customer" admin action must cascade across every table referencing `customer_id`: `Customer`, `Quote`, `CustomerProfile`, `CustomerProfileHistory`, `InstallerNotes`, `Strategy`, `Advertisements`, `SequenceState`, `InboundMessage`, `AppointmentBooking`, `ConsentRecord`, `DiscountOffer`. Implement via `ON DELETE CASCADE` foreign keys where the DB supports it cleanly, or an explicit transaction that deletes from every table in the right order — write a test that creates a customer with rows in every one of these tables, deletes the customer, and asserts zero rows remain anywhere referencing that customer_id.

### 7.6 CMP integration seam

`ConsentRecord.cmp_reference_id` exists now so that plugging in a real Consent Management Platform later is a backend integration (write the CMP's reference ID into this column when consent changes happen there instead of in our own form) rather than a schema redesign. Do not build any other consent storage path outside this table — if you're tempted to add a quick boolean flag on `Customer` for "has consented," don't; route everything through `ConsentRecord`.

### 7.7 Article 22 — human-in-the-loop is structural, not optional

Two things in this spec exist specifically to satisfy this: the mandatory approval gate on every `DiscountOffer` (Section 5.4) and the hard stop of full automation at Day 6 (Section 4.2). Do not build a "fast path" that lets either of these be bypassed, even for internal testing convenience — if a bypass is needed for testing, gate it behind a non-production environment check, not a generally available flag.

---

## 8. Frontend Requirements

### 8.1 Customer intake form
Per original spec: name, address, house size, roof size, roof direction, annual usage, motivations (checkboxes: save money / energy independence / environmental impact / property value), concerns (cost / ROI / reliability / winter performance / installation), competitor quotes (yes/no), installer notes (free text). Add a consent capture step here that writes to `ConsentRecord` per channel — do not let this form submit without explicit per-channel consent checkboxes (separate checkboxes for email and SMS/WhatsApp, not one blanket checkbox).

### 8.2 Customer detail page
Profile radar chart (family/investor/environmentalist/skeptic), house info, quote info, **live** Ghost Risk (clearly labeled as estimate vs. live, per Section 4.3), recommended strategy, generated ads, and a **sequence timeline** showing every touch sent, every open/click, every reply, and every state transition — this timeline is the visual proof that the state machine in Section 4 is actually running, and should be the centerpiece of this page, not an afterthought below the fold.

### 8.3 Ghost Risk explainability
Anywhere Ghost Risk is displayed, make it clickable/expandable to show the `CustomerProfileHistory` rows that produced the current number (trigger_event + delta for each). This is required, not a nice-to-have — see the rationale in the original spec discussion: an unexplainable score destroys installer trust in the whole dashboard.

### 8.4 Sales manager dashboard
Per original spec: total leads, high-risk leads, ready-to-close count, average conversion score, expected revenue, pipeline table (customer, profile, ghost risk, close probability, recommended strategy, status, next action), lead health (green/yellow/red), customer-type distribution chart, ghost-risk distribution chart, conversion funnel (quote sent → strategy generated → ad created → meeting scheduled → contract signed). Add a **pending discount approvals** panel — every `DiscountOffer` with `approved_by_installer_id IS NULL` should surface here for one-tap approve/reject, since Section 5.4 makes this a mandatory human checkpoint, not a background process.

### 8.5 Appointment booking link page
The `/book/{availability_id}` route from Section 4.7 needs a minimal public page: shows the proposed slot, confirm button, writes the `AppointmentBooking` row on confirm. Keep this extremely simple — one slot, one button, no account creation required for the customer.

---

## 9. Property Intelligence Module (unchanged from original spec — implement as-is)

```
Address -> Nominatim -> Coordinates -> OSMnx -> Building Footprint
-> Solar Suitability, Roof Potential, Estimated Production, Weather Analysis, Energy Price Analysis
```
This output feeds both the Quote calculations and the AI strategy prompt (Section 6.2) — specifically, weather/production data should be available to the `technical_doubt` reply-handling branch (Section 4.6) so responses to winter-performance skepticism use the customer's actual local data, not generic claims.

---

## 10. Explicit Non-Goals (do not build these without being asked)

- Do not build a fully autonomous send-without-approval mode for discounts, even as a "demo toggle." Section 5.4 and 7.7 are structural.
- Do not extend the no-response cadence past Day 7 automatically.
- Do not add a blanket "marketing consent" boolean anywhere outside `ConsentRecord`.
- Do not let the AI client see `cost_basis`, full address, full contact details, or raw installer notes (Section 6.4).
- Do not implement real CMP integration in this build — just leave the `cmp_reference_id` seam (Section 7.6) ready for it.
- Do not invent additional customer archetypes beyond family / investor / environmentalist / skeptic unless explicitly asked — the AI prompt, schema, and UI all assume exactly these four.

---

## 11. Build Order

Build in this order. Each step should be functional and tested before moving to the next — do not build the frontend dashboard before the discount engine and state machine exist, even though the dashboard is more visually satisfying to build first.

1. **Database**: all tables in Section 3, with migrations. Seed script with 3-5 fake customers covering different archetypes and quote margins (include at least one thin-margin quote where `ceiling == 0`, to make sure that path is exercised).
2. **Discount engine** (Section 5) + its tests (Section 5.5). This has no dependencies on anything else — build and fully test it in isolation first.
3. **Ghost Risk service** (Section 4.3/4.4) + tests, including the `CustomerProfileHistory` write requirement.
4. **Consent/GDPR layer** (Section 7) — `ConsentRecord` CRUD, the pre-send consent check, the erasure cascade with its test.
5. **AI client wrapper** (Section 6) including `data_minimization.py` — test with mocked Anthropic responses before wiring real API calls.
6. **State machine + scheduler** (Section 4.2, 4.5) — the hourly job plus the event-driven triggers. This depends on 2, 3, 4, 5 all existing.
7. **Inbound webhook handling + intent classification + routing** (Section 4.6) — depends on 5 and 6.
8. **Appointment booking** (Section 4.7).
9. **Backend API routes** exposing all of the above to the frontend.
10. **Frontend**: intake form → customer detail page → dashboard → booking page, in that order (Section 8).
11. **Property Intelligence module** (Section 9) — can actually be built in parallel with steps 1-8 since it's mostly independent, but wire its output into the AI prompt and the `technical_doubt` branch before calling the project done.

After each step, append a short entry to `docs/decisions.md` noting anything you had to decide that wasn't fully specified here.

---

## 12. Definition of Done

Do not consider this project complete until all of the following are true, not just "the UI looks finished":

- [ ] A customer can be created, a quote attached, and a Day-0 strategy generated.
- [ ] Simulating "no response" advances the customer through Days 1–7 with the correct channel/angle/risk-delta at each step, ending in `GHOSTED`, never exceeding risk 95.
- [ ] Simulating a reply with each of the 6 intents routes to the correct state and correct downstream action (including that `decline` and `unclear` never produce an auto-sent AI reply).
- [ ] A thin-margin quote (`cost_basis` close to `quote_price`) correctly produces `ceiling = 0` and only non-price incentives are offered.
- [ ] No `DiscountOffer` can reach `sent_at` without `approved_by_installer_id` set — proven by a test, not just by UI flow.
- [ ] Withdrawing consent for a channel immediately stops scheduled touches on that channel for that customer, verified without waiting for the next scheduler tick.
- [ ] Deleting a customer removes their data from every table listed in Section 7.5 — proven by a test.
- [ ] The AI client never receives `cost_basis`, full address, full contact fields, or raw installer notes — proven by inspecting the actual payload sent in a test with a mocked client, not just by code review.
- [ ] Every Ghost Risk number shown in the UI is explainable by clicking into its `CustomerProfileHistory`.
