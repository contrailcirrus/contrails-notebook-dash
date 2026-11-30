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

  .curve-control {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.2rem;
  }

  .curve-style {
    display: flex;
    align-items: center;
    gap: 0.2rem;
    margin-left: auto;
  }

  .curve-control > form,
  .curve-style > form {
    width: auto;
    flex: 0 0 auto;
    margin: 0;
    min-height: 0;
  }

  .curve-control select {
    appearance: none;
    border: none;
    background: none;
    padding: 0;
    margin: 0;
    font: inherit;
    color: inherit;
    cursor: pointer;
    field-sizing: content;
  }

  .curve-control button,
  .add-curve button {
    appearance: none;
    border: none;
    background: none;
    padding: 0;
    margin: 0;
    font: inherit;
    color: inherit;
    cursor: pointer;
  }

</style>

```js
import "../@components/observer.js";
```

<!-- Benchmark data -->
```js
const allData = await FileAttachment("benchmarks.csv").csv({ typed: true });
```

<!-- Benchmark dimensions -->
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
  ["Spring", "spring"],
  ["Summer", "summer"],
  ["Fall", "autumn"],
  ["Winter", "winter"],
]);
const REGIONS = new Map([
  ["Global", "global"],
  ["USA", "conus"],
]);

const DATA_DIMS = [
  ["forecast", FORECASTS],
  ["observations", OBSERVATIONS],
  ["season", SEASONS],
  ["region", REGIONS],
];

```

<!-- Line style dimensions -->
```js
const COLOR = new Map([
  ["Black", "#161a26"],
  ["Blue", "#1093ff"],
  ["Orange", "#f26400"],
]);
const STROKE = new Map([
  ["Solid", "none"],
  ["Dashed", "6 5"],
  ["Dotted", "0 5"],
]);
const OPACITY = new Map([
  ["1.0", 1.0],
  ["0.8", 0.8],
  ["0.6", 0.6],
  ["0.4", 0.4],
]);

```

<!-- Available combinations of benchmarks -->
```js
const benchId = (r) => [r.forecast, r.observations, r.season, r.region].join("-");
const available = new Set(
  allData.flatMap((d) =>
    [...OBSERVATIONS.values()]
      .filter((o) => d[`${o}_hit_rate`] != null)
      .map((o) => benchId({ ...d, observations: o }))
  )
);

```

<!-- Line control UI -->
```js
const curveControlFactory = () => {

    const removeSelf = () => {
      const container = form.parentElement;
      form.remove();
      container?.dispatchEvent(new Event("input", { bubbles: true }));
    };

    const inputs = {
        forecast: Inputs.select(FORECASTS, { value: "contrails-org" }),
        observations: Inputs.select(OBSERVATIONS, { value: "iagos" }),
        season: Inputs.select(SEASONS, { value: "annual" }),
        region: Inputs.select(REGIONS, { value: "global" }),
        color: Inputs.select(COLOR),
        stroke: Inputs.select(STROKE),
        opacity: Inputs.select(OPACITY),
        remove: Inputs.button("×", { reduce: removeSelf }),
    }

    const form = Inputs.form(inputs, { template: (inputs) => {
        return html`<div class="curve-control">${inputs.forecast}·${inputs.observations}·${inputs.season}·${inputs.region}<div class="curve-style">${inputs.color}·${inputs.stroke}·${inputs.opacity}${inputs.remove}</div></div>`
    }});

    console.log(available);
    const updateAvailable = () => {
      const current = form.value;
      for (const [key, map] of DATA_DIMS) {
        for (const option of inputs[key].querySelectorAll("option")) {
          const value = map.get(option.textContent);
          option.disabled = !available.has(benchId({ ...current, [key]: value }));
        }
      }
    };
    form.addEventListener("input", updateAvailable);
    updateAvailable();

    return form;
};

```
<!-- Curve addition and removal -->
```js
const curveControls = document.createElement("div");
curveControls.classList.add("curve-list");
Object.defineProperty(curveControls, "value", {
  get: () => Array.from(curveControls.children, (el) => el.value),
});

const addCurveControls = () => {
  curveControls.append(curveControlFactory());
  curveControls.dispatchEvent(new Event("input", { bubbles: true }));
};
addCurveControls();

const curves = Generators.input(curveControls);
const addCurve = Inputs.button("+ Add benchmark", { reduce: addCurveControls });
addCurve.classList.add("add-curve");

```

<!-- Legend entries and subtitle -->
```js
const varying = DATA_DIMS.filter(
  ([k, v]) => new Set(curves.map((c) => c[k])).size > 1
);
const fixed = DATA_DIMS.filter((d) => !varying.includes(d));

const keyOf = (map, value) =>
  [...map].find(([k, v]) => v === value)[0];

const legendEntries = (
  varying.length == 0 ? [] : curves.map((curve) => ({
    ...curve,
    label: varying.map(([k, v]) => keyOf(v, curve[k])).join(" · "),
  })
));

const subtitle = (
  fixed.length == 0 || curves.length == 0 ? "" : fixed.map(
    ([k, v]) => keyOf(v, curves[0][k])
  ).join(" · ")
);

```

<!-- Figure -->
```js
const W = Math.min(width - 32, 760);  // subtracting padding of 2rem = 32px
const H = Math.max(250, Math.round(W * (470 / 760)));
const screenAngleDeg = (Math.atan2(H / 100, W / 28) * 180) / Math.PI;

const curveMarks = (curve) => {
  const curveData = allData.filter(
    (d) =>
      d.region === curve.region &&
      d.season === curve.season &&
      d.forecast === curve.forecast,
  );
  return [
    Plot.line(curveData, {
      x: (d) => d.penalty * 100,
      y: (d) => d[`${curve.observations}_hit_rate`] * 100,
      stroke: curve.color,
      strokeOpacity: curve.opacity,
      strokeWidth: 2,
      strokeDasharray: curve.stroke,
      strokeLinecap: "round",
    }),
    Plot.dot(curveData, {
      x: (d) => d.penalty * 100,
      y: (d) => d[`${curve.observations}_hit_rate`] * 100,
      r: 4,
      fill: curve.color,
      fillOpacity: curve.opacity,
    }),
  ];
};

const legendMarks = (entry, i) => {
  const y = 98 - 4 * i;
  return [
    Plot.line([[0.5, y], [1.5, y]], {
      stroke: entry.color,
      strokeOpacity: entry.opacity,
      strokeWidth: 2,
      strokeDasharray: entry.stroke,
      strokeLinecap: "round",
    }),
    Plot.text([entry], {
      text: [entry.label],
      x: 2,
      y: y,
      fontSize: 13,
      textAnchor: "start",
    }),
  ];
};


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
  ...curves.map(curveMarks),
  ...legendEntries.map(legendMarks),
];

const chart = Plot.plot({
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
  subtitle: subtitle,
  marks,
});
```

# ContrailBench

### `v2`

<div class="card">
  ${curveControls}
  ${addCurve}
</div>

<div class="card">
  ${chart}
</div>

