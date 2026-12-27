import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "RBI Rulebook",
  description: "Ask about RBI rules and see the exact paragraph behind every answer.",
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
