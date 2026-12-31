"""Umumiy: xatolar, so'rov chegarasi, joriy foydalanuvchi."""
import hashlib
import logging

import redis
from fastapi import Depends, HTTPException, Request

from .config import settings
from .db import Kirish, Session, User, now

log = logging.getLogger("cs2")
COOKIE = "__Host-kirish" if settings.secure else "kirish"
rds = redis.Redis.from_url(settings.redis_url, socket_timeout=2, socket_connect_timeout=2)
xesh = lambda s: hashlib.sha256(s.encode()).hexdigest()


def xato(status: int, kod: str):
    """Kod frontendda foydalanuvchi tiliga tarjima qilinadi."""
    raise HTTPException(status, {"code": kod})


def db():
    with Session() as s:
        yield s


def chegara(nom: str, soni: int, soniya: int):
    def tekshir(request: Request):
        kim = request.client.host if request.client else "?"
        k = f"rl:{nom}:{kim}"
        try:
            n, _ = rds.pipeline().incr(k).expire(k, soniya, nx=True).execute()
        except redis.RedisError:
            log.error("Redis ishlamayapti, so'rov chegarasi tekshirilmadi")
            xato(503, "unavailable")
        if n > soni:
            xato(429, "rate_limited")
    return Depends(tekshir)


def men(request: Request, s=Depends(db)) -> User:
    t = request.cookies.get(COOKIE)
    k = t and s.get(Kirish, xesh(t))
    if not k or k.expires < now():
        xato(401, "auth_required")
    return s.get(User, k.user_id)
