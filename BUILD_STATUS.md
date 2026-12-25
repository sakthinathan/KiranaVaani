# BUILD_STATUS.md — KiranaVaani Pro

Last updated: 2026-12-25

## Phase Status

- **Day 1 — Foundation + Bulbul v4 Pro**: Completed (awaiting `SARVAM_API_KEY` in `.env` for live audio generation verification)
- **Day 2 — Order Intelligence (Document AI, Saaras, Sarvam 105B, SKU Matching, GST)**: Pending
- **Day 3 — Prism, Mayura, Order Desk & Broadcast Studio**: Pending
- **Day 4 — Bulbul v4 Pro Stress-Test Lab Full Features & Markdown Export**: Pending
- **Day 5 — Polish, Full Integration Tests, Deployment & Ship**: Pending

## Sarvam AI Integration Status

| Product | SDK / Model Verified | Adapter Implemented | Live API Tested | Notes |
|---|---|---|---|---|
| **Bulbul v4 Pro** | `sarvamai==0.1.54a1` (`bulbul:v4-pro`) | Yes (`backend/services/bulbul.py`) | Pending `SARVAM_API_KEY` | Sentence-aware <=500 char chunking, 12 documented tags, WAV/MP3, `dict_id`, multi-take, 400/403/422/429/503/504 handling |
| **Document AI** | `doc_ai.extract` / `document_intelligence` | Pending (Day 2) | No | — |
| **Saaras** | `speech_to_text.transcribe` (`saaras:v3` / `saaras:v4`) | Pending (Day 2) | No | — |
| **Sarvam 105B** | `chat.completions` (`sarvam-105b`) | Pending (Day 2) | No | — |
| **Sarvam Prism** | `decisions.create` (SystemOne) | Pending (Day 3) | No | Need to verify live `decisions.create` entitlement & schema |
| **Mayura / Translate** | `text.translate` (`mayura:v1`) | Pending (Day 3) | No | — |

## Unresolved Dependencies / Blockers

1. **`SARVAM_API_KEY` not set in environment / `.env`**: Live API calls return HTTP 403 (`SARVAM_API_KEY is not configured`). Once a valid key is placed in `.env`, run live Bulbul v4 Pro audio generation and verify Pro voice compatibility.
