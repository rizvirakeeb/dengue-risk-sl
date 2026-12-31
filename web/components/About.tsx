import { percent, type ModelInfo } from "@/lib/api";

export default function About({ model }: { model: ModelInfo }) {
  const s = model.test_scores;
  return (
    <section className="about">
      <div>
        <h2>What does High mean?</h2>
        <p>
          Every district has its own High level, because a normal week in Colombo would be a huge one in Mannar.
          A week is High if it has more cases than about three quarters of that district&rsquo;s weeks from 2010 to 2022.
        </p>
      </div>
      <div>
        <h2>How does it predict?</h2>
        <p>
          A {model.model} model looks at the last four weeks of dengue cases, the last twelve weeks of rain, recent
          temperature and humidity, and the time of year. Recent cases matter most.
        </p>
      </div>
      <div>
        <h2>Can I trust it?</h2>
        <p>
          Only partly. In 2025 and 2026 it found {percent(s.Recall)} of High weeks, and {percent(s.Precision)} of its
          High predictions were right. It caught only {percent(s["Starts caught"])} of the weeks when a district
          went from Low to High.
        </p>
        <p>This is a student project, not an official warning. For health advice, follow the Ministry of Health.</p>
      </div>
      <p className="sources">
        Dengue counts: Epidemiology Unit weekly reports, through denguedatahub. Weather: NASA POWER. Map:{" "}
        <a href="https://github.com/VictorCazanave/svg-maps/tree/master/packages/sri-lanka">svg-maps</a>,{" "}
        <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>, recoloured.{" "}
        <a href="https://github.com/rizvirakeeb/dengue-risk-sl">Code and data on GitHub</a>
      </p>
    </section>
  );
}
