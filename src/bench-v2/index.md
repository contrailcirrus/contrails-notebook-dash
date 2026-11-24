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

<!-- Curve selectors (forecast, season, region, color) in a single row -->
```js
const curveInputFactory = () => {
    return Inputs.form({
        
        forecast: Inputs.select(
          new Map([
            ["Contrails.org", "contrails-org"],
            ["Google", "google"],
          ]),
          { value: "contrails-org" }
        ),

        observations: Inputs.select(
          new Map([
            ["IAGOS", "iagos"],
            ["GRUAN", "gruan"],
            ["ContrailWatch", "contrailwatch"],
          ]),
          { value: "contrails-org" }
        ),
        
        season: Inputs.select(
          new Map([
            ["Annual", "annual"],
            ["Spring", "spring"],
            ["Summer", "summer"],
            ["Fall", "autumn"],
            ["Winter", "winter"],
          ]),
          { value: "annual" }
        ),
        
        region: Inputs.select(
          new Map([
             ["Global", "global"],
             ["USA", "conus"],
          ]),
          { value: "global" }
        ),
        
        color: Inputs.radio(
          new Map([
            ["Black", "#161a26"],
            ["Blue", "#1093ff"],
            ["Orange", "#f26400"],
          ]),
          { value: "#161a26" }
        ),
        
        stroke: Inputs.radio(
          new Map([
            ["Solid", "none"],
            ["Dashed", "6 5"],
            ["Dotted", "0 5"],
          ]),
          { value: "none" }
        ),
        
        opacity: Inputs.radio(
          new Map([
            ["1.0", 1.0],
            ["0.8", 0.8],
            ["0.6", 0.6],
            ["0.4", 0.4],
          ]),
          { value: 1.0 }
        ),

        remove: Inputs.button("Remove"),
    });
};

```
```js
const curveInput = curveInputFactory()
const curve = Generators.input(curveInput)

const addInput = Inputs.button("Add");

```

<!-- Figure -->
```js
const W = Math.min(width - 32, 760);  // subtracting padding of 2rem = 32px
const H = Math.max(250, Math.round(W * (470 / 760)));
const screenAngleDeg = (Math.atan2(H / 100, W / 28) * 180) / Math.PI;

const curveData = allData.filter(
  (d) =>
    d.region === curve.region &&
    d.season === curve.season &&
    d.forecast === curve.forecast,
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

<div class="grid grid-cols-2">
  <div class="card">
    ${curveInput}
  </div>
  <div class="card">
    ${addInput}
  </div>
</div>


<div class="card">
  ${chart}
</div>

