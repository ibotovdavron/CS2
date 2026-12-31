import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { I18n } from "@/lib/i18n";
import "./globals.css";

export const metadata: Metadata = { title: "CS2 ANALYTICS UZ", description: "CS2 demo tahlili", manifest: "/manifest.webmanifest", icons: "/icon-192.png" };
export const viewport: Viewport = { themeColor: "#1f302b", width: "device-width", initialScale: 1 };
export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="uz"><body><I18n>{children}</I18n></body></html>;
}
