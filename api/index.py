"""Punto de entrada para Vercel: expone la app FastAPI de normal-service."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "normal-service"))

from main import app  # noqa: E402,F401
