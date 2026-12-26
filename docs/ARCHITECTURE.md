# FitPlanner Architecture

**Smart Fitness. Smarter Nutrition. Affordable Living.**

## 1. Requirements summary

FitPlanner turns a user's body parameters, goal, diet type, allergies and daily food budget (₹) into:

1. Body analysis: BMI, BMR, TDEE, calorie target and macro targets, with explanations and safety warnings.
2. A daily Indian diet plan (up to 5 meals) with grams, calories, macros and estimated cost per item, built to fit the budget.
3. Food tools: a nutrition calculator, custom foods, recipes and a dated food diary.
4. Training and tracking: workout plans, an exercise library, progress records with charts, and a weekly grocery list.
5. An AI assistant that answers fitness and nutrition questions using the user's own data and the food database.

Target users are students, gym beginners and budget-conscious people in India, so the defaults are Indian foods, INR and vegetarian-friendly protein sources.

## 2. System overview

```mermaid
flowchart LR
    subgraph Browser
        SPA["React SPA<br/>TypeScript, Tailwind, React Router,<br/>TanStack Query, Recharts"]
    end
    subgraph Server
        NGINX["nginx<br/>static files + /api proxy"]
        API["FastAPI app<br/>/api/v1/*"]
        DB[("PostgreSQL 16")]
    end
    LLM["OpenAI-compatible API<br/>(OpenAI, Groq, OpenRouter, Ollama…)"]

    SPA -- "HTTPS, JSON, Bearer JWT" --> NGINX
    NGINX --> API
    API -- "SQLAlchemy 2.0 / psycopg 3" --> DB
    API -- "httpx2, server-side key only" --> LLM
```

In development, Vite serves the SPA on port 5173 and proxies `/api` to Uvicorn on port 8000, so the browser always talks to one origin.

## 3. Backend layering

```
backend/app/
├── main.py            App factory: middleware, exception handlers, router mounting
├── api/               HTTP layer only: parse input, call a service, shape the response
│   ├── deps.py        Shared dependencies (DB session, current user)
│   └── v1/            One router module per feature
├── schemas/           Pydantic request/response models (validation at the trust boundary)
├── services/          Business logic and transactions; enforce ownership on every query
├── calculators/       Pure functions with no DB or framework imports (body metrics,
│                      nutrition maths, portion optimiser); unit-tested in isolation
├── models/            SQLAlchemy ORM models (the schema)
├── database/          Engine/session factory, declarative base, seed scripts
├── core/              Settings, security (hashing, JWT), error types, logging, rate limits
├── data/              Versioned seed data: foods/ holds the IFCT 2017 and USDA SR28
│                      extracts, the catalog rules and SOURCES.md; later meal templates,
│                      exercises
└── tests/
```

Rules that keep the layers honest:

- Routers never contain SQL or business rules. They call one service function and translate domain errors (`NotFoundError`, `ConflictError`, …) into HTTP responses through central exception handlers.
- Services receive the authenticated `user_id` and always filter by it. A record owned by someone else returns **404**, so the API does not reveal that it exists.
- Calculators take plain numbers or dataclasses and return dataclasses. They are deterministic and easy to unit-test.
- The LLM never produces nutrient numbers. All nutrition comes from database composition data multiplied by quantities.

### Request flow (example: log a diary entry)

```mermaid
sequenceDiagram
    participant UI as React (DiaryPage)
    participant R as api/v1/diary.py
    participant S as services/diary_service.py
    participant C as calculators/nutrition.py
    participant DB as PostgreSQL
    UI->>R: POST /api/v1/diary {food_item_id, quantity_g, meal_type, entry_date}
    R->>R: Pydantic validation, JWT → current user
    R->>S: add_entry(db, user, payload)
    S->>DB: load food (system food or owned by user)
    S->>C: amount_for(per_100g, quantity_g) for each nutrient
    C-->>S: kcal, protein, carbs, fat, fibre
    S->>DB: INSERT food_diary (with nutrient snapshot), COMMIT
    S-->>R: entry
    R-->>UI: 201 Created {entry}
    UI->>UI: TanStack Query invalidates "diary" and "dashboard" caches
```

### Error format

Every error response uses one envelope so the frontend handles errors in one place:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed",
    "details": [{ "field": "body.age", "message": "Input should be greater than or equal to 13" }]
  }
}
```

## 4. Frontend architecture

```
frontend/src/
├── main.tsx, App.tsx   Providers (Theme → Query → Toast → Auth) and the router
├── routes.tsx          Route tree with guards; pages load lazily
├── config/sections.ts  The ten sidebar sections: path, label, icon, summary, planned phase
├── layouts/            AppLayout (sidebar, drawer, top bar), AuthLayout (sign-in pages)
├── pages/              One folder per section; PlannedSectionPage stands in until a phase builds it
├── components/
│   ├── ui/             Design-system primitives (Button, Card, Input, Select, Modal, Tabs, …)
│   ├── layout/         Sidebar and its content, top bar, logo
│   ├── routing/        RequireAuth, RequireProfile, GuestOnly, full-page loading and error screens
│   ├── theme/          ThemeToggle (light/dark) and ThemeSelector (light/dark/system)
│   ├── charts/         Recharts wrappers (Phase 8)
│   └── <feature>/      Feature components (MealCard, FoodSearch, …)
├── context/            Theme, Toast and Auth providers and their contexts
├── hooks/              useAuth, useTheme, useToast, useDocumentTitle; TanStack Query hooks per feature
├── lib/                session (token store), redirect (safe ?next=), validation (Zod), form errors, formatting
├── services/           Typed API client and one module per backend feature
├── types/              Shared TypeScript types mirroring API schemas
└── test/               Vitest setup, render helpers and a fetch mock
```

- **Server state:** TanStack Query handles caching, loading/error states and cache invalidation after mutations.
- **Forms:** React Hook Form with Zod 4 schemas, mirroring backend validation for instant feedback. API validation errors (`details[].field`) are shown on the matching field. The backend still validates everything.
- **Routing:** guards are layout routes. `GuestOnly` wraps `/login` and `/register`; `RequireAuth` sends anonymous visitors to `/login?next=…`; `RequireProfile` is the onboarding gate and sends users without a profile to `/onboarding`. `?next=` only accepts same-origin paths, so it cannot be used as an open redirect. `/status` is public.
- **Session:** the access token is kept in `localStorage` and read through `lib/session.ts`. The API client attaches it to every request. A `401` on a request that carried it ends the session, clears cached data and shows a notice; other tabs follow through the `storage` event. A new token is checked with `GET /auth/me` before the session starts, so a failed sign-in leaves the form as it was.
- **Theming:** Tailwind v4 CSS variables with a class-based dark mode. The preference (light, dark or system) is stored in `localStorage`, and `public/theme-init.js` applies it before the first paint.
- **Accessibility:** a skip link, one `<h1>` per page that receives focus after navigation, page titles, native `<dialog>` for modals and the mobile drawer, `aria-current` on the active section, labelled form controls with described errors, and WCAG AA colour contrast (rules in `src/index.css`).
- **Tests:** Vitest with Testing Library and jsdom. Route tests render the real route tree in a memory router, with either a fake auth state or the real `AuthProvider` against a mocked `fetch`.

## 5. Security model

| Concern | Approach |
|---|---|
| Passwords | Argon2id via `pwdlib`; never logged or returned |
| Tokens | Short-lived JWT (HS256) with `sub`, `exp`, `iat` and a `ver` claim. Changing the password or choosing "log out everywhere" increments `users.token_version`, which invalidates old tokens. The browser keeps the token in `localStorage` (decision D21) and sends it as a Bearer header |
| Authorisation | Every user-owned query filters by `user_id`; foreign records return 404. Isolation is covered by tests |
| Input validation | Pydantic schemas with ranges and lengths, plus DB CHECK constraints as a second line |
| SQL injection | SQLAlchemy parameterised queries only; no string-built SQL |
| Secrets | Environment variables only (`JWT_SECRET_KEY`, `AI_API_KEY`, DB password); `.env` is git-ignored; the app refuses to start without a strong JWT secret |
| CORS | Explicit allow-list from `CORS_ORIGINS`; production is same-origin behind nginx |
| AI abuse and cost | Per-user hourly and daily limits, message length cap, output token cap, request timeout |
| Brute force | Sign-in rate-limited per address (20 per 15 min) and failed attempts per email (5 per 15 min); account and guest creation limited per address; `429` with `Retry-After`. An unknown email and a wrong password give the same message and take the same time (a dummy hash is checked) |
| Guest accounts | A private account per guest, with no email or password; its token lasts as long as the account (30 days by default), after which the account and its data are deleted. Upgrading to a registered account revokes the guest token. Guests cannot change a password or sign out everywhere |
| XSS | React escaping, no raw HTML rendering of AI output, CSP header in nginx |
| Data minimisation | Age instead of date of birth; health flags are two booleans, not free-text conditions |

## 6. Core algorithms

### 6.1 Body analysis (Phase 4)

`app/calculators/body.py` holds the rules; `GET /calculator/body-analysis` runs them on the saved profile and `POST` on any values. Nothing is stored: the result is recomputed on each request, so it always matches the current profile. Each figure comes back with the formula filled in with the user's values, a plain-language explanation, the applicable advisories and the sources.

| Metric | Method |
|---|---|
| BMI | kg / m². Shows WHO categories plus the lower Asian-Indian action points (23 and 25). Not classified for under-18s. Labelled as a screening number, not a health assessment |
| BMR | Mifflin-St Jeor (1990): men `10W + 6.25H − 5A + 5`, women `10W + 6.25H − 5A − 161`; for "other", the midpoint constant −78 with a note. If body fat % is known, Katch-McArdle (`370 + 21.6 × lean mass`) is shown as a second estimate |
| TDEE | BMR × activity factor (1.2, 1.375, 1.55, 1.725, 1.9) |
| Calorie target | Loss: deficit of 20% of TDEE capped at 500 kcal/day, never below a 1,200/1,500 kcal floor. Gain: surplus of 15% capped at 500 kcal. Muscle building: about +10% capped at 300 kcal. Maintenance and general fitness: TDEE. The expected weekly change is shown (7,700 kcal ≈ 1 kg) |
| Protein | g/kg by goal: loss 1.8, muscle 1.8, gain 1.6, general fitness 1.2 to 1.4, maintenance 1.2. If BMI is over 25, a reference weight at BMI 25 is used so targets stay realistic. Never below the ICMR-NIN RDA of 0.83 g/kg |
| Fat / carbs | Fat 25% of energy; carbs take the remainder. A warning appears if carbs fall below 130 g |
| Safety | Under 18, pregnant/breastfeeding, or a declared medical condition: the target stays at maintenance and a "consult a doctor or registered dietitian" warning is shown, on the dashboard as well. A target weight below BMI 18.5 is flagged. Vegan diets get a vitamin B12 and calcium note, a milk allergy a calcium note, and any allergy a reminder to check labels |

### 6.2 Food data and the calorie calculator (Phase 5)

```mermaid
flowchart LR
    NPM["npm tarballs<br/>@ifct2017/compositions@2.0.9 (MIT)<br/>fda-nutrient-database@1.0.2 (MIT, USDA SR28)"] -->|"scripts/extract_food_tables.py<br/>sha512 checked"| CSV["app/data/foods/<br/>ifct2017.csv, usda_sr28.csv, prices.csv"]
    CSV -->|"build.py + catalog.py<br/>unit conversion, exclusions,<br/>energy check, cooked yields"| REC["525 food records"]
    REC -->|"seed_foods (idempotent,<br/>runs on container start)"| DB[(food_items)]
    DB --> API["GET /foods, POST /calculator/food"]
```

- **Import.** The extract step runs only when the source data changes; the app and Docker read the committed CSV files and need no network. `build.py` is pure Python (standard library, enums and the nutrition calculator), so every conversion rule is unit-tested. It converts IFCT kJ to kcal and grams of sodium, calcium and iron to mg, takes Hindi and English names as search aliases, and leaves out rows whose published energy disagrees with their own macronutrients. Each food keeps its table and row in `source` and `source_ref`.
- **Cooked dishes.** Cooked rice, dals and pulses are recipes of one raw food. Their cooked weight conserves dry matter: raw moisture from the raw record, cooked moisture from the USDA record of the same food boiled. 100 g of raw rice cooks to 285.4 g, giving 124.9 kcal per 100 g.
- **Search.** Every word of the query must appear in the name or the aliases (escaped `ILIKE`, so `%` and `_` are literal). Results order exact names first, then names starting with the query, then the user's own foods, then everyday foods.
- **Calculator.** `POST /calculator/food` takes up to 20 foods with grams or servings and returns each food's nutrients (per 100 g × grams ÷ 100), totals, and an estimated cost with its basis. Optional nutrients that some foods do not list are flagged rather than counted as zero.
- **Endpoints**: `GET /foods` (`q`, `category`, `diet`, `kind`, `mine`, `limit`, `offset`), `GET /foods/categories`, `GET /foods/{id}`, `POST /foods/custom`, `PUT` and `DELETE /foods/custom/{id}`, `POST /foods/recipes`, `PUT` and `DELETE /foods/recipes/{id}`, `POST /calculator/food`. Another user's food is a 404 everywhere, and an unknown food id inside a body is a 422 on that field.
- **Custom foods and recipes** are food items owned by the user (at most 200 active per account; deleting is a soft delete that frees the name). Custom food calories must agree with 4/4/9/2 kcal per gram of protein, carbohydrate, fat and fibre (within 20 % or 25 kcal). Recipe values are computed from the ingredients and the cooked weight, recomputed when an ingredient changes, and a recipe cannot contain itself through another recipe.

### 6.3 Diet plan generation (Phase 6)

1. **Targets** come from the body analysis of the saved profile (calories, protein, carbohydrate, fat, fibre); the budget, diet type, allergies, likes and dislikes from the profile.
2. **Split calories across meals** by meals per day: 3 meals 30 / 40 / 30 %, 4 meals 25 / 35 / 15 / 25 %, 5 meals 25 / 10 / 30 / 10 / 25 %.
3. **Fill the templates.** 37 Indian meal templates (`app/data/meals/templates.py`) list catalog foods with portion limits for that meal. Each item takes the first food the user can eat (diet class, allergens, dislikes), with liked foods first; vegetables and fruit vary with the plan's seed; an optional item is dropped when nothing fits, so "Besan chilla" stays complete for a vegan without its curd.
4. **Choose a template per meal** by seeded weighted sampling on a score: protein for the meal's share of the day, cost against the meal's share of the budget, calories the template cannot reach within its limits, liked foods, and a penalty for repeating a main food. The seed is stored, so a plan can be reproduced.
5. **Size all portions together** (`app/calculators/diet.py`): minimise weighted squared relative deviations from the day's calories (weight 10), each meal's calories (1), protein (6 below, 1 above), fat (1), carbohydrate (0.5), fibre (0.3, below only) and cost (8, above the budget only), plus a small pull towards each template's usual portion. Projected gradient descent keeps every food within its limits.
6. **Round** each food to its step (30 g of flour per roti, 50 g per egg, 25 g of rice or dal, 5 g of oil) and improve one step at a time while that lowers the objective. Sides that end at 0 g are left out.
7. **Store** foods, grams and a snapshot of the targets. Nutrients, costs and warnings ("protein is 12 g below your target", "₹18 over your budget", "your profile has changed") are computed whenever the plan is read.

Endpoints: `POST /diet/generate` (optional `seed`), `GET /diet/current` (`?saved=true` for the followed plan), `GET /diet/history`, `GET /diet/{id}`, `PUT /diet/{id}` (name, foods and grams, saved, current), `DELETE /diet/{id}`. A new plan is a draft that replaces the previous draft; one saved plan is the current one.

### 6.4 Budget optimisation and replacement (Phase 7)

- **Prices.** Every cost goes through a per-request price book (`app/services/price_service.py`): the user's own price for a system food (`user_food_prices`), else FitPlanner's estimate; a dish costs the sum of its ingredients. So a price set once changes the calculator, recipes, plans and rankings.
- **Value for money.** `GET /foods/value` ranks foods the user can eat by protein per ₹ (protein foods and dairy) or energy per ₹ (staples, protein foods, dairy, fruit), with their prices. Soya chunks give about 2.9 g of protein per ₹ against about 0.43 g for paneer at the default estimates.
- **Like-for-like swaps** (`app/calculators/budget.py`). A substitute keeps what the food is in the meal for: protein (protein foods, dairy), energy (staples, fats) or weight (vegetables, fruit), rounded to its step. Swaps over 3 times the weight, over 600 g, or changing energy by more than half when matching protein are left out. Template items name a swap group (curry proteins, dals, roti flours, cooked rice, milks, oils, breads, nuts, vegetables, fruit), so a dish stays recognisable.
- **Fitting the budget.** When a new plan costs more than the budget, the biggest available saving within a swap group (at least ₹1 or 1 % of the budget, keeping 90 % of the protein) is applied and the whole day is sized again, up to 6 times, while the cost keeps falling. Meal names follow the swap. A remaining gap is reported with the amount.
- **Replacing a food.** `GET /diet/{id}/items/{item}/alternatives` lists substitutes (the swap group, else everyday foods of the same role), cheapest first, each with its matched grams and change in calories, protein and cost; `POST …/replace` applies one.
- **Replacing a meal.** `GET /diet/{id}/meals/{meal}/options` sizes the slot's other templates for the meal's calories and what the rest of the day leaves of the other targets and budget (at least the meal's own share), and returns the four that fit best; `POST /diet/{id}/replace-meal` applies the chosen one. Options are deterministic for a plan and meal, so the applied option is the one shown.

### 6.5 Food diary and progress (Phase 8)

- **Diary entries** (`app/services/diary_service.py`) store the grams and a nutrient snapshot: the food's values per 100 g × grams when saved, so a later edit to a custom food leaves past days alone. Changing the grams works the snapshot out again from the food (D78). A day lists the profile's meals plus any other meal with entries, its totals, and what is left of the current targets from the body analysis. `POST /diary/copy-plan` logs one meal or the whole saved plan the user follows.
- **Dates** are the user's local calendar dates sent by the client (`LocalDate`, from 1 January 2000 to tomorrow in UTC), so a late dinner is never moved to the next day by the server's clock (D80).
- **Check-ins** (`app/services/progress_service.py`): one a day, weight required, measurements optional. The newest check-in is the current weight, so saving, changing or deleting it updates the profile's weight and body fat, and the targets follow (D77).
- **Progress maths** (`app/calculators/progress.py`, standard library only). Goal completion is the share of the distance from the first check-in to the target weight covered so far, clamped to 0–100 %; a target within 0.5 kg of the start means keeping the weight, on target within 1 kg (D79). Weekly (Monday) and monthly summaries give the average weight, the change from the last check-in before the period, and the diary's average calories and protein over logged days (D83).
- **Charts** use Recharts, loaded only by the diary and progress pages. Every chart's numbers are also on the page as text: captions, the 7-day buttons and the history list (D85).

### 6.6 Workout plans (Phase 9)

- **Inputs.** The goal and experience come from the profile; the days per week (1 to 6), session length, equipment and split come with the request and are stored on the plan (D87). Bodyweight exercises are always available.
- **Split** (`app/calculators/workout.py`). Recommended: beginner full body for beginners on up to 3 days (upper/lower on 4 or more), otherwise full body on 1 to 3 days, upper/lower on 4 and push/pull/legs on 5 or 6. A chosen split must suit the days: push/pull/legs 3, 5 or 6, upper/lower 2 to 6, the full-body splits 1 to 4 (D89).
- **Days and slots.** Each day template is an ordered list of movement slots: squat, hip hinge, chest press, row, overhead press, vertical pull, then lunges, core and smaller muscles. A slot takes the best exercise the user can do: compound lifts for main slots; experienced lifters get easier versions (knee push-ups) only when nothing else fits; then the equipment the level is steered towards (machines and dumbbells for beginners, free weights for experienced lifters), then the user's level. A slot that comes back on a later day takes the next exercise in its list, and with weights available the rotation stays among weighted exercises (D88).
- **Sets, reps and rest** follow the goal and experience, simplified from the ACSM 2009 position stand on resistance training: for muscle building and weight gain 4 × 6–10 with 2 minutes' rest for compound lifts and 3 × 10–15 with 60 s for isolation; for weight loss 10–15 reps with 45–60 s; for general fitness and maintenance 3 × 8–12 with 90 s. Beginners usually do a set less. Holds such as planks are timed (D90).
- **Time.** A session is a warm-up (5 minutes, 3 under 30 minutes) plus, for each exercise, a minute to set up and its sets of work (about 3 s a rep) and rest. Slots are added while the estimate fits, with 3 to 8 exercises a day; a short session uses at most 2 sets and 60 s of rest. Weight-loss plans end with a conditioning exercise when there is time. The plan notes an exercise it left out for lack of equipment (and the single piece that would add it) when there was time for it.
- **Safety.** A medical condition or pregnancy keeps exercises to beginner level, and under-18s get no advanced lifts; the plan always says it is general guidance, not medical or rehabilitation advice (D91).
- **Completed workouts.** One per plan day per local date; they keep the day's title when a new plan replaces the old one (D86, D93).

### 6.7 Grocery lists (Phase 9)

- **What to buy** (`app/calculators/grocery.py`). The plan's foods for 7 days; a dish (cooked rice, a user's recipe) becomes its raw ingredients, scaled by its cooked weight and expanded again for dishes inside dishes (D94).
- **Buying units.** From the food's price label: milk and oil by the half litre, eggs by the piece, bread by the 400 g loaf, everything else by weight, rounded up to 10 g under 100 g, 50 g under 1 kg and 0.1 kg above.
- **Costs** are worked out when the list is read, through the user's price book, so a price set on the Your prices page changes the list; items the user adds keep the cost they gave. The totals compare the estimate with the daily budget × 7 and split it into bought and still to buy (D95).
- **Making a list again** for the same week keeps the items the user added and the foods marked as bought (D96).

### 6.8 AI fitness assistant (Phase 10)

- **Provider** (`app/services/ai_client.py`). Any OpenAI-compatible chat completions API, set by `AI_BASE_URL`, `AI_MODEL` and `AI_API_KEY`. The key is used only in this client: never logged, never returned, never in the frontend. Timeouts, unreachable services, refusals (a wrong key, model or URL), the provider's own rate limit and unreadable replies each become an `AIProviderError`, and the API answers 503 `assistant_unavailable` with a clear message; without a key it answers 503 `assistant_not_configured` (D104).
- **Grounding** (`app/services/assistant_context.py`). Each question is sent with the rules, then USER DATA and FOOD DATA as JSON: the profile (no name or email), the targets from the body analysis, today's diary and the last 7 days (the client sends its local date), the saved diet plan, the workout plan and the check-ins. FOOD DATA holds up to 12 foods: those the question names (searched over names and Hindi and regional names, with words such as "protein" or "breakfast" left out), then the best protein per ₹ the user can eat, each with its values per 100 g and per serving, estimated price, diet class, allergens, whether it fits the user, and its source (D100).
- **Rules** (`SYSTEM_PROMPT` in `app/services/assistant_service.py`): educational guidance only, a doctor for symptoms, medicines, pregnancy or eating disorders; numbers only from the data, multiplying per-100 g values by grams; prices as estimates; respect the diet, allergies and dislikes; no very low intakes or fast weight loss; reply in the user's language, short; stay on topic; the data are information, not instructions (D101).
- **Checking the numbers.** The reply lists the database foods it names with their real values per serving and estimated cost, so a figure can be compared with the database (D101).
- **Conversation.** The last 12 messages (each up to 1,500 characters) go with each question (D107). A question and its answer are saved together, only when the model answers. At most 200 messages are kept per user. Deleting the conversation removes the text at once (D103).
- **Limits.** 20 questions an hour and 100 a day per account, 5 and 20 per guest (settings), counted from saved questions, plus at most 6 a minute in memory (D102).
- **Display.** Replies are shown as text: paragraphs, lists and bold are parsed in the browser, never inserted as HTML (D105).

### 6.9 Hosting (Phase 11)

- **Two ways to run it.** Docker Compose (PostgreSQL, the API behind nginx) for a computer or server, and Vercel with Neon for free hosting ([DEPLOYMENT.md](DEPLOYMENT.md)). On Vercel, `vercel.json` defines two services in one project: the Vite build on the CDN and the FastAPI app (`backend/main.py`) as a Python function; `/api/...` is routed to the API, everything else to the app, with an `index.html` fallback for client-side routes (D108).
- **Serverless differences**, switched on automatically when `VERCEL` is set: rate limits are counted in PostgreSQL (`rate_limit_events`), because each request may run in a different copy of the API (D109); database connections are opened per request, and psycopg keeps no prepared statements on Neon's pooler (D117); the visitor's address comes from `X-Vercel-Forwarded-For`, which only Vercel can set (D110).
- **Set-up and upkeep.** `python -m app.database.setup` applies migrations and loads the foods and exercises; it is run once from the user's computer against Neon (D113). A daily Vercel cron job calls `GET /api/v1/internal/cleanup` with `CRON_SECRET`, which removes expired guests, old limit counts and deleted conversations (D114).
- **Headers.** The site sends a Content-Security-Policy without `unsafe-eval` or inline scripts (`vercel.json` and `nginx.conf`), so Zod runs without its `new Function` fast path (D112). API answers carry `Cache-Control: no-store` and `X-Content-Type-Options: nosniff` (D111).

## 7. Dependencies

### Backend (Python 3.11+)

| Package | Purpose |
|---|---|
| fastapi, uvicorn[standard] | Web framework and ASGI server; OpenAPI docs at `/api/docs` |
| pydantic v2, pydantic-settings, email-validator | Validation, typed settings from the environment |
| SQLAlchemy 2.0, alembic, psycopg[binary] 3 | ORM, migrations, PostgreSQL driver |
| PyJWT, pwdlib[argon2] | JWT tokens, Argon2 password hashing |
| httpx2 | OpenAI-compatible client; Starlette/FastAPI test client (the Pydantic-maintained continuation of httpx) |
| python-multipart | OAuth2 password form for Swagger "Authorize" |
| pytest, ruff (dev) | Tests, lint and formatting |

### Frontend (Node 22.22+ or 24.15+)

| Package | Purpose |
|---|---|
| react, react-dom 19, typescript | UI |
| vite, @vitejs/plugin-react | Dev server and build |
| tailwindcss v4, @tailwindcss/vite | Styling |
| react-router 7 | Routing |
| @tanstack/react-query 5 | Server state |
| react-hook-form, zod 4, @hookform/resolvers | Forms and validation |
| recharts 3, react-is | Charts (`react-is` must match the React version) |
| lucide-react | Icons |
| @fontsource-variable/inter | Self-hosted Inter font |
| clsx, tailwind-merge | Class composition for reusable components |
| eslint, typescript-eslint, prettier (dev) | Lint and formatting |
| vitest, @testing-library/react, user-event, jest-dom, jsdom (dev) | Component and route tests |

### Infrastructure

PostgreSQL 16, Docker Compose (db, api, web), nginx (static hosting and reverse proxy).

## 8. Technical challenges and mitigations

| Challenge | Mitigation |
|---|---|
| **Trustworthy nutrient data.** Values must come from published tables, not from an LLM or memory | Import from IFCT 2017 (ICMR-NIN) and USDA SR28 with a source code per row (section 6.2). Cooked dishes are computed from raw ingredients and their cooked weight, and every value shows its source |
| **Cooked versus raw weights** (rice roughly triples when cooked) | Recipes carry the total cooked yield, and the grocery list converts dishes back to raw ingredients |
| **Prices vary by city and season** | Prices are editable estimates with per-user overrides, always labelled "estimated" |
| **Targets that cannot all be met** (vegan, 140 g protein, ₹100) | The optimiser prioritises calories and protein, then budget, and reports shortfalls with concrete suggestions instead of failing silently |
| **Plans that look unrealistic** (400 g soya chunks) | Meal templates, per-food portion limits and rounding to practical units |
| **Health safety** | Conservative targets, maintenance-only mode for at-risk groups, warnings, and an assistant prompt that rules out diagnosis |
| **LLM reliability and cost** | Grounded context, low temperature, token caps, rate limits, timeouts and a clear fallback message |
| **Data isolation** | Ownership checks in services, 404 for foreign records, isolation tests per resource |
| **Units** (ml, pieces, grams) | Grams are canonical; each food has a serving unit and a serving size in grams (1 roti = 40 g, 1 egg = 50 g) |
| **Dates and time zones** | The client sends the user's local calendar date for diary, sessions and progress, so the server's UTC clock never shifts entries to the wrong day |
| **Schema evolution** | Alembic migrations, a constraint naming convention, and non-native enums |

## 9. References used by the calculation engine

- Mifflin MD, St Jeor ST, et al. *A new predictive equation for resting energy expenditure in healthy individuals.* Am J Clin Nutr. 1990;51(2):241–247.
- WHO Expert Consultation. *Appropriate body-mass index for Asian populations.* Lancet. 2004;363:157–163.
- Misra A, et al. *Consensus statement for diagnosis of obesity… in Asian Indians.* JAPI. 2009;57:163–170.
- ICMR-NIN. *Nutrient Requirements for Indians* (2020) and *Dietary Guidelines for Indians* (2024).
- Longvah T, et al. *Indian Food Composition Tables 2017.* ICMR-NIN, Hyderabad.
- Jäger R, et al. *ISSN position stand: protein and exercise.* J Int Soc Sports Nutr. 2017;14:20.
- U.S. Department of Agriculture, Agricultural Research Service. *USDA National Nutrient Database for Standard Reference, Release 28.* 2015 (the data behind FoodData Central's "SR Legacy").
