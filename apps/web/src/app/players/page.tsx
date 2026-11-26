import type { Metadata } from "next";
import Link from "next/link";
import { Ball } from "@/components/Ball";
import { SearchBox } from "@/components/SearchBox";
import { api } from "@/lib/api";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Players" };

type Props = { searchParams: Promise<{ q?: string }> };

export default async function PlayersPage({ searchParams }: Props) {
  const { q = "" } = await searchParams;
  const query = q.trim();
  const hits = query.length >= 2 ? await api.search(query) : [];
  return (
    <div className="page-in space-y-8">
      <div>
        <p className="font-mono text-xs font-semibold uppercase tracking-widest text-ink-soft">Player files · 2010-11 on</p>
        <h1 className="mt-2 font-display text-[clamp(2.8rem,8vw,5.6rem)] leading-[0.95] tracking-[-0.035em]">
          Find a pr
          <Ball />
          .
        </h1>
      </div>
      <SearchBox defaultValue={query} autoFocus />
      {query.length >= 2 && (
        <section className="box box-shadow max-w-3xl">
          <div className="border-b-2 border-line bg-volt px-4 py-2 font-mono text-xs font-semibold uppercase tracking-wide text-on-volt">
            {hits.length} {hits.length === 1 ? "match" : "matches"} for “{query}”
          </div>
          {hits.length === 0 ? (
            <p className="p-4 text-ink-soft">No player matches. Try a last name, accents optional.</p>
          ) : (
            <ul>
              {hits.map((h) => (
                <li key={h.player_id} className="border-b border-hairline last:border-0">
                  <Link
                    href={`/players/${h.player_id}`}
                    className="flex items-center justify-between gap-4 px-4 py-3 hover:bg-surface-2"
                  >
                    <span className="font-display text-xl tracking-tight">{h.name}</span>
                    <span className="flex items-center gap-3 font-mono text-xs text-ink-soft">
                      {h.team && <span className="chip chip-volt">{h.team}</span>}
                      <span className="num">
                        {h.from_year ?? "?"}–{h.to_year ?? "?"}
                      </span>
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
      {query.length < 2 && (
        <p className="max-w-xl text-lg text-ink-soft">
          Search by name. Accents are optional: “jokic” finds Nikola Jokić. Players on a current roster come first.
        </p>
      )}
    </div>
  );
}
