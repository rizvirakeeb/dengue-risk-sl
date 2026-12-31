"use client";

import { useState } from "react";
import sriLanka from "@svg-maps/sri-lanka";
import type { Overview } from "@/lib/api";

type Props = { overview: Overview; selected: string; onSelect: (district: string) => void };

// The map and the health data spell one district differently.
const districtName = (name: string) => (name === "Moneragala" ? "Monaragala" : name);
const areas = (sriLanka.locations as { name: string; path: string }[]).map((l) => ({ name: districtName(l.name), path: l.path }));

export default function RiskMap({ overview, selected, onSelect }: Props) {
  const [hovered, setHovered] = useState<string | null>(null);
  const risks = new Map(overview.predictions.map((p) => [p.district, p]));
  const high = overview.predictions.filter((p) => p.risk === "High");
  const checked = overview.predictions.filter((p) => p.actual);
  const right = checked.filter((p) => p.actual!.risk === p.risk).length;
  const label = hovered ?? selected;
  // Draw the selected district last so its outline sits on top.
  const ordered = [...areas].sort((a, b) => Number(a.name === selected) - Number(b.name === selected));

  return (
    <section className="map">
      <h2>{high.length === 0 ? "No districts are" : high.length === 1 ? "1 district is" : `${high.length} districts are`} at high risk</h2>
      <p className="hint">
        {checked.length > 0
          ? `This week has passed. The model was right in ${right} of ${checked.length} districts.`
          : "Choose a district on the map or from the list."}
      </p>
      <svg viewBox={sriLanka.viewBox} role="img" onPointerLeave={() => setHovered(null)}
        aria-label={`Map of Sri Lanka. High risk: ${high.map((p) => p.district).join(", ") || "none"}. Use the district list to choose one.`}>
        {ordered.map(({ name, path }) => (
          <path key={name} d={path} onClick={() => onSelect(name)} onPointerEnter={() => setHovered(name)}
            className={`${risks.get(name)?.risk.toLowerCase() ?? "none"}${name === selected ? " selected" : ""}`} />
        ))}
      </svg>
      <p className="map-label"><strong>{label}</strong>: {risks.get(label)?.risk ?? "No"} risk</p>
      <ul className="legend">
        <li><i className="low" />Low risk</li>
        <li><i className="high" />High risk</li>
      </ul>
    </section>
  );
}
