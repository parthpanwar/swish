export function usdM(v: number | null | undefined, digits = 2): string {
  if (v === null || v === undefined) return "—";
  return `$${(v / 1e6).toFixed(digits)}M`;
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
