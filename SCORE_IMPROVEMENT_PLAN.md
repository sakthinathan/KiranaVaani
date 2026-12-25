# KiranaVaani Pro — Score Improvement Plan

**Baseline Leaderboard Score**: **113 points**  
*(Note: Only the official hackathon leaderboard confirms awarded points after review. This plan tracks verified engineering improvements and remaining manual submission actions.)*

---

## 1. Score Gap Analysis & Action Tracker

| Category | Current Points | Current Status | Gap / Blocker | Action Completed in Sprint | Remaining Manual Action |
|---|---:|---|---|---|---|
| **Progress** | 10 | Started | Needs "Shipped" update with live link & demo | Hardened production auth, persistent disk (`render.yaml`), and clean README | Deploy Render + Vercel and submit "Shipped" update |
| **Sarvam Products** | 45 | 6 products credited | Already at 45/45 for the 6 live-verified integrations | Maintained all 6 live-verified integrations without regressions | None |
| **Build Streak** | 5 | 1 day | Daily progress updates on portal | Multi-day commits & PRs on GitHub | Submit daily progress updates on hackathon portal |
| **Languages, Live Link, Demo & README** | 9 | 2 Indian languages + README | Only 2 languages credited; no live link or demo video yet | Live-verified **9 languages end-to-end** (Mayura + Bulbul v4 Pro + Saaras v4) and **11 languages** on Mayura; added 2-min & 4-min demo scripts | Deploy live URLs, record & upload demo video, submit update |
| **Project Score** | 32 / 50 | Reviewed at 32 | Missing live deployment, catalog stock visibility in Order Desk, and full E2E language matrix | Added Catalog & Live Stock panel in `OrderDeskPage.jsx`, Verified E2E column in `IntegrationsPage.jsx`, removed prod demo passwords | Deploy publicly so reviewers can test live |
| **Posts** | 12 | 3 approved posts | Up to 5 posts/day @ 4 pts each | Prepared 5 new ready-to-copy social post drafts with evidence links | Publish manually and submit URLs on portal |
| **Product Feedback** | 0 | Form not filled | Feedback form not yet submitted | Prepared genuine, evidence-backed product feedback draft in `HACKATHON_SUBMISSION_KIT.md` | Submit feedback form on hackathon portal |

---

## 2. Project Score (32/50 → Target Improvement) Breakdown

| Scoring Criterion | Current Evidence | Gap | Proposed / Applied Improvement |
|---|---|---|---|
| **Product Completeness** | 6 Sarvam products, Order Desk, Distributor Workspace, Broadcast Studio, Bulbul Lab | Shopkeeper couldn't view catalog stock levels alongside order history in Order Desk | Added **FMCG Catalog & Live Stock** panel next to **Order History & Lifecycle** in `OrderDeskPage.jsx` |
| **User Experience** | Dark navy sidebar, 5-step Order Desk, role-gated navigation | Unauthenticated users needed clearer production login vs dev demo separation | Implemented production login gate, hidden demo switcher when `DEMO_MODE=false`, and `401` expiry handling |
| **Real-World Usefulness** | Solves Tamil/Hindi kirana chit/voice → distributor ticket + khata risk | Needed broader Indian language coverage beyond 2 languages | Live-verified **9 Indian languages** E2E (`hi-IN`, `ta-IN`, `en-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `mr-IN`, `pa-IN`, `te-IN`) |
| **Sarvam Integration Depth** | Document AI, Saaras v4, Sarvam 105B, Prism, Mayura, Bulbul v4 Pro | Flash-only voices in SDK caused HTTP 400s on Pro | Added `voice_validator.py` with **13 live-verified Pro voices** across 9 languages |
| **Technical Implementation** | FastAPI, SQLite migrations, PBKDF2 auth, tenant isolation, 37 pytest tests | Needed clean production deployment & persistent storage config | Added `render.yaml` 1 GB persistent disk, `STORAGE_DIR`, `EVALUATOR_PASSWORD` provisioning |
| **Reliability** | Rate limiting, `X-Correlation-ID`, short DB transactions, partial take failure persistence | Nested SQLite lock fixed on Day 6; CI green | 37 automated tests + GitHub Actions CI green |
| **Accessibility** | Responsive sidebar & mobile menu | Consistent contrast & clear status labels | Verified E2E status badges & clear error/loading states |
| **Documentation** | `README.md`, `BUILD_STATUS.md`, `SARVAM_PRODUCT_ROADMAP.md` | Local `file:///Users/...` paths and mismatched language counts | Reconciled all docs with relative GitHub links and exact live verification evidence |
| **Demo Readiness** | Working local app | No public URL or recorded demo video yet | Prepared 2-min demo script, 4-min presentation script, and screenshot checklist |
