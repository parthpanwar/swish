/** Plain GET form: works without JavaScript and keeps the query in the URL. */
export function SearchBox({ defaultValue = "", autoFocus = false }: { defaultValue?: string; autoFocus?: boolean }) {
  return (
    <form action="/players" method="get" role="search" className="flex w-full max-w-md gap-2">
      <label htmlFor="q" className="sr-only">
        Search players
      </label>
      <input
        id="q"
        name="q"
        type="search"
        minLength={2}
        required
        defaultValue={defaultValue}
        autoFocus={autoFocus}
        placeholder="Search a player, e.g. Jokić"
        className="sheet w-full px-3 py-2 text-sm placeholder:text-ink-soft"
      />
      <button type="submit" className="rounded bg-navy px-4 py-2 font-type text-sm text-paper-raised hover:opacity-90">
        Find
      </button>
    </form>
  );
}
