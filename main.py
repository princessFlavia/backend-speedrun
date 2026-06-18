import os
import random
import string
from datetime import datetime

import psycopg
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse

app = FastAPI()

DATABASE_URL = os.environ["DATABASE_URL"]


@app.get("/hello")
def hello():
    return {"message": "hi"}


@app.post("/echo")
def echo(payload: dict):
    return {
        "received": payload,
        "timestamp": datetime.utcnow().isoformat(),
    }


def generate_code(length: int = 6) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(random.choices(alphabet, k=length))


@app.post("/shorten")
def shorten(payload: dict, request: Request):
    url = payload["url"]
    code = generate_code()
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO links (code, url) VALUES (%s, %s)",
                (code, url),
            )
    base_url = str(request.base_url).rstrip("/")
    return {"short_url": f"{base_url}/{code}"}


@app.get("/{code}")
def follow(code: str):
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT url FROM links WHERE code = %s", (code,))
            row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Code not found")
    return RedirectResponse(url=row[0], status_code=302)