import type { Threshold } from "@/lib/api";
import { THRESHOLD_LABEL, usdM } from "@/lib/format";

/** Payroll estimate and range against the cap, tax and apron lines (docs/08 §8.3:
 *  "a ledger-style payroll with tax and apron lines drawn as thresholds"). */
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
  const H = compact ? 28 : 92;
  const barY = compact ? 14 : 44;
  const x = (v: number) => ((v - lo) / (hi - lo)) * W;
  const label = `Payroll estimate ${usdM(estimate)}, range ${usdM(low)} to ${usdM(high)}. ${thresholds
    .map((t) => `${THRESHOLD_LABEL[t.name] ?? t.name} ${usdM(t.value)}: ${t.status}`)
    .join(". ")}.`;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="block h-auto w-full" role="img" aria-label={label}>
      <line x1={0} x2={W} y1={barY} y2={barY} stroke="var(--rule)" strokeWidth={compact ? 6 : 10} strokeLinecap="round" />
      {/* range whisker */}
      <line x1={x(low)} x2={x(high)} y1={barY} y2={barY} stroke="var(--orange)" strokeOpacity={0.45} strokeWidth={compact ? 6 : 10} />
      {thresholds.map((t, i) => (
        <g key={t.name}>
          <line
            x1={x(t.value)}
            x2={x(t.value)}
            y1={barY - (compact ? 10 : 18)}
            y2={barY + (compact ? 10 : 18)}
            stroke={t.name === "salary_cap" ? "var(--navy)" : "var(--red)"}
            strokeWidth={2}
            strokeDasharray={t.name === "salary_cap" ? undefined : "4 3"}
            vectorEffect="non-scaling-stroke"
          />
          {!compact && (
            <text
              x={x(t.value)}
              y={i % 2 === 0 ? barY - 24 : barY + 34}
              textAnchor="middle"
              className="max-sm:hidden"
              fontSize={19}
              fill="var(--ink-soft)"
              style={{ fontFamily: "var(--font-plex-mono)" }}
            >
              {(THRESHOLD_LABEL[t.name] ?? t.name).replace("Salary ", "")} {usdM(t.value, 1)}
            </text>
          )}
        </g>
      ))}
      <circle cx={x(estimate)} cy={barY} r={compact ? 6 : 9} fill="var(--navy)" stroke="var(--paper-raised)" strokeWidth={2} vectorEffect="non-scaling-stroke" />
    </svg>
  );
}
