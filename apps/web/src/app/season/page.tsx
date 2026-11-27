import type { Metadata } from "next";
import Link from "next/link";
import { api, NotFound, type SimTeam } from "@/lib/api";
import { pct } from "@/lib/format";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Season outlook" };

export default async function SeasonPage() {
  let sim;
  try {
    sim = await api.seasonSim();
  } catch (e) {
    if (e instanceof NotFound) {
      return (
        <p className="text-ink-soft">
          No simulation stored yet. Run <code>uv run swish sim season</code>.
        </p>
      );
    }
    throw e;
  }
  const byConf = (c: string) => sim.teams.filter((t) => t.conference === c);
  const lottery = [...sim.teams]
    .filter((t) => t.pick_expected_slot <= 16.5)
    .sort((a, b) => a.pick_expected_slot - b.pick_expected_slot);
  return (
    <div className="page-in space-y-8">
      <div>
        <p className="font-mono text-xs font-semibold uppercase tracking-widest text-ink-soft">
          Front Office · {sim.season_label} · simulated
        </p>
        <h1 className="mt-2 font-display text-[clamp(2.6rem,7vw,5rem)] leading-[0.95] tracking-[-0.035em]">
          Season outlook
        </h1>
        <p className="mt-3 max-w-2xl text-ink-soft">
          {sim.iterations.toLocaleString()} simulations of the rest of the season, the play-in, the playoffs and the
          2027 &ldquo;3-2-1&rdquo; draft lottery. Team strength comes from player impact ratings and current rosters,
          updated with this season&apos;s results. Every number on this page is <b>simulated</b>.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {["East", "West"].map((c) => (
          <section key={c} className="box box-shadow overflow-x-auto">
            <h2 className="border-b-2 border-line bg-surface-2 px-4 py-2 font-display text-2xl tracking-tight">{c}</h2>
            <table className="num w-full min-w-[460px] text-sm">
              <thead>
                <tr className="border-b border-hairline font-mono text-[11px] uppercase tracking-wide text-ink-soft">
                  <th className="px-3 py-2 text-left">Team</th>
                  <th className="px-3 py-2 text-right">Wins (80% band)</th>
                  <th className="px-3 py-2 text-right">Playoffs</th>
                  <th className="px-3 py-2 text-right">Finals</th>
                  <th className="px-3 py-2 text-right">Title</th>
                </tr>
              </thead>
              <tbody>
                {byConf(c).map((t) => (
                  <Row key={t.abbreviation} t={t} />
                ))}
              </tbody>
            </table>
          </section>
        ))}
      </div>

      <section className="box box-shadow overflow-x-auto">
        <h2 className="border-b-2 border-line bg-surface-2 px-4 py-2 font-display text-2xl tracking-tight">
          2027 lottery odds (original team&apos;s own pick)
        </h2>
        <table className="num w-full min-w-[620px] text-sm">
          <thead>
            <tr className="border-b border-hairline font-mono text-[11px] uppercase tracking-wide text-ink-soft">
              <th className="px-3 py-2 text-left">Pick of</th>
              <th className="px-3 py-2 text-right">No. 1</th>
              <th className="px-3 py-2 text-right">Top 4</th>
              <th className="px-3 py-2 text-right">Expected slot</th>
              <th className="px-3 py-2 text-right">Expected value (4-yr PAR)</th>
            </tr>
          </thead>
          <tbody>
            {lottery.map((t) => (
              <tr key={t.abbreviation} className="border-b border-hairline last:border-0">
                <td className="px-3 py-2">
                  <Link href={`/teams/${t.abbreviation}`} className="hover:underline">
                    {t.name}
                  </Link>
                </td>
                <td className="px-3 py-2 text-right">{pct(t.pick_dist[0])}</td>
                <td className="px-3 py-2 text-right">{pct(t.pick_dist.slice(0, 4).reduce((a, b) => a + b, 0))}</td>
                <td className="px-3 py-2 text-right">{t.pick_expected_slot.toFixed(1)}</td>
                <td className="px-3 py-2 text-right">{t.pick_par4.toFixed(0)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="px-4 py-3 text-xs text-ink-soft">
          Rules from the NBA&apos;s 2026-05-28 release. Washington&apos;s own pick can&apos;t be No. 1 (it was No. 1 in
          2026), and Utah&apos;s can&apos;t be top five (top five in 2025 and 2026). This shows who the pick originally
          belongs to, not who holds it now. Pick value = expected points above replacement over a pick&apos;s first four
          seasons, from 2012-2021 drafts.
        </p>
      </section>

      <ul className="space-y-1 font-mono text-[11px] text-ink-soft">
        {sim.notes.map((n) => (
          <li key={n}>{n}</li>
        ))}
        <li>run {sim.run_id} · {sim.as_of} UTC · opening-night backtest 2015-16 to 2025-26: 80% win bands covered 81.8%</li>
      </ul>
    </div>
  );
}

function Row({ t }: { t: SimTeam }) {
  return (
    <tr className="border-b border-hairline last:border-0">
      <td className="px-3 py-2">
        <Link href={`/teams/${t.abbreviation}`} className="hover:underline">
          {t.name}
        </Link>
      </td>
      <td className="px-3 py-2 text-right">
        {t.wins_mean.toFixed(1)}{" "}
        <span className="text-ink-soft">
          ({t.wins_p10.toFixed(0)}–{t.wins_p90.toFixed(0)})
        </span>
      </td>
      <td className="px-3 py-2 text-right">{pct(t.p_playoffs, 0)}</td>
      <td className="px-3 py-2 text-right">{pct(t.p_finals, 1)}</td>
      <td className="px-3 py-2 text-right font-medium text-orange-ink">{pct(t.p_title, 1)}</td>
    </tr>
  );
}
