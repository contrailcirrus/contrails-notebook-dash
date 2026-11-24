---
title: ContrailBench v1
---

<!-- ─── Styles ─────────────────────────────────────────────────────────────── -->
<style>

  /* Better ghost width */
  body {
    max-width: 780px;
  }
  /* On mobile, remove the 2rem margin. This will look bad on dash.contrails.org, but
     good everywhere else */
  @media (max-width: 640px) {
    #observablehq-center {
      margin: 0;
    }
  }

  /* Curve controls: one shared grid with fixed 32px rows, so every dropdown
     lines up exactly with the line-styling rows beside it. The .curve-group and
     .curve-style wrappers are display: contents, which makes each dropdown form
     and each styling row a direct grid item placed by grid-area:
       forecast     | season | style (color + dash)
       observations | region | opacity
     Selectors are made more specific than the Observable Inputs defaults. */
  div.curve-controls {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    grid-template-rows: repeat(2, 32px);
    grid-template-areas:
      "forecast     season style"
      "observations region opacity";
    gap: 4px 0.75rem;
    margin: 0.5rem 0 1rem;
  }
  div.curve-controls > div.curve-group,
  div.curve-controls > div.curve-style {
    display: contents;
  }
  div.curve-controls > div.curve-group > form {
    width: 100%;
    min-width: 0;
    height: 32px;
    min-height: 0;
    margin: 0;
  }
  div.curve-controls > div.curve-group:nth-child(1) > form:nth-child(1) { grid-area: forecast; }
  div.curve-controls > div.curve-group:nth-child(1) > form:nth-child(2) { grid-area: observations; }
  div.curve-controls > div.curve-group:nth-child(2) > form:nth-child(1) { grid-area: season; }
  div.curve-controls > div.curve-group:nth-child(2) > form:nth-child(2) { grid-area: region; }
  div.curve-controls .curve-style-toolbar { grid-area: style; min-width: 0; }
  div.curve-controls .curve-style-opacity { grid-area: opacity; min-width: 0; }

  /* On narrow screens, the dropdowns in two columns, styling rows full width below */
  @media (max-width: 640px) {
    div.curve-controls {
      grid-template-columns: repeat(2, minmax(0, 1fr));
      grid-template-rows: repeat(4, 32px);
      grid-template-areas:
        "forecast     season"
        "observations region"
        "style        style"
        "opacity      opacity";
    }
  }

  /* Line style panel: toolbar (color swatches | dash patterns) + opacity row,
     each the same height as a dropdown. --curve-color is set on the wrapper by
     JS and still inherits through display: contents. */
  div.curve-style {
    --curve-color: #161a26;
  }
  .curve-style-toolbar,
  .curve-style-opacity {
    display: flex;
    align-items: center;
    box-sizing: border-box;
    height: 32px;
    padding: 0 10px 0 13px;
    border: 1.5px solid var(--theme-foreground-fainter);
    border-radius: 99px;
    gap: 8px;
    margin-top: 4px;
  }
  .curve-style-toolbar {
    justify-content: space-between;
  }
  .curve-style-set {
    display: flex;
    align-items: center;
    gap: 4px;
  }
  .curve-style-divider {
    width: 1px;
    height: 16px;
    background: var(--theme-foreground-fainter);
  }
  .curve-style button {
    margin: 0;
    padding: 0;
    border: none;
    background: none;
    cursor: pointer;
  }
  .curve-style button.swatch {
    width: 14px;
    height: 14px;
    margin: 0 2px;
    border-radius: 50%;
    background: var(--swatch);
    box-shadow:
      0 0 0 2px var(--theme-background),
      0 0 0 3.5px transparent;
    transition: box-shadow 0.12s;
  }
  .curve-style button.swatch:hover {
    box-shadow:
      0 0 0 2px var(--theme-background),
      0 0 0 3.5px var(--theme-foreground-fainter);
  }
  .curve-style button.swatch[aria-pressed="true"] {
    box-shadow:
      0 0 0 2px var(--theme-background),
      0 0 0 3.5px var(--swatch);
  }
  .curve-style button.dash-btn {
    display: inline-flex;
    padding: 3px 2px;
    border-radius: 6px;
    color: var(--theme-foreground-faint);
    transition: color 0.12s, background 0.12s;
  }
  .curve-style button.dash-btn:hover {
    color: var(--theme-foreground-muted);
  }
  .curve-style button.dash-btn[aria-pressed="true"] {
    color: var(--curve-color);
    background: var(--theme-foreground-faintest);
  }
  .curve-style button:focus-visible {
    outline: 2px solid var(--theme-foreground);
    outline-offset: 2px;
  }
  .curve-style-opacity > .curve-style-set {
    flex: 1;
    justify-content: space-between;
  }
  .curve-style button.opacity-btn {
    display: inline-flex;
    align-items: center;
    gap: 3px;
    padding: 2px 5px;
    border-radius: 6px;
    font-size: 11px;
    font-variant-numeric: tabular-nums;
    color: var(--theme-foreground-faint);
    transition: color 0.12s, background 0.12s;
  }
  .curve-style button.opacity-btn:hover {
    color: var(--theme-foreground-muted);
  }
  .curve-style button.opacity-btn[aria-pressed="true"] {
    color: var(--theme-foreground);
    background: var(--theme-foreground-faintest);
  }
  .opacity-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--curve-color);
  }

  div.curve-controls form > select {
    width: 100%;
    height: 32px; /* matches the line style panel rows */
    box-sizing: border-box;
    padding: 6px 30px 6px 13px;
    border-radius: 99px;
    border: 1.5px solid var(--theme-foreground-fainter);
    background-color: transparent;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6' viewBox='0 0 10 6'%3E%3Cpath d='M1 1l4 4 4-4' fill='none' stroke='%23939598' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E");
    background-repeat: no-repeat;
    background-position: right 12px center;
    color: var(--theme-foreground);
    font: inherit;
    font-size: 13px;
    appearance: none;
    -webkit-appearance: none;
    cursor: pointer;
    transition: border-color 0.12s;
  }
  div.curve-controls form > select:hover {
    border-color: var(--theme-foreground-faint);
  }
  div.curve-controls form > select:focus-visible {
    outline: none;
    border-color: var(--theme-foreground);
  }
</style>

```js
import "../@components/observer.js";
```

<!-- Benchmark data -->
```js
const allData = await FileAttachment("benchmarks.csv").csv({ typed: true });
```

# ContrailBench

### `v2`

<!-- Curve selectors (forecast, season, region, color) in a single row -->
```js
const uniqueValues = (key) => [...new Set(allData.map((d) => d[key]))].sort();

const forecastInput = Inputs.select(
  new Map([
    ["Contrails.org", "contrails-org"],
    ["Google", "google"],
  ]),
  { value: "contrails-org" }
);

const observationsInput = Inputs.select(
  new Map([
    ["IAGOS", "iagos"],
    ["GRUAN", "gruan"],
    ["ContrailWatch", "contrailwatch"],
  ]),
  { value: "contrails-org" }
);

const seasonInput = Inputs.select(
  new Map([
    ["Annual", "annual"],
    ["Spring", "spring"],
    ["Summer", "summer"],
    ["Fall", "autumn"],
    ["Winter", "winter"],
  ]),
  { value: "annual" }
);

const regionInput = Inputs.select(
  new Map([
     ["Global", "global"],
     ["USA", "conus"],
  ]),
  { value: "global" }
);

// Combined line-styling control: color swatches + dash-pattern buttons in one
// toolbar, opacity slider below. Its value is { color, dash, opacity } and it
// emits "input" events, so it works with Generators.input like a built-in input.
function curveStyleInput({ colors, dashes, opacities, value }) {
  const state = { ...value };

  const swatches = [...colors].map(
    ([name, color]) =>
      html`<button type="button" class="swatch" title=${name} aria-label=${name}
        style=${{ "--swatch": color }} data-color=${color}></button>`,
  );
  const dashButtons = [...dashes].map(
    ([name, dash]) =>
      html`<button type="button" class="dash-btn" title=${name} aria-label=${name} data-dash=${dash}>
        <svg width="26" height="10" viewBox="0 0 26 10" aria-hidden="true">
          <line x1="3" y1="5" x2="23" y2="5" stroke="currentColor" stroke-width="2"
            stroke-linecap="round" stroke-dasharray=${dash} />
        </svg>
      </button>`,
  );
  const opacityButtons = opacities.map(
    (opacity) =>
      html`<button type="button" class="opacity-btn" data-opacity=${opacity}
        aria-label=${`Opacity ${Math.round(opacity * 100)}%`}>
        <span class="opacity-dot" style=${{ opacity }}></span>${Math.round(opacity * 100)}%
      </button>`,
  );

  const root = html`<div class="curve-style">
    <div class="curve-style-toolbar">
      <div class="curve-style-set" role="group" aria-label="Color">${swatches}</div>
      <span class="curve-style-divider"></span>
      <div class="curve-style-set" role="group" aria-label="Line style">${dashButtons}</div>
    </div>
    <div class="curve-style-opacity">
      <div class="curve-style-set" role="group" aria-label="Opacity">${opacityButtons}</div>
    </div>
  </div>`;

  const render = () => {
    root.style.setProperty("--curve-color", state.color);
    for (const b of swatches) b.setAttribute("aria-pressed", b.dataset.color === state.color);
    for (const b of dashButtons) b.setAttribute("aria-pressed", b.dataset.dash === state.dash);
    for (const b of opacityButtons) b.setAttribute("aria-pressed", +b.dataset.opacity === state.opacity);
  };
  const update = (patch) => {
    Object.assign(state, patch);
    render();
    root.dispatchEvent(new Event("input", { bubbles: true }));
  };

  for (const b of swatches) b.onclick = () => update({ color: b.dataset.color });
  for (const b of dashButtons) b.onclick = () => update({ dash: b.dataset.dash });
  for (const b of opacityButtons) b.onclick = () => update({ opacity: +b.dataset.opacity });

  Object.defineProperty(root, "value", { get: () => ({ ...state }) });
  render();
  return root;
}

const styleInput = curveStyleInput({
  colors: new Map([
    ["Black", "#161a26"],
    ["Blue", "#1093ff"],
    ["Orange", "#f26400"],
  ]),
  // Values are SVG stroke-dasharray patterns (used with round line caps)
  dashes: new Map([
    ["Solid", "none"],
    ["Dashed", "6 5"],
    ["Dotted", "0 5"],
  ]),
  opacities: [1, 0.75, 0.5, 0.25],
  value: { color: "#161a26", dash: "none", opacity: 1 },
});

display(html`<div class="curve-controls">
  <div class="curve-group">${forecastInput}${observationsInput}</div><div class="curve-group">${seasonInput}${regionInput}</div>${styleInput}
</div>`);

const forecast = Generators.input(forecastInput);
const observations = Generators.input(observationsInput);
const season = Generators.input(seasonInput);
const region = Generators.input(regionInput);
const curveStyle = Generators.input(styleInput);
```

<!-- Figure -->
```js
const W = Math.min(width - 32, 760);  // subtracting padding of 2rem = 32px
const H = Math.max(250, Math.round(W * (470 / 760)));
const screenAngleDeg = (Math.atan2(H / 100, W / 28) * 180) / Math.PI;

const curveData = allData.filter(
  (d) =>
    d.region === region &&
    d.season === season &&
    d.forecast === forecast,
);

const marks = [
  Plot.line(
    [
      [0, 0],
      [32, 32],
    ],
    { stroke: "#939598", strokeDasharray: "4 3", strokeWidth: 1 },
  ),
  Plot.text([[1.5, 5.5]], {
    text: ["Random forecast"],
    fill: "#939598",
    fontSize: 13,
    rotate: -screenAngleDeg,
    textAnchor: "start",
  }),
  Plot.line(curveData, {
    x: (d) => d.penalty * 100,
    y: (d) => d[`${observations}_hit_rate`] * 100,
    stroke: curveStyle.color,
    strokeOpacity: curveStyle.opacity,
    strokeWidth: 2,
    strokeDasharray: curveStyle.dash,
    strokeLinecap: "round",
  }),
  Plot.dot(curveData, {
    x: (d) => d.penalty * 100,
    y: (d) => d[`${observations}_hit_rate`] * 100,
    r: 4,
    fill: curveStyle.color,
    fillOpacity: curveStyle.opacity,
  }),
];

const chartEl = Plot.plot({
  className: "plot",
  width: W,
  height: H,
  style: { fontSize: "15px" },
  marginLeft: 40,
  marginRight: 5,
  marginBottom: 52,
  marginTop: 24,
  x: {
    label: "Flight distance in forecast PCR (%)",
    domain: [0, 32],
    line: true,
    labelOffset: 42,
  },
  y: { label: "Hit rate (%)", domain: [0, 100], line: true, labelOffset: 5 },
  marks,
});
```
<div class="card">
  ${chartEl}
</div>

