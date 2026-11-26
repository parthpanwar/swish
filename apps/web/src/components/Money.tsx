import { usdM } from "@/lib/format";

type Kind = "observed" | "assumed" | "missing";

/** A salary that always shows what kind of number it is (docs/08 §8.1):
 *  observed = solid ink; assumed = pencil underline plus its range; missing = a stamp. */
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
    return <span className="stamp text-red">missing</span>;
  }
  const hasRange = low != null && high != null && low !== high;
  if (kind === "observed") {
    return (
      <span className="num font-medium text-navy">
        {usdM(value)}
        {hasRange && <span className="ml-1.5 text-xs font-normal text-ink-soft">±{usdM((high - low) / 2, 2)}</span>}
      </span>
    );
  }
  return (
    <span className="num">
      <span className="assumed">{usdM(value)}</span>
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
    <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-ink-soft">
      <span>
        <span className="num font-medium text-navy">$1.00M</span> observed: reported term, cited
      </span>
      <span>
        <span className="num assumed text-ink">$1.00M</span> assumed: labelled rule, with range
      </span>
      <span>
        <span className="stamp text-red">missing</span> unknown, not filled in
      </span>
    </div>
  );
}
