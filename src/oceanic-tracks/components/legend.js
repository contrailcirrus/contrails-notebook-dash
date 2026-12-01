// Track styling, time formatting (used by the tooltips) and the legend.

import * as d3 from "npm:d3";
import {html, svg} from "npm:htl";

// Direction is shown by colour: westbound blue, eastbound orange
// (the dash brand palette, tropo blue and solar orange; see style.css).
export const TRACK_STYLE = {
  Westbound: {rgb: [16, 147, 255], hex: "#1093ff"},
  Eastbound: {rgb: [242, 100, 0], hex: "#f26400"},
};

// Full names, shown when hovering over, clicking or tapping the abbreviations
// (a title attribute alone never shows on touch screens)
export const SYSTEM_NAMES = {
  "NAT-OTS": "North Atlantic Organized Track System",
  PACOTS: "Pacific Organized Track System",
};

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// Track times are stored as "2026-11-27T11:30Z"
const parseUtc = (s) => new Date(s.replace(/Z$/, ":00Z"));
const hhmm = (d) => d.toISOString().slice(11, 16).replace(":", "");
const dayMonth = (d) => `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`;
const dateOnly = (s) => s.slice(0, 10);

// "1130–1900 UTC (27 Nov)" or "1900 UTC 29 Nov – 0800 UTC 30 Nov"
export function formatWindow(from, to) {
  const a = parseUtc(from);
  const b = parseUtc(to);
  if (dayMonth(a) === dayMonth(b)) return `${hhmm(a)}–${hhmm(b)} UTC (${dayMonth(a)})`;
  return `${hhmm(a)} UTC ${dayMonth(a)} – ${hhmm(b)} UTC ${dayMonth(b)}`;
}

// One line per system, e.g.
//   "NAT-OTS: ── Westbound 1130–1900 UTC   ── Eastbound 0100–0800 UTC"
// laid out as a grid (see tracks.css) so the directions line up across systems,
// and on phones eastbound drops to its own line under westbound. Each direction
// shows the validity hours most of its tracks share (tooltips give each track's
// own window). As in railway timetables, "(+1)" marks a time on the following
// day, e.g. "1900 UTC–0800(+1) UTC". A direction with no tracks that day is
// greyed out.
export function legend(tracks) {
  return html`<div class="legend">
    ${d3.groups(tracks, (t) => t.system).map(([system, systemTracks]) => html`<div class="legend-line">
      <strong><abbr tabindex="0" data-full=${SYSTEM_NAMES[system]} aria-description=${SYSTEM_NAMES[system]}>${system}</abbr>:</strong>
      ${["Westbound", "Eastbound"].map((direction) => {
        const group = systemTracks.filter((t) => t.direction === direction);
        if (!group.length) {
          return html`<span class="unavailable ${direction}">${swatch(direction, {muted: true})} ${direction} unavailable</span>`;
        }
        return html`<span class=${direction}>${swatch(direction)} ${direction} ${hours(usualWindow(group))}</span>`;
      })}
    </div>`)}
  </div>`;
}

// "1130 UTC–1900 UTC", or "1900 UTC–0800(+1) UTC" when the window ends the next day
function hours(t) {
  const plusOne = dateOnly(t.valid_to_utc) > dateOnly(t.valid_from_utc) ? "(+1)" : "";
  return `${hhmm(parseUtc(t.valid_from_utc))} UTC–${hhmm(parseUtc(t.valid_to_utc))}${plusOne} UTC`;
}

// A track whose validity window is the one most tracks in the group share
function usualWindow(group) {
  const key = (t) => `${t.valid_from_utc}|${t.valid_to_utc}`;
  const commonest = d3.greatest(d3.rollups(group, (v) => v.length, key), (d) => d[1])[0];
  return group.find((t) => key(t) === commonest);
}

// Short line sample in the track's colour
function swatch(direction, {muted = false} = {}) {
  const hex = muted ? "#bbb" : TRACK_STYLE[direction].hex;
  return svg`<svg width="22" height="8" aria-hidden="true">
    <line x1="1" y1="4" x2="21" y2="4" stroke=${hex} stroke-width="2.5" />
  </svg>`;
}
