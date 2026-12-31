// Yangi o'yinlarni topib, tahlil qilib, shifrlangan holda papkaga yozadi. Jurnalga raqam, kod yoki ism chiqarilmaydi: repo ochiq.
import fs from "node:fs"; import path from "node:path"; import zlib from "node:zlib"; import crypto from "node:crypto";
import { parse } from "../tests/demo.mjs"; import { pack } from "../js/analyze.js"; import { seal, unseal, freeze, goodKey } from "../js/avto.js";
export const NEED = ["STEAM_API_KEY", "STEAM_ID", "STEAM_AUTH_CODE", "STEAM_SHARE_CODE", "BOT_LOGIN", "BOT_PAROL", "LAHZA_KALIT"];
const KEEP = 30, PER_RUN = 6, SHARE = /CSGO(-[A-Za-z0-9]{5}){5}/;
export class Aytsa extends Error {} // foydalanuvchiga ko'rsatsa bo'ladigan xato
const say = (t) => { throw new Aytsa(t); };

/** Steam: berilgan o'yindan keyingi o'yin kodi. Yo'q bo'lsa null. */
export async function nextCode(env, known, get = fetch) {
  const r = await get("https://api.steampowered.com/ICSGOPlayers_730/GetNextMatchSharingCode/v1?" + new URLSearchParams({ key: env.STEAM_API_KEY, steamid: env.STEAM_ID, steamidkey: env.STEAM_AUTH_CODE, knowncode: known }));
  if (r.status === 202) return null; if (r.status === 403) say("Steam kaliti yoki authentication code noto'g'ri."); if (r.status === 412) say("Share code sizning o'yiningizga mos kelmadi."); if (r.status === 429) say("Steam vaqtincha cheklov qo'ydi, keyingi safar davom etadi."); if (!r.ok) say(`Steam javob bermadi (${r.status}).`);
  const c = (await r.json())?.result?.nextcode; return c && c !== "n/a" ? c : null;
}
export async function download(url, get = fetch) {
  if (!/^https?:\/\/replay\d+\.valve\.net\/730\/[\w.]+\.dem\.bz2$/.test(url || "")) return null; const r = await get(url); if (r.status === 404 || r.status === 403) return null; if (!r.ok) say(`Demo yuklanmadi (${r.status}).`); return Buffer.from(await r.arrayBuffer());
}
/** gc(code) => { url, time } | null. Ulanish faqat yangi o'yin bo'lsa ochiladi. */
export async function run(env, dir, { gc, get = fetch, log = console.log }) {
  fs.mkdirSync(dir, { recursive: true }); const key = env.LAHZA_KALIT, F = path.join(dir, "royxat.bin"), J = (o) => new TextEncoder().encode(JSON.stringify(o)); let L = { games: [], last: "", start: "" };
  if (fs.existsSync(F)) try { L = JSON.parse(new TextDecoder().decode(await unseal(new Uint8Array(fs.readFileSync(F)), key))); } catch (e) { log("Kalit almashgan, ro'yxat yangidan boshlanadi."); for (const f of fs.readdirSync(dir)) if (f.endsWith(".bin")) fs.rmSync(path.join(dir, f)); }
  const first = env.STEAM_SHARE_CODE.match(SHARE)?.[0]; L.err = ""; let added = 0, gone = 0;
  try {
    if (!first) say("STEAM_SHARE_CODE noto'g'ri. U CSGO- bilan boshlanadi."); if (!/^7656119\d{10}$/.test(env.STEAM_ID)) say("STEAM_ID 17 xonali raqam bo'lishi kerak.");
    if (L.start !== first) { L.start = first; L.last = ""; }
    for (let i = 0; i < PER_RUN; i++) {
      const code = L.last ? await nextCode(env, L.last, get) : first; if (!code) break;
      const m = await gc(code), buf = m && await download(m.url, get);
      if (buf) { const file = m.url.split("/").pop(), id = `${file}:${buf.length}`, tmp = path.join(dir, "..", `demo-${process.pid}.bz2`); fs.writeFileSync(tmp, buf);
        try { const g = pack(parse(tmp), { id, file, date: m.time * 1000 }), f = crypto.createHmac("sha256", key).update(id).digest("hex").slice(0, 24) + ".bin"; fs.writeFileSync(path.join(dir, f), await seal(await freeze(g), key)); L.games = [{ id, f, date: g.date }, ...L.games.filter((x) => x.id !== id)]; added++; } catch (e) { if (typeof e !== "string") throw e; gone++; } finally { fs.rmSync(tmp, { force: true }); } }
      else gone++;
      L.last = code; await new Promise((r) => setTimeout(r, env.TEZ ? 0 : 1500));
    }
  } catch (e) { L.err = e instanceof Aytsa ? e.message : "Kutilmagan xato. Keyingi safar qayta uriniladi."; log(e instanceof Aytsa ? "Xato: " + e.message : "Kutilmagan xato: " + (e?.code || e?.name || "noma'lum")); }
  L.games.sort((a, b) => b.date - a.date); for (const x of L.games.splice(KEEP)) fs.rmSync(path.join(dir, x.f), { force: true });
  L.time = Date.now(); fs.writeFileSync(F, await seal(J(L), key)); log(`Qo'shildi: ${added}, demosi yo'q: ${gone}, jami: ${L.games.length}`); return L;
}
