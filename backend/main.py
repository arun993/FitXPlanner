"""Entry point for Vercel's Python runtime ("entrypoint": "main:app" in /vercel.json).

Everything else runs the same app as app.main:app (uvicorn, Docker, tests).
"""

from app.main import app

__all__ = ["app"]
