import type { Metadata } from "next";
import Link from "next/link";
import { SearchBox } from "@/components/SearchBox";
import { api } from "@/lib/api";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Player files" };

type Props = { searchParams: Promise<{ q?: string }> };

export default async function PlayersPage({ searchParams }: Props) {
  const { q = "" } = await searchParams;
  const query = q.trim();
  const hits = query.length >= 2 ? await api.search(query) : [];
  return (
    <div className="page-in space-y-8">
      <div>
        <p className="font-type text-sm text-ink-soft">The scouting archive</p>
        <h1 className="font-display text-5xl leading-none tracking-wide text-navy md:text-6xl">PLAYER FILES</h1>
      </div>
      <SearchBox defaultValue={query} autoFocus />
      {query.length >= 2 && (
        <section className="sheet tape p-2">
          {hits.length === 0 ? (
            <p className="p-4 text-ink-soft">No player matches “{query}”.</p>
          ) : (
            <ul>
              {hits.map((h) => (
                <li key={h.player_id} className="border-b border-rule/60 last:border-0">
                  <Link href={`/players/${h.player_id}`} className="flex items-baseline justify-between gap-4 px-3 py-2.5 hover:bg-paper">
                    <span className="font-medium">{h.name}</span>
                    <span className="num font-type text-xs text-ink-soft">
                      {h.team ? <span className="mr-3 text-navy">{h.team}</span> : null}
                      {h.from_year ?? "?"}–{h.to_year ?? "?"}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
      {query.length < 2 && (
        <p className="text-ink-soft">
          Search by name. Accents are optional: “jokic” finds Nikola Jokić. Players on a current roster are listed
          first.
        </p>
      )}
    </div>
  );
}
