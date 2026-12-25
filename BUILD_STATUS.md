# BUILD_STATUS.md — KiranaVaani Pro

Last updated: 2026-12-25

## Phase Status

- **Day 1 — Foundation + Bulbul v4 Pro**: Completed (awaiting `SARVAM_API_KEY` in `.env` for live audio verification)
- **Day 2 — Order Intelligence (Document AI, Saaras, Sarvam 105B, SKU Matching, GST, Order CRUD)**: Completed (15 unit + mocked integration tests passing; awaiting `SARVAM_API_KEY` for live API verification)
- **Day 3 — Prism, Mayura, Warehouse Tickets & Broadcast Studio Persistence**: Pending
- **Day 4 — Bulbul v4 Pro Stress-Test Lab Full Features & Markdown Export**: Pending
- **Day 5 — Polish, Full Integration Tests, Deployment & Ship**: Pending

## Sarvam AI Integration Status (`sarvamai==0.1.54a1`)

| Product | SDK Method / Model | Adapter & Route | Unit / Mocked Tests | Live API Tested |
|---|---|---|---|---|
| **Bulbul v4 Pro** | `text_to_speech.convert` (`bulbul:v4-pro`) | `backend/services/bulbul.py`, `backend/routes/tts.py` | Passed (Day 1) | Pending `SARVAM_API_KEY` |
| **Document AI** | `doc_ai.extract`, `get_status`, `get_results` | `backend/services/document_ai.py`, `backend/routes/documents.py` | Passed (mocked) | Pending `SARVAM_API_KEY` |
| **Saaras** | `speech_to_text.transcribe` (`saaras:v3`, `codemix`) | `backend/services/saaras.py`, `backend/routes/audio.py` | Passed (mocked) | Pending `SARVAM_API_KEY` |
| **Sarvam 105B** | `chat.completions` (`sarvam-105b`) | `backend/services/sarvam_105b.py`, `backend/routes/orders.py` | Passed (mocked) | Pending `SARVAM_API_KEY` |
| **Sarvam Prism** | `decisions.create` (SystemOne) | Pending (Day 3) | — | No |
| **Mayura / Translate** | `text.translate` (`mayura:v1`) | Pending (Day 3) | — | No |

## Unresolved Dependencies / Blockers

1. **`SARVAM_API_KEY` not configured in `.env`**: Live calls to Bulbul v4 Pro, Document AI, Saaras, and Sarvam 105B cannot be executed until a valid key is provided in `.env`.
2. **Sarvam Prism (`decisions.create`)**: Entitlement and live schema verification pending Day 3.
