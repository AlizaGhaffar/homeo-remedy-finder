# CLAUDE.md: Homeopathy Repertorization Tool

## Project
Decision-support web app for a homeopathy doctor. She enters a patient's symptoms, selects matching rubrics from the repertory (Repertorium Publicum: Kent's Repertory plus later additions), and the system returns the top 8 remedies ranked by score, with star rating and % match. Boericke's Materia Medica is shown as reference text per remedy. The doctor makes the final prescription. The tool never prescribes.

## Hard constraints
- NO AI/LLM/ML anywhere. All logic is deterministic and rule-based.
- Never invent or guess repertory/materia medica data. Only load data from files I provide, or from the approved source: the OOREP dump (repertory "publicum" + Boericke's Pocket Manual 1906), converted by backend/app/importers/oorep.py. Rows that cannot be linked exactly are left out and reported, never guessed. Sample seed data must be clearly labeled SAMPLE.
- Scoring logic must be pure functions, separate from UI and DB code.

## Tech stack
- Backend: Python 3.11+, FastAPI (JSON API only), PostgreSQL (SQLite for local dev), SQLAlchemy, Alembic migrations, pytest, ruff
- Frontend: Next.js (App Router) + TypeScript + Tailwind CSS + shadcn/ui
- Frontend talks to backend only via REST API. Scoring logic lives ONLY in the backend, never duplicated in the frontend.
- API contract: FastAPI auto-generates OpenAPI; frontend uses generated TypeScript types from it. No hand-written duplicate types.
- No login. Runs on the doctor's computer (127.0.0.1), and also online on Vercel (backend + frontend, free plan) by the user's decision on 2026-11-28; the link is shared only with the doctor. No patient data is stored anywhere.
- Monorepo layout: /backend and /frontend
- Frontend tests: Vitest + React Testing Library; one Playwright e2e test for the main flow (search -> select rubrics -> see top 8).

## UI rules
- Target user is a non-technical doctor. Plain-language labels, big click targets, minimal screens, works on tablet.
- Main screen is one page: search, selected rubrics with importance control, live ranked top-8 results.
- Include print/PDF export of results and a medical disclaimer.

## Scoring rules (source of truth)
- Grades: 1 (plain), 2 (italic), 3 (bold caps) as in Kent.
- Each selected rubric has weight (default 1; allowed 1-3).
- remedy_score = sum(grade * weight) over selected rubrics where remedy appears
- max_possible = sum(3 * weight) over ALL selected rubrics
- match_percent = remedy_score / max_possible * 100
- coverage = rubrics covered / rubrics selected
- Sort by: score desc, then coverage desc, then remedy name asc
- Stars (1-5) from match_percent via thresholds in config, not hardcoded
- Return top 8 only

## Working rules
- Before coding any phase: write a short plan and wait for my approval.
- Work in small phases. After each phase: run tests, summarize what changed, and stop for my review.
- If a requirement is unclear or data is missing, ask. Do not assume.
- Write tests for every scoring function before the UI uses it.
- Keep functions small, typed, and documented. No dead code.
- Never commit secrets. Use .env and provide .env.example.
- Keep README.md short (what the app does). Setup and run steps live in docs/DEVELOPMENT.md; keep it updated.
- Show a medical disclaimer on every results page.
