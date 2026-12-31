"""Fon ishchisi: python -m app.ishchi. Nechta ishga tushirilsa, shuncha demo parallel tahlil bo'ladi."""
import datetime as dt
import json
import logging
import os
import resource
import signal
import subprocess
import sys
import tempfile
import time

from sqlalchemy import delete, or_, select

from .config import settings
from .db import Highlight, Job, Match, MatchPlayer, Session, now

log = logging.getLogger("ishchi")
URINISH = 3


def olish(s) -> Job | None:
    """Navbatdan bitta ish. Yiqilgan ishchining ishi vaqt o'tgach qaytadan olinadi."""
    eski = now() - dt.timedelta(seconds=settings.parse_timeout + 120)
    j = s.scalar(select(Job).where(or_((Job.status == "queued") & (Job.run_after <= now()), (Job.status == "running") & (Job.locked < eski))).order_by(Job.id).limit(1).with_for_update(skip_locked=True))
    if j:
        j.status, j.locked, j.attempts = "running", now(), j.attempts + 1
        m = s.get(Match, j.match_id)
        m.status = "parsing"
        s.commit()
    return j


def tahlil(path: str) -> dict:
    """Alohida jarayonda, vaqt va xotira chegarasi bilan; maxfiy sozlamalar unga berilmaydi."""
    def chekla():
        resource.setrlimit(resource.RLIMIT_AS, (settings.parse_memory_mb << 20,) * 2)
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    with tempfile.TemporaryDirectory() as t:
        out = os.path.join(t, "n.json")
        try:
            q = subprocess.run([sys.executable, "-m", "app.tahlil", path, out], timeout=settings.parse_timeout, capture_output=True, preexec_fn=chekla, env={"PATH": os.environ.get("PATH", ""), "RAYON_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "1"})
        except subprocess.TimeoutExpired:
            return {"xato": "timeout"}
        if q.returncode or not os.path.exists(out):
            return {"xato": "crashed", "tafsil": f"kod {q.returncode}: {q.stderr.decode(errors='replace')[-1500:]}"}
        with open(out) as f:
            return json.load(f)


def yoz(s, m: Match, d: dict):
    for T in (MatchPlayer, Highlight):
        s.execute(delete(T).where(T.match_id == m.id))
    m.status, m.error, m.map, m.duration, m.score_a, m.score_b = "ready", None, d["map"][:60], d["duration"], d["score"]["A"], d["score"]["B"]
    m.data = {k: d[k] for k in ("rounds", "duels", "forfeit", "patch")}
    s.add_all([MatchPlayer(match_id=m.id, steamid=p["steamid"], name=p["name"][:100], team=p["team"], stats=p["stats"], weapons=p["weapons"]) for p in d["players"]])
    s.add_all([Highlight(match_id=m.id, steamid=h["player"], **{k: h[k] for k in ("round", "tags", "kills", "headshots", "weapons", "start_tick", "end_tick", "score")}) for h in d["highlights"]])


def bir() -> bool:
    with Session() as s:
        j = olish(s)
        if not j:
            return False
        jid, mid, path, n = j.id, j.match_id, s.get(Match, j.match_id).path, j.attempts
    d = {"xato": "missing_file"} if not path or not os.path.exists(path) else tahlil(path)
    with Session() as s:
        j, m = s.get(Job, jid), s.get(Match, mid)
        if not j or not m:  # foydalanuvchi shu orada o'chirgan
            return True
        if "ok" in d:
            yoz(s, m, d["ok"])
            j.status = "done"
        else:
            j.log = d.get("tafsil")
            if d["xato"] in ("timeout", "crashed") and n < URINISH:
                j.status, j.run_after, m.status = "queued", now() + dt.timedelta(seconds=30 * n), "queued"
            else:
                j.status, m.status, m.error = "failed", "failed", d["xato"]
        s.commit()
        log.info("match %s: %s", mid, m.error or m.status)
    return True


def main():
    logging.basicConfig(level=logging.INFO)
    ishla = [True]
    signal.signal(signal.SIGTERM, lambda *_: ishla.__setitem__(0, False))
    while ishla[0]:
        try:
            bosh = not bir()
        except Exception:
            log.exception("Ishchi xatosi")
            bosh = True
        if bosh:
            time.sleep(1.5)


if __name__ == "__main__":
    main()
