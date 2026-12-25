# KiranaVaani Pro

Multilingual AI-powered voice commerce platform connecting Indian kirana shopkeepers with FMCG distributors, powered by six Sarvam AI products with **Bulbul v4 Pro** as the hero integration.

## Implemented Capabilities (Days 1–2)

- **Bulbul v4 Pro (`bulbul:v4-pro`)**: Sentence-aware <=500-char chunking, 12 documented emotion/sound tags, WAV/MP3 output, `dict_id`, multi-take generation, `request_id`/warnings/latency logging.
- **Document AI (`doc_ai.extract`)**: Handwritten chit & supplier bill image upload, validation, extraction, and review flagging.
- **Saaras (`saaras:v3`)**: Tamil/Hindi/English code-mixed voice transcription with FMCG brand `keyterms`.
- **Sarvam 105B (`sarvam-105b`) + Deterministic Order Engine**: Alias matching (Tamil/Hindi/English) against the 30-SKU SQLite catalog, deterministic case/box/packet conversions, `Decimal` GST & total calculations, inventory checks, and idempotent order persistence.
- **Kirana Order Desk**: 5-step workflow (Input → Extraction → SKU Matching → Editable Review Table → Confirmation + Bulbul Audio).

## API Endpoints

- `GET /health`
- `GET /api/catalog/products`, `GET /api/catalog/stores`, `GET /api/catalog/distributors`, `GET /api/catalog/samples`
- `POST /api/documents/extract`, `GET /api/documents/files/{filename}`
- `POST /api/audio/transcribe`
- `POST /api/orders/resolve`, `POST /api/orders`, `GET /api/orders`, `GET /api/orders/{id}`, `PUT /api/orders/{id}`
- `POST /api/tts`, `POST /api/tts/multi-take`, `POST /api/tts/preview-chunks`, `GET /api/tts/voices`

## Quick Start

```bash
cp .env.example .env
# Add SARVAM_API_KEY in .env

# Backend
backend/.venv/bin/uvicorn backend.main:app --reload --port 8000

# Frontend
cd frontend && npm run dev

# Tests
backend/.venv/bin/python -m pytest -v
```
