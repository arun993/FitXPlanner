# FitPlanner Development Roadmap

This file is the running record of completed and pending work. It is updated at the end of every phase.

Status legend: ✅ done · 🟡 in progress / partially verified · ⬜ pending

## Next session: start here

The work is on branch `phase-1-foundation` ([PR #1](https://github.com/arun993/FitXPlanner/pull/1)). The session that wrote it had no package access, so finish verifying Phase 1 before starting Phase 2:

1. Confirm package access: `pip download fastapi --no-deps -d /tmp/x` and `npm view react version`.
2. Backend: create a virtualenv in `backend/`, `pip install -r requirements-dev.txt`, then pin the resolved versions in `requirements.txt`.
3. Run `pytest` (unit and integration tests) and fix any failures.
4. Start PostgreSQL inside the sandbox (no Docker there), for example from a pip- or npm-distributed binary.
5. Run `alembic revision --autogenerate -m "initial schema"`, review the generated file, then `alembic upgrade head` and `alembic check`.
6. Frontend: `npm install` (commit `package-lock.json`), then `npm run typecheck`, `npm run lint` and `npm run build`.
7. Start Uvicorn and Vite, open the System Status page and confirm that the API and database both report OK.
8. Update the verification log below, commit, and push to `phase-1-foundation`.

## Phase overview

| Phase | Scope | Status |
|---|---|---|
| 1 | Project setup, architecture, database schema, tooling | 🟡 Code written; runtime verification blocked (see "Environment blockers") |
| 2 | UI design system, app shell, sidebar, theming, page layouts | ⬜ |
| 3 | Authentication (register/login/JWT), onboarding, profile management | ⬜ |
| 4 | Body analysis engine (BMI, BMR, TDEE, calorie target, macros, safety warnings) | 🟡 Engine and 31 unit tests done; API endpoint pending |
| 5 | Food database import, search, calorie calculator, custom foods, recipes | 🟡 Nutrition and recipe maths with 13 unit tests done; data import and API pending |
| 6 | Personalised diet plan generation (templates + portion optimiser) | ⬜ |
| 7 | Budget optimiser, food/meal replacement, option comparison, price overrides | ⬜ |
| 8 | Food diary, progress tracker, charts | ⬜ |
| 9 | Workout planner, exercise library, grocery planner | ⬜ |
| 10 | AI fitness assistant (OpenAI-compatible, grounded in user data and food DB) | ⬜ |
| 11 | Test hardening, security review, Docker deployment, documentation polish | ⬜ |

## Phase deliverables

### Phase 1: Project setup and architecture
- [x] Monorepo layout (`backend/`, `frontend/`, `docs/`)
- [x] Architecture document (`docs/ARCHITECTURE.md`)
- [x] Database design document with ER diagram (`docs/DATABASE.md`)
- [x] Backend skeleton: FastAPI app factory, settings, error envelope, logging, health check
- [x] SQLAlchemy 2.0 models for the complete schema (23 tables)
- [x] Alembic configuration
- [ ] Initial Alembic migration (generated with `--autogenerate` against PostgreSQL, then reviewed)
- [x] Backend tests: health endpoint, schema constraints (written, not yet executed)
- [x] Frontend skeleton: Vite, React, TypeScript, Tailwind CSS v4, React Router, theme tokens, API client
- [x] Docker Compose (PostgreSQL, API, web), Dockerfiles, `.env.example` files
- [x] README with setup instructions
- [ ] `pip install` / `npm install`, lockfiles, pinned versions
- [ ] Run backend tests, run `alembic upgrade head` on PostgreSQL, start both servers

### Phase 2: UI and frontend
- [ ] Design tokens (green accent, light/dark), typography, spacing scale
- [ ] Reusable components: Button, Card, Input, Select, Badge, Modal, Tabs, ProgressBar, StatCard, EmptyState, Skeleton, Toast
- [ ] App shell: collapsible sidebar (10 sections), top bar, mobile drawer
- [ ] Route structure with protected routes and onboarding gate

### Phase 3: Authentication and profiles
- [ ] `POST /auth/register`, `POST /auth/login`, `POST /auth/token` (Swagger), `GET /auth/me`
- [ ] Argon2 password hashing (pwdlib), PyJWT access tokens, token versioning for "log out everywhere"
- [ ] Login rate limiting
- [ ] Multi-step onboarding form; `GET/PUT /profile` including allergies and food likes/dislikes

### Phase 4: Body analysis engine
- [x] Pure-Python calculators with unit tests (`app/calculators/body.py`, 31 tests)
- [ ] `POST /calculator/body-analysis` with step-by-step explanations and warnings

### Phase 5: Food database and calculator
- [x] Nutrition, cost, recipe-yield and raw-ingredient maths (`app/calculators/nutrition.py`, 13 tests)
- [ ] Import nutrient data from published tables (IFCT 2017 / USDA FoodData Central) with per-row source codes
- [ ] Cooked dishes computed from raw-ingredient recipes with yield factors
- [ ] `GET /foods`, `GET /foods/{id}`, `POST /foods/custom`, `POST /calculator/food`, recipes CRUD

### Phase 6: Diet planner
- [ ] Meal templates (Indian meals, by slot and diet type)
- [ ] Portion optimiser (bounded least squares, rounding to practical portions)
- [ ] `POST /diet/generate`, `GET /diet/history`, `PUT /diet/{id}`

### Phase 7: Budget optimisation and replacement
- [ ] Protein-per-rupee and calorie-per-rupee ranking, cheaper same-role swaps
- [ ] `POST /diet/{id}/replace-meal`, item alternatives and replacement, side-by-side comparison
- [ ] Per-user price overrides

### Phase 8: Diary and progress
- [ ] `GET/POST/PUT/DELETE /diary`, daily totals vs targets, charts
- [ ] `POST /progress`, `GET /progress/history`, weekly/monthly summaries, goal completion %

### Phase 9: Workouts and groceries
- [ ] Exercise library seed, split generator (PPL, Upper/Lower, Full body, Beginner)
- [ ] `POST /workouts/generate`, `GET /workouts`, `POST /workouts/complete`
- [ ] `POST /grocery/generate` (recipe expansion to raw ingredients), `GET /grocery`, `PUT /grocery/{id}`, custom items

### Phase 10: AI assistant
- [ ] Backend-only OpenAI-compatible client (configurable base URL, model, key)
- [ ] Context grounding (profile, targets, diary, matching foods with DB values)
- [ ] Hourly/daily per-user limits, graceful provider-failure handling, chat history

### Phase 11: Hardening and deployment
- [ ] Data-isolation tests for every user-owned resource
- [ ] Security headers, CSP, dependency audit
- [ ] Docker Compose end-to-end run, demo seed data, final documentation

## Verification log

| Phase | Check | Result |
|---|---|---|
| 1 | `python -m compileall app alembic` | ✅ all modules compile |
| 1 | `ruff check .` and `ruff format --check .` | ✅ clean |
| 1 | `pyright` (third-party packages not installed) | ✅ no errors other than unresolved imports |
| 1 | `prettier --check` on frontend sources | ✅ clean |
| 1 | `tsc` with React types | ⬜ needs `npm install` |
| 1 | `pytest` (health, settings, schema constraint and cascade tests) | ⬜ needs `pip install` |
| 1 | `alembic revision --autogenerate` + `alembic upgrade head` on PostgreSQL | ⬜ needs packages and a PostgreSQL server |
| 1 | Start Uvicorn and Vite, load the System Status page | ⬜ needs both installs |
| 4 | `pytest app/tests/unit` (body analysis engine) | ✅ 31 passed |
| 5 | `pytest app/tests/unit` (nutrition and recipe maths) | ✅ 13 passed |

## Environment blockers

| Date | Blocker | Impact | Resolution |
|---|---|---|---|
| Phase 1 | Sandbox network mode is "connections access only": PyPI and the npm registry return HTTP 403, and PostgreSQL/Docker are not installed | Dependencies cannot be installed, so the app cannot be started or tested here. Only syntax checks and linting ran. | Switch the Kiro Web sandbox network access to **Common dependencies** (Settings → Environments). PostgreSQL can then be run inside the sandbox from a pip/npm-distributed binary for verification. |
| After the switch | The setting was changed to Common dependencies, but this session's sandbox still reports "connections access only"; the GitHub gateway answers "No user principal found" | Same as above | Code pushed to GitHub ([PR #1](https://github.com/arun993/FitXPlanner/pull/1), branch `phase-1-foundation`). Continue in a new session on that branch |

## Decision log

| # | Decision | Reason |
|---|---|---|
| D1 | All endpoints under `/api/v1` | Versioning; a single reverse-proxy rule in production |
| D2 | Synchronous SQLAlchemy 2.0 + psycopg 3 | Simpler than async, adequate for the load, easier to explain and debug |
| D3 | Integer primary keys | Readable; every user-owned query filters by owner and returns 404 for foreign records |
| D4 | Enums stored as VARCHAR + CHECK (non-native) | Alembic-friendly; adding a value does not need `ALTER TYPE` |
| D5 | Multi-valued attributes that are queried get association tables (allergies, food likes/dislikes); parameter snapshots that are never queried use JSON | Keeps the schema in 3NF where it matters |
| D6 | Cooked dishes are recipes of raw ingredients | Nutrition is computed, not guessed; the grocery list can expand dishes into raw ingredients |
| D7 | Diary entries snapshot their nutrients | History must not change when a custom food is edited later |
| D8 | Prices are editable estimates with per-user overrides | Prices vary by city and season; no live prices are claimed |
| D9 | Diet generation = curated meal templates + numeric portion optimisation; the LLM never produces nutrient numbers | Realistic Indian meals, deterministic and testable maths |
| D10 | PyJWT + pwdlib (Argon2) | passlib and python-jose are unmaintained; FastAPI's own docs moved to these |
| D11 | Bearer token in `Authorization` header, `token_version` claim for revocation | Works with Swagger's Authorize button; supports logout-everywhere and invalidation on password change |
| D12 | httpx for the AI client instead of the OpenAI SDK | Small, transparent, works with any OpenAI-compatible server, easy to mock in tests |
| D13 | Models are portable to SQLite | Fast unit tests without a database server; PostgreSQL remains the target for the app and migrations |
| D14 | Enums live in `app/core/enums.py` | Models, schemas and calculators share them; calculators must not import the ORM |
| D15 | Tests split into `unit/` (standard library only) and `integration/` (full stack) | Calculation rules stay testable anywhere, even without installed packages |
