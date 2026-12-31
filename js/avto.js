// Avtomatik yuklash: GitHub tayyorlagan, shifrlangan o'yinlarni olish. Brauzerda ham, Node da ham ishlaydi.
const b64 = (u) => btoa(String.fromCharCode(...u)), un64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
const pipe = async (b, T) => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(T)).arrayBuffer());
export const BASE = "https://raw.githubusercontent.com/ibotovdavron/CS2/avto-malumot/";
export const newKey = () => b64(crypto.getRandomValues(new Uint8Array(32)));
export const goodKey = (k) => /^[A-Za-z0-9+/]{43}=$/.test(k || "");
const imp = (k) => crypto.subtle.importKey("raw", un64(k), "AES-GCM", false, ["encrypt", "decrypt"]);
export async function seal(bytes, key) { const iv = crypto.getRandomValues(new Uint8Array(12)), c = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, await imp(key), bytes)), o = new Uint8Array(12 + c.length); o.set(iv); o.set(c, 12); return o; }
export async function unseal(bytes, key) { try { return new Uint8Array(await crypto.subtle.decrypt({ name: "AES-GCM", iv: bytes.subarray(0, 12) }, await imp(key), bytes.subarray(12))); } catch (e) { throw "avto_key"; } }

/** O'yinni bitta faylga: uzunlik + JSON + massivlar, gzip. Namuna fayli ham shu ko'rinishda. */
export async function freeze(g) {
  const { t, xy, who, hp, ...m } = g; m.count = t.length; const j = new TextEncoder().encode(JSON.stringify(m)), P = [new Uint8Array(new Uint32Array([j.length]).buffer), j, t, xy, who, hp].map((a) => new Uint8Array(a.buffer, a.byteOffset, a.byteLength)), size = P.reduce((n, a) => n + Math.ceil(a.length / 4) * 4, 0), o = new Uint8Array(size); let q = 0;
  for (const a of P) { o.set(a, q); q += Math.ceil(a.length / 4) * 4; } return pipe(o, new CompressionStream("gzip"));
}
export async function thaw(gz) {
  const b = (await pipe(gz, new DecompressionStream("gzip"))).buffer, n = new DataView(b).getUint32(0, true), m = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), c = m.count; let o = 4 + Math.ceil(n / 4) * 4; const take = (T, k) => { const x = new T(b.slice(o, o + k * T.BYTES_PER_ELEMENT)); o += Math.ceil(k * T.BYTES_PER_ELEMENT / 4) * 4; return x; };
  return { ...m, t: take(Int32Array, c), xy: take(Int16Array, c * 4), who: take(Uint8Array, c), hp: take(Uint8Array, c) };
}
/** Ro'yxatni olib, telefonda yo'q o'yinlarni birma-bir beradi. */
export async function sync(key, have, onGame, base = BASE) {
  const get = async (f) => { const r = await fetch(base + f, { cache: "no-store" }); if (r.status === 404) return null; if (!r.ok) throw "avto_net"; return new Uint8Array(await r.arrayBuffer()); };
  const raw = await get("royxat.bin"); if (!raw) return null; const L = JSON.parse(new TextDecoder().decode(await unseal(raw, key))); let n = 0;
  for (const g of L.games) if (!have(g.id)) { const b = await get(g.f); if (b) { await onGame(await thaw(await unseal(b, key))); n++; } } return { ...L, added: n };
}
