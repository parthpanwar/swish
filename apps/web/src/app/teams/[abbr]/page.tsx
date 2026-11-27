import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { KindLegend, Money } from "@/components/Money";
import { PayrollGauge } from "@/components/PayrollGauge";
import { ThresholdStamps } from "@/components/ThresholdStamps";
import { type FranchiseSim, type TeamExceptions, type TeamPicks, type TradeTargets, api, NotFound, type Payroll } from "@/lib/api";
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
        <Link href="/teams" className="inline-block font-mono text-xs font-semibold uppercase tracking-wide text-ink-soft hover:text-ink">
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
      {p.dead_money.length > 0 && <DeadMoneyTable rows={p.dead_money} total={p.dead_money_total} />}

      <p className="text-xs text-ink-soft">Not included: {p.excludes.join("; ")}.</p>

      <Exceptions abbr={p.abbreviation} />

      <Picks abbr={p.abbreviation} />

      <Targets abbr={p.abbreviation} />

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
              {r.wins_p50.toFixed(0)} W {r.speculative && <span className="text-orange-ink">speculative</span>}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

const DEAD_KIND: Record<string, string> = {
  stretched: "Waived and stretched",
  waived_guaranteed: "Waived, guaranteed salary",
  buyout: "Bought out",
  other: "Other",
};

function DeadMoneyTable({ rows, total }: { rows: Payroll["dead_money"]; total: number }) {
  return (
    <section className="box box-shadow overflow-x-auto">
      <div className="flex items-baseline justify-between border-b-2 border-line px-4 py-3">
        <h2 className="font-display text-2xl tracking-tight">Dead money</h2>
        <span className="num font-mono text-xs text-ink-soft">{usdM(total)} on the cap</span>
      </div>
      <table className="w-full min-w-[560px] text-sm">
        <thead>
          <tr className="border-b-2 border-line bg-surface-2 text-left font-mono text-[11px] uppercase tracking-wide text-ink-soft">
            <th className="px-4 py-2 font-semibold">Former player</th>
            <th className="px-4 py-2 text-right font-semibold">2026-27 cap charge</th>
            <th className="px-4 py-2 font-semibold">Why</th>
            <th className="px-4 py-2 font-semibold">Source</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((d) => (
            <tr key={d.player} className="border-b border-hairline last:border-0">
              <td className="px-4 py-3 font-semibold">{d.player}</td>
              <td className="num whitespace-nowrap px-4 py-3 text-right font-semibold">{usdM(d.amount)}</td>
              <td className="px-4 py-3 text-ink-soft">{DEAD_KIND[d.kind] ?? d.kind}</td>
              <td className="px-4 py-3">
                {d.source_url ? (
                  <a href={d.source_url} className="underline decoration-2 underline-offset-4" target="_blank" rel="noreferrer">
                    {new URL(d.source_url).hostname.replace(/^www\./, "")}
                  </a>
                ) : (
                  "none"
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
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

async function Picks({ abbr }: { abbr: string }) {
  let tp: TeamPicks;
  try {
    tp = await api.teamPicks(abbr);
  } catch {
    return null;
  }
  const years = [2027, 2028, 2029, 2030, 2031, 2032, 2033];
  const cell = (year: number, round: number) => {
    const own = tp.holds.find((h) => h.year === year && h.round === round && h.original === abbr);
    const owedTo = tp.owed.find((h) => h.year === year && h.round === round);
    const others = tp.holds.filter((h) => h.year === year && h.round === round && h.original !== abbr);
    return (
      <div className="space-y-0.5">
        {own && <span className="block font-semibold">Own{own.protection ? ` (${own.protection})` : ""}</span>}
        {owedTo && (
          <span className={`block ${owedTo.status === "inconsistent" ? "text-orange-ink" : "text-ink-soft"}`}>
            → {owedTo.holder}
            {owedTo.protection ? ` (${owedTo.protection})` : ""}
            {owedTo.status === "inconsistent" ? " ?" : ""}
          </span>
        )}
        {others.map((h) => (
          <span key={h.original} className="block font-medium text-ink">
            + {h.original}
            {h.protection ? ` (${h.protection})` : ""}
            {h.status === "inconsistent" ? " ?" : ""}
          </span>
        ))}
      </div>
    );
  };
  const extra = [...tp.swaps_received, ...tp.conditional_received, ...tp.unresolved_received];
  return (
    <section className="box box-shadow overflow-x-auto p-5">
      <h2 className="font-display text-2xl tracking-tight">Draft picks</h2>
      <p className="mt-1 max-w-2xl text-xs text-ink-soft">
        Derived from cited NBA.com trade trackers since July 2021. &ldquo;Own&rdquo; means no recorded trade in that
        window. A &ldquo;?&rdquo; marks a chain the source doesn&apos;t fully pin down.
      </p>
      <table className="num mt-3 w-full min-w-[560px] text-xs">
        <thead>
          <tr className="border-b-2 border-line font-mono text-[11px] uppercase text-ink-soft">
            <th className="py-1 text-left">Round</th>
            {years.map((y) => (
              <th key={y} className="py-1 text-left">
                {y}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {[1, 2].map((r) => (
            <tr key={r} className="border-b border-hairline align-top last:border-0">
              <td className="py-2 font-mono">{r === 1 ? "1st" : "2nd"}</td>
              {years.map((y) => (
                <td key={y} className="py-2 pr-2">
                  {cell(y, r)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {tp.conditional_given.length > 0 && (
        <div className="mt-3 border-2 border-line bg-surface-2 p-3 text-xs">
          <p className="font-mono text-[11px] font-semibold uppercase">Conditional picks owed</p>
          <ul className="mt-1 space-y-1">
            {tp.conditional_given.map((m) => (
              <li key={m.movement_id}>
                {m.description} → {m.to} <span className="text-ink-soft">({m.date ?? "undated"})</span>
              </li>
            ))}
          </ul>
          <p className="mt-1 text-ink-soft">These can take one of the picks shown above, depending on the draft.</p>
        </div>
      )}
      {extra.length > 0 && (
        <details className="mt-3 text-xs">
          <summary className="cursor-pointer font-mono uppercase text-ink-soft">
            Swaps, conditional and unspecified picks received ({extra.length})
          </summary>
          <ul className="mt-2 space-y-1">
            {extra.map((m) => (
              <li key={m.movement_id}>
                {m.description} <span className="text-ink-soft">({m.date ?? "undated"}{m.sender ? `, from ${m.sender}` : ""})</span>
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}

async function Targets({ abbr }: { abbr: string }) {
  let t: TradeTargets;
  try {
    t = await api.tradeTargets(abbr);
  } catch {
    return null;
  }
  if (t.gaps.length === 0) return null;
  return (
    <section className="box box-shadow p-5">
      <h2 className="font-display text-2xl tracking-tight">Trade targets</h2>
      <p className="mt-1 max-w-2xl text-xs text-ink-soft">
        Where this roster&apos;s minutes-weighted style mix falls short of the eight strongest simulated teams
        ({t.contenders.join(", ")}), and players elsewhere who fill it with positive contract surplus. Leads, not
        recommendations: check them in the trade desk.
      </p>
      <ul className="mt-3 flex flex-wrap gap-2 text-xs">
        {t.gaps.map((g) => (
          <li key={g.archetype_id} className="box px-2 py-1">
            {g.label}: {Math.round(g.team_share * 100)}% vs {Math.round(g.contender_share * 100)}%
          </li>
        ))}
      </ul>
      <table className="num mt-3 w-full text-sm">
        <thead>
          <tr className="border-b-2 border-line font-mono text-[11px] uppercase text-ink-soft">
            <th className="py-1 text-left">Player</th>
            <th className="py-1 text-left">Team</th>
            <th className="py-1 text-left">Style</th>
            <th className="py-1 text-right">Salary</th>
            <th className="py-1 text-right">Surplus (predicted)</th>
          </tr>
        </thead>
        <tbody>
          {t.candidates.map((c) => (
            <tr key={c.player_id} className="border-b border-hairline last:border-0">
              <td className="py-1.5">
                <Link href={`/players/${c.player_id}`} className="hover:underline">
                  {c.player}
                </Link>
              </td>
              <td className="py-1.5">{c.team}</td>
              <td className="py-1.5 text-xs">{c.archetype}</td>
              <td className="py-1.5 text-right">{usdM(c.salary_2026, 1)}</td>
              <td className="py-1.5 text-right">{usdM(c.surplus_2026, 1)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

const EXCEPTION_LABEL: Record<string, string> = {
  non_taxpayer_mle: "Non-taxpayer mid-level",
  taxpayer_mle: "Taxpayer mid-level",
  room_mle: "Room mid-level",
  bi_annual_exception: "Bi-annual",
};

async function Exceptions({ abbr }: { abbr: string }) {
  let x: TeamExceptions;
  try {
    x = await api.teamExceptions(abbr);
  } catch {
    return null;
  }
  return (
    <section className="box box-shadow p-5">
      <h2 className="font-display text-2xl tracking-tight">Signing exceptions</h2>
      <p className="mt-1 max-w-2xl text-xs text-ink-soft">
        Which exceptions the CBA allows at this payroll (estimate {usdM(x.payroll_estimate, 1)}, range{" "}
        {usdM(x.payroll_low, 1)}–{usdM(x.payroll_high, 1)}). Not tracked: {x.not_tracked.join("; ")}.
      </p>
      <ul className="mt-3 grid gap-2 sm:grid-cols-2">
        {x.exceptions.map((e) => (
          <li key={e.name} className="box p-3 text-sm">
            <div className="flex items-center justify-between gap-2">
              <span className="font-medium">{EXCEPTION_LABEL[e.name] ?? e.name}</span>
              <span
                className={`border-2 border-line px-1.5 font-mono text-[10px] font-semibold uppercase ${
                  e.status === "available" ? "bg-volt text-on-volt" : e.status === "unavailable" ? "bg-surface-2" : "bg-orange text-[#0e0e0e]"
                }`}
              >
                {e.status}
              </span>
            </div>
            <p className="num mt-1 text-xs text-ink-soft">
              {usdM(e.amount, 1)} max{e.status === "partial" ? `, ${usdM(e.usable, 1)} fits` : ""} · {e.reason} · {e.section}
            </p>
          </li>
        ))}
      </ul>
    </section>
  );
}
