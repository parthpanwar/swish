import Link from "next/link";
import { Ball } from "@/components/Ball";
import { IntroSplash } from "@/components/IntroSplash";
import { KindLegend } from "@/components/Money";
import { PayrollGauge } from "@/components/PayrollGauge";
import { Ribbon } from "@/components/Ribbon";
import { SearchBox } from "@/components/SearchBox";
import { api, type Team } from "@/lib/api";
import { THRESHOLD_LABEL, usdM } from "@/lib/format";

export const dynamic = "force-dynamic";

const status = (t: Team, name: string) => t.thresholds.find((x) => x.name === name)?.status;

function headline(t: Team): { text: string; chip: string } {
  const over = t.thresholds.filter((x) => x.status === "above").map((x) => x.name);
  const top = over.at(-1);
  if (top === "second_apron") return { text: "over 2nd apron", chip: "chip-orange" };
  if (top === "first_apron") return { text: "over 1st apron", chip: "chip-orange" };
  if (top === "tax_level") return { text: "taxpayer", chip: "chip-orange" };
  if (t.thresholds.every((x) => x.status === "below")) return { text: "cap room", chip: "chip-volt" };
  if (top === "salary_cap") return { text: "over the cap", chip: "chip-plain" };
  return { text: "near the cap", chip: "chip-plain" };
}

function facts(teams: Team[]): string[] {
  const count = (name: string, s: string) => teams.filter((t) => status(t, name) === s).length;
  const missing = teams.reduce((n, t) => n + t.missing_salaries, 0);
  return [
    `${count("tax_level", "above")} teams over the luxury tax`,
    `${count("second_apron", "above")} over the second apron`,
    `${count("tax_level", "uncertain")} could land either side of the tax`,
    `${count("salary_cap", "below")} clearly under the cap`,
    `${missing} salaries missing`,
    "every salary marked observed or assumed",
  ];
}

export default async function Home() {
  const teams = await api.teams();
  const withPayroll = teams.filter((t) => t.payroll_estimate !== null);
  return (
    <>
      {/* Outside .page-in: its transform animation would trap position:fixed. */}
      <IntroSplash />
      <div className="page-in">
      <section className="grid gap-8 pb-4 lg:grid-cols-[1.4fr_1fr] lg:items-end">
        <div>
          <p className="font-mono text-xs font-semibold uppercase tracking-widest text-ink-soft">
            Front office · 2026-27 season
          </p>
          <h1 className="mt-3 font-display text-[clamp(2.9rem,8vw,6.2rem)] font-normal leading-[0.95] tracking-[-0.035em]">
            Every payr
            <Ball id="hero-ball" />
            ll
            <br />
            in the league.
          </h1>
        </div>
        <div className="space-y-5">
          <p className="max-w-md text-lg leading-snug text-ink-soft">
            All 30 rosters against the cap, tax and aprons — with ranges, sources, and nothing filled in from memory.
          </p>
          <SearchBox />
          <Link href="#teams" className="btn">
            Explore teams <span aria-hidden>↘</span>
          </Link>
        </div>
      </section>

      <Ribbon items={facts(withPayroll)} />

      <div className="mt-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between" id="teams">
        <h2 className="font-display text-4xl tracking-tight">The board</h2>
        <KindLegend />
      </div>

      <ul className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {withPayroll.map((t) => {
          const h = headline(t);
          const crossing = t.thresholds.filter((x) => x.status === "uncertain").map((x) => x.name);
          return (
            <li key={t.abbreviation}>
              <Link href={`/teams/${t.abbreviation}`} className="box box-shadow press block p-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <span className="font-display text-4xl font-semibold leading-none tracking-tight">{t.abbreviation}</span>
                    <span className="mt-1 block font-mono text-[11px] uppercase tracking-wide text-ink-soft">{t.name}</span>
                  </div>
                  <span className={`chip ${h.chip}`}>{h.text}</span>
                </div>
                <div className="mt-4 flex items-baseline justify-between gap-2">
                  <span className="num assumed text-2xl font-semibold">{usdM(t.payroll_estimate)}</span>
                  <span className="num font-mono text-[11px] text-ink-soft">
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
                <p className="mt-2 min-h-5 text-xs text-ink-soft">
                  {crossing.length > 0
                    ? `Range crosses the ${crossing.map((c) => THRESHOLD_LABEL[c]?.toLowerCase()).join(" and ")}`
                    : "Range clear of every line"}
                  {t.missing_salaries > 0 && <span className="text-red"> · {t.missing_salaries} salaries missing</span>}
                </p>
              </Link>
            </li>
          );
        })}
      </ul>
      <p className="mt-8 max-w-3xl text-xs text-ink-soft">
        Totals mix observed salaries and labelled assumptions, so each is an estimate with a range. Gauge: volt band =
        range, black bar = estimate, solid line = salary cap, dashed orange lines = tax and aprons.
      </p>
      </div>
    </>
  );
}
