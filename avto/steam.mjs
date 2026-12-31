// Ikkinchi Steam akkaunt orqali CS2 serveridan demo havolasini so'rash.
import { createRequire } from "node:module"; import { Aytsa } from "./ish.mjs";
const need = createRequire(import.meta.url), wait = (ms, t) => new Promise((_, no) => setTimeout(() => no(new Aytsa(t)), ms).unref());
export function connect(login, password) {
  let ready = null, user = null, go = null;
  const start = () => ready ||= Promise.race([wait(90000, "Steam CS2 serveri javob bermadi. Keyingi safar qayta uriniladi."), new Promise((ok, no) => {
    const SteamUser = need("steam-user"), GO = need("globaloffensive"); user = new SteamUser({ autoRelogin: false, dataDirectory: null }); go = new GO(user);
    user.on("steamGuard", () => no(new Aytsa("Ikkinchi akkauntda Steam Guard yoqilgan. Uni o'sha akkauntda o'chiring.")));
    user.on("error", (e) => no(new Aytsa({ 5: "Ikkinchi akkaunt logini yoki paroli noto'g'ri.", 84: "Steam vaqtincha kirishni chekladi. Keyinroq qayta uriniladi.", 6: "Ikkinchi akkaunt boshqa joyda ochiq." }[e.eresult] || `Ikkinchi akkauntga kirilmadi (${e.eresult ?? "tarmoq"}).`)));
    user.on("loggedOn", () => user.requestFreeLicense([730], () => user.gamesPlayed([730]))); go.on("connectedToGC", ok); user.logOn({ accountName: login, password });
  })]);
  return { async gc(code) { await start(); const [m] = await Promise.race([wait(25000, "Steam o'yin ma'lumotini bermadi. Keyingi safar qayta uriniladi."), new Promise((ok) => { go.once("matchList", ok); go.requestGame(code); })]).then((x) => x || []); const r = m?.roundstatsall; return m ? { url: r?.[r.length - 1]?.map || m.roundstats_legacy?.map, time: m.matchtime || 0 } : null; }, close() { try { user?.logOff(); } catch (e) { /* ulanmagan */ } } };
}
