"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api, ApiError, mapName, type Full, type Metric, type Player, type Stat } from "@/lib/api";
import { useT, type Key } from "@/lib/i18n";

const TABS = ["board", "rounds", "duels", "moments", "player"] as const;
const COLS: [string, string][] = [["k", "K"], ["d", "D"], ["a", "A"], ["adr", "ADR"], ["hsp", "HS%"], ["kast", "KAST"], ["mvp", "MVP"], ["rating", "Rating"]];
const PCT = new Set(["round_wr", "kast", "hsp", "acc", "first_acc", "spray_acc", "open_wr", "multi_freq", "clutch_wr", "obj_wr"]);
const TAG: Record<string, string> = { "2k": "2K", "3k": "3K", "4k": "4K", ace: "ACE", ninja_defuse: "Ninja defuse", knife: "Knife", wallbang: "Wallbang", noscope: "Noscope", collateral: "Collateral", spray_transfer: "Spray transfer" };
const tag = (x: string) => TAG[x] ?? x.replace("clutch_", "Clutch ");
const vaqt = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const show = (k: string, v: Stat | undefined) => (v == null ? "–" : PCT.has(k) ? `${v}%` : k === "ttk" ? `${v} ms` : k === "blind_sec" ? `${v} s` : String(v));

export default function MatchPage() {
  const { id } = useParams<{ id: string }>(), router = useRouter(), { t, err } = useT();
  const [m, setM] = useState<Full | null>(null), [xato, setXato] = useState(""), [tab, setTab] = useState<(typeof TABS)[number]>("board"), [who, setWho] = useState("");
  const load = useCallback(() => api<Full>(`/matches/${id}`).then((x) => { setM(x); setXato(""); }).catch((e) => setXato(e instanceof ApiError ? e.code : "unavailable")), [id]);
  useEffect(() => { load(); }, [load]);
  const pend = m?.status === "queued" || m?.status === "parsing";
  useEffect(() => { if (!pend) return; const i = setInterval(load, 2000); return () => clearInterval(i); }, [pend, load]);
  const act = (f: Promise<unknown>, then: () => void) => f.then(then).catch((e) => setXato(e instanceof ApiError ? e.code : "unavailable"));
  const name = (s: string | null) => m?.players.find((p) => p.steamid === s)?.name ?? "?";
  const team = (s: string | null) => m?.players.find((p) => p.steamid === s)?.team;
  const P = m?.players.find((p) => p.steamid === who) ?? m?.players[0];
  return (
    <main className="mx-auto max-w-5xl px-4 pb-16">
      <Link href="/" className="inline-flex min-h-12 items-center text-dim underline">{t("back")}</Link>
      {xato && <p role="alert" className="mb-4 border-l-4 border-hit bg-panel px-4 py-3">{err(xato)}</p>}
      {!m ? !xato && <p className="py-10 text-dim">{t("loading")}</p> : m.status !== "ready" ? (
        <section className="py-8"><h1 className="break-words text-2xl">{m.filename}</h1><p role="status" className="mt-3 text-lg">{t(m.status)}</p><p className="mt-1 text-dim">{m.error ? err(m.error) : t("bg")}</p>
          {m.status === "failed" && <button className="btn mt-5" onClick={() => act(api(`/matches/${id}/retry`, "POST"), load)}>{t("retry")}</button>}</section>
      ) : (<>
        <header className="flex flex-wrap items-end justify-between gap-x-6 gap-y-1 pb-5"><h1 className="text-4xl">{mapName(m.map)}</h1>
          <p className="font-head text-4xl font-semibold"><span className="text-t">{m.score!.A}</span><span className="text-dim">:</span><span className="text-ct">{m.score!.B}</span></p>
          <p className="w-full text-dim">{Math.round((m.duration ?? 0) / 60)} {t("min")}{m.result && `, ${t(m.result)}`}{m.forfeit && `. ${t("forfeit")}`}</p></header>
        <nav role="tablist" className="-mx-4 flex overflow-x-auto border-b border-line px-4">{TABS.map((x) => <button key={x} role="tab" aria-selected={tab === x} onClick={() => setTab(x)} className={`min-h-12 shrink-0 border-b-2 px-4 font-medium ${tab === x ? "border-text" : "border-transparent text-dim"}`}>{t(`tab_${x}`)}</button>)}</nav>
        <div className="pt-5">
          {tab === "board" && <Board m={m} pick={(s) => { setWho(s); setTab("player"); }} />}
          {tab === "rounds" && <Rounds m={m} name={name} team={team} />}
          {tab === "duels" && <Duels m={m} />}
          {tab === "moments" && (m.highlights.length ? <ul className="border-t border-line">{m.highlights.map((h) => <li key={h.id} className="border-b border-line py-3"><b className="font-head text-xl font-medium">{h.tags.map(tag).join(", ")}</b><span className="block"><span className={team(h.steamid) === "A" ? "text-t" : "text-ct"}>{name(h.steamid)}</span>, {t("round")} {h.round}</span><span className="block text-sm text-dim">{h.kills} {t("kills")}{h.weapons.length > 0 && `: ${h.weapons.join(", ")}`}</span></li>)}</ul> : <p className="text-dim">{t("noMoments")}</p>)}
          {tab === "player" && P && <Profile m={m} p={P} set={setWho} />}
        </div>
      </>)}
      {m && <button className="mt-12 min-h-11 text-hit underline" onClick={() => { if (confirm(t("delAsk"))) act(api(`/matches/${id}`, "DELETE"), () => router.push("/")); }}>{t("del")}</button>}
    </main>
  );
}

function Board({ m, pick }: { m: Full; pick: (s: string) => void }) {
  const { t } = useT(), [s, setS] = useState<{ k: string; dir: 1 | -1 }>({ k: "rating", dir: -1 });
  const val = (p: Player) => (p.stats[s.k] as number | null) ?? -1;
  return (<><p className="mb-3 text-sm text-dim">{t("sortHint")}</p>{(["A", "B"] as const).map((x) => (
    <section key={x} className="mb-8"><h2 className={`text-xl ${x === "A" ? "text-t" : "text-ct"}`}>{t("team")} {x}: {m.score![x]}</h2>
      <div className="-mx-4 overflow-x-auto px-4"><table className="w-full min-w-[620px] text-right"><thead><tr className="border-b border-line text-sm text-dim"><th className="sticky left-0 bg-bg text-left font-medium">{t("player")}</th>{COLS.map(([k, n]) => <th key={k} aria-sort={s.k === k ? (s.dir < 0 ? "descending" : "ascending") : undefined} className="font-medium"><button className={`min-h-11 w-full px-2 text-right ${s.k === k ? "text-text underline" : ""}`} onClick={() => setS({ k, dir: s.k === k ? (-s.dir as 1 | -1) : -1 })}>{n}</button></th>)}</tr></thead>
        <tbody>{m.players.filter((p) => p.team === x).sort((a, b) => (val(a) - val(b)) * s.dir).map((p) => <tr key={p.steamid} className="border-b border-line/60"><td className="sticky left-0 max-w-36 bg-bg text-left"><button onClick={() => pick(p.steamid)} className="min-h-11 w-full truncate text-left underline decoration-line underline-offset-4">{p.name}</button></td>{COLS.map(([k]) => <td key={k} className={`px-2 ${k === s.k ? "font-semibold" : ""}`}>{show(k, p.stats[k])}</td>)}</tr>)}</tbody></table></div>
    </section>))}</>);
}

function Rounds({ m, name, team }: { m: Full; name: (s: string | null) => string; team: (s: string | null) => string | undefined }) {
  const { t } = useT(), [n, setN] = useState(1), r = m.rounds!.find((x) => x.n === n)!;
  const N = ({ s }: { s: string | null }) => <span className={team(s) === "A" ? "text-t" : "text-ct"}>{name(s)}</span>;
  const E = [...r.kills.map((k) => ({ sec: k.sec, k, b: null })), ...r.bomb.map((b) => ({ sec: b.sec, k: null, b }))].sort((a, b) => a.sec - b.sec);
  return (<>
    <div className="flex flex-wrap gap-2">{m.rounds!.map((x) => <button key={x.n} aria-pressed={x.n === n} onClick={() => setN(x.n)} className={`min-h-11 min-w-11 rounded-md border border-line border-b-4 px-2 ${x.team === "A" ? "border-b-t" : "border-b-ct"} ${x.n === n ? "bg-text text-ink" : ""}`}>{x.n}</button>)}</div>
    <h2 className="mt-5 text-2xl">{t("round")} {n}: {t("team")} {r.team} ({r.winner})</h2>{r.mvp && <p className="text-dim">MVP: {name(r.mvp)}</p>}
    {!r.kills.length && <p className="mt-3 text-dim">{t("noKills")}</p>}
    <ol className="mt-3 border-t border-line">{E.map(({ sec, k, b }, i) => <li key={i} className="grid grid-cols-[3rem_1fr] gap-2 border-b border-line/60 py-2.5"><time className="text-dim">{vaqt(sec)}</time>
      {k ? <span className="min-w-0 break-words">{k.killer && k.killer !== k.victim ? <N s={k.killer} /> : <span className="text-dim">{t("suicide")}</span>} <b className="font-medium">{k.weapon}</b> <N s={k.victim} /><span className="block text-sm text-dim">{[...(["hs", "wallbang", "noscope", "smoke", "blind", "collateral"] as const).filter((x) => k[x]).map((x) => t(x)), k.killer !== k.victim && k.distance ? `${k.distance} m` : ""].filter(Boolean).join(", ")}</span></span>
        : <span className="font-medium">{t(b!.kind)}{b!.player && b!.kind !== "boom" && <>: <N s={b!.player} /></>}</span>}</li>)}</ol>
  </>);
}

function Duels({ m }: { m: Full }) {
  const { t } = useT(), D = new Map(m.duels!.map((d) => [d.killer + d.victim, d.n])), g = (a: Player, b: Player) => D.get(a.steamid + b.steamid) ?? 0;
  return (<><p className="mb-3 text-sm text-dim">{t("duelsHint")}</p>{(["A", "B"] as const).map((x) => { const R = m.players.filter((p) => p.team === x), V = m.players.filter((p) => p.team !== x); return (
    <div key={x} className="-mx-4 mb-8 overflow-x-auto px-4"><table className="w-full min-w-[560px]"><thead><tr className="border-b border-line text-sm"><th className={`sticky left-0 bg-bg py-2 text-left ${x === "A" ? "text-t" : "text-ct"}`}>{t("team")} {x}</th>{V.map((v) => <th key={v.steamid} className="max-w-24 truncate px-2 font-medium text-dim">{v.name}</th>)}</tr></thead>
      <tbody>{R.map((p) => <tr key={p.steamid} className="border-b border-line/60"><td className="sticky left-0 max-w-32 truncate bg-bg py-3 pr-2">{p.name}</td>{V.map((v) => { const a = g(p, v), b = g(v, p); return <td key={v.steamid} className={`text-center ${a > b ? "font-bold" : a < b ? "text-dim" : ""}`}>{a}:{b}</td>; })}</tr>)}</tbody></table></div>); })}</>);
}

function Profile({ m, p, set }: { m: Full; p: Player; set: (s: string) => void }) {
  const { t } = useT(), [M, setMet] = useState<Metric[]>([]);
  useEffect(() => { api<Metric[]>("/metrics").then(setMet).catch(() => {}); }, []);
  return (<>
    <select aria-label={t("player")} value={p.steamid} onChange={(e) => set(e.target.value)} className="field max-w-md">{m.players.map((x) => <option key={x.steamid} value={x.steamid}>{x.name}</option>)}</select>
    <div className="mt-6 grid gap-x-10 gap-y-8 md:grid-cols-2">{[...new Set(M.map((x) => x.group))].map((g) => <section key={g}><h2 className="text-xl">{t(`g_${g}` as Key)}</h2>{M.filter((x) => x.group === g).map((x) => <details key={x.key} className="border-b border-line/60"><summary className="flex min-h-11 cursor-pointer items-center justify-between gap-4"><span className="text-dim">{x.name}</span><b className="text-right font-medium">{p.stats[x.key] == null ? <span className="font-normal text-dim">{t("na")}</span> : show(x.key, p.stats[x.key])}</b></summary><p lang="uz" className="pb-3 text-sm">{x.unavailable ?? x.method}</p></details>)}</section>)}
      <section><h2 className="text-xl">{t("weapons")}</h2>{Object.entries(p.weapons).map(([w, n]) => <p key={w} className="flex min-h-11 items-center justify-between border-b border-line/60"><span className="text-dim">{w}</span><b className="font-medium">{n}</b></p>)}</section></div>
  </>);
}
