import { run, NEED } from "./ish.mjs"; import { connect } from "./steam.mjs"; import { goodKey } from "../js/avto.js";
const env = Object.fromEntries(NEED.map((k) => [k, (process.env[k] || "").trim()])), yoq = NEED.filter((k) => !env[k]);
if (yoq.length) { console.log(yoq.length === NEED.length ? "Avtomatik yuklash yoqilmagan." : "Kiritilmagan maxfiy qiymatlar: " + yoq.join(", ")); process.exit(0); }
if (!goodKey(env.LAHZA_KALIT)) { console.log("LAHZA_KALIT noto'g'ri. Uni Lahza dan to'liq nusxalang."); process.exit(1); }
const s = connect(env.BOT_LOGIN, env.BOT_PAROL), L = await run(env, process.argv[2], s); s.close(); if (process.env.GITHUB_OUTPUT) (await import("node:fs")).appendFileSync(process.env.GITHUB_OUTPUT, "tayyor=1\n"); process.exit(0);
