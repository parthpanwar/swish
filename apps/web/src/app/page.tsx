import Link from "next/link";
import { Ball } from "@/components/Ball";
import { IntroSplash } from "@/components/IntroSplash";
import { Ribbon } from "@/components/Ribbon";
import { SearchBox } from "@/components/SearchBox";
import { api, type Team } from "@/lib/api";

export const dynamic = "force-dynamic";

const status = (t: Team, name: string) => t.thresholds.find((x) => x.name === name)?.status;
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

function facts(teams: Team[]): string[] {
  const count = (name: string, s: string) => teams.filter((t) => status(t, name) === s).length;
  const missing = teams.reduce((n, t) => n + t.missing_salaries, 0);
  return [
    `${plural(count("tax_level", "above"), "team", "teams")} over the luxury tax`,
    `${count("second_apron", "above")} over the second apron`,
    `${count("tax_level", "uncertain")} could land either side of the tax`,
    `${count("salary_cap", "below")} clearly under the cap`,
    `${plural(missing, "salary", "salaries")} missing`,
    "every salary marked observed or assumed",
  ];
}

const DOORS = [
  { n: "01", href: "/teams", title: "Payroll board", line: "All 30 teams against the cap, tax and aprons." },
  { n: "02", href: "/archetypes", title: "Player DNA", line: "What every player actually does, mapped." },
  { n: "03", href: "/trade", title: "Trade Lab", line: "Build a deal. Check it against the CBA." },
  { n: "04", href: "/gm", title: "AI GM", line: "Ask anything. Every number is checked." },
];

export default async function Home() {
  const teams = await api.teams();
  const withPayroll = teams.filter((t) => t.payroll_estimate !== null);
  return (
    <>
      {/* Outside .page-in: its transform animation would trap position:fixed. */}
      <IntroSplash />
      <div className="page-in flex min-h-[calc(100svh-11rem)] flex-col justify-center gap-10">
        <section className="grid gap-8 lg:grid-cols-[1.4fr_1fr] lg:items-end">
          <div>
            <p className="font-mono text-xs font-semibold uppercase tracking-widest text-ink-soft">
              Front office · 2026-27 season
            </p>
            <h1 className="mt-3 font-display text-[clamp(2.9rem,8vw,6.2rem)] font-normal leading-[0.95] tracking-[-0.035em]">
              <span className="whitespace-nowrap">
                Every payr
                <Ball id="hero-ball" />
                ll
              </span>
              <br />
              in the league.
            </h1>
          </div>
          <div className="space-y-5">
            <p className="max-w-md text-lg leading-snug text-ink-soft">
              All 30 rosters against the cap, tax and aprons — with ranges, sources, and nothing filled in from memory.
            </p>
            <SearchBox />
            <div className="flex flex-wrap gap-3">
              <Link href="/teams" className="btn">
                Explore teams <span aria-hidden>↘</span>
              </Link>
              <Link href="/gm" className="box press px-4 py-2 font-semibold">
                Ask the GM
              </Link>
            </div>
          </div>
        </section>

        <Ribbon items={facts(withPayroll)} />

        <nav aria-label="Explore SWISH" className="grid gap-[2px] border-2 border-line bg-line sm:grid-cols-2 lg:grid-cols-4">
          {DOORS.map((d) => (
            <Link
              key={d.href}
              href={d.href}
              className="group flex flex-col gap-6 bg-surface p-5 transition-colors hover:bg-volt hover:text-on-volt focus-visible:bg-volt focus-visible:text-on-volt"
            >
              <span className="flex items-start justify-between font-mono text-xs font-semibold">
                {d.n}
                <span aria-hidden className="text-lg leading-none transition-transform group-hover:translate-x-1 group-hover:-translate-y-1">
                  ↗
                </span>
              </span>
              <span>
                <span className="block font-display text-3xl leading-none tracking-tight">{d.title}</span>
                <span className="mt-2 block text-sm text-ink-soft group-hover:text-on-volt group-focus-visible:text-on-volt">{d.line}</span>
              </span>
            </Link>
          ))}
        </nav>
      </div>
    </>
  );
}
