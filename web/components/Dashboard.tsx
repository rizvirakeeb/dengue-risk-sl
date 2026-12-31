"use client";

import { useEffect, useMemo, useState } from "react";
import {
  getHistory, getModel, getOverview, getPrediction, weekRange,
  type History, type ModelInfo, type Overview, type Prediction,
} from "@/lib/api";
import About from "./About";
import Result from "./Result";
import RiskMap from "./RiskMap";
import TrendChart from "./TrendChart";
import WeekPicker, { type WeekOption } from "./WeekPicker";

// The model was trained on earlier weeks, so checking it on them would not be fair.
const FIRST_WEEK = "2024-12-28";

export default function Dashboard() {
  const [district, setDistrict] = useState("Colombo");
  const [week, setWeek] = useState(""); // "" means the newest week
  const [overview, setOverview] = useState<Overview>();
  const [prediction, setPrediction] = useState<Prediction>();
  const [history, setHistory] = useState<History>();
  const [model, setModel] = useState<ModelInfo>();
  const [newest, setNewest] = useState(""); // first day of the newest predicted week
  const [error, setError] = useState("");
  const [slow, setSlow] = useState(false);
  const [attempt, setAttempt] = useState(0);

  const run = (load: (signal: AbortSignal) => Promise<void>) => {
    const controller = new AbortController();
    load(controller.signal).catch((e: Error) => {
      if (!controller.signal.aborted) setError(e.message);
    });
    return () => controller.abort();
  };

  useEffect(() => run(async (signal) => setModel(await getModel(signal))), [attempt]);
  useEffect(() => run(async (signal) => {
    const result = await getOverview(week, signal);
    setOverview(result);
    if (week === "") setNewest(result.predicted_week);
  }), [week, attempt]);
  useEffect(() => run(async (signal) => setPrediction(await getPrediction(district, week, signal))),
    [district, week, attempt]);
  useEffect(() => run(async (signal) => setHistory(await getHistory(district, signal))), [district, attempt]);

  // Newest first. Each week is predicted from the week before it.
  const weekOptions = useMemo<WeekOption[]>(() => {
    const starts = history?.weeks.map((w) => w.week_start) ?? [];
    const past = starts.slice(1).map((start, i) => ({ value: starts[i], start }))
      .filter((o) => o.value >= FIRST_WEEK).reverse();
    return [{ value: "", start: newest }, ...past];
  }, [history, newest]);

  // The server sleeps when nobody uses it, so explain a slow first load.
  const ready = overview && prediction && history && model && newest;
  useEffect(() => {
    if (ready) return;
    const timer = setTimeout(() => setSlow(true), 3000);
    return () => clearTimeout(timer);
  }, [ready]);

  const updating = prediction?.district !== district || overview?.predicted_week !== prediction?.predicted_week;

  return (
    <div className="page">
      <header>
        <h1>Dengue risk in Sri Lanka</h1>
        <p>See which districts are likely to have more dengue cases than usual, one week ahead.</p>
      </header>

      {error ? (
        <div className="notice" role="alert">
          <p>The predictions couldn&rsquo;t be loaded. {error}</p>
          <button onClick={() => { setError(""); setAttempt(attempt + 1); }}>Try again</button>
        </div>
      ) : !ready ? (
        <div className="notice" role="status">
          <p>{slow ? "Waking up the server. The first load can take up to a minute." : "Loading predictions…"}</p>
        </div>
      ) : (
        <main aria-busy={updating}>
          <div className="controls">
            <div>
              <label htmlFor="district">District</label>
              <select id="district" value={district} onChange={(e) => setDistrict(e.target.value)}>
                {overview.predictions.map((p) => p.district).sort().map((d) => <option key={d}>{d}</option>)}
              </select>
            </div>
            <WeekPicker options={weekOptions} value={week} onChange={setWeek} />
            {week !== "" && <button onClick={() => setWeek("")}>Go to newest</button>}
          </div>
          {week === "" && (
            <p className="hint fresh">
              {weekRange(newest)} is the newest week we can predict, because the health reports we have stop just before it.
              Choose an earlier week to see how well the model did.
            </p>
          )}
          <div className="answer">
            <RiskMap overview={overview} selected={district} onSelect={setDistrict} />
            <Result prediction={prediction} />
          </div>
          <TrendChart history={history} selected={prediction.predicted_week} />
          <About model={model} />
        </main>
      )}
    </div>
  );
}
