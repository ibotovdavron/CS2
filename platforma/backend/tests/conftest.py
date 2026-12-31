"""Sinov haqiqiy Postgres va Redis da yuradi: TEST_DATABASE_URL, TEST_REDIS_URL. DEMO=<.dem yo'li>."""
import os
import tempfile

os.environ.update(DATABASE_URL=os.environ["TEST_DATABASE_URL"], REDIS_URL=os.environ["TEST_REDIS_URL"], DATA_DIR=tempfile.mkdtemp(), PUBLIC_URL="http://testserver", STEAM_API_KEY="", SMTP_HOST="smtp.test", MAX_DEMO_MB="300", MAX_UPLOAD_MB="250")
import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import kirish  # noqa: E402
from app.db import Base, Session  # noqa: E402
from app.main import app  # noqa: E402
from app.umumiy import rds  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def baza():
    assert "test" in os.environ["TEST_DATABASE_URL"], "faqat sinov bazasi"
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def toza():
    with Session() as s:
        for t in reversed(Base.metadata.sorted_tables):
            s.execute(t.delete())
        s.commit()
    for k in rds.scan_iter("rl:*"):
        rds.delete(k)


@pytest.fixture
def xatlar(monkeypatch):
    L = []
    monkeypatch.setattr(kirish, "xat", lambda kimga, mavzu, matn: L.append((kimga, matn)))
    return L


@pytest.fixture
def odam(xatlar):
    """Email orqali kirgan yangi foydalanuvchi."""
    def yarat(email="a@example.com"):
        c = TestClient(app, follow_redirects=False)
        assert c.post("/api/auth/register", json={"email": email, "password": "juda-uzun-parol", "name": "Ali"}).status_code == 202
        c.get(xatlar[-1][1].split("testserver")[1].split()[0])
        assert c.get("/api/auth/me").status_code == 200
        return c
    return yarat
