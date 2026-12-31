export type Risk = "High" | "Low";

export type Overview = {
  based_on_week: string;
  predicted_week: string;
  predictions: DistrictRisk[];
};

export type Actual = { cases: number; risk: Risk } | null;
export type DistrictRisk = { district: string; risk: Risk; probability: number; cases: number | null; actual: Actual };

export type Prediction = {
  district: string;
  based_on_week: string;
  predicted_week: string;
  risk: Risk;
  probability: number;
  cutoff: number;
  cases_this_week: number | null;
  high_limit: number;
  reasons: { factor: string; effect: number }[];
  actual: Actual;
};

export type Week = { week_start: string; cases: number | null; rainfall_mm: number };
export type History = { district: string; high_limit: number; weeks: Week[] };

export type ModelInfo = { model: string; test_scores: Record<string, number> };

async function get<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(`/api${path}`, { signal });
  if (!response.ok) throw new Error(`The server answered with error ${response.status}.`);
  return response.json();
}

// `week` is the first day of the newest week the model may use. "" means the latest one.
export const getOverview = (week: string, s: AbortSignal) =>
  get<Overview>(`/predictions${week ? `?week=${week}` : ""}`, s);
export const getModel = (s: AbortSignal) => get<ModelInfo>("/model", s);
export const getHistory = (district: string, s: AbortSignal) =>
  get<History>(`/history/${encodeURIComponent(district)}?weeks=104`, s);
export const getPrediction = (district: string, week: string, s: AbortSignal) =>
  get<Prediction>(`/predictions/${encodeURIComponent(district)}${week ? `?week=${week}` : ""}`, s);

// Dates arrive as 2026-09-07. Read them as UTC so the day never shifts.
const toDate = (iso: string) => new Date(`${iso}T00:00:00Z`);
const format = (options: Intl.DateTimeFormatOptions) => {
  const formatter = new Intl.DateTimeFormat("en-GB", { ...options, timeZone: "UTC" });
  return (iso: string) => formatter.format(toDate(iso));
};
const day = format({ day: "numeric" });
const dayMonth = format({ day: "numeric", month: "long" });
const fullDate = format({ day: "numeric", month: "long", year: "numeric" });
export const monthYear = format({ month: "long", year: "numeric" });
export const shortMonthYear = format({ month: "short", year: "numeric" });

/** The 7 days from `start`, such as "14–20 September 2026". */
export function weekRange(start: string) {
  const last = toDate(start);
  last.setUTCDate(last.getUTCDate() + 6);
  const end = last.toISOString().slice(0, 10);
  if (start.slice(0, 7) === end.slice(0, 7)) return `${day(start)}–${fullDate(end)}`;
  if (start.slice(0, 4) === end.slice(0, 4)) return `${dayMonth(start)} – ${fullDate(end)}`;
  return `${fullDate(start)} – ${fullDate(end)}`;
}

export const percent = (value: number) => `${Math.round(value * 100)}%`;
