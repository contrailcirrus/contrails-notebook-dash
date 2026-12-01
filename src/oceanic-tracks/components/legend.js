// Track styling, time formatting and the legend for the oceanic tracks map.

import * as d3 from "npm:d3";
import {html, svg} from "npm:htl";

// Direction is shown by colour AND line style (westbound solid, eastbound
// dashed) so the map still reads in grayscale and for colour-blind viewers.
// Colours are the dash brand palette (tropo blue, solar orange; see style.css).
export const TRACK_STYLE = {
  Westbound: {rgb: [16, 147, 255], hex: "#1093ff", dash: [0, 0]},
  Eastbound: {rgb: [242, 100, 0], hex: "#f26400", dash: [5, 3]},
};

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// Track times are stored as "2026-11-27T11:30Z"
const parseUtc = (s) => new Date(s.replace(/Z$/, ":00Z"));
const hhmm = (d) => d.toISOString().slice(11, 16).replace(":", "");
const dayMonth = (d) => `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`;

// "1130–1900 UTC (27 Nov)" or "1900 UTC 29 Nov – 0800 UTC 30 Nov"
export function formatWindow(from, to) {
  const a = parseUtc(from);
  const b = parseUtc(to);
  if (dayMonth(a) === dayMonth(b)) return `${hhmm(a)}–${hhmm(b)} UTC (${dayMonth(a)})`;
  return `${hhmm(a)} UTC ${dayMonth(a)} – ${hhmm(b)} UTC ${dayMonth(b)}`;
}

// One legend entry per system and direction. The window shown is the one most
// tracks in the group share; tracks with a different window are listed after it.
// A direction with no tracks (e.g. no data for that day) is shown greyed out.
export function legend(tracks) {
  const windowOf = (t) => formatWindow(t.valid_from_utc, t.valid_to_utc);
  const directions = ["Westbound", "Eastbound"];

  return html`<div class="legend">
    ${d3.groups(tracks, (t) => t.system).map(
      ([system, systemTracks]) => html`<div class="legend-group">
        <strong>${system}</strong>
        ${sortByPresence(directions, systemTracks).map((direction) => {
          const group = systemTracks.filter((t) => t.direction === direction);
          if (!group.length) {
            return html`<div class="legend-item unavailable">${swatch(direction, {muted: true})}<span>${direction}, data unavailable</span></div>`;
          }
          const usual = d3.greatest(d3.rollups(group, (v) => v.length, windowOf), (d) => d[1])[0];
          const exceptions = group.filter((t) => windowOf(t) !== usual).map((t) => `track ${t.id}: ${windowOf(t)}`);
          return html`<div class="legend-item">
            ${swatch(direction)}
            <span>${direction}, ${usual}${exceptions.length ? html` <span class="muted">(${exceptions.join("; ")})</span>` : ""}</span>
          </div>`;
        })}
      </div>`,
    )}
  </div>`;
}

// Directions in the order they appear in the data, then any missing ones
function sortByPresence(directions, tracks) {
  const present = [...new Set(tracks.map((t) => t.direction))];
  return [...present, ...directions.filter((d) => !present.includes(d))];
}

// Short line sample matching the map: westbound solid, eastbound dashed
function swatch(direction, {muted = false} = {}) {
  const hex = muted ? "#bbb" : TRACK_STYLE[direction].hex;
  const dash = direction === "Eastbound" ? "6 4" : "none";
  return svg`<svg width="34" height="10" aria-hidden="true">
    <line x1="1" y1="5" x2="33" y2="5" stroke=${hex} stroke-width="3" stroke-dasharray=${dash} />
  </svg>`;
}
