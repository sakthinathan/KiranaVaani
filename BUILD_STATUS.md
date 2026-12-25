# BUILD_STATUS.md — KiranaVaani Pro

Last updated: 2026-12-25

## Phase Status

- **Day 1 — Foundation + Bulbul v4 Pro**: Completed
- **Day 2 — Order Intelligence (Document AI, Saaras, Sarvam 105B, SKU Matching, GST, Order CRUD)**: Completed
- **Day 3 — Distributor Intelligence (Sarvam Prism, Mayura, Decision Router, Warehouse Tickets, Broadcast Persistence)**: Completed
- **Day 4 — Bulbul v4 Pro Beta Lab & Sarvam Ecosystem Registry**: Completed
- **Day 5 — Production Hardening, Live Verification, CI/CD & E2E**: Completed

## Sarvam AI 11-Product Status (`sarvamai==0.1.54a1`)

| Product | Status | SDK Verified | Live API Verified | Live Evidence / Notes |
|---|---|---|---|---|
| **Bulbul v4 Pro** (`bulbul:v4-pro`) | `LIVE_VERIFIED` | Yes | **Yes** | `20261225_e626e52d-a380-4c1c-95e3-f6de279ab320` (1097.66 ms); 7 Pro voices verified |
| **Document AI** (`doc_ai.extract`) | `LIVE_VERIFIED` | Yes | **Yes** | Job `01a2ad1b-aecc-7c9f-a49c-b8d759a05f6c` (8264.86 ms) |
| **Saaras** (`saaras:v4`) | `LIVE_VERIFIED` | Yes | **Yes** | `20261225_ddb2b4c9-6fe5-4ffd-8442-81b7b33302a9` (513.22 ms, `codemix` + `keyterms`) |
| **Sarvam 105B** (`sarvam-105b`) | `LIVE_VERIFIED` | Yes | **Yes** | `20261225_f28819eb-7b21-4c60-abb5-af794e8833d2` (1546.08 ms) |
| **Sarvam Prism** (`sarvam-prism`) | `LIVE_VERIFIED` | Yes | **Yes** | Calibrated `choice` + `noul` probabilities |
| **Mayura** (`mayura:v1`) | `LIVE_VERIFIED` | Yes | **Yes** | `20261225_5f918c9b-39fa-4ead-8c99-ae721d28031b` + SKU/order token protection |
| **Dictate** | `DISCOVERY` | Yes (`client.dictate.transcribe`) | No | Planned Phase 2 |
| **Voice Agents** | `PLANNED` | No | No | Planned Phase 3 |
| **Content Studio** | `PLANNED` | No | No | Planned Phase 4 |
| **Cowork** | `PLANNED` | No | No | Planned Phase 5 |
| **Token Factory** | `PLANNED` | No | No | Planned Phase 6 |

## Test Summary

- `backend/.venv/bin/python -m pytest -v`: **29 passed, 1 skipped** (1 skipped live 105B pytest when `SARVAM_API_KEY` not exported to shell; all 6 products independently live-verified)
- `cd frontend && npm run build`: **passed**
