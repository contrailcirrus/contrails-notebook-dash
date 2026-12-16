---
title: ContrailBench v2
---

<!-- ─── Styles ─────────────────────────────────────────────────────────────── -->
<style>

  /* Better ghost width */
  body {
    max-width: 780px;
  }
  
  /* Share button */
  .share {
    position: absolute;
    right: 0;
    top: 0;

    form {
      width: unset;
    }
    svg {
      margin-bottom: -3px;
    }
    /* "Copied!" text */
    .observablehq-pre-copied::before {
      padding: 0px 8px;
    }
  }

  /* On mobile, remove the 2rem margin. This will look bad on dash.contrails.org, but
     good everywhere else */
  @media (max-width: 640px) {
    #observablehq-center {
      margin: 0;
    }
  }

  .curve-table {
    width: 100%;
    max-width: none;
    margin: 0;
  }

  .curve-table th,
  .curve-table td {
    padding: 0.2rem 0.6rem 0.2rem 0;
    vertical-align: middle;
    white-space: nowrap;
  }

  .curve-table td.curve-style-cell,
  .curve-table th.curve-style-cell {
    padding-right: 0;
  }

  .curve-table th.curve-style-cell {
    text-align: right;
  }

  .curve-table td.curve-remove-cell,
  .curve-table th.curve-remove-cell {
    width: 1%;
    padding-left: 0.6rem;
    padding-right: 0;
  }

  .curve-control td.curve-remove-cell > form {
    justify-content: flex-end;
  }

  .curve-control td.curve-remove-cell button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 1em;
    height: 1em;
    line-height: 1;
    border: 1px solid var(--theme-foreground-faint);
    border-radius: 3px;
  }

  .curve-style {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 0.2rem;
  }

  .curve-control td > form,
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

  form.hide-toggle {
    width: auto;
    flex-wrap: nowrap;
    align-items: center;
    margin: 0.2rem 0;
    min-height: 0;
  }

  form.hide-toggle > label {
    order: 2;
    width: auto;
    white-space: nowrap;
    margin: 0;
    padding: 0;
    align-self: center;
    cursor: pointer;
  }

  form.hide-toggle > input[type="checkbox"] {
    order: 1;
    flex: 0 0 auto;
    margin: 0 0.35rem 0 0;
  }
  
  .bench-downloads {
    display: flex;
    align-items: flex-end;
    justify-content: flex-end;
    gap: 1rem;
    font-size: 12px;
    margin: 1rem 0;
    a {
      color: var(--theme-foreground-muted);
    }
  }

</style>

```js
import "../@components/observer.js";

```

<!-- Benchmark data -->
```js
const allData = await FileAttachment("benchmarks.csv").csv({ typed: true });
const allPcrRates = await FileAttachment("iagos_pcr_rate.csv").csv({ typed: true });

```

<!-- Benchmark dimensions -->
```js
const FORECASTS = new Map([
  ["Contrails.org", "contrails-org"],
  ["ERA5", "era5"],
  ["Google", "google"],
  ["UKMO", "ukmo"],
]);
const OBSERVATIONS = new Map([
  ["IAGOS", "iagos"],
  ["GRUAN", "gruan"],
  ["ContrailWatch", "contrailwatch"],
  ["Imperial (nominal)", "imperial_medium"],
  ["Imperial (strict)", "imperial_high"],
  ["Imperial (tolerant)", "imperial_low"],
]);
const SEASONS = new Map([
  ["Annual", "annual"],
  ["Spring", "spring"],
  ["Summer", "summer"],
  ["Autumn", "autumn"],
  ["Winter", "winter"],
]);
const REGIONS = new Map([
  ["Global", "global"],
  ["USA", "usa"],
  ["Europe", "europe"],
  ["North Atlantic", "north_atlantic"],
]);
const LEADS = new Map([
  ["+0h", 0],
  ["+12h", 12],
  ["+24h", 24],
  ["+36h", 36],
  ["", null],  // reserved for reanalysis
]);

const DATA_DIMS = [
  ["forecast", FORECASTS],
  ["lead", LEADS],
  ["observations", OBSERVATIONS],
  ["season", SEASONS],
  ["region", REGIONS],
];

const RESTRICTED_LEADS = new Map([
  ["era5", null],
  ["google", ["+0h"]],
]);

```

<!-- Line style dimensions -->
```js
const COLOR = new Map([
  ["Black", "#161a26"],
  ["Blue", "#1093ff"],
  ["Orange", "#f26400"],
  ["Navy", "#000080"],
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

<!-- Configuration from URL params -->
```js
const decode = (curve) => {
    const parts = curve.split(",");
    return {
      region: parts[0],
      season: parts[1],
      forecast: parts[2],
      lead: parts[3],
      observations: parts[4],
      color: parts[5],
      stroke: parts[6],
      opacity: parts[7],
    }
}

const urlParams = new URLSearchParams(location.search);
const curveParams = urlParams.getAll("curve").map(decode);

```

<!-- Available combinations of benchmarks -->
```js
const benchId = (r) => [r.region, r.season, r.forecast, r.observations].join("-");
const uncertain = (d, o) => (
    d[`${o}_hit_rate_lower`] == null ||
    d[`${o}_hit_rate_upper`] == null ||
    d[`${o}_hit_rate_upper`] - d[`${o}_hit_rate_lower`] >= 0.5
);
const omit = (d, o) => o.startsWith("imperial") && d.region == "north_atlantic";
const available = new Set(
  allData.flatMap((d) =>
    [...OBSERVATIONS.values()]
      .filter((o) => d[`${o}_hit_rate`] != null)
      .filter((o) => !uncertain(d, o))
      .filter((o) => !omit(d, o))
      .map((o) => benchId({ ...d, observations: o }))
  )
);

```

<!-- Line control UI -->
```js
const curveControlFactory = (init) => {

    const removeSelf = () => {
      const container = form.parentElement;
      form.remove();
      container?.dispatchEvent(new Event("input", { bubbles: true }));
    };

    const initValue = (map, value) => {
      const values = [...map.values()];
      const key = (v) => String(v ?? "");
      return values.find((v) => key(v) === key(value)) ?? values[0];
    };

    const inputs = {
        region: Inputs.select(REGIONS, { value: initValue(REGIONS, init?.region) }),
        season: Inputs.select(SEASONS, { value: initValue(SEASONS, init?.season) }),
        forecast: Inputs.select(FORECASTS, { value: initValue(FORECASTS, init?.forecast) }),
        lead: Inputs.select(LEADS, { value: initValue(LEADS, init?.lead) }),
        observations: Inputs.select(OBSERVATIONS, { value: initValue(OBSERVATIONS, init?.observations) }),
        color: Inputs.select(COLOR, { value: initValue(COLOR, init?.color) }),
        stroke: Inputs.select(STROKE, { value: initValue(STROKE, init?.stroke) }),
        opacity: Inputs.select(OPACITY, { value: initValue(OPACITY, init?.opacity) }),
        remove: Inputs.button("×", { reduce: removeSelf }),
    }

    // Hide null lead time option used for reanalysis
    const leadSelect = inputs.lead.querySelector("select");
    for (const option of leadSelect) {
      if (option.textContent === "") {
        option.hidden = true;
      }
    }

    const form = Inputs.form(inputs, { template: (inputs) => {
        return html`<tr class="curve-control">
          <td>${inputs.forecast}</td>
          <td>${inputs.lead}</td>
          <td>${inputs.observations}</td>
          <td>${inputs.region}</td>
          <td>${inputs.season}</td>
          <td class="curve-style-cell"><div class="curve-style">${inputs.color}·${inputs.stroke}·${inputs.opacity}</div></td>
          <td class="curve-remove-cell">${inputs.remove}</td>
        </tr>`
    }});

    // Restrict available benchmarks
    const restrictAvailable = () => {
      const current = form.value;
      for (const [key, map] of DATA_DIMS) {
        if (key === "lead") continue;  // restricted separately based on forecast
        for (const option of inputs[key].querySelectorAll("option")) {
          const value = map.get(option.textContent);
          option.disabled = !available.has(benchId({ ...current, [key]: value }));
        }
      }
    }

    // Restrict lead times based on selected forecast
    const restrictLeads = () => {
      const forecast = form.value.forecast;
      
      const reset = () => {
        if (leadSelect.selectedOptions[0]?.disabled) {
          const firstAllowed = [...leadSelect.options].find((o) => !o.disabled);
          if (firstAllowed) inputs.lead.value = LEADS.get(firstAllowed.textContent);
        }
      }
      
      // Case 1: if not set explicitly, allow anything except null
      if (!RESTRICTED_LEADS.has(forecast)) {
        for (const option of leadSelect) {
          option.disabled = option.textContent === "";
        }
        inputs.lead.style.display = "";
        leadSelect.disabled = false;
        reset(); return;
      }
        
      const restricted = RESTRICTED_LEADS.get(forecast);
    
      // Case 2: if null (reanalysis), only allow null and hide selector
      if (restricted == null) {
        for (const option of leadSelect) {
          option.disabled = option.textContent !== "";
        }
        inputs.lead.style.display = "none";
        leadSelect.disabled = true;
        reset(); return;
      }

      // Case 3: allow restricted subset; display but disable other options.
      for (const option of leadSelect) {
        option.disabled = !restricted.includes(option.textContent);
      }
      inputs.lead.style.display = "";
      leadSelect.disabled = false;
      reset();
    };

    const updateAvailable = () => {
      restrictAvailable();
      restrictLeads();
    }

    form.addEventListener("input", updateAvailable);
    updateAvailable();

    return form;
};

```
<!-- Curve addition and removal -->
```js
const curveRows = html`<tbody>`;
const curveControls = html`<table class="curve-table">
  <thead>
    <tr>
      <th>Forecast</th>
      <th>Lead</th>
      <th>Observations</th>
      <th>Region</th>
      <th>Season</th>
      <th class="curve-style-cell">Format</th>
      <th class="curve-remove-cell"></th>
    </tr>
  </thead>
  ${curveRows}
</table>`;
Object.defineProperty(curveControls, "value", {
  get: () => Array.from(curveRows.children, (el) => el.value),
});

const addCurveControls = (init) => {
  curveRows.append(curveControlFactory(init));
  curveControls.dispatchEvent(new Event("input", { bubbles: true }));
};

const validCurveParams = curveParams.filter((c) => available.has(benchId(c)));
validCurveParams.length > 0 ? validCurveParams.map(addCurveControls) : addCurveControls()

const curves = Generators.input(curveControls);
const addCurve = Inputs.button("+ Add benchmark", { reduce: addCurveControls });
addCurve.classList.add("add-curve");

```

<!-- IAGOS PCR rate selection -->
```js
const rateId = (r) => [r.region, r.season].join("-");
const unique = [...new Set(curves.map(rateId))];
const pcrRate = (
  unique.length != 1 ? 
  null : 
  allPcrRates.filter((d) => rateId(d) === unique[0])
);

```

<!-- Plot simplification -->
```js
const initToggle = (key) => urlParams.has(key) ? urlParams.get(key) == "false" : false;

const hideCiInput = Inputs.toggle({
  label: "Hide confidence intervals",
  value: initToggle("ci")
});
hideCiInput.classList.add("hide-toggle")
const hideCi = Generators.input(hideCiInput);

const hideRandomInput = Inputs.toggle({
  label: "Hide random forecast reference line",
  value: initToggle("random")
});
hideRandomInput.classList.add("hide-toggle")
const hideRandom = Generators.input(hideRandomInput);

const hidePcrRateInput = Inputs.toggle({
  label: "Hide IAGOS PCR rate",
  value: initToggle("pcr")
});
hidePcrRateInput.classList.add("hide-toggle")
const hidePcrRate = Generators.input(hidePcrRateInput);

```

```js
hidePcrRateInput.querySelector("input").disabled = pcrRate == null;

```

<!-- Legend entries and subtitle -->
```js
const varying = DATA_DIMS.filter(
  ([k, v]) => new Set(curves.map((c) => c[k])).size > 1
);
const fixed = DATA_DIMS.filter((d) => !varying.includes(d));

const keyOf = (map, value) =>
  [...map].find(([k, v]) => v === value)[0];

const labelOf = (curve, dims) => {
    const special = dims.filter(([k, v]) => k === "forecast" || k === "lead");
    const prefix = special.length == 2 ? special : [];
    const suffix = dims.filter((d) => !prefix.includes(d));
    return [
      prefix
        .filter(([k, v]) => curve[k] != null)
        .map(([k, v]) => keyOf(v, curve[k]))
        .join(" "),
      suffix
        .filter(([k, v]) => curve[k] != null)
        .map(([k, v]) => keyOf(v, curve[k]))
        .join(" · ")
    ].filter((s) => s).join(" · ");
}

const legendEntries = (
  varying.length == 0 ? [] : curves.map((curve) => ({
    ...curve,
    label: labelOf(curve, varying)
  })
));

const subtitle = fixed.length == 0 || curves.length == 0 ? "" : labelOf(curves[0], fixed);

```

<!-- Figure -->
```js
const W = Math.min(width - 32, 760);  // subtracting padding of 2rem = 32px
const H = Math.max(250, Math.round(W * (470 / 760)));
const screenAngleDeg = (Math.atan2(H / 100, W / 28) * 180) / Math.PI;

const curveData = (curve) => {
  return allData.filter((d) =>
    d.region === curve.region &&
    d.season === curve.season &&
    d.forecast === curve.forecast &&
    d.min_lead === curve.lead
  );
}

const xmax = Math.max(
  20,
  1 + (d3.max(curves.flatMap(curveData), (d) => d.penalty * 100) ?? 0),
);

const curveMarks = (curve) => {
  const data = curveData(curve);
  return [
    Plot.line(data, {
      x: (d) => d.penalty * 100,
      y: (d) => d[`${curve.observations}_hit_rate`] * 100,
      stroke: curve.color,
      strokeOpacity: curve.opacity,
      strokeWidth: 2,
      strokeDasharray: curve.stroke,
      strokeLinecap: "round",
    }),
    Plot.dot(data, {
      x: (d) => d.penalty * 100,
      y: (d) => d[`${curve.observations}_hit_rate`] * 100,
      r: 4,
      fill: curve.color,
      fillOpacity: curve.opacity,
    }),
    Plot.dot(data.filter((d) => d.buffer === 0 || d.min_rhi === 1.0), {
      x: (d) => d.penalty * 100,
      y: (d) => d[`${curve.observations}_hit_rate`] * 100,
      r: 2,
      fill: "#ffffff",
      fillOpacity: 1.0,
    }),
  ];
};

const tipMarks = (curve) => {
    const data = curveData(curve);
    return [
      Plot.tip(data, Plot.pointer({
        x: (d) => d.penalty * 100,
        y: (d) => d[`${curve.observations}_hit_rate`] * 100,
        fontSize: 13,
        title: (d) => {
          const forecast = keyOf(FORECASTS, d.forecast);
          if (d.buffer !== null) {
              return `${forecast} (deterministic)\n${
                d.buffer == 0 ? `As published` : `${d.buffer} grid cell buffer`
              }`;
          }
          if (d.min_rhi !== null) {
              return `${forecast} (deterministic)\n${
                d.min_rhi == 1.0 ? `As published` : `RHi > ${(100.0 * d.min_rhi).toFixed(0)}%`
              }`;
          }
          if (d.min_ppcr !== null) {
              return `${forecast} (probabilistic)\nProbability > ${(100.0 * d.min_ppcr).toFixed(1)}%`;
          }
        },
      }))
    ];
};

const ciMarks = (curve) => {
  if (hideCi) return [];
  const data  = curveData(curve);
  return [
    Plot.ruleY(data, {
      y: (d) => d[`${curve.observations}_hit_rate`] * 100,
      x1: (d) => d.penalty_lower * 100,
      x2: (d) => d.penalty_upper * 100,
      stroke: curve.color,
      strokeWidth: 1,
      strokeLinecap: "round",
      strokeOpacity: curve.opacity,
    }),
    Plot.ruleX(data, {
      x: (d) => d.penalty * 100,
      y1: (d) => d[`${curve.observations}_hit_rate_lower`] * 100,
      y2: (d) => d[`${curve.observations}_hit_rate_upper`] * 100,
      stroke: curve.color,
      strokeWidth: 1,
      strokeLinecap: "round",
      strokeOpacity: curve.opacity,
    })
  ];
}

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

const randomMarks = () => {
  if (hideRandom) return [];
  return [
    Plot.line(
      [
        [0, 0],
        [xmax, xmax],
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
  ];
}

const rateMarks = () => {
  if (hidePcrRate || pcrRate == null) return [];
  const marks = [
    Plot.ruleX(pcrRate, {
      x: (d) => d.pcr_rate * 100,
      y1: 0,
      y2: 100,
      stroke: "#939598",
      strokeDasharray: "4 3",
      strokeWidth: 1,
    }),
    Plot.text(pcrRate, {
      x: (d) => (hideCi ? d.pcr_rate : d.pcr_rate_upper) * 100 + 0.3,
      y: 3.5,
      text: (d) => ["IAGOS PCR rate"],
      fill: "#939598",
      fontSize: 13,
      textAnchor: "start",
    }),
  ];
  
  if (hideCi) return marks;
  
  return [
    Plot.rect(pcrRate, {
      x1: (d) => d.pcr_rate_lower * 100,
      x2: (d) => d.pcr_rate_upper * 100,
      y1: 0,
      y2: 100,
      fill: "#939598",
      opacity: 0.2,
    }),
    ...marks
  ];
}


const marks = [
  ...randomMarks(),
  ...rateMarks(),
  ...curves.map(ciMarks),
  ...curves.map(curveMarks),
  ...curves.flatMap(tipMarks),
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
    domain: [0, xmax],
    line: true,
    labelOffset: 42,
  },
  y: { label: "Hit rate (%)", domain: [0, 100], line: true, labelOffset: 5 },
  subtitle: subtitle,
  marks,
});
```

<!-- Share -->
```js
const encode = (curve) => [
  curve.region,
  curve.season,
  curve.forecast,
  curve.lead ?? "",
  curve.observations,
  curve.color,
  curve.stroke,
  curve.opacity,
].join(",")

const currentScenario = [
  ...curves.map((curve) => ["curve", encode(curve)]),
  ["ci", !hideCi],
  ["random", !hideRandom],
  ["pcr", !hidePcrRate]
];

```

<!-- Sharing -->
```js
const showCopied = () => {
  const button = document.getElementById("sharecontainer").querySelector('button');

  // hack to steal the "Copied" text and animation from the <pre> code blocks
  button.classList.add("observablehq-pre-copied");
  button.addEventListener("animationend", () => button.classList.remove("observablehq-pre-copied"), { once: true });
}

const shareScenario = async () => {
  const baseUrl = location.origin + location.pathname;
  const params = new URLSearchParams(currentScenario);
  const paramString = params.toString();
  const shareUrl = `${baseUrl}?${paramString}`

  try {
    await navigator.share({
      title: "ContrailBench v2",
      url: shareUrl
    })
  } catch (e) {
    try {
      await navigator.clipboard.writeText(shareUrl);
      showCopied()
      // alert("Copied scenario URL to clipboard")
    } catch (error) {
      console.error(error)
    }
  }
}

const shareButtonText =html`Share
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
      <path d="M 21 5 A 3 3 0 1 1 15 5 A 3 3 0 1 1 21 5 M 9 12 A 3 3 0 1 1 3 12 A 3 3 0 1 1 9 12 M 21 19 A 3 3 0 1 1 15 19 A 3 3 0 1 1 21 19 M 8.5 10.5 L 15.5 6.5 M 8.5 13.5 L 15.5 17.5" stroke-width="2"/>
    </svg>`
const shareButton = Inputs.button(shareButtonText, {value: null, reduce: shareScenario});
```

<!-- Quick links -->
```js
const preset = (d) => ({
  region: "global",
  season: "annual",
  forecast: "contrails-org",
  lead: 0,
  observations: "iagos",
  color: "#161a26",
  stroke: "none",
  opacity: 1,
  ...d
});

const quickLink = (label, curves) => {
  const params = new URLSearchParams([
    ...curves.map((curve) => ["curve", encode(curve)]),
    ["ci", true], ["random", true], ["pcr", true],
  ]);
  return html`<a href=${`${location.pathname}?${params}`}>${label}</a>`;
}

const quickLinks = html`${quickLink("Observations", [
  preset({observations: "iagos", color: COLOR.get("Black")}),
  preset({observations: "gruan", color: COLOR.get("Blue")}),
  preset({observations: "contrailwatch", color: COLOR.get("Orange")}),
  preset({observations: "imperial_medium", color: COLOR.get("Navy")}),
])}<br>
${quickLink("Forecasts", [
  preset({forecast: "contrails-org", stroke: STROKE.get("Solid")}),
  preset({forecast: "google", stroke: STROKE.get("Dashed")}),
  preset({forecast: "ukmo", stroke: STROKE.get("Dotted")}),
  preset({forecast: "gfs", stroke: STROKE.get("Solid"), opacity: 0.4}),
])}<br>
${quickLink("Lead times", [
  preset({lead: 0, opacity: 1}),
  preset({lead: 12, opacity: 0.8}),
  preset({lead: 24, opacity: 0.6}),
  preset({lead: 36, opacity: 0.4}),
  preset({forecast: "era5", lead: null, color: COLOR.get("Blue")}),
])}`;

```


<!-- Export figure image and data -->
```js
import { savePNG } from "./savepng.js";

const csvUrl = await FileAttachment("benchmarks.csv").url();
const logoUrl = await FileAttachment("../@static/logo-black.svg").url(); // PNG download always uses light-mode logo

const pngLink = html`<a href="#">↓ Download PNG</a>`;
const csvLink = html`<a href="${csvUrl}" download="contrailbench-v2.csv"
  >↓ Download data (CSV)</a
>`;

pngLink.addEventListener("click", async (e) => {
  e.preventDefault();
  savePNG(chart, subtitle, logoUrl, W, H);
});
```

# ContrailBench

### `v2`

<div id="sharecontainer" class="share">${shareButton}</div>

<div class="card">
<h2>Examples</h2>
Select a predefined combination of benchmarks</br>

${quickLinks}
</div>

<div class="card">
  <h2>Inputs</h2>
  Select a custom combination of benchmarks

  ${curveControls}
  ${addCurve}
</div>

<div class="card">
  <h2>Options</h2>

  ${hideCiInput}
  ${hideRandomInput}
  ${hidePcrRateInput}
</div>

<div class="card">
  ${chart}
  
  <div class="bench-downloads">
    <div>${pngLink}</div>
    <div>${csvLink}</div>
  </div>
</div>

