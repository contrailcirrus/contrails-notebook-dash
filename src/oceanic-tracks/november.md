---
title: Oceanic Tracks, November 2026
---

<!-- Map and legend code lives in components/. Data is built by stage.py. -->

<link rel="stylesheet" href="./components/tracks.css">

```js
// Resize observer. Required to update parent `iframe` height dynamically.
// See README for script tag required in post body.
import "../@components/observer.js";

// When embedded in a Notebook post, the post supplies the title and intro, so hide them here
if (window.self !== window.top) document.documentElement.classList.add("embedded");

import {createTracksMap} from "./components/tracks-map.js";
import {legend} from "./components/legend.js";
```

```js
const land = FileAttachment("../@static/ne_110m_land.geojson").href;
const ocean = FileAttachment("../@static/ne_110m_ocean.geojson").href;
const firsTopo = FileAttachment("../global-contrail-heatmap/data/firs.topojson").json();
const {days} = await FileAttachment("data/november.json").json();
const allTracks = days.flatMap((d) => d.tracks);

// Full track data (original route codes, flight levels, coordinates, sources); built by stage.py
const downloads = html`<div class="downloads">
  <a href=${FileAttachment("data/downloads/oceanic-tracks-2026-11.csv").href} download="oceanic-tracks-2026-11.csv">↓ Download data (CSV)</a>
  <a href=${FileAttachment("data/downloads/oceanic-tracks-2026-11.json").href} download="oceanic-tracks-2026-11.json">↓ Download data (JSON)</a>
</div>`;
```

```js
// Upper FIRs only (cruise traffic)
const allFirs = topojson.feature(firsTopo, firsTopo.objects.data);
const firs = {...allFirs, features: allFirs.features.filter((f) => f.properties.upper === null)};
```

<!-- Inputs -->

```js
const mapTypeInput = Inputs.radio(["globe", "flat"], {value: "flat"});
const mapType = Generators.input(mapTypeInput);

// Open on the latest day that has every track system (Pacific eastbound is
// only available for some days); otherwise on the last day of the month.
const hasPacificEastbound = (d) => d.tracks.some((t) => t.system === "PACOTS" && t.direction === "Eastbound");
const defaultDay = days.findLastIndex(hasPacificEastbound) + 1 || days.length;

// Slider only: the number box is hidden in CSS, and the date is shown as a heading
const dayInput = Inputs.range([1, days.length], {step: 1, value: defaultDay});
dayInput.classList.add("day-slider");
const dayNumber = Generators.input(dayInput);

const showMonthInput = Inputs.toggle({label: "Show the whole month faintly", value: false});
const showMonth = Generators.input(showMonthInput);
```

```js
// Play steps through the days; press again to pause
const playButton = html`<button type="button">▶ Play</button>`;
let timer = null;
playButton.onclick = () => {
  if (timer) return stop();
  playButton.textContent = "❚❚ Pause";
  timer = setInterval(() => {
    dayInput.value = (dayInput.value % days.length) + 1;
    dayInput.dispatchEvent(new Event("input", {bubbles: true}));
  }, 1000);
};
function stop() {
  clearInterval(timer);
  timer = null;
  playButton.textContent = "▶ Play";
}
invalidation.then(stop);
```

<!-- Map: rebuilt when the map type changes; tracks swap when the day changes -->

```js
const map = createTracksMap(document.getElementById("container"), {mapType, land, ocean, firs});
invalidation.then(() => map.destroy());

const button = (text, view) => Object.assign(html`<button type="button">${text}</button>`, {onclick: () => map.flyTo(view)});
const viewButtons = html`<div class="view-buttons">${button("Both oceans", "both")}${button("North Atlantic", "atlantic")}${button("Pacific", "pacific")}</div>`;
```

```js
const day = days[dayNumber - 1];
map.setTracks(day.tracks, {background: showMonth ? allTracks : []});

const dayLabel = new Date(day.date).toLocaleDateString("en-GB", {weekday: "long", day: "numeric", month: "long", timeZone: "UTC"});
```

<div class="standalone-intro">

# Organized oceanic tracks, November 2026

The North Atlantic and Pacific track systems are redrawn every day to follow the jet stream. Step through November to see how much they move. Hover over a track for its route, validity window and flight levels.

</div>

<div class="card">
<figure>

<div class="map-controls">${mapTypeInput}${viewButtons}</div>
<div class="map-controls">${dayInput}${playButton}</div>

## ${dayLabel}

${legend(day.tracks)}

<div id="container"></div>

<figcaption>
  Each day shows the tracks whose validity starts that day (UTC); Pacific westbound tracks starting at 1900 run until 0800 the next morning. Pacific eastbound tracks are only available for 29 November (see below). Westbound tracks are blue and eastbound tracks are orange.<br/>
  (Map: <a href="https://contrails.org">Contrails.org</a>, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>; track data: FAA track messages; basemap: <a href="https://www.naturalearthdata.com/">Natural Earth</a>; FIRs: <a href="https://observablehq.com/@openaviation/flight-information-regions">Open Aviation</a>)
</figcaption>

</figure>

${downloads}
</div>

<details>
<summary>About the data</summary>

The tracks come from two organized track systems. **NAT-OTS** is the North Atlantic Organized Track System, published twice a day by Shanwick (UK and Ireland) and Gander (Canada) oceanic control: westbound tracks for the daytime flow from Europe, eastbound tracks for the overnight flow from North America. **PACOTS** is the Pacific Organized Track System, published by Oakland (USA) and Fukuoka (Japan) for flights between North America, Hawaii and Asia. Both are redrawn daily to make the most of the jet stream. All times are UTC.

NAT-OTS tracks are from the Shanwick (EGGX) and Gander (CZQX) track messages as published by the FAA, recovered from [Internet Archive copies](https://web.archive.org/web/202611*/https://nms.aim.faa.gov/datanat/nat.json) of its feed. PACOTS westbound tracks are from Oakland (KZAK) track NOTAMs in the [FAA NOTAM Search](https://notams.aim.faa.gov/notamSearch/) archive. PACOTS eastbound tracks are issued by Fukuoka and are not published through the FAA, so no official copy could be found for November. Those for 29 November come from an unofficial relay of the track messages (flycharts.app) and could not be checked; on other days the legend shows them as unavailable.

Named fixes are placed using FAA CIFP (cycle 2612) and the UK, Ireland and France AIPs (ENR 4.4, AIRAC 26 November 2026). Fixes in Japanese airspace, and JOWEN off British Columbia, have no public official source (Japan's AIP needs a login), so their positions are from [OpenNav](https://opennav.com), an unofficial navigation-data site. They fit the published routes, but treat them as approximate; a track's tooltip says when it uses them, and the downloads mark them as unofficial.

To see how far the tracks move over the month, draw every November track faintly under the selected day: ${showMonthInput}

The downloads list every track for 1–30 November: its letter or number, direction, validity times and flight levels, the route as written in the track message, and each waypoint with its converted latitude and longitude and where those came from. The CSV has one row per waypoint; the JSON has one object per track.

Not for navigation.

</details>
