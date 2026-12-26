# FitPlanner Development Roadmap

This file is the running record of completed and pending work. It is updated at the end of every phase.

Status legend: ✅ done · 🟡 in progress / partially verified · ⬜ pending

## Next session: start here

The work is on branch `phase-1-foundation` ([PR #1](https://github.com/arun993/FitXPlanner/pull/1)). Phases 1 to 9 are verified (see the verification log). **Phase 10 (AI fitness assistant) is next.**

What Phase 10 can build on:

- `chat_history` exists since Phase 1 (role, content, created_at, indexed by user and time), for history and for counting requests against hourly and daily limits. Guest accounts get lower limits, as agreed when guest mode was added.
- Settings already define `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL`, a timeout, output-token and temperature settings, hourly and daily request limits and a maximum message length (`app/core/config.py`); the health check reports whether the assistant is configured. The key stays on the backend; the client should be OpenAI-compatible.
- Grounding (ARCHITECTURE §6.8): the profile, targets (`body_analysis_service.analyse_profile`), today's diary (`diary_service.day_view`), the followed diet plan (`diet_service.current_plan(saved_only=True)`), the workout plan (`workout_service.active_plan`) and foods from the database with their real values and prices (`value_service.best_value`, `food_service.search_foods`, `PriceBook.for_user`). The model must not produce nutrient numbers itself; nutrition comes from the database.
- Tests must never call a real provider: `AI_API_KEY` is empty in the test settings, so the client needs a fake transport for tests.

Then: `POST /assistant/chat`, chat history, limits and graceful provider failures, and the AI Fitness Assistant page.

To run the stack inside the Kiro sandbox (no Docker, no root PostgreSQL), follow the [sandbox recipe](#sandbox-recipe-postgresql-without-docker) under "Environment blockers". **Continue as guest** gives a signed-in session with a sample profile in one click; only 5 guests can start per hour from one address, so long browser runs restart the API between suites.

## Phase overview

| Phase | Scope | Status |
|---|---|---|
| 1 | Project setup, architecture, database schema, tooling | ✅ Verified on PostgreSQL 16.16, Python 3.12 and 3.11, Node 24 |
| 2 | UI design system, app shell, sidebar, theming, page layouts | ✅ 81 frontend tests; 17 screens checked in Chromium, light and dark, desktop and phone |
| 3 | Authentication (register/login/JWT), guest accounts, onboarding, profile management | ✅ 145 backend tests (96 integration tests also on PostgreSQL), 99 frontend tests, 10 end-to-end flows in Chromium against the real API |
| 4 | Body analysis engine (BMI, BMR, TDEE, calorie target, macros, safety warnings) | ✅ API, dashboard targets and a step-by-step analysis page; safety paths checked in Chromium |
| 5 | Food database import, search, calorie calculator, custom foods, recipes | ✅ 525 foods from IFCT 2017 and USDA SR28 with sources; 251 backend tests (167 integration tests also on PostgreSQL), 138 frontend tests, 14 checks in Chromium |
| 6 | Personalised diet plan generation (templates + portion optimiser) | ✅ 37 Indian meal templates, portion optimiser, plan API and Diet Planner page; 386 backend tests (190 integration tests also on PostgreSQL), 157 frontend tests, 11 checks in Chromium |
| 7 | Budget optimiser, food/meal replacement, option comparison, price overrides | ✅ Cheaper swaps in new plans, side-by-side meal and food replacement, best value per ₹, your own prices everywhere; 423 backend tests (209 integration tests also on PostgreSQL), 165 frontend tests, 9 checks in Chromium |
| 8 | Food diary, progress tracker, charts | ✅ Diary with targets, charts and plan logging; check-ins with goal completion, comparison and weekly and monthly summaries; 478 backend tests (253 integration tests also on PostgreSQL), 193 frontend tests, 17 checks in Chromium |
| 9 | Workout planner, exercise library, grocery planner | ✅ Weekly plans for four splits from the goal, experience, equipment and time; 96 exercises with instructions; completed workouts; grocery lists from a saved plan with dishes as raw ingredients, buyable amounts and costs against the weekly budget; 721 backend tests (284 integration tests also on PostgreSQL), 211 frontend tests, 15 checks in Chromium |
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
- [x] Initial Alembic migration `20261225_a3631e26de75_initial_schema.py` (autogenerated against PostgreSQL 16, reviewed, round-tripped)
- [x] Backend tests: health endpoint, settings, schema constraints and cascades (on SQLite, and on PostgreSQL through `TEST_DATABASE_URL`)
- [x] Frontend skeleton: Vite, React, TypeScript, Tailwind CSS v4, React Router, theme tokens, API client
- [x] Docker Compose (PostgreSQL, API, web), Dockerfiles, `.env.example` files
- [x] README with setup instructions
- [x] Pinned versions: `requirements.txt`, `requirements-dev.txt`, `frontend/package-lock.json`
- [x] Backend tests run, `alembic upgrade head` applied on PostgreSQL, both servers started, System Status page reports API and database OK

### Phase 2: UI and frontend
- [x] Design tokens in `src/index.css`: green brand scale, macro colours, light/dark surfaces, focus ring, radii, shadows, motion (reduced-motion respected), WCAG AA contrast rules; self-hosted Inter variable font; Tailwind's 4 px spacing scale
- [x] Reusable components in `src/components/ui/`: Button (and `buttonVariants` for links), Card, Input, PasswordInput, Select, Badge, Alert, Modal, Drawer, Tabs, ProgressBar, StatCard, EmptyState, Skeleton, Spinner, PageHeader, and toasts (`ToastProvider` + `useToast`)
- [x] App shell (`layouts/AppLayout.tsx`): sidebar with the ten sections in brief order, collapsible to an icon rail (remembered per device), mobile drawer, top bar with theme toggle, skip link, focus moved to the page heading after navigation, page titles, medical and price disclaimer
- [x] Route structure (`src/routes.tsx`): `GuestOnly` (sign-in, registration), `RequireAuth`, `RequireProfile` (the onboarding gate), open-redirect-safe `?next=`, lazy-loaded pages, route error screen
- [x] Sign-in and registration pages with Zod validation and API field errors, wired to the Phase 3 contract; session store with expiry handling and cross-tab sign-out
- [x] Pages: Dashboard (metric tiles show "—" until Phase 4, section directory), My Profile (account details), Settings (theme, sign out), onboarding stand-in, and a planned-features page for each section built later
- [x] Frontend tests: Vitest, Testing Library and jsdom (`npm test`)
- [x] Development-only component gallery at `/dev/components`, left out of production builds

### Phase 3: Authentication and profiles
- [x] `POST /auth/register`, `POST /auth/login`, `POST /auth/token` (Swagger "Authorize"), `GET /auth/me`
- [x] Argon2id hashing (pwdlib, with rehash on outdated parameters), PyJWT HS256 access tokens with `token_version` revocation, the same error for an unknown email and a wrong password (with a dummy hash check, so timing matches too)
- [x] Rate limits: sign-in 20 per 15 min per address and 5 failures per 15 min per email; 10 new accounts and 5 guest accounts per hour per address; `429` with `Retry-After`
- [x] **Continue as guest** (requested after Phase 2): `POST /auth/guest` creates a private account with no email or password and an editable sample profile; `POST /auth/upgrade` keeps its data under a normal account; `DELETE /auth/guest` leaves it; guests expire after `GUEST_ACCOUNT_DAYS` (30)
- [x] `GET/PUT /profile`: every onboarding field, allergies, preferred and disliked foods (system foods or the user's own; others' foods look unknown), target weight checked against the goal
- [x] Four-step onboarding form, editable profile page, guest banner and upgrade dialog
- [x] Settings: change password (other devices signed out), sign out on every device; for guests, create account or leave
- [x] Migration `0265da95861f` (guest accounts), cleanup command `python -m app.database.cleanup_guests`
- [x] Preferred and disliked foods picker in the UI: built in Phase 5, once the food database existed (the API accepted them from Phase 3)

#### Auth and profile API

All paths are under `/api/v1`; errors use the standard envelope. Interactive docs: `/api/docs`.

| Endpoint | Purpose | Success | Main errors |
|---|---|---|---|
| `POST /auth/register` | `{full_name, email, password}`; password 8 to 128 characters | `201` token | `409` email taken (also on `body.email`), `422`, `429` |
| `POST /auth/login` | `{email, password}` | `200` token | `401` "Incorrect email or password.", `429` |
| `POST /auth/token` | Same, as an OAuth2 password form for Swagger | `200` token | as login |
| `POST /auth/guest` | Start a guest account with the sample profile | `201` token valid until the account expires | `429` |
| `DELETE /auth/guest` | Leave the guest account: deletes it and its data | `204` | `409` for registered accounts |
| `POST /auth/upgrade` | Guest → registered, `{full_name, email, password}`; data kept; guest token revoked | `200` new token | `409`, `422`, `429` |
| `POST /auth/change-password` | `{current_password, new_password}`; other sessions revoked | `200` new token | `422` wrong current password (on `body.current_password`), `409` for guests |
| `POST /auth/logout-all` | Revoke every token of the account | `204` | `409` for guests |
| `GET /auth/me` | `{id, email, full_name, is_guest, has_profile, guest_expires_at}` | `200` | `401` |
| `GET /profile` | The profile with allergies and food likes | `200` | `404` before onboarding |
| `PUT /profile` | Create or replace the whole profile | `200` | `422` with field details |

A token is `{access_token, token_type: "bearer", expires_in}`. The client ends the session on a `401` for the session token it sent, unless the token was replaced while the request was in flight. A sign-in form `401` is shown on the form instead.

### Phase 4: Body analysis engine
- [x] Pure-Python calculators with unit tests (`app/calculators/body.py`, 36 tests; they run without any installed package)
- [x] `POST /calculator/body-analysis` (any values, nothing saved) and `GET /calculator/body-analysis` (the saved profile): BMI with WHO and Asian-Indian ranges and the healthy weight range, BMR (Mifflin-St Jeor, plus Katch-McArdle when body fat is known), TDEE, calorie target, macros and fibre, weekly change and weeks to target, each step with its formula and explanation, advisories and sources
- [x] Dietary notes for special needs (brief §5): vegan B12, calcium without dairy, checking labels with allergies. They never change a number
- [x] Dashboard: real calorie and protein targets, macro split, time to target, and important safety notes
- [x] Body analysis page at `/dashboard/body-analysis`: summary, macro split, outlook, BMI scale, every calculation step, notes, sources
- [x] Targets refresh as soon as the profile is saved (the analysis query is invalidated)

### Phase 5: Food database and calculator
- [x] Nutrition, cost, recipe-yield and raw-ingredient maths (`app/calculators/nutrition.py`, 17 tests), plus the custom-food energy check and the diet class of a dish
- [x] Import from published tables with a source and source code per row: 501 IFCT 2017 foods and 15 USDA SR28 foods (`scripts/extract_food_tables.py` → `app/data/foods/*.csv`, rules in `catalog.py` and `build.py`, 26 unit tests). Citations, licences, exclusions and conversions in `backend/app/data/foods/SOURCES.md`
- [x] Cooked dishes computed from raw foods: 9 dishes (rice, brown rice, four dals and pulses, rajma, soya bean, oats porridge) with cooked weights from dry-matter conservation
- [x] Idempotent seed `python -m app.database.seed_foods`, run by the Docker image on every start; migration `107b05e8d1b7` (food `notes`, `is_common`, name unique among a user's active foods)
- [x] `GET /foods` (search over names and Hindi/regional aliases, filters, paging), `GET /foods/categories`, `GET /foods/{id}`, `POST/PUT/DELETE /foods/custom`, `POST/PUT/DELETE /foods/recipes`, `POST /calculator/food`; data isolation tested on each
- [x] Calorie Calculator page: search with keyboard support, grams or servings, totals with energy split and every stored nutrient, source per food, estimated cost, allergy and diet warnings
- [x] Custom food form (label values per 100 g, calorie check) and recipe builder (ingredients, cooked weight, servings, live preview)
- [x] Food likes and dislikes picker in My Profile and onboarding

### Phase 6: Diet planner
- [x] 37 Indian meal templates (12 breakfasts, 9 snacks, 16 lunches and dinners) in `app/data/meals/templates.py`: catalog foods with portion limits, substitutes (paneer, then tofu), varied vegetables and fruit, optional sides; 92 unit checks, including a choice for every meal for every diet type with and without milk, gluten or peanut allergies
- [x] Portion optimiser (`app/calculators/diet.py`): weighted least squares on relative deviations, projected gradient descent within each portion's limits, rounding to practical steps, then a one-step local search; 20 unit tests
- [x] Template choice weighted by protein, budget fit, reach, likes and variety, reproducible from a stored seed
- [x] `POST /diet/generate`, `GET /diet/current`, `GET /diet/history`, `GET /diet/{id}`, `PUT /diet/{id}` (adjust grams, add or remove foods, rename, save, make current), `DELETE /diet/{id}`; per-user generation limit; data isolation tested on each
- [x] Warnings for calories, protein, budget and fibre, foods that clash with allergies, diet or dislikes, and plans made for an older profile
- [x] Diet Planner page with live totals while editing, history page, single-plan page, and today's meals on the dashboard
- [x] Atta, jowar and bajra get a "roti" serving (the flour for one roti, 30 g), so plans say "flour for 3 rotis"
- [x] Migration `72309427ae18`: `diet_plans.target_fibre_g`, `diet_meals.template_key`

### Phase 7: Budget optimisation and replacement
- [x] Budget maths (`app/calculators/budget.py`): value per ₹, like-for-like portions (protein, energy or weight), realistic-swap limits, cheapest savings; 17 unit tests with the meal-name rules
- [x] Swap groups in the templates (curry proteins, dals, roti flours, cooked rice, milks, oils, breads, nuts, vegetables, fruit), so paneer can become soya chunks but an omelette's eggs stay eggs
- [x] Generation fits the budget: while a plan is over budget, the biggest saving within a swap group is applied and the day is re-sized; meal names follow ("Roti, soya chunks and peas")
- [x] `GET /foods/value?metric=protein|kcal`: foods the user can eat ranked per ₹ with their prices
- [x] `GET /diet/{id}/meals/{meal}/options` and `POST /diet/{id}/replace-meal`: other meals for a slot, sized for what the rest of the day leaves, compared side by side
- [x] `GET /diet/{id}/items/{item}/alternatives` and `POST /diet/{id}/items/{item}/replace`: substitutes with matched portions and their change in calories, protein and cost, cheapest first
- [x] Per-user prices: `GET /prices`, `PUT /prices/{food}`, `DELETE /prices/{food}`, used by every cost (calculator, recipes, plans, rankings) through one price book
- [x] UI: replace-food and other-meals dialogs, a best-value card on the Diet Planner, a "Your prices" page, and links to it from the plan's cost

### Phase 8: Diary and progress
- [x] `GET /diary?date=` (meals, totals, what is left of the targets), `POST /diary`, `PUT /diary/{id}`, `DELETE /diary/{id}`; entries keep a nutrient snapshot (D7, D78); allergy and diet notes on entries
- [x] `POST /diary/copy-plan`: one meal, or every meal, of the saved plan the user follows
- [x] `GET /diary/summary?start=&end=`: every day's totals and the averages over logged days, for charts
- [x] `POST /progress`, `GET /progress/history`, `PUT /progress/{id}`, `DELETE /progress/{id}`; one check-in a day; the newest sets the profile's weight (D77)
- [x] `GET /progress/summary`: goal completion from the first check-in to the target (D79), the last 8 weeks and 6 months of weight and diary intake (`app/calculators/progress.py`, 11 unit tests)
- [x] Food Diary page: date picker and past days in the address, meal cards with search, grams or servings and a live preview, change and remove entries, log the saved plan, day total with progress bars, calorie split ring and a 7-day calorie chart
- [x] Progress Tracker page: check-in form, goal card, weight and measurement chart (30 days, 90 days, all) with the target line, comparison of two check-ins, weekly and monthly summaries, history with change and delete
- [x] Dashboard: today's intake and the weight goal

### Phase 9: Workouts and groceries
- [x] Exercise library: 96 exercises in `app/data/exercises.py` (main muscle, everything each one needs, movement, level, steps and a tip), seeded by `python -m app.database.seed_exercises` on every start; migration `3a0f584fd9c0` adds `exercise_equipment`, `exercises.is_unilateral`, `is_regression` and `workout_plans.notes`
- [x] Plan generator (`app/calculators/workout.py`, standard library only): recommended or chosen split (Push/Pull/Legs, Upper/Lower, Full body, Beginner), day templates of movement slots, exercise choice by equipment and level with rotation, sets, reps and rest by goal and experience, sessions sized to the minutes chosen; 187 unit tests, including every split × equipment × level × goal
- [x] `POST /workouts/generate`, `GET /workouts`, `POST /workouts/complete`, `GET /workouts/sessions`, `DELETE /workouts/sessions/{id}`, `GET /workouts/exercises[/{id}]`; safety notes from the profile; data isolation tested on each
- [x] Grocery maths (`app/calculators/grocery.py`): dishes to raw ingredients, buying units from the price label, rounding up to buyable amounts, totals against the budget; 25 unit tests
- [x] `POST /grocery/generate`, `GET /grocery?week_start=`, `POST /grocery/items`, `PUT /grocery/items/{id}` (the brief's `PUT /grocery/{id}`, D97), `DELETE /grocery/items/{id}`; costs from the user's prices; data isolation tested on each
- [x] Workout Planner page (settings form with equipment presets, days with exercises, instructions, sets × reps and rest, mark as done this week, change plan with confirmation), Exercise library page (search, muscle, equipment and level filters), Grocery Planner page (weeks, make the list from a saved plan, items by category, bought, quantities and units, remove, your own items, totals against the weekly budget, make again)

### Phase 10: AI assistant
- [ ] Backend-only OpenAI-compatible client (configurable base URL, model, key)
- [ ] Context grounding (profile, targets, diary, matching foods with DB values)
- [ ] Hourly/daily per-user limits (lower for guest accounts, as promised when guest mode was agreed), graceful provider-failure handling, chat history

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
| 1 | `pip install -r requirements-dev.txt` (Python 3.12.13), then `pip check` | ✅ installed, no broken requirements; the same pins install and pass on Python 3.11.15 |
| 1 | `pytest` (SQLite) | ✅ 73 passed, no warnings |
| 1 | `pytest app/tests/integration` with `TEST_DATABASE_URL` on PostgreSQL 16.16 | ✅ 29 passed, including the single-statement user-delete cascade through NO ACTION foreign keys |
| 1 | `pyright` with packages installed | ✅ 0 errors |
| 1 | `alembic revision --autogenerate -m "initial schema"` on PostgreSQL, file reviewed | ✅ 23 tables; every PK, FK, unique, CHECK and index uses the naming convention; partial unique indexes on active plans |
| 1 | `alembic upgrade head`, `alembic check`, `alembic downgrade base`, `alembic upgrade head` | ✅ "No new upgrade operations detected"; downgrade leaves only `alembic_version` |
| 1 | `npm install`, `npm audit` | ✅ lockfile committed, 0 vulnerabilities (after the Zod 4 upgrade, D17) |
| 1 | `npm run typecheck`, `npm run lint`, `npm run build` | ✅ clean; bundle 402.7 kB JS (126.6 kB gzip) |
| 1 | PostgreSQL + Uvicorn + Vite, `GET /api/v1/health` directly and through the Vite proxy, `/api/docs` | ✅ 200 `{"status":"ok","database":"ok"}` both ways; docs 200 |
| 1 | System Status page in headless Chromium | ✅ API "Online", database "Connected", AI "Not configured", no console errors. With PostgreSQL stopped: API 503 `degraded`, page shows "Unavailable" |
| 2 | `npm run typecheck`, `npm run lint`, `prettier --check` | ✅ clean (test files included) |
| 2 | `npm test` (Vitest 5, jsdom 31) | ✅ 81 passed in 9 files, no warnings: components, theme, toasts, API client, session expiry, route guards, safe `?next=`, app shell, sign-in and registration |
| 2 | `npm run build`, `npm audit` | ✅ main bundle 441.5 kB (138.6 kB gzip); each page is its own chunk; the dev gallery is not in the build; 0 vulnerabilities |
| 2 | Headless Chromium, 1440×900 and 390×844, light and dark: sign-in, registration errors, dashboard, collapsed sidebar, mobile drawer, settings, onboarding, 404, component gallery, modal and toast, status page, expired session | ✅ 17 screens, no console errors. `/auth/me` was stubbed in the browser for signed-in screens (the endpoint arrives in Phase 3); the status page used the real API and PostgreSQL |
| 2 | Bug found by the browser check | ✅ Fixed: the AuthProvider cleared the query cache on a first anonymous visit, which left `/status` on "Checking…". Two regression tests fail on the old code and pass now |
| 2 | Contrast review of the screenshots | ✅ Fixed: dark-mode danger buttons used dark text on red-500 (below 4.5:1); they now use white on red-600 in both themes |
| 3 | `pytest` (SQLite) | ✅ 145 passed, no warnings: hashing and JWT edge cases (forged, expired, revoked, `alg: none`), registration and sign-in, rate limits, password change, sign-out everywhere, guest creation, expiry, upgrade and deletion, profile validation, replacement and isolation |
| 3 | `pytest app/tests/integration` on PostgreSQL 16.16 | ✅ 96 passed, including the guest-credentials CHECK and the cascades from deleting a guest |
| 3 | Migration `0265da95861f`: upgrade, `alembic check`, constraint probes, downgrade with a guest row present, upgrade again | ✅ no drift; the CHECK rejects a registered account without an email and a guest with one; downgrade deletes guest rows, then restores NOT NULL |
| 3 | `ruff`, `pyright` | ✅ clean |
| 3 | `npm run build`, `npm audit` | ✅ main bundle 437 KB; the form libraries (125 KB) load only with pages that have forms, and the guest upgrade form loads when its dialog opens; 0 vulnerabilities |
| 3 | `npm test`, typecheck, lint, Prettier | ✅ 99 passed in 11 files: onboarding steps and API error routing, profile editing, guest start, upgrade and leave, password change, sign-out everywhere, a stale `401` after a token change |
| 3 | Chromium against the real API and PostgreSQL: register → onboarding (errors, 4 steps) → dashboard; edit profile and reload; change password; sign out; old password rejected, new one accepted, back to `?next=`; continue as guest; upgrade; leave guest (dark); mobile guest start | ✅ 10 flows, no console errors, no 5xx in the API log. Database afterwards: Argon2id hashes, budget 180 and peanut allergy saved, the left guest deleted |
| 3 | Bug found by the browser run | ✅ Fixed: radio cards and the Continue button sometimes ignored a click. Validation on blur inserted or removed an error line between mousedown and mouseup, so the content moved under the pointer. Profile forms now validate on change, with errors held back 600 ms while typing (D32). jsdom cannot see layout, so only the browser run caught it |
| 4 | `pytest app/tests/unit` (body analysis engine) | ✅ 31 passed |
| 4 | `pytest` (SQLite) / integration tests on PostgreSQL 16.16 | ✅ 168 / 114 passed. Expected numbers worked out by hand: reference adult 1,674 / 2,594 / 2,590 kcal; profile with a deficit capped at 500 and protein on the BMI-25 weight; guest sample 1,254 / 1,724 / 1,980 kcal and 83 g protein |
| 4 | `pytest app/tests/unit` with a Python that has no packages installed | ✅ 54 passed (calculators import only the standard library and `app/core/enums.py`) |
| 4 | `npm test`, typecheck, lint, Prettier, build, audit | ✅ 111 passed (fixtures are real engine output); analysis page is its own 8 kB chunk; 0 vulnerabilities |
| 4 | Chromium against the real API: guest targets; analysis page; switch to weight loss (target recalculates to 1,380 kcal without a reload); under 18; pregnancy; medical condition; target below BMI 18.5; vegan notes; phone width | ✅ 9 checks, no console errors, no 5xx; no horizontal overflow at 390 px |
| 4 | Problems found by the browser run | ✅ Fixed: the "≈" in the calorie-target formula is missing from the monospace fonts, so it rendered as a gap. The formula now says "rounded to the nearest 10 =". The weekly rate now shows two decimals, so 0.45 kg is no longer rounded up to 0.5 |
| 4 | Test suite stability | ✅ Fixed a flaky route test: the page title is set in an effect, so the test now waits for it, and the title resets between tests. 6 consecutive full runs passed |
| 5 | `pytest app/tests/unit` (nutrition and recipe maths) | ✅ 13 passed |
| 5 | Data extract: tarballs checked against the npm sha512, then extracted twice | ✅ byte-identical CSV files; a tarball with a different hash is refused |
| 5 | `pytest app/tests/unit` with a Python that has no packages installed | ✅ 84 passed: 26 catalog rules (unit conversion, local names, energy check, exclusions, published values carried through, yields, allergens, unique names and slugs) and 17 nutrition tests |
| 5 | `pytest` (SQLite) / integration tests on PostgreSQL 16.16 | ✅ 251 / 167 passed: 47 food API tests (search, wildcards, filters, details and costs, custom food validation, name conflicts, the own-food limit, recipes, cycles, recomputation, calculator) including data isolation for every route, 5 seed tests and the partial unique index |
| 5 | Migration `107b05e8d1b7` on PostgreSQL: upgrade, `alembic check`, downgrade, upgrade | ✅ no drift; the downgrade renames deleted foods whose names collide before restoring UNIQUE (`owner_id`, `name`) |
| 5 | Seed on PostgreSQL: empty database, then again | ✅ 525 created in about 1.3 s, then 0 created, 0 updated, 525 unchanged |
| 5 | Bug found while testing the seed | ✅ Fixed: a second run reported 465 foods "updated" because values were compared before rounding to each column's scale (for example sodium in mg with 2 decimals against `NUMERIC(7,1)`) |
| 5 | `ruff`, `pyright` | ✅ clean |
| 5 | `npm test`, typecheck, lint, Prettier, build, audit | ✅ 138 passed in 17 files; the calculator (18 kB), custom food (11 kB) and recipe (11 kB) pages are separate chunks; 0 vulnerabilities |
| 5 | Chromium against the real API and PostgreSQL: Hindi-name search; rows add up to the total; grams recalculate; keyboard picking; custom food with the calorie check; recipe preview and save; delete with confirmation; likes and dislikes saved and reloaded; allergy warnings; a second account cannot find or open the first account's recipe; dark theme; phone width | ✅ 14 checks; only the expected `404` for the other account's recipe; no 5xx; no horizontal overflow at 390 px |
| 5 | Problems found by the browser run | ✅ Fixed: (1) typing the calories before the macronutrients left a stale "= 0 kcal" error, because Zod 4 runs object rules even when a field failed and React Hook Form re-validates only the changed field (D55; the profile's target-weight rule had the same flaw); (2) deleting a food refetched a calculation that still named it, giving a `422`; (3) on phones the total came after "Your foods and recipes"; (4) "1/2 cup" servings read "1 1/2 cup"; (5) long computed-dish notes crowded each row and moved into Details |
| 6 | `pytest app/tests/unit` with a Python that has no packages installed | ✅ 196 passed: 20 for the optimiser and template choice (limits and steps respected, targets met when reachable, budget moves grams to the cheaper food, unneeded sides dropped, protein shortfall costs more than excess, deterministic, seeds vary) and 92 template checks |
| 6 | `pytest` (SQLite) / integration tests on PostgreSQL 16.16 | ✅ 386 / 190 passed: 23 diet API tests (targets met with foods the user eats, same seed same plan, vegan with soy, peanut and gluten allergies and a dislike, 3 meals a day, a meal with no possible template, rate limit, drafts replaced and history kept, outdated targets, grams adjusted and totals recalculated, one current plan, 7 validation cases, the saved-plan limit, flagged foods, a deleted custom food, isolation) |
| 6 | Migration `72309427ae18` on PostgreSQL: upgrade, `alembic check`, downgrade, upgrade, `alembic check` | ✅ no drift |
| 6 | Plan quality: the generator's calculators on the catalog data, seven runs over five profiles (vegetarian 1,980 and 3,000 kcal, vegan 2,400 kcal with a peanut allergy, non-vegetarian 2,600 kcal in three meals, eggetarian gluten-free 1,500 kcal) | ✅ calories within 3.5 % of the target; protein at or above the target except the eggetarian plan asking for 100 g on ₹100 (94 g, which the plan reports); costs ₹75 to ₹207, all within budgets of ₹100 to ₹250; 120 to 170 ms per plan |
| 6 | `ruff`, `pyright` | ✅ clean |
| 6 | `npm test`, typecheck, lint, Prettier, build, audit | ✅ 157 passed in 21 files; the planner pages are separate chunks (the plan editor 12 kB); 0 vulnerabilities |
| 6 | Chromium against the real API and PostgreSQL: guest generates a plan; editing grams updates the day total at once; discard; save as current plan; add a food to a meal and reload; regenerate (asks first for an unsaved plan); history and a saved plan's page; dashboard meals; a profile change marks the plan outdated; a vegan plan within ₹120; another account cannot open the plan; phone width | ✅ 11 checks; only the expected `404`s ("no plan yet" for new guests, and the other account's plan); no 5xx; no horizontal overflow at 390 px |
| 6 | Problems found by the browser run | ✅ Fixed: (1) oils and ghee were labelled "raw weight"; notes now say "dry weight" only for grains, pulses and nuts, "raw weight" only for vegetables, fruit, meat, fish and eggs, and "flour for 3 rotis" for roti flour; (2) on phones the day total came after all five meals and now comes first; (3) the dashboard showed a plan the user was only trying out and now shows the saved plan they follow (`GET /diet/current?saved=true`) |
| 7 | `pytest app/tests/unit` with a Python that has no packages installed | ✅ 214 passed: value per ₹, ranking, matched portions on whole steps (three eggs, 40 g of soya chunks for 100 g of paneer), unrealistic swaps left out, cheapest-first options, best saving, swap limits, meal names after swaps (including a second swap and going back), and a zero fibre target |
| 7 | `pytest` (SQLite) / integration tests on PostgreSQL 16.16 | ✅ 423 / 209 passed: 19 budget tests (your price in food details, the calculator, plans and dishes; prices private per user; dishes and own foods refused; validation; protein and energy rankings for a vegan with a soy allergy; your price moving a food up; paneer swapped out on a ₹60 budget with more protein per ₹; meal options and applying the shown option; food alternatives matched on protein, cheapest first; replacing with matched or chosen grams; refusals; isolation) |
| 7 | Tight budgets on the seeded catalog (four profiles, two seeds each, protein target 138 g) | ✅ ₹59 and ₹61 on ₹60 (vegetarian), ₹59 and ₹82 on ₹80 (non-vegetarian), ₹53 and ₹54 on ₹50 (vegan), ₹121 and ₹136 on ₹200; every plan over its budget says by how much; 190 to 530 ms per plan with swaps |
| 7 | `ruff`, `pyright`, `alembic check` | ✅ clean, no drift (no schema change in this phase) |
| 7 | `npm test`, typecheck, lint, Prettier, build, audit | ✅ 165 passed in 23 files; the prices page is its own 6 kB chunk; 0 vulnerabilities |
| 7 | Chromium against the real API and PostgreSQL: best value for protein and energy; replace a food from the comparison table; replace a meal from its options; swaps wait for unsaved edits; set your price for paneer; the calculator uses it; a ₹60 budget; dark theme; phone width | ✅ 9 checks (and the Phase 6 suite again, 11 checks); only the expected "no plan yet" `404`s; no 5xx; no horizontal overflow at 390 px, and every Use button is on screen |
| 7 | Problems found while testing | ✅ Fixed: (1) meal options were sized for the protein the rest of the day still needed, so on a protein-rich day they came out 150 kcal small; they now get at least the meal's own share of each target; (2) after a swap the editor kept showing the old food, because changing only a meal's foods did not change the plan's `updated_at`; the plan is now marked changed and the editor also keys on its contents; (3) tiny oil swaps (under ₹1) cost a full re-optimisation each and added noise to meal names; swaps must now save at least ₹1 or 1 % of the budget, and only main foods are mentioned in names; (4) a zero fibre target (left for one meal) divided by zero in the optimiser; (5) on phones the food comparison table was wider than the dialog, which hid the cost and the Use button behind a sideways scroll; phones now show energy and protein under the food's name |
| 8 | `pytest app/tests/unit` with a Python that has no packages installed | ✅ 225 passed: 11 for the progress maths (completion for loss, gain and keeping the weight, clamped at 0 and 100 %; Monday weeks and calendar months across a new year; averages and the change from the last check-in before a period) |
| 8 | `pytest` (SQLite) / integration tests on PostgreSQL 16.16 | ✅ 478 / 253 passed: 24 diary tests (values per 100 g × grams; the day against the body analysis targets; the profile's meals plus any with entries; allergy and diet notes; local dates up to tomorrow in UTC; a later custom-food edit leaves past entries alone and a grams change uses the new values; a deleted custom food stays; logging one meal or the whole saved plan, and not an unsaved one; summaries and their range checks; the per-day limit; another user's entries hidden and 404) and 20 progress tests (measurements rounded as stored; the newest check-in sets the profile's weight, body fat and targets, older ones do not; editing, moving and deleting the newest; one a day; history filters; validation; goal completion; weekly and monthly summaries with diary intake; isolation; the record limit) |
| 8 | `ruff`, `pyright`, `alembic check` | ✅ clean, no drift (no schema change in this phase) |
| 8 | `npm test`, typecheck, lint, Prettier, build, audit | ✅ 193 passed in 29 files (diary page 7, progress page 5, dashboard cards, dates, amounts and progress helpers); Recharts is one 120 kB (gzip) chunk loaded only by the diary and progress pages, the main bundle is unchanged; 0 vulnerabilities |
| 8 | Chromium against the real API and PostgreSQL: empty dashboard cards; add a food by search; change its grams and meal; save a plan and log its lunch; remove an entry; log the whole plan on yesterday; the week chart and its day buttons; three check-ins and 27.5 % completion; a second check-in on a day refused; comparison; weekly summary with intake; dashboard weight 53.1 kg from the newest check-in; the plan says the profile changed; editing the first check-in (31 %); deleting the newest (profile back to 52.6 kg); phone width in the dark theme | ✅ 17 checks (and the Phase 6 and 7 suites again, 11 and 9 checks); only the expected "no plan yet" `404`s and the same-day `409`; no 5xx; no horizontal overflow at 390 px |
| 8 | Problems found while testing | ✅ Fixed: (1) the 7-day chart ended at the day being shown, so choosing a day in it moved the whole chart; it now stays on the last 7 days while one of them is shown (D85); (2) on phones the chart came before the meals, about 1,500 px of scrolling before the first "Add a food"; the order is now day total, meals, chart; (3) the chart's axis numbers were clipped ("000") and unformatted; (4) the goal card began a sentence with "no change"; (5) diary tests used dates near the real today and failed when the clock passed them; they now use fixed past dates |
| 9 | `pytest app/tests/unit` with a Python that has no packages installed | ✅ 437 passed: 187 for the workout generator (the library is well formed; every slot has an exercise in a gym; recommended splits; days each split allows; every split × 4 equipment sets × 3 levels × 3 goals × 3 session lengths gives 3 to 8 distinct exercises a day, all doable with the equipment and at the level; machines first for beginners and free weights for experienced lifters; rotation; difficulty caps; missing-equipment notes; prescriptions; time estimates; short sessions; conditioning for weight loss) and 25 for the grocery maths |
| 9 | `pytest` (SQLite) / integration tests on PostgreSQL 16.16 | ✅ 721 / 284 passed: 21 workout tests (needs a profile; a bodyweight beginner plan; only the equipment given; a chosen split and days; a split that does not suit the days; validation; profile days of 0; health caps and safety notes; missing equipment; a changed profile; completing, again on the same date, undo; workouts outlive their plan; dates and ranges; isolation; the library and its filters; the seed is idempotent and retires removed exercises) and 10 grocery tests (needs a saved plan; a week of the plan as raw foods in litres, pieces, packs, g and kg with costs and totals; your prices change the list when read; bought, quantities and units; your own items; making the list again keeps them; old weeks are dropped; a named plan and a deleted plan; week validation; isolation) |
| 9 | Migration `3a0f584fd9c0` on PostgreSQL: upgrade, `alembic check`, downgrade, upgrade, `alembic check`; exercise seed twice | ✅ no drift; 96 created, then 96 unchanged |
| 9 | `ruff`, `pyright` | ✅ clean |
| 9 | `npm test`, typecheck, lint, Prettier, build, audit | ✅ 211 passed in 33 files (workout planner 6, exercise library 1, grocery planner 5, helpers); the three pages are 4 to 13 kB chunks; 0 vulnerabilities |
| 9 | Chromium against the real API and PostgreSQL: a first plan for home with dumbbells (no other equipment used); an exercise's steps; mark a day done, reload, undo; replace with Upper/Lower in a full gym after confirming (Push/Pull/Legs not offered for 4 days); the library with filters; grocery asks for a saved plan; a list from the saved plan; mark bought; double a quantity and its cost follows; add your own item; remove an item; make it again keeps your item and the bought mark; next week; phone width in the dark theme for both pages | ✅ 15 checks (and the Phase 6, 7 and 8 suites again, 11, 9 and 17 checks); only the expected "no plan or list yet" `404`s; no 5xx; no horizontal overflow at 390 px |
| 9 | Problems found while testing | ✅ Fixed: (1) a push/pull/legs plan with no equipment had pull days of 2 exercises; two bodyweight pulls (doorway row, reverse snow angel) and a fallback to core, glute, calf and conditioning exercises keep every day at 3 or more; (2) experienced lifters were given knee push-ups and chair squats, and rotation moved dumbbell owners to bodyweight squats; easier versions are now flagged (`is_regression`) and used only when nothing else fits, and rotation stays among weighted exercises; (3) a second triceps slot on push days was reported as "no triceps exercise fits your equipment"; (4) missing-equipment notes appeared for exercises that would not have fitted the time anyway; (5) the bought checkbox waited for the server before ticking; it now ticks at once and the server's list confirms it; (6) on phones each grocery row wrapped onto three lines; the controls now take one line under the name; (7) after editing the migration, the sandbox database had to be brought in line by hand, since it was already at that revision |

## Environment blockers

| Date | Blocker | Impact | Resolution |
|---|---|---|---|
| Phase 1 | Sandbox network mode is "connections access only": PyPI and the npm registry return HTTP 403, and PostgreSQL/Docker are not installed | Dependencies cannot be installed, so the app cannot be started or tested here. Only syntax checks and linting ran. | Switch the Kiro Web sandbox network access to **Common dependencies** (Settings → Environments). PostgreSQL can then be run inside the sandbox from a pip/npm-distributed binary for verification. |
| After the switch | The setting was changed to Common dependencies, but this session's sandbox still reports "connections access only"; the GitHub gateway answers "No user principal found" | Same as above | Code pushed to GitHub ([PR #1](https://github.com/arun993/FitXPlanner/pull/1), branch `phase-1-foundation`). Continue in a new session on that branch |
| Phase 5 | USDA FoodData Central (`fdc.nal.usda.gov`, `api.nal.usda.gov`) is not reachable; the `ifct2017` packages became AGPL-3.0 | No direct FDC download; AGPL would bind the deployed server | ✅ Resolved without either: IFCT 2017 from the last MIT release of `@ifct2017/compositions` (2.0.9) and USDA SR28 from the MIT `fda-nutrient-database` package (D42) |
| Phase 1 verification | Network mode is now Common dependencies, so PyPI and npm work. Docker is still unavailable, `/usr` is read-only, PostgreSQL refuses to run as root, and background processes end when each sandbox command ends | Servers must be started inside the same command that tests them | ✅ Resolved with the recipe below |

### Sandbox recipe: PostgreSQL without Docker

PostgreSQL 16 comes from the npm package `@embedded-postgres/linux-x64` and runs as uid 1000 inside a user namespace. `/root/.cache` persists between commands; `/tmp` does not.

```bash
PGHOME=/root/.cache/fitplanner-pg
npm install --prefix $PGHOME/npm --no-save @embedded-postgres/linux-x64@16.16.0-beta.19
BIN=$PGHOME/npm/node_modules/@embedded-postgres/linux-x64/native/bin
AS_PG="unshare --user --map-user=1000 --map-group=1000"   # postgres refuses uid 0
printf fitplanner > $PGHOME/pwfile
$AS_PG $BIN/initdb -D $PGHOME/data -U fitplanner --pwfile=$PGHOME/pwfile --auth=scram-sha-256
mkdir -p $PGHOME/run
# In every command that needs the database (it stops when the command ends):
rm -f $PGHOME/data/postmaster.pid
$AS_PG $BIN/pg_ctl -D $PGHOME/data -l $PGHOME/pg.log -w \
  -o "-c listen_addresses=127.0.0.1 -k $PGHOME/run" start
```

Then create the `fitplanner` and `fitplanner_test` databases once (`CREATE DATABASE` through psycopg), and in the same command as the checks start `uvicorn app.main:app` and `npx vite` with `nohup … &`. Headless Chromium for page checks is at `/inner_container/opt/playwright/chromium_headless_shell-1232/`, and `playwright-core` is under the global `@playwright/mcp` package.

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
| D12 | httpx (now httpx2, see D16) for the AI client instead of the OpenAI SDK | Small, transparent, works with any OpenAI-compatible server, easy to mock in tests |
| D13 | Models are portable to SQLite | Fast unit tests without a database server; PostgreSQL remains the target for the app and migrations |
| D14 | Enums live in `app/core/enums.py` | Models, schemas and calculators share them; calculators must not import the ORM |
| D15 | Tests split into `unit/` (standard library only) and `integration/` (full stack) | Calculation rules stay testable anywhere, even without installed packages |
| D16 | `httpx2` replaces `httpx` | Starlette 1.11 (under FastAPI 0.168) deprecates `httpx` in its TestClient in favour of `httpx2`, the Pydantic-maintained continuation of httpx with the same API. The Phase 10 AI client uses it too, so the backend has one HTTP client |
| D17 | Zod 4 and Recharts 3 instead of Zod 3 and Recharts 2; `react-is` pinned to the React version | Zod 3 has a high-severity advisory (GHSA-mrhx-c7xc-m3w5) fixed only in 4.6.6. Neither library was used in code yet, so upgrading cost nothing. Recharts requires `react-is` to match React |
| D18 | Exact backend pins and a committed npm lockfile. SQLAlchemy stays on 2.0.x; Vite 6, ESLint 9, TypeScript 5.8, React Router 7 and lucide-react 0.x stay on their current majors | Reproducible installs. SQLAlchemy 2.1, Vite 8, ESLint 10, TypeScript 7 and React Router 8 now exist, but moving majors mid-build adds churn (typescript-eslint does not support TypeScript 7 yet). Revisit in Phase 11 |
| D19 | Integration tests can target PostgreSQL through `TEST_DATABASE_URL` (database name must end in `_test`) | SQLite stays the zero-setup default; the PostgreSQL run proves the constraint and cascade behaviour the schema documents |
| D20 | The frontend defines the auth API contract in Phase 2 (table under Phase 3), and `GET /auth/me` returns `has_profile` | The guards and sign-in pages are real code, not placeholders; the onboarding gate needs a single request |
| D21 | The access token lives in `localStorage` behind a small store (`lib/session.ts`) read with `useSyncExternalStore` | A reload keeps the user signed in and other tabs follow sign-out. The XSS exposure of `localStorage` is limited by React escaping, the Phase 11 CSP, short token lifetimes and `token_version` revocation |
| D22 | Modal and mobile drawer use the native `<dialog>` with `showModal()` | The browser provides focus trapping, Escape, an inert background and focus return. Toasts render outside the dialog, so errors inside an open modal use an inline `Alert` |
| D23 | Sections built in later phases show their planned features and phase, from `config/sections.ts`; the dashboard tiles show "—" | No invented numbers (brief §17). One file drives the sidebar, the section pages and the dashboard directory |
| D24 | Pages are lazy route modules; layouts and guards stay in the main bundle | Each page downloads on first visit, and the form libraries load with the sign-in pages, without a loading flash for the shell |
| D25 | Contrast rules: brand-700 for green text and primary buttons in light mode, brand-500 buttons with brand-950 text in dark mode, white on red-600 for danger | brand-600 with white text is 3.8:1, below WCAG AA (4.5:1) |
| D26 | Self-hosted Inter (`@fontsource-variable/inter`) | No third-party font CDN, so no extra privacy exposure or CSP entry |
| D27 | Frontend tests use Vitest 5, Testing Library and jsdom 31, which need Node 22.22+ or 24.15+ (`engines`). Node 20 reached end of life in April 2026 | jsdom has no `showModal()`, so `src/test/setup.ts` emulates it |
| D28 | A development-only component gallery at `/dev/components` | Visual checks of every component in both themes without Storybook. `import.meta.env.DEV` keeps it out of production builds |
| D29 | **Guest accounts** (user request): each guest is a real, private `users` row with `is_guest = true` and no email or password, enforced by the `guest_credentials` CHECK. It starts with an editable sample profile (`app/data/sample_profile.py`: a 21-year-old vegetarian student gaining weight on ₹150 a day) | A shared demo login would let visitors see each other's data. A sample profile lets a visitor see a working dashboard without typing anything; the user did not pick between this and onboarding, so the recommended option was used |
| D30 | A guest's token lasts as long as the account (`GUEST_ACCOUNT_DAYS`, default 30) | With no password, an expired token would lock the guest out of their own data. Upgrading revokes the guest token |
| D31 | Expired guests are deleted whenever a new guest is created, and by `python -m app.database.cleanup_guests` for cron; leaving a guest account (`DELETE /auth/guest`, after a confirmation) deletes it at once | No background scheduler to run. A guest cannot sign back in, so leaving would otherwise strand the data until expiry |
| D32 | Profile forms validate on change with a 600 ms error delay, not on blur | A blur-time error moved the layout between mousedown and mouseup and swallowed clicks on radio cards and buttons (found in Chromium) |
| D33 | Rate limits are in-process sliding windows (`app/core/rate_limit.py`) | Enough for the single API process in Docker Compose. Several workers would need a shared store such as Redis |
| D34 | A wrong current password is `422` on `body.current_password`, not `401` | A `401` means "your session has ended" to the client and would sign the user out |
| D35 | `JWT_SECRET_KEY` must be at least 32, 48 or 64 bytes for HS256, HS384 or HS512 | RFC 7518 §3.2: an HMAC key at least as long as the hash output |
| D36 | Food likes and dislikes in `PUT /profile` accept system foods and the user's own custom foods; anything else is reported as an unknown food id | The rule that another user's record looks like it does not exist. The picker UI waits for Phase 5, when there are foods to pick |
| D37 | The body analysis is computed on each request and never stored; the dashboard and the analysis page share one cached query, invalidated when the profile is saved | Targets always match the current profile, with no stale copy to keep in sync. Diet plans will snapshot the targets they were built for (Phase 6) |
| D38 | The analysis page lives at `/dashboard/body-analysis`, not in the sidebar | The brief fixes ten sidebar sections. Nesting under `/dashboard` keeps the Dashboard item highlighted |
| D39 | Dietary advisories (vegan B12, calcium without dairy, allergy labels) are part of the engine | Brief §5 asks for warnings for special dietary needs. They are notes only and do not change any number (a unit test checks this) |
| D40 | "Important" advisories (under 18, pregnancy, medical condition, no deficit at an underweight BMI) also appear on the dashboard; the rest stay on the analysis page | Safety notes must be seen where the numbers are first shown, without cluttering the dashboard with caveats |
| D41 | Formulas use words and widely available symbols (no "≈"); the weekly rate shows two decimals | The "≈" is missing from common monospace fonts; one decimal overstated a 0.45 kg weekly loss as 0.5 kg |
| D42 | **Food data** (the user did not pick a source, so the recommended option was used): IFCT 2017 from `@ifct2017/compositions@2.0.9` and USDA SR28 from `fda-nutrient-database@1.0.2`, both MIT; USDA data is public domain | FoodData Central is unreachable here. The `ifct2017` packages moved to AGPL-3.0 on 18 April 2025, which would oblige publishing the source of any deployed server; 2.0.9 is the last MIT release with the same IFCT values. SR28 holds the values FoodData Central now lists as "SR Legacy". USDA fills IFCT gaps (curd, toned milk, oats, whey, soya chunks, tofu, breads) |
| D43 | The extracts are committed as CSV, and the extract script checks each tarball against the npm sha512 | Seeding needs no network in development or Docker, and anyone can reproduce the files exactly |
| D44 | IFCT rows are left out when the published energy and the row's own macronutrients disagree by over 25 % and 100 kJ (9 rows), and for toddy, areca nut and numbered cultivars; oils, listed with no energy, get 37 kJ per gram of fat with a note | One of two conflicting published values must be wrong, so neither is shown. Alcohol and a carcinogen are not planning foods. Cultivar rows would bury the "all varieties" rows in search |
| D45 | Cooked dishes conserve dry matter: raw moisture from the raw record, cooked moisture from the USDA record of the same food boiled | IFCT 2017 lists raw foods only, and its retention-factor package is not on npm. Water is what cooking changes; the dish's nutrients are the raw food's spread over the cooked weight |
| D46 | Allergens follow the food's identity; oils keep their seed's allergen; a food is tagged when in doubt | Cold-pressed oils, common in India, keep seed proteins. A false warning is safer than a missed one |
| D47 | Prices are 100 hand-set estimates labelled "FitPlanner estimate of typical Indian retail prices (December 2026)" and always shown as estimates with their basis; dishes are priced from their ingredients | Brief §7: no invented market prices. Per-user price overrides arrive in Phase 7 |
| D48 | A user's active foods have unique names in any letter case (partial unique index); deleting is a soft delete that frees the name | History keeps pointing at deleted foods, and the user can reuse the name. System foods may share a user's food name |
| D49 | The seed runs on every container start and matches by slug; foods leaving the catalog are deactivated; users' recipes using a changed food are recomputed | Upgrading the catalog is one restart, and diaries, plans and recipes never lose a referenced row |
| D50 | Recipes are food items whose per-100 g values are computed and stored, and recomputed when an ingredient changes. A recipe may use another recipe but never itself through one; an ingredient in use cannot be deleted (`409`); the cooked weight is at most 10 times the ingredients and cannot make a dish denser than 900 kcal per 100 g | Search, the calculator and later the planner read one row per food. The limits catch typing mistakes that would otherwise break the database CHECKs |
| D51 | Custom food calories must agree with 4/4/9/2 kcal per gram of protein, carbohydrate, fat and fibre within 20 % or 25 kcal, checked in the form and by the API | Catches typed or copied label values that cannot be right, while allowing label rounding and fibre counted inside carbohydrate |
| D52 | Calculator totals add an optional nutrient over the foods that list it and mark it "at least"; the cost total adds the priced foods and names the others | A missing value is unknown, not zero. Stored recipe values stay empty instead, because a partial sum there would look exact |
| D53 | Search matches every word against the name and the aliases with escaped `ILIKE`, ordered exact, starts-with, own foods, everyday foods, then name | Simple, works on SQLite and PostgreSQL, and fast for 525 rows. A trigram index can follow if the catalog grows |
| D54 | The calculator's list is kept in `sessionStorage` per user | Leaving to add a custom food or recipe and coming back keeps the list, and the new food is added to it |
| D55 | Cross-field form rules skip when one of their inputs already failed (`crossFieldCheck`), and fields whose errors depend on other boxes are re-validated when those change (`useRecheck`) | Found in Chromium: Zod 4 runs object rules after field errors (an empty box reads as 0), and React Hook Form only re-validates the field being edited |
| D56 | The calculator warns when a food contains one of the user's allergens or falls outside their diet; search results mark allergens | Brief §5: warnings for special dietary needs, shown where the food is chosen |
| D57 | At most 200 active custom foods and recipes per account | Guest accounts are free to create; the cap keeps one script from filling the database |
| D58 | **Plans are built from Indian meal templates** (`app/data/meals/templates.py`): each lists catalog foods with portion limits for that meal, never nutrient values. The first allowed food is used (paneer, then tofu), vegetables and fruit vary with the plan's seed, and optional sides (curd with lunch) are used only when needed | Plans look like meals people in India eat, every number stays traceable to IFCT 2017 or USDA SR28, and a vegan or allergic user still gets complete meals |
| D59 | Portion limits live on template items; the `food_items.portion_*` columns stay unused | The same food needs different limits in different meals: 100 g of curd on the side, 300 g in curd rice |
| D60 | The optimiser minimises weighted squared relative deviations: day calories 10, each meal's calories 1, protein 6 below and 1 above, fat 1, carbohydrate 0.5, fibre 0.3 below only, cost 8 above the budget only, and 0.05 for distance from the usual portion. Projected gradient descent with a fixed safe step, then rounding to each food's step and a one-step local search | Convex, deterministic and fast (about 150 ms). The weights put the day's calories first, then protein, then the budget, as the brief asks; meal shares are guides. Standard library only, so it is unit-tested without packages |
| D61 | Templates are chosen per meal by a score (protein for the meal's share, cost over the meal's share of the budget, calories the template cannot reach, liked foods, a main food already used that day) through seeded weighted sampling. The seed is stored | "Generate a new plan" gives a different sensible day; the same seed and profile reproduce a plan exactly, which the tests use |
| D62 | Roti flours (atta, jowar, bajra) get a "roti" serving of 30 g of flour, with a note that it is a FitPlanner portion | SR28 has no chapati record, so a cooked roti's moisture is not available from the imported tables. The flour's nutrients are the roti's (cooking drives off the dough's water), so no value is invented |
| D63 | A generated plan is a draft that replaces the previous draft; saving makes it the current plan (one per user); at most 50 saved plans; 30 generations per 10 minutes per user | Trying plans does not clutter the history; the dashboard and the grocery planner (Phase 9) need one plan to follow; generation costs CPU |
| D64 | Plans store foods, grams and a snapshot of the targets; nutrients, costs and warnings are computed when the plan is read, and `targets_outdated` reports a changed profile | Costs follow price changes (and Phase 7 overrides); the plan still says what it was made for. The diary will snapshot nutrients instead (D7), because it records what was eaten |
| D65 | Users may edit a plan freely, including foods outside their diet or allergies; such foods are kept and flagged on the item | It is their plan, and a warning is more useful than a refusal. Generation itself never picks such foods |
| D66 | The plan page edits on the page with live totals (per 100 g × grams, the API's formula) and saves with one `PUT`; warnings refresh from the server after saving | Instant feedback without a request per keystroke; one source for the warning rules |
| D67 | `GET /diet/current` returns the unsaved plan first, else the current saved plan; with `?saved=true` only the saved plan the user follows; `404` when there is none | The planner shows the plan being worked on; the dashboard shows the plan being followed |
| D68 | Plan warnings: calories more than 5 % off, protein more than 5 % short, cost more than 2 % over the budget, fibre more than 20 % short (information only) | Small misses from rounding to practical portions are normal; larger ones are reported with numbers and diet-aware suggestions |
| D69 | Every cost goes through one per-request `PriceBook` (`app/services/price_service.py`): your price for a system food, else FitPlanner's estimate; a dish is the sum of its ingredients; your own foods keep the price on the food | One rule for the calculator, recipes, plans and rankings, so a price you set changes them all at once. A price on a dish would contradict its ingredients' prices |
| D70 | Swaps happen within swap groups named on template items (curry proteins, dals, roti flours, cooked rice, milks, oils, breads, nuts, vegetables, fruit), not across a whole meal role. Generation never swaps an item without a group; "replace this food" falls back to everyday foods of the same role | A role-wide swap could turn an omelette's eggs into dal. Groups keep the dish recognisable while still allowing the brief's example, paneer to soya chunks |
| D71 | Substitutes keep the protein (protein foods, dairy), the energy (staples, fats, others) or the weight (vegetables, fruit), rounded to the food's step. A swap is left out above 3 times the weight or 600 g, or when matching protein changes energy by more than half (at least 60 kcal); a budget swap may not lose more than 10 % of the protein | Like-for-like by what the food is in the meal for; the limits drop swaps nobody would make (550 g of curd for 100 g of paneer) |
| D72 | When a new plan is over budget, up to 6 swaps are made, each the biggest saving available, of at least ₹1 or 1 % of the budget, and kept only if the re-sized day costs less. Meal names follow the swap, with a note when the food is not named ("Moong dal khichdi (sunflower oil instead of ghee)"), for main foods only | Each swap re-sizes the whole day (about 0.2 s), so trivial swaps are not worth it; the user should see what changed |
| D73 | Meal options are the slot's other templates, sized for the meal's calories and what the rest of the day leaves of protein, carbohydrate, fat and budget (at least the meal's own share), ranked by the optimiser's objective, top 4. They are deterministic for a plan and meal, so the option applied is the one shown | A like-for-like comparison of whole meals; without the floor, a protein-rich day made every option too small |
| D74 | The value ranking lists foods to buy: everyday system foods and your own, no cooked dishes. Protein per ₹ covers protein foods and dairy; energy per ₹ covers staples, protein foods, dairy and fruit | Oils and sugar are the cheapest calories but are not what "affordable food" means in the brief; cereals have protein too but are the staple, not the protein source |
| D75 | Replacing a food or a meal works on the saved plan, so it waits until edits on the page are saved or discarded | The server sizes portions from the stored plan; mixing unsaved local edits with a server-side swap would lose one or the other |
| D76 | A plan's `updated_at` is set whenever its meals change, and the plan editor restarts when the plan's foods, name or status change | Changing only child rows left `updated_at` unchanged, so the editor kept showing the food that had been replaced |
| D77 | The newest check-in is the current weight: saving, changing or deleting it updates the profile's weight (and body fat when given), so the targets follow and saved plans say the profile changed. Older check-ins never change the profile; deleting the only one leaves it as it was | The dashboard and targets stay true to the latest weight without a second edit in My Profile. Rejected: a separate progress weight (the dashboard and targets would drift from it) and asking every time (an extra step for the common case) |
| D78 | Changing an entry's grams works its nutrients out again from the food's values per 100 g, also for a deleted custom food (its row stays) | Exactly "per 100 g × grams", and a corrected label applies when the user re-states the amount. Rejected: scaling the stored snapshot, whose rounding error grows with the ratio |
| D79 | Goal completion runs from the first check-in to the profile's target weight, clamped to 0–100 %. A target within 0.5 kg of the start means keeping the weight: no percentage, on target within 1 kg | Onboarding does not keep the starting weight as history, so the first check-in is the start; users can backdate one |
| D80 | Diary and check-in dates are the user's local dates. The API accepts 1 January 2000 to tomorrow in UTC (time zones run up to 14 hours ahead); the pages stop at the local today. Past days are compared with the current targets | Shared as `LocalDate` in `app/schemas/common.py`. Targets are not snapshotted per day, which keeps the diary simple; the page says "against your current targets" |
| D81 | A diary day shows the profile's meals plus any other meal with entries. Entries note allergens and foods outside the diet type, but logging them is allowed | The diary records what was eaten; dislikes are not flagged because the user chose to eat the food |
| D82 | "Log your saved plan" copies the foods and grams of the plan the user follows (never an unsaved one), one meal or the whole day, with fresh snapshots; nothing stops logging a meal twice | One click for the usual day, then edits for what was different. Duplicates are visible and easy to remove |
| D83 | Weekly summaries use Monday weeks (ISO 8601), the last 8 weeks and 6 months, the current one ending today. Weight is the period's average; its change is the period's last check-in minus the last one before it; intake is averaged over days with entries | Works for daily and weekly check-ins alike, and empty diary days do not pull the average down |
| D84 | Limits: 100 diary entries a day, 20,000 per user, 5,000 check-ins, summaries of at most 92 days | Far beyond real use, while a free guest account cannot fill the database |
| D85 | Charts use Recharts in one lazy chunk shared by the diary and progress pages, never on the dashboard. Each chart's numbers are also on the page as text (a caption, day buttons, the history list). The 7-day chart shows the last 7 days while the diary shows one of them, else the 7 days up to the shown day | Screen-reader users get the same information, and the main bundle stays the same size |
| D86 | A new workout plan replaces the old one, after the page asks; completed workouts keep the day's title and lose their link to the plan (SET NULL) | One plan to follow, as with the diet plan the user follows, and history survives. Rejected: keeping old plans, with no page to use them |
| D87 | Goal and experience come from the profile; days per week (1 to 6), session length (15 to 180 minutes), equipment and split come with the request and are stored on the plan. Days default to the profile's workout days (0 means 3) | Equipment and time change more often than the profile, and the brief's onboarding does not ask for them. Seven training days are not offered, so every plan has a rest day |
| D88 | Each training day is an ordered list of movement slots filled from the library: compound lifts for main slots; easier versions (`is_regression`) for experienced lifters only when nothing else fits; equipment preference by level (machines and dumbbells first for beginners, free weights for experienced lifters); a slot that comes back takes the next exercise in its list, staying among weighted exercises when the user has weights. Slots are added while the session fits, 3 to 8 exercises a day | Recognisable programmes that use what the user owns. Rejected: random picks, which could give three chest presses and no legs |
| D89 | Recommended splits: beginner full body (up to 3 days) or upper/lower (4+) for beginners; full body (1–3), upper/lower (4) or push/pull/legs (5–6) for others. Allowed days: push/pull/legs 3, 5 or 6 (5 adds an upper and a lower day), upper/lower 2–6, full body and beginner 1–4 | Each muscle is trained at least twice a week where the days allow it. Push/Pull/Legs on 4 days would train one of them twice and another once |
| D90 | Sets, reps and rest by goal and experience, simplified from ACSM 2009: hypertrophy 4 × 6–10 (compound, 2 min rest) and 3 × 10–15 (isolation, 60 s); weight loss 10–15 reps with 45–60 s; general fitness 3 × 8–12 with 90 s; beginners usually a set less; holds 20–60 s by level; conditioning 30–40 s rounds | Published, conservative ranges for healthy adults. The plan never claims to be medical or rehabilitation advice |
| D91 | A medical condition or pregnancy keeps exercises to beginner level; under-18s with advanced experience get no advanced lifts. Safety notes are worked out from the current profile when the plan is read; the general note (not medical advice, warm up, stop if it hurts) is always shown | Caution where the profile asks for it, without refusing to make a plan |
| D92 | The exercise library is FitPlanner's own: 96 exercises with general technique cues in `app/data/exercises.py`, seeded by slug like the food catalog. What an exercise needs is the `exercise_equipment` table, not a single column, since a dumbbell bench press needs dumbbells and a bench | Exercises are not nutrition data, so no published table is required; the instructions are plain, cautious steps. A normalised table because the generator and the library filter on it |
| D93 | A plan day can be marked done once per local date (409 for a second time); undo deletes it; the page shows this week (Monday to today) | Matches the unique index in the schema; local dates as in D80 |
| D94 | A grocery list is 7 days of a plan: the plan the user follows, or one they name. Dishes become their raw ingredients through their recipes, scaled by the cooked weight, also for dishes inside dishes (up to 10 levels) | People buy rice, not cooked rice. The plan's grams are a day's, so the week is 7 times them |
| D95 | Buying units come from the food's price label (litre, egg, loaf), else weight; quantities are rounded up (whole eggs and loaves, half litres, 10 g / 50 g / 0.1 kg steps). Costs of foods are worked out when the list is read, through the price book, on the rounded quantity; items the user adds keep the cost they gave; the budget is the daily budget × 7 when the list is made | What is bought is what is paid for. Reading costs live keeps "your prices everywhere" (D69) true |
| D96 | One list per week (its first day, usually a Monday, up to 35 days ahead). Making it again replaces it but keeps the items the user added and the foods marked as bought; the 12 latest weeks are kept; 300 items per list | A plan change can be picked up mid-week without losing the shopping already done |
| D97 | The brief's `PUT /grocery/{id}` is `PUT /grocery/items/{id}`: the id is an item's, and the path says so. It replaces the item's quantity, unit and bought mark, and for the user's own items the name, category and cost; renaming or pricing a food from the plan is a 422, as is a unit that does not suit the food. Item changes return the whole list, since the totals change | Clear paths, and one request per change on the page |
| D98 | The grocery page ticks a bought box at once and lets the server's list confirm it (or put it back); quantities are saved when the field is left or Enter is pressed | A checklist used in a shop must respond immediately |
