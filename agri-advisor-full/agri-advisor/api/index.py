"""
Vercel entry point.

Vercel's Python runtime expects a WSGI application object inside api/.
This file changes nothing about the app itself — it just re-exports the
existing Flask app from app.py so Vercel can find it.
"""
import sys
import os

# app.py lives one directory up (the project root), so make sure it's importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app  # noqa: E402

# Vercel's Python runtime calls this "app" object directly (WSGI) — no
# app.run() needed here, that only happens in local dev via app.py's
# `if __name__ == "__main__"` block.
