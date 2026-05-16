"""Vercel entrypoint — Flask looks for `app` in index.py by default."""
from app import create_app

app = create_app()
