import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { KindLegend, Money } from "@/components/Money";
import { PayrollGauge } from "@/components/PayrollGauge";
import { ThresholdStamps } from "@/components/ThresholdStamps";
import { type FranchiseSim, api, NotFound, type Payroll } from "@/lib/api";
import { usdM } from "@/lib/format";

export const dynamic = "force-dynamic";

type Props = { params: Promise<{ abbr: string }> };

async function load(abbr: string): Promise<Payroll> {
  try {
    return await api.payroll(abbr);
  } catch (e) {
    if (e instanceof NotFound) notFound();
    throw e;
  }
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { abbr } = await params;
  return { title: `${abbr.toUpperCase()} payroll` };
}

const METHOD_LABEL: Record<string, string> = {
  observed_exact: "reported · exact",
  observed_rounded: "reported · rounded",
  reported_total_split: "split of reported total",
  rookie_scale: "rookie scale",
  minimum_scale: "minimum scale",
  max_salary: "max-salary rule",
  incentive_split: "incentive split",
  two_way_excluded: "two-way · not on cap",
};

function host(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "source";
  }
}

export default async function TeamPage({ params }: Props) {
  const { abbr } = await params;
  const p = await load(abbr);
  const standard = p.lines.filter((l) => l.roster_status !== "two_way");
  const twoWay = p.lines.filter((l) => l.roster_status === "two_way");
  return (
    <div className="page-in space-y-10">
      <div>
        <Link href="/" className="inline-block font-mono text-xs font-semibold uppercase tracking-wide text-ink-soft hover:text-ink">
          ← The board
        </Link>
        <p className="mt-6 font-mono text-xs font-semibold uppercase tracking-widest text-ink-soft">
          Payroll ledger · {p.season_label} · roster as of {p.roster_as_of}
        </p>
        <h1 className="mt-2 font-display text-[clamp(2.6rem,7vw,5.2rem)] leading-[0.95] tracking-[-0.035em]">
          {p.team}
          <span className="ml-3 inline-block -translate-y-[0.35em] border-2 border-line bg-volt px-2 align-middle font-mono text-base font-semibold tracking-normal text-on-volt">
            {p.abbreviation}
          </span>
        </h1>
      </div>

      <section className="box box-shadow grid md:grid-cols-[minmax(240px,1fr)_2fr]">
        <div className="border-b-2 border-line bg-volt p-5 text-on-volt md:border-b-0 md:border-r-2">
          <p className="font-mono text-xs font-semibold uppercase tracking-widest">Payroll estimate</p>
          <p className="num assumed mt-1 font-display text-5xl font-semibold tracking-tight">{usdM(p.total_estimate)}</p>
          <p className="num mt-1 font-mono text-sm">
            range {usdM(p.total_low)}–{usdM(p.total_high)}
          </p>
          <dl className="num mt-5 grid grid-cols-2 gap-x-4 gap-y-1.5 border-t-2 border-[#0e0e0e] pt-4 text-sm">
            <dt>Observed</dt>
            <dd className="text-right font-bold">{usdM(p.observed_total)}</dd>
            <dt>Assumed</dt>
            <dd className="assumed text-right font-medium">{usdM(p.assumed_total)}</dd>
            {p.dead_money_total > 0 && (
              <>
                <dt>Dead money</dt>
                <dd className="text-right">{usdM(p.dead_money_total)}</dd>
              </>
            )}
            <dt>Missing</dt>
            <dd className="text-right font-bold">{p.missing} players</dd>
          </dl>
        </div>
        <div className="space-y-5 p-5">
          <PayrollGauge estimate={p.total_estimate} low={p.total_low} high={p.total_high} thresholds={p.thresholds} />
          <ThresholdStamps thresholds={p.thresholds} />
        </div>
      </section>

      <KindLegend />

      <LedgerTable title="Standard contracts" lines={standard} />
      {twoWay.length > 0 && <LedgerTable title="Two-way contracts" lines={twoWay} />}

      <p className="text-xs text-ink-soft">Not included: {p.excludes.join("; ")}.</p>

      <Outlook abbr={p.abbreviation} />
    </div>
  );
}

async function Outlook({ abbr }: { abbr: string }) {
  let sim: FranchiseSim;
  try {
    sim = await api.franchiseSim(abbr);
  } catch {
    return null;
  }
  const max = 82;
  return (
    <section className="box box-shadow p-5">
      <h2 className="font-display text-2xl tracking-tight">Ten-season outlook</h2>
      <p className="mt-1 max-w-2xl text-xs text-ink-soft">
        Simulated ({sim.iterations.toLocaleString()} runs). Players age along an empirical curve; when a contract ends the
        player re-signs with probability {Math.round(sim.resign_p * 100)}% (if above replacement), otherwise a
        replacement-level player takes his minutes. No trades or free-agent stars: these are labelled assumptions, not a
        forecast. Bars show the 80% band of wins.
      </p>
      <ul className="mt-4 space-y-1.5">
        {sim.rows.map((r) => (
          <li key={r.season_id} className="grid grid-cols-[4.5rem_1fr_7rem] items-center gap-3 text-xs">
            <span className="font-mono">
              {r.season_id}-{String((r.season_id + 1) % 100).padStart(2, "0")}
            </span>
            <span className="relative block h-4 border border-line bg-surface-2">
              <span className="absolute inset-y-0 left-1/2 w-px bg-ink-soft" />
              <span
                className={`absolute inset-y-0 ${r.speculative ? "bg-orange/50" : "bg-volt"}`}
                style={{ left: `${(r.wins_p10 / max) * 100}%`, width: `${((r.wins_p90 - r.wins_p10) / max) * 100}%` }}
              />
              <span className="absolute inset-y-0 w-0.5 bg-ink" style={{ left: `${(r.wins_p50 / max) * 100}%` }} />
            </span>
            <span className="num text-right font-mono">
              {r.wins_p50.toFixed(0)} W {r.speculative && <span className="text-orange">speculative</span>}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

function LedgerTable({ title, lines }: { title: string; lines: Payroll["lines"] }) {
  return (
    <section className="box box-shadow overflow-x-auto">
      <div className="flex items-baseline justify-between border-b-2 border-line px-4 py-3">
        <h2 className="font-display text-2xl tracking-tight">{title}</h2>
        <span className="font-mono text-xs text-ink-soft">{lines.length} players</span>
      </div>
      <table className="w-full min-w-[720px] text-sm">
        <thead>
          <tr className="border-b-2 border-line bg-surface-2 text-left font-mono text-[11px] uppercase tracking-wide text-ink-soft">
            <th className="px-4 py-2 font-semibold">Player</th>
            <th className="px-4 py-2 text-right font-semibold">2026-27 cap figure</th>
            <th className="px-4 py-2 font-semibold">How we know</th>
            <th className="px-4 py-2 font-semibold">Source</th>
          </tr>
        </thead>
        <tbody>
          {lines.map((l) => (
            <tr key={`${l.player}-${l.player_id}`} className="border-b border-hairline align-top last:border-0 hover:bg-surface-2">
              <td className="px-4 py-3">
                {l.player_id ? (
                  <Link href={`/players/${l.player_id}`} className="font-semibold decoration-2 underline-offset-4 hover:underline">
                    {l.player}
                  </Link>
                ) : (
                  l.player
                )}
              </td>
              <td className="whitespace-nowrap px-4 py-3 text-right">
                <Money kind={l.kind} value={l.estimate} low={l.low} high={l.high} />
              </td>
              <td className="px-4 py-3 text-ink-soft">
                <span className="font-mono text-[11px] font-semibold uppercase tracking-wide text-ink">
                  {l.method ? METHOD_LABEL[l.method] ?? l.method : "—"}
                </span>
                {l.basis && <span className="mt-0.5 block text-xs">{l.basis}</span>}
              </td>
              <td className="px-4 py-3 text-xs">
                {l.source_url ? (
                  <a
                    href={l.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="font-mono decoration-2 underline-offset-4 hover:underline"
                  >
                    {host(l.source_url)} ↗
                  </a>
                ) : (
                  <span className="text-ink-soft">—</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
