import type { Metadata } from "next";
import { api, NotFound, type Payroll, type TeamPicks, type TradeEvaluation, type TradeImpact } from "@/lib/api";
import { usdM } from "@/lib/format";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Trade desk" };

type SP = Record<string, string | string[] | undefined>;
type Props = { searchParams: Promise<SP> };


function list(v: string | string[] | undefined): string[] {
  if (v === undefined) return [];
  return Array.isArray(v) ? v : [v];
}

function picks(v: string | string[] | undefined) {
  return list(v)
    .map((s) => s.split("-"))
    .filter((p) => p.length === 3)
    .map(([original, year, round]) => ({ original, year: Number(year), round: Number(round) }));
}

export default async function TradePage({ searchParams }: Props) {
  const sp = await searchParams;
  const a = typeof sp.a === "string" ? sp.a.toUpperCase() : undefined;
  const b = typeof sp.b === "string" ? sp.b.toUpperCase() : undefined;
  const teams = await api.teams();
  const [pa, pb] = await Promise.all([a ? api.payroll(a) : null, b ? api.payroll(b) : null]);
  const [ka, kb] = await Promise.all([a ? api.teamPicks(a).catch(() => null) : null, b ? api.teamPicks(b).catch(() => null) : null]);
  const tpe = (v: string | string[] | undefined) => Math.max(0, Math.round(Number(typeof v === "string" ? v : 0) * 1e6) || 0);
  const sideA = { players: list(sp.ap).map(Number), picks: picks(sp.apk), cash: Number(sp.ac ?? 0) * 1e6, stored_tpe: tpe(sp.at) };
  const sideB = { players: list(sp.bp).map(Number), picks: picks(sp.bpk), cash: Number(sp.bc ?? 0) * 1e6, stored_tpe: tpe(sp.bt) };
  const ready = a && b && a !== b && (sideA.players.length + sideA.picks.length + sideB.players.length + sideB.picks.length > 0);
  let result: TradeEvaluation | null = null;
  let impact: TradeImpact | null = null;
  let error: string | null = null;
  if (ready) {
    try {
      const req = {
        sides: [
          { team: a, ...sideA },
          { team: b, ...sideB },
        ],
      };
      result = await api.evaluateTrade(req);
      if (sp.sim === "1" && sideA.players.length + sideB.players.length > 0) {
        impact = await api.tradeImpact(req).catch(() => null);
      }
    } catch (e) {
      if (e instanceof NotFound) error = "The trade couldn't be evaluated (unknown team or player).";
      else throw e;
    }
  }
  return (
    <div className="page-in space-y-8">
      <div>
        <p className="font-mono text-xs font-semibold uppercase tracking-widest text-ink-soft">Trade Lab · 2026-27</p>
        <h1 className="mt-2 font-display text-[clamp(2.6rem,7vw,5rem)] leading-[0.95] tracking-[-0.035em]">Trade desk</h1>
        <p className="mt-3 max-w-2xl text-ink-soft">
          Build a two-team trade. SWISH checks CBA salary matching for each side and, separately, what each side gains
          in contract surplus, on-court impact and pick value. Legal and good are different questions.
        </p>
      </div>

      <form action="/trade" method="get" className="space-y-6">
        <div className="grid gap-6 md:grid-cols-2">
          <TeamPanel side="a" team={a} teams={teams} payroll={pa} held={ka} chosen={sideA.players} chosenPicks={list(sp.apk)} cash={sp.ac} tpe={sp.at} />
          <TeamPanel side="b" team={b} teams={teams} payroll={pb} held={kb} chosen={sideB.players} chosenPicks={list(sp.bpk)} cash={sp.bc} tpe={sp.bt} />
        </div>
        <div className="flex flex-wrap items-center gap-4">
          <button className="btn" type="submit">
            {a && b ? "Evaluate trade" : "Load rosters"}
          </button>
          {a && b && (
            <label className="flex items-center gap-2 text-xs">
              <input type="checkbox" name="sim" value="1" defaultChecked={sp.sim === "1"} />
              Also simulate this season&apos;s impact (about 4 s)
            </label>
          )}
        </div>
      </form>

      {error && <p className="box p-4 text-sm">{error}</p>}
      {result && a && b && <Result r={result} a={a} b={b} />}
      {impact && (
        <section className="box box-shadow overflow-x-auto p-5">
          <h2 className="font-display text-2xl tracking-tight">This season, simulated</h2>
          <p className="mt-1 text-xs text-ink-soft">
            {impact.iterations.toLocaleString()} simulations each way, same random draws. Players move now; games already
            played keep their results. Picks and cash don&apos;t change this season.
          </p>
          <table className="num mt-3 w-full min-w-[480px] text-sm">
            <thead>
              <tr className="border-b-2 border-line font-mono text-[11px] uppercase text-ink-soft">
                <th className="py-1 text-left">Team</th>
                <th className="py-1 text-right">Wins</th>
                <th className="py-1 text-right">Playoffs</th>
                <th className="py-1 text-right">Title</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(impact.teams).map(([t, v]) => (
                <tr key={t} className="border-b border-hairline last:border-0">
                  <td className="py-1.5 font-medium">{t}</td>
                  <td className="py-1.5 text-right">
                    {v.wins_mean.before.toFixed(1)} → {v.wins_mean.after.toFixed(1)}
                  </td>
                  <td className="py-1.5 text-right">
                    {(v.p_playoffs.before * 100).toFixed(0)}% → {(v.p_playoffs.after * 100).toFixed(0)}%
                  </td>
                  <td className="py-1.5 text-right">
                    {(v.p_title.before * 100).toFixed(1)}% → {(v.p_title.after * 100).toFixed(1)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}

function TeamPanel({
  side,
  team,
  teams,
  payroll,
  chosen,
  chosenPicks,
  cash,
  held,
  tpe,
}: {
  side: "a" | "b";
  team: string | undefined;
  teams: { abbreviation: string; name: string }[];
  payroll: Payroll | null;
  chosen: number[];
  chosenPicks: string[];
  cash: string | string[] | undefined;
  held: TeamPicks | null;
  tpe: string | string[] | undefined;
}) {
  const color = side === "a" ? "bg-volt text-on-volt" : "bg-orange text-[#0e0e0e]";
  return (
    <section className="box box-shadow p-4">
      <p className={`inline-block border-2 border-line px-2 font-mono text-xs font-semibold uppercase ${color}`}>
        Team {side.toUpperCase()} sends
      </p>
      <select name={side} defaultValue={team ?? ""} className="box mt-3 block w-full px-3 py-2 text-sm" aria-label={`Team ${side}`}>
        <option value="">Choose a team</option>
        {teams.map((t) => (
          <option key={t.abbreviation} value={t.abbreviation}>
            {t.name}
          </option>
        ))}
      </select>
      {payroll && (
        <>
          <ul className="mt-3 max-h-80 overflow-y-auto border-t-2 border-line text-sm">
            {payroll.lines
              .filter((l) => l.player_id !== null && l.roster_status !== "two_way")
              .map((l) => (
                <li key={l.player_id} className="border-b border-hairline last:border-0">
                  <label className="flex cursor-pointer items-center justify-between gap-2 px-1 py-1.5 hover:bg-surface-2">
                    <span className="flex items-center gap-2">
                      <input type="checkbox" name={`${side}p`} value={l.player_id ?? ""} defaultChecked={chosen.includes(l.player_id ?? -1)} />
                      {l.player}
                    </span>
                    <span className="num font-mono text-xs text-ink-soft">
                      {usdM(l.estimate, 1)} {l.kind === "assumed" ? "est." : ""}
                    </span>
                  </label>
                </li>
              ))}
          </ul>
          <fieldset className="mt-3">
            <legend className="font-mono text-[11px] font-semibold uppercase tracking-widest text-ink-soft">
              Draft picks held (from the cited ledger)
            </legend>
            <div className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-xs">
              {(held?.holds ?? []).map((h) => {
                const v = `${h.original}-${h.year}-${h.round}`;
                return (
                  <label key={v} className="flex items-center gap-1">
                    <input type="checkbox" name={`${side}pk`} value={v} defaultChecked={chosenPicks.includes(v)} />
                    {h.original === team ? "" : `${h.original} `}
                    {h.year} {h.round === 1 ? "1st" : "2nd"}
                    {h.status === "inconsistent" ? " ?" : ""}
                  </label>
                );
              })}
            </div>
          </fieldset>
          <label className="mt-3 flex items-center gap-2 text-xs">
            Stored trade exception ($M, if known)
            <input name={`${side}t`} type="number" min={0} step={0.1} defaultValue={typeof tpe === "string" ? tpe : ""} className="box w-24 px-2 py-1" />
          </label>
          <label className="mt-3 flex items-center gap-2 text-xs">
            Cash ($M)
            <input name={`${side}c`} type="number" min={0} step={0.1} defaultValue={typeof cash === "string" ? cash : ""} className="box w-24 px-2 py-1" />
          </label>
          <p className="mt-2 text-[11px] text-ink-soft">
            Picks come from NBA.com trade trackers since July 2021. &ldquo;?&rdquo; marks a chain the source doesn&apos;t
            pin down. Swaps and conditional picks aren&apos;t offered here.
          </p>
        </>
      )}
    </section>
  );
}

function Result({ r, a, b }: { r: TradeEvaluation; a: string; b: string }) {
  return (
    <div className="space-y-6">
      {r.issues.length > 0 && (
        <ul className="box p-4 text-sm">
          {r.issues.map((i) => (
            <li key={i}>⚠ {i}</li>
          ))}
        </ul>
      )}
      {r.pick_checks.length > 0 && (
        <section className="box p-4 text-sm">
          <h2 className="font-display text-xl tracking-tight">Pick ownership</h2>
          <ul className="mt-2 space-y-1">
            {r.pick_checks.map((c) => (
              <li key={`${c.team}${c.pick}`}>
                <span
                  className={`mr-2 inline-block border-2 border-line px-1.5 font-mono text-[10px] font-semibold uppercase ${
                    c.status === "ok" ? "bg-volt text-on-volt" : c.status === "not_held" ? "bg-orange text-[#0e0e0e]" : "bg-surface-2"
                  }`}
                >
                  {c.status.replace("_", " ")}
                </span>
                {c.team} sends {c.pick}: <span className="text-ink-soft">{c.detail}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
      <div className="grid gap-6 md:grid-cols-2">
        {[a, b].map((t) => {
          const l = r.legality[t];
          const v = r.value[t];
          return (
            <section key={t} className="box box-shadow p-5">
              <h2 className="font-display text-3xl tracking-tight">{t}</h2>
              {l && (
                <div className="mt-3">
                  <p
                    className={`inline-block border-2 border-line px-2 py-0.5 font-mono text-xs font-semibold uppercase ${
                      l.status === "legal" ? "bg-volt text-on-volt" : l.status === "illegal" ? "bg-orange text-[#0e0e0e]" : "bg-surface-2"
                    }`}
                  >
                    CBA: {l.status}
                    {l.covered_by ? ` · ${l.covered_by.replace("_", " ")}` : ""}
                  </p>
                  <p className="num mt-2 text-sm">
                    Sends {usdM(l.outgoing)} · takes back {usdM(l.incoming)} · payroll {usdM(l.pre_salary)} → {usdM(l.post_salary)}
                  </p>
                  <ul className="mt-1 text-xs text-ink-soft">
                    {l.options.map((o) => (
                      <li key={o.exception}>
                        {o.exception.replace("_", " ")} ({o.section}): up to {usdM(o.max_incoming)}
                        {o.allowed ? "" : ` · not allowed: ${o.reason}`}
                      </li>
                    ))}
                    {l.notes.map((n) => (
                      <li key={n}>{n}</li>
                    ))}
                    {l.salary_range_note && <li>⚠ {l.salary_range_note}</li>}
                    {l.cash && !l.cash.legal && <li>⚠ cash: {l.cash.reason}</li>}
                  </ul>
                </div>
              )}
              {v && (
                <dl className="num mt-4 grid grid-cols-3 gap-2 border-t-2 border-line pt-3 text-sm">
                  <div>
                    <dt className="font-mono text-[10px] uppercase text-ink-soft">Surplus 26-27</dt>
                    <dd className={v.surplus_change_2026 >= 0 ? "font-medium" : "font-medium text-orange-ink"}>
                      {v.surplus_change_2026 >= 0 ? "+" : ""}
                      {usdM(v.surplus_change_2026, 1)}
                    </dd>
                  </div>
                  <div>
                    <dt className="font-mono text-[10px] uppercase text-ink-soft">Impact (PAR)</dt>
                    <dd className="font-medium">
                      {v.par_change >= 0 ? "+" : ""}
                      {v.par_change.toFixed(0)}
                    </dd>
                  </div>
                  <div>
                    <dt className="font-mono text-[10px] uppercase text-ink-soft">Picks (4-yr PAR)</dt>
                    <dd className="font-medium">
                      {v.pick_par4_change >= 0 ? "+" : ""}
                      {v.pick_par4_change.toFixed(0)}
                    </dd>
                  </div>
                </dl>
              )}
              {v && (
                <ul className="mt-3 space-y-1 text-xs">
                  {v.receives.players.map((p) => (
                    <li key={p.player_id}>
                      + {p.player}: surplus {usdM(p.surplus_2026, 1)}, PAR {p.par?.toFixed(0) ?? "—"} <span className="text-ink-soft">({p.kind})</span>
                    </li>
                  ))}
                  {v.receives.picks.map((p) => (
                    <li key={`${p.original}${p.year}${p.round}`}>
                      + {p.original} {p.year} {p.round === 1 ? "1st" : "2nd"}: {p.par4.toFixed(0)} PAR
                      {p.expected_slot ? `, expected slot ${p.expected_slot.toFixed(1)}` : ""} <span className="text-ink-soft">({p.kind})</span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          );
        })}
      </div>
      <p className="text-xs text-ink-soft">
        Not checked yet: {r.not_checked.join(", ")}. Salaries marked est. come from SWISH&apos;s labelled assumption
        layer. Surplus and PAR are <b>predicted</b>; 2027 first-round values are <b>simulated</b>.
      </p>
    </div>
  );
}
