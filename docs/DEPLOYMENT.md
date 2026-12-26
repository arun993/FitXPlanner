# Deploying FitPlanner for free: Vercel + Neon

FitPlanner runs on Vercel's free Hobby plan as one project with two parts, defined in
[`vercel.json`](../vercel.json):

- **frontend**: the React app, built by Vite and served from Vercel's CDN;
- **backend**: the FastAPI app (`backend/main.py`), run as a Python function. Requests to
  `/api/...` go to it, so the site and the API share one web address.

The PostgreSQL database is on **Neon's** free plan. Neither needs a credit card.

Limits worth knowing: Vercel's Hobby plan is for personal, non-commercial projects, and its
cron jobs run at most once a day. Neon's free plan has 1 GB of storage and 100 compute-hours a
month; the database sleeps after 5 idle minutes and wakes in under a second, so the first
request after a quiet spell is slower.

Docker (`docker compose up --build`) still works the same for running FitPlanner on your own
computer or a server.

## 1. Create the database on Neon

1. Sign up at **neon.tech** (signing in with GitHub is fine).
2. Create a project: any name, Postgres 16 or newer, and a region close to your users, for
   example **AWS Asia Pacific (Singapore)**.
3. On the project dashboard, click **Connect**. Leave **Connection pooling** switched on and
   copy the connection string. It looks like:

   ```
   postgresql://neondb_owner:...@ep-cool-name-123456-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require
   ```

   Keep it private: it contains the database password. FitPlanner accepts it as it is.

## 2. Set up the database (once, from your computer)

This applies the migrations and loads the food catalog and the exercise library. Run it from
the `FitXPlanner` folder. With Docker Desktop running, in PowerShell (replace the URL with
yours, keeping the quotes):

```powershell
docker run --rm -v "${PWD}\backend:/app" -w /app -e DATABASE_URL="postgresql://...your Neon URL..." python:3.12-slim sh -c "pip install -q -r requirements.txt && python -m app.database.setup"
```

With Python installed instead: `cd backend`, `pip install -r requirements.txt`, set
`DATABASE_URL`, then `python -m app.database.setup`.

It ends with `Done`. Running it again is safe. **Run it again after updating FitPlanner** if
the update adds a migration (`backend/alembic/versions/`).

## 3. Create the Vercel project

1. Sign up at **vercel.com** with your GitHub account.
2. **Add New… → Project**, choose the **FitXPlanner** repository and click **Import**.
3. Leave **Root Directory** as the repository root; Vercel reads `vercel.json` and shows the
   two services. Don't change the build settings.
4. Open **Environment Variables** and add:

   | Name | Value |
   |---|---|
   | `DATABASE_URL` | your Neon connection string |
   | `JWT_SECRET_KEY` | a new random string of at least 32 characters (see below) |
   | `CRON_SECRET` | another random string of at least 16 characters |
   | `ENVIRONMENT` | `production` |
   | `CORS_ORIGINS` | your site's address, e.g. `https://fitxplanner.vercel.app` (add it after the first deploy if you don't know it yet) |
   | `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL` | optional, for the AI assistant (as in `backend/.env.example`) |

   To make a random string in PowerShell:

   ```powershell
   $b = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); ($b | % { $_.ToString('x2') }) -join ''
   ```

   Use new values here, not the ones from your local `.env`.
5. Click **Deploy**. When it finishes, open the address Vercel shows.
6. Optional but recommended: **Settings → Functions → Function Region**, choose the region
   nearest your Neon database (Singapore is `sin1`), then redeploy.

Every push to `main` now deploys automatically; pushes to other branches get preview
addresses.

## 4. Check the deployment

1. Open `https://<your-site>/status`: API **Online**, database **Connected**, and the AI
   assistant **Configured** if you set a key.
2. Create an account, finish the profile, and generate a diet plan.
3. Open the **AI Fitness Assistant** and ask a question (if you set a key).
4. In Vercel, **Settings → Cron Jobs** lists the daily clean-up
   (`/api/v1/internal/cleanup`, 21:30 UTC, which is 03:00 in India). **Run** it once: it
   should answer with counts. Vercel sends the `CRON_SECRET` itself; without it the address
   answers 404.

## What runs where

| Concern | On Vercel | With Docker |
|---|---|---|
| Rate limits (sign-ins, guests, plans, questions a minute) | Counted in the database, shared by every copy of the API | In memory in the single API process |
| Database connections | Opened per request (Neon's pooler keeps them cheap) | A small pool |
| Visitor's address for limits | `X-Vercel-Forwarded-For`, set by Vercel | `X-Forwarded-For`, set by nginx |
| Migrations and seed data | `python -m app.database.setup`, run by you | Run on every start |
| Daily clean-up (expired guests, old limit counts) | Vercel Cron → `/api/v1/internal/cleanup` | New guest sign-ups; or `python -m app.database.cleanup_guests` from cron |
| Security headers and Content-Security-Policy | `vercel.json` | `frontend/nginx.conf` |

These choices are automatic: the API detects Vercel from the `VERCEL` variable Vercel sets.
`RATE_LIMIT_STORAGE` (`auto`, `memory`, `database`) and `DATABASE_POOL` (`auto`, `queue`,
`null`) override them.

## Before sharing the site

- Set a monthly spending limit with your AI provider: a public site can use up a key.
- Neon can restore the database to an earlier moment only within a short window on the free
  plan; for anything you can't lose, also export it now and then with `pg_dump`.
- Guest accounts and their data are deleted after `GUEST_ACCOUNT_DAYS` (30 by default).

## If something goes wrong

| What you see | Likely cause |
|---|---|
| The build fails in Vercel | Open the deployment's **Build Logs** and copy the last lines |
| `/status` shows the database as unavailable | `DATABASE_URL` is missing or wrong, or step 2 was not run |
| Errors such as "relation does not exist" in **Logs** | Step 2 was not run against this database, or an update added a migration |
| Everyone is signed out after a change | `JWT_SECRET_KEY` changed; that is expected |
| "Too many guest accounts from this network" | 5 guests an hour per address; create an account instead |
| The assistant says it is not set up | `AI_API_KEY` is not set for **Production** in Vercel; redeploy after adding it |
