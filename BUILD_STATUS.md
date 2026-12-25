# BUILD_STATUS.md — KiranaVaani Pro

Last updated: 2026-12-25

## Phase Status

- **Day 1 — Foundation + Bulbul v4 Pro**: Completed
- **Day 2 — Order Intelligence (Document AI, Saaras, Sarvam 105B, SKU Matching, GST, Order CRUD)**: Completed
- **Day 3 — Distributor Intelligence (Sarvam Prism, Mayura, Decision Router, Warehouse Tickets, Broadcast Persistence)**: Completed
- **Day 4 — Bulbul v4 Pro Beta Lab & Sarvam Ecosystem Registry**: Completed
- **Day 5 — Production Hardening, Live Verification, CI/CD & E2E**: Completed
- **Day 6 — Secure Multi-Tenant Commerce, Persistent Storage & Language Matrix**: Completed
- **Day 7 — Ship Readiness, Admin Secret Hardening, 10-Language Demo & Submission Kit**: Completed
- **Day 8 — Live Deployment Hardening (No Default Prod Passwords, Evaluator Account, Prod Login Gate)**: Completed
- **Score Improvement Sprint — 9-Language E2E Verification, Catalog Stock UX & Submission Kit**: Completed
- **Production Stabilization Sprint — Populated-DB Evaluator Provisioning, Credential Rotation (`token_version`) & Live Vercel/Render Verification**: Completed

## Live Deployment Evidence (Verified 2026-12-25)

- **Frontend (Vercel)**: https://kiranavaani-frontend.vercel.app (`HTTP/2 200`, `VITE_API_BASE_URL` baked into `/assets/index-DXxuZkGf.js`)
- **Backend (Render)**: https://kiranavaani-pro-api-jz20.onrender.com (`HTTP/2 200` on `/health`, `/docs`, `/api/catalog/languages`; CORS `HTTP/2 200` for `https://kiranavaani-frontend.vercel.app`; `demo-login` returns `403`, unauth `/api/orders` returns `401`)

## Sarvam AI 11-Product Status (`sarvamai==0.1.54a1`)

| Product | Status | SDK Verified | Live API Verified | Live Evidence / Notes |
|---|---|---|---|---|
| **Bulbul v4 Pro** (`bulbul:v4-pro`) | `LIVE_VERIFIED` | Yes | **Yes** | 13 Pro voices live-verified across 9 languages (`hi-IN`, `ta-IN`, `en-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `mr-IN`, `pa-IN`, `te-IN`) |
| **Document AI** (`doc_ai.extract`) | `LIVE_VERIFIED` | Yes | **Yes** | Job `01a2ad1b-aecc-7c9f-a49c-b8d759a05f6c` |
| **Saaras** (`saaras:v4`) | `LIVE_VERIFIED` | Yes | **Yes** | Live-verified across 9 languages (`codemix` + `keyterms`) |
| **Sarvam 105B** (`sarvam-105b`) | `LIVE_VERIFIED` | Yes | **Yes** | `20261225_f28819eb-7b21-4c60-abb5-af794e8833d2` |
| **Sarvam Prism** (`sarvam-prism`) | `LIVE_VERIFIED` | Yes | **Yes** | Calibrated `choice` + `noul` probabilities |
| **Mayura** (`mayura:v1`) | `LIVE_VERIFIED` | Yes | **Yes** | Verified across all 11 target languages (`hi-IN`, `ta-IN`, `en-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `mr-IN`, `od-IN`, `pa-IN`, `te-IN`) |
| **Dictate** | `DISCOVERY` | Yes (`client.dictate.transcribe`) | No | Planned Phase 2 |
| **Voice Agents** | `PLANNED` | No | No | Planned Phase 3 |
| **Content Studio** | `PLANNED` | No | No | Planned Phase 4 |
| **Cowork** | `PLANNED` | No | No | Planned Phase 5 |
| **Token Factory** | `PLANNED` | No | No | Planned Phase 6 |

## Test Summary

- `backend/.venv/bin/python -m pytest -v`: **36 passed, 1 skipped** (1 skipped live 105B pytest when `SARVAM_API_KEY` not exported to shell; all 6 products independently live-verified)
- `cd frontend && npm run build`: **passed**
