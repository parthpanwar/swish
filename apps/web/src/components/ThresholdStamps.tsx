import type { Threshold } from "@/lib/api";
import { THRESHOLD_LABEL, usdM } from "@/lib/format";

const TONE: Record<Threshold["status"], string> = {
  below: "text-green-ink",
  above: "text-red",
  uncertain: "text-orange",
  unknown: "text-ink-soft",
};

const WORD: Record<Threshold["status"], string> = {
  below: "under",
  above: "over",
  uncertain: "range crosses",
  unknown: "unknown",
};

/** One stamp per line: under / over / range crosses it (the payroll range, not just the point). */
export function ThresholdStamps({ thresholds }: { thresholds: Threshold[] }) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-2">
      {thresholds.map((t) => (
        <li key={t.name} className="flex items-center gap-2 text-sm">
          <span className="text-ink-soft">
            {THRESHOLD_LABEL[t.name] ?? t.name} <span className="num text-ink">{usdM(t.value, 1)}</span>
          </span>
          <span className={`stamp ${TONE[t.status]}`}>{WORD[t.status]}</span>
        </li>
      ))}
    </ul>
  );
}
