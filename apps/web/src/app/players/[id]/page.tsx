import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { api, NotFound, type Matchup, type Player, type PlayType } from "@/lib/api";
import {
  FEATURE_LABEL,
  heightFtIn,
  pct,
  perGame,
  PLAY_TYPE_LABEL,
  SEASON_TYPE_LABEL,
  seasonLabelOf,
  shotPct,
  usdM,
} from "@/lib/format";

export const dynamic = "force-dynamic";

type Props = { params: Promise<{ id: string }> };

async function load(id: string): Promise<Player> {
  const n = Number(id);
  if (!Number.isInteger(n) || n <= 0) notFound();
  try {
    return await api.player(n);
  } catch (e) {
    if (e instanceof NotFound) notFound();
    throw e;
  }
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  try {
    const p = await load(id);
    return { title: p.name };
  } catch {
    return { title: "Player" };
  }
}

function seasonLabel(id: number) {
  return `${id}-${String((id + 1) % 100).padStart(2, "0")}`;
}

const label = "font-mono text-[11px] font-semibold uppercase tracking-widest text-ink-soft";

export default async function PlayerPage({ params }: Props) {
  const { id } = await params;
  const p = await load(id);
  const latest = p.seasons.find((s) => s.season_type === "regular");
  const initials = p.name
    .split(" ")
    .map((w) => w[0])
    .slice(0, 2)
    .join("");
  const facts = [
    heightFtIn(p.height_in),
    p.weight_lb ? `${p.weight_lb} lb` : null,
    p.draft_year
      ? p.draft_round
        ? `Drafted ${p.draft_year} · R${p.draft_round} #${p.draft_number}`
        : `${p.draft_year} draft`
      : null,
    p.from_year ? `NBA ${p.from_year}–${p.to_year ?? ""}` : null,
  ].filter(Boolean);
  return (
    <div className="page-in space-y-10">
      <Link href="/players" className="inline-block font-mono text-xs font-semibold uppercase tracking-wide text-ink-soft hover:text-ink">
        ← Players
      </Link>

      <section className="grid gap-6 md:grid-cols-[auto_1fr] md:items-center">
        <div
          aria-hidden
          className="grid h-28 w-28 place-items-center rounded-full border-2 border-line bg-volt font-display text-4xl font-semibold text-on-volt shadow-[5px_5px_0_var(--shadow-color)]"
        >
          {initials}
        </div>
        <div>
          <p className={label}>Player file #{p.player_id}</p>
          <h1 className="mt-1 font-display text-[clamp(2.6rem,7vw,5rem)] leading-[0.95] tracking-[-0.035em]">{p.name}</h1>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            {p.team ? (
              <Link href={`/teams/${p.team}`} className="chip chip-volt">
                {p.team}
                {p.roster_status === "two_way" ? " · two-way" : ""} ↗
              </Link>
            ) : (
              <span className="chip chip-plain">not on a roster</span>
            )}
            {p.archetypes[0] ? (
              <a href="#dna" className="chip chip-orange">
                {p.archetypes[0].label ?? `archetype ${p.archetypes[0].archetype_id}`} ·{" "}
                {Math.round(p.archetypes[0].membership * 100)}%
              </a>
            ) : (
              <span className="chip chip-plain">no archetype (under 500 min or pre-2013)</span>
            )}
            <span className="text-sm text-ink-soft">{facts.join(" · ") || "No bio details on file"}</span>
            <Link href={`/compare?a=${p.player_id}`} className="chip chip-plain hover:bg-surface-2">
              compare ↘
            </Link>
          </div>
        </div>
      </section>

      {latest && (
        <section aria-label="Latest regular season">
          <div className="grid grid-cols-3 gap-4 sm:grid-cols-6">
            {[
              ["PTS", perGame(latest.pts, latest.gp)],
              ["REB", perGame(latest.reb, latest.gp)],
              ["AST", perGame(latest.ast, latest.gp)],
              ["MIN", perGame(latest.min, latest.gp)],
              ["TS%", pct(latest.ts_pct)],
              ["USG%", pct(latest.usg_pct)],
            ].map(([k, v], i) => (
              <div key={k} className={`box box-shadow p-3 ${i === 0 ? "bg-volt text-on-volt" : ""}`}>
                <p className={`font-mono text-[11px] font-semibold uppercase tracking-widest ${i === 0 ? "" : "text-ink-soft"}`}>{k}</p>
                <p className="num mt-1 font-display text-2xl font-semibold tracking-tight sm:text-3xl">{v}</p>
              </div>
            ))}
          </div>
          <p className="mt-4 text-xs text-ink-soft">
            {seasonLabel(latest.season_id)} regular season, {latest.gp} games{latest.teams ? `, ${latest.teams}` : ""}.
            Per-game figures are derived from NBA Stats season totals.
          </p>
        </section>
      )}

      {p.ratings.length > 0 && <Impact p={p} />}

      {p.archetypes.length > 0 && <Dna p={p} />}

      <SeasonTable seasons={p.seasons} />

      <div className="grid gap-8 lg:grid-cols-2">
        <PlayTypes season={p.play_types_season} rows={p.play_types} />
        <section className="box box-shadow p-5">
          <h2 className="font-display text-2xl tracking-tight">Matchups</h2>
          {p.matchups_season === null ? (
            <p className="mt-2 text-sm text-ink-soft">No matchup tracking for this player (data starts 2016-17).</p>
          ) : (
            <>
              <p className="mt-1 text-xs text-ink-soft">
                {seasonLabel(p.matchups_season)} regular season · NBA tracking · partial possessions
              </p>
              <MatchupList title="Guarded most by" rows={p.guarded_by} pointsLabel="pts scored" />
              <MatchupList title="Guarded most" rows={p.guarding} pointsLabel="pts allowed" />
            </>
          )}
        </section>
      </div>
    </div>
  );
}

function SeasonTable({ seasons }: { seasons: Player["seasons"] }) {
  if (seasons.length === 0) {
    return <p className="box p-5 text-ink-soft">No season stats loaded for this player (SWISH covers 2010-11 on).</p>;
  }
  return (
    <section className="box box-shadow overflow-x-auto">
      <div className="flex items-baseline justify-between border-b-2 border-line px-4 py-3">
        <h2 className="font-display text-2xl tracking-tight">Season by season</h2>
        <span className="font-mono text-xs text-ink-soft">per game</span>
      </div>
      <table className="num w-full min-w-[860px] text-sm">
        <thead>
          <tr className="border-b-2 border-line bg-surface-2 text-right font-mono text-[11px] uppercase tracking-wide text-ink-soft">
            <th className="px-3 py-2 text-left font-semibold">Season</th>
            <th className="px-3 py-2 text-left font-semibold">Team</th>
            {["GP", "MIN", "PTS", "REB", "AST", "STL", "BLK", "TOV", "FG%", "3P%", "FT%", "TS%", "USG%", "NET"].map((h) => (
              <th key={h} className="px-2 py-2 font-semibold">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {seasons.map((s) => (
            <tr
              key={`${s.season_id}-${s.season_type}`}
              className={`border-b border-hairline text-right last:border-0 hover:bg-surface-2 ${s.season_type !== "regular" ? "text-ink-soft" : ""}`}
            >
              <td className="whitespace-nowrap px-3 py-2 text-left font-medium">
                {s.season_label}
                {s.season_type !== "regular" && (
                  <span className="ml-2 font-mono text-[10px] font-semibold uppercase">{SEASON_TYPE_LABEL[s.season_type]}</span>
                )}
              </td>
              <td className="whitespace-nowrap px-3 py-2 text-left font-mono text-xs">{s.teams}</td>
              <td className="px-2 py-2">{s.gp ?? "—"}</td>
              <td className="px-2 py-2">{perGame(s.min, s.gp)}</td>
              <td className="px-2 py-2 font-bold">{perGame(s.pts, s.gp)}</td>
              <td className="px-2 py-2">{perGame(s.reb, s.gp)}</td>
              <td className="px-2 py-2">{perGame(s.ast, s.gp)}</td>
              <td className="px-2 py-2">{perGame(s.stl, s.gp)}</td>
              <td className="px-2 py-2">{perGame(s.blk, s.gp)}</td>
              <td className="px-2 py-2">{perGame(s.tov, s.gp)}</td>
              <td className="px-2 py-2">{shotPct(s.fgm, s.fga)}</td>
              <td className="px-2 py-2">{shotPct(s.fg3m, s.fg3a)}</td>
              <td className="px-2 py-2">{shotPct(s.ftm, s.fta)}</td>
              <td className="px-2 py-2">{pct(s.ts_pct)}</td>
              <td className="px-2 py-2">{pct(s.usg_pct)}</td>
              <td className="px-2 py-2">{s.net_rating ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="border-t-2 border-line px-4 py-2 text-xs text-ink-soft">
        Per game, from NBA Stats totals. TS%, USG% and net rating are NBA Stats&apos; own advanced figures.
      </p>
    </section>
  );
}

function PlayTypes({ season, rows }: { season: number | null; rows: PlayType[] }) {
  const offense = rows.filter((r) => r.type_grouping === "offensive");
  const maxPoss = Math.max(1, ...offense.map((r) => r.poss ?? 0));
  return (
    <section className="box box-shadow p-5">
      <h2 className="font-display text-2xl tracking-tight">Offensive play types</h2>
      {season === null || offense.length === 0 ? (
        <p className="mt-2 text-sm text-ink-soft">No play-type data (Synergy coverage starts 2012-13).</p>
      ) : (
        <>
          <p className="mt-1 text-xs text-ink-soft">
            {seasonLabel(season)} regular season · Synergy · listed only above the source&apos;s possession threshold
          </p>
          <ul className="mt-5 space-y-3">
            {offense.map((r) => (
              <li
                key={`${r.play_type}-${r.team}`}
                className="grid grid-cols-[8.5rem_1fr] items-center gap-x-3 gap-y-1 text-sm sm:grid-cols-[8.5rem_1fr_auto]"
              >
                <span className="truncate font-medium">
                  {PLAY_TYPE_LABEL[r.play_type] ?? r.play_type}
                  {offense.filter((o) => o.play_type === r.play_type).length > 1 && (
                    <span className="ml-1 font-mono text-xs text-ink-soft">{r.team}</span>
                  )}
                </span>
                <span className="h-4 border-2 border-line bg-surface-2" aria-hidden>
                  <span className="block h-full bg-volt" style={{ width: `${((r.poss ?? 0) / maxPoss) * 100}%` }} />
                </span>
                <span className="num col-span-2 whitespace-nowrap text-right font-mono text-[11px] text-ink-soft sm:col-span-1">
                  <span className="font-semibold text-ink">{r.poss ?? "—"}</span> poss · {r.ppp?.toFixed(2) ?? "—"} PPP
                  {r.percentile !== null && <span> · {Math.round(r.percentile * 100)}th</span>}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

function MatchupList({ title, rows, pointsLabel }: { title: string; rows: Matchup[]; pointsLabel: string }) {
  return (
    <div className="mt-5">
      <h3 className={label}>{title}</h3>
      {rows.length === 0 ? (
        <p className="mt-1 text-sm text-ink-soft">None recorded.</p>
      ) : (
        <table className="num mt-1 w-full text-sm">
          <tbody>
            {rows.slice(0, 5).map((m) => (
              <tr key={m.opponent_id} className="border-b border-hairline last:border-0">
                <td className="py-2">
                  <Link href={`/players/${m.opponent_id}`} className="font-medium decoration-2 underline-offset-4 hover:underline">
                    {m.opponent}
                  </Link>
                  {m.quality_flag !== "ok" && <span className="chip chip-orange ml-2">{m.quality_flag}</span>}
                </td>
                <td className="py-2 text-right font-mono text-xs text-ink-soft">{m.partial_poss?.toFixed(1) ?? "—"} poss</td>
                <td className="py-2 text-right font-mono text-xs text-ink-soft">
                  {m.player_pts ?? "—"} {pointsLabel}
                </td>
                <td className="py-2 text-right font-mono text-xs text-ink-soft">
                  {m.fgm ?? 0}/{m.fga ?? 0} FG
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

type Gap = { feature?: unknown; gap?: unknown };

function gapText(g: Gap): string {
  const f = String(g.feature ?? "");
  const v = Number(g.gap ?? 0);
  return `${FEATURE_LABEL[f] ?? f} ${v > 0 ? "+" : ""}${v.toFixed(1)}`;
}

function Dna({ p }: { p: Player }) {
  return (
    <section id="dna" className="grid gap-8 lg:grid-cols-[1fr_1.4fr]">
      <div className="box box-shadow p-5">
        <h2 className="font-display text-2xl tracking-tight">Archetype mix</h2>
        <p className="mt-1 text-xs text-ink-soft">
          {p.archetype_season != null && seasonLabelOf(p.archetype_season)} · soft membership from the archetype
          model; players are blends
        </p>
        <ul className="mt-5 space-y-3">
          {p.archetypes.map((a) => (
            <li key={a.archetype_id} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-1 text-sm">
              <span className="font-medium">{a.label ?? `Archetype ${a.archetype_id}`}</span>
              <span className="num font-mono text-xs text-ink-soft">{Math.round(a.membership * 100)}%</span>
              <span className="col-span-2 h-4 border-2 border-line bg-surface-2" aria-hidden>
                <span className="block h-full bg-volt" style={{ width: `${a.membership * 100}%` }} />
              </span>
            </li>
          ))}
        </ul>
      </div>
      <div className="box box-shadow p-5">
        <h2 className="font-display text-2xl tracking-tight">Comparables</h2>
        <p className="mt-1 text-xs text-ink-soft">
          Most similar player-seasons to {p.similar_season != null && seasonLabelOf(p.similar_season)} · style, not
          level · gaps in standard deviations vs their season
        </p>
        <ol className="mt-4">
          {p.similar.map((c) => (
            <li key={`${c.player_id}-${c.season_id}`} className="border-b border-hairline py-2.5 last:border-0">
              <div className="flex items-baseline justify-between gap-3">
                <Link href={`/players/${c.player_id}`} className="font-medium decoration-2 underline-offset-4 hover:underline">
                  <span className="num mr-2 font-mono text-xs text-ink-soft">{c.rank}</span>
                  {c.name}
                </Link>
                <span className="num font-mono text-xs text-ink-soft">
                  {c.season_label} · dist {c.distance.toFixed(2)}
                </span>
              </div>
              <p className="mt-1 text-xs text-ink-soft">
                Alike: {c.most_alike.map((g) => FEATURE_LABEL[String((g as Gap).feature)] ?? String((g as Gap).feature)).join(", ")}
                {" · "}Differs: {c.most_different.map((g) => gapText(g as Gap)).join(", ")}
              </p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

function signed(v: number): string {
  return `${v > 0 ? "+" : ""}${v.toFixed(1)}`;
}

function Impact({ p }: { p: Player }) {
  const latest = p.ratings[0];
  const se = (a: number | null | undefined, b: number | null | undefined) =>
    a != null && b != null ? Math.sqrt(a * a + b * b) : null;
  const netSe = se(latest.se_o, latest.se_d);
  const max = Math.max(4, ...p.ratings.map((r) => Math.abs(r.net) + (se(r.se_o, r.se_d) ?? 0)));
  return (
    <section className="box box-shadow p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-display text-2xl tracking-tight">Impact · SWISH-RAPM</h2>
        <span className="font-mono text-xs text-ink-soft">
          points per 100 possessions vs an average player · predicted, with ±1 SE
        </span>
      </div>
      <div className="mt-4 grid grid-cols-3 gap-4">
        {[
          ["Net", latest.net, netSe],
          ["Offence", latest.o, latest.se_o],
          ["Defence", latest.d, latest.se_d],
        ].map(([k, v, e], i) => (
          <div key={String(k)} className={`border-2 border-line p-3 ${i === 0 ? "bg-orange text-[#0e0e0e]" : "bg-surface-2"}`}>
            <p className="font-mono text-[11px] font-semibold uppercase tracking-widest">{String(k)}</p>
            <p className="num mt-1 font-display text-3xl font-semibold tracking-tight">
              {signed(Number(v))}
              {e != null && <span className="ml-1.5 align-middle font-mono text-xs font-normal">±{Number(e).toFixed(1)}</span>}
            </p>
          </div>
        ))}
      </div>
      <p className="mt-2 text-xs text-ink-soft">
        {latest.season_label} window (that season and the two before it, older seasons weighted less) ·{" "}
        {Math.round(latest.possessions).toLocaleString()} possessions that season
      </p>
      {p.undervaluation[0] && <UnderLine u={p.undervaluation[0]} />}
      {p.contract && <ContractLine c={p.contract} />}
      <ul className="mt-5 space-y-1.5" aria-label="Net rating by season">
        {p.ratings.map((r) => {
          const e = se(r.se_o, r.se_d) ?? 0;
          const left = 50 + ((Math.min(r.net, 0) - 0) / max) * 50;
          const width = (Math.abs(r.net) / max) * 50;
          return (
            <li key={r.season_id} className="grid grid-cols-[5.5rem_1fr_4.5rem] items-center gap-3 text-xs">
              <span className="num font-mono text-ink-soft">{r.season_label}</span>
              <span className="relative h-3 border-2 border-line bg-surface-2" aria-hidden>
                <span className="absolute inset-y-0 left-1/2 w-px bg-ink-soft" />
                <span
                  className={`absolute inset-y-0 ${r.net >= 0 ? "bg-orange" : "bg-red"}`}
                  style={{ left: `${left}%`, width: `${width}%` }}
                />
                <span
                  className="absolute top-1/2 h-0.5 -translate-y-1/2 bg-ink"
                  style={{ left: `${50 + ((r.net - e) / max) * 50}%`, width: `${((2 * e) / max) * 50}%` }}
                />
              </span>
              <span className="num text-right font-mono">{signed(r.net)}</span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

const CONV_LABEL: Record<string, string> = {
  ppg: "points/game",
  rpg: "rebounds/game",
  apg: "assists/game",
  mpg: "minutes/game",
  gp: "games",
  team_win_pct: "team win %",
  age: "age",
};

function UnderLine({ u }: { u: Player["undervaluation"][number] }) {
  const up = u.undervaluation >= 0;
  return (
    <div className="mt-4 border-2 border-line bg-surface-2 p-3 text-sm">
      <p>
        <span className="font-mono text-[11px] font-semibold uppercase tracking-widest text-ink-soft">
          Undervaluation · {u.season_label}
        </span>
      </p>
      <p className="mt-1">
        <span className={`num font-display text-2xl font-semibold ${up ? "text-orange-ink" : "text-red"}`}>
          {up ? "+" : ""}
          {u.undervaluation.toFixed(0)}
        </span>{" "}
        impact points vs what the box score suggests ({Math.round(u.percentile * 100)}th percentile that season)
      </p>
      <p className="mt-1 text-xs text-ink-soft">
        Impact {u.value.toFixed(0)} vs conventional estimate {u.conventional.toFixed(0)} · conventional estimate driven by{" "}
        {u.drivers
          .map((d) => {
            const c = Number(d.contribution);
            return `${CONV_LABEL[String(d.feature)] ?? String(d.feature)} ${c > 0 ? "+" : ""}${c.toFixed(0)}`;
          })
          .join(", ")}
      </p>
    </div>
  );
}

function ContractLine({ c }: { c: NonNullable<Player["contract"]> }) {
  const up = c.surplus >= 0;
  return (
    <div className="mt-3 border-2 border-line bg-surface-2 p-3 text-sm">
      <p className="font-mono text-[11px] font-semibold uppercase tracking-widest text-ink-soft">
        Contract value · {c.season_label} · predicted
      </p>
      <p className="mt-1">
        <span className={`num font-display text-2xl font-semibold ${up ? "text-orange-ink" : "text-red"}`}>
          {up ? "+" : ""}
          {usdM(c.surplus, 1)}
        </span>{" "}
        surplus: open-market value {usdM(c.market_value, 1)} vs salary {usdM(c.salary, 1)}
      </p>
      <p className="mt-1 text-xs text-ink-soft">
        Range {usdM(c.surplus_low, 1)} to {usdM(c.surplus_high, 1)} (salary estimate range only). Expected impact over the
        next two seasons: {c.par.toFixed(0)} points above replacement. Market curve fitted on open-market signings.
      </p>
    </div>
  );
}
