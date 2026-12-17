"""Render entry point for the DevRecall team demo."""
import os
import secrets
from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse
from fastapi.security import HTTPBasic
from dashboard import app as dashboard

password = os.environ["DEMO_PASSWORD"]
if len(password.strip()) < 16:
    raise RuntimeError("Set DEMO_PASSWORD to at least 16 characters")
auth = HTTPBasic(auto_error=False)
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def require_login(request: Request, call_next):
    if request.url.path == "/healthz" and request.method == "GET":
        return PlainTextResponse("ok")
    try:
        user = await auth(request)
    except Exception:
        user = None
    if not user or user.username != "demo" or not secrets.compare_digest(
        user.password.encode(), password.encode()
    ):
        return PlainTextResponse("Login required", status_code=401,
            headers={"WWW-Authenticate": 'Basic realm="DevRecall"'})
    if request.method not in ("GET", "HEAD") and (
        request.headers.get("sec-fetch-site", "same-origin") != "same-origin"
        or request.headers.get("content-type", "").split(";")[0] != "application/json"
    ):
        return PlainTextResponse("Expected same-origin JSON", status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    return response


app.mount("/", dashboard)
