"""Statistika va momentlar. Har bir ko'rsatkichning usuli USUL lug'atida; aniqlab bo'lmaydigani None."""
from collections import Counter

from .oqish import NADES, TICK, Oyin

SNIPER = {"awp", "ssg08", "scar20", "g3sg1"}
AUTO = {"ak47", "m4a1", "m4a1_silencer", "famas", "galilar", "aug", "sg556", "mac10", "mp9", "mp7", "mp5sd", "ump45", "p90", "bizon", "m249", "negev", "cz75a"}
FIREDMG = {"inferno", "molotov", "incgrenade"}
BURST = TICK * 0.4  # shundan uzoq tanaffus yangi otish hisoblanadi
knife = lambda w: "knife" in w or "bayonet" in w
gun = lambda w: w not in NADES and w not in FIREDMG and not knife(w) and w not in ("c4", "world", "taser", "planted_c4", "")

# kalit: (bo'lim, nom, usul)
USUL = {
    "k": ("general", "Kills", "Raqibni o'ldirish. Sherigi va o'zini o'ldirish kirmaydi."),
    "d": ("general", "Deaths", "Raund davomidagi hamma o'limlar."),
    "a": ("general", "Assists", "Demo yozgan yordamlar, flash yordami ham kiradi."),
    "kd": ("general", "K/D", "Kills / Deaths. O'lim bo'lmasa, killar soni."),
    "kpr": ("general", "Kills per Round", "Kills / raundlar."),
    "adr": ("general", "ADR", "Raqibga yetkazilgan zarar / raundlar. Bir raqibga raundda 100 dan ortig'i sanalmaydi."),
    "rounds": ("general", "Rounds Played", "O'yinchi jamoada bo'lgan raundlar."),
    "round_wr": ("general", "Round Win Rate", "Jamoasi yutgan raundlar foizi."),
    "kast": ("general", "KAST", "Kill, assist, omon qolish yoki 5 soniyada qasosi olingan raundlar foizi."),
    "rating": ("general", "Rating", "Ochiq regressiya formulasi (HLTV 2.0 ga yaqinlashtirilgan). Rasmiy HLTV raqami emas."),
    "hltv21": ("general", "HLTV 2.1", None),
    "hsp": ("aim", "Headshot %", "Boshga killar / hamma killar."),
    "hs": ("aim", "Headshot Kills", "Boshga otilgan killar."),
    "shots": ("aim", "Shots Fired", "O'q otishlar, granata va pichoqsiz."),
    "hits": ("aim", "Shots Hit", "Raqibga tekkan o'qlar: otish bilan bir vaqtda (4 tik ichida) zarar yozilgan."),
    "acc": ("aim", "Accuracy", "Shots Hit / Shots Fired."),
    "first_acc": ("aim", "First Bullet Accuracy", "0.4 soniya tanaffusdan keyingi birinchi o'qning tegishi."),
    "spray_acc": ("aim", "Spray Accuracy", "Avtomat qurolda ketma-ket 4-o'qdan boshlab tegish foizi."),
    "fk": ("duels", "Opening Kills", "Raunddagi birinchi kill."),
    "fd": ("duels", "Opening Deaths", "Raunddagi birinchi o'lim."),
    "open_wr": ("duels", "Opening Duel Win Rate", "Opening Kills / (Opening Kills + Opening Deaths)."),
    "duels_won": ("duels", "Duels Won", "Raqibni o'ldirgan duellar."),
    "duels_lost": ("duels", "Duels Lost", "Raqib qo'lida o'lgan duellar."),
    "trades": ("duels", "Trade Kills", "Sherigini o'ldirgan raqibni 5 soniyada o'ldirish."),
    "traded": ("duels", "Traded Deaths", "O'limidan keyin 5 soniyada qasosi olingan."),
    "reaction": ("reaction", "Reaction Time", None),
    "ttd": ("reaction", "Time to Damage", None),
    "acc_spotted": ("reaction", "Accuracy When Spotted", None),
    "ttk": ("reaction", "Time to Kill", "Raqibga birinchi zarardan killgacha o'rtacha vaqt (ms). Bitta o'qda o'ldirish 0 hisoblanadi, 5 soniyadan uzuni kirmaydi."),
    "m2": ("multi", "2K", "Raundda 2 ta kill."), "m3": ("multi", "3K", "Raundda 3 ta kill."), "m4": ("multi", "4K", "Raundda 4 ta kill."), "m5": ("multi", "Ace", "Raundda 5 ta kill."),
    "multi_freq": ("multi", "Multi-kill Frequency", "2 va undan ko'p kill qilingan raundlar foizi."),
    "flash_assists": ("utility", "Flash Assists", "O'zi ko'r qilgan raqibni sherigi o'ldirgan."),
    "flashed": ("utility", "Enemies Flashed", "Ko'r bo'lgan raqiblar soni (demo yozgan har holat)."),
    "blind_sec": ("utility", "Enemy Blind Time", "Raqiblar ko'r bo'lgan jami soniya."),
    "util_dmg": ("utility", "Utility Damage", "Granata va olov yetkazgan zarar."),
    "molotov_dmg": ("utility", "Molotov Damage", "Faqat olov zarari."),
    "nades": ("utility", "Grenades Used", "Tashlangan hamma granatalar."),
    "smokes": ("utility", "Smoke Usage", "Tashlangan tutunlar."),
    **{f"c{i}": ("clutch", f"1v{i}", f"Yolg'iz qolib, {i} raqibga qarshi yutilgan / uringan raundlar.") for i in range(1, 6)},
    "clutch_wr": ("clutch", "Clutch Success Rate", "Yutilgan clutchlar / hamma clutchlar."),
    "plants": ("bomb", "Bomb Plants", "Qo'yilgan bombalar."),
    "defuses": ("bomb", "Bomb Defuses", "Zararsizlantirilgan bombalar."),
    "mvp": ("bomb", "MVP Count", "Demo yozgan raund MVP lari."),
    "obj_wr": ("bomb", "Objective Success", "O'zi bomba qo'ygan yoki zararsizlantirgan raundlardan yutilgani."),
}
SABAB = {"hltv21": "HLTV 2.1 formulasi ochiq e'lon qilinmagan.", "reaction": "Raqib qachon ko'ringani hozircha aniqlanmaydi.", "ttd": "Raqib qachon ko'ringani hozircha aniqlanmaydi.", "acc_spotted": "Raqib qachon ko'ringani hozircha aniqlanmaydi."}

real = lambda e: bool(e["a"] and e["u"] and e["a"] != e["u"] and e["at"] != e["ut"])
pct = lambda a, b: round(a / b * 100, 1) if b else None


def _clutch(r, K, p):
    """Yolg'iz qolgan payt: {vs, t, won} yoki None."""
    my, alive, found = r.side.get(p), set(r.side), None
    for e in K:
        if e["t"] > r.end:
            break
        alive.discard(e["u"])
        if p not in alive:
            break
        foes = sum(r.side[x] != my for x in alive)
        if found is None and foes and not any(x != p and r.side[x] == my for x in alive):
            found = {"vs": min(5, foes), "t": e["t"]}
    return found and {**found, "won": r.winner == my}


def _shots(o: Oyin, p):
    """Har o'q: tegdimi va ketma-ketlikda nechanchi."""
    hurts, L, prev, n = {}, [], None, 0
    for h in o.hurts:
        if h["a"] == p and h["at"] != h["ut"] and gun(h["w"]):
            hurts.setdefault(h["t"], 0)
    T = sorted(hurts)
    used, j = set(), 0
    for f in o.fires:
        if f["u"] != p or not gun(f["w"]):
            continue
        n = n + 1 if prev and prev["w"] == f["w"] and f["t"] - prev["t"] <= BURST else 1
        while j < len(T) and T[j] < f["t"]:
            j += 1
        hit = next((t for t in T[j:j + 3] if t - f["t"] <= 4 and t not in used), None)
        if hit is not None:
            used.add(hit)
        L.append({"t": f["t"], "w": f["w"], "n": n, "hit": hit is not None})
        prev = f
    return L


def hisobla(o: Oyin) -> dict:
    P = sorted({s for r in o.rounds for s in r.side})
    RK = {r.n: [e for e in o.kills if r.start <= e["t"] <= r.stop] for r in o.rounds}
    ichida = lambda L: [(r, e) for r in o.rounds for e in L if r.start <= e["t"] <= r.stop]
    H, B, BM, F = ichida(o.hurts), ichida(o.blinds), ichida(o.bomb), ichida(o.fires)
    o.fires = [e for _, e in F]
    mvps = Counter(m["u"] for m in o.mvps)
    first = o.rounds[0].side
    team = {}  # A: birinchi raundda T
    for p in P:
        r = next(r for r in o.rounds if p in r.side)
        mates = [q for q in first if q in r.side and r.side[q] == r.side[p]]
        team[p] = "A" if (first[p] if p in first else first[mates[0]] if mates else r.side[p]) == 2 else "B"
    winT = lambda r, w: next((team[q] for q, s in r.side.items() if s == w), None)
    score = Counter(winT(r, r.winner) for r in o.rounds)
    if o.forfeit:
        score[winT(o.rounds[-1], o.forfeit)] += 1

    out, moments = {}, []
    for p in P:
        s = {k: 0 for k in ("k", "d", "a", "hs", "fk", "fd", "duels_lost", "trades", "traded", "m2", "m3", "m4", "m5", "flash_assists", "won")}
        kastN = dmg = 0
        cw, ct, weapons, ttk = Counter(), Counter(), Counter(), []
        shots = _shots(o, p)
        R = [r for r in o.rounds if p in r.side]
        for r in R:
            K = RK[r.n]
            RL = [e for e in K if real(e)]
            my = [e for e in RL if e["a"] == p]
            die = next((e for e in K if e["u"] == p), None)
            s["won"] += r.winner == r.side[p]
            s["k"] += len(my); s["hs"] += sum(e["hs"] for e in my); s["d"] += die is not None
            s["a"] += sum(e["s"] == p and e["a"] != p for e in K); s["flash_assists"] += sum(e["s"] == p and e["af"] for e in K)
            if RL:
                s["fk"] += RL[0]["a"] == p; s["fd"] += RL[0]["u"] == p
            if len(my) > 1:
                s[f"m{min(5, len(my))}"] += 1
            left = {}
            for q, e in H:
                if q is r and e["a"] == p and e["at"] != e["ut"]:
                    had = left.get(e["u"], (100, e["t"]))
                    x = min(had[0], e["dmg"]); left[e["u"]] = (had[0] - x, had[1]); dmg += x
            for e in my:
                weapons[e["w"]] += 1
                if e["u"] in left and 0 <= e["t"] - left[e["u"]][1] <= TICK * 5:
                    ttk.append((e["t"] - left[e["u"]][1]) / TICK * 1000)
                s["trades"] += any(x["a"] == e["u"] and x["ut"] == e["at"] and x["u"] != p and 0 <= e["t"] - x["t"] <= TICK * 5 for x in K)
            traded = bool(die and any(x["u"] == die["a"] and x["at"] == die["ut"] and 0 <= x["t"] - die["t"] <= TICK * 5 for x in K))
            s["traded"] += traded; s["duels_lost"] += bool(die and real(die))
            kastN += bool(my or any(e["s"] == p and e["a"] != p for e in K) or not die or die["t"] > r.end or traded)
            c = _clutch(r, K, p)
            if c:
                ct[c["vs"]] += 1; cw[c["vs"]] += c["won"]
            m = _moment(o, r, p, my, c, [b for q, b in BM if q is r], shots, K)
            if m:
                moments.append(m)
        n = len(R)
        ub = lambda ws: sum(e["dmg"] for _, e in H if e["a"] == p and e["at"] != e["ut"] and e["w"] in ws)
        hits = lambda L: pct(sum(x["hit"] for x in L), len(L))
        thrown = Counter(NADES[e["w"]] for _, e in F if e["u"] == p and e["w"] in NADES)
        fl = [e for _, e in B if e["a"] == p and e["at"] != e["ut"]]
        obj = [(r, e) for r, e in BM if e["u"] == p and e["k"] in ("plant", "defuse")]
        kpr, dpr, apr, kast, adr = s["k"] / n, s["d"] / n, s["a"] / n, kastN / n * 100, dmg / n
        won = s.pop("won")
        s |= dict(
            kd=round(s["k"] / s["d"], 2) if s["d"] else float(s["k"]), kpr=round(kpr, 2), adr=round(adr, 1), rounds=n, round_wr=pct(won, n), kast=round(kast, 1),
            rating=round(max(0, .0073 * kast + .3591 * kpr - .5329 * dpr + .2372 * (2.13 * kpr + .42 * apr - .41) + .0032 * adr + .1587), 2),
            hsp=pct(s["hs"], s["k"]), shots=len(shots), hits=sum(x["hit"] for x in shots), acc=hits(shots), first_acc=hits([x for x in shots if x["n"] == 1]), spray_acc=hits([x for x in shots if x["n"] >= 4 and x["w"] in AUTO]),
            open_wr=pct(s["fk"], s["fk"] + s["fd"]), duels_won=s["k"], ttk=round(sum(ttk) / len(ttk)) if ttk else None, multi_freq=pct(sum(s[f"m{i}"] for i in range(2, 6)), n),
            flashed=len(fl), blind_sec=round(sum(e["sec"] for e in fl), 1), util_dmg=ub(FIREDMG | {"hegrenade"}), molotov_dmg=ub(FIREDMG), nades=sum(thrown.values()), smokes=thrown["smoke"],
            **{f"c{i}": f"{cw[i]}/{ct[i]}" for i in range(1, 6)}, clutch_wr=pct(sum(cw.values()), sum(ct.values())),
            plants=sum(e["k"] == "plant" for _, e in obj), defuses=sum(e["k"] == "defuse" for _, e in obj), mvp=mvps[p], obj_wr=pct(sum(r.winner == r.side[p] for r, _ in obj), len(obj)),
            hltv21=None, reaction=None, ttd=None, acc_spotted=None,
        )
        out[p] = {"steamid": p, "name": o.names.get(p, "?"), "team": team[p], "stats": s, "weapons": dict(weapons.most_common())}

    duels = Counter((e["a"], e["u"]) for r in o.rounds for e in RK[r.n] if real(e))
    sec = lambda r, t: round((t - r.start) / TICK, 1)
    return {
        "map": o.map, "patch": o.patch, "duration": round((o.rounds[-1].end - o.rounds[0].start) / TICK), "score": {"A": score["A"], "B": score["B"]}, "forfeit": bool(o.forfeit),
        "players": sorted(out.values(), key=lambda x: (x["team"], -x["stats"]["rating"])),
        "rounds": [{"n": r.n, "start_tick": r.start, "end_tick": r.end, "winner": "CT" if r.winner == 3 else "T", "team": winT(r, r.winner), "reason": r.reason, "sec": sec(r, r.end), "mvp": next((m["u"] for m in o.mvps if r.start <= m["t"] <= r.stop), None),
                    "bomb": [{"sec": sec(r, b["t"]), "kind": b["k"], "player": b["u"]} for q, b in BM if q is r],
                    "kills": [{"sec": sec(r, e["t"]), "tick": e["t"], "killer": e["a"], "victim": e["u"], "assister": e["s"], "weapon": e["w"], "hs": e["hs"], "wallbang": e["wb"], "noscope": e["ns"] and e["w"] in SNIPER, "smoke": e["sm"], "blind": e["bl"], "distance": e["d"], "collateral": _col(e, RK[r.n])} for e in RK[r.n]]} for r in o.rounds],
        "duels": [{"killer": a, "victim": u, "n": n} for (a, u), n in duels.items()],
        "highlights": sorted(moments, key=lambda m: -m["score"]),
    }


_col = lambda e, K: gun(e["w"]) and sum(x["t"] == e["t"] and x["a"] == e["a"] and x["w"] == e["w"] and real(x) for x in K) > 1


def _moment(o, r, p, my, c, bomb, shots, K):
    """Raunddagi moment. Belgilar faqat voqealardan chiqadi."""
    ninja = next((b for b in bomb if b["k"] == "defuse" and b["u"] == p and any(s != r.side[p] and not any(e["u"] == q and e["t"] <= b["t"] for e in K) for q, s in r.side.items())), None)
    hold = c if c and c["won"] and (any(e["t"] >= c["t"] for e in my) or ninja) else None
    tags = []
    if len(my) >= 2:
        tags.append({2: "2k", 3: "3k", 4: "4k"}.get(len(my), "ace"))
    if hold:
        tags.append(f"clutch_1v{hold['vs']}")
    if ninja:
        tags.append("ninja_defuse")
    if any(knife(e["w"]) for e in my): tags.append("knife")
    if any(e["wb"] for e in my): tags.append("wallbang")
    if any(e["ns"] and e["w"] in SNIPER for e in my): tags.append("noscope")
    if any(_col(e, my) for e in my): tags.append("collateral")
    for a, b in zip(my, my[1:]):  # bitta uzluksiz otishda ikki raqib
        q = [x for x in shots if a["t"] - 4 <= x["t"] <= b["t"]]
        if a["w"] == b["w"] and a["w"] in AUTO and a["t"] < b["t"] and len(q) >= 3 and all(x["n"] > 1 for x in q[1:]) and b["t"] - q[-1]["t"] <= 4:
            tags.append("spray_transfer")
            break
    if not tags:
        return None
    pts = {"2k": 26, "3k": 55, "4k": 90, "ace": 140, "knife": 40, "wallbang": 12, "noscope": 25, "collateral": 35, "spray_transfer": 20, "ninja_defuse": 45}
    T = [e["t"] for e in my] + ([ninja["t"]] if ninja else [])
    return {"player": p, "round": r.n, "tags": tags, "kills": len(my), "headshots": sum(e["hs"] for e in my), "weapons": list(dict.fromkeys(e["w"] for e in my)), "start_tick": max(r.start, min(T) - TICK * 4), "end_tick": min(r.stop, max(T) + TICK * 2), "score": sum(pts.get(t, 0) for t in tags) + (hold["vs"] * 18 if hold else 0) + 3 * sum(e["hs"] for e in my)}
