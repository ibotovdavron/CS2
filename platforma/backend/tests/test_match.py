import bz2
import gzip
import os
import pathlib

import pytest
import zstandard

from app import ishchi, matchlar
from app.config import settings
from app.db import Highlight, Job, Match, Session, now
from app.tahlil.hisob import SABAB, USUL

DEMO = pathlib.Path(os.environ["DEMO"]).read_bytes()
yubor = lambda c, b, n="oyin.dem": c.post("/api/matches", files={"file": (n, b)})
fayllar = lambda: list(pathlib.Path(settings.data_dir, "demos").glob("*"))


@pytest.fixture(autouse=True)
def disk():
    for f in fayllar():
        f.unlink()


def test_toliq_yol(odam):
    c = odam()
    r = yubor(c, DEMO)
    assert r.status_code == 202 and r.json()["status"] == "queued"
    id = r.json()["id"]
    assert ishchi.bir() and not ishchi.bir()
    m = c.get(f"/api/matches/{id}").json()
    assert (m["status"], m["map"], m["score"], len(m["rounds"]), len(m["players"])) == ("ready", "de_mirage", {"A": 8, "B": 2}, 9, 10)
    P = {p["steamid"]: p for p in m["players"]}
    assert set(next(iter(P.values()))["stats"]) == set(USUL) and len(USUL) >= 37
    assert all(p["stats"][k] is None for p in P.values() for k in SABAB)
    # kill feed, duellar va jadval bir-biriga mos
    from collections import Counter
    team = {p["steamid"]: p["team"] for p in m["players"]}
    F = [k for r in m["rounds"] for k in r["kills"]]
    ks = Counter(k["killer"] for k in F if k["killer"] and k["killer"] != k["victim"] and team[k["killer"]] != team[k["victim"]])
    assert all(p["stats"]["k"] == ks[s] and sum(p["weapons"].values()) == ks[s] for s, p in P.items())
    assert sum(d["n"] for d in m["duels"]) == sum(ks.values()) and sum(p["stats"]["d"] for p in P.values()) == len(F)
    assert sum(p["stats"]["fk"] for p in P.values()) == 9 and sum(p["stats"]["mvp"] for p in P.values()) == 9
    assert all(p["stats"]["hits"] <= p["stats"]["shots"] for p in P.values())
    assert m["highlights"] and all(h["start_tick"] < h["end_tick"] and h["tags"] for h in m["highlights"])
    assert c.get("/api/matches").json()["items"][0]["id"] == id
    # ikkinchi marta yuborsa, yangi match ochilmaydi
    r = yubor(c, bz2.compress(DEMO, 1), "oyin.dem.bz2").json()
    assert r["duplicate"] and r["id"] == id and len(fayllar()) == 1
    # boshqa odam ko'rmaydi va o'chira olmaydi
    d = odam("b@example.com")
    assert d.get(f"/api/matches/{id}").status_code == d.delete(f"/api/matches/{id}").status_code == 404
    assert d.get("/api/matches").json()["total"] == 0
    assert c.delete("/api/auth/me").status_code == 200 and not fayllar() and c.get("/api/auth/me").status_code == 401


def test_formatlar(odam):
    c, ids = odam(), set()
    half = len(DEMO) // 2
    for b in (gzip.compress(DEMO, 1), zstandard.compress(DEMO), bz2.compress(DEMO[:half], 1) + bz2.compress(DEMO[half:], 1)):
        r = yubor(c, b)
        assert r.status_code == 202, r.text
        ids.add(r.json()["id"])
    assert len(ids) == 1 and fayllar()[0].stat().st_size == len(DEMO)


def test_yaroqsiz(odam, monkeypatch):
    c = odam()
    for b, kod in ((b"salom", "not_demo"), (b"", "not_demo"), (b"HL2DEMO\x00" + b"0" * 99, "csgo"), (bz2.compress(DEMO, 1)[:200000], "broken"), (gzip.compress(DEMO, 1)[:200000], "broken"), (gzip.compress(b"<html>"), "not_demo")):
        r = yubor(c, b)
        assert (r.status_code, r.json()["detail"]["code"]) == (422, kod)
    monkeypatch.setattr(settings, "max_demo_mb", 5)
    assert yubor(c, bz2.compress(b"PBDEMS2\x00" + b"\0" * (50 << 20))).json()["detail"]["code"] == "too_big"
    assert not fayllar() and c.get("/api/matches").json()["total"] == 0


def test_kesik_demo(odam):
    """Boshi to'g'ri, ichi buzuq fayl ishchini yiqitmaydi, sabab ko'rsatiladi."""
    c = odam()
    id = yubor(c, DEMO[:300000]).json()["id"]
    ishchi.bir()
    m = c.get(f"/api/matches/{id}").json()
    assert m["status"] == "failed" and m["error"] in ("broken", "no_rounds")
    assert c.post(f"/api/matches/{id}/retry").status_code == 202


def test_qayta_urinish_va_yiqilgan_ishchi(odam, monkeypatch):
    c = odam()
    id = yubor(c, DEMO).json()["id"]
    monkeypatch.setattr(ishchi, "tahlil", lambda p: {"xato": "crashed"})
    for i in range(3):
        with Session() as s:
            j = s.query(Job).one(); j.run_after = now(); s.commit()
        assert ishchi.bir()
    assert c.get(f"/api/matches/{id}").json()["error"] == "crashed"
    monkeypatch.undo()
    c.post(f"/api/matches/{id}/retry")
    with Session() as s:
        assert ishchi.olish(s)  # ishchi ishni oldi-yu, yiqildi
        assert ishchi.olish(s) is None  # ikkinchi ishchi xuddi shuni olmaydi
        j = s.query(Job).filter_by(status="running").one(); j.locked = now().replace(year=2020); s.commit()
    assert ishchi.bir() and c.get(f"/api/matches/{id}").json()["status"] == "ready"
    with Session() as s:
        assert s.query(Highlight).filter_by(match_id=id).count() > 0 and s.query(Match).count() == 1


def test_kirmagan(odam):
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    assert yubor(c, DEMO).status_code == 401 and c.get("/api/matches").status_code == 401 and not fayllar()
    assert c.get("/api/health").json() == {"ok": True}
