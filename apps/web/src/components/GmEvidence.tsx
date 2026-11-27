import type { GmAnswer } from "@/lib/api";

type Call = GmAnswer["tool_calls"][number];
type Row = Record<string, unknown>;

/** What each GM tool looks up, in words. */
const TITLES: Record<string, string> = {
  list_teams: "Team payrolls and cap space",
  team_payroll: "Team payroll",
  search_players: "Player search",
  player_profile: "Player profile",
  most_undervalued: "Biggest contract bargains",
  contract_surplus: "Contract value",
  season_outlook: "Season projections",
  franchise_outlook: "Multi-season outlook",
  evaluate_trade: "Trade legality check",
  team_picks: "Draft picks owned",
  trade_targets: "Trade targets",
  team_exceptions: "Salary-cap exceptions",
  trade_season_impact: "Trade's effect on the season",
  search_trades: "Trade search",
};

const HIDDEN = /(^|_)id$|_ids$/;
const words = (k: string) => k.replace(/_/g, " ");
const isRow = (x: unknown): x is Row => typeof x === "object" && x !== null && !Array.isArray(x);
const isScalar = (x: unknown) => x === null || ["string", "number", "boolean"].includes(typeof x);

function cell(v: unknown): string {
  if (v === null || v === undefined || v === "") return "—";
  if (typeof v === "boolean") return v ? "yes" : "no";
  if (Array.isArray(v)) return v.every(isScalar) ? v.map(cell).join(", ") : `${v.length} items`;
  if (isRow(v)) return `${Object.keys(v).length} fields`;
  return String(v);
}

function argText(args: Record<string, unknown>): string {
  return Object.entries(args)
    .map(([k, v]) => `${words(k)}: ${typeof v === "string" ? words(v) : cell(v)}`)
    .join(" · ");
}

function Table({ rows, more }: { rows: Row[]; more?: string }) {
  const cols: string[] = [];
  for (const r of rows)
    for (const [k, v] of Object.entries(r))
      if (!HIDDEN.test(k) && !cols.includes(k) && (isScalar(v) || (Array.isArray(v) && v.every(isScalar)))) cols.push(k);
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-xs">
        <thead>
          <tr>
            {cols.map((c) => (
              <th key={c} scope="col" className="border-b-2 border-line px-2 py-1 font-mono text-[10px] font-semibold uppercase tracking-wide text-ink-soft">
                {words(c)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-b border-hairline last:border-0">
              {cols.map((c) => (
                <td key={c} className={`px-2 py-1 ${typeof r[c] === "number" ? "tabular-nums" : ""}`}>
                  {cell(r[c])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {more && <p className="mt-1 px-2 text-[11px] text-ink-soft">{more.replace(/^\.\.\. /, "")}</p>}
    </div>
  );
}

function Value({ v, depth = 0 }: { v: unknown; depth?: number }) {
  if (Array.isArray(v)) {
    const more = typeof v[v.length - 1] === "string" && /^\.\.\. and \d+ more$/.test(v[v.length - 1] as string);
    const items = more ? v.slice(0, -1) : v;
    if (items.length === 0) return <p className="text-xs text-ink-soft">none</p>;
    if (items.every(isRow)) return <Table rows={items} more={more ? (v[v.length - 1] as string) : undefined} />;
    return <p className="text-xs">{cell(items)}</p>;
  }
  if (isRow(v)) {
    const flat = Object.entries(v).filter(([k, x]) => !HIDDEN.test(k) && !(Array.isArray(x) && !x.every(isScalar)) && !isRow(x));
    const nested = Object.entries(v).filter(([k, x]) => !HIDDEN.test(k) && ((Array.isArray(x) && !x.every(isScalar)) || isRow(x)));
    return (
      <div className="space-y-3">
        {flat.length > 0 && (
          <dl className="grid grid-cols-[minmax(8rem,auto)_1fr] gap-x-4 text-xs">
            {flat.map(([k, x]) => (
              <div key={k} className="contents">
                <dt className="border-b border-hairline py-1 text-ink-soft">{words(k)}</dt>
                <dd className="border-b border-hairline py-1 tabular-nums">{cell(x)}</dd>
              </div>
            ))}
          </dl>
        )}
        {depth < 2 &&
          nested.map(([k, x]) => (
            <div key={k}>
              <p className="mb-1 font-mono text-[10px] font-semibold uppercase tracking-wide text-ink-soft">{words(k)}</p>
              <Value v={x} depth={depth + 1} />
            </div>
          ))}
      </div>
    );
  }
  return <p className="text-xs">{cell(v)}</p>;
}

/** The tool calls behind a GM answer, shown as tables so each number can be checked. */
export function GmEvidence({ calls }: { calls: Call[] }) {
  if (calls.length === 0) return null;
  return (
    <section className="box p-5">
      <h2 className="font-display text-xl tracking-tight">Evidence</h2>
      <p className="mt-1 text-xs text-ink-soft">
        The data the GM looked up. Every number in the answer has to appear here, or the answer is flagged.
      </p>
      <div className="mt-4 space-y-2">
        {calls.map((t, i) => {
          const args = argText(t.args as Record<string, unknown>);
          return (
            <details key={i} open={i === 0} className="border-2 border-line">
              <summary className="cursor-pointer px-3 py-2 text-sm">
                <span className="font-mono text-xs text-ink-soft">{i + 1}.</span>{" "}
                <span className="font-semibold">{TITLES[t.tool] ?? words(t.tool)}</span>
                {args && <span className="ml-2 text-xs text-ink-soft">{args}</span>}
              </summary>
              <div className="border-t border-hairline px-3 py-3">
                {t.result === undefined || t.result === null ? (
                  <p className="break-words text-xs text-ink-soft">{t.result_preview}</p>
                ) : (
                  <Value v={t.result} />
                )}
              </div>
            </details>
          );
        })}
      </div>
    </section>
  );
}
