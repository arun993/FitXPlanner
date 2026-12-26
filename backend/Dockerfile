FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

RUN useradd --create-home --uid 1000 appuser
USER appuser

EXPOSE 8000

# Apply pending migrations, load the food catalog (idempotent, about a second), then serve.
# The API is only reachable through the nginx container on the private Compose network, so
# forwarded headers from it are trusted.
CMD ["sh", "-c", "alembic upgrade head && python -m app.database.seed_foods && python -m app.database.seed_exercises && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'"]
