---
title: Oceanic Tracks
---

<!-- Map and legend code lives in components/. Data is built by stage.py. -->

<style>
  .map-controls { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem 1.5rem; }
  .map-controls button { padding: 0.3em 0.8em; margin-right: 0.5rem; background: var(--theme-background); }
  .legend { display: flex; flex-wrap: wrap; gap: 0.25rem 1.5rem; margin: 0.5rem 0; font-size: 13px; }
  .legend-group { min-width: 260px; }
  .legend-item { display: flex; align-items: center; gap: 0.5rem; line-height: 1.6; }
  .legend-item .muted { color: var(--theme-foreground-muted); }
  #container { position: relative; height: 70vh; min-height: 420px; margin: 0.75rem 0; border-radius: 8px; overflow: hidden; background: #000; }
  .label-overlay { position: absolute; inset: 0; pointer-events: none; overflow: hidden; }
  .label-overlay span { position: absolute; left: 0; top: 0; white-space: nowrap; }
  .track-label { font: 700 11px var(--sans-serif); text-shadow: 0 0 2px #fff, 0 0 2px #fff, 0 0 3px #fff; }
  .fir-label { font: 9px var(--monospace); color: rgba(0, 0, 0, 0.45); }
  figcaption { font-size: 12px; }
</style>

```js
// Resize observer. Required to update parent `iframe` height dynamically.
// See README for script tag required in post body.
import "../@components/observer.js";

import {createTracksMap} from "./components/tracks-map.js";
import {legend} from "./components/legend.js";
```

```js
const land = FileAttachment("../@static/ne_110m_land.geojson").href;
const ocean = FileAttachment("../@static/ne_110m_ocean.geojson").href;
const firsTopo = FileAttachment("../global-contrail-heatmap/data/firs.topojson").json();
const {tracks} = await FileAttachment("data/tracks.json").json();
```

```js
// Upper FIRs only (cruise traffic)
const allFirs = topojson.feature(firsTopo, firsTopo.objects.data);
const firs = {...allFirs, features: allFirs.features.filter((f) => f.properties.upper === null)};
```

```js
const mapTypeInput = Inputs.radio(["globe", "flat"], {value: "globe", label: "Map type"});
const mapType = Generators.input(mapTypeInput);
```

```js
// Rebuilt whenever the map type changes
const map = createTracksMap(document.getElementById("container"), {mapType, land, ocean, firs});
map.setTracks(tracks);
invalidation.then(() => map.destroy());

const button = (text, view) => Object.assign(html`<button type="button">${text}</button>`, {onclick: () => map.flyTo(view)});
const viewButtons = html`<div>${button("Both oceans", "both")}${button("North Atlantic", "atlantic")}${button("Pacific", "pacific")}</div>`;
```

# Organized oceanic tracks

Each day, air traffic control publishes a set of tracks across the North Atlantic (NAT-OTS) and the North Pacific (PACOTS), placed to make the most of the jet stream. Hover over a track for its route, validity window and flight levels.

<div class="card">
<figure>

<div class="map-controls">${mapTypeInput}${viewButtons}</div>

${legend(tracks)}

<div id="container"></div>

<figcaption>
  Tracks change daily. This map shows North Atlantic tracks for <strong>27 November 2026</strong> (westbound by day, then eastbound overnight) and Pacific tracks for <strong>29 November 2026</strong>. Track labels mark each track's oceanic entry; westbound tracks are solid and eastbound tracks are dashed.<br/>
  (Map: <a href="https://contrails.org">Contrails.org</a>, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>; track data: FAA track messages; basemap: <a href="https://www.naturalearthdata.com/">Natural Earth</a>; FIRs: <a href="https://observablehq.com/@openaviation/flight-information-regions">Open Aviation</a>)
</figcaption>

</figure>
</div>

<details>
<summary>About the data</summary>

NAT-OTS tracks are from the Shanwick (EGGX 1127/26) and Gander (CZQX 1128/26) track messages, as published by the FAA and preserved by the [Internet Archive](https://web.archive.org/web/20261127212022/https://nms.aim.faa.gov/datanat/nat.json). PACOTS westbound tracks are from Oakland (KZAK) TDM NOTAMs A5695/26–A5700/26, also published by the FAA. PACOTS eastbound tracks are issued by Fukuoka and are not available from the FAA, so they could not be checked against an official message.

Named fixes are placed using FAA CIFP (cycle 2612) and the UK and Ireland AIPs (ENR 4.4, AIRAC 26 November 2026). Some fixes in Japanese and Taiwanese airspace (${[...new Set(tracks.flatMap((t) => t.unresolved_fixes))].sort().join(", ")}) have no public coordinates, so those tracks stop at their last published position.

Not for navigation.

</details>
