"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { api, ApiError, mapName, upload, type Me, type Short } from "@/lib/api";
import { LANGS, useT, type Lang } from "@/lib/i18n";

const code = (e: unknown) => (e instanceof ApiError ? e.code : "unavailable");

export default function Home() {
  const { t, err } = useT();
  const [me, setMe] = useState<Me | null | undefined>(undefined), [xato, setXato] = useState("");
  const load = useCallback(() => api<Me>("/auth/me").then(setMe).catch((e) => { setMe(null); if (code(e) !== "auth_required") setXato(code(e)); }), []);
  useEffect(() => {
    const q = new URLSearchParams(location.search).get("xato");
    if (q) { setXato(q); history.replaceState(null, "", "/"); }
    load();
  }, [load]);
  return (
    <main className="mx-auto max-w-5xl px-4 pb-16">
      <header className="flex items-center justify-between gap-3 py-4"><span className="font-head text-lg font-semibold">CS2 ANALYTICS UZ</span><LangPick /></header>
      {xato && <p role="alert" className="mb-4 border-l-4 border-hit bg-panel px-4 py-3">{err(xato)}</p>}
      {me === undefined ? <p className="py-10 text-dim">{t("loading")}</p> : me ? <Matches me={me} /> : <Enter done={() => { setXato(""); load(); }} />}
    </main>
  );
}

function LangPick() {
  const { lang, set } = useT();
  return <select aria-label="Til / Язык / Language" value={lang} onChange={(e) => set(e.target.value as Lang)} className="min-h-11 rounded-md border border-line bg-bg px-3">{LANGS.map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select>;
}

function Enter({ done }: { done: () => void }) {
  const { t, err } = useT();
  const [mail, setMail] = useState(false), [yangi, setYangi] = useState(false), [msg, setMsg] = useState(""), [busy, setBusy] = useState(false);
  useEffect(() => { api<{ email: boolean }>("/auth/providers").then((p) => setMail(p.email)).catch(() => {}); }, []);
  const send = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault(); setBusy(true); setMsg("");
    try {
      await api(yangi ? "/auth/register" : "/auth/login", "POST", Object.fromEntries(new FormData(e.currentTarget)));
      if (yangi) setMsg(t("mailSent")); else done();
    } catch (x) { setMsg(err(code(x))); }
    setBusy(false);
  };
  return (
    <div className="grid gap-10 py-8 md:grid-cols-2 md:py-20">
      <div><h1 className="text-5xl leading-tight">CS2 ANALYTICS UZ</h1><p className="mt-4 max-w-prose text-lg text-dim">{t("lead")}</p></div>
      <div className="max-w-md">
        <a href="/api/auth/steam" className="btn btn-main w-full">{t("steamIn")}</a>
        <p className="mt-2 text-sm text-dim">{t("steamNote")}</p>
        {mail && <form onSubmit={send} className="mt-8 grid gap-3 border-t border-line pt-6">
          <h2 className="text-2xl">{t(yangi ? "emailUp" : "emailIn")}</h2>
          {yangi && <label>{t("name")}<input name="name" required maxLength={60} autoComplete="nickname" className="field mt-1" /></label>}
          <label>{t("email")}<input name="email" type="email" required autoComplete="email" className="field mt-1" /></label>
          <label>{t("pass")}<input name="password" type="password" required minLength={yangi ? 10 : 1} autoComplete={yangi ? "new-password" : "current-password"} className="field mt-1" />{yangi && <span className="text-sm text-dim">{t("passNote")}</span>}</label>
          <button disabled={busy} className="btn">{t(yangi ? "emailUp" : "enter")}</button>
          {msg && <p role="status">{msg}</p>}
          <button type="button" className="min-h-11 text-left text-dim underline" onClick={() => { setYangi(!yangi); setMsg(""); }}>{t(yangi ? "haveAcc" : "noAcc")}</button>
        </form>}
      </div>
    </div>
  );
}

function Matches({ me }: { me: Me }) {
  const { t, err, lang } = useT();
  const [d, setD] = useState<{ total: number; items: Short[] } | null>(null), [n, setN] = useState(20), [up, setUp] = useState<number | null>(null), [msg, setMsg] = useState("");
  const inp = useRef<HTMLInputElement>(null);
  const load = useCallback(() => api<{ total: number; items: Short[] }>(`/matches?limit=${n}`).then(setD).catch((e) => setMsg(err(code(e)))), [n]); // eslint-disable-line
  useEffect(() => { load(); }, [load]);
  const pend = d?.items.some((m) => m.status === "queued" || m.status === "parsing");
  useEffect(() => { if (!pend) return; const i = setInterval(load, 2000); return () => clearInterval(i); }, [pend, load]);
  const send = async (f?: File) => {
    if (!f) return;
    setMsg(""); setUp(0);
    try { const r = await upload(f, setUp); if (r.duplicate) setMsg(t("duplicate")); } catch (e) { setMsg(err(code(e))); }
    setUp(null); if (inp.current) inp.current.value = ""; load();
  };
  return (
    <>
      <section className="flex flex-wrap items-center gap-4 border-b border-line pb-5">
        {me.avatar && <img src={me.avatar} alt="" width={56} height={56} className="rounded-md" />}
        <div className="min-w-0 flex-1"><h1 className="truncate text-2xl">{me.name}</h1><p className="truncate text-sm text-dim">{me.steamid ?? me.email}</p></div>
        <button className="btn" onClick={() => api("/auth/logout", "POST").finally(() => location.reload())}>{t("logout")}</button>
      </section>
      {!me.steamid && <p className="mt-5 flex flex-wrap items-center gap-3"><a href="/api/auth/steam" className="btn">{t("linkSteam")}</a><span className="text-dim">{t("linkSteamWhy")}</span></p>}
      <section className="py-6">
        <input ref={inp} id="demo" type="file" className="sr-only" disabled={up !== null} onChange={(e) => send(e.target.files?.[0])} />
        <label htmlFor="demo" className="btn btn-main w-full sm:w-auto">{up === null ? t("upload") : `${t("uploading")} ${Math.round(up * 100)}%`}</label>
        <p className="mt-2 text-sm text-dim">{t("uploadNote")}</p>
        {msg && <p role="status" className="mt-3">{msg}</p>}
      </section>
      <h2 className="text-2xl">{t("matches")}</h2>
      {pend && <p className="mt-1 text-sm text-dim">{t("bg")}</p>}
      {d && !d.items.length && <p className="py-6 text-dim">{t("empty")}</p>}
      <ul className="mt-3 border-t border-line">{d?.items.map((m) => (
        <li key={m.id} className="border-b border-line"><Link href={`/match/${m.id}`} className="grid grid-cols-[1fr_auto] items-center gap-x-4 py-4 hover:bg-panel sm:px-3">
          <span className="min-w-0"><b className="font-head text-xl font-medium">{m.map ? mapName(m.map) : m.filename}</b><span className="block truncate text-sm text-dim">{new Date(m.created).toLocaleDateString(lang === "uz" ? "uz-Latn" : lang)}{m.me && ` · ${m.me.k}/${m.me.d}/${m.me.a} · ADR ${m.me.adr}`}{m.error && ` · ${err(m.error)}`}</span></span>
          <span className="text-right">{m.score ? <><b className="font-head text-2xl">{m.score.A}:{m.score.B}</b>{m.result && <span className={`block text-sm ${m.result === "loss" ? "text-hit" : "text-dim"}`}>{t(m.result)}</span>}</> : <span className={m.status === "failed" ? "text-hit" : "text-dim"}>{t(m.status)}</span>}</span>
        </Link></li>))}</ul>
      {d && d.total > d.items.length && n < 100 && <button className="btn mt-4" onClick={() => setN(n + 20)}>{t("more")}</button>}
      <button className="mt-12 min-h-11 text-hit underline" onClick={async () => { if (confirm(t("delAccAsk"))) try { await api("/auth/me", "DELETE"); location.reload(); } catch (e) { setMsg(err(code(e))); } }}>{t("delAcc")}</button>
    </>
  );
}
