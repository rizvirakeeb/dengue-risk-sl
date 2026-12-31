import { percent, weekRange, type Prediction } from "@/lib/api";

function describeEffect(effect: number) {
  const points = Math.abs(effect) * 100;
  if (points < 1) return { arrow: "–", tone: "none", text: "made almost no difference" };
  const amount = points < 5 ? "slightly" : points < 15 ? "noticeably" : "strongly";
  return effect > 0
    ? { arrow: "↑", tone: "high", text: `pushed the risk up ${amount}` }
    : { arrow: "↓", tone: "low", text: `pushed the risk down ${amount}` };
}

export default function Result({ prediction: p }: { prediction: Prediction }) {
  const tone = p.risk.toLowerCase();
  const correct = p.actual?.risk === p.risk;
  const limit = Math.floor(p.high_limit);

  return (
    <section className="result" aria-live="polite">
      <h2 className={tone}>{p.risk} risk in {p.district}</h2>
      <p className="lead">
        {p.risk === "High"
          ? `More dengue cases than usual ${p.actual ? "were" : "are"} expected`
          : `No unusual rise in dengue cases ${p.actual ? "was" : "is"} expected`}{" "}
        for {weekRange(p.predicted_week)}.
      </p>

      {p.actual && (
        <p className={`outcome ${correct ? "right" : "wrong"}`}>
          <strong>{correct ? "The model was right." : "The model was wrong."}</strong> There were {p.actual.cases}{" "}
          cases that week, which is {p.actual.risk}.
        </p>
      )}

      <div className="gauge" role="img"
        aria-label={`${percent(p.probability)} chance of a High week. The model says High from ${percent(p.cutoff)}.`}>
        <div className="value" style={{ left: `clamp(5rem, ${percent(p.probability)}, calc(100% - 5rem))` }}>
          {percent(p.probability)} chance of High
        </div>
        <div className="zones">
          <span className="zone-low" style={{ width: percent(p.cutoff) }} />
          <span className="zone-high" />
          <i style={{ left: percent(p.probability) }} />
        </div>
        <div className="zone-names">
          <span style={{ width: percent(p.cutoff) }}>Low</span>
          <span>High</span>
        </div>
      </div>

      <dl className="facts">
        <div><dt>Cases the week before</dt><dd>{p.cases_this_week ?? "Not known"}</dd></div>
        <div><dt>A High week here is</dt><dd>over {limit}</dd></div>
      </dl>

      <h3>Why the model says this</h3>
      <p className="hint">Compared with a usual week in {p.district}:</p>
      <ul className="reasons">
        {p.reasons.map((r) => {
          const { arrow, tone: direction, text } = describeEffect(r.effect);
          return (
            <li key={r.factor}>
              <i className={direction} aria-hidden="true">{arrow}</i>
              <span><strong>{r.factor}</strong> {text}</span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
