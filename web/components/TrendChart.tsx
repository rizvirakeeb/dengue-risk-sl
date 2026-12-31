"use client";

import { useEffect, useRef, useState } from "react";
import { shortMonthYear, weekRange, type History } from "@/lib/api";

const LEFT = 40, RIGHT = 4, TOP = 22, CASES_H = 200, RAIN_GAP = 34, RAIN_H = 60, AXIS = 24;

function niceMax(value: number) {
  const step = 10 ** Math.floor(Math.log10(Math.max(value, 1)));
  return [1, 2, 4, 5, 10].map((m) => m * step).find((m) => m >= value)!;
}

/** `selected` is the first day of the week being predicted. */
export default function TrendChart({ history, selected }: { history: History; selected: string }) {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(640);
  const [hover, setHover] = useState<number | null>(null);
  const [showRain, setShowRain] = useState(false);

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(entry.contentRect.width, 240)));
    observer.observe(box.current!);
    return () => observer.disconnect();
  }, []);

  const { weeks, high_limit: limit } = history;
  const maxCases = niceMax(Math.max(limit * 1.2, ...weeks.map((w) => w.cases ?? 0)));
  const maxRain = niceMax(Math.max(...weeks.map((w) => w.rainfall_mm)));
  const step = (width - LEFT - RIGHT) / weeks.length;
  const x = (i: number) => LEFT + i * step;
  const y = (cases: number) => TOP + CASES_H * (1 - cases / maxCases);
  const bar = Math.max(step * 0.78, 1);
  const casesBase = TOP + CASES_H;
  const rainBase = casesBase + RAIN_GAP + RAIN_H;
  const bottom = showRain ? rainBase : casesBase;
  const height = bottom + AXIS;

  const labelEvery = width < 520 ? 6 : 3;
  const months = weeks.flatMap((w, i) => {
    const month = Number(w.week_start.slice(5, 7)) - 1;
    const isFirst = i > 0 && weeks[i - 1].week_start.slice(5, 7) !== w.week_start.slice(5, 7);
    return isFirst && month % labelEvery === 0 && x(i) < width - 34 ? [{ i, text: shortMonthYear(w.week_start) }] : [];
  });

  const marked = weeks.findIndex((w) => w.week_start === selected);
  const active = hover ?? (marked >= 0 ? marked : weeks.length - 1);
  const shown = weeks[active];
  const level = (cases: number) => (cases > limit ? "High" : "Low");

  function move(event: React.PointerEvent<SVGSVGElement>) {
    const position = event.clientX - event.currentTarget.getBoundingClientRect().left;
    setHover(Math.min(weeks.length - 1, Math.max(0, Math.floor((position - LEFT) / step))));
  }

  return (
    <section className="trend">
      <h2>Past dengue cases in {history.district}</h2>
      <p className="hint">Each bar is one week. Red weeks were High. Point at or tap a bar to see its number.</p>
      <p className="readout">
        <strong>{weekRange(shown.week_start)}</strong>
        <span>{shown.cases === null ? "No reliable count" : `${shown.cases} cases (${level(shown.cases)})`}</span>
        {showRain && <span>{Math.round(shown.rainfall_mm)} mm rain</span>}
      </p>
      <div ref={box}>
        <svg width={width} height={height} role="img" onPointerMove={move} onPointerDown={move}
          onPointerLeave={() => setHover(null)}
          aria-label={`Weekly dengue cases in ${history.district} for the last two years. The same figures are in the table below.`}>
          <rect className="band" x={x(active) - (step - bar) / 2} y={TOP} width={step} height={bottom - TOP} />
          <text x={0} y={11}>Cases per week</text>
          {[0, 0.5, 1].map((f) => (
            <g key={f}>
              <line className="grid" x1={LEFT} x2={width - RIGHT} y1={y(maxCases * f)} y2={y(maxCases * f)} />
              <text x={LEFT - 6} y={y(maxCases * f) + 4} textAnchor="end">{maxCases * f}</text>
            </g>
          ))}
          {weeks.map((w, i) => w.cases === null
            ? <text key={w.week_start} x={x(i) + bar / 2} y={casesBase - 4} textAnchor="middle">?</text>
            : <rect key={w.week_start} className={level(w.cases).toLowerCase()} x={x(i)} width={bar}
                y={y(w.cases)} height={casesBase - y(w.cases)} />)}
          <line className="limit" x1={LEFT} x2={width - RIGHT} y1={y(limit)} y2={y(limit)} />

          {showRain && <>
            <text x={0} y={casesBase + RAIN_GAP - 10}>Rainfall, mm per week</text>
            <text x={LEFT - 6} y={rainBase - RAIN_H + 8} textAnchor="end">{maxRain}</text>
            <text x={LEFT - 6} y={rainBase} textAnchor="end">0</text>
            {weeks.map((w, i) => {
              const h = (w.rainfall_mm / maxRain) * RAIN_H;
              return <rect key={w.week_start} className="rain" x={x(i)} width={bar} y={rainBase - h} height={h} />;
            })}
            <line className="grid" x1={LEFT} x2={width - RIGHT} y1={rainBase} y2={rainBase} />
          </>}
          {months.map((m) => <text key={m.i} x={x(m.i)} y={height - 6} textAnchor="middle">{m.text}</text>)}
        </svg>
      </div>
      <p className="hint">
        The dashed line marks {Math.floor(limit)} cases.
        {weeks.some((w) => w.cases === null) && " A question mark means the report for that week had no reliable count."}
      </p>
      <label className="check">
        <input type="checkbox" checked={showRain} onChange={(e) => setShowRain(e.target.checked)} />
        Show rainfall
      </label>
      <details>
        <summary>Show the numbers as a table</summary>
        <div className="table">
          <table>
            <thead><tr><th>Week</th><th>Cases</th><th>Rainfall (mm)</th></tr></thead>
            <tbody>
              {[...weeks].reverse().map((w) => (
                <tr key={w.week_start}>
                  <td>{weekRange(w.week_start)}</td>
                  <td>{w.cases ?? "Not known"}</td>
                  <td>{Math.round(w.rainfall_mm)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}
