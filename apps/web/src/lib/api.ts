// Typed access to the SWISH API. Types are generated from its OpenAPI schema
// (`npm run gen:api` with the API running); never edit api-types.ts by hand.
import "server-only";
import type { components } from "./api-types";

export type Team = components["schemas"]["Team"];
export type Payroll = components["schemas"]["Payroll"];
export type PayrollLine = components["schemas"]["PayrollLine"];
export type Threshold = components["schemas"]["Threshold"];
export type PlayerHit = components["schemas"]["PlayerHit"];
export type Player = components["schemas"]["Player"];
export type SeasonLine = components["schemas"]["SeasonLine"];
export type PlayType = components["schemas"]["PlayType"];
export type Matchup = components["schemas"]["Matchup"];
export type ArchetypeMap = components["schemas"]["ArchetypeMap"];
export type SeasonSim = components["schemas"]["SeasonSim"];
export type FranchiseSim = components["schemas"]["FranchiseSim"];
export type GmAnswer = components["schemas"]["GmAnswer"];
export type TeamPicks = components["schemas"]["TeamPicks"];
export type TradeTargets = components["schemas"]["TradeTargets"];
export type TeamExceptions = components["schemas"]["TeamExceptions"];
export type TradeImpact = components["schemas"]["TradeImpact"];
export type SimTeam = components["schemas"]["SimTeam"];
export type TradeRequest = components["schemas"]["TradeRequest"];
export type TradeEvaluation = components["schemas"]["TradeEvaluation"];

const BASE = process.env.SWISH_API_URL ?? "http://localhost:8000";

export class NotFound extends Error {}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { cache: "no-store" });
  if (res.status === 404) throw new NotFound(path);
  if (!res.ok) throw new Error(`SWISH API ${res.status} for ${path}`);
  return (await res.json()) as T;
}

export class Unavailable extends Error {}

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    cache: "no-store",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  if (res.status === 404 || res.status === 422) throw new NotFound(path);
  if (res.status === 503) throw new Unavailable(((await res.json()) as { detail: string }).detail);
  if (!res.ok) throw new Error(`SWISH API ${res.status} for ${path}`);
  return (await res.json()) as T;
}

export const api = {
  teams: () => get<Team[]>("/teams"),
  payroll: (abbr: string) => get<Payroll>(`/teams/${encodeURIComponent(abbr)}/payroll`),
  search: (q: string) => get<PlayerHit[]>(`/players/search?q=${encodeURIComponent(q)}`),
  player: (id: number) => get<Player>(`/players/${id}`),
  archetypeMap: (season?: number) =>
    get<ArchetypeMap>(`/archetypes/map${season ? `?season=${season}` : ""}`),
  seasonSim: () => get<SeasonSim>("/sim/season"),
  franchiseSim: (abbr: string) => get<FranchiseSim>(`/sim/franchise?team=${encodeURIComponent(abbr)}`),
  evaluateTrade: (req: TradeRequest) => post<TradeEvaluation>("/trades/evaluate", req),
  tradeImpact: (req: TradeRequest) => post<TradeImpact>("/trades/impact", req),
  askGm: (question: string) => post<GmAnswer>("/gm/ask", { question }),
  teamPicks: (abbr: string) => get<TeamPicks>(`/teams/${encodeURIComponent(abbr)}/picks`),
  teamExceptions: (abbr: string) => get<TeamExceptions>(`/teams/${encodeURIComponent(abbr)}/exceptions`),
  tradeTargets: (abbr: string) => get<TradeTargets>(`/teams/${encodeURIComponent(abbr)}/targets?limit=8`),
};
