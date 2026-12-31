export type Stat = number | string | null;
export type Status = "queued" | "parsing" | "ready" | "failed";
export interface Me { id: string; name: string; avatar: string | null; steamid: string | null; email: string | null }
export interface Short { id: string; filename: string; status: Status; error: string | null; created: string; map: string | null; duration: number | null; score: { A: number; B: number } | null; result: "win" | "loss" | "draw" | null; me: Record<"k" | "d" | "a" | "adr" | "hsp" | "rating", number | null> | null }
export interface Player { steamid: string; name: string; team: "A" | "B"; stats: Record<string, Stat>; weapons: Record<string, number> }
export interface Kill { sec: number; killer: string | null; victim: string; assister: string | null; weapon: string; hs: boolean; wallbang: boolean; noscope: boolean; smoke: boolean; blind: boolean; collateral: boolean; distance: number }
export interface Round { n: number; winner: "T" | "CT"; team: "A" | "B"; sec: number; mvp: string | null; bomb: { sec: number; kind: "plant" | "defuse" | "boom"; player: string | null }[]; kills: Kill[] }
export interface Moment { id: string; steamid: string; round: number; tags: string[]; kills: number; headshots: number; weapons: string[]; score: number }
export interface Full extends Short { players: Player[]; highlights: Moment[]; rounds?: Round[]; duels?: { killer: string; victim: string; n: number }[]; forfeit?: boolean }
export interface Metric { key: string; group: string; name: string; method: string | null; unavailable: string | null }
export class ApiError extends Error { constructor(public code: string, public status = 0) { super(code); } }
const kod = (b: string) => { try { return JSON.parse(b).detail.code ?? "unavailable"; } catch { return "unavailable"; } };

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  let r: Response;
  try { r = await fetch(`/api${path}`, { method, headers: body ? { "Content-Type": "application/json" } : undefined, body: body ? JSON.stringify(body) : undefined }); } catch { throw new ApiError("network"); }
  const b = await r.text();
  if (!r.ok) throw new ApiError(kod(b), r.status);
  return JSON.parse(b);
}
/** Yuklash foizini fetch bermaydi, shuning uchun XMLHttpRequest. */
export const upload = (f: File, on: (p: number) => void) => new Promise<{ id: string; duplicate: boolean }>((ok, no) => {
  const x = new XMLHttpRequest(), d = new FormData();
  d.append("file", f);
  x.upload.onprogress = (e) => on(e.total ? e.loaded / e.total : 0);
  x.onload = () => (x.status < 300 ? ok(JSON.parse(x.responseText)) : no(new ApiError(kod(x.responseText), x.status)));
  x.onerror = () => no(new ApiError("network"));
  x.open("POST", "/api/matches");
  x.send(d);
});
export const mapName = (m: string | null) => ({ de_dust2: "Dust II" } as Record<string, string>)[m ?? ""] ?? (m ?? "").replace(/^(de|cs)_/, "").replace(/^./, (c) => c.toUpperCase());
