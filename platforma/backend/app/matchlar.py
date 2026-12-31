"""Matchlar: yuklash, ro'yxat, to'liq tahlil. Har kim faqat o'zinikini ko'radi."""
import datetime as dt
import re

from fastapi import APIRouter, Depends, Request, UploadFile
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from .config import settings
from .db import Highlight, Job, Match, MatchPlayer, User, now
from .fayl import ochir, saqla
from .tahlil.hisob import SABAB, USUL
from .tahlil.oqish import DemoXato
from .umumiy import chegara, db, men, xato

r = APIRouter(prefix="/api")


@r.get("/metrics")
def metrics():
    """Har bir ko'rsatkichning bo'limi va hisoblash usuli."""
    return [{"key": k, "group": g, "name": n, "method": u, "unavailable": SABAB.get(k)} for k, (g, n, u) in USUL.items()]


@r.post("/matches", status_code=202, dependencies=[chegara("upload", 30, 3600)])
def yukla(request: Request, file: UploadFile, u: User = Depends(men), s=Depends(db)):
    try:
        path, sha, size = saqla(file.file)
    except DemoXato as e:
        xato(413 if e.kod == "too_big" else 422, e.kod)
    bor = s.scalar(select(Match).where(Match.user_id == u.id, Match.sha256 == sha))
    if bor:
        ochir(path)
        return {"id": bor.id, "status": bor.status, "duplicate": True}
    m = Match(user_id=u.id, filename=re.sub(r"[^\w.\- ]", "_", file.filename or "demo.dem")[-200:], sha256=sha, size=size, path=path)
    try:
        s.add(m)
        s.flush()
        s.add(Job(kind="parse", match_id=m.id))
        s.commit()
    except IntegrityError:  # bir vaqtda ikki marta yuborilgan
        s.rollback()
        ochir(path)
        bor = s.scalar(select(Match).where(Match.user_id == u.id, Match.sha256 == sha))
        return {"id": bor.id, "status": bor.status, "duplicate": True}
    except BaseException:
        ochir(path)
        raise
    return {"id": m.id, "status": m.status, "duplicate": False}


def qisqa(m: Match, me: MatchPlayer | None):
    d = {"id": m.id, "source": m.source, "filename": m.filename, "status": m.status, "error": m.error, "created": m.created, "played": m.played, "map": m.map, "duration": m.duration, "score": None, "result": None, "demo": bool(m.path), "me": None}
    if m.status == "ready":
        d["score"] = {"A": m.score_a, "B": m.score_b}
        if me:
            a, b = (m.score_a, m.score_b) if me.team == "A" else (m.score_b, m.score_a)
            d |= {"result": "win" if a > b else "loss" if a < b else "draw", "me": {k: me.stats[k] for k in ("k", "d", "a", "adr", "hsp", "rating")}}
    return d


@r.get("/matches")
def royxat(limit: int = 20, offset: int = 0, u: User = Depends(men), s=Depends(db)):
    limit, offset = max(1, min(100, limit)), max(0, offset)
    L = s.execute(select(Match, MatchPlayer).outerjoin(MatchPlayer, (MatchPlayer.match_id == Match.id) & (MatchPlayer.steamid == (u.steamid or ""))).where(Match.user_id == u.id).order_by(Match.created.desc()).limit(limit).offset(offset)).all()
    return {"total": s.scalar(select(func.count()).select_from(Match).where(Match.user_id == u.id)), "items": [qisqa(m, p) for m, p in L]}


def ol(id: str, u: User, s) -> Match:
    m = s.scalar(select(Match).where(Match.id == id, Match.user_id == u.id))
    return m or xato(404, "not_found")


@r.get("/matches/{id}")
def bitta(id: str, u: User = Depends(men), s=Depends(db)):
    m = ol(id, u, s)
    P = s.scalars(select(MatchPlayer).where(MatchPlayer.match_id == id)).all()
    H = s.scalars(select(Highlight).where(Highlight.match_id == id).order_by(Highlight.score.desc())).all()
    return {**qisqa(m, next((p for p in P if p.steamid == u.steamid), None)), **(m.data or {}),
            "players": [{"steamid": p.steamid, "name": p.name, "team": p.team, "stats": p.stats, "weapons": p.weapons} for p in P],
            "highlights": [{k: getattr(h, k) for k in ("id", "steamid", "round", "tags", "kills", "headshots", "weapons", "start_tick", "end_tick", "score")} for h in H]}


@r.post("/matches/{id}/retry", status_code=202, dependencies=[chegara("retry", 20, 3600)])
def qayta(id: str, u: User = Depends(men), s=Depends(db)):
    m = ol(id, u, s)
    if m.status != "failed" or not m.path:
        xato(409, "not_retryable")
    m.status, m.error = "queued", None
    s.add(Job(kind="parse", match_id=m.id))
    s.commit()
    return {"id": m.id, "status": m.status}


@r.delete("/matches/{id}")
def ochirish(id: str, u: User = Depends(men), s=Depends(db)):
    m = ol(id, u, s)
    path = m.path
    s.delete(m)
    s.commit()
    ochir(path)
    return {"ok": True}
