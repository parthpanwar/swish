import type { Threshold } from "@/lib/api";
import { THRESHOLD_LABEL, usdM } from "@/lib/format";

// Values are listed next to the gauge (ThresholdStamps), so the marks only need short names.
const SHORT: Record<string, string> = {
  salary_cap: "cap",
  tax_level: "tax",
  first_apron: "1st apron",
  second_apron: "2nd apron",
};

/** Payroll estimate and range against the cap, tax and apron lines. Outlined track, volt band
 *  for the range, ink marker for the estimate, ticks for each line (solid = cap). */
export function PayrollGauge({
  estimate,
  low,
  high,
  thresholds,
  compact = false,
}: {
  estimate: number;
  low: number;
  high: number;
  thresholds: Threshold[];
  compact?: boolean;
}) {
  const values = thresholds.map((t) => t.value);
  const lo = Math.min(low, ...values) * 0.82;
  const hi = Math.max(high, ...values) * 1.04;
  // The compact card gauge draws on a narrow canvas so marks stay legible at ~220px wide.
  const W = compact ? 260 : 1000;
  const H = compact ? 30 : 96;
  const trackH = compact ? 12 : 22;
  const top = compact ? 9 : 37;
  const x = (v: number) => ((v - lo) / (hi - lo)) * W;
  const label = `Payroll estimate ${usdM(estimate)}, range ${usdM(low)} to ${usdM(high)}. ${thresholds
    .map((t) => `${THRESHOLD_LABEL[t.name] ?? t.name} ${usdM(t.value)}: ${t.status}`)
    .join(". ")}.`;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="block h-auto w-full overflow-visible" role="img" aria-label={label}>
      <rect x={1} y={top} width={W - 2} height={trackH} fill="var(--surface-2)" stroke="var(--line)" strokeWidth={2} vectorEffect="non-scaling-stroke" />
      <rect x={x(low)} y={top} width={Math.max(2, x(high) - x(low))} height={trackH} fill="var(--volt)" stroke="var(--line)" strokeWidth={2} vectorEffect="non-scaling-stroke" />
      {thresholds.map((t, i) => (
        <g key={t.name}>
          <line
            x1={x(t.value)}
            x2={x(t.value)}
            y1={top - (compact ? 6 : 12)}
            y2={top + trackH + (compact ? 6 : 12)}
            stroke={t.name === "salary_cap" ? "var(--ink)" : "var(--orange)"}
            strokeWidth={compact ? 2 : 3}
            strokeDasharray={t.name === "salary_cap" ? undefined : compact ? "3 2" : "6 4"}
            vectorEffect="non-scaling-stroke"
          />
          {!compact && (
            <text
              x={x(t.value)}
              y={i % 2 === 0 ? top - 18 : top + trackH + 32}
              textAnchor="middle"
              className="max-sm:hidden"
              fontSize={22}
              fontWeight={600}
              fill="var(--ink-soft)"
              style={{ fontFamily: "var(--font-jetbrains)" }}
            >
              {SHORT[t.name] ?? t.name}
            </text>
          )}
        </g>
      ))}
      <rect
        x={x(estimate) - (compact ? 3 : 5)}
        y={top - (compact ? 3 : 6)}
        width={compact ? 6 : 10}
        height={trackH + (compact ? 6 : 12)}
        fill="var(--ink)"
      />
      <title>{label}</title>
    </svg>
  );
}
