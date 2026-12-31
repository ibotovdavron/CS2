"""Kirish: Steam OpenID va email. Steam paroli hech qachon bizga kelmaydi."""
import datetime as dt
import re
import secrets
import smtplib
from email.message import EmailMessage
from urllib.parse import urlencode

import httpx
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, select

from .config import settings
from .db import EmailToken, Kirish, Match, User, now
from .fayl import ochir
from .umumiy import COOKIE, chegara, db, men, xato, xesh

r = APIRouter(prefix="/api/auth")
ph = PasswordHasher()
SOXTA = ph.hash(secrets.token_hex())  # yo'q email uchun ham bir xil vaqt ketadi
STEAM = "https://steamcommunity.com/openid/login"
NS = "http://specs.openid.net/auth/2.0"
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}")
http = httpx.Client(timeout=10)


def seans(s, user: User, resp: Response):
    t = secrets.token_urlsafe(32)
    s.execute(delete(Kirish).where(Kirish.expires < now()))
    s.add(Kirish(id=xesh(t), user_id=user.id, expires=now() + dt.timedelta(days=settings.session_days)))
    s.commit()
    resp.set_cookie(COOKIE, t, max_age=settings.session_days * 86400, httponly=True, secure=settings.secure, samesite="lax", path="/")


@r.get("/providers")
def providers():
    """Frontend faqat sozlangan usullar tugmasini ko'rsatadi."""
    return {"steam": True, "email": bool(settings.smtp_host), "faceit": False, "google": False}


@r.get("/steam", dependencies=[chegara("steam", 20, 600)])
def steam():
    st = secrets.token_urlsafe(24)
    q = {"openid.ns": NS, "openid.mode": "checkid_setup", "openid.return_to": f"{settings.public_url}/api/auth/steam/callback?state={st}", "openid.realm": settings.public_url, "openid.identity": NS + "/identifier_select", "openid.claimed_id": NS + "/identifier_select"}
    resp = RedirectResponse(f"{STEAM}?{urlencode(q)}", 302)
    resp.set_cookie("steam_state", st, max_age=600, httponly=True, secure=settings.secure, samesite="lax", path="/api/auth")
    return resp


def tekshir_steam(q: dict, state: str) -> str | None:
    """Javobni Steam ning o'zidan tasdiqlatadi. Faqat shundan keyin SteamID ga ishonamiz."""
    m = re.fullmatch(r"https://steamcommunity\.com/openid/id/(7656119\d{10})", q.get("openid.claimed_id", ""))
    kerak = {"op_endpoint", "claimed_id", "identity", "return_to", "response_nonce"}
    if not m or q.get("openid.mode") != "id_res" or q.get("openid.op_endpoint") != STEAM or q.get("openid.identity") != q["openid.claimed_id"]:
        return None
    if q.get("openid.return_to") != f"{settings.public_url}/api/auth/steam/callback?state={state}" or not kerak <= set(q.get("openid.signed", "").split(",")):
        return None
    try:
        a = http.post(STEAM, data={**{k: v for k, v in q.items() if k.startswith("openid.")}, "openid.mode": "check_authentication"})
    except httpx.HTTPError:
        return None
    return m[1] if a.status_code == 200 and "is_valid:true" in a.text.splitlines() else None


def steam_profil(steamid: str) -> dict:
    if not settings.steam_api_key:
        return {}
    try:
        p = http.get("https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/", params={"key": settings.steam_api_key, "steamids": steamid}).json()["response"]["players"][0]
        return {"name": p["personaname"][:100], "avatar": p.get("avatarfull")}
    except (httpx.HTTPError, KeyError, IndexError, ValueError):
        return {}


@r.get("/steam/callback", dependencies=[chegara("steamcb", 20, 600)])
def steam_callback(request: Request, s=Depends(db)):
    q, st = dict(request.query_params), request.cookies.get("steam_state", "")
    sid = tekshir_steam(q, st) if st and secrets.compare_digest(st, q.get("state", "")) else None
    if not sid:
        return RedirectResponse(f"{settings.public_url}/?xato=steam_failed", 303)
    try:
        u = men(request, s)  # kirgan odam Steam ni akkauntiga ulayapti
    except Exception:
        u = None
    egasi = s.scalar(select(User).where(User.steamid == sid))
    if u and egasi and egasi.id != u.id:
        return RedirectResponse(f"{settings.public_url}/?xato=steam_taken", 303)
    if u and u.steamid and u.steamid != sid:
        return RedirectResponse(f"{settings.public_url}/?xato=steam_already_linked", 303)
    u = u or egasi or User(name=f"Steam {sid[-5:]}")
    u.steamid = sid
    for k, v in steam_profil(sid).items():
        setattr(u, k, v)
    s.add(u)
    s.flush()
    resp = RedirectResponse(f"{settings.public_url}/", 303)
    resp.delete_cookie("steam_state", path="/api/auth")
    seans(s, u, resp)
    return resp


class Royxat(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=10, max_length=200)
    name: str = Field(min_length=1, max_length=60)


class Login(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)


def xat(kimga: str, mavzu: str, matn: str):
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = settings.mail_from or settings.smtp_user, kimga, mavzu
    m.set_content(matn)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as c:
        c.starttls()
        if settings.smtp_user:
            c.login(settings.smtp_user, settings.smtp_password)
        c.send_message(m)


@r.post("/register", status_code=202, dependencies=[chegara("reg", 5, 3600)])
def register(b: Royxat, s=Depends(db)):
    if not settings.smtp_host:
        xato(503, "email_disabled")
    e = b.email.strip().lower()
    if not EMAIL.fullmatch(e):
        xato(422, "bad_email")
    h = ph.hash(b.password)
    if not s.scalar(select(User.id).where(User.email == e)):  # band emailni oshkor qilmaymiz
        t = secrets.token_urlsafe(32)
        s.add(EmailToken(id=xesh(t), email=e, password=h, name=b.name.strip(), expires=now() + dt.timedelta(hours=24)))
        s.commit()
        try:
            xat(e, "CS2 ANALYTICS UZ: emailni tasdiqlang", f"Akkauntni ochish uchun havolani 24 soat ichida oching:\n{settings.public_url}/api/auth/verify?token={t}\n\nSiz so'ramagan bo'lsangiz, e'tibor bermang.")
        except OSError:
            xato(503, "email_failed")
    return {"ok": True}


@r.get("/verify", dependencies=[chegara("verify", 20, 600)])
def verify(token: str, s=Depends(db)):
    t = s.get(EmailToken, xesh(token))
    if not t or t.expires < now() or s.scalar(select(User.id).where(User.email == t.email)):
        return RedirectResponse(f"{settings.public_url}/?xato=bad_link", 303)
    u = User(name=t.name, email=t.email, password=t.password)
    s.add(u)
    s.execute(delete(EmailToken).where(EmailToken.email == t.email))
    s.flush()
    resp = RedirectResponse(f"{settings.public_url}/", 303)
    seans(s, u, resp)
    return resp


@r.post("/login", dependencies=[chegara("login", 10, 600)])
def login(b: Login, resp: Response, s=Depends(db)):
    u = s.scalar(select(User).where(User.email == b.email.strip().lower()))
    try:
        ph.verify(u.password if u and u.password else SOXTA, b.password)
    except Argon2Error:
        xato(401, "bad_login")
    if not u:
        xato(401, "bad_login")
    seans(s, u, resp)
    return {"ok": True}


@r.post("/logout")
def logout(request: Request, resp: Response, s=Depends(db)):
    s.execute(delete(Kirish).where(Kirish.id == xesh(request.cookies.get(COOKIE, ""))))
    s.commit()
    resp.delete_cookie(COOKIE, path="/", secure=settings.secure, httponly=True)
    return {"ok": True}


@r.get("/me")
def me(u: User = Depends(men)):
    return {"id": u.id, "name": u.name, "avatar": u.avatar, "steamid": u.steamid, "email": u.email, "faceit": None, "premier": None}


@r.delete("/me")
def me_ochir(resp: Response, u: User = Depends(men), s=Depends(db)):
    """Akkaunt, matchlar va demo fayllar butunlay o'chadi."""
    paths = s.scalars(select(Match.path).where(Match.user_id == u.id)).all()
    s.execute(delete(User).where(User.id == u.id))
    s.commit()
    for p in paths:
        ochir(p)
    resp.delete_cookie(COOKIE, path="/", secure=settings.secure, httponly=True)
    return {"ok": True}
