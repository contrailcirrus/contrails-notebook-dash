---
title: Oceanic Tracks
---

<!-- Map and legend code lives in components/. Data is built by stage.py. -->

<link rel="stylesheet" href="./components/tracks.css">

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

// Full track data (original route codes, flight levels, coordinates, sources); built by stage.py
const downloads = html`<div class="downloads">
  <a href=${FileAttachment("data/downloads/oceanic-tracks-nat-2026-11-27-pacots-2026-11-29.csv").href} download="oceanic-tracks-nat-2026-11-27-pacots-2026-11-29.csv">↓ Download data (CSV)</a>
  <a href=${FileAttachment("data/downloads/oceanic-tracks-nat-2026-11-27-pacots-2026-11-29.json").href} download="oceanic-tracks-nat-2026-11-27-pacots-2026-11-29.json">↓ Download data (JSON)</a>
</div>`;
```

```js
// Upper FIRs only (cruise traffic)
const allFirs = topojson.feature(firsTopo, firsTopo.objects.data);
const firs = {...allFirs, features: allFirs.features.filter((f) => f.properties.upper === null)};
```

```js
const mapTypeInput = Inputs.radio(["globe", "flat"], {value: "flat"});
const mapType = Generators.input(mapTypeInput);
```

```js
// Rebuilt whenever the map type changes
const map = createTracksMap(document.getElementById("container"), {mapType, land, ocean, firs});
map.setTracks(tracks);
invalidation.then(() => map.destroy());

const button = (text, view) => Object.assign(html`<button type="button">${text}</button>`, {onclick: () => map.flyTo(view)});
const viewButtons = html`<div class="view-buttons">${button("Both oceans", "both")}${button("North Atlantic", "atlantic")}${button("Pacific", "pacific")}</div>`;
```

# Organized oceanic tracks

Each day, air traffic control publishes a set of tracks across the North Atlantic (NAT-OTS) and the North Pacific (PACOTS), placed to make the most of the jet stream. Hover over a track for its route, validity window and flight levels.

<div class="card">
<figure>

<div class="map-controls">${mapTypeInput}${viewButtons}</div>

${legend(tracks)}

<div id="container"></div>

<figcaption>
  Tracks change daily. This map shows North Atlantic tracks for <strong>27 November 2026</strong> (eastbound overnight, then westbound by day) and Pacific tracks for <strong>29 November 2026</strong>. Track labels mark each track's oceanic entry; westbound tracks are blue and eastbound tracks are orange.<br/>
  (Map: <a href="https://contrails.org">Contrails.org</a>, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>; track data: FAA track messages; basemap: <a href="https://www.naturalearthdata.com/">Natural Earth</a>; FIRs: <a href="https://observablehq.com/@openaviation/flight-information-regions">Open Aviation</a>)
</figcaption>

</figure>

${downloads}
</div>

<details>
<summary>About the data</summary>

The tracks come from two organized track systems. **NAT-OTS** is the North Atlantic Organized Track System, published twice a day by Shanwick (UK and Ireland) and Gander (Canada) oceanic control: westbound tracks for the daytime flow from Europe, eastbound tracks for the overnight flow from North America. **PACOTS** is the Pacific Organized Track System, published by Oakland (USA) and Fukuoka (Japan) for flights between North America, Hawaii and Asia. Both are redrawn daily to make the most of the jet stream. All times are UTC.

NAT-OTS tracks are from the Shanwick (EGGX 1127/26) and Gander (CZQX 1127/26) track messages, as published by the FAA and preserved by the [Internet Archive](https://web.archive.org/web/202611*/https://nms.aim.faa.gov/datanat/nat.json). PACOTS westbound tracks are from Oakland (KZAK) TDM NOTAMs A5695/26–A5700/26, also published by the FAA. PACOTS eastbound tracks are issued by Fukuoka and are not available from the FAA, so they could not be checked against an official message.

Named fixes are placed using FAA CIFP (cycle 2612) and the UK, Ireland and France AIPs (ENR 4.4, AIRAC 26 November 2026). Fixes in Japanese airspace, and JOWEN off British Columbia, have no public official source (Japan's AIP needs a login), so their positions are from [OpenNav](https://opennav.com), an unofficial navigation-data site. They fit the published routes, but treat them as approximate; a track's tooltip says when it uses them, and the downloads mark them as unofficial.

The downloads list every track on this map: its letter or number, direction, validity times and flight levels, the route as written in the track message, and each waypoint with its converted latitude and longitude and where those came from. The CSV has one row per waypoint; the JSON has one object per track.

Not for navigation.

</details>
