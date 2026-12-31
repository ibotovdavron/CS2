import httpx
from fastapi.testclient import TestClient

from app import kirish
from app.db import Kirish, Session
from app.main import app

SID = "76561198000000001"


def steam(monkeypatch, c, sid=SID, valid=True, **ozgar):
    """Steam ning javobi soxta; qolgan hamma tekshiruv haqiqiy."""
    u = httpx.URL(c.get("/api/auth/steam").headers["location"])
    assert u.host == "steamcommunity.com"
    ret = u.params["openid.return_to"]
    q = {"state": httpx.URL(ret).params["state"], "openid.ns": kirish.NS, "openid.mode": "id_res", "openid.op_endpoint": kirish.STEAM, "openid.claimed_id": f"https://steamcommunity.com/openid/id/{sid}", "openid.identity": f"https://steamcommunity.com/openid/id/{sid}", "openid.return_to": ret, "openid.response_nonce": "n", "openid.assoc_handle": "1", "openid.signed": "signed,op_endpoint,claimed_id,identity,return_to,response_nonce,assoc_handle", "openid.sig": "x", **ozgar}
    monkeypatch.setattr(kirish.http, "post", lambda url, data: httpx.Response(200, text=f"ns:x\nis_valid:{'true' if valid else 'false'}\n"))
    return c.get("/api/auth/steam/callback", params=q)


def yangi():
    return TestClient(app, follow_redirects=False)


def test_steam(monkeypatch):
    c = yangi()
    r = steam(monkeypatch, c)
    assert r.headers["location"] == "http://testserver/" and "HttpOnly" in r.headers["set-cookie"]
    me = c.get("/api/auth/me").json()
    assert me["steamid"] == SID
    c2 = yangi(); steam(monkeypatch, c2)
    assert c2.get("/api/auth/me").json()["id"] == me["id"]
    c.post("/api/auth/logout")
    assert c.get("/api/auth/me").status_code == 401 and c2.get("/api/auth/me").status_code == 200


def test_steam_soxta_rad(monkeypatch):
    for kw in (dict(valid=False), {"state": "boshqa"}, {"openid.return_to": "https://evil.example/"}, {"openid.op_endpoint": "https://evil.example/"}, {"openid.claimed_id": f"https://evil.example/openid/id/{SID}"}, {"openid.signed": "signed"}, {"openid.mode": "cancel"}):
        c = yangi()
        assert "xato=steam_failed" in steam(monkeypatch, c, **kw).headers["location"], kw
        assert c.get("/api/auth/me").status_code == 401


def test_steam_emailga_ulash(monkeypatch, odam):
    c = odam()
    steam(monkeypatch, c)
    me = c.get("/api/auth/me").json()
    assert me["steamid"] == SID and me["email"] == "a@example.com"
    d = odam("b@example.com")
    assert "steam_taken" in steam(monkeypatch, d).headers["location"]


def test_email(xatlar, odam):
    c = odam()
    d = yangi()
    assert d.post("/api/auth/login", json={"email": "a@example.com", "password": "xato-parol-1"}).json()["detail"]["code"] == "bad_login"
    assert d.post("/api/auth/login", json={"email": "yoq@example.com", "password": "xato-parol-1"}).json()["detail"]["code"] == "bad_login"
    assert d.post("/api/auth/login", json={"email": "A@example.com", "password": "juda-uzun-parol"}).status_code == 200
    n = len(xatlar)
    assert d.post("/api/auth/register", json={"email": "a@example.com", "password": "juda-uzun-parol", "name": "x"}).status_code == 202 and len(xatlar) == n
    assert "bad_link" in d.get("/api/auth/verify?token=yolgon").headers["location"]
    r = d.post("/api/auth/register", json={"email": "c@example.com", "password": "qisqa77", "name": "x"})
    assert r.status_code == 422 and "qisqa77" not in r.text
    with Session() as s:
        assert all(len(k.id) == 64 and k.id != c.cookies.get("kirish") for k in s.query(Kirish))


def test_chegara_va_csrf(odam):
    c = odam()
    assert c.post("/api/auth/logout", headers={"origin": "https://evil.example"}).status_code == 403
    k = [c.post("/api/auth/login", json={"email": "a@example.com", "password": "x"}).status_code for _ in range(11)]
    assert k[:10] == [401] * 10 and k[10] == 429
