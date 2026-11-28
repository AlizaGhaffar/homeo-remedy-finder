# Remedy Finder: setup and technical details

Decision support for a homeopathic doctor. She searches repertory rubrics
(**Repertorium Publicum**: Kent's Repertory plus later additions),
chooses the ones that match the patient and marks how important each one is. The app then
shows the **top 8 remedies** with a score, % match, coverage and a 1–5 star rating.
**Boericke's Materia Medica** text is shown as reference for each remedy.

> **The tool never prescribes.** It ranks remedies with fixed, transparent arithmetic.
> The doctor makes the final decision. There is no AI/ML anywhere in this app.
> 🔒 **No login.** On the computer the app runs only on `127.0.0.1`, so other devices on
> the network cannot open it. It can also run online: see [Online on Vercel](#online-on-vercel-free). No patient data is saved:
> (`127.0.0.1`); other devices on the network cannot open it. No patient data is saved:
> the chosen symptoms live only in the open page.

> 📚 **Real data comes from OOREP**: Repertorium Publicum (V. Polony 2008, GPL v3) and
> Boericke's *Pocket Manual of Homoeopathic Materia Medica* (1906, public domain). Publicum
> contains all Kent remedies checked so far with mostly the same grades, plus about 3–7% added
> remedies (including modern provings), so a ranking can differ a little from the printed Kent.
> See [Loading the real data](#loading-the-real-data).
>
> ⚠️ The bundled `data/sample` files are **SAMPLE (fictional) data** for tests. While they are
> loaded, the app shows a yellow "SAMPLE DATA" banner.

## Features

- **Rubric search** by symptom words, or a whole sentence in English or Roman Urdu
  (e.g. `raat ko ghabrahat aur pyaas bohat`).
- **Importance control** (Normal / Important / Very important) for each chosen symptom.
- **Live top-8 ranking** with score, % match, coverage bar and 1–5 stars.
- **Remedy lookup** by name or abbreviation (e.g. `Bell.`) with Boericke's text.
- **Print / Save as PDF** of the chosen symptoms and results, with a medical disclaimer.
- **One-click start** on Windows (`Start Remedy Finder.bat`); works on a tablet-sized screen.

## Quick start

```bash
git clone https://github.com/AlizaGhaffar/homeo-remedy-finder.git
cd homeo-remedy-finder
```

Then follow [Setup](#setup-first-time), [Loading the real data](#loading-the-real-data)
and [Run](#run) below. The repertory data itself is **not** in this repository; you
download and convert it once on your own computer.

## How scoring works

Source of truth: [`CLAUDE.md`](../CLAUDE.md). Implemented as pure functions in
[`backend/app/scoring/engine.py`](../backend/app/scoring/engine.py).

| Term | Rule |
|---|---|
| Grade | 1 plain, 2 italic, 3 bold caps (as in Kent) |
| Importance (weight) | Normal = 1, Important = 2, Very important = 3 |
| Remedy score | Σ grade × weight over chosen rubrics that contain the remedy |
| Max possible | Σ 3 × weight over **all** chosen rubrics |
| % match | score ÷ max possible × 100 |
| Coverage | rubrics containing the remedy ÷ rubrics chosen |
| Order | score ↓, then coverage ↓, then remedy name A→Z |
| Stars | 1 + number of thresholds reached; thresholds in config (`STAR_THRESHOLDS`, default 20/40/60/80 %) |

## Project layout

```
backend/    FastAPI + SQLAlchemy + Alembic (Python 3.11+)
  app/scoring/      pure scoring engine (no DB/HTTP)
  app/services/     search, repertorization
  app/api/          HTTP routes (/api/...)
  app/importers/    dataset loader, OOREP converter, CLI
  data/sample/      SAMPLE dataset (fictional)
  openapi.json      API contract (source of the frontend TS types)
frontend/   Next.js (App Router) + TypeScript + Tailwind + shadcn/ui
  src/components/   main screen pieces
  src/lib/api/      typed API client (schema.d.ts is GENERATED)
  e2e/              Playwright test
docs/DATA_FORMAT.md format for importing real Kent/Boericke data
```

## Setup (first time)

Requirements: Python 3.11+, Node.js 20+.

### Backend

```bash
cd backend
python -m venv .venv
# Windows:   .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env              # defaults use SQLite (homeo.db)
alembic upgrade head              # create tables
python -m app.importers load-sample   # SAMPLE data; for real data see "Loading the real data"
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local
```

## Run

### One click (for the doctor)

Double-click **`Start Remedy Finder.bat`** in the project folder. It:
1. updates the database tables if needed,
2. the first time only, prepares the screens (`npm run build`, about a minute),
3. starts the backend (`127.0.0.1:8000`) and frontend (`127.0.0.1:3000`) in two small windows,
4. opens http://127.0.0.1:3000 in the browser.

To stop the app, close the two "Remedy Finder" windows.
After updating the app's code, delete the `frontend\.next` folder once so the next start
prepares the new screens.

### Two terminals (for development)

```bash
# 1) backend → http://127.0.0.1:8000  (API docs at /docs)
cd backend && uvicorn app.main:app --host 127.0.0.1 --reload

# 2) frontend → http://127.0.0.1:3000
cd frontend && npm run dev
```

### Using it

1. Type a symptom (e.g. `head pain`) or a whole sentence in English or Roman Urdu
   (e.g. `raat ko ghabrahat aur pyaas bohat`) and tap **Add** on the right rubric.
   A sentence is split into symptoms at commas, "and" and "aur"; each symptom shows the
   repertory words it searched for and any word that was left out.
2. Set **How important?** for each chosen symptom.
3. The **Top remedies** list updates on its own. Tap **Read about this remedy** for the materia medica text.
4. **Print / Save as PDF** prints the chosen symptoms, the results and the disclaimer.
5. For the next patient, use **Clear all** (or reload the page).
6. To read one remedy directly, type its name or abbreviation (e.g. `Bell.`) under
   **Look up a remedy** and tap it. Its Materia Medica (Boericke) text opens.

### The word list (sentence search)

`backend/data/vocabulary.csv` turns everyday and Roman Urdu words into the words the
repertory uses (`sar dard` → `head pain`, `short height` → `dwarfishness`,
`leucorrhoea` → `leucorrhea`) and marks filler words to ignore (`ko`, `hai`, `the`).
No AI is involved: it is a plain lookup, longest phrase first. Words not in the list are
searched as typed. If no rubric has every word, the closest rubrics are shown instead.

**The list is a DRAFT and must be checked by the doctor.** It opens in Excel. Add a row
`phrase,means` for a new word; leave `means` empty for a filler word. Restart the app
after editing it.

## Tests & checks

```bash
# backend
cd backend
pytest                         # scoring, importers, API, OpenAPI snapshot
ruff check . && ruff format --check .

# frontend
cd frontend
npm run lint && npm run typecheck
npm test                       # Vitest + React Testing Library
npx playwright install chromium   # first time only
npm run e2e                    # starts backend (port 8100, throwaway e2e.db) + frontend (3100)
```

## Changing the API

The frontend never hand-writes API types. After changing backend schemas:

```bash
cd backend && python -m app.export_openapi openapi.json
cd ../frontend && npm run gen:api
```

`tests/test_openapi.py` fails if `openapi.json` is out of date.

## Loading the real data

Done once (and again only when you want a newer OOREP version). Takes about a minute.

```bash
cd backend
mkdir -p data/oorep
curl -L -o data/oorep/oorep.sql.gz https://raw.githubusercontent.com/nondeterministic/oorep/master/oorep.sql.gz
python -m app.importers convert-oorep data/oorep/oorep.sql.gz data/real
python -m app.importers load data/real/dataset.json
```

- Version checked on 2026-11-26: SHA-256
  `82202cd06da1b0eaa5d356f69dbb72db11c76a3edae8c5253bda356f050b35aa`.
  A newer file may differ; read the two reports below again after converting it.
- The converter only reads the dump as text. It never runs SQL from it.
- It uses repertory `publicum` and materia medica `boericke` only.
- **`data/real/conversion_report.txt`** lists everything left out instead of guessed:
  Boericke chapters linked to the wrong remedy in the source (e.g. *Radium bromatum* text
  linked to *Cadmium bromatum*), a rubric with an empty level, and a remedy listed twice
  in one rubric with different grades.
- **`data/real/spot_check.txt`** lists 10 common rubrics with their remedies by grade.
  The doctor compares them with her printed Kent before relying on the app.
- `data/oorep/` and `data/real/` are git-ignored (large files; GPL v3 data).

### Other data

Files in the format of [`docs/DATA_FORMAT.md`](DATA_FORMAT.md) (with `"is_sample": false`)
load the same way: `python -m app.importers load path/to/dataset.json`.

Every import checks every row first. If anything is wrong it changes nothing and reports the
line. Otherwise it replaces all repertory data in one transaction. To go back to the SAMPLE
data, run `python -m app.importers load-sample`.

## Online on Vercel (free)

The app can also run online, so the doctor can open it on her phone. It is two Vercel
projects made from this one GitHub repository. There is **no login**: anyone with the link
can open it, so share the link only with the doctor. No patient data is saved online either.

The backend uses `backend/deploy/homeo.db`, a read-only copy of the real database
(see [`backend/deploy/DATA_LICENSE.md`](../backend/deploy/DATA_LICENSE.md)).

### 1. Backend

1. On vercel.com, sign in with GitHub and choose **Add New → Project**.
2. Import `homeo-remedy-finder`. Set **Root Directory** to `backend`.
3. Under **Environment Variables** add:
   - `DATABASE_URL` = `sqlite:///file:deploy/homeo.db?mode=ro&immutable=1&uri=true`
4. Click **Deploy**. When it finishes, open `https://<backend-link>/api/health`. It should
   show `{"status":"ok"}`. Copy the backend link.

### 2. Frontend

1. **Add New → Project** again and import the same repository. Set **Root Directory** to `frontend`.
2. Under **Environment Variables** add:
   - `BACKEND_URL` = the backend link from step 1 (for example `https://homeo-backend.vercel.app`, no `/` at the end)
3. Click **Deploy**. The frontend link is the one to give the doctor.

Every push to `main` on GitHub updates both projects on its own.

### After loading new data

The online app does not read `backend/homeo.db`. After loading new data on the computer, copy it
to the deploy folder and push:

```bash
cp backend/homeo.db backend/deploy/homeo.db
git add backend/deploy/homeo.db && git commit -m "data: update online database" && git push
```

## Data licenses

- Repertorium Publicum: © V. Polony 2008, GPL v3 (via [OOREP](https://github.com/nondeterministic/oorep)).
- Boericke's *Pocket Manual of Homoeopathic Materia Medica* (1906): public domain.
- This data is downloaded by each user and is not stored in this repository.

## Medical disclaimer

This software is a reference aid for qualified practitioners. It does not diagnose,
treat or prescribe. Every result must be judged by the doctor.

## Security notes

- Both servers listen on `127.0.0.1` only. Do not change this to `0.0.0.0`: there is no login,
  so anyone who can reach the port could use the app.
- Secrets (if any are added later) live only in `.env` files, which are git-ignored.
