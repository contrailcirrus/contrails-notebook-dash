---
title: ContrailBench observations
---

<style>
body { max-width: 1000px; }
p, table, figure, form, h1, h2, h3 { max-width: 100% !important; }
form.segmented { width: auto; }
form.segmented > div { display: flex; flex-wrap: wrap; gap: 4px; }
form.segmented > div > label { position: relative; margin: 0; padding: 3px 10px; border: 1px solid var(--theme-foreground-faint); border-radius: 0.25rem; cursor: pointer; }
form.segmented > div > label:has(:checked) { background: var(--color-exo-black); border-color: var(--color-exo-black); color: white; }
form.segmented > div > label:has(:focus-visible) { outline: 2px solid var(--color-tropo-blue); outline-offset: 1px; }
form.segmented input { position: absolute; opacity: 0; }
form.segmented > div > label:has(:disabled) { opacity: 0.35; cursor: not-allowed; }
.legend { display: flex; flex-wrap: wrap; gap: 4px 16px; margin: 0.5rem 0; font: 13px var(--sans-serif); }
.legend i { display: inline-block; width: 12px; height: 12px; margin-right: 5px; border-radius: 2px; vertical-align: -1px; }
#map { position: relative; height: 500px; border-radius: 8px; overflow: hidden; background: #eaf1f6; }
#map .region-name { position: absolute; left: -999px; z-index: 1; margin: 0; padding: 3px 8px; border: 1px solid var(--color-tropo-blue); border-radius: 0.25rem; background: white; color: var(--color-exo-black); font: 13px Aeonik, var(--sans-serif); cursor: pointer; }
#map .region-name.selected { background: var(--color-exo-black); color: white; }
tr:has(.current-source) { background: var(--color-gray-100); font-weight: 600; }
table.coverage th:not(:first-child), table.coverage td:not(:first-child) { text-align: right; }
table.coverage tr > .divide { padding-left: 2rem; }
table.coverage th.group { text-align: center; }
table.coverage th.group > div { border-bottom: 1px solid var(--theme-foreground-faint); }
table.coverage thead tr:not(:last-child) { border-bottom: none; }
</style>

```js
// Resize observer. Required to update parent `iframe` height dynamically.
// See README for script tag required in post body.
import "../@components/observer.js";
```

```js
import "npm:deck.gl@9.3.3/dist.min.js";
const {DeckGL, MapView, WebMercatorViewport, FlyToInterpolator} = globalThis.deck;
const {GeoJsonLayer, BitmapLayer, COORDINATE_SYSTEM} = globalThis.deck;
```

```js
import * as Arrow from "npm:apache-arrow";
import initParquet, {readParquet} from "npm:parquet-wasm";
```

```js
const dataUrl = (name) => `https://storage.googleapis.com/storage/v1/b/contrailbench-public-data/o/${encodeURIComponent(`v2/dashboards/evaluation-data/${name}`)}?alt=media`;
```

```js
const land = FileAttachment("../@static/ne_110m_land.geojson").href;

const NAMES = {north_atlantic: "North Atlantic", usa: "USA", europe: "Europe"};
const boxes = await d3.json(dataUrl("regions.json"));
const regions = Object.entries(NAMES).map(([key, name]) => ({key, name, bounds: boxes.find((d) => d.key === key).bounds}));

const pairs = (await Promise.all([2024, 2025].map((year) => d3.csv(dataUrl(`${year}/pairs.csv`), d3.autoType)))).flat();
const coverage = (await Promise.all([2024, 2025].map((year) => d3.csv(dataUrl(`${year}/coverage.csv`), d3.autoType)))).flat();

const LOCATIONS = {
  2024: ["iagos", "gruan", "contrailwatch"],
  2025: ["iagos", "gruan", "contrailwatch", "imperial_medium", "imperial_high", "imperial_low"],
};

await initParquet(import.meta.resolve("npm:parquet-wasm/esm/parquet_wasm_bg.wasm"));

async function readLocations(year, source) {
  const response = await fetch(dataUrl(`${year}/locations/${source}.parquet`));
  if (!response.ok) throw new Error(`${response.status} reading ${year} ${source} locations`);
  return Arrow.tableFromIPC(readParquet(new Uint8Array(await response.arrayBuffer())).intoIPCStream());
}
```

```js
const regionShapes = regions.map(({key, name, bounds: [w, e, s, n]}) => ({
  type: "Feature",
  properties: {key, name},
  geometry: {type: "Polygon", coordinates: [[[w, s], [e, s], [e, n], [w, n], [w, s]]]},
}));
```

```js
const region = Mutable("global");
const setRegion = (key) => (region.value = key);
```

```js
const HOME = {longitude: -50, latitude: 40, zoom: 1.6};
const ZOOM_LIMITS = {minZoom: 0, maxZoom: 6};

// region names are HTML, as text drawn on the map's canvas looks soft
const labels = regions.map(({key, name, bounds: [w, e, , n]}) => {
  const button = html`<button class="region-name">${name}</button>`;
  button.onclick = () => setRegion(key);
  return {key, button, position: [(w + e) / 2, n]};
});

const deckInstance = new DeckGL({
  container: document.getElementById("map"),
  style: {position: "relative"},
  views: new MapView({repeat: true}),
  viewState: {...HOME, ...ZOOM_LIMITS},
  onViewStateChange: ({viewState}) => deckInstance.setProps({viewState}),
  controller: {scrollZoom: true, dragRotate: false, touchRotate: false},
  getCursor: ({isDragging, isHovering}) => (isDragging ? "grabbing" : isHovering ? "pointer" : "grab"),
  onClick: ({object}) => setRegion(object?.properties.key ?? "global"),
  onAfterRender: () => {
    const viewport = deckInstance.getViewports()[0];
    for (const {button, position} of labels) {
      const [x, y] = viewport.project(position);
      button.style.left = `${Math.round(x - button.offsetWidth / 2)}px`;
      button.style.top = `${Math.round(y - button.offsetHeight - 5)}px`;
    }
  },
});

document.getElementById("map").append(...labels.map((d) => d.button));

invalidation.then(() => {
  deckInstance.finalize();
  labels.forEach((d) => d.button.remove());
});
```

```js
const COLORS = ["#ffc999", "#f98a33", "#c24e00", "#5c1f00"];
```

```js
// one set of columns for each selected year that has this source
const parts = await Promise.all(years.filter((year) => LOCATIONS[year].includes(source)).map(async (year) => {
  const table = await readLocations(year, source);
  return ["longitude", "latitude", "total", "pcr", "season"].map((name) => table.getChild(name)?.toArray());
}));
```

```js
const pairYears = mode === "two" ? bothYears(first, second, years) : [];
const pairParts = await Promise.all(pairYears.map(async (year) => {
  const columns = (table, names) => names.map((name) => table.getChild(name)?.toArray());
  const [a, b] = await Promise.all([first, second].map((key) => readLocations(year, key)));
  return [
    columns(a, ["longitude", "latitude", "total", `both_${second}`, `both_pcr_${second}`, "season"]),
    columns(b, ["longitude", "latitude", "total", "season"]),
  ];
}));
```

```js
const showPCR = measuresPCR(source) && cells === "pcr";
```

```js
const selected = regions.find((r) => r.key === region);
const [west, east, south, north] = selected?.bounds ?? [-180, 180, -90, 90];
```

```js
// zoom to the selected box, or back out
const {clientWidth: mapWidth, clientHeight: mapHeight} = document.getElementById("map");
const {longitude, latitude, zoom} = selected
  ? new WebMercatorViewport({width: mapWidth, height: mapHeight})
      .fitBounds([[west, south], [east, north]], {padding: 40})
  : HOME;

deckInstance.setProps({
  viewState: {
    longitude,
    latitude,
    zoom,
    ...ZOOM_LIMITS,
    transitionDuration: 1000,
    transitionInterpolator: new FlyToInterpolator(),
  },
});
```

```js
const step = selected ? 0.25 : 1;

const width = 360 / step;
const height = 170 / step + 1;

function add(totals, lons, lats, counts, seasons) {
  for (let i = 0; i < counts.length; ++i) {
    if (season !== "annual" && seasons[i] !== season) continue;
    const [x, y] = [lons[i], lats[i]];
    if (x < west || x > east || y < south || y > north || Math.abs(y) > 85) continue;
    const row = Math.round((85 - y) / step);
    const column = Math.round((x + 180) / step) % width;
    totals[row * width + column] += counts[i];
  }
}

function paint() {
  const totals = new Int32Array(width * height);
  for (const [lons, lats, total, pcr, seasons] of parts) add(totals, lons, lats, showPCR ? pcr : total, seasons);
  const filled = totals.filter((total) => total > 0).sort();
  const breaks = [];
  for (const p of [0.4, 0.7, 0.9]) {
    const value = Number((d3.quantileSorted(filled, p) ?? 0).toPrecision(1));
    breaks.push(Math.max(value, (breaks.at(-1) ?? 1) + 1));
  }
  const color = d3.scaleThreshold(breaks, COLORS);

  const image = new ImageData(width, height);
  totals.forEach((total, i) => {
    if (!total) return;
    const {r, g, b} = d3.rgb(color(total));
    image.data.set([r, g, b, 255], i * 4);
  });
  return {image, breaks: filled.length ? breaks : []};
}

const PAIR_COLORS = ["#1093ff", "#f26400", "#99a1af", "#161a26"];
const AGREE_COLORS = ["#1093ff", "#161a26", "#f26400", "#99a1af"];

function paintPair() {
  const [a, b, both, agree] = [0, 1, 2, 3].map(() => new Int32Array(width * height));
  for (const [[lons, lats, total, shared, agreed, seasons], other] of pairParts) {
    add(a, lons, lats, total, seasons);
    add(both, lons, lats, shared, seasons);
    if (agreed) add(agree, lons, lats, agreed, seasons);
    add(b, ...other);
  }

  const colorOf = shading === "agreement"
    ? (i) => (!a[i] ? null : AGREE_COLORS[!both[i] ? 3 : agree[i] === both[i] ? 0 : agree[i] ? 1 : 2])
    : (i) => (!a[i] && !b[i] ? null : PAIR_COLORS[both[i] ? 3 : a[i] && b[i] ? 2 : a[i] ? 0 : 1]);

  const image = new ImageData(width, height);
  let empty = true;
  for (let i = 0; i < a.length; ++i) {
    const color = colorOf(i);
    if (!color) continue;
    const {r, g, b: blue} = d3.rgb(color);
    image.data.set([r, g, blue, 255], i * 4);
    empty = false;
  }
  return {image, breaks: [], empty};
}

const {image, breaks, empty} = mode === "two" ? paintPair() : paint();
```

```js
for (const {key, button} of labels) button.classList.toggle("selected", key === region);

deckInstance.setProps({
  layers: [
    new GeoJsonLayer({id: "land", data: land, stroked: false, getFillColor: [214, 214, 208]}),
    new BitmapLayer({
      id: "observations",
      image,
      bounds: [-180 - step / 2, -85 - step / 2, 180 - step / 2, 85 + step / 2],
      _imageCoordinateSystem: COORDINATE_SYSTEM.LNGLAT,
      textureParameters: {minFilter: "nearest", magFilter: "nearest"},
    }),
    new GeoJsonLayer({
      id: "regions",
      data: regionShapes,
      pickable: true,
      autoHighlight: !selected,
      highlightColor: [16, 147, 255, 30],
      getFillColor: [16, 147, 255, 1],
      getLineColor: [16, 147, 255],
      getLineWidth: (d) => (d.properties.key === region ? 3 : 1.5),
      lineWidthUnits: "pixels",
      updateTriggers: {getLineWidth: region},
    }),
  ],
});
```

```js
const regionName = selected?.name ?? "Global";
```

```js
const SOURCES = new Map([
  ["iagos", "IAGOS"],
  ["gruan", "GRUAN"],
  ["contrailwatch", "ContrailWatch"],
  ["imperial_medium", "Imperial (nominal)"],
  ["imperial_high", "Imperial (strict)"],
  ["imperial_low", "Imperial (tolerant)"],
]);

const SEASONS = new Map([
  ["Annual", "annual"],
  ["Spring", "spring"],
  ["Summer", "summer"],
  ["Autumn", "autumn"],
  ["Winter", "winter"],
]);
const YEARS = new Map([["2025", [2025]], ["2024", [2024]], ["All years", [2024, 2025]]]);
const MONTHS = {spring: [3, 4, 5], summer: [6, 7, 8], autumn: [9, 10, 11], winter: [12, 1, 2]};
const measuresPCR = (key) => key === "iagos" || key === "gruan";
```

```js
const yearCoverage = coverage.filter((d) => years.includes(d.date.getUTCFullYear()));
const seasonCoverage = season === "annual"
  ? yearCoverage
  : yearCoverage.filter((d) => MONTHS[season].includes(d.date.getUTCMonth() + 1));

const compared = mode === "two" ? seasonCoverage.filter((d) => pairYears.includes(d.date.getUTCFullYear())) : seasonCoverage;
const dates = [...new Set(compared.map((d) => d3.utcFormat("%-d %B %Y")(d.date)))];
const period = dates.length === 0 ? "No data for this season yet."
  : dates.length === 1 ? `Data for ${dates[0]} only.`
  : mode === "two" ? `Compared over ${dates.length} days in ${pairYears.join(" and ")}.`
  : `Totals and daily averages over ${dates.length} days in ${years.join(" and ")}.`;
```

```js
const stats = Array.from(SOURCES, ([key, name]) => {
  const days = seasonCoverage.filter((d) => d.region === region && d.source === key);
  const total = (column) => (days.some((d) => d[column] != null) ? d3.sum(days, (d) => d[column]) : undefined);
  const all = total("sampled_cells");
  const cells = measuresPCR(key) ? "sampled_cells" : "flagged_cells";
  return {
    key,
    source: name,
    dayCount: days.length ? days.filter((d) => d[cells] > 0).length : undefined,
    all,
    allPerDay: d3.mean(days, (d) => d.sampled_cells),
    flaggedDayCount: measuresPCR(key) && days.length ? days.filter((d) => d.flagged_cells > 0).length : undefined,
    flagged: total("flagged_cells"),
    flaggedPerDay: d3.mean(days, (d) => d.flagged_cells),
    pcrRate: measuresPCR(key) && all >= 100
      ? d3.sum(days, (d) => d.pcr_amount) / d3.sum(days, (d) => d.sampled_amount)
      : undefined,
  };
});
```

# ContrailBench

### `observations`

Where and when the observations used in ContrailBench were made

```js
const segmented = (input) => (input.classList.add("segmented"), input);

const yearsInput = segmented(Inputs.radio(YEARS, {label: "Year", value: YEARS.get("2025")}));
const seasonInput = segmented(Inputs.radio(SEASONS, {label: "Season", value: "annual"}));
const sourceInput = segmented(Inputs.radio([...SOURCES.keys()], {label: "Source", format: (key) => SOURCES.get(key), value: "iagos"}));
const cellsInput = segmented(Inputs.radio(new Map([["All grid cells", "total"], ["PCR grid cells", "pcr"]]), {label: "Show", value: "total"}));
const shadingInput = segmented(Inputs.radio(new Map([["Overlap", "overlap"], ["Agreement", "agreement"]]), {label: "Show", value: "overlap"}));
const compareInput = segmented(Inputs.radio(["none", ...SOURCES.keys()], {label: "Compare with", format: (key) => SOURCES.get(key) ?? "None", value: "none"}));
const years = view(yearsInput);
const season = view(seasonInput);
const source = view(sourceInput);
const compare = view(compareInput);
const cells = view(cellsInput);
const shading = view(shadingInput);
```

```js
const isPair = (a, b) => b !== "none" && a !== b && !(measuresPCR(a) && measuresPCR(b))
  && !(a.startsWith("imperial") && b.startsWith("imperial"));
const bothYears = (a, b, list) => list.filter((year) => LOCATIONS[year].includes(a) && LOCATIONS[year].includes(b));
const mode = isPair(source, compare) ? "two" : "one";
const order = [...SOURCES.keys()];
const [first, second] = [source, mode === "two" ? compare : source].sort((a, b) => order.indexOf(a) - order.indexOf(b));
```

```js
const hasData = (key, yearList, seasonKey) => coverage.some((d) =>
  d.source === key && d.region === region
  && yearList.includes(d.date.getUTCFullYear())
  && (seasonKey === "annual" || MONTHS[seasonKey].includes(d.date.getUTCMonth() + 1))
  && d[measuresPCR(key) ? "sampled_cells" : "flagged_cells"] > 0);

const grey = (input, values, available) =>
  input.querySelectorAll("input").forEach((radio, i) => (radio.disabled = !available(values[i])));

grey(yearsInput, [...YEARS.values()], (list) => hasData(source, list, season));
grey(seasonInput, [...SEASONS.values()], (key) => hasData(source, years, key));
grey(sourceInput, [...SOURCES.keys()], (key) => hasData(key, years, season));
grey(cellsInput, ["total", "pcr"], () => measuresPCR(source));

const comparable = (a, b, yearList, seasonKey) => {
  const both = bothYears(a, b, yearList);
  return isPair(a, b) && hasData(a, both, seasonKey) && hasData(b, both, seasonKey);
};
grey(compareInput, ["none", ...SOURCES.keys()], (key) => key === "none" || comparable(source, key, years, season));
if (compare !== "none" && !comparable(source, compare, years, season)) {
  compareInput.value = "none";
  compareInput.dispatchEvent(new Event("input"));
}
if (mode === "two") {
  grey(yearsInput, [...YEARS.values()], (list) => comparable(first, second, list, season));
  grey(seasonInput, [...SEASONS.values()], (key) => comparable(first, second, years, key));
  const canAgree = measuresPCR(first) && pairs.some((d) =>
    d.first === first && d.second === second && d.region === region && d.both > 0
    && years.includes(d.date.getUTCFullYear())
    && (season === "annual" || MONTHS[season].includes(d.date.getUTCMonth() + 1)));
  grey(shadingInput, ["overlap", "agreement"], (key) => key === "overlap" || canAgree);
  if (shading === "agreement" && !canAgree) {
    shadingInput.value = "overlap";
    shadingInput.dispatchEvent(new Event("input"));
  }
}

cellsInput.style.display = mode === "two" ? "none" : "";
shadingInput.style.display = mode === "two" ? "" : "none";
document.getElementById("one-source").style.display = mode === "two" ? "none" : "";
```

<div id="map"></div>

```js
const aggregation = selected ? "" : " (aggregated to 1 deg)";
const number = d3.format(",");
const classes = breaks.length === 0 ? [] : [1, ...breaks].map((low, i) => {
  if (i === breaks.length) return `${number(low)}+`;
  const high = breaks[i] - 1;
  return low === high ? number(low) : `${number(low)}–${number(high)}`;
});
if (mode === "one") {
  display(html`<div class="legend">
    <span>${classes.length ? `${showPCR ? "PCR" : "Total"} grid cells${aggregation}:` : "No grid cells here."}</span>
    ${classes.map((label, i) => html`<span><i style="background: ${COLORS[i]}"></i>${label}</span>`)}
  </div>`);
} else {
  const [a, b] = [SOURCES.get(first), SOURCES.get(second)];
  const agreeing = shading === "agreement";
  const keys = agreeing
    ? ["All shared cells agree", "Some agree", "None agree", `${a}, no shared cells`]
    : [`Only ${a}`, `Only ${b}`, "Both, but no shared grid cells", "Both, with shared grid cells"];
  const colors = agreeing ? AGREE_COLORS : PAIR_COLORS;
  display(html`<div class="legend">
    <span>${empty ? "No grid cells here." : `Map squares${aggregation}:`}</span>
    ${empty ? [] : keys.map((label, i) => html`<span><i style="background: ${colors[i]}"></i>${label}</span>`)}
  </div>`);
  if (agreeing) {
    display(html`<div class="small">Agree means ${a} was in PCR in a grid cell with a ${b} attribution.</div>`);
  }
}
```

<h2 style="margin-top: 1rem;">${regionName}</h2>

${period}

<div id="one-source">

### Grid cells with in-situ measurements

```js
const sourceName = (name) => d3.create("span").classed("current-source", name === SOURCES.get(source)).text(name).node();

const count = d3.format(",");
const daily = d3.format(",.1~f");
const cell = (value, format = count, divide = "") => html`<td class="${divide}">${value == null ? "" : format(value)}</td>`;

display(html`<table class="coverage">
  <thead>
    <tr><th></th><th class="group divide" colspan="3"><div>All grid cells</div></th><th class="group divide" colspan="4"><div>PCR grid cells</div></th></tr>
    <tr>
      <th>Source</th>
      <th class="divide">Days</th><th>Total</th><th>Per day</th>
      <th class="divide">Days</th><th>Total</th><th>Per day</th>
      <th><abbr title="Weighted by flight distance for IAGOS and by sample count for GRUAN">PCR rate*</abbr></th>
    </tr>
  </thead>
  <tbody>${stats.filter((d) => measuresPCR(d.key)).map((d) => html`<tr>
    <td>${sourceName(d.source)}</td>
    ${cell(d.dayCount, count, "divide")}${cell(d.all)}${cell(d.allPerDay, daily)}
    ${cell(d.flaggedDayCount, count, "divide")}${cell(d.flagged)}${cell(d.flaggedPerDay, daily)}
    ${cell(d.pcrRate, d3.format(".1%"))}
  </tr>`)}</tbody>
</table>`);
```

<div class="small" style="margin-bottom: 1.5rem;">* PCR rate is weighted by flight distance for IAGOS and by sample count for GRUAN.</div>

### Grid cells with satellite attributions

```js
display(html`<table class="coverage">
  <thead><tr><th>Source</th><th>Days</th><th>Total</th><th>Per day</th></tr></thead>
  <tbody>${stats.filter((d) => !measuresPCR(d.key)).map((d) => html`<tr>
    <td>${sourceName(d.source)}</td>
    ${cell(d.dayCount)}${cell(d.flagged)}${cell(d.flaggedPerDay, daily)}
  </tr>`)}</tbody>
</table>`);
```

</div>

```js
function comparison() {
  const [a, b] = [SOURCES.get(first), SOURCES.get(second)];
  const inSeason = (d) => d.region === region && pairYears.includes(d.date.getUTCFullYear())
    && (season === "annual" || MONTHS[season].includes(d.date.getUTCMonth() + 1));
  const total = (key, column) => d3.sum(coverage.filter((d) => inSeason(d) && d.source === key), (d) => d[column]);
  const overlap = pairs.filter((d) => inSeason(d) && d.first === first && d.second === second);

  const insitu = measuresPCR(first);
  const allA = total(first, insitu ? "sampled_cells" : "flagged_cells");
  const allB = total(second, "flagged_cells");
  const both = d3.sum(overlap, (d) => d.both);
  const percent = (part, whole) => (whole ? d3.format(".1%")(part / whole) : "");

  const tables = [html`<div>
    <h3>Grid cell overlap</h3>
    <table class="coverage">
      <thead><tr><th>Only ${a}</th><th>Only ${b}</th><th>Both</th><th>Days with both</th></tr></thead>
      <tbody><tr>
        ${cell(allA - both)}${cell(allB - both)}${cell(both)}${cell(overlap.filter((d) => d.both > 0).length)}
      </tr></tbody>
    </table>
    ${measuresPCR(first) ? "" : html`<div class="small">${percent(both, allA)} of ${a} grid cells are also in ${b}, and ${percent(both, allB)} of ${b} grid cells are in ${a}.</div>`}
  </div>`];

  const bothPCR = d3.sum(overlap, (d) => d.both_pcr);
  if (first === "gruan") {
    tables.push(html`<div>
      <h3>Agreement</h3>
      <table class="coverage">
        <thead><tr><th>${a} grid cells</th><th>${b} attribution</th></tr></thead>
        <tbody>
          <tr><td>In PCR</td>${cell(bothPCR)}</tr>
          <tr><td>Not in PCR</td>${cell(both - bothPCR)}</tr>
          <tr><td>Share in PCR</td><td>${percent(bothPCR, both)}</td></tr>
        </tbody>
      </table>
      <div class="small">GRUAN balloons form no contrails, so grid cells without an attribution are left out.</div>
    </div>`);
  } else if (insitu) {
    const pcrA = total(first, "flagged_cells");
    tables.push(html`<div>
      <h3>Agreement</h3>
      <table class="coverage">
        <thead><tr><th>${a} grid cells</th><th>${b} attribution</th><th>No attribution</th></tr></thead>
        <tbody>
          <tr><td>In PCR</td>${cell(bothPCR)}${cell(pcrA - bothPCR)}</tr>
          <tr><td>Not in PCR</td>${cell(both - bothPCR)}${cell(allA - pcrA - both + bothPCR)}</tr>
          <tr><td>Share in PCR</td><td>${percent(bothPCR, both)}</td><td>${percent(pcrA - bothPCR, allA - both)}</td></tr>
        </tbody>
      </table>
      <div class="small">"No attribution" includes places and times the satellite doesn't cover.</div>
    </div>`);
  }
  return html`<div>${tables}</div>`;
}

display(mode === "two" && pairYears.length ? comparison() : html`<div></div>`);
```
