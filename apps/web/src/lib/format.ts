export function usdM(v: number | null | undefined, digits = 2): string {
  if (v === null || v === undefined) return "—";
  return `${v < 0 ? "−" : ""}$${(Math.abs(v) / 1e6).toFixed(digits)}M`;
}

export function pct(v: number | null | undefined, digits = 1): string {
  if (v === null || v === undefined) return "—";
  return `${(v * 100).toFixed(digits)}%`;
}

export function perGame(total: number | null | undefined, gp: number | null | undefined): string {
  if (total === null || total === undefined || !gp) return "—";
  return (total / gp).toFixed(1);
}

export function shotPct(made: number | null | undefined, att: number | null | undefined): string {
  if (made === null || made === undefined || !att) return "—";
  return ((made / att) * 100).toFixed(1);
}

export function heightFtIn(inches: number | null | undefined): string | null {
  if (!inches) return null;
  return `${Math.floor(inches / 12)}′${Math.round(inches % 12)}″`;
}

export const THRESHOLD_LABEL: Record<string, string> = {
  salary_cap: "Salary cap",
  tax_level: "Luxury tax",
  first_apron: "First apron",
  second_apron: "Second apron",
};

export const PLAY_TYPE_LABEL: Record<string, string> = {
  Isolation: "Isolation",
  Transition: "Transition",
  PRBallHandler: "P&R ball handler",
  PRRollman: "P&R roll man",
  Postup: "Post-up",
  Spotup: "Spot-up",
  Handoff: "Handoff",
  Cut: "Cut",
  OffScreen: "Off screen",
  OffRebound: "Putbacks",
  Misc: "Misc",
};

export const SEASON_TYPE_LABEL: Record<string, string> = {
  regular: "Regular",
  playoffs: "Playoffs",
  playin: "Play-in",
};

export const FEATURE_LABEL: Record<string, string> = {
  pts_100: "points/100",
  ts_pct: "TS%",
  fta_rate: "FT rate",
  fg3a_rate: "3PA rate",
  usg_pct: "usage",
  rim_share: "rim shots",
  paint_share: "paint shots",
  mid_share: "mid-range shots",
  corner3_share: "corner 3s",
  ab3_share: "above-break 3s",
  ast_pct: "assist %",
  potential_ast_100: "potential assists",
  drives_100: "drives",
  ball_share: "time on ball",
  pullup_share: "pull-ups",
  catch_shoot_share: "catch-and-shoot",
  tov_pct: "turnover %",
  ast_tov: "AST/TOV",
  oreb_pct: "off. rebounding",
  dreb_pct: "def. rebounding",
  stl_100: "steals",
  blk_100: "blocks",
  pf_100: "fouls",
  rim_dfga_100: "rim shots defended",
  rim_dfg_pct: "rim FG% allowed",
};

export function seasonLabelOf(id: number): string {
  return `${id}-${String((id + 1) % 100).padStart(2, "0")}`;
}

// Categorical colours for the 7 archetypes; map points carry an ink outline so light colours
// stay visible on the light theme.
export const ARCH_COLORS = ["#cfff2e", "#ff5b1f", "#5b8cff", "#e0479e", "#25c2a0", "#f2c14e", "#9b6bff"];
