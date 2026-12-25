# BUILD_STATUS.md — KiranaVaani Pro

Last updated: 2026-12-25

## Phase Status

- **Day 1 — Foundation + Bulbul v4 Pro**: Completed
- **Day 2 — Order Intelligence (Document AI, Saaras, Sarvam 105B, SKU Matching, GST, Order CRUD)**: Completed
- **Day 3 — Distributor Intelligence (Sarvam Prism, Mayura, Decision Router, Warehouse Tickets, Broadcast Persistence)**: Completed
- **Day 4 — Bulbul v4 Pro Stress-Test Lab Full Features & Markdown Export**: Pending
- **Day 5 — Polish, Full Integration Tests, Deployment & Ship**: Pending

## Sarvam AI Integration Matrix (`sarvamai==0.1.54a1`)

| Product | Adapter Created | SDK Verified | Endpoint Verified | Mocked Test Passed | Live API Tested | Account Entitlement Confirmed |
|---|---|---|---|---|---|---|
| **Bulbul v4 Pro** (`bulbul:v4-pro`) | Yes (`backend/services/bulbul.py`) | Yes (`text_to_speech.convert`) | Yes (`/api/tts`, `/api/tts/multi-take`, `/api/broadcasts`) | Yes (`test_day1.py`, `test_day3.py`) | Pending live audio run | Pending live audio run |
| **Document AI** (`doc_ai.extract`) | Yes (`backend/services/document_ai.py`) | Yes (`doc_ai.extract`, `get_status`, `get_results`) | Yes (`/api/documents/extract`) | Yes (`test_day2.py`) | Pending live chit run | Pending live chit run |
| **Saaras** (`saaras:v3`) | Yes (`backend/services/saaras.py`) | Yes (`speech_to_text.transcribe`) | Yes (`/api/audio/transcribe`) | Yes (`test_day2.py`) | Pending live audio run | Pending live audio run |
| **Sarvam 105B** (`sarvam-105b`) | Yes (`backend/services/sarvam_105b.py`) | Yes (`chat.completions`) | Yes (`/api/orders/resolve`) | Yes (`test_day2.py`) | Pending live run | Pending live run |
| **Sarvam Prism** (`sarvam-prism`) | Yes (`backend/services/prism.py`) | Yes (`decisions.create`) | Yes (`/api/prism/assess`, `/api/prism/assessments/{order_id}`) | Yes (`test_day3.py`) | **Yes** (`20261225_...` live `decisions.create` verified) | **Yes** (serverless) |
| **Mayura / Translate** (`mayura:v1`) | Yes (`backend/services/mayura.py`) | Yes (`text.translate`) | Yes (`/api/translate`, `/api/translations/{order_id}`) | Yes (`test_day3.py`) | **Yes** (`20261225_5f918c9b-39fa-4ead-8c99-ae721d28031b` verified) | **Yes** |

## Test Summary

- `backend/.venv/bin/python -m pytest -v`: **21 passed, 1 skipped** (`test_live_sarvam_105b_smoke` skipped when `SARVAM_API_KEY` is not exported to shell)
- `cd frontend && npm run build`: **passed**
