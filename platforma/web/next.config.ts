import type { NextConfig } from "next";
// Serverda /api ni Caddy ajratadi. Bu yo'naltirish faqat API_URL berilganda (ishlab chiqishda) ishlaydi.
const api = process.env.API_URL;
export default { output: "standalone", poweredByHeader: false, experimental: { proxyClientMaxBodySize: "700mb" }, rewrites: async () => (api ? [{ source: "/api/:path*", destination: `${api}/api/:path*` }] : []) } satisfies NextConfig;
