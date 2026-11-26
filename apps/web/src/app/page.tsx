import Link from "next/link";
import { KindLegend } from "@/components/Money";
import { PayrollGauge } from "@/components/PayrollGauge";
import { SearchBox } from "@/components/SearchBox";
import { api } from "@/lib/api";
import { THRESHOLD_LABEL, usdM } from "@/lib/format";

export const dynamic = "force-dynamic";

export default async function Home() {
  const teams = await api.teams();
  const withPayroll = teams.filter((t) => t.payroll_estimate !== null);
  return (
    <div className="page-in space-y-10">
      <section className="flex flex-col gap-6 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="font-type text-sm text-ink-soft">The front office · 2026-27</p>
          <h1 className="font-display text-5xl leading-none tracking-wide text-navy md:text-6xl">PAYROLL BOARD</h1>
          <p className="mt-3 max-w-xl text-ink-soft">
            Every team&apos;s 2026-27 payroll from the current roster, against the cap, tax and apron lines. Open a
            team for its ledger, line by line.
          </p>
        </div>
        <SearchBox />
      </section>

      <KindLegend />

      <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {withPayroll.map((t) => {
          const over = t.thresholds.filter((x) => x.status === "above").map((x) => x.name);
          const crossing = t.thresholds.filter((x) => x.status === "uncertain").map((x) => x.name);
          const top = over.at(-1);
          return (
            <li key={t.abbreviation}>
              <Link href={`/teams/${t.abbreviation}`} className="sheet lift block p-4">
                <div className="flex items-baseline justify-between gap-3">
                  <span className="font-display text-2xl tracking-wide">{t.abbreviation}</span>
                  <span className="truncate font-type text-xs text-ink-soft">{t.name}</span>
                </div>
                <div className="mt-2 flex items-baseline justify-between">
                  <span className="num assumed text-lg font-medium">{usdM(t.payroll_estimate)}</span>
                  <span className="num text-xs text-ink-soft">
                    {usdM(t.payroll_low)}–{usdM(t.payroll_high)}
                  </span>
                </div>
                <div className="mt-3">
                  <PayrollGauge
                    compact
                    estimate={t.payroll_estimate!}
                    low={t.payroll_low!}
                    high={t.payroll_high!}
                    thresholds={t.thresholds}
                  />
                </div>
                <p className="mt-2 text-xs text-ink-soft">
                  {[
                    top ? `Over the ${THRESHOLD_LABEL[top]?.toLowerCase()}` : null,
                    !top && crossing.length === 0 ? "Under the salary cap" : null,
                    crossing.length > 0
                      ? `range crosses the ${crossing.map((c) => THRESHOLD_LABEL[c]?.toLowerCase()).join(" and ")}`
                      : null,
                    t.missing_salaries > 0 ? `${t.missing_salaries} salaries missing` : null,
                  ]
                    .filter(Boolean)
                    .map((s, i) => (
                      <span key={i} className={i === 0 && top ? "text-red" : undefined}>
                        {i > 0 ? " · " : ""}
                        {i === 0 ? s!.charAt(0).toUpperCase() + s!.slice(1) : s}
                      </span>
                    ))}
                </p>
              </Link>
            </li>
          );
        })}
      </ul>
      <p className="text-xs text-ink-soft">
        Totals mix observed salaries and labelled assumptions, so each is an estimate with a range. Gauge: dot =
        estimate, orange band = range, solid line = salary cap, dashed lines = tax and aprons.
      </p>
    </div>
  );
}
