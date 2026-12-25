# SARVAM_PRODUCT_ROADMAP.md — KiranaVaani Pro

This roadmap documents the **6 active Sarvam AI integrations** in KiranaVaani Pro (Phase 1) and the **5 planned Sarvam ecosystem expansions** (Phases 2–6), grounded in verified SDK (`sarvamai==0.1.54a1`) and official documentation checks as of 2026-12-25.

---

## 11-Product Ecosystem Architecture

```mermaid
flowchart LR
    K["Kirana Shopkeeper"] -->|"Chits / Bills"| DOC["1. Document AI"]
    K -->|"Regional Voice"| SAA["2. Saaras"]
    K -->|"Long Dictation (Phase 2)"| DIC["7. Dictate (DISCOVERY)"]
    K -->|"Phone Calls (Phase 3)"| VAG["8. Voice Agents (PLANNED)"]

    DOC --> ENG["Deterministic Order Engine + SQLite"]
    SAA --> ENG
    DIC -.-> ENG
    VAG -.-> ENG

    ENG <-->|"Alias Reasoning"| LLM["3. Sarvam 105B"]
    ENG <-->|"Open-Weight Eval (Phase 6)"| TF["11. Token Factory (PLANNED)"]
    ENG -->|"Credit & Urgency"| PRM["4. Sarvam Prism"]
    ENG -->|"Tamil/Hindi/En Tickets"| MAY["5. Mayura Translate"]
    ENG -->|"Audio Confirmations & Lab"| BUL["6. Bulbul v4 Pro (Hero)"]

    D["FMCG Distributor"] -->|"Campaigns"| BUL
    D -.->|"Promo Media (Phase 4)"| CS["9. Content Studio (PLANNED)"]
    D -.->|"Ops Digests (Phase 5)"| CW["10. Cowork (PLANNED)"]
```

---

## Phase 1: Active Six Integrations (Implemented)

| Product | Status | SDK / API Contract |
|---|---|---|
| **Bulbul v4 Pro** | `LIVE_VERIFIED` | `client.text_to_speech.convert(model='bulbul:v4-pro')` — 7 verified Pro voices, 500-char chunker, 12 tags |
| **Sarvam Prism** | `LIVE_VERIFIED` | `client.decisions.create(model='sarvam-prism')` — calibrated credit & urgency probabilities |
| **Mayura** | `LIVE_VERIFIED` | `client.text.translate(model='mayura:v1')` — 6 language pairs with SKU/order token protection |
| **Document AI** | `IMPLEMENTED_NOT_LIVE_VERIFIED` | `client.doc_ai.extract` / `get_status` / `get_results` |
| **Saaras** | `IMPLEMENTED_NOT_LIVE_VERIFIED` | `client.speech_to_text.transcribe(model='saaras:v3', mode='codemix')` |
| **Sarvam 105B** | `IMPLEMENTED_NOT_LIVE_VERIFIED` | `client.chat.completions(model='sarvam-105b')` |

---

## Phase 2: Dictate Integration (`DISCOVERY`)
- **Business Use Cases**: Clean long-form speech-to-text for multi-page kirana restock lists, structured order dictation, and custom FMCG vocabulary correction.
- **Technical Dependencies & SDK**: `client.dictate.transcribe(file=..., language_code=..., vocabulary=..., context=..., output_rules=...)` exists in `sarvamai==0.1.54a1`.
- **Required Credentials**: `SARVAM_API_KEY` with Dictate entitlement.
- **API Verification Tasks**: Verify `DictateModel`, `DictateVocabulary` schema, max audio duration, and live response latency.
- **Database & UI Impact**: Add `dictate` source type in `orders`; add "Long Dictation" mode toggle in `OrderDeskPage.jsx`.
- **Testing & Acceptance Criteria**: Mocked + live transcription of a 60-second Tamil-English FMCG list preserving brand names.
- **Estimated Effort**: 2–3 days.

## Phase 3: Voice Agents Integration (`PLANNED`)
- **Business Use Cases**: Inbound automated order-taking calls from kirana shops, outbound Bulbul order confirmations, delivery status calls, and polite khata payment reminders.
- **Technical Dependencies**: Telephony/SIP or WebRTC Voice Agent runtime, webhook bridge to `/api/orders` and `/api/warehouse/tickets`.
- **Required Credentials**: `SARVAM_API_KEY` + Voice Agents / telephony trunk credentials.
- **API Verification Tasks**: Verify official Voice Agents SDK/REST endpoints, tool-calling webhook contract, and Bulbul v4 Pro voice binding.
- **Database & UI Impact**: Add `call_logs` table linked to `stores` and `orders`; add Call Log viewer in `DistributorWorkspacePage.jsx`.
- **Testing & Acceptance Criteria**: Simulated inbound call creates a `NEEDS_REVIEW` or `READY_FOR_CONFIRMATION` order in SQLite.
- **Estimated Effort**: 5–7 days.

## Phase 4: Content Studio Integration (`PLANNED`)
- **Business Use Cases**: Multilingual FMCG product advertisements, festive scheme audio/video assets, and distributor campaign dubbing.
- **Technical Dependencies**: Programmatic Content Studio API (unverified in `sarvamai==0.1.54a1`).
- **Required Credentials**: `SARVAM_API_KEY` + Content Studio entitlement.
- **API Verification Tasks**: Verify REST/SDK endpoints, asset formats, and authorized voice licensing.
- **Database & UI Impact**: Extend `broadcasts` with `media_asset_url`; add media preview in `BroadcastStudioPage.jsx`.
- **Testing & Acceptance Criteria**: Campaign brief generates localized promotional asset stored in `broadcasts`.
- **Estimated Effort**: 3–5 days.

## Phase 5: Cowork Workflows (`PLANNED`)
- **Business Use Cases**: Daily distributor morning digests, overdue khata follow-up lists, low-inventory alerts, and operations summaries.
- **Technical Dependencies**: Verify whether Cowork exposes an external integration/webhook or operates as an application-managed scheduled workflow using existing Sarvam 105B + Prism + Bulbul APIs.
- **Required Credentials**: Workspace/API credentials if exposed; otherwise `SARVAM_API_KEY`.
- **API Verification Tasks**: Confirm Cowork product capabilities and access model (do not assume a standard inference REST endpoint).
- **Database & UI Impact**: Add `digest_schedules` table and daily summary panel in `DistributorWorkspacePage.jsx`.
- **Testing & Acceptance Criteria**: Scheduled digest accurately summarizes pending tickets and overdue khata stores from SQLite.
- **Estimated Effort**: 3–4 days.

## Phase 6: Token Factory & Model Experimentation (`PLANNED`)
- **Business Use Cases**: Compare open-weight models for regional alias resolution and evaluate embeddings for semantic SKU catalog search.
- **Technical Dependencies**: Token Factory endpoints, supported model IDs, and embedding dimensions.
- **Required Credentials**: `SARVAM_API_KEY` with Token Factory entitlement.
- **API Verification Tasks**: Verify supported open-weight model IDs, pricing/rate limits, and embedding endpoints.
- **Database & UI Impact**: Store SKU embeddings or comparison benchmarks in `api_logs`.
- **Testing & Acceptance Criteria**: Side-by-side latency and SKU-matching accuracy benchmark against `sarvam-105b`.
- **Estimated Effort**: 3–4 days.
