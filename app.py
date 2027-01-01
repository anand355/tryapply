"""Production entrypoint. Development still runs api:app with Vite."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from api import app as api

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/api", api)
# The browser uses hash routes. All page loads start at the same index.
app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent / "web_bundle",
                           html=True, check_dir=False), name="ui")
