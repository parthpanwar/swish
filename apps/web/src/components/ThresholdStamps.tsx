import type { Threshold } from "@/lib/api";
import { THRESHOLD_LABEL, usdM } from "@/lib/format";

const CHIP: Record<Threshold["status"], string> = {
  below: "chip-volt",
  above: "chip-orange",
  uncertain: "chip-plain",
  unknown: "chip-plain",
};

const WORD: Record<Threshold["status"], string> = {
  below: "under",
  above: "over",
  uncertain: "range crosses",
  unknown: "unknown",
};

/** One chip per line: under / over / range crosses it (judged on the payroll range). */
export function ThresholdStamps({ thresholds }: { thresholds: Threshold[] }) {
  return (
    <ul className="grid gap-2 sm:grid-cols-2">
      {thresholds.map((t) => (
        <li key={t.name} className="flex items-center justify-between gap-3 border-2 border-line bg-surface-2 px-3 py-1.5 text-sm">
          <span>
            {THRESHOLD_LABEL[t.name] ?? t.name}{" "}
            <span className="num font-mono text-xs text-ink-soft">{usdM(t.value, 1)}</span>
          </span>
          <span className={`chip ${CHIP[t.status]}`}>{WORD[t.status]}</span>
        </li>
      ))}
    </ul>
  );
}
