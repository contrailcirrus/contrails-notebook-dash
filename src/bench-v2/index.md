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
// Display label -> data value. Shared by the selectors and the chart legend.
const benchmarkDimensions = new Map([
    ["Forecast", new Map([
      ["Contrails.org", "contrails-org"],
      ["Google", "google"],
    ])],
    ["Observations", new Map([
      ["IAGOS", "iagos"],
      ["GRUAN", "gruan"],
      ["ContrailWatch", "contrailwatch"],
    ])],
    ["Seasons", new Map([
      ["Annual", "annual"],
      ["Spring", "spring"],
      ["Summer", "summer"],
      ["Fall", "autumn"],
      ["Winter", "winter"],
    ])],
    ["Regions", new Map([
      ["Global", "global"],
      ["USA", "conus"],
    ])]
]);

```

<!-- Line dimensions -->
```js
const curveDimensions = new Map([
  ["Linestyle", new Map([
    ["Solid", "none"],
    ["Dashed", "6 5"],
    ["Dotted", "0 5"],
  ])],
  ["Color", new Map([
    ["Black", "#161a26"], 
    ["Blue", "#1093ff"],
    ["Orange", "#f26400"],
  ])],
  ["Opacity", new Map([
    ["100%", "1.0"],
    ["70%", "0.7"],
    ["40%", "0.4"],
    ["20%", "0.2"],
  ])],
]);

```

<!-- Select line property used for different benchmark dimensions. -->
```js
const available = ["Fixed", "Linestyle", "Color", "Opacity"];
const forecastsInput = Inputs.select(available);
const forecasts = Generators.input(forecastsInput);

const observationsInput = Inputs.select(available);
const observations = Generators.input(observationsInput);

const seasonsInput = Inputs.select(available);
const seasons = Generators.input(seasonsInput);

const regionsInput = Inputs.select(available);
const regions = Generators.input(regionsInput);

```

<!-- Restrict available properties. -->
```js
const restrict = (input, taken) => {
  const blocked = (e) => e != "Fixed" && taken.includes(e);
  for (const option of input.querySelectorAll("option")) {
    option.disabled = blocked(option.textContent);
  }
  if (blocked(input.value)) {
    input.value = "Fixed";
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }
};

restrict(forecastsInput, [observations, seasons, regions]);
restrict(observationsInput, [forecasts, seasons, regions]);
restrict(seasonsInput, [forecasts, observations, regions]);
restrict(regionsInput, [forecasts, observations, seasons]);
```

<!-- Forecast identifier(s) -->
```js
const forecastIdInput = (
  forecasts == "Fixed" ?
  Inputs.select(benchmarkDimensions.get("Forecast")) :
  Inputs.form(Object.fromEntries(
    Array.from(curveDimensions.get(forecasts).entries(), ([k, v], i) => 
      [v, Inputs.select(
        new Map([...benchmarkDimensions.get("Forecast"), ["", null]]),
        { value: i == 0 ? "contrails-org" : null, label: k }
      )]
    )
  ))
);
const forecastId = Generators.input(forecastIdInput);

```

<!-- Observations identifier(s) -->
```js
const observationIdInput = (
  observations == "Fixed" ?
  Inputs.select(benchmarkDimensions.get("Observations")) :
  Inputs.form(Object.fromEntries(
    Array.from(curveDimensions.get(observations).entries(), ([k, v], i) => 
      [v, Inputs.select(
        new Map([...benchmarkDimensions.get("Observations"), ["", null]]),
        { value: i == 0 ? "iagos" : null, label: k }
      )]
    )
  ))
);
const observationId = Generators.input(observationIdInput);

```

<!-- Region identifier(s) -->
```js
const regionIdInput = (
  regions == "Fixed" ?
  Inputs.select(benchmarkDimensions.get("Regions")) :
  Inputs.form(Object.fromEntries(
    Array.from(curveDimensions.get(regions).entries(), ([k, v], i) => 
      [v, Inputs.select(
        new Map([...benchmarkDimensions.get("Regions"), ["", null]]),
        { value: i == 0 ? "global" : null, label: k }
      )]
    )
  ))
);
const regionId = Generators.input(regionIdInput);

```

<!-- Season identifier(s) -->
```js
const seasonIdInput = (
  seasons == "Fixed" ?
  Inputs.select(benchmarkDimensions.get("Seasons")) :
  Inputs.form(Object.fromEntries(
    Array.from(curveDimensions.get(seasons).entries(), ([k, v], i) => 
      [v, Inputs.select(
        new Map([...benchmarkDimensions.get("Seasons"), ["", null]]),
        { value: i == 0 ? "annual" : null, label: k }
      )]
    )
  ))
);
const seasonId = Generators.input(seasonIdInput);

```

<!-- Assemble curves for plotting -->
```js
const properties = (mode, ids, name) =>
  mode == "Fixed"
    ? [{ [name]: ids }]
    : Object.entries(ids)
        .filter(([, v]) => v !== null)
        .map(([k, v]) => ({ [mode.toLowerCase()]: k, [name]: v }));

const defaults = { linestyle: "none", color: "#161a26", opacity: 1.0 };

const curves = d3.cross(
  properties(forecasts, forecastId, "forecast"),
  properties(observations, observationId, "observations"),
  properties(regions, regionId, "region"),
  properties(seasons, seasonId, "season"),
  (...parts) => Object.assign({}, defaults, ...parts)
);

```

<!-- Assemble entries for legend -->
```js
const labelOf = (dim, value) =>
  [...benchmarkDimensions.get(dim)].find(([, v]) => v === value)?.[0] ?? value;

const legendEntries = [
  [forecasts, forecastId, "Forecast"],
  [observations, observationId, "Observations"],
  [regions, regionId, "Regions"],
  [seasons, seasonId, "Seasons"],
]
  .filter(([mode]) => mode != "Fixed")
  .flatMap(([mode, ids, dim]) =>
    Object.entries(ids)
      .filter(([, v]) => v !== null)
      .map(([k, v]) => ({
        ...defaults,
        [mode.toLowerCase()]: k,
        label: labelOf(dim, v),
      }))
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
      strokeOpacity: +curve.opacity,
      strokeWidth: 2,
      strokeDasharray: curve.linestyle,
      strokeLinecap: "round",
    }),
    Plot.dot(curveData, {
      x: (d) => d.penalty * 100,
      y: (d) => d[`${curve.observations}_hit_rate`] * 100,
      r: 4,
      fill: curve.color,
      fillOpacity: +curve.opacity,
    }),
  ];
};

const legendMarks = (legend, i) => {
  const y = 98 - 4 * i;
  return [
    Plot.line([[0.5, y], [1.5, y]], {
      stroke: legend.color,
      strokeOpacity: +legend.opacity,
      strokeWidth: 2,
      strokeDasharray: legend.linestyle,
      strokeLinecap: "round",
    }),
    Plot.text([legend], {
      text: [legend.label],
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
  marks,
});
```

# ContrailBench

### `v2`

<div class="grid grid-cols-2" style="grid-auto-rows: auto;">
  <div class="card">
    Forecast
    ${forecastsInput}
    ${forecastIdInput}
  </div>
  
  <div class="card">
    Observations
    ${observationsInput}
    ${observationIdInput}
  </div>
  
  <div class="card">
    Regions
    ${regionsInput}
    ${regionIdInput}
  </div>
  
  <div class="card">
    Seasons
    ${seasonsInput}
    ${seasonIdInput}
  </div>
</div>

<div class="card">
  ${chart}
</div>

