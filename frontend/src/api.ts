export type Quote = {
  symbol: string; price: number | null; previous_close?: number | null;
  event_time?: string | null; received_at?: string | null; currency?: string;
  source?: string | null; mode: "live" | "demo" | "historical" | "unavailable" | "stale" | "snapshot";
  open?: number | null; high?: number | null; low?: number | null;
};
export type Security = { symbol: string; name: string; sector: string; source?: string; as_of?: string | null };
export type Bar = { day: string; close: number; volume: number | null; source: string; adjustment: string; open?: number | null; high?: number | null; low?: number | null };
export type Metrics = Record<string, number | null>;
export type Fact = { value: number; end: string; filed?: string; unit?: string; accession?: string };
export type Facts = { source: string; retrieved_at: string | null; metrics: Record<string, Fact[]> };
export type Company = Security & {
  quote: Quote; history: Bar[]; metrics: Metrics; facts: Facts | null; financial: Metrics;
};
export type ScreenRow = Omit<Company, "history" | "facts"> & {
  score: number | null; coverage: number; score_parts: Metrics; comparison: string;
};
export type Status = { mode: "demo" | "live"; connection: string; finnhub_configured: boolean; sec_configured: boolean; yfinance_enabled?: boolean; watchlist_limit: number; universe_count: number; market_provider?: string; market_configured?: boolean; selection_error?: boolean };
export type Position = { symbol: string; quantity: number; cost: number; average_cost: number; quote: Quote; market_value: number | null; unrealised: number | null };
export type Transaction = { id: number; day: string; kind: string; symbol: string; quantity: number; price: number; amount: number; fee: number };
export type Portfolio = { cash: number; contributions: number; realised: number; dividends: number; positions: Position[]; transactions: Transaction[]; total: number | null; profit: number | null; market_value: number | null; risk?: {metrics: Metrics; symbols: string[]; correlation: (number|null)[][]; observations: number; method: string} | null };
export type Alert = { id: number; symbol: string; direction: "above" | "below"; threshold: number; triggered: number; triggered_at: string | null };
export type News = { title: string; url: string; source: string; time: string; symbol: string };

export const publicPreview = import.meta.env.VITE_VECTOR_PREVIEW === "true";

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  if (publicPreview) {
    const { previewApi } = await import("./preview-api");
    return previewApi(path, method, body) as T;
  }
  const response = await fetch("/api/v1" + path, {
    method, headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body)
  });
  const result = await response.json();
  if (!response.ok) {
    const detail = typeof result.detail === "string" ? result.detail : "Check the input values and try again.";
    throw new Error(detail);
  }
  return result as T;
}
export const money = (v: number | null | undefined, digits = 2) => v == null || !Number.isFinite(v) ? "—" : new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: digits, minimumFractionDigits: digits }).format(v);
export const pct = (v: number | null | undefined, digits = 1) => v == null || !Number.isFinite(v) ? "—" : `${(v * 100).toFixed(digits)}%`;
export const number = (v: number | null | undefined, digits = 2) => v == null || !Number.isFinite(v) ? "—" : v.toFixed(digits);
export const change = (q: Quote) => q.price != null && q.previous_close ? q.price / q.previous_close - 1 : null;
export const tone = (v: number | null) => v == null ? "" : v >= 0 ? "positive" : "negative";
export const errorText = (e: unknown) => e instanceof Error ? e.message : "Something went wrong.";
