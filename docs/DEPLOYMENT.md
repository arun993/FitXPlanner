# Deploying FitPlanner

There are two ways to run FitPlanner:

- **[Part A: on your own computer with Docker](#part-a-on-your-own-computer-with-docker).**
  Everything runs on your machine: PostgreSQL, the API and the website. Use it for
  development, testing and demos without internet hosting.
- **[Part B: free hosting on Vercel and Neon](#part-b-free-hosting-on-vercel-and-neon).**
  The website and API on Vercel, the database on Neon, reachable from anywhere.

# Part A: on your own computer with Docker

Docker Compose ([`docker-compose.yml`](../docker-compose.yml)) starts three containers:

| Container | What it does | Reachable at |
|---|---|---|
| `db` | PostgreSQL 16; data is kept in the Docker volume `fitplanner_postgres_data` | `localhost:5432`, from your computer only |
| `backend` | The FastAPI app. On every start it applies migrations and loads the food catalog and the exercise library, then serves the API | Only through `frontend` |
| `frontend` | nginx serving the React app and forwarding `/api/...` to `backend` | **http://localhost:8080** |

## A1. Install the tools

- **Docker Desktop** (Windows or macOS) from docker.com, or Docker Engine with the Compose
  plugin on Linux. Start it and wait until it says **Engine running**.
- **Git** from git-scm.com.

## A2. Get the code

In PowerShell (Windows) or a terminal (macOS, Linux):

```powershell
cd $HOME\Documents
git clone https://github.com/arun993/FitXPlanner.git
cd FitXPlanner
```

To update later: `git pull` in the same folder (see [A6](#a6-update-to-a-new-version)).

## A3. Create the settings file

```powershell
copy .env.example .env      # macOS or Linux: cp .env.example .env
notepad .env                # or any text editor
```

Fill in at least these two lines:

```
POSTGRES_PASSWORD=pick-letters-and-digits
JWT_SECRET_KEY=a-random-string-of-at-least-32-characters
```

To make a random string in PowerShell:

```powershell
$b = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); ($b | % { $_.ToString('x2') }) -join ''
```

On macOS or Linux: `openssl rand -hex 32`.

Optional lines in the same file:

| Setting | Default | When to change it |
|---|---|---|
| `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL` | empty (assistant off) | To turn on the AI assistant; examples for OpenAI, Groq, OpenRouter and Ollama are in `backend/.env.example` |
| `WEB_PORT` | `8080` | If another program already uses port 8080 |
| `POSTGRES_PORT` | `5432` | If PostgreSQL is already installed on your computer (use `5433`) |
| `GUEST_ACCOUNT_DAYS` | `30` | Days before guest accounts are deleted |

`.env` is ignored by git: it never leaves your computer.

**Choose `POSTGRES_PASSWORD` once.** The database keeps the password it was first created
with. Changing it in `.env` later makes the API fail to connect; to really change it, see
[A8](#a8-if-something-goes-wrong).

## A4. Start FitPlanner

```powershell
docker compose up --build -d
```

- The first run downloads and builds everything: about 5 to 10 minutes. Later starts take
  seconds.
- `-d` runs it in the background, so you can close the window. Leave it out to watch the logs
  in the window instead (then Ctrl+C stops the app).
- Check that all three containers are up:

  ```powershell
  docker compose ps
  ```

  `db` and `backend` should say **healthy**, `frontend` **running**.

Open **http://localhost:8080**, then **http://localhost:8080/status**: API **Online**,
database **Connected**, AI assistant **Configured** or **Not configured**. The API's
documentation is at http://localhost:8080/api/docs.

**On other devices on the same Wi-Fi** (for example your phone): open
`http://<your computer's IP address>:8080`. Find the address with `ipconfig` (Windows,
"IPv4 Address") or `ip addr` (Linux). Windows may ask whether to allow Docker through the
firewall; allow it on private networks only.

## A5. Everyday commands

Run these in the `FitXPlanner` folder.

| Task | Command |
|---|---|
| Start | `docker compose up -d` |
| Stop (data is kept) | `docker compose down` |
| See what is running | `docker compose ps` |
| Follow the API's log | `docker compose logs -f backend` (Ctrl+C stops following, not the app) |
| Apply a change to `.env` | `docker compose up -d` (recreates the containers that changed) |
| Remove expired guest accounts now | `docker compose exec backend python -m app.database.cleanup_guests` |
| Open a database prompt | `docker compose exec db psql -U fitplanner -d fitplanner` (type `\q` to leave) |

If you did not stop them with `docker compose down`, the containers start again by themselves
after a reboot, once Docker Desktop is running (`restart: unless-stopped`).

## A6. Update to a new version

```powershell
git pull
docker compose up --build -d
```

The API applies new migrations and catalog changes on start, so nothing else is needed.

## A7. Back up and restore the database

Back up (writes `backup.sql` in the current folder):

```powershell
docker compose exec db pg_dump -U fitplanner -d fitplanner --clean --if-exists -f /tmp/backup.sql
docker compose cp db:/tmp/backup.sql ./backup.sql
```

Restore a backup (replaces the current data):

```powershell
docker compose cp ./backup.sql db:/tmp/backup.sql
docker compose exec db psql -U fitplanner -d fitplanner -f /tmp/backup.sql
docker compose restart backend
```

Copying the file through the container, rather than redirecting with `>`, keeps it intact on
Windows PowerShell, which would otherwise re-encode it.

To **erase everything** and start with an empty database:

```powershell
docker compose down -v
docker compose up -d
```

`-v` deletes the database volume: every account and record is gone.

## A8. If something goes wrong

| What you see | Likely cause and fix |
|---|---|
| `Set POSTGRES_PASSWORD in .env` or `Set JWT_SECRET_KEY in .env` | The line is empty, or `.env` is not in the `FitXPlanner` folder |
| `JWT_SECRET_KEY must be at least 32 characters` | Make a longer one (A3) |
| `port is already allocated` | Another program uses 8080 or 5432: change `WEB_PORT` or `POSTGRES_PORT` in `.env` |
| `backend` keeps restarting; its log says `password authentication failed` | `POSTGRES_PASSWORD` changed after the database was created. Put the old one back, or erase the database (`docker compose down -v`, all data is lost) |
| The page does not open | `docker compose ps`: if `backend` is not healthy, read `docker compose logs backend` |
| The assistant says it is not set up | `AI_API_KEY` is empty in `.env`; set it, then `docker compose up -d` |
| The assistant cannot reach Ollama | Inside Docker, `localhost` is the container itself: use `AI_BASE_URL=http://host.docker.internal:11434/v1` (Windows and macOS) |
| "Too many guest accounts from this network" | 5 guests an hour per address; create an account, or `docker compose restart backend` to clear the counts |

For working on the code itself without Docker (Python and Node installed, live reload), see
"Local development" in the [README](../README.md#local-development).

# Part B: free hosting on Vercel and Neon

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

## B1. Create the database on Neon

1. Sign up at **neon.tech** (signing in with GitHub is fine).
2. Create a project: any name, Postgres 16 or newer, and a region close to your users, for
   example **AWS Asia Pacific (Singapore)**.
3. On the project dashboard, click **Connect**. Leave **Connection pooling** switched on and
   copy the connection string. It looks like:

   ```
   postgresql://neondb_owner:...@ep-cool-name-123456-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require
   ```

   Keep it private: it contains the database password. FitPlanner accepts it as it is.

## B2. Set up the database (once, from your computer)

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

## B3. Create the Vercel project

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

## B4. Check the deployment

1. Open `https://<your-site>/status`: API **Online**, database **Connected**, and the AI
   assistant **Configured** if you set a key.
2. Create an account, finish the profile, and generate a diet plan.
3. Open the **AI Fitness Assistant** and ask a question (if you set a key).
4. In Vercel, **Settings → Cron Jobs** lists the daily clean-up
   (`/api/v1/internal/cleanup`, 21:30 UTC, which is 03:00 in India). **Run** it once: it
   should answer with counts. Vercel sends the `CRON_SECRET` itself; without it the address
   answers 404.

## B5. What runs where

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

## B6. Before sharing the site

- Set a monthly spending limit with your AI provider: a public site can use up a key.
- Neon can restore the database to an earlier moment only within a short window on the free
  plan; for anything you can't lose, also export it now and then with `pg_dump`.
- Guest accounts and their data are deleted after `GUEST_ACCOUNT_DAYS` (30 by default).

## B7. If something goes wrong

| What you see | Likely cause |
|---|---|
| The build fails in Vercel | Open the deployment's **Build Logs** and copy the last lines |
| `/status` shows the database as unavailable | `DATABASE_URL` is missing or wrong, or B2 was not run |
| Errors such as "relation does not exist" in **Logs** | B2 was not run against this database, or an update added a migration |
| Everyone is signed out after a change | `JWT_SECRET_KEY` changed; that is expected |
| "Too many guest accounts from this network" | 5 guests an hour per address; create an account instead |
| The assistant says it is not set up | `AI_API_KEY` is not set for **Production** in Vercel; redeploy after adding it |
