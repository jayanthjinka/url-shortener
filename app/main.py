import os
import re

import psycopg

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.validators import is_valid_url
from app.shortener import generate_short_code
from app.database import save_url, create_table, get_original_url


BASE_URL = os.getenv(
    "BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_table()
    yield


app = FastAPI(lifespan=lifespan)

app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static"
)


@app.get("/")
def home():
    return FileResponse("app/templates/index.html")


class URLRequest(BaseModel):
    url: str


@app.post("/shorten")
def create_short_url(request: URLRequest):
    if not is_valid_url(request.url):
        raise HTTPException(
            status_code=400,
            detail="Invalid URL"
        )

    while True:
        short_code = generate_short_code()

        try:
            save_url(short_code, request.url)
            break

        except psycopg.errors.UniqueViolation as error:
            if error.diag.constraint_name != "url_mappings_short_code_key":
                raise

    short_url = f"{BASE_URL}/{short_code}"

    return {
        "short_code": short_code,
        "short_url": short_url
    }


@app.get("/{short_code}")
def redirect_to_original(short_code: str):
    if not re.fullmatch(r"[A-Za-z0-9]{6}", short_code):
        raise HTTPException(
            status_code=404,
            detail="Short URL not found"
        )

    original_url = get_original_url(short_code)

    if original_url is None:
        raise HTTPException(
            status_code=404,
            detail="Short URL not found"
        )

    return RedirectResponse(url=original_url)
