import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { api, NotFound, type Matchup, type Player, type PlayType } from "@/lib/api";
import { heightFtIn, pct, perGame, PLAY_TYPE_LABEL, SEASON_TYPE_LABEL, shotPct } from "@/lib/format";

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

export default async function PlayerPage({ params }: Props) {
  const { id } = await params;
  const p = await load(id);
  const latest = p.seasons.find((s) => s.season_type === "regular");
  const facts = [
    heightFtIn(p.height_in),
    p.weight_lb ? `${p.weight_lb} lb` : null,
    p.draft_year
      ? p.draft_round
        ? `Drafted ${p.draft_year}, round ${p.draft_round}, pick ${p.draft_number}`
        : `${p.draft_year} draft`
      : null,
    p.from_year ? `NBA ${p.from_year}–${p.to_year ?? ""}` : null,
  ].filter(Boolean);
  return (
    <div className="page-in space-y-8">
      <Link href="/players" className="inline-block font-type text-sm text-ink-soft hover:text-ink">
        ← Player files
      </Link>

      {/* Scouting card header */}
      <section className="sheet tape relative grid gap-6 p-6 md:grid-cols-[auto_1fr_auto] md:items-center">
        <div
          aria-hidden
          className="grid h-24 w-24 place-items-center rounded-full border-2 border-dashed border-rule font-display text-3xl text-ink-soft"
        >
          {p.name
            .split(" ")
            .map((w) => w[0])
            .slice(0, 2)
            .join("")}
        </div>
        <div>
          <p className="font-type text-xs uppercase tracking-wider text-ink-soft">Scouting file #{p.player_id}</p>
          <h1 className="font-display text-4xl leading-none tracking-wide text-navy md:text-5xl">{p.name.toUpperCase()}</h1>
          <p className="mt-2 text-sm text-ink-soft">{facts.join(" · ") || "No bio details on file"}</p>
        </div>
        <div className="flex flex-col items-start gap-2 md:items-end">
          {p.team ? (
            <Link href={`/teams/${p.team}`} className="stamp text-navy hover:opacity-80" style={{ fontSize: 14 }}>
              {p.team}
              {p.roster_status === "two_way" ? " · two-way" : ""}
            </Link>
          ) : (
            <span className="stamp text-ink-soft">not on a roster</span>
          )}
          <span className="font-hand text-lg text-orange">archetype: Phase 3</span>
        </div>
      </section>

      {latest && (
        <section aria-label="Latest regular season" className="grid grid-cols-3 gap-3 sm:grid-cols-6">
          {[
            ["PTS", perGame(latest.pts, latest.gp)],
            ["REB", perGame(latest.reb, latest.gp)],
            ["AST", perGame(latest.ast, latest.gp)],
            ["MIN", perGame(latest.min, latest.gp)],
            ["TS%", pct(latest.ts_pct)],
            ["USG%", pct(latest.usg_pct)],
          ].map(([k, v]) => (
            <div key={k} className="sheet p-3">
              <p className="font-type text-xs text-ink-soft">{k}</p>
              <p className="num text-2xl font-semibold text-navy">{v}</p>
            </div>
          ))}
          <p className="col-span-full text-xs text-ink-soft">
            {seasonLabel(latest.season_id)} regular season, {latest.gp} games{latest.teams ? `, ${latest.teams}` : ""}.
            Per-game figures are derived from NBA Stats season totals.
          </p>
        </section>
      )}

      <SeasonTable seasons={p.seasons} />

      <div className="grid gap-6 lg:grid-cols-2">
        <PlayTypes season={p.play_types_season} rows={p.play_types} />
        <section className="sheet p-5">
          <h2 className="font-display text-xl tracking-wide">MATCHUPS</h2>
          {p.matchups_season === null ? (
            <p className="mt-2 text-sm text-ink-soft">No matchup tracking for this player (data starts 2016-17).</p>
          ) : (
            <>
              <p className="font-type text-xs text-ink-soft">{seasonLabel(p.matchups_season)} regular season · NBA tracking, partial possessions</p>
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
    return <p className="sheet p-5 text-ink-soft">No season stats loaded for this player (SWISH covers 2010-11 on).</p>;
  }
  return (
    <section className="sheet overflow-x-auto">
      <h2 className="border-b border-rule px-4 py-3 font-display text-xl tracking-wide">SEASON BY SEASON</h2>
      <table className="num w-full min-w-[860px] text-sm">
        <thead>
          <tr className="border-b border-rule text-right font-type text-xs text-ink-soft">
            <th className="px-3 py-2 text-left font-normal">Season</th>
            <th className="px-3 py-2 text-left font-normal">Team</th>
            {["GP", "MIN", "PTS", "REB", "AST", "STL", "BLK", "TOV", "FG%", "3P%", "FT%", "TS%", "USG%", "NET"].map((h) => (
              <th key={h} className="px-2 py-2 font-normal">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {seasons.map((s) => (
            <tr key={`${s.season_id}-${s.season_type}`} className={`border-b border-rule/60 text-right last:border-0 ${s.season_type !== "regular" ? "text-ink-soft" : ""}`}>
              <td className="whitespace-nowrap px-3 py-1.5 text-left">
                {s.season_label}
                {s.season_type !== "regular" && <span className="ml-1.5 font-type text-xs">{SEASON_TYPE_LABEL[s.season_type]}</span>}
              </td>
              <td className="whitespace-nowrap px-3 py-1.5 text-left font-type text-xs">{s.teams}</td>
              <td className="px-2 py-1.5">{s.gp ?? "—"}</td>
              <td className="px-2 py-1.5">{perGame(s.min, s.gp)}</td>
              <td className="px-2 py-1.5 font-medium">{perGame(s.pts, s.gp)}</td>
              <td className="px-2 py-1.5">{perGame(s.reb, s.gp)}</td>
              <td className="px-2 py-1.5">{perGame(s.ast, s.gp)}</td>
              <td className="px-2 py-1.5">{perGame(s.stl, s.gp)}</td>
              <td className="px-2 py-1.5">{perGame(s.blk, s.gp)}</td>
              <td className="px-2 py-1.5">{perGame(s.tov, s.gp)}</td>
              <td className="px-2 py-1.5">{shotPct(s.fgm, s.fga)}</td>
              <td className="px-2 py-1.5">{shotPct(s.fg3m, s.fg3a)}</td>
              <td className="px-2 py-1.5">{shotPct(s.ftm, s.fta)}</td>
              <td className="px-2 py-1.5">{pct(s.ts_pct)}</td>
              <td className="px-2 py-1.5">{pct(s.usg_pct)}</td>
              <td className="px-2 py-1.5">{s.net_rating ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="border-t border-rule px-4 py-2 text-xs text-ink-soft">
        Per game, from NBA Stats totals. TS%, USG% and net rating are NBA Stats&apos; own advanced figures.
      </p>
    </section>
  );
}

function PlayTypes({ season, rows }: { season: number | null; rows: PlayType[] }) {
  const offense = rows.filter((r) => r.type_grouping === "offensive");
  const maxPoss = Math.max(1, ...offense.map((r) => r.poss ?? 0));
  return (
    <section className="sheet p-5">
      <h2 className="font-display text-xl tracking-wide">OFFENSIVE PLAY TYPES</h2>
      {season === null || offense.length === 0 ? (
        <p className="mt-2 text-sm text-ink-soft">No play-type data (Synergy coverage starts 2012-13).</p>
      ) : (
        <>
          <p className="font-type text-xs text-ink-soft">
            {seasonLabel(season)} regular season · Synergy play types · listed only above the source&apos;s possession threshold
          </p>
          <ul className="mt-4 space-y-2.5">
            {offense.map((r) => (
              <li key={`${r.play_type}-${r.team}`} className="grid grid-cols-[8.5rem_1fr_auto] items-center gap-3 text-sm">
                <span className="truncate">
                  {PLAY_TYPE_LABEL[r.play_type] ?? r.play_type}
                  {offense.filter((o) => o.play_type === r.play_type).length > 1 && (
                    <span className="ml-1 font-type text-xs text-ink-soft">{r.team}</span>
                  )}
                </span>
                <span className="h-2.5 rounded-full bg-rule" aria-hidden>
                  <span className="block h-full rounded-full bg-navy" style={{ width: `${((r.poss ?? 0) / maxPoss) * 100}%` }} />
                </span>
                <span className="num w-36 text-right text-xs text-ink-soft">
                  <span className="text-ink">{r.poss ?? "—"}</span> poss · {r.ppp?.toFixed(2) ?? "—"} PPP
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
    <div className="mt-4">
      <h3 className="font-type text-xs uppercase tracking-wider text-ink-soft">{title}</h3>
      {rows.length === 0 ? (
        <p className="text-sm text-ink-soft">None recorded.</p>
      ) : (
        <table className="num mt-1 w-full text-sm">
          <tbody>
            {rows.slice(0, 5).map((m) => (
              <tr key={m.opponent_id} className="border-b border-rule/60 last:border-0">
                <td className="py-1.5">
                  <Link href={`/players/${m.opponent_id}`} className="hover:text-navy hover:underline">
                    {m.opponent}
                  </Link>
                  {m.quality_flag !== "ok" && <span className="stamp ml-2 text-orange">{m.quality_flag}</span>}
                </td>
                <td className="py-1.5 text-right text-ink-soft">{m.partial_poss?.toFixed(1) ?? "—"} poss</td>
                <td className="py-1.5 text-right text-ink-soft">
                  {m.player_pts ?? "—"} {pointsLabel}
                </td>
                <td className="py-1.5 text-right text-ink-soft">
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
