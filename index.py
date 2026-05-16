"""Local / compatibility entrypoint — Vercel uses api/index.py."""
from api.index import app

__all__ = ["app"]
