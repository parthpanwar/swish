import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { KindLegend, Money } from "@/components/Money";
import { PayrollGauge } from "@/components/PayrollGauge";
import { ThresholdStamps } from "@/components/ThresholdStamps";
import { api, NotFound, type Payroll } from "@/lib/api";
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
  observed_exact: "reported, exact",
  observed_rounded: "reported, rounded",
  reported_total_split: "split of reported total",
  rookie_scale: "rookie scale",
  minimum_scale: "minimum scale",
  max_salary: "max-salary rule",
  incentive_split: "incentive split",
  two_way_excluded: "two-way (not on cap)",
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
    <div className="page-in space-y-8">
      <div>
        <Link href="/" className="inline-block font-type text-sm text-ink-soft hover:text-ink">
          ← Payroll board
        </Link>
        <p className="mt-4 font-type text-sm text-ink-soft">
          Payroll ledger · {p.season_label} · roster as of {p.roster_as_of}
        </p>
        <h1 className="font-display text-5xl leading-none tracking-wide text-navy md:text-6xl">{p.team.toUpperCase()}</h1>
      </div>

      <section className="sheet tape grid gap-6 p-5 md:grid-cols-[1fr_2fr] md:items-center">
        <div>
          <p className="font-type text-xs uppercase tracking-wider text-ink-soft">Payroll estimate</p>
          <p className="num assumed mt-1 text-4xl font-semibold">{usdM(p.total_estimate)}</p>
          <p className="num mt-1 text-sm text-ink-soft">
            range {usdM(p.total_low)}–{usdM(p.total_high)}
          </p>
          <dl className="num mt-4 grid grid-cols-2 gap-x-4 gap-y-1 text-sm">
            <dt className="text-ink-soft">Observed</dt>
            <dd className="text-right font-medium text-navy">{usdM(p.observed_total)}</dd>
            <dt className="text-ink-soft">Assumed</dt>
            <dd className="assumed text-right">{usdM(p.assumed_total)}</dd>
            {p.dead_money_total > 0 && (
              <>
                <dt className="text-ink-soft">Dead money</dt>
                <dd className="text-right">{usdM(p.dead_money_total)}</dd>
              </>
            )}
            <dt className="text-ink-soft">Missing</dt>
            <dd className={`text-right ${p.missing ? "text-red" : ""}`}>{p.missing} players</dd>
          </dl>
        </div>
        <div className="space-y-4">
          <PayrollGauge estimate={p.total_estimate} low={p.total_low} high={p.total_high} thresholds={p.thresholds} />
          <ThresholdStamps thresholds={p.thresholds} />
        </div>
      </section>

      <KindLegend />

      <LedgerTable title="Standard contracts" lines={standard} />
      {twoWay.length > 0 && <LedgerTable title="Two-way contracts" lines={twoWay} />}

      <p className="text-xs text-ink-soft">Not included: {p.excludes.join("; ")}.</p>
    </div>
  );
}

function LedgerTable({ title, lines }: { title: string; lines: Payroll["lines"] }) {
  return (
    <section className="sheet overflow-x-auto">
      <h2 className="border-b border-rule px-4 py-3 font-display text-xl tracking-wide">{title.toUpperCase()}</h2>
      <table className="w-full min-w-[720px] text-sm">
        <thead>
          <tr className="border-b border-rule text-left font-type text-xs text-ink-soft">
            <th className="px-4 py-2 font-normal">Player</th>
            <th className="px-4 py-2 text-right font-normal">2026-27 cap figure</th>
            <th className="px-4 py-2 font-normal">How we know</th>
            <th className="px-4 py-2 font-normal">Source</th>
          </tr>
        </thead>
        <tbody>
          {lines.map((l) => (
            <tr key={`${l.player}-${l.player_id}`} className="border-b border-rule/60 last:border-0 align-top">
              <td className="px-4 py-2.5">
                {l.player_id ? (
                  <Link href={`/players/${l.player_id}`} className="font-medium hover:text-navy hover:underline">
                    {l.player}
                  </Link>
                ) : (
                  l.player
                )}
              </td>
              <td className="whitespace-nowrap px-4 py-2.5 text-right">
                <Money kind={l.kind} value={l.estimate} low={l.low} high={l.high} />
              </td>
              <td className="px-4 py-2.5 text-ink-soft">
                <span className="font-type text-xs">{l.method ? METHOD_LABEL[l.method] ?? l.method : "—"}</span>
                {l.basis && <span className="block text-xs">{l.basis}</span>}
              </td>
              <td className="px-4 py-2.5 text-xs">
                {l.source_url ? (
                  <a href={l.source_url} target="_blank" rel="noreferrer" className="text-navy underline-offset-2 hover:underline">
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
