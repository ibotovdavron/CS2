import datetime as dt
import uuid

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from .config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
Session = sessionmaker(engine, expire_on_commit=False)
now = lambda: dt.datetime.now(dt.timezone.utc)
uid = lambda: uuid.uuid4().hex
J = JSON().with_variant(JSONB, "postgresql")
TS = DateTime(timezone=True)


class Base(DeclarativeBase):
    pass


def fk(t, **k):
    return mapped_column(ForeignKey(f"{t}.id", ondelete="CASCADE"), index=True, **k)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(100))
    avatar: Mapped[str | None] = mapped_column(String(300))
    steamid: Mapped[str | None] = mapped_column(String(20), unique=True)
    email: Mapped[str | None] = mapped_column(String(254), unique=True)
    password: Mapped[str | None] = mapped_column(String(200))
    created: Mapped[dt.datetime] = mapped_column(TS, default=now)


class Kirish(Base):
    """Seans. Bazada kalitning o'zi emas, xeshi turadi."""
    __tablename__ = "sessions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = fk("users")
    expires: Mapped[dt.datetime] = mapped_column(TS)


class EmailToken(Base):
    __tablename__ = "email_tokens"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    email: Mapped[str] = mapped_column(String(254))
    password: Mapped[str] = mapped_column(String(200))
    name: Mapped[str] = mapped_column(String(100))
    expires: Mapped[dt.datetime] = mapped_column(TS)


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (UniqueConstraint("user_id", "sha256"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = fk("users")
    source: Mapped[str] = mapped_column(String(20), default="upload")
    filename: Mapped[str] = mapped_column(String(200))
    sha256: Mapped[str] = mapped_column(String(64))
    size: Mapped[int] = mapped_column(BigInteger)
    path: Mapped[str | None] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(20), default="queued")  # queued, parsing, ready, failed
    error: Mapped[str | None] = mapped_column(String(40))
    played: Mapped[dt.datetime | None] = mapped_column(TS)
    created: Mapped[dt.datetime] = mapped_column(TS, default=now)
    map: Mapped[str | None] = mapped_column(String(60))
    duration: Mapped[int | None]
    score_a: Mapped[int | None]
    score_b: Mapped[int | None]
    data: Mapped[dict | None] = mapped_column(J)  # raundlar va duellar


class MatchPlayer(Base):
    __tablename__ = "match_players"
    match_id: Mapped[str] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), primary_key=True)
    steamid: Mapped[str] = mapped_column(String(20), primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    team: Mapped[str] = mapped_column(String(1))
    stats: Mapped[dict] = mapped_column(J)
    weapons: Mapped[dict] = mapped_column(J)


class Highlight(Base):
    __tablename__ = "highlights"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    match_id: Mapped[str] = fk("matches")
    steamid: Mapped[str] = mapped_column(String(20), index=True)
    round: Mapped[int]
    tags: Mapped[list] = mapped_column(J)
    kills: Mapped[int]
    headshots: Mapped[int]
    weapons: Mapped[list] = mapped_column(J)
    start_tick: Mapped[int]
    end_tick: Mapped[int]
    score: Mapped[int]


class Job(Base):
    """Fon navbati Postgres ning o'zida: server o'chib yonsa ham ish yo'qolmaydi."""
    __tablename__ = "jobs"
    __table_args__ = (Index("ix_jobs_navbat", "status", "run_after"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(20))
    match_id: Mapped[str] = fk("matches")
    status: Mapped[str] = mapped_column(String(20), default="queued")  # queued, running, done, failed
    attempts: Mapped[int] = mapped_column(default=0)
    run_after: Mapped[dt.datetime] = mapped_column(TS, default=now)
    locked: Mapped[dt.datetime | None] = mapped_column(TS)
    log: Mapped[str | None] = mapped_column(Text)
