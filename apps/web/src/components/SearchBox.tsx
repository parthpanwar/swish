/** Plain GET form: works without JavaScript and keeps the query in the URL. */
export function SearchBox({ defaultValue = "", autoFocus = false }: { defaultValue?: string; autoFocus?: boolean }) {
  return (
    <form action="/players" method="get" role="search" className="flex w-full max-w-md items-stretch gap-3">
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
        placeholder="Search a player — try “jokic”"
        className="box w-full px-3 py-2.5 text-[15px] placeholder:text-ink-soft"
      />
      <button type="submit" className="btn shrink-0">
        Find <span aria-hidden>↘</span>
      </button>
    </form>
  );
}
