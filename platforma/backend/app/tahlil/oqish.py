"""Demoni o'qib, voqealarni bir xil ko'rinishga keltiradi. O'qigich: demoparser2 (MIT)."""
import math
from dataclasses import dataclass, field

TICK = 64
NADES = {"smokegrenade": "smoke", "flashbang": "flash", "hegrenade": "he", "molotov": "molotov", "incgrenade": "molotov", "decoy": "decoy"}


class DemoXato(Exception):
    """kod foydalanuvchi tiliga tarjima qilinadi: not_demo, csgo, broken, no_rounds, unsupported."""

    def __init__(self, kod: str, tafsil: str = ""):
        super().__init__(kod)
        self.kod, self.tafsil = kod, tafsil


@dataclass
class Raund:
    n: int
    start: int
    end: int
    winner: int  # 2 = T, 3 = CT
    reason: int
    stop: int = 0
    side: dict = field(default_factory=dict)  # steamid -> 2 | 3


@dataclass
class Oyin:
    map: str
    patch: str
    names: dict
    rounds: list
    kills: list
    hurts: list
    fires: list
    blinds: list
    bomb: list
    mvps: list
    forfeit: int = 0


def _v(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else x


def _rows(p, bor, nom, player=(), other=()):
    if nom not in bor:
        return []
    df = p.parse_event(nom, player=list(player), other=list(other))
    return [{k: _v(v) for k, v in r.items()} for r in df.to_dict("records")] if len(df) else []


def sarlavha(path: str) -> None:
    with open(path, "rb") as f:
        b = f.read(8)
    if b == b"HL2DEMO\x00":
        raise DemoXato("csgo")
    if b != b"PBDEMS2\x00":
        raise DemoXato("not_demo")


def oqi(path: str) -> Oyin:
    from demoparser2 import DemoParser

    sarlavha(path)
    try:
        p = DemoParser(path)
        h = p.parse_header()
        bor = set(p.list_game_events())
        W = ["is_warmup_period"]
        ends = _rows(p, bor, "round_end", other=W)
        gos = _rows(p, bor, "round_freeze_end", other=W)
        begin = max([r["tick"] for r in _rows(p, bor, "begin_new_match") + _rows(p, bor, "round_announce_match_start")] or [0])
        death = _rows(p, bor, "player_death", ["team_num"], W)
        hurt = _rows(p, bor, "player_hurt", ["team_num"], W)
        fire = _rows(p, bor, "weapon_fire", ["team_num"], W)
        blind = _rows(p, bor, "player_blind", ["team_num"], W)
        mvp = _rows(p, bor, "round_mvp", other=W)
        bomb = [{**r, "k": k} for e, k in (("bomb_planted", "plant"), ("bomb_defused", "defuse"), ("bomb_exploded", "boom")) for r in _rows(p, bor, e, ["team_num"], W)]
    except DemoXato:
        raise
    except BaseException as e:  # Rust panic ham shu yerga tushadi (PanicException)
        if isinstance(e, (KeyboardInterrupt, SystemExit, MemoryError)):
            raise
        raise DemoXato("broken", f"{type(e).__name__}: {str(e)[:300]}") from e

    ok = lambda r: r["tick"] >= begin and not r.get("is_warmup_period")
    rounds, forfeit, go = [], 0, None
    winner = lambda w: {"T": 2, "CT": 3}.get(w, w) if not isinstance(w, float) else int(w)
    for r in sorted([(x["tick"], 0, x) for x in gos if ok(x)] + [(x["tick"], 1, x) for x in ends if ok(x)], key=lambda x: x[:2]):
        if r[1] == 0:
            go = r[0]
        elif winner(r[2].get("winner")) in (2, 3):
            w = winner(r[2]["winner"])
            if go is not None:
                rounds.append(Raund(len(rounds) + 1, go, r[0], w, int(r[2].get("reason") or 0)))
                go = None
            elif rounds:
                forfeit = w  # taslim bo'lish: raund o'ynalmaydi, hisobga qo'shiladi
    if not rounds:
        raise DemoXato("no_rounds")
    for i, r in enumerate(rounds):
        r.stop = min(rounds[i + 1].start - 1, r.end + TICK * 7) if i + 1 < len(rounds) else r.end + TICK * 5

    names = {}
    for r in death + hurt + fire:
        for k in ("user", "attacker"):
            if r.get(f"{k}_steamid") and r.get(f"{k}_name"):
                names[str(r[f"{k}_steamid"])] = r[f"{k}_name"]
    try:
        df = p.parse_ticks(["team_num"], ticks=[r.start + 32 for r in rounds])
    except BaseException as e:
        raise DemoXato("unsupported", str(e)[:300]) from e
    by = {r.start + 32: r for r in rounds}
    for t in df.to_dict("records"):
        sid, team = str(t.get("steamid")), _v(t.get("team_num"))
        if team in (2, 3) and sid not in ("0", "None"):
            by[t["tick"]].side[sid] = int(team)
            names.setdefault(sid, t.get("name") or "?")

    num = lambda x: int(x) if x is not None else None
    sid = lambda r, k: str(r[f"{k}_steamid"]) if r.get(f"{k}_steamid") else None
    F = lambda rows: sorted((r for r in rows if ok(r)), key=lambda r: r["tick"])
    clean = lambda w: str(w or "").removeprefix("weapon_")
    return Oyin(
        map=h.get("map_name", "?"), patch=str(h.get("patch_version", "")), names=names, rounds=rounds, forfeit=forfeit,
        kills=[dict(t=r["tick"], a=sid(r, "attacker"), u=sid(r, "user"), s=sid(r, "assister"), at=num(r.get("attacker_team_num")), ut=num(r.get("user_team_num")), w=clean(r["weapon"]), hs=bool(r["headshot"]), wb=(r.get("penetrated") or 0) > 0, ns=bool(r.get("noscope")), sm=bool(r.get("thrusmoke")), bl=bool(r.get("attackerblind")), af=bool(r.get("assistedflash")), d=round(r.get("distance") or 0, 1)) for r in F(death)],
        hurts=[dict(t=r["tick"], a=sid(r, "attacker"), u=sid(r, "user"), at=num(r.get("attacker_team_num")), ut=num(r.get("user_team_num")), dmg=min(100, r.get("dmg_health") or 0), w=clean(r["weapon"])) for r in F(hurt)],
        fires=[dict(t=r["tick"], u=sid(r, "user"), w=clean(r["weapon"])) for r in F(fire)],
        blinds=[dict(t=r["tick"], a=sid(r, "attacker"), u=sid(r, "user"), at=num(r.get("attacker_team_num")), ut=num(r.get("user_team_num")), sec=round(r.get("blind_duration") or 0, 2)) for r in F(blind)],
        bomb=[dict(t=r["tick"], k=r["k"], u=sid(r, "user"), ut=num(r.get("user_team_num"))) for r in F(bomb)],
        mvps=[dict(t=r["tick"], u=sid(r, "user")) for r in F(mvp)],
    )
