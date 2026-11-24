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

  /* Curve controls (one block per curve, half the page width): a single
     column of controls, with the remove button beside the first row. The
     .curve-style wrapper is display: contents, which makes each styling row a
     direct grid item. Items are placed by grid-area:
       source (forecast + observations) | remove
       context (season + region)
       style (color | dash | opacity)                                        */
  div.curve-controls {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 24px;
    grid-template-rows: repeat(3, 32px);
    grid-template-areas:
      "source  remove"
      "context context"
      "style   style";
    gap: 4px 0.5rem;
    /* Border around each curve's whole control group */
    padding: 6px 8px;
    border: 1.5px solid var(--theme-foreground-fainter);
    border-radius: 12px;
  }
  div.curve-controls > div.curve-style {
    display: contents;
  }
  div.curve-controls .source-pair { grid-area: source; }
  div.curve-controls .context-pair { grid-area: context; }
  div.curve-controls .curve-style-toolbar { grid-area: style; min-width: 0; }

  /* Two-dropdown pills: "Contrails.org + IAGOS" and "Annual · Global". Each
     name is visible text with a transparent native <select> stretched over
     it, so a click on the name opens that select's dropdown. */
  .picker-pair {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
    box-sizing: border-box;
    height: 32px;
    padding: 0 13px;
    font-size: 13px;
    white-space: nowrap;
  }
  .pick-separator {
    color: var(--theme-foreground-faint);
  }
  .pick {
    position: relative;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 2px 6px;
    margin: 0 -6px;
    border-radius: 6px;
    color: var(--theme-foreground);
    transition: background 0.12s;
  }
  /* Chevron after each name, hinting that it opens a menu */
  .pick::after {
    content: "";
    width: 10px;
    height: 6px;
    background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6' viewBox='0 0 10 6'%3E%3Cpath d='M1 1l4 4 4-4' fill='none' stroke='%23939598' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") no-repeat center;
  }
  .pick:hover {
    background: var(--theme-foreground-faintest);
  }
  .pick:focus-within {
    outline: 2px solid var(--theme-foreground);
    outline-offset: 1px;
  }
  .pick > select {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    margin: 0;
    opacity: 0;
    font-size: 13px;
    cursor: pointer;
  }

  /* List of curves: two curve groups per row (one on phones). The add button
     is the last grid cell, a dashed placeholder where the next curve will go. */
  div.curve-list {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.5rem;
    margin: 0.5rem 0 1rem;
  }
  @media (max-width: 640px) {
    div.curve-list {
      grid-template-columns: minmax(0, 1fr);
    }
  }
  button.curve-remove {
    grid-area: remove;
    align-self: center;
    justify-self: center;
    display: flex;
    align-items: center;
    justify-content: center;
    width: 24px;
    height: 24px;
    margin: 0;
    padding: 0;
    border: none;
    border-radius: 50%;
    background: none;
    color: var(--theme-foreground-faint);
    font-size: 18px;
    line-height: 1;
    cursor: pointer;
    transition: color 0.12s, background 0.12s;
  }
  button.curve-remove:hover {
    color: var(--theme-foreground);
    background: var(--theme-foreground-faintest);
  }
  /* With a single curve the remove button is hidden but keeps its column */
  button.curve-remove[hidden] {
    display: flex;
    visibility: hidden;
  }
  button.curve-add {
    min-height: 3rem;
    margin: 0;
    padding: 5px 13px;
    border: 1.5px dashed var(--theme-foreground-fainter);
    border-radius: 12px;
    background: transparent;
    color: var(--theme-foreground-muted);
    font: inherit;
    font-size: 13px;
    cursor: pointer;
    transition: color 0.12s, border-color 0.12s;
  }
  button.curve-add:hover {
    border-color: var(--theme-foreground-faint);
    color: var(--theme-foreground);
  }
  button.curve-remove:focus-visible,
  button.curve-add:focus-visible {
    outline: 2px solid var(--theme-foreground);
    outline-offset: 2px;
  }

  /* Line style panel: one toolbar row (color swatches | dash patterns |
     opacity). --curve-color is set on the wrapper by JS and still inherits
     through display: contents. */
  div.curve-style {
    --curve-color: #161a26;
  }
  .curve-style-toolbar {
    display: flex;
    align-items: center;
    box-sizing: border-box;
    height: 32px;
    /* Packed to the left with tight spacing, so the row is about as wide as
       the season + map row above rather than spreading across the card */
    padding: 0 4px;
    gap: 6px;
    margin-top: 4px;
    justify-content: flex-start;
  }
  .curve-style-set {
    display: flex;
    align-items: center;
    gap: 2px;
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
  /* Opacity buttons: a dot at each opacity, ringed like the color swatches
     when selected (the ring is on the button so it isn't faded with the dot) */
  .curve-style button.opacity-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 16px;
    height: 16px;
    border-radius: 50%;
    transition: box-shadow 0.12s;
  }
  .curve-style button.opacity-btn:hover {
    box-shadow: 0 0 0 1.5px var(--theme-foreground-fainter);
  }
  .curve-style button.opacity-btn[aria-pressed="true"] {
    box-shadow: 0 0 0 1.5px var(--theme-foreground-muted);
  }
  .opacity-dot {
    width: 11px;
    height: 11px;
    border-radius: 50%;
    background: var(--curve-color);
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

<!-- Curve controls: one row of controls per curve, with add/remove -->
```js
const FORECASTS = new Map([
  ["Contrails.org", "contrails-org"],
  ["Google", "google"],
]);
const OBSERVATIONS = new Map([
  ["IAGOS", "iagos"],
  ["GRUAN", "gruan"],
  ["ContrailWatch", "contrailwatch"],
]);
const SEASONS = new Map([
  ["Annual", "annual"],
  ["DJF", "winter"],
  ["MAM", "spring"],
  ["JJA", "summer"],
  ["SON", "autumn"],
]);
const REGIONS = new Map([
  ["Global", "global"],
  ["CONUS", "conus"],
]);
const COLORS = new Map([
  ["Black", "#161a26"],
  ["Blue", "#1093ff"],
  ["Orange", "#f26400"],
]);
// Values are SVG stroke-dasharray patterns (used with round line caps)
const DASHES = new Map([
  ["Solid", "none"],
  ["Dashed", "6 5"],
  ["Dotted", "0 5"],
]);
const OPACITIES = [1, 0.75, 0.5, 0.25];

// Combined line-styling control: color swatches, dash-pattern buttons and
// opacity buttons in a single toolbar row. Its value is { color, dash, opacity } and it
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
        <svg width="22" height="10" viewBox="2 0 22 10" aria-hidden="true">
          <line x1="3" y1="5" x2="23" y2="5" stroke="currentColor" stroke-width="2"
            stroke-linecap="round" stroke-dasharray=${dash} />
        </svg>
      </button>`,
  );
  // Opacity buttons are a dot in the curve color at that opacity; the
  // percentage is in the tooltip and accessible label
  const opacityButtons = opacities.map((opacity) => {
    const percent = `${Math.round(opacity * 100)}%`;
    return html`<button type="button" class="opacity-btn" data-opacity=${opacity}
      title=${`Opacity ${percent}`} aria-label=${`Opacity ${percent}`}>
      <span class="opacity-dot" style=${{ opacity }}></span>
    </button>`;
  });

  const root = html`<div class="curve-style">
    <div class="curve-style-toolbar">
      <div class="curve-style-set" role="group" aria-label="Color">${swatches}</div>
      <span class="curve-style-divider"></span>
      <div class="curve-style-set" role="group" aria-label="Line style">${dashButtons}</div>
      <span class="curve-style-divider"></span>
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

// Two dropdowns shown as one pill of text, e.g. "Contrails.org + IAGOS" or
// "Annual · Global". Each name has an invisible native <select> laid over it,
// so clicking a name opens a dropdown for that half while the visible text
// sizes to its content. `pickers` is two { key, label, options, value }; the
// value is { [key]: selected value } for both, and it emits "input" events.
function pickerPairInput({ pickers, separator, className }) {
  const picker = ({ label, options, value }) => {
    const text = html`<span class="pick-text"></span>`;
    const select = html`<select aria-label=${label}>${[...options].map(
      ([name, v]) => html`<option value=${v} selected=${v === value}>${name}</option>`,
    )}</select>`;
    const sync = () => (text.textContent = select.selectedOptions[0].textContent);
    select.addEventListener("input", sync);
    sync();
    return { el: html`<span class="pick">${text}${select}</span>`, select };
  };

  const [a, b] = pickers.map(picker);
  const root = html`<div class=${`picker-pair ${className}`}>
    ${a.el}<span class="pick-separator">${separator}</span>${b.el}
  </div>`;
  Object.defineProperty(root, "value", {
    get: () => ({
      [pickers[0].key]: a.select.value,
      [pickers[1].key]: b.select.value,
    }),
  });
  return root;
}

// One curve's controls: forecast + observations pill, season + region pill
// and the line-styling control, laid out by the .curve-controls grid, plus a
// remove button. Its value is
// { forecast, observations, season, region, color, dash, opacity }.
function curveControls(spec, onRemove) {
  const inputs = {
    source: pickerPairInput({
      className: "source-pair",
      separator: "+",
      pickers: [
        { key: "forecast", label: "Forecast", options: FORECASTS, value: spec.forecast },
        { key: "observations", label: "Observations", options: OBSERVATIONS, value: spec.observations },
      ],
    }),
    context: pickerPairInput({
      className: "context-pair",
      separator: "·",
      pickers: [
        { key: "season", label: "Season", options: SEASONS, value: spec.season },
        { key: "region", label: "Region", options: REGIONS, value: spec.region },
      ],
    }),
    style: curveStyleInput({
      colors: COLORS,
      dashes: DASHES,
      opacities: OPACITIES,
      value: { color: spec.color, dash: spec.dash, opacity: spec.opacity },
    }),
  };
  const removeButton = html`<button type="button" class="curve-remove"
    title="Remove curve" aria-label="Remove curve">×</button>`;
  removeButton.onclick = onRemove;

  const root = html`<div class="curve-controls">
    ${inputs.source}${inputs.context}${inputs.style}${removeButton}
  </div>`;
  root.removeButton = removeButton;
  Object.defineProperty(root, "value", {
    get: () => ({
      ...inputs.source.value,
      ...inputs.context.value,
      ...inputs.style.value,
    }),
  });
  return root;
}

// List of curves laid out two per row, with an "Add curve" button as the last
// grid cell. Its value is an array of curve specs. Input events from each
// curve's controls bubble up to the list root; adding or removing a curve
// dispatches one explicitly.
function curveListInput(initial) {
  const addButton = html`<button type="button" class="curve-add">+ Add curve</button>`;
  const root = html`<div class="curve-list">${addButton}</div>`;
  const curveRows = () => [...root.querySelectorAll(":scope > .curve-controls")];

  const refresh = () => {
    // Keep at least one curve: hide the remove button when only one is left
    const rows = curveRows();
    for (const row of rows) row.removeButton.hidden = rows.length === 1;
    root.dispatchEvent(new Event("input", { bubbles: true }));
  };
  const add = (spec) => {
    const row = curveControls(spec, () => {
      row.remove();
      refresh();
    });
    root.insertBefore(row, addButton);
  };

  addButton.onclick = () => {
    // Start from the last curve's data selection, with the next color/dash
    // combination so the new curve is distinguishable
    const rows = curveRows();
    const n = rows.length;
    const colors = [...COLORS.values()];
    const dashes = [...DASHES.values()];
    add({
      ...rows.at(-1)?.value,
      color: colors[n % colors.length],
      dash: dashes[Math.floor(n / colors.length) % dashes.length],
      opacity: 1,
    });
    refresh();
  };

  for (const spec of initial) add(spec);
  refresh();
  Object.defineProperty(root, "value", {
    get: () => curveRows().map((row) => row.value),
  });
  return root;
}

const curvesInput = curveListInput([
  {
    forecast: "contrails-org",
    observations: "iagos",
    season: "annual",
    region: "global",
    color: "#161a26",
    dash: "none",
    opacity: 1,
  },
]);
display(curvesInput);

const curves = Generators.input(curvesInput);
```

<!-- Figure -->
```js
const W = Math.min(width - 32, 760);  // subtracting padding of 2rem = 32px
const H = Math.max(250, Math.round(W * (470 / 760)));
const screenAngleDeg = (Math.atan2(H / 100, W / 28) * 180) / Math.PI;

// Line + dots for each curve, filtered and styled by its own controls
const curveMarks = curves.flatMap((curve) => {
  const data = allData.filter(
    (d) =>
      d.region === curve.region &&
      d.season === curve.season &&
      d.forecast === curve.forecast,
  );
  const x = (d) => d.penalty * 100;
  const y = (d) => d[`${curve.observations}_hit_rate`] * 100;
  return [
    Plot.line(data, {
      x,
      y,
      stroke: curve.color,
      strokeOpacity: curve.opacity,
      strokeWidth: 2,
      strokeDasharray: curve.dash,
      strokeLinecap: "round",
    }),
    Plot.dot(data, {
      x,
      y,
      r: 4,
      fill: curve.color,
      fillOpacity: curve.opacity,
    }),
  ];
});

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
  ...curveMarks,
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

