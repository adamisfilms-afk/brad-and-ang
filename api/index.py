"""Vercel entrypoint: exposes the FastAPI app from backend/ as a Python function.
vercel.json rewrites /api/* here; FastAPI routes on the original /api/... path."""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))
os.environ.setdefault("DATA_DIR", os.path.join(ROOT, "data"))

from main import app  # noqa: E402,F401
