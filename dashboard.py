"""Run from the same directory as your existing app.py and llm.py."""
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
import app as backend

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
DB = Path(__file__).with_name("devrecall-analytics.db")


def connect():
    db = sqlite3.connect(DB, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS attempts(
        id INTEGER PRIMARY KEY, bank TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP,
        environment TEXT, error TEXT, category TEXT, attempt TEXT, result TEXT)""")
    return db


def category(text):
    rules = [
        ("Device mismatch", r"same device|device mismatch|cpu.*cuda|cuda.*cpu"),
        ("Dependencies", r"modulenotfound|importerror|no module|missing package"),
        ("Tensor shapes", r"shapes? |size mismatch|dimension mismatch"),
        ("Memory limits", r"out of memory|memoryerror"),
        ("Connectivity", r"timeout|timed out|connection|dns"),
        ("Permissions", r"permission denied|forbidden|unauthorized"),
        ("Syntax", r"syntaxerror|indentationerror")]
    return next((name for name, pattern in rules if re.search(pattern, text, re.I|re.S)), "Other")


def scope():
    return ("cloud/" if backend.KEY else "local/") + backend.BANK


@app.get("/")
def homepage():
    return FileResponse(Path(__file__).with_name("dashboard.html"), headers={"Cache-Control":"no-store"})


@app.post("/record")
def record(q: backend.Outcome):
    # The original endpoint raises HTTPException if Hindsight fails.
    receipt = backend.retain(q)
    try:
        with closing(connect()) as db, db:
            db.execute("""INSERT INTO attempts(bank,environment,error,category,attempt,result)
                          VALUES(?,?,?,?,?,?)""",
                       (scope(), q.environment, q.error, category(q.error), q.attempt, q.result))
    except sqlite3.Error:
        return {"message":"Outcome saved, but local analytics failed. Do not submit it again."}
    return receipt


@app.get("/analytics")
def analytics(search: str = Query("", max_length=100)):
    args = (scope(),)
    with closing(connect()) as db, db:
        summary = dict(db.execute("""SELECT count(*) AS attempts,
            count(CASE WHEN result='Worked' THEN 1 END) AS worked
            FROM attempts WHERE bank=?""", args).fetchone())
        incidents = dict(db.execute("""SELECT count(*) AS incidents, coalesce(sum(solved),0) AS resolved
            FROM (SELECT max(result='Worked') AS solved FROM attempts WHERE bank=?
            GROUP BY lower(trim(environment)),lower(trim(error)))""", args).fetchone())
        groups = db.execute("""SELECT category,count(*) AS n FROM attempts WHERE bank=?
            GROUP BY category ORDER BY n DESC,category""", args).fetchall()
        rows = db.execute("""SELECT created,environment,error,category,attempt,result FROM attempts
            WHERE bank=? AND instr(lower(environment||' '||error||' '||category||' '||attempt||' '||result),lower(?))>0
            ORDER BY id DESC LIMIT 20""", (*args,search.strip())).fetchall()
    return {**summary, **incidents, "groups":[dict(g) for g in groups],"history":[dict(r) for r in rows]}


# Preserve existing /diagnose, /mode, /retain and /docs.
app.mount("/", backend.app)
