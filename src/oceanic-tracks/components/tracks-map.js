// Interactive globe/flat map of oceanic tracks, built on deck.gl.
//
// Usage:
//   const map = createTracksMap(container, {mapType: "globe", land, ocean, firs});
//   map.setTracks(tracks);
//   map.flyTo("atlantic");
//   map.destroy();

// deck.gl's standalone bundle defines `globalThis.deck`. Plain `npm:deck.gl` resolves to an
// ESM build that jsDelivr currently fails to produce.
import "npm:deck.gl@9.3.3/dist.min.js";
import {TRACK_STYLE, formatWindow} from "./legend.js";

const {DeckGL, _GlobeView, MapView, GeoJsonLayer, PathLayer, LinearInterpolator} = globalThis.deck;

// Tracks are drawn slightly above the surface so they sit over the basemap
// while the far side of the globe still hides them.
const ALTITUDE = 30000; // metres

// FIR labels only appear once zoomed in to one ocean, to avoid clutter.
const FIR_LABEL_MIN_ZOOM = 1.9;

// Camera positions, tuned for a ~490px-wide map. Flat (Web Mercator) needs lower zooms.
const VIEWS = {
  globe: {
    both: {longitude: -100, latitude: 52, zoom: 1.5},
    atlantic: {longitude: -36, latitude: 52, zoom: 2.3},
    pacific: {longitude: -178, latitude: 42, zoom: 1.8},
  },
  flat: {
    both: {longitude: -120, latitude: 50, zoom: 0.62},
    atlantic: {longitude: -36, latitude: 52, zoom: 2.2},
    pacific: {longitude: -180, latitude: 40, zoom: 1.6},
  },
};

export function createTracksMap(container, {mapType, land, ocean, firs}) {
  // Zoom out on narrower screens so both oceans still fit
  const viewFor = (key) => {
    const v = VIEWS[mapType][key];
    const shrink = Math.min(0, Math.log2((container.clientWidth || 490) / 490));
    return {...v, zoom: v.zoom + shrink, minZoom: 0, maxZoom: 6};
  };

  // The page owns the view state: deck.gl reports every move (drag, zoom or a
  // fly-to step) and we hand it straight back. flyTo() then just sets a new
  // target, which works however many times the buttons are pressed.
  let viewState = viewFor("both");
  const setViewState = (next) => {
    viewState = next;
    deck.setProps({viewState});
  };

  const deck = new DeckGL({
    container,
    style: {position: "relative"},
    views: mapType === "globe" ? new _GlobeView() : new MapView({repeat: true}),
    viewState,
    onViewStateChange: ({viewState: next}) => setViewState(next),
    controller: IS_TOUCH ? LOCKED : INTERACTIVE,
    pickingRadius: 5, // tracks are thin; make them easier to hover
    getTooltip: tooltip,
    onAfterRender: () => positionLabels(),
  });

  const stopTapToMove = IS_TOUCH ? tapToMove(container, deck) : () => {};

  // Redraw when the map's size settles or changes (e.g. the page stylesheet
  // arriving after the map starts); otherwise a phone can show a stale first
  // frame drawn at the wrong pixel ratio until the map is next moved.
  const resizeObserver = new ResizeObserver(() => requestAnimationFrame(() => deck.redraw(true)));
  resizeObserver.observe(container);

  // Labels are HTML positioned over the canvas, because deck.gl's TextLayer
  // doesn't draw on the globe view.
  const overlay = document.createElement("div");
  overlay.className = "label-overlay";
  container.appendChild(overlay);

  const firLabels = firs.features.map((f) => label("fir-label", f.properties.designator, centroid(f)));
  let trackLabels = [];

  const baseLayers = [
    new GeoJsonLayer({id: "land", data: land, filled: true, stroked: false, getFillColor: [210, 210, 210]}),
    new GeoJsonLayer({id: "ocean", data: ocean, filled: true, stroked: false, getFillColor: [255, 255, 255]}),
    new GeoJsonLayer({
      id: "firs",
      data: firs,
      pickable: true,
      filled: true,
      getFillColor: [0, 0, 0, 0],
      stroked: true,
      getLineColor: [0, 0, 0, 90],
      lineWidthMinPixels: 1,
      autoHighlight: true,
      highlightColor: [0, 0, 0, 12],
      parameters: {cullMode: "back", depthCompare: "always"},
    }),
  ];

  // `background` tracks (e.g. every day of a month) are drawn faintly underneath
  function setTracks(tracks, {background = []} = {}) {
    // Each track's ID sits just beyond its first point (the oceanic entry)
    trackLabels = tracks.map((t) => {
      const l = label("track-label", t.id, t.path[0], t.path[1]);
      l.el.style.color = TRACK_STYLE[t.direction].hex;
      return l;
    });
    overlay.replaceChildren(...firLabels.map((l) => l.el), ...trackLabels.map((l) => l.el));

    deck.setProps({
      layers: [
        ...baseLayers,
        new PathLayer({
          id: "background-tracks",
          data: background,
          getPath: (t) => t.path.map(([lon, lat]) => [lon, lat, ALTITUDE]),
          getColor: (t) => [...TRACK_STYLE[t.direction].rgb, 35],
          getWidth: 1.5,
          widthUnits: "pixels",
        }),
        new PathLayer({
          id: "tracks",
          data: tracks,
          pickable: true,
          getPath: (t) => t.path.map(([lon, lat]) => [lon, lat, ALTITUDE]),
          getColor: (t) => TRACK_STYLE[t.direction].rgb,
          getWidth: 2.5,
          widthUnits: "pixels",
          jointRounded: true,
          capRounded: true,
          autoHighlight: true,
          highlightColor: [22, 36, 64, 255],
        }),
      ],
    });
  }

  // Runs after every frame. It must never throw: an error here breaks
  // deck.gl's render loop, and the map then stops responding to the buttons.
  function positionLabels() {
    const vp = deck.getViewports()[0];
    if (!vp) return;
    for (const l of firLabels) placeSafely(l, vp, vp.zoom >= FIR_LABEL_MIN_ZOOM);
    for (const l of trackLabels) placeSafely(l, vp, true);
  }

  function placeSafely(l, vp, wanted) {
    try {
      place(l, vp, wanted);
    } catch {
      l.el.style.display = "none";
    }
  }

  function place(l, vp, wanted) {
    const [lon, lat] = l.at;
    // On the globe, hide labels on (or near) the far side. The flat (Web
    // Mercator) map can't project points near the poles, e.g. the centre of
    // a FIR that reaches the North Pole.
    const onFarSide = mapType === "globe" && angularDistance(lon, lat, vp.longitude, vp.latitude) > 80;
    const offFlatMap = mapType !== "globe" && Math.abs(lat) > 85;
    if (!wanted || onFarSide || offFlatMap) {
      l.el.style.display = "none";
      return;
    }

    let [x, y] = vp.project([lon, lat, ALTITUDE]);
    if (l.awayFrom) {
      // Nudge 9px away from the next point so the label doesn't sit on the line
      const [x2, y2] = vp.project([...l.awayFrom, ALTITUDE]);
      const len = Math.hypot(x - x2, y - y2) || 1;
      x += ((x - x2) / len) * 9;
      y += ((y - y2) / len) * 9;
    }
    const onScreen = x > -10 && y > -10 && x < vp.width + 10 && y < vp.height + 10;
    l.el.style.display = onScreen ? "" : "none";
    l.el.style.transform = `translate(${x}px, ${y}px) translate(-50%, -50%)`;
  }

  function flyTo(key) {
    setViewState({
      ...viewFor(key),
      transitionDuration: 1200,
      transitionInterpolator: new LinearInterpolator(["longitude", "latitude", "zoom"]),
    });
  }

  function destroy() {
    stopTapToMove();
    resizeObserver.disconnect();
    deck.finalize();
    container.innerHTML = "";
  }

  return {setTracks, flyTo, destroy};
}

// ----- Not trapping page scroll -----

// The mouse wheel never zooms the map (it would hijack scrolling the post);
// zoom with double-click, pinch or the view buttons instead.
const INTERACTIVE = {scrollZoom: false, dragRotate: false, touchRotate: false, keyboard: false};
const LOCKED = {...INTERACTIVE, dragPan: false, touchZoom: false, doubleClickZoom: false};
const IS_TOUCH = window.matchMedia("(pointer: coarse)").matches;

// On touch screens the map starts locked, so a swipe over it scrolls the page.
// A tap unlocks it; tapping elsewhere or scrolling it out of view locks it again.
// Returns a function that removes the listeners.
function tapToMove(container, deck) {
  const hint = document.createElement("div");
  hint.className = "map-hint";
  hint.textContent = "Tap the map to move it";
  container.appendChild(hint);

  const setLocked = (locked) => {
    container.classList.toggle("locked", locked);
    deck.setProps({controller: locked ? LOCKED : INTERACTIVE});
  };
  setLocked(true);

  // A tap is a short press that barely moves (a swipe to scroll is not)
  let down = null;
  const onDown = (e) => {
    down = {x: e.clientX, y: e.clientY, time: Date.now()};
  };
  const onUp = (e) => {
    const isTap = down && Math.hypot(e.clientX - down.x, e.clientY - down.y) < 10 && Date.now() - down.time < 500;
    if (isTap) setLocked(false);
    down = null;
  };
  const onDocumentDown = (e) => {
    if (!container.contains(e.target)) setLocked(true);
  };
  container.addEventListener("pointerdown", onDown, true);
  container.addEventListener("pointerup", onUp, true);
  document.addEventListener("pointerdown", onDocumentDown);

  // Inside an embedded post, taps outside the iframe never reach us, so also
  // lock when the map is mostly scrolled out of view
  const observer = new IntersectionObserver(([entry]) => entry.intersectionRatio < 0.5 && setLocked(true), {threshold: 0.5});
  observer.observe(container);

  return () => {
    document.removeEventListener("pointerdown", onDocumentDown);
    observer.disconnect();
  };
}

// ----- Helpers -----

function label(className, text, at, awayFrom) {
  const el = document.createElement("span");
  el.className = className;
  el.textContent = text;
  return {el, at, awayFrom};
}

// Rough centre of a FIR's outer ring (good enough for a label)
function centroid(feature) {
  const ring = feature.geometry.coordinates[0];
  const mean = (i) => ring.reduce((sum, p) => sum + p[i], 0) / ring.length;
  return [mean(0), mean(1)];
}

// Great-circle angle in degrees between two lon/lat points
function angularDistance(lon1, lat1, lon2, lat2) {
  const r = Math.PI / 180;
  const c = Math.sin(lat1 * r) * Math.sin(lat2 * r) + Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.cos((lon1 - lon2) * r);
  return Math.acos(Math.max(-1, Math.min(1, c))) / r;
}

const TOOLTIP_STYLE = {
  backgroundColor: "#fff",
  color: "#161a26",
  fontSize: "12px",
  lineHeight: "1.45",
  maxWidth: "320px",
  padding: "8px 10px",
  borderRadius: "4px",
  boxShadow: "0 1px 4px rgba(0,0,0,0.3)",
};

function tooltip({object, layer}) {
  if (!object) return null;
  if (layer.id === "firs") {
    return {html: `${escape(object.properties.designator)}<br/>${escape(object.properties.name)}`, style: TOOLTIP_STYLE};
  }
  const t = object;
  const levels = t.flight_levels ? t.flight_levels.map((f) => f.replace("FL", "")).join(", ") : "not published in track message";
  const lines = [
    `<strong>${escape(t.system)} ${escape(t.direction.toLowerCase())}, track ${escape(t.id)}</strong>`,
    `Valid ${escape(formatWindow(t.valid_from_utc, t.valid_to_utc))}`,
    `Flight levels: ${escape(levels)}`,
    `<span style="font-family: monospace; font-size: 11px; word-break: break-word;">${escape(t.route)}</span>`,
  ];
  if (t.unresolved_fixes.length) lines.push(`<em>Not drawn (no public coordinates): ${escape(t.unresolved_fixes.join(", "))}</em>`);
  if (t.unofficial_fixes?.length) lines.push(`<em>Unofficial positions (OpenNav): ${escape(t.unofficial_fixes.join(", "))}</em>`);
  if (!t.verified) lines.push(`<em>Not checked against an official track message</em>`);
  return {html: lines.join("<br/>"), style: TOOLTIP_STYLE};
}

const escape = (s) => String(s).replace(/[&<>"]/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"})[c]);
