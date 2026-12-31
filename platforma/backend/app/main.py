from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text

from . import kirish, matchlar
from .config import settings
from .db import Session
from .umumiy import rds

app = FastAPI(title="CS2 ANALYTICS UZ", docs_url=None if settings.secure else "/api/docs", redoc_url=None, openapi_url=None if settings.secure else "/api/openapi.json")
app.include_router(kirish.r)
app.include_router(matchlar.r)


@app.middleware("http")
async def himoya(request: Request, keyingi):
    """Begona saytdan yozuvchi so'rovlar (CSRF) va juda katta so'rovlar darvozada to'xtaydi."""
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        o = request.headers.get("origin")
        if o is not None and o != settings.public_url:
            return JSONResponse({"detail": {"code": "bad_origin"}}, 403)
        n = request.headers.get("content-length", "")
        chegara = (settings.max_upload_mb << 20) + 65536 if request.url.path == "/api/matches" else 65536
        if not n.isdigit() and request.headers.get("transfer-encoding"):
            return JSONResponse({"detail": {"code": "length_required"}}, 411)
        if n.isdigit() and int(n) > chegara:
            return JSONResponse({"detail": {"code": "too_big"}}, 413)
    a = await keyingi(request)
    a.headers.update({"X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin", "X-Frame-Options": "DENY", "Cache-Control": "no-store"})
    return a


@app.exception_handler(RequestValidationError)
async def notogri(request, e):
    """Kiritilgan qiymatni (masalan parolni) javobda qaytarmaymiz."""
    return JSONResponse({"detail": {"code": "invalid", "fields": sorted({str(x["loc"][-1]) for x in e.errors()})}}, 422)


@app.get("/api/health")
def health():
    with Session() as s:
        s.execute(text("select 1"))
    rds.ping()
    return {"ok": True}
