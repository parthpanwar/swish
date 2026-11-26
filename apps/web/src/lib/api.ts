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

const BASE = process.env.SWISH_API_URL ?? "http://localhost:8000";

export class NotFound extends Error {}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { cache: "no-store" });
  if (res.status === 404) throw new NotFound(path);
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
};
