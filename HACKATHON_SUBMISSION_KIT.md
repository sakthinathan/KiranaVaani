# KiranaVaani Pro — Hackathon Submission Kit

## 0. Live Deployment Evidence (Verified 2026-12-25)
- **Live Application URL (Vercel)**: https://kiranavaani-frontend.vercel.app (`HTTP/2 200`)
- **Backend API URL (Render)**: https://kiranavaani-pro-api-jz20.onrender.com (`HTTP/2 200` on `/health` & `/docs`)
- **CORS & Auth Verified**: Preflight `OPTIONS /api/auth/login` returns `200` for Vercel origin; `POST /api/auth/demo-login` returns `403`; unauthenticated `GET /api/orders` returns `401`.

## 1. Product Feedback Form Draft (Ready to Submit — Do Not Auto-Submit)

*Based strictly on our real live integration findings with `sarvamai==0.1.54a1` during KiranaVaani Pro development:*

- **Overall Experience**: Strong multilingual quality across Bulbul v4 Pro, Saaras v4, Mayura, Document AI, Sarvam 105B, and Sarvam Prism.
- **Integration & SDK Issues Observed**:
  1. **Bulbul v4 Pro Speaker Discovery**: `TextToSpeechSpeaker` in `sarvamai==0.1.54a1` lists 298 speakers without indicating which are Flash-only vs `bulbul:v4-pro` compatible. Live testing showed `nila_ta_customer`, `thenmozhi_ta_customer`, `ml-IN` voices, and `od-IN` voices return `HTTP 400 Bad Request` on `bulbul:v4-pro`, whereas `gokul_ta_narration`, `aravind_ta_ads`, `arnab_bn_conversation`, `bhavik_gu_conversation`, `chaitra_kn_conversation`, `ishita_mr_conversational`, `anand_pa_conversation`, and `kavitha_te_conversation` return `200 OK`.
  2. **Saaras `keyterms` Model Gate**: Passing `keyterms` (essential for FMCG brand recognition like `Surf Excel` and `Parle-G`) fails with `HTTP 400` on `saaras:v3` and requires `saaras:v4`. This should be documented directly in the SDK parameter docstring.
  3. **Sarvam Prism `noul` Validation**: `decisions.create` rejects `noul` questions with `HTTP 422` unless `instructions` is provided, even though `instructions` is typed as `NotRequired` in `SystemOneQuestion_NoulParams`.
  4. **Mayura SKU Code Transliteration**: `mayura:v1` transliterated alphanumeric SKU codes like `FMCG-001` into Tamil script (`எஃப்பிஎம்சிஜி-001`) until we wrapped protected tokens before calling `text.translate`.
- **Missing Capabilities / Feature Requests**:
  1. A `GET /text-to-speech/speakers?model=bulbul:v4-pro` endpoint or separate Pro speaker enum in the Python SDK.
  2. A `preserve_tokens` / glossary parameter in `text.translate` (`mayura:v1`) for SKU codes and order IDs.
  3. Pro voice support for `ml-IN` and `od-IN` on `bulbul:v4-pro`.

---

## 2. Demo Scripts

### A. 2-Minute Demo Script
1. **0:00–0:15 — Problem & Login**: Show KiranaVaani Pro login screen. Explain: Indian kirana stores order via handwritten chits & regional voice; distributors struggle with language barriers and khata credit risk. Sign in as `evaluator_kirana` (Store #1).
2. **0:15–0:35 — Catalog & Order Desk**: Show Order History and the 30-SKU FMCG Catalog & Live Stock panel. Load a sample order or upload a handwritten chit/voice recording.
3. **0:35–0:55 — AI Extraction + Deterministic GST**: Resolve SKUs (Sarvam 105B + deterministic Python SKU matcher, unit converter, and `Decimal` GST). Highlight manual review guard on uncertain items, then click **Confirm & Save Order**.
4. **0:55–1:15 — Bulbul v4 Pro & Warehouse Ticket**: Play the **Bulbul v4 Pro** audio confirmation and click **Create & Translate Ticket** (Mayura translates Tamil → Hindi while preserving `FMCG-001`).
5. **1:15–1:40 — Distributor Workspace**: Sign in as distributor, inspect the **Sarvam Prism** credit/urgency assessment, accept the order, and send a **Bulbul v4 Pro** voice reply.
6. **1:40–2:00 — 9-Language Matrix & Bulbul Lab**: Open **Sarvam Integrations** to show the 11-language capability matrix (9 E2E live-verified) and **Bulbul Lab** A/B multi-take comparison + `.md` feedback export.

### B. 4-Minute Presentation Script
- **0:00–0:40**: Problem statement (12M+ kirana stores, fragmented regional voice/paper orders, khata credit defaults) & KiranaVaani Pro architecture.
- **0:40–1:30**: Shopkeeper workflow (login, catalog/stock, Document AI + Saaras v4 + Sarvam 105B, deterministic GST & review guards).
- **1:30–2:20**: Distributor workflow (Sarvam Prism calibrated risk/urgency + rule-based tone routing, Mayura SKU-preserving ticket translation, Bulbul v4 Pro confirmation & reply).
- **2:20–3:10**: Bulbul v4 Pro Beta Tester Lab (13 live-verified Pro voices across 9 languages, <=500-char chunker with emotion tag continuity, 1–5 human ratings, Markdown export).
- **3:10–4:00**: Multi-tenant security (PBKDF2 auth, store/distributor isolation, persistent disk) & 11-product Sarvam ecosystem roadmap.

### C. Screenshots Checklist
1. Login screen (clean production auth gate)
2. Kirana Order Desk (5-step workflow + editable GST table + Catalog & Live Stock)
3. Bulbul v4 Pro audio confirmation + Mayura translated warehouse ticket
4. Distributor Workspace (Order Inbox + Sarvam Prism risk/urgency + voice reply)
5. Bulbul v4 Pro Stress-Test Lab (2-take A/B comparison + 1–5 human rating + `.md` export)
6. Sarvam Integrations & 11-Language Capability Matrix (9 E2E live-verified)

---

## 3. Ready-to-Copy Social Post Drafts (Do Not Auto-Publish)

1. **Building KiranaVaani**:
   > Building KiranaVaani Pro for #SarvamYearEndHackathon — connecting Indian kirana shops & FMCG distributors with 6 live-verified Sarvam AI products, multi-tenant RBAC, and deterministic GST math. https://github.com/sakthinathan/KiranaVaani @SarvamAI @SarvamForDevs
2. **Sarvam Integrations**:
   > How KiranaVaani Pro orchestrates 6 Sarvam AI APIs: Document AI (chits), Saaras v4 (voice), Sarvam 105B (aliases), Prism (credit/urgency), Mayura (translation), and Bulbul v4 Pro (expressive audio). https://github.com/sakthinathan/KiranaVaani @SarvamAI @SarvamForDevs #SarvamYearEndHackathon
3. **Multilingual Kirana Commerce**:
   > Just live-verified KiranaVaani Pro end-to-end across 9 Indian languages (Hindi, Tamil, English, Bengali, Gujarati, Kannada, Marathi, Punjabi, Telugu) using Mayura + Bulbul v4 Pro + Saaras v4! https://github.com/sakthinathan/KiranaVaani @SarvamAI @SarvamForDevs #SarvamYearEndHackathon
4. **Real-World Problem Solved**:
   > Kirana shopkeepers order in regional voice & paper chits; distributors need structured SKUs, GST, and khata risk checks. KiranaVaani Pro automates the workflow while keeping humans in control of credit decisions. https://github.com/sakthinathan/KiranaVaani @SarvamAI @SarvamForDevs #SarvamYearEndHackathon
5. **Product Demonstration & Bulbul Lab**:
   > Built a Bulbul v4 Pro Stress-Test Lab inside KiranaVaani Pro: 13 live-verified Pro voices, <=500-char sentence chunking with emotion continuity, A/B take latency comparison, and 1-click Markdown feedback export. https://github.com/sakthinathan/KiranaVaani @SarvamAI @SarvamForDevs #SarvamYearEndHackathon
