// Methodology pages: the model cards in docs/models/*.md, rendered as they are (one source of
// truth; the site never keeps its own copy). Only slugs in CARDS can be read.
import "server-only";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { marked } from "marked";

export const CARDS: { slug: string; title: string; blurb: string }[] = [
  { slug: "archetypes", title: "Player archetypes", blurb: "Soft playing-style clusters (GMM, K = 7) and their labels." },
  { slug: "similarity", title: "Player similarity", blurb: "Nearest player-seasons, with what makes them alike." },
  { slug: "rapm", title: "SWISH-RAPM impact rating", blurb: "Ridge regression on lineup stints with a box-score prior." },
  { slug: "projections", title: "Projections", blurb: "Minutes, staying in the league, and multi-season impact vs Marcel." },
  { slug: "undervaluation", title: "Undervaluation", blurb: "Impact beyond what the box score suggests." },
  { slug: "valuation", title: "Valuation and contract surplus", blurb: "Replacement level, pick value by slot, expected PAR, market curve." },
  { slug: "trade_backtest", title: "Historical trade backtest", blurb: "Did the valuation pick the winners of past trades?" },
  { slug: "season_sim", title: "Season simulation", blurb: "Team strength, 10,000-run seasons, the 2027 lottery, ten-season outlook." },
  { slug: "ai_gm", title: "AI General Manager", blurb: "Tools-only answers with a grounding check on every number." },
];

const DOCS = path.join(process.cwd(), "..", "..", "docs", "models");

export async function cardHtml(slug: string): Promise<string | null> {
  const card = CARDS.find((c) => c.slug === slug);
  if (!card && slug !== "README") return null;
  const md = await readFile(path.join(DOCS, `${slug}.md`), "utf8");
  const html = await marked.parse(md, { gfm: true });
  // links to sibling cards ("rapm.md") become site links; other repo paths stay as plain text
  return html
    .replace(/href="([a-z_]+)\.md"/g, (_m, s: string) =>
      CARDS.some((c) => c.slug === s) ? `href="/methodology/${s}"` : `href="#"`,
    )
    .replace(/<table>/g, '<div class="overflow-x-auto"><table>')
    .replace(/<\/table>/g, "</table></div>");
}
