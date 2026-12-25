# KiranaVaani Pro

Multilingual AI-powered voice commerce platform connecting Indian kirana shopkeepers with FMCG distributors, powered by **six Sarvam AI products** with **Bulbul v4 Pro** as the hero integration.

---

## Architecture Overview

```text
Kirana Shopkeeper (Handwritten Chit / Regional Voice / Text)
   │
   ├──► Document AI (doc_ai.extract)       ──► Structured line items (Tamil / Hindi / English)
   ├──► Saaras (saaras:v3, codemix)        ──► Code-mixed transcript + FMCG brand keyterms
   └──► Sarvam 105B (sarvam-105b)          ──► Alias & regional product interpretation
          │
          ▼
Deterministic Order Engine (Python + SQLite)
   ├── SKU Matching (30 FMCG SKUs, Tamil/Hindi/English aliases)
   ├── Unit Conversion (case / box / packet / piece via DB pack config)
   ├── Decimal GST & Pricing (0% / 5% / 12% / 18% from catalog)
   └── Inventory & Manual Review Guards
          │
          ▼
Distributor Intelligence Layer
   ├──► Sarvam Prism (sarvam-prism)        ──► Calibrated credit risk & urgency + deterministic rules
   ├──► Mayura (mayura:v1)                 ──► Tamil ↔ Hindi ↔ English tickets (SKU/ID preserved)
   └──► Bulbul v4 Pro (bulbul:v4-pro)      ──► Expressive audio confirmations, broadcasts & replies
```

---

## Tech Stack

- **Backend**: Python 3.13, FastAPI, `sarvamai==0.1.54a1`, SQLite, Pydantic, `python-dotenv`
- **Frontend**: React 18, Vite, Tailwind CSS, React Router, Axios, Lucide Icons

---

## Implemented Progress (Days 1–3)

### Day 1 — Foundation + Bulbul v4 Pro (Hero Integration)
- **Bulbul v4 Pro (`bulbul:v4-pro`)**:
  - `SarvamAI` client with `timeout=90` and strict Pro-only execution (never falls back to Flash).
  - Sentence-aware chunking with strict 500-character limit per request.
  - Validation for the 12 documented tags: `<happy>`, `<sad>`, `<angry>`, `<fear>`, `<confused>`, `<lust>`, `<whisper>`, `<shout>`, `[LAUGH]`, `[CRY]`, `[SIGH]`, `[COUGH]`.
  - Automatic closing & re-opening of emotion tags across chunk boundaries.
  - Support for `wav` and `mp3`, `dict_id`, `request_id`, `warnings`, latency capture, multi-take generation (`2` or `3` takes), and 400/403/422/429/503/504 error mapping.
- **SQLite Database**: 11+ tables seeded with **30 FMCG SKUs** (marked as sample demo prices), **5 kirana stores**, **2 distributors**, khata credit histories, and sample orders.

### Day 2 — Order Intelligence Engine
- **Document AI (`doc_ai.extract`)**: Handwritten chit & supplier bill image upload, format/size validation, polling, and normalized extraction flagging missing quantities for review.
- **Saaras (`saaras:v3`)**: Tamil/Hindi/English code-mixed voice order transcription with FMCG brand `keyterms` boosting.
- **Sarvam 105B (`sarvam-105b`)**: Structured JSON item extraction without LLM-generated prices or GST.
- **Deterministic Order Engine**: Alias matching, pack-config unit conversions, `Decimal` GST calculations, stock checks, idempotent order creation, and manual-review confirmation guards.
- **Kirana Order Desk**: 5-step UI workflow (Input → Extraction → SKU Matching → Editable Review Table → Confirmation + Bulbul Audio).

### Day 3 — Distributor Intelligence, Sarvam Prism & Mayura
- **Sarvam Prism (`sarvam-prism` via `decisions.create`)**: Calibrated credit-risk and urgency assessment combined with deterministic business rules (`decision_router.py`) and human-review enforcement.
- **Mayura Translation (`mayura:v1` via `text.translate`)**: Tamil ↔ Hindi ↔ English translation for warehouse tickets and distributor replies, with deterministic token protection preserving SKU codes (`FMCG-001`) and order/ticket IDs.
- **Warehouse Ticket Engine**: Lifecycle state machine (`CREATED` → `TRANSLATED` → `PENDING_REVIEW` → `ACCEPTED` / `REJECTED` → `DISPATCHED` → `COMPLETED`) with cross-distributor access protection.
- **Distributor Workspace**: Order inbox with filters, Prism risk/urgency badges, side-by-side original vs. translated notes, and Bulbul v4 Pro voice replies.
- **Broadcast Studio Persistence**: Save and replay multi-chunk Bulbul v4 Pro campaigns with compatible Pro voice enforcement.

---

## API Endpoints

| Category | Endpoints |
|---|---|
| **Health & Catalog** | `GET /health`, `GET /api/catalog/products`, `GET /api/catalog/stores`, `GET /api/catalog/distributors`, `GET /api/catalog/samples` |
| **Document AI** | `POST /api/documents/extract`, `GET /api/documents/files/{filename}` |
| **Saaras** | `POST /api/audio/transcribe` |
| **Orders** | `POST /api/orders/resolve`, `POST /api/orders`, `GET /api/orders`, `GET /api/orders/{id}`, `PUT /api/orders/{id}` |
| **Sarvam Prism** | `POST /api/prism/assess`, `GET /api/prism/assessments/{order_id}` |
| **Mayura** | `POST /api/translate`, `GET /api/translations/{order_id}` |
| **Warehouse** | `POST /api/warehouse/tickets`, `GET /api/warehouse/tickets`, `GET /api/warehouse/tickets/{ticket_id}`, `PUT /api/warehouse/tickets/{ticket_id}/status`, `POST /api/warehouse/tickets/{ticket_id}/response` |
| **Bulbul & Broadcasts** | `GET /api/tts/voices`, `POST /api/tts/preview-chunks`, `POST /api/tts`, `POST /api/tts/multi-take`, `GET /api/audio/files/{filename}`, `POST /api/broadcasts`, `GET /api/broadcasts`, `GET /api/broadcasts/{id}` |

---

## Local Setup & Running

### 1. Configure Environment
```bash
cp .env.example .env
# Add your SARVAM_API_KEY in .env
```

### 2. Start Backend (FastAPI)
```bash
backend/.venv/bin/uvicorn backend.main:app --reload --port 8000
```

### 3. Start Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```

### 4. Run Tests & Production Build
```bash
# Backend unit & mocked integration tests (21 passed, 1 live-key-gated skipped)
backend/.venv/bin/python -m pytest -v

# Frontend production build
cd frontend && npm run build
```

---

## Roadmap

- **Day 4**: Full Bulbul v4 Pro Stress-Test Lab (FMCG pronunciation suite with/without `dict_id`, chunking boundary presets, API observability logs, and one-click Markdown feedback export).
- **Day 5**: End-to-end live integration verification, deployment (Vercel + Render/Cloud Run), and demo video.
