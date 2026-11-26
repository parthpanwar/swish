import type { Metadata } from "next";
import Link from "next/link";
import { api } from "@/lib/api";
import { ARCH_COLORS, FEATURE_LABEL, seasonLabelOf } from "@/lib/format";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Archetype map" };


type Props = { searchParams: Promise<{ season?: string; a?: string }> };

export default async function ArchetypesPage({ searchParams }: Props) {
  const { season, a } = await searchParams;
  const map = await api.archetypeMap(season ? Number(season) : undefined);
  const focus = a !== undefined ? Number(a) : null;
  const xs = map.points.map((p) => p.x);
  const ys = map.points.map((p) => p.y);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const W = 900;
  const H = 560;
  const pad = 24;
  const sx = (v: number) => pad + ((v - x0) / (x1 - x0 || 1)) * (W - 2 * pad);
  const sy = (v: number) => H - pad - ((v - y0) / (y1 - y0 || 1)) * (H - 2 * pad);
  return (
    <div className="page-in space-y-8">
      <div>
        <p className="font-mono text-xs font-semibold uppercase tracking-widest text-ink-soft">
          Player DNA · {map.season_label}
        </p>
        <h1 className="mt-2 font-display text-[clamp(2.6rem,7vw,5rem)] leading-[0.95] tracking-[-0.035em]">Archetype map</h1>
        <p className="mt-3 max-w-2xl text-ink-soft">
          Every qualified player (≥ 500 minutes) placed by playing style. Nearby dots play alike. Colour is each
          player&apos;s main archetype; most players are blends. Click a colour to highlight it, or a dot to open the
          player.
        </p>
      </div>

      <nav aria-label="Season" className="flex flex-wrap gap-2">
        {map.seasons.map((s) => (
          <Link
            key={s}
            href={`/archetypes?season=${s}${focus !== null ? `&a=${focus}` : ""}`}
            className={`chip ${s === map.season_id ? "chip-volt" : "chip-plain"}`}
          >
            {seasonLabelOf(s)}
          </Link>
        ))}
      </nav>

      <div className="grid gap-6 lg:grid-cols-[1fr_300px]">
        <section className="box box-shadow p-3">
          <svg viewBox={`0 0 ${W} ${H}`} className="block h-auto w-full" role="img" aria-label={`Archetype map, ${map.season_label}`}>
            <rect x={0} y={0} width={W} height={H} fill="var(--surface)" />
            {map.points.map((p) => {
              const dim = focus !== null && p.archetype_id !== focus;
              return (
                <a key={p.player_id} href={`/players/${p.player_id}`}>
                  <circle
                    cx={sx(p.x)}
                    cy={sy(p.y)}
                    r={dim ? 4 : 6}
                    fill={ARCH_COLORS[p.archetype_id % ARCH_COLORS.length]}
                    fillOpacity={dim ? 0.15 : 0.35 + 0.65 * p.membership}
                    stroke="var(--line)"
                    strokeOpacity={dim ? 0.15 : 0.9}
                    strokeWidth={1}
                  >
                    <title>{`${p.name} · ${map.archetypes.find((x) => x.archetype_id === p.archetype_id)?.label ?? ""} ${Math.round(p.membership * 100)}%`}</title>
                  </circle>
                </a>
              );
            })}
          </svg>
          <p className="px-1 pt-2 font-mono text-[11px] text-ink-soft">
            {map.projection} · for display only; archetypes were fitted in the full feature space · faded dots = lower
            membership
          </p>
        </section>

        <aside className="space-y-3">
          {map.archetypes.map((a) => (
            <Link
              key={a.archetype_id}
              href={`/archetypes?season=${map.season_id}${focus === a.archetype_id ? "" : `&a=${a.archetype_id}`}`}
              className={`box press block p-3 ${focus === a.archetype_id ? "box-shadow" : ""}`}
            >
              <div className="flex items-center gap-2">
                <span
                  className="inline-block h-4 w-4 rounded-full border-2 border-line"
                  style={{ background: ARCH_COLORS[a.archetype_id % ARCH_COLORS.length] }}
                />
                <span className="font-display text-lg tracking-tight">{a.label ?? `Archetype ${a.archetype_id}`}</span>
              </div>
              <p className="mt-1 text-xs text-ink-soft">
                {a.top_features
                  .map((f) => `${FEATURE_LABEL[String(f.feature)] ?? f.feature} ${Number(f.z) > 0 ? "+" : ""}${Number(f.z).toFixed(1)}`)
                  .join(" · ")}
              </p>
            </Link>
          ))}
          <p className="text-xs text-ink-soft">Numbers: the archetype&apos;s average z-score on its three most distinctive features.</p>
        </aside>
      </div>
    </div>
  );
}
