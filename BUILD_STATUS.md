# BUILD_STATUS.md — KiranaVaani Pro

Last updated: 2026-12-25

## Phase Status

- **Day 1 — Foundation + Bulbul v4 Pro**: Completed
- **Day 2 — Order Intelligence (Document AI, Saaras, Sarvam 105B, SKU Matching, GST, Order CRUD)**: Completed
- **Day 3 — Distributor Intelligence (Sarvam Prism, Mayura, Decision Router, Warehouse Tickets, Broadcast Persistence)**: Completed
- **Day 4 — Bulbul v4 Pro Beta Lab & Sarvam Ecosystem Registry**: Completed
- **Day 5 — Polish, Full Integration Verification, Deployment & Ship**: Pending

## Sarvam AI 11-Product Status (`sarvamai==0.1.54a1`)

| Product | Status | SDK Verified | Live API Verified | Notes |
|---|---|---|---|---|
| **Bulbul v4 Pro** (`bulbul:v4-pro`) | `LIVE_VERIFIED` | Yes | **Yes** (7 Pro voices verified; `nila_ta_customer` & `thenmozhi_ta_customer` excluded after live HTTP 400 check) | Lab sessions, A/B takes, 1–5 human ratings, MD export |
| **Document AI** (`doc_ai.extract`) | `IMPLEMENTED_NOT_LIVE_VERIFIED` | Yes | Pending live chit test | Mocked tests passing |
| **Saaras** (`saaras:v3`) | `IMPLEMENTED_NOT_LIVE_VERIFIED` | Yes | Pending live audio test | Mocked tests passing |
| **Sarvam 105B** (`sarvam-105b`) | `IMPLEMENTED_NOT_LIVE_VERIFIED` | Yes | Pending live run | Mocked tests passing |
| **Sarvam Prism** (`sarvam-prism`) | `LIVE_VERIFIED` | Yes | **Yes** | Calibrated probabilities + rule router |
| **Mayura** (`mayura:v1`) | `LIVE_VERIFIED` | Yes | **Yes** | 6 language pairs + SKU/order token protection |
| **Dictate** | `DISCOVERY` | Yes (`client.dictate.transcribe`) | No | Planned Phase 2 |
| **Voice Agents** | `PLANNED` | No | No | Planned Phase 3 |
| **Content Studio** | `PLANNED` | No | No | Planned Phase 4 |
| **Cowork** | `PLANNED` | No | No | Planned Phase 5 |
| **Token Factory** | `PLANNED` | No | No | Planned Phase 6 |

## Test Summary

- `backend/.venv/bin/python -m pytest -v`: **26 passed, 1 skipped** (`test_live_sarvam_105b_smoke` skipped when `SARVAM_API_KEY` is not exported to shell)
- `cd frontend && npm run build`: **passed** (production bundle built in 1.32s)
