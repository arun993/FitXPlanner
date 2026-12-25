# FitPlanner working rules

These rules apply to every session on this repository.

## Read first
- `docs/ROADMAP.md`: what is done, what is pending, the verification log, blockers and the decision log. Start here.
- `docs/REQUIREMENTS.md`: the original project brief and the source of truth for scope.
- `docs/ARCHITECTURE.md` and `docs/DATABASE.md`: the agreed design. Follow them; record any change of direction in the ROADMAP decision log.

## How to work
- Work in the phases listed in the roadmap and finish one before starting the next.
- After each phase, explain what was implemented, list the files created or modified, run the relevant tests, and fix failures before moving on.
- Update `docs/ROADMAP.md` at the end of every phase: checklists, status table, verification log and decision log.
- Ask the user only when a decision genuinely blocks implementation. Otherwise make a sensible engineering decision, state it, and continue.

## Rules that must not be broken
- Nutrient values come only from stored composition data (per 100 g) multiplied by grams. Never ask an LLM for nutrition numbers, and never fill the food database from memory: import from published tables (IFCT 2017, USDA FoodData Central) with a source and source code per row.
- Prices are editable estimates. Never present them as live market prices.
- AI provider keys stay on the backend and come from environment variables.
- Every user-owned query filters by the authenticated user; another user's record returns 404.

## Code conventions
- Backend layers: `api/` routers stay thin, `services/` hold business logic, `calculators/` hold pure maths.
- `app/calculators/` may import only the standard library and `app/core/enums.py`, so `pytest app/tests/unit` runs without installed packages.
- Backend: `ruff check .` and `ruff format --check .` must pass. Frontend: `npm run typecheck`, `npm run lint` and `npm test` must pass.
- All API routes live under `/api/v1`, and every error uses the single JSON envelope from `app/core/exceptions.py`.
