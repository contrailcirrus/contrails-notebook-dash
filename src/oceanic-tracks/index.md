---
title: Oceanic Tracks
---

<!-- ----- Dashboard imports ----- -->

<!-- Add any custom styles for this dashboard -->
<!-- Other global styles in `style.css` -->
<style>
  .legend {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem 1.5rem;
    font-size: 13px;
    margin: 0.5rem 0;
  }
  .legend-group { min-width: 260px; }
  .legend-group strong { display: block; margin-bottom: 0.15rem; }
  .legend-item { display: flex; align-items: center; gap: 0.5rem; line-height: 1.6; }
  .legend-item svg { flex: none; }
  .legend-item .muted { color: var(--theme-foreground-muted); }
  .map-controls { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem 1.5rem; }
  .map-controls .buttons { display: flex; gap: 0.5rem; }
  .map-controls button { padding: 0.3em 0.8em; background: var(--theme-background); }
  #container { border-radius: 8px; overflow: hidden; background: rgb(0, 0, 0); height: 70vh; min-height: 420px; margin: 0.75rem 0; position: relative; }
  figcaption { font-size: 12px; }
  .label-overlay { position: absolute; inset: 0; pointer-events: none; overflow: hidden; z-index: 0; }
  .label-overlay span { position: absolute; left: 0; top: 0; white-space: nowrap; }
  .track-label {
    font: 700 11px var(--sans-serif);
    text-shadow: -1px -1px 0 #fff, 1px -1px 0 #fff, -1px 1px 0 #fff, 1px 1px 0 #fff, 0 0 3px #fff;
  }
  .fir-label { font: 9px var(--monospace); color: rgba(0, 0, 0, 0.45); }
</style>

```js
// Resize observer. Required to update parent `iframe` height dynamically.
// See README for script tag required in post body.
import "../@components/observer.js";
```

<!-- ----------------------------- -->

```js
// Load deck.gl's prebuilt standalone bundle, which defines `globalThis.deck`
// and includes the extensions (PathStyleExtension). Plain `npm:deck.gl` maps
// to `dist.min.js/+esm`, which jsDelivr currently fails to bundle, and the
// per-package ESM builds pull in mismatched luma.gl versions. Pinned to the
// version the global-contrail-heatmap deploy uses.
import "npm:deck.gl@9.3.3/dist.min.js";
const {
  DeckGL,
  _GlobeView,
  MapView,
  GeoJsonLayer,
  PathLayer,
  LinearInterpolator,
  PathStyleExtension,
} = globalThis.deck;
```

```js
// geojson natural earth polygons
const land = FileAttachment("../@static/ne_110m_land.geojson");
const ocean = FileAttachment("../@static/ne_110m_ocean.geojson");
const firsTopo = FileAttachment("../global-contrail-heatmap/data/firs.topojson").json();
const trackData = FileAttachment("data/tracks.json").json();
```

<!-- Constants -->

```js
// Direction is encoded by colour AND line style (westbound solid, eastbound
// dashed) so the map still reads in grayscale and for colour-blind viewers.
// Colours are the dash brand palette (tropo blue, solar orange; see style.css).
const STYLE = {
  Westbound: { color: [16, 147, 255], hex: "#1093ff", dash: [0, 0] },
  Eastbound: { color: [242, 100, 0], hex: "#f26400", dash: [5, 3] },
};

// Paths float slightly above the surface so they draw over the basemap
// without disabling the depth test (which would show tracks through the far
// side of the globe).
const ALTITUDE = 30000; // metres

// Camera positions for each map type. Flat (Web Mercator) needs lower zooms.
const VIEWS = {
  globe: {
    both: { longitude: -100, latitude: 52, zoom: 1.5 },
    atlantic: { longitude: -36, latitude: 52, zoom: 2.3 },
    pacific: { longitude: -175, latitude: 45, zoom: 2.0 },
  },
  flat: {
    both: { longitude: -113, latitude: 52, zoom: 0.7 },
    atlantic: { longitude: -36, latitude: 52, zoom: 2.2 },
    pacific: { longitude: -175, latitude: 45, zoom: 1.9 },
  },
};

// Zooms above are tuned for a ~490px-wide map; zoom out on narrower screens.
function viewFor(type, key) {
  const width = document.getElementById("container")?.clientWidth || 490;
  const v = VIEWS[type][key];
  return { ...v, zoom: v.zoom + Math.min(0, Math.log2(width / 490)) };
}

// FIR labels only appear once zoomed in to one ocean, to avoid clutter.
const FIR_LABEL_MIN_ZOOM = 1.9;
```

<!-- Inputs -->

```js
// Type of Deck.gl Map
const mapTypeInput = Inputs.radio(["globe", "flat"], {
  value: "globe",
  label: "Map type",
});
const mapType = Generators.input(mapTypeInput);
```

<!-- Data prep -->

```js
const tracks = trackData.tracks;

// load world FIRs to GeoJSON; upper FIRs only (cruise traffic)
const firs = topojson.feature(firsTopo, firsTopo.objects.data);
firs.features = firs.features.filter((d) => d.properties.upper === null);
```

```js
// ----- Time formatting -----
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const parseUtc = (s) => new Date(s.replace(/T(\d\d):(\d\d)Z$/, "T$1:$2:00Z"));
const hhmm = (d) => `${String(d.getUTCHours()).padStart(2, "0")}${String(d.getUTCMinutes()).padStart(2, "0")}`;
const dayMon = (d) => `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`;

// "1130–1900 UTC (28 Nov)" or "1900 UTC 29 Nov – 0800 UTC 30 Nov"
function formatWindow(fromStr, toStr) {
  const a = parseUtc(fromStr);
  const b = parseUtc(toStr);
  if (dayMon(a) === dayMon(b)) return `${hhmm(a)}–${hhmm(b)} UTC (${dayMon(a)})`;
  return `${hhmm(a)} UTC ${dayMon(a)} – ${hhmm(b)} UTC ${dayMon(b)}`;
}

// ----- Legend groups: one entry per system and direction -----
// The usual window is the most common one in the group; any track with a
// different window is listed as an exception.
const legendGroups = d3
  .groups(tracks, (d) => d.system, (d) => d.direction)
  .flatMap(([system, byDir]) =>
    byDir.map(([direction, ts]) => {
      const windows = d3.rollups(ts, (v) => v.length, (d) => `${d.valid_from_utc}|${d.valid_to_utc}`);
      const usual = d3.greatest(windows, (d) => d[1])[0];
      const [from, to] = usual.split("|");
      const exceptions = ts
        .filter((d) => `${d.valid_from_utc}|${d.valid_to_utc}` !== usual)
        .map((d) => `track ${d.id}: ${formatWindow(d.valid_from_utc, d.valid_to_utc)}`);
      return { system, direction, window: formatWindow(from, to), exceptions, ids: ts.map((d) => d.id) };
    }),
  );
```

```js
function lineSwatch(direction) {
  const s = STYLE[direction];
  const dash = direction === "Eastbound" ? `stroke-dasharray="6 4"` : "";
  return html`<svg width="34" height="10" aria-hidden="true">
    ${svg`<line x1="1" y1="5" x2="33" y2="5" stroke="${s.hex}" stroke-width="3" ${dash}/>`}
  </svg>`;
}

const legend = html`<div class="legend" role="list" aria-label="Legend">
  ${d3.groups(legendGroups, (d) => d.system).map(
    ([system, groups]) => html`<div class="legend-group">
      <strong>${system}</strong>
      ${groups.map(
        (g) => html`<div class="legend-item" role="listitem">
          ${lineSwatch(g.direction)}
          <span>${g.direction}, ${g.window}${
            g.exceptions.length ? html` <span class="muted">(${g.exceptions.join("; ")})</span>` : ""
          }</span>
        </div>`,
      )}
    </div>`,
  )}
</div>`;
```

<!-- View buttons -->

```js
function viewButton(label, key) {
  const b = html`<button type="button">${label}</button>`;
  b.onclick = () => flyTo(viewFor(mapType, key));
  return b;
}
const viewButtons = html`<div class="buttons">
  ${viewButton("Both oceans", "both")}
  ${viewButton("North Atlantic", "atlantic")}
  ${viewButton("Pacific", "pacific")}
</div>`;
```

<!-- Deck setup -->

<!-- Nothing here should update with inputs -->

```js
const deckInstance = new DeckGL({
  container: document.getElementById("container"),
  style: { position: "relative" },
  views: mapType === "globe" ? [new _GlobeView()] : [new MapView({ repeat: true })],
  initialViewState: { ...viewFor(mapType, "both"), minZoom: 0, maxZoom: 6, pitch: 0, bearing: 0 },
  controller: true,
  pickingRadius: 5, // tracks are thin; make them easier to hover
});

// HTML overlay for labels: deck.gl's TextLayer doesn't draw on _GlobeView
// (the global-contrail-heatmap FIR labels have the same problem), so labels
// are positioned over the canvas after each render instead.
const labelOverlay = document.createElement("div");
labelOverlay.className = "label-overlay";
container.appendChild(labelOverlay);

function flyTo(view) {
  deckInstance.setProps({
    initialViewState: {
      ...view,
      minZoom: 0,
      maxZoom: 6,
      pitch: 0,
      bearing: 0,
      transitionDuration: 1200,
      transitionInterpolator: new LinearInterpolator(["longitude", "latitude", "zoom"]),
    },
  });
}

// clean up if this code re-runs
invalidation.then(() => {
  deckInstance.finalize();
  container.innerHTML = "";
});
```

<!-- Anything that needs to update with inputs should be here -->

```js
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

const getTooltip = ({ object, layer }) => {
  if (!object) return null;
  const box = {
    backgroundColor: "#fff",
    color: "#161a26",
    fontSize: "12px",
    lineHeight: "1.45",
    maxWidth: "320px",
    padding: "8px 10px",
    borderRadius: "4px",
    boxShadow: "0 1px 4px rgba(0,0,0,0.3)",
  };

  if (layer.id === "tracks") {
    const t = object;
    const rows = [
      `<strong>${esc(t.system)} ${esc(t.direction.toLowerCase())}, track ${esc(t.id)}</strong>`,
      `Valid ${esc(formatWindow(t.valid_from_utc, t.valid_to_utc))}`,
      t.flight_levels ? `Flight levels: ${esc(t.flight_levels.map((f) => f.replace("FL", "")).join(", "))}` : `Flight levels: not published in track message`,
      `<span style="font-family: monospace; font-size: 11px; word-break: break-word;">${esc(t.route)}</span>`,
    ];
    if (t.unresolved_fixes.length) {
      rows.push(`<em>Not drawn (no public coordinates): ${esc(t.unresolved_fixes.join(", "))}</em>`);
    }
    if (!t.verified) {
      rows.push(`<em>Not checked against an official track message</em>`);
    }
    return { html: rows.join("<br/>"), style: box };
  }

  if (object.properties) {
    return { html: `${esc(object.properties.designator)}<br/>${esc(object.properties.name)}`, style: box };
  }
  return null;
};

// ----- Labels (HTML overlay) -----

// Angular distance in degrees between two lon/lat points
function angularDistance(lon1, lat1, lon2, lat2) {
  const r = Math.PI / 180;
  const c =
    Math.sin(lat1 * r) * Math.sin(lat2 * r) +
    Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.cos((lon1 - lon2) * r);
  return Math.acos(Math.max(-1, Math.min(1, c))) / r;
}

// Track IDs sit just beyond each track's first drawn point (its oceanic entry),
// pushed away from the track along its first segment.
const trackLabels = tracks.map((t) => {
  const el = document.createElement("span");
  el.className = "track-label";
  el.textContent = t.id;
  el.style.color = STYLE[t.direction].hex;
  return { el, kind: "track", a: t.path[0], b: t.path[1] };
});

const firLabels = firs.features.map((f) => {
  // Calculate centroid
  const coords = f.geometry.coordinates[0];
  const lon = coords.reduce((sum, c) => sum + c[0], 0) / coords.length;
  const lat = coords.reduce((sum, c) => sum + c[1], 0) / coords.length;
  const el = document.createElement("span");
  el.className = "fir-label";
  el.textContent = f.properties.designator;
  return { el, kind: "fir", a: [lon, lat] };
});

labelOverlay.replaceChildren(...firLabels.map((d) => d.el), ...trackLabels.map((d) => d.el));

function positionLabels() {
  const vp = deckInstance.getViewports()[0];
  if (!vp) return;
  const showFirs = vp.zoom >= FIR_LABEL_MIN_ZOOM;
  for (const d of [...firLabels, ...trackLabels]) {
    const [lon, lat] = d.a;
    let visible = d.kind === "track" || showFirs;
    // On the globe, hide anything on (or close to) the far side
    if (visible && mapType === "globe") {
      visible = angularDistance(lon, lat, vp.longitude, vp.latitude) < 80;
    }
    let [x, y] = visible ? vp.project([lon, lat, ALTITUDE]) : [0, 0];
    if (visible && d.kind === "track") {
      const [x2, y2] = vp.project([...d.b, ALTITUDE]);
      const len = Math.hypot(x - x2, y - y2) || 1;
      x += ((x - x2) / len) * 9;
      y += ((y - y2) / len) * 9;
    }
    visible = visible && x > -10 && y > -10 && x < vp.width + 10 && y < vp.height + 10;
    d.el.style.display = visible ? "" : "none";
    if (visible) d.el.style.transform = `translate(${x}px, ${y}px) translate(-50%, -50%)`;
  }
}

deckInstance.setProps({
  getTooltip,
  onAfterRender: positionLabels,
  layers: [
    new GeoJsonLayer({
      id: "land",
      data: land.href,
      stroked: false,
      filled: true,
      getFillColor: [210, 210, 210],
    }),
    new GeoJsonLayer({
      id: "ocean",
      data: ocean.href,
      stroked: false,
      filled: true,
      getFillColor: [255, 255, 255],
    }),
    new GeoJsonLayer({
      id: "firs",
      data: firs,
      pickable: true,
      stroked: true,
      filled: true,
      lineWidthMinPixels: 1,
      getLineColor: [0, 0, 0, 90],
      getFillColor: [0, 0, 0, 0],
      autoHighlight: true,
      highlightColor: [0, 0, 0, 12],
      parameters: { cullMode: "back", depthCompare: "always" },
    }),
    new PathLayer({
      id: "tracks",
      data: tracks,
      pickable: true,
      getPath: (t) => t.path.map(([lon, lat]) => [lon, lat, ALTITUDE]),
      getColor: (t) => STYLE[t.direction].color,
      getWidth: 2.5,
      widthUnits: "pixels",
      jointRounded: true,
      capRounded: true,
      autoHighlight: true,
      highlightColor: [22, 36, 64, 255],
      getDashArray: (t) => STYLE[t.direction].dash,
      dashJustified: true,
      dashGapPickable: true,
      extensions: [new PathStyleExtension({ dash: true })],
    }),
  ],
});
```

# Organized oceanic tracks

Each day, air traffic control publishes a set of tracks across the North Atlantic (NAT-OTS) and the North Pacific (PACOTS), placed to make the most of the jet stream. Hover over a track for its route, validity window and flight levels.

<div class="card">

<figure>

<div class="map-controls">
${mapTypeInput}
${viewButtons}
</div>

${legend}

<div id="container"></div>

<figcaption>
  Tracks change daily. This map shows North Atlantic tracks for <strong>28 November 2026</strong> (westbound by day, then eastbound overnight) and Pacific tracks for <strong>29 November 2026</strong>. Track labels mark each track's oceanic entry; westbound tracks are solid and eastbound tracks are dashed.<br/>
  (Map: <a href="https://contrails.org">Contrails.org</a>, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>; track data: FAA track messages; basemap: <a href="https://www.naturalearthdata.com/">Natural Earth</a>; FIRs: <a href="https://observablehq.com/@openaviation/flight-information-regions">Open Aviation</a>)
</figcaption>
</figure>
</div>

<details>
<summary>About the data</summary>

NAT-OTS tracks are from the Shanwick (EGGX 1128/26) and Gander (CZQX 1129/26) track messages, as published by the FAA and preserved by the [Internet Archive](https://web.archive.org/web/20261128143315/https://nms.aim.faa.gov/datanat/nat.json). PACOTS westbound tracks are from Oakland (KZAK) TDM NOTAMs A5695/26–A5700/26, also published by the FAA. The two systems are shown for different days because 29 November's NAT tracks were less typical and no 28 November PACOTS message could be found. PACOTS eastbound tracks are issued by Fukuoka, so they could not be checked against an FAA message.

Named fixes are placed using FAA CIFP (cycle 2612) and the UK and Ireland AIPs (ENR 4.4, AIRAC 26 November 2026). A few fixes in Japanese airspace (${[...new Set(tracks.flatMap((t) => t.unresolved_fixes))].sort().join(", ")}) have no public coordinates, so those tracks stop at their last published position.

Not for navigation.

</details>
