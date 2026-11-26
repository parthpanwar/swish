import type { Metadata } from "next";
import { Anton, Caveat, IBM_Plex_Mono, IBM_Plex_Sans, Special_Elite } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const anton = Anton({ weight: "400", subsets: ["latin"], variable: "--font-anton" });
const plexSans = IBM_Plex_Sans({
  weight: ["400", "500", "600"],
  subsets: ["latin", "latin-ext"],
  variable: "--font-plex-sans",
});
const plexMono = IBM_Plex_Mono({ weight: ["400", "500"], subsets: ["latin"], variable: "--font-plex-mono" });
const specialElite = Special_Elite({ weight: "400", subsets: ["latin"], variable: "--font-special-elite" });
const caveat = Caveat({ weight: ["500"], subsets: ["latin"], variable: "--font-caveat" });

export const metadata: Metadata = {
  title: { default: "SWISH", template: "%s · SWISH" },
  description: "NBA decision intelligence: payroll sheets and player files from cited data.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  const fonts = [anton, plexSans, plexMono, specialElite, caveat].map((f) => f.variable).join(" ");
  return (
    <html lang="en">
      <body className={`${fonts} min-h-screen antialiased`}>
        <header className="border-b border-rule">
          <div className="mx-auto flex max-w-6xl items-center gap-6 px-4 py-3">
            <Link href="/" className="font-display text-3xl tracking-wide text-navy" aria-label="SWISH home">
              SWISH
            </Link>
            <nav className="flex gap-5 font-type text-sm text-ink-soft">
              <Link href="/" className="hover:text-ink">
                Front office
              </Link>
              <Link href="/players" className="hover:text-ink">
                Player files
              </Link>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-4 pb-20 pt-8">{children}</main>
        <footer className="mx-auto max-w-6xl px-4 pb-10 font-type text-xs text-ink-soft">
          Data: NBA Stats (personal, non-commercial research) and the cited SWISH contract ledger. Every
          salary says whether it is observed or assumed.
        </footer>
      </body>
    </html>
  );
}
