/** Diagonal volt ticker (after the reference's sale banner). Items must be real, computed
 *  facts; the list is doubled so the loop is seamless. Decorative copy is hidden from screen
 *  readers, which get the plain list once. */
export function Ribbon({ items }: { items: string[] }) {
  const run = [...items, ...items];
  return (
    <div className="pointer-events-none relative -mx-4 my-2 h-28 overflow-hidden sm:mx-0">
      <p className="sr-only">{items.join(". ")}</p>
      <div className="ribbon absolute left-[-10%] top-1/2 w-[120%] -translate-y-1/2 -rotate-[4deg] py-2" aria-hidden>
        <div className="ribbon-track">
          {run.map((t, i) => (
            <span key={i} className="flex items-center gap-6 pr-6 font-display text-2xl font-medium tracking-tight sm:text-3xl">
              {t}
              <span className="inline-block h-3 w-3 rounded-full border-2 border-[#0e0e0e] bg-orange" />
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
