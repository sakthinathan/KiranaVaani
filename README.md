# KiranaVaani Pro

Multilingual AI-powered voice commerce platform connecting Indian kirana shopkeepers with FMCG distributors, powered by **six live-verified Sarvam AI products** with **Bulbul v4 Pro** as the hero integration.

---

## Architecture Overview

```text
Kirana Shopkeeper (Handwritten Chit / Regional Voice / Text)
   │
   ├──► Document AI (doc_ai.extract)       ──► Structured line items (Tamil / Hindi / English)
   ├──► Saaras (saaras:v4, codemix)        ──► Code-mixed transcript + FMCG brand keyterms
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

## Technology Stack

- **Backend**: Python 3.13, FastAPI, `sarvamai==0.1.54a1`, SQLite, Pydantic, `python-dotenv`
- **Frontend**: React 18, Vite, Tailwind CSS, React Router, Axios, Lucide Icons
- **CI/CD & Deployment**: GitHub Actions (`.github/workflows/ci.yml`), Render (`render.yaml`), Vercel (`frontend/vercel.json`)

---

## Implemented Capabilities (Days 1–5)

- **Bulbul v4 Pro (`bulbul:v4-pro` — Live Verified)**:
  - `timeout=90`, strict Pro-only execution (never falls back to Flash), 13 live-verified Pro voices across 9 languages, sentence-aware `<= 500`-char chunking, 12 documented emotion/sound tags, emotion tag continuity across chunks, WAV/MP3, `dict_id`, multi-take generation, `request_id`/warnings/latency logging.
- **Document AI (`doc_ai.extract` — Live Verified)**:
  - Handwritten chit & supplier bill image/PDF upload, validation, async job polling, and review flagging.
- **Saaras (`saaras:v4` — Live Verified)**:
  - Tamil/Hindi/English code-mixed voice transcription with FMCG brand `keyterms` boosting.
- **Sarvam 105B (`sarvam-105b` — Live Verified)**:
  - Regional/code-mixed order parsing against the 30-SKU catalog (no LLM price/GST math).
- **Sarvam Prism (`sarvam-prism` — Live Verified)**:
  - Calibrated credit-risk and order-urgency probabilities + deterministic business-rule routing with human review.
- **Mayura (`mayura:v1` — Live Verified)**:
  - Tamil ↔ Hindi ↔ English translation with deterministic token protection for SKU codes and order/ticket IDs.
- **Bulbul Beta Tester Lab & 11-Product Registry**:
  - Persistent test sessions, A/B take comparison, actual playback `listened` tracking, 1–5 human ratings, structured feedback, one-click Markdown report export, and Sarvam ecosystem registry (`SARVAM_PRODUCT_ROADMAP.md`).
- **Production Security & Multi-Tenancy (Day 6)**:
  - Credentialed PBKDF2-HMAC-SHA256 login (`/api/auth/login`), token revocation (`/api/auth/logout`), and demo-mode guardrails (`/api/auth/demo-login` disabled in production and never issues `admin` tokens).
  - Strict tenant isolation: `kirana` shops only access their own store's orders, tickets, and files; `distributor` accounts only access their assigned tickets and broadcasts; `tester` accounts are blocked from business records (`403`).
  - Versioned SQLite migrations (`schema_migrations`) and persistent disk storage (`STORAGE_DIR` + `render.yaml` 1 GB disk mount).
  - Verified 11-language capability matrix (`GET /api/catalog/languages`).

---

## API Endpoints

| Category | Endpoints |
|---|---|
| **Auth & Health** | `GET /health`, `POST /api/auth/login`, `POST /api/auth/demo-login`, `POST /api/auth/logout`, `GET /api/auth/me` |
| **Catalog** | `GET /api/catalog/products`, `GET /api/catalog/stores`, `GET /api/catalog/distributors`, `GET /api/catalog/samples`, `GET /api/catalog/languages` |
| **Document AI** | `POST /api/documents/extract`, `GET /api/documents/files/{filename}` |
| **Saaras** | `POST /api/audio/transcribe` |
| **Orders** | `POST /api/orders/resolve`, `POST /api/orders`, `GET /api/orders`, `GET /api/orders/{id}`, `PUT /api/orders/{id}` |
| **Sarvam Prism** | `POST /api/prism/assess`, `GET /api/prism/assessments/{order_id}` |
| **Mayura** | `POST /api/translate`, `GET /api/translations/{order_id}` |
| **Warehouse** | `POST /api/warehouse/tickets`, `GET /api/warehouse/tickets`, `GET /api/warehouse/tickets/{ticket_id}`, `PUT /api/warehouse/tickets/{ticket_id}/status`, `POST /api/warehouse/tickets/{ticket_id}/response` |
| **Bulbul & Broadcasts** | `GET /api/tts/voices`, `POST /api/tts/preview-chunks`, `POST /api/tts`, `POST /api/tts/multi-take`, `GET /api/audio/files/{filename}`, `POST /api/broadcasts`, `GET /api/broadcasts`, `GET /api/broadcasts/{id}` |
| **Beta Lab & Registry** | `POST /api/lab/sessions`, `GET /api/lab/sessions`, `GET /api/lab/sessions/{session_id}`, `POST /api/lab/sessions/{session_id}/rate`, `POST /api/lab/sessions/{session_id}/comments`, `GET /api/lab/sessions/{session_id}/export`, `DELETE /api/lab/sessions/{session_id}`, `POST /api/lab/pronunciation-tests`, `POST /api/lab/chunking-tests`, `GET /api/integrations` |

---

## Local Setup & Testing

```bash
cp .env.example .env
# Add SARVAM_API_KEY in .env

# Backend
backend/.venv/bin/uvicorn backend.main:app --reload --port 8000

# Frontend
cd frontend && npm install && npm run dev

# Tests (no live key required for CI)
backend/.venv/bin/python -m pytest -v

# Frontend production build
cd frontend && npm run build
```

---

## Deployment (Vercel + Render — Live Verified)

- **Live Application URL (Vercel)**: https://kiranavaani-frontend.vercel.app
- **Backend API URL (Render)**: https://kiranavaani-pro-api-jz20.onrender.com
- **API Health URL**: https://kiranavaani-pro-api-jz20.onrender.com/health
- **API Documentation URL**: https://kiranavaani-pro-api-jz20.onrender.com/docs

### Render Backend Setup
1. Connect `https://github.com/sakthinathan/KiranaVaani` as a Blueprint in Render using [render.yaml](render.yaml) (provisions a 1 GB persistent disk at `/var/data/kiranavaani` for SQLite, audio, and uploaded documents).
2. Set the secret environment variables in Render Dashboard:
   - `SARVAM_API_KEY`: Your Sarvam AI API key
   - `CORS_ORIGINS`: `https://kiranavaani-frontend.vercel.app`
   - `ADMIN_PASSWORD`: Strong unique password (>=12 chars)
   - `EVALUATOR_PASSWORD`: Strong password (>=12 chars) to provision least-privilege `evaluator_kirana` (Store #1)
   - `EVALUATOR_DIST_PASSWORD` *(optional)*: Strong password (>=12 chars) to provision `evaluator_dist` (Distributor #1)

### Vercel Frontend Setup
1. Import `https://github.com/sakthinathan/KiranaVaani` in Vercel with Root Directory `frontend`, Framework `Vite`, Build Command `npm run build`, Output Directory `dist` (uses [frontend/vercel.json](frontend/vercel.json)).
2. Set `VITE_API_BASE_URL` = `https://kiranavaani-pro-api-jz20.onrender.com`.

### Evaluator & Demo Access
- **Production**: Demo switcher and predictable passwords are disabled (`DEMO_MODE=false`). Sign in at the login screen with `evaluator_kirana` (or `admin` / `evaluator_dist`) using the configured credentials.
- **Local Development**: Set `DEMO_MODE=true` in `.env` to enable the non-admin demo tenant switcher.
- **Submission Kit**: See [HACKATHON_SUBMISSION_KIT.md](HACKATHON_SUBMISSION_KIT.md) for the score tracker, demo video script, and social post drafts.

## Password Rotation (Admin & Evaluator)
To rotate `ADMIN_PASSWORD`, `EVALUATOR_PASSWORD`, or `EVALUATOR_DIST_PASSWORD` in production:
1. Update the environment variable in Render Dashboard and restart/redeploy the service.
2. On startup, `seed_database` compares the new password against the stored PBKDF2-HMAC-SHA256 hash; if changed, it updates the hash, increments `users.token_version`, and immediately invalidates all previously issued sessions for that account (`401 Session invalidated due to credential rotation`).
3. If the environment variable is unchanged, existing accounts and active sessions are preserved untouched. Password hashes and plaintext secrets are never logged.

## Supported Language Matrix (Live-Verified)

| Language | Code | Mayura Translate | Saaras v4 STT | Bulbul v4 Pro TTS | Verified E2E |
|---|---|---|---|---|---|
| Hindi | `hi-IN` | ✅ | ✅ | ✅ | ✅ |
| Tamil | `ta-IN` | ✅ | ✅ | ✅ | ✅ |
| English (India) | `en-IN` | ✅ | ✅ | ✅ | ✅ |
| Bengali | `bn-IN` | ✅ | ✅ | ✅ | ✅ |
| Gujarati | `gu-IN` | ✅ | ✅ | ✅ | ✅ |
| Kannada | `kn-IN` | ✅ | ✅ | ✅ | ✅ |
| Marathi | `mr-IN` | ✅ | ✅ | ✅ | ✅ |
| Punjabi | `pa-IN` | ✅ | ✅ | ✅ | ✅ |
| Telugu | `te-IN` | ✅ | ✅ | ✅ | ✅ |
| Malayalam | `ml-IN` | ✅ | — | — | — |
| Odia | `od-IN` | ✅ | — | — | — |

## Known Limitations
- Bulbul v4 Pro + Saaras v4 are live-verified for 9 languages (`hi-IN`, `ta-IN`, `en-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `mr-IN`, `pa-IN`, `te-IN`); `ml-IN` and `od-IN` are live-verified for Mayura translation only (Bulbul v4 Pro returned HTTP 400 on tested voices).
- Future Sarvam ecosystem products (Dictate, Voice Agents, Content Studio, Cowork, Token Factory) are documented in [SARVAM_PRODUCT_ROADMAP.md](SARVAM_PRODUCT_ROADMAP.md) and not yet implemented.
