# KiranaVaani Pro — Hackathon Submission Kit

## 1. Evidence-Based Evaluation Score Tracker

*Only verified, evidenced points are counted. Items awaiting manual deployment, recording, or reviewer approval are marked as `0` verified until completed.*

| Category | Max Points | Current Verified Points | Missing Points | Required Evidence | Next Action |
|---|---|---|---|---|---|
| **Progress** (Started 10 / Building 30 / Shipped 50) | 50 | 30 *(Building)* | 20 | Public live link + final shipped submission review | Deploy Render + Vercel, then submit final update |
| **Sarvam Products** (First 3: 10 pts each; Remaining: 5 pts each) | 45 *(6 products)* | 45 *(All 6 live-verified)* | 0 | Live request/job IDs for Bulbul v4 Pro, Document AI, Saaras v4, Sarvam 105B, Prism, Mayura | Submit updated product checklist on portal |
| **Build Streak** (5 pts/day + 15 pts for 5 days) | 40 | 0 *(Portal-tracked)* | 40 | Portal daily check-ins / approved updates | Submit daily progress updates on portal |
| **Languages** (2 pts per Indian language, up to 10) | 20 | 20 *(10+ Indian languages live-tested on Mayura; 3 on Bulbul/Saaras)* | 0 | `language_matrix.py` + live Mayura/Bulbul outputs | Demo in video & README |
| **Live Link** | 10 | 0 *(Pending deploy)* | 10 | Working public Vercel + Render URLs | Deploy via `render.yaml` & `frontend/vercel.json` |
| **Demo Video** | 10 | 0 *(Pending recording)* | 10 | 2–3 min walkthrough video URL | Record using script below & upload |
| **README** | 5 | 5 | 0 | Complete README with architecture, setup, matrix | Included in repo |
| **Project Review** | 50 | 0 *(Judge-scored)* | 50 | Polished UI, security, reliability, real business value | Merge Day 7 PR & submit |
| **Social Posts** (4 pts/post, max 5/day) | 20/day | 0 *(Pending approval)* | 20+ | Approved posts with `@SarvamAI @SarvamForDevs #SarvamYearEndHackathon` | Post drafts below manually & submit URLs |
| **Product Feedback** | 10 | 0 *(Pending submission)* | 10 | Genuine Beta Tester feedback submitted | Submit feedback draft below |

---

## 2. Demo Video Script & Scene-by-Scene Plan (2–3 Minutes)

1. **0:00–0:20 — Problem & Vision**: Show landing login screen. Explain how 12M+ Indian kirana stores order via handwritten chits & regional voice notes, while distributors struggle with language barriers, credit risk, and manual entry.
2. **0:20–0:35 — Shopkeeper Login**: Sign in as `kirana_1` (Sri Murugan Stores, Tamil Nadu) — show role-scoped sidebar (only Kirana Order Desk & Integrations visible).
3. **0:35–0:55 — Regional Voice & Handwritten Order**: Load/submit a Tamil/Hindi order or handwritten chit via Document AI / Saaras; show extracted line items & Sarvam 105B alias resolution.
4. **0:55–1:15 — Deterministic SKU, GST & Human Review**: Show unmatched/ambiguous review guard, edit quantity/unit, inspect `Decimal` GST totals, and click **Confirm & Save Order**.
5. **1:15–1:30 — Bulbul Confirmation & Warehouse Ticket**: Play the **Bulbul v4 Pro** order confirmation audio and click **Create & Translate Ticket**.
6. **1:30–2:00 — Switch to Distributor Login**: Logout and sign in as `distributor_1` (Cauvery FMCG Distributors). Open **Distributor Workspace**, show the translated ticket, Sarvam Prism credit/urgency assessment, and accept + send a **Bulbul v4 Pro** voice reply.
7. **2:00–2:20 — Bulbul v4 Pro Beta Lab**: Switch to `tester_1`, show A/B 2-take comparison, 1–5 human ratings, and click **Export Sarvam Feedback Report (.md)**.
8. **2:20–2:45 — 10-Language Matrix & Close**: Open **Sarvam Integrations**, run a live Mayura translation across Indian languages preserving `FMCG-001` SKU codes, and close with repo link.

---

## 3. Five Social Post Drafts (Copy & Publish Manually)

### Post 1 — Problem & Solution
```text
Indian kirana shops order in Tamil, Hindi & handwritten chits—while FMCG distributors work in spreadsheets & English SKUs.

KiranaVaani Pro bridges both using 6 Sarvam AI products: Document AI, Saaras, Sarvam 105B, Prism, Mayura & Bulbul v4 Pro.

https://github.com/sakthinathan/KiranaVaani
@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

### Post 2 — Sarvam AI Integration Architecture
```text
How we wired 6 Sarvam AI APIs into KiranaVaani Pro without letting LLMs do financial math:
- Document AI + Saaras v4 -> extract chits & code-mixed voice
- Sarvam 105B -> SKU alias resolution
- Deterministic Python -> GST & pack conversions
- Prism + Mayura + Bulbul v4 Pro -> risk, translation & audio

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

### Post 3 — Multilingual Demonstration
```text
Testing 10+ Indian languages in KiranaVaani Pro with Mayura & Bulbul v4 Pro!
We added deterministic token protection so SKU codes like FMCG-001 & order IDs never get transliterated during Tamil/Hindi/Bengali/Telugu translations.

https://github.com/sakthinathan/KiranaVaani
@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

### Post 4 — Shopkeeper-to-Distributor Workflow
```text
Built multi-tenant RBAC in KiranaVaani Pro:
1. Kirana shop confirms order & hears Bulbul v4 Pro audio
2. Sarvam Prism scores credit risk & urgency (human-in-the-loop)
3. Mayura translates warehouse ticket
4. Distributor accepts & replies in shop's native language!

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

### Post 5 — Bulbul v4 Pro Beta Lab & Shipped Product
```text
Built a Bulbul v4 Pro Stress-Test Lab inside KiranaVaani Pro:
- Verified 7 Pro voices live (and caught 2 Flash-only Tamil voices!)
- Sentence-aware <=500 char chunking with emotion tag continuity
- A/B multi-take latency comparison + 1-click Markdown feedback export

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon
```

---

## 4. Genuine Product Feedback Draft (Based on Live Testing)

- **Bulbul v4 Pro (`bulbul:v4-pro`)**:
  - *Observation*: In `sarvamai==0.1.54a1`, `TextToSpeechSpeaker` lists 298 speakers without distinguishing which ones are Flash-only vs Pro-compatible. Live testing revealed `nila_ta_customer` and `thenmozhi_ta_customer` return `HTTP 400 Bad Request` on `bulbul:v4-pro`, whereas `gokul_ta_narration` and `aravind_ta_ads` return `200 OK`.
  - *Suggestion*: Expose a `GET /text-to-speech/speakers?model=bulbul:v4-pro` endpoint or split Pro vs Flash speaker literals in the Python SDK.
- **Saaras (`saaras:v3` vs `saaras:v4`)**:
  - *Observation*: Passing `keyterms` (critical for FMCG brand names like `Surf Excel` and `Parle-G`) fails with `400` on `saaras:v3` and requires `saaras:v4`.
  - *Suggestion*: Document `saaras:v4` as the required model for `keyterms` prominently in the SDK docstring.
- **Sarvam Prism (`sarvam-prism`)**:
  - *Observation*: `noul` questions fail with `422` unless `instructions` is provided, though the SDK type signature marks `instructions` as `NotRequired`.
  - *Suggestion*: Make `instructions` required in `SystemOneQuestion_NoulParams` typing.
- **Mayura (`mayura:v1`)**:
  - *Observation*: Alphanumeric SKU codes like `FMCG-001` were transliterated into Tamil script (`எஃப்பிஎம்சிஜி-001`) unless wrapped in placeholder tokens before translation.
  - *Suggestion*: Support a `preserve_tokens` or glossary parameter in `text.translate`.
