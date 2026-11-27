import type { Metadata } from "next";
import Link from "next/link";
import { api, NotFound, type Player, type PlayerHit } from "@/lib/api";
import { FEATURE_LABEL, pct, perGame, seasonLabelOf } from "@/lib/format";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Compare players" };

type Props = { searchParams: Promise<{ a?: string; b?: string; qa?: string; qb?: string }> };

const GROUPS: [string, string[]][] = [
  ["Scoring", ["pts_100", "ts_pct", "fta_rate", "fg3a_rate", "usg_pct"]],
  ["Shot diet", ["rim_share", "paint_share", "mid_share", "corner3_share", "ab3_share"]],
  ["Creation", ["ast_pct", "potential_ast_100", "drives_100", "ball_share", "pullup_share", "catch_shoot_share"]],
  ["Ball security", ["tov_pct", "ast_tov"]],
  ["Rebounding", ["oreb_pct", "dreb_pct"]],
  ["Defence", ["stl_100", "blk_100", "pf_100", "rim_dfga_100", "rim_dfg_pct"]],
];

async function load(id: string | undefined): Promise<Player | null> {
  const n = Number(id);
  if (!id || !Number.isInteger(n) || n <= 0) return null;
  try {
    return await api.player(n);
  } catch (e) {
    if (e instanceof NotFound) return null;
    throw e;
  }
}

function href(params: Record<string, string | number | undefined | null>): string {
  const q = Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== null && v !== "")
    .map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`)
    .join("&");
  return `/compare${q ? `?${q}` : ""}`;
}

export default async function ComparePage({ searchParams }: Props) {
  const { a, b, qa, qb } = await searchParams;
  const [pa, pb] = await Promise.all([load(a), load(b)]);
  const [hitsA, hitsB] = await Promise.all([
    qa && qa.trim().length >= 2 ? api.search(qa.trim()) : Promise.resolve([] as PlayerHit[]),
    qb && qb.trim().length >= 2 ? api.search(qb.trim()) : Promise.resolve([] as PlayerHit[]),
  ]);
  return (
    <div className="page-in space-y-8">
      <div>
        <p className="font-mono text-xs font-semibold uppercase tracking-widest text-ink-soft">Player DNA</p>
        <h1 className="mt-2 font-display text-[clamp(2.6rem,7vw,5rem)] leading-[0.95] tracking-[-0.035em]">Comparison board</h1>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Slot side="a" player={pa} other={b} query={qa} hits={hitsA} />
        <Slot side="b" player={pb} other={a} query={qb} hits={hitsB} />
      </div>

      {pa && pb && <Board a={pa} b={pb} />}
    </div>
  );
}

function Slot({
  side,
  player,
  other,
  query,
  hits,
}: {
  side: "a" | "b";
  player: Player | null;
  other: string | undefined;
  query: string | undefined;
  hits: PlayerHit[];
}) {
  const otherKey = side === "a" ? "b" : "a";
  const color = side === "a" ? "bg-volt text-on-volt" : "bg-orange text-[#0e0e0e]";
  return (
    <section className="box box-shadow p-4">
      <p className={`inline-block border-2 border-line px-2 font-mono text-xs font-semibold uppercase ${color}`}>
        Player {side.toUpperCase()}
      </p>
      {player ? (
        <div className="mt-3">
          <Link href={`/players/${player.player_id}`} className="font-display text-3xl tracking-tight hover:underline">
            {player.name}
          </Link>
          <p className="mt-1 text-sm text-ink-soft">
            {player.team ?? "not on a roster"}
            {player.archetypes[0] && ` · ${player.archetypes[0].label} ${Math.round(player.archetypes[0].membership * 100)}%`}
          </p>
          <Link href={href({ [otherKey]: other })} className="mt-2 inline-block font-mono text-xs text-ink-soft hover:text-ink">
            change player
          </Link>
        </div>
      ) : (
        <form action="/compare" method="get" className="mt-3 flex gap-2">
          {other && <input type="hidden" name={otherKey} value={other} />}
          <input
            name={`q${side}`}
            defaultValue={query}
            minLength={2}
            required
            placeholder="Search a player"
            aria-label={`Search player ${side.toUpperCase()}`}
            className="box w-full px-3 py-2 text-sm"
          />
          <button className="btn shrink-0" type="submit">
            Find
          </button>
        </form>
      )}
      {!player && hits.length > 0 && (
        <ul className="mt-3 border-t-2 border-line">
          {hits.map((h) => (
            <li key={h.player_id} className="border-b border-hairline last:border-0">
              <Link href={href({ [side]: h.player_id, [otherKey]: other })} className="flex justify-between px-1 py-2 text-sm hover:bg-surface-2">
                <span>{h.name}</span>
                <span className="font-mono text-xs text-ink-soft">
                  {h.team ?? ""} {h.from_year}–{h.to_year}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function Board({ a, b }: { a: Player; b: Player }) {
  const ra = a.ratings[0];
  const rb = b.ratings[0];
  const sa = a.seasons.find((s) => s.season_type === "regular");
  const sb = b.seasons.find((s) => s.season_type === "regular");
  const feats = GROUPS.flatMap(([, f]) => f).filter((f) => f in a.profile && f in b.profile);
  const gaps = feats
    .map((f) => ({ f, gap: (b.profile[f] ?? 0) - (a.profile[f] ?? 0) }))
    .sort((x, y) => Math.abs(y.gap) - Math.abs(x.gap));
  const rows: [string, string, string][] = [
    ["Season", sa ? sa.season_label : "—", sb ? sb.season_label : "—"],
    ["PTS / game", perGame(sa?.pts, sa?.gp), perGame(sb?.pts, sb?.gp)],
    ["REB / game", perGame(sa?.reb, sa?.gp), perGame(sb?.reb, sb?.gp)],
    ["AST / game", perGame(sa?.ast, sa?.gp), perGame(sb?.ast, sb?.gp)],
    ["TS%", pct(sa?.ts_pct), pct(sb?.ts_pct)],
    ["Usage", pct(sa?.usg_pct), pct(sb?.usg_pct)],
  ];
  const fmtR = (r: Player["ratings"][number] | undefined) =>
    r ? `${r.net > 0 ? "+" : ""}${r.net.toFixed(1)} (O ${r.o.toFixed(1)}, D ${r.d.toFixed(1)}) · ${r.season_label}` : "—";
  return (
    <>
      <section className="box box-shadow overflow-x-auto">
        <table className="num w-full min-w-[520px] text-sm">
          <thead>
            <tr className="border-b-2 border-line bg-surface-2 font-mono text-[11px] uppercase tracking-wide text-ink-soft">
              <th className="px-4 py-2 text-left font-semibold">Latest regular season</th>
              <th className="px-4 py-2 text-right font-semibold">{a.name}</th>
              <th className="px-4 py-2 text-right font-semibold">{b.name}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(([k, x, y]) => (
              <tr key={k} className="border-b border-hairline last:border-0">
                <td className="px-4 py-2 text-ink-soft">{k}</td>
                <td className="px-4 py-2 text-right font-medium">{x}</td>
                <td className="px-4 py-2 text-right font-medium">{y}</td>
              </tr>
            ))}
            <tr>
              <td className="px-4 py-2 text-ink-soft">SWISH-RAPM net (predicted)</td>
              <td className="px-4 py-2 text-right font-medium text-orange-ink">{fmtR(ra)}</td>
              <td className="px-4 py-2 text-right font-medium text-orange-ink">{fmtR(rb)}</td>
            </tr>
          </tbody>
        </table>
      </section>

      <section className="grid gap-6 lg:grid-cols-[1.6fr_1fr]">
        <div className="box box-shadow p-5">
          <h2 className="font-display text-2xl tracking-tight">Style profile</h2>
          <p className="mt-1 text-xs text-ink-soft">
            Within-season z-scores ({a.profile_season != null && seasonLabelOf(a.profile_season)} vs{" "}
            {b.profile_season != null && seasonLabelOf(b.profile_season)}): 0 = league average among qualified players.
            Top bar = {a.name.split(" ").slice(-1)[0]}, bottom bar = {b.name.split(" ").slice(-1)[0]}.
          </p>
          {feats.length === 0 ? (
            <p className="mt-3 text-sm text-ink-soft">One of these players has no qualified tracking-era season.</p>
          ) : (
            GROUPS.map(([g, fs]) => (
              <div key={g} className="mt-4">
                <h3 className="font-mono text-[11px] font-semibold uppercase tracking-widest text-ink-soft">{g}</h3>
                <ul className="mt-1 space-y-1.5">
                  {fs.filter((f) => feats.includes(f)).map((f) => (
                    <li key={f} className="grid grid-cols-[8.5rem_1fr] items-center gap-3 text-xs">
                      <span className="truncate">{FEATURE_LABEL[f] ?? f}</span>
                      <span className="space-y-0.5">
                        <Bar z={a.profile[f]} color="bg-volt" />
                        <Bar z={b.profile[f]} color="bg-orange" />
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            ))
          )}
        </div>
        <div className="box box-shadow p-5">
          <h2 className="font-display text-2xl tracking-tight">Biggest differences</h2>
          <ol className="mt-3 space-y-2 text-sm">
            {gaps.slice(0, 8).map(({ f, gap }) => (
              <li key={f} className="flex justify-between border-b border-hairline pb-1.5 last:border-0">
                <span>{FEATURE_LABEL[f] ?? f}</span>
                <span className="num font-mono text-xs">
                  {gap > 0 ? b.name.split(" ").slice(-1)[0] : a.name.split(" ").slice(-1)[0]} +{Math.abs(gap).toFixed(1)} SD
                </span>
              </li>
            ))}
          </ol>
        </div>
      </section>
    </>
  );
}

function Bar({ z, color }: { z: number | undefined; color: string }) {
  const v = Math.max(-3, Math.min(3, z ?? 0));
  const left = v < 0 ? 50 + (v / 3) * 50 : 50;
  const width = (Math.abs(v) / 3) * 50;
  return (
    <span className="relative block h-2.5 border border-line bg-surface-2" title={z != null ? z.toFixed(2) : "—"}>
      <span className="absolute inset-y-0 left-1/2 w-px bg-ink-soft" />
      <span className={`absolute inset-y-0 ${color}`} style={{ left: `${left}%`, width: `${width}%` }} />
    </span>
  );
}
