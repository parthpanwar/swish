import type { Metadata } from "next";
import { marked } from "marked";
import { api, type GmAnswer, NotFound, Unavailable } from "@/lib/api";

function renderAnswer(md: string): string {
  const escaped = md
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    // a line that is only "**Recommendation**" etc. becomes a section heading
    .replace(/^\s*\*\*([^*\n]{2,40}?):?\*\*:?\s*$/gm, "### $1")
    // any leftover field name (projected_wins, under_cap) reads as words
    .replace(/\b([a-z]+(?:_[a-z0-9]+)+)\b/g, (m) => m.replace(/_/g, " "));
  return marked.parse(escaped, { gfm: true, async: false });
}

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "AI GM" };

type Props = { searchParams: Promise<{ q?: string }> };

const EXAMPLES = [
  "Which team has the most cap space this season?",
  "Is Derrick White for Coby White legal between Boston and Charlotte, and who wins it?",
  "Who are the biggest contract bargains in 2026-27?",
  "What are Washington's 2027 lottery odds?",
];

export default async function GmPage({ searchParams }: Props) {
  const { q } = await searchParams;
  const question = q?.trim() ?? "";
  let answer: GmAnswer | null = null;
  let error: string | null = null;
  if (question.length >= 3) {
    try {
      answer = await api.askGm(question.slice(0, 500));
    } catch (e) {
      if (e instanceof Unavailable) error = e.message;
      else if (e instanceof NotFound) error = "The question couldn't be processed.";
      else throw e;
    }
  }
  return (
    <div className="page-in space-y-8">
      <div>
        <p className="font-mono text-xs font-semibold uppercase tracking-widest text-ink-soft">AI General Manager</p>
        <h1 className="mt-2 font-display text-[clamp(2.6rem,7vw,5rem)] leading-[0.95] tracking-[-0.035em]">Ask the GM</h1>
        <p className="mt-3 max-w-2xl text-ink-soft">
          The GM answers only through SWISH&apos;s own tools: payrolls, ratings, simulations, the trade checker. Before
          an answer is shown, every number and player name in it is checked against what those tools returned.
        </p>
      </div>

      <form action="/gm" method="get" className="space-y-3">
        <textarea
          name="q"
          defaultValue={question}
          minLength={3}
          maxLength={500}
          required
          rows={3}
          aria-label="Question for the AI GM"
          placeholder="Ask about payrolls, players, trades, the season or the lottery"
          className="box block w-full px-3 py-2 text-sm"
        />
        <button className="btn" type="submit">
          Ask
        </button>
        <div className="flex flex-wrap gap-2">
          {EXAMPLES.map((e) => (
            <a key={e} href={`/gm?q=${encodeURIComponent(e)}`} className="box press px-2 py-1 text-xs">
              {e}
            </a>
          ))}
        </div>
      </form>

      {error && <p className="box p-4 text-sm">{error}</p>}

      {answer && (
        <div className="grid gap-6 lg:grid-cols-[1.6fr_1fr]">
          <section className="box box-shadow p-5">
            <p
              className={`inline-block border-2 border-line px-2 py-0.5 font-mono text-xs font-semibold uppercase ${
                answer.grounded ? "bg-volt text-on-volt" : "bg-orange text-[#0e0e0e]"
              }`}
            >
              {answer.grounded ? "Grounded" : "Partly grounded"}
              {answer.repaired ? " · rewritten once" : ""}
            </p>
            {/* model output: HTML escaped first, then Markdown rendered */}
            <div className="prose-card prose-answer mt-4 text-sm" dangerouslySetInnerHTML={{ __html: renderAnswer(answer.answer) }} />
            {answer.ungrounded.length > 0 && (
              <p className="mt-3 text-xs text-ink-soft">Removed, not backed by a tool: {answer.ungrounded.join(", ")}</p>
            )}
            <p className="mt-4 font-mono text-[11px] text-ink-soft">
              {answer.model} · {answer.seconds}s · {answer.tool_calls.length} tool calls
            </p>
          </section>
          <aside className="box p-4">
            <h2 className="font-display text-xl tracking-tight">Evidence</h2>
            <ol className="mt-2 space-y-3 text-xs">
              {answer.tool_calls.map((t, i) => (
                <li key={i} className="border-b border-hairline pb-2 last:border-0">
                  <p className="font-mono font-semibold">
                    {t.tool}({Object.entries(t.args).map(([k, v]) => `${k}=${JSON.stringify(v)}`).join(", ")})
                  </p>
                  <p className="mt-1 break-all text-ink-soft">{t.result_preview}</p>
                </li>
              ))}
            </ol>
          </aside>
        </div>
      )}
    </div>
  );
}
