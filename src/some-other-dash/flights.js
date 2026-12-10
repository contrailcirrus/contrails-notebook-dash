// Plain browser module for the Heathrow flights demo (index.md).
// Uses the global `deck` from deck.gl's standalone bundle, loaded by a <script> tag in index.md.
//
// Data: deck.gl's example flight segments around London Heathrow
// (https://github.com/visgl/deck.gl-data), each row
// {name, country, start: [lon, lat, alt_m], end: [lon, lat, alt_m]}.

const DATA_URL = "https://raw.githubusercontent.com/visgl/deck.gl-data/master/examples/line/heathrow-flights.json";
const ALT_MAX = 12000; // metres; top of the colour scale (one sample has a bad 23 km reading)
const HIGH_ALT = 8000; // metres; threshold for the "track above 8 km" tile

const {DeckGL, MapView, TileLayer, BitmapLayer, LineLayer, ScatterplotLayer} = deck;
const $ = (id) => document.getElementById(id);
document.getElementById("data-link").href = DATA_URL;

// ---------- Colour: tropo blue (low) → solar orange (high) via a pale mid ----------
const STOPS = [[16, 147, 255], [200, 205, 215], [242, 100, 0]];
const altColor = (alt) => {
  const t = Math.max(0, Math.min(1, alt / ALT_MAX)) * (STOPS.length - 1);
  const i = Math.min(STOPS.length - 2, Math.floor(t));
  const f = t - i;
  return STOPS[i].map((c, k) => Math.round(c + (STOPS[i + 1][k] - c) * f));
};
$("ramp").style.background = `linear-gradient(to right, ${STOPS.map((c) => `rgb(${c})`).join(",")})`;

// ---------- State ----------
let segments = [];
let flights = [];       // [{name, country, maxAlt, cruiseAlt, n}]
const state = {country: "", minAlt: 0, selected: null};

// ---------- Map ----------
const INITIAL_VIEW = {longitude: -0.46, latitude: 51.47, zoom: 7, pitch: 40, bearing: 0};

const basemap = new TileLayer({
  id: "basemap",
  data: "https://basemaps.cartocdn.com/light_nolabels/{z}/{x}/{y}@2x.png",
  minZoom: 0, maxZoom: 19, tileSize: 256,
  renderSubLayers: (props) => {
    const {west, south, east, north} = props.tile.bbox;
    return new BitmapLayer(props, {data: null, image: props.data, bounds: [west, south, east, north]});
  },
});

const deckgl = new DeckGL({
  container: "map",
  style: {position: "absolute", inset: 0},
  views: new MapView(),
  initialViewState: INITIAL_VIEW,
  controller: true,
  getTooltip: ({object, layer}) => {
    if (!object) return null;
    if (layer.id === "heathrow") return {className: "deck-tooltip", text: "London Heathrow (LHR)"};
    return {
      className: "deck-tooltip",
      text: `${object.name} · ${object.country}\n${(object.end[2] / 1000).toFixed(1)} km`,
    };
  },
});

// ---------- Filtering + rendering ----------
const visible = (s) =>
  (!state.country || s.country === state.country) && s.end[2] >= state.minAlt;

function render() {
  const shown = segments.filter(visible);
  const sel = state.selected;

  const lines = new LineLayer({
    id: "flights",
    data: shown,
    getSourcePosition: (d) => d.start,
    getTargetPosition: (d) => d.end,
    getColor: (d) => {
      const c = altColor(d.end[2]);
      return sel && d.name !== sel ? [...c, 40] : [...c, 230];
    },
    getWidth: (d) => (sel && d.name === sel ? 4 : 2),
    widthUnits: "pixels",
    pickable: true,
    autoHighlight: true,
    highlightColor: [22, 26, 38, 200],
    onClick: ({object}) => object && select(object.name),
    updateTriggers: {getColor: sel, getWidth: sel},
  });

  const airport = new ScatterplotLayer({
    id: "heathrow",
    data: [{position: [-0.4543, 51.47]}],
    getPosition: (d) => d.position,
    getRadius: 6, radiusUnits: "pixels",
    getFillColor: [22, 26, 38], getLineColor: [255, 255, 255],
    stroked: true, lineWidthMinPixels: 2, pickable: true,
  });

  deckgl.setProps({layers: [basemap, lines, airport]});
  updateKpis(shown);
  updateList();
}

function updateKpis(shown) {
  const names = new Set(shown.map((s) => s.name));
  $("kpi-flights").textContent = names.size;
  $("kpi-segments").textContent = shown.length.toLocaleString();

  const cruise = flights.filter((f) => names.has(f.name)).map((f) => f.cruiseAlt).sort((a, b) => a - b);
  $("kpi-cruise").textContent = cruise.length ? (cruise[Math.floor(cruise.length / 2)] / 1000).toFixed(1) : "–";

  const high = shown.filter((s) => s.end[2] >= HIGH_ALT).length;
  $("kpi-high").textContent = shown.length ? Math.round((100 * high) / shown.length) : "–";
}

function updateList() {
  const list = $("flights");
  list.replaceChildren(
    ...flights
      .filter((f) => !state.country || f.country === state.country)
      .map((f) => {
        const li = document.createElement("li");
        li.className = f.name === state.selected ? "active" : "";
        li.innerHTML = `<span class="id"></span><span class="alt"></span><span class="meta"></span>`;
        li.querySelector(".id").textContent = f.name;
        li.querySelector(".alt").textContent = `${(f.cruiseAlt / 1000).toFixed(1)} km`;
        li.querySelector(".meta").textContent = `${f.country} · ${f.n} segments`;
        li.onclick = () => select(f.name);
        return li;
      })
  );
}

function select(name) {
  state.selected = state.selected === name ? null : name;
  render();
}

// ---------- Controls ----------
$("country").onchange = (e) => { state.country = e.target.value; state.selected = null; render(); };
$("min-alt").oninput = (e) => {
  state.minAlt = +e.target.value;
  $("min-alt-out").textContent = `${state.minAlt.toLocaleString()} m`;
  render();
};
$("reset").onclick = () => {
  Object.assign(state, {country: "", minAlt: 0, selected: null});
  $("country").value = "";
  $("min-alt").value = 0;
  $("min-alt-out").textContent = "0 m";
  deckgl.setProps({initialViewState: {...INITIAL_VIEW, transitionDuration: 600}});
  render();
};

// ---------- Load ----------
fetch(DATA_URL)
  .then((r) => { if (!r.ok) throw new Error(r.statusText); return r.json(); })
  .then((data) => {
    // Drop the odd sample far above any airliner ceiling
    segments = data.filter((s) => s.end[2] <= 15000 && s.start[2] <= 15000);

    const byFlight = new Map();
    for (const s of segments) {
      const f = byFlight.get(s.name) ?? {name: s.name, country: s.country, alts: [], n: 0};
      f.alts.push(s.end[2]);
      f.n++;
      byFlight.set(s.name, f);
    }
    // Cruise altitude: the 90th percentile of a flight's altitudes
    flights = [...byFlight.values()]
      .map(({alts, ...f}) => {
        alts.sort((a, b) => a - b);
        return {...f, cruiseAlt: alts[Math.floor(alts.length * 0.9)]};
      })
      .sort((a, b) => b.cruiseAlt - a.cruiseAlt);

    const countries = [...new Set(flights.map((f) => f.country))].sort();
    $("country").append(...countries.map((c) => new Option(c, c)));

    $("status").remove();
    render();
  })
  .catch((err) => { $("status").textContent = `Could not load data: ${err.message}`; });

// Report height to a parent iframe, like src/@components/observer.js
new ResizeObserver(([e]) => parent.postMessage({height: e.target.offsetHeight}, "*"))
  .observe(document.documentElement);
