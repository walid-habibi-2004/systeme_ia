"""Vercel serverless entrypoint (must live under api/)."""
from app import create_app

app = create_app()
