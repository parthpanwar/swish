import type { Metadata } from "next";
import { Bricolage_Grotesque, JetBrains_Mono, Space_Grotesk } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const bricolage = Bricolage_Grotesque({ subsets: ["latin"], variable: "--font-bricolage" });
const spaceGrotesk = Space_Grotesk({ subsets: ["latin", "latin-ext"], variable: "--font-space-grotesk" });
const jetbrains = JetBrains_Mono({ subsets: ["latin"], variable: "--font-jetbrains" });

export const metadata: Metadata = {
  title: { default: "SWISH", template: "%s · SWISH" },
  description: "NBA decision intelligence: payroll sheets and player files from cited data.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  const fonts = [bricolage, spaceGrotesk, jetbrains].map((f) => f.variable).join(" ");
  return (
    // suppressHydrationWarning: the intro splash sets data-intro on <html> before hydration.
    <html lang="en" suppressHydrationWarning>
      <body className={`${fonts} min-h-screen antialiased`}>
        <a href="#main" className="skip-link">
          Skip to content
        </a>
        <header className="sticky top-0 z-20 border-b-2 border-line bg-volt text-on-volt">
          <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-4 gap-y-2 px-4 py-3">
            <Link href="/" aria-label="SWISH home" className="flex items-center gap-2">
              <span className="border-2 border-[#0e0e0e] bg-white px-2 font-display text-2xl font-semibold leading-8 tracking-tight text-[#0e0e0e] shadow-[3px_3px_0_#0e0e0e]">
                sw
              </span>
              <span className="font-display text-2xl font-medium tracking-tight">ish</span>
            </Link>
            <nav
              aria-label="Main"
              className="-mx-1 flex max-w-full items-center gap-1 overflow-x-auto font-mono text-[13px] font-semibold uppercase tracking-wide sm:gap-2"
            >
              <Link href="/teams" className="px-2 py-1 hover:bg-[#0e0e0e] hover:text-volt">
                Payroll
              </Link>
              <Link href="/players" className="px-2 py-1 hover:bg-[#0e0e0e] hover:text-volt">
                Players
              </Link>
              <Link href="/archetypes" className="px-2 py-1 hover:bg-[#0e0e0e] hover:text-volt">
                Archetypes
              </Link>
              <Link href="/compare" className="px-2 py-1 hover:bg-[#0e0e0e] hover:text-volt">
                Compare
              </Link>
              <Link href="/season" className="px-2 py-1 hover:bg-[#0e0e0e] hover:text-volt">
                Season
              </Link>
              <Link href="/trade" className="px-2 py-1 hover:bg-[#0e0e0e] hover:text-volt">
                Trade
              </Link>
              <Link href="/gm" className="px-2 py-1 hover:bg-[#0e0e0e] hover:text-volt">
                AI GM
              </Link>
              <Link href="/methodology" className="px-2 py-1 hover:bg-[#0e0e0e] hover:text-volt">
                Methods
              </Link>
            </nav>
          </div>
        </header>
        <main id="main" className="mx-auto max-w-6xl px-4 pb-20 pt-10">{children}</main>
        <footer className="border-t-2 border-line bg-surface">
          <div className="mx-auto max-w-6xl px-4 py-5 font-mono text-xs text-ink-soft">
            Data: NBA Stats (personal, non-commercial research) and the cited SWISH contract ledger. Every
            salary says whether it is observed or assumed.
          </div>
        </footer>
      </body>
    </html>
  );
}
