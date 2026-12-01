// Track styling, time formatting (used by the tooltips) and the legend.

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

// One short line per system, e.g. "NAT-OTS: ── W 1130–1900 · ┄ E 0100–0800 UTC".
// Each direction shows the validity hours most of its tracks share (tooltips
// give each track's own window). A direction with no tracks that day is greyed out.
export function legend(tracks) {
  return html`<div class="legend">
    ${d3.groups(tracks, (t) => t.system).map(([system, systemTracks]) => {
      const parts = ["Westbound", "Eastbound"].map((direction) => {
        const group = systemTracks.filter((t) => t.direction === direction);
        const letter = direction[0];
        if (!group.length) {
          return html`<span class="unavailable">${swatch(direction, {muted: true})} ${letter} unavailable</span>`;
        }
        return html`<span>${swatch(direction)} ${letter} ${usualHours(group)}</span>`;
      });
      return html`<div class="legend-line"><strong>${system}:</strong> ${parts[0]} · ${parts[1]} UTC</div>`;
    })}
  </div>`;
}

// "1130–1900": the validity hours most tracks in the group share
function usualHours(group) {
  const hours = (t) => `${hhmm(parseUtc(t.valid_from_utc))}–${hhmm(parseUtc(t.valid_to_utc))}`;
  return d3.greatest(d3.rollups(group, (v) => v.length, hours), (d) => d[1])[0];
}

// Short line sample matching the map: westbound solid, eastbound dashed
function swatch(direction, {muted = false} = {}) {
  const hex = muted ? "#bbb" : TRACK_STYLE[direction].hex;
  const dash = direction === "Eastbound" ? "4 3" : "none";
  return svg`<svg width="22" height="8" aria-hidden="true">
    <line x1="1" y1="4" x2="21" y2="4" stroke=${hex} stroke-width="2.5" stroke-dasharray=${dash} />
  </svg>`;
}
