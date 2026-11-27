import type { Metadata } from "next";
import Link from "next/link";
import { CARDS } from "@/lib/methodology";

export const metadata: Metadata = { title: "Methodology" };

export default function MethodologyIndex() {
  return (
    <div className="page-in space-y-8">
      <div>
        <p className="font-mono text-xs font-semibold uppercase tracking-widest text-ink-soft">How SWISH works</p>
        <h1 className="mt-2 font-display text-[clamp(2.6rem,7vw,5rem)] leading-[0.95] tracking-[-0.035em]">Methodology</h1>
        <p className="mt-3 max-w-2xl text-ink-soft">
          One model card per model: what it predicts, the baseline it has to beat, how it was validated (held-out
          seasons, opened once), the numbers, and where it falls short. These pages show the project&apos;s own cards
          unchanged.
        </p>
      </div>

      <section className="box box-shadow p-5 text-sm">
        <h2 className="font-display text-2xl tracking-tight">Ground rules</h2>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>
            Every number is labelled: <b>observed</b> (reported), <b>assumed</b> (a labelled estimate with a range),{" "}
            <b>predicted</b> (a model output) or <b>simulated</b>.
          </li>
          <li>No fabricated data: unknowns stay blank. Every curated value cites the page it came from.</li>
          <li>Models are chosen on validation seasons; the test seasons (2024-25, 2025-26) are opened once.</li>
          <li>Sources: NBA Stats and NBA.com, SportsDataverse play-by-play, and hand-curated cited files.</li>
        </ul>
      </section>

      <ul className="grid gap-4 sm:grid-cols-2">
        {CARDS.map((c) => (
          <li key={c.slug}>
            <Link href={`/methodology/${c.slug}`} className="box press block h-full p-4">
              <span className="font-display text-xl tracking-tight">{c.title}</span>
              <span className="mt-1 block text-sm text-ink-soft">{c.blurb}</span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
