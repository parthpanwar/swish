import { usdM } from "@/lib/format";

type Kind = "observed" | "assumed" | "missing";

/** A salary that always shows what kind of number it is:
 *  observed = solid and bold; assumed = dashed underline plus its range; missing = a chip. */
export function Money({
  kind,
  value,
  low,
  high,
}: {
  kind: Kind;
  value: number | null;
  low?: number | null;
  high?: number | null;
}) {
  if (kind === "missing" || value === null) {
    return <span className="chip chip-red">missing</span>;
  }
  const hasRange = low != null && high != null && low !== high;
  if (kind === "observed") {
    return (
      <span className="num font-bold">
        {usdM(value)}
        {hasRange && <span className="ml-1.5 text-xs font-normal text-ink-soft">±{usdM((high - low) / 2, 2)}</span>}
      </span>
    );
  }
  return (
    <span className="num">
      <span className="assumed font-medium">{usdM(value)}</span>
      {hasRange && (
        <span className="ml-1.5 text-xs text-ink-soft">
          {usdM(low)}–{usdM(high)}
        </span>
      )}
    </span>
  );
}

export function KindLegend() {
  return (
    <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm text-ink-soft">
      <span>
        <span className="num font-bold text-ink">$1.00M</span> observed · reported, cited
      </span>
      <span>
        <span className="num assumed font-medium text-ink">$1.00M</span> assumed · labelled rule, with range
      </span>
      <span>
        <span className="chip chip-red">missing</span> unknown, never filled in
      </span>
    </div>
  );
}
