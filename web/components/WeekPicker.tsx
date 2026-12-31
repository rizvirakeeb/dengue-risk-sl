import { monthYear, weekRange } from "@/lib/api";

/** `value` is what the API needs; `start` is the first day of the week being predicted. */
export type WeekOption = { value: string; start: string };
type Props = { options: WeekOption[]; value: string; onChange: (value: string) => void };

export default function WeekPicker({ options, value, onChange }: Props) {
  const index = options.findIndex((o) => o.value === value); // newest first
  const months = [...new Set(options.map((o) => monthYear(o.start)))];
  return (
    <div className="week">
      <label htmlFor="week">Week</label>
      <div className="week-row">
        <button onClick={() => onChange(options[index + 1].value)} disabled={index === options.length - 1}
          aria-label="Earlier week">&larr;</button>
        <select id="week" value={value} onChange={(e) => onChange(e.target.value)}>
          {months.map((month) => (
            <optgroup key={month} label={month}>
              {options.filter((o) => monthYear(o.start) === month).map((o) => (
                <option key={o.value} value={o.value}>
                  {weekRange(o.start)}{o.value === "" ? " (newest)" : ""}
                </option>
              ))}
            </optgroup>
          ))}
        </select>
        <button onClick={() => onChange(options[index - 1].value)} disabled={index === 0}
          aria-label="Later week">&rarr;</button>
      </div>
    </div>
  );
}
