"""DevRecall • run on localhost with synthetic or sanitized incidents only."""
import os
import re
import sqlite3
from pathlib import Path
from typing import Literal
from llm import generate_solution

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, ConfigDict

app = FastAPI()
KEY = os.getenv("HINDSIGHT_API_KEY", "").strip()
BANK = os.getenv("HINDSIGHT_BANK", "devrecall")
BASE = os.getenv("HINDSIGHT_URL", "https://api.hindsight.vectorize.io").rstrip("/")
if not re.fullmatch(r"[a-zA-Z0-9_-]+", BANK):
    raise ValueError("Choose a simple bank ID")
DB = Path(__file__).with_name(BANK + ".db")


class Incident(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    environment: str = Field(min_length=1, max_length=150)
    error: str = Field(min_length=3, max_length=3000)


class Query(Incident):
    memory: bool = True


class Outcome(Incident):
    attempt: str = Field(min_length=3, max_length=1200)
    result: Literal["Worked", "Failed"]


def cloud(path, **payload):
    try:
        response = httpx.post(f"{BASE}/v1/default/banks/{BANK}/{path}",
                              headers={"Authorization": f"Bearer {KEY}"},
                              json=payload, timeout=90)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict) or data.get("success") is False:
            raise ValueError()
        return data
    except httpx.HTTPStatusError as err:
        raise HTTPException(502, f"Hindsight HTTP {err.response.status_code}. Check bank, key and quota.")
    except (httpx.RequestError, ValueError):
        raise HTTPException(502, "Could not confirm Hindsight response. Check connection and bank.")


def database():
    conn = sqlite3.connect(DB)
    conn.execute("CREATE TABLE IF NOT EXISTS history (env TEXT, problem TEXT, note TEXT, result TEXT)")
    return conn


def tokens(s):
    return set(re.findall(r"[a-z0-9_]{4,}", s.lower())) - {"module", "named", "error", "with", "from"}


def baseline(q):
    if "modulenotfounderror" in q.error.lower():
        return "Check which Python interpreter runs the failing process. Verify the missing package is installed in that environment."
    return "Reproduce the failure with a minimal input. Compare the runtime and dependency versions with the last working build."


@app.get("/")
def home():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.get("/mode")
def mode():
    return {"mode": "Hindsight configured" if KEY else "Offline rehearsal · keyword search", "bank": BANK}


@app.post("/retain")
def retain(q: Outcome):
    if KEY:
        note = f"In {q.environment}, the team encountered {q.error}. Attempt: {q.attempt}. Outcome: {q.result}."
        cloud("memories", items=[{"content": note}])
    else:
        with database() as db:
            db.execute("INSERT INTO history VALUES (?,?,?,?)",
                       (q.environment, q.error, q.attempt, q.result))
    return {"message": "Hindsight accepted the outcome. Allow time for indexing." if KEY else "Saved locally for rehearsal."}


@app.post("/diagnose")
def diagnose(q: Query):

    evidence = []
    source = "Gemini AI"

    if q.memory:

        if not KEY:
            raise HTTPException(
                status_code=503,
                detail="Hindsight API key missing"
            )

        print("Recalling memories...", flush=True)

        query = f"{q.environment}: {q.error}"

        response = cloud(
            "memories/recall",
            query=query
        )

        results = response.get("results", [])

        evidence = [
            item["text"]
            for item in results
            if item.get("text")
        ][:8]

        print("Memories retrieved:", len(evidence))

        source = "Gemini + Hindsight" if evidence else "Gemini · No matching memories"

    try:

        print("Generating solution...", flush=True)

        answer = generate_solution(
            q.error,
            q.environment,
            evidence
        )

        return {
            "answer": answer,
            "evidence": evidence,
            "source": source
        }

    except Exception as e:

        print("Error:", repr(e))

        raise HTTPException(
            status_code=502,
            detail="Failed to generate solution"
        )


