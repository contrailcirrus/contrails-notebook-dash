---
title: ContrailBench v1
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

  /* Adjust grid of input buttons */
  .grid {
    grid-auto-rows: unset;
    gap: 0;
  }
  @container (min-width: 640px) {
    .grid {
      gap: 1rem;
    }
    .grid-cols-2 {
      grid-template-columns: 1fr 2fr;
    }
  }

  /* On mobile, remove the 2rem margin. This will look bad on dash.contrails.org, but
     good everywhere else */
  @media (max-width: 640px) {
    #observablehq-center {
      margin: 0;
    }
  }

  /* Customize input checkboxs and radios to look like buttons */
  input[type=checkbox], input[type=radio] {
    display: none;
  }
  label {
    margin: 0 5px 5px 0 !important;
  }
  .btn-toggle {
    padding: 5px 13px;
    border-radius: 99px;
    border: 1.5px solid var(--theme-foreground-fainter);
    background: transparent;
    color: var(--theme-foreground-muted);
    font-size: 13px;
    cursor: pointer;
    transition: background 0.12s, color 0.12s, border-color 0.12s;
    white-space: nowrap;
  }
  .btn-toggle:hover:not(.disabled):not(.active) {
    border-color: var(--theme-foreground-faint);
    color: var(--theme-foreground);
  }
  .btn-toggle.active {
    background: var(--theme-foreground);
    border-color: var(--theme-foreground);
    color: var(--theme-background);
  }
  .btn-toggle.disabled {
    opacity: 0.3;
    cursor: not-allowed;
  }

  /* Add color to source buttons */
  .btn-toggle.source-iagos.active {
    background: #161a26;
    border-color: #161a26;
    color: #fff;
  }
  .btn-toggle.source-iagos:hover:not(.disabled):not(.active) {
    border-color: #161a26;
    color: #161a26;
  }
  .btn-toggle.source-gruan.active {
    background: #1093ff;
    border-color: #1093ff;
    color: #fff;
  }
  .btn-toggle.source-gruan:hover:not(.disabled):not(.active) {
    border-color: #1093ff;
    color: #1093ff;
  }
  .btn-toggle.source-cw.active {
    background: #f26400;
    border-color: #f26400;
    color: #fff;
  }
  .btn-toggle.source-cw:hover:not(.disabled):not(.active)    {
    border-color: #f26400;
    color: #f26400;
  }

  /* Allow CI button to have help next to it */
  .btn-toggle.ci {
    display: inline-flex;
  }
  .ci-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-left: 0.5rem;
    width: 18px;
    height: 18px;
    border-radius: 50%;
    background: var(--theme-foreground-fainter);
    color: var(--theme-foreground);
    font-size: 12px;
    font-weight: 500;
    cursor: help;
  }


  /* Data-tips on buttons for help */
  [data-tip] {
    position: relative;
    cursor: pointer;
  }

  [data-tip]:hover::after {
    content: attr(data-tip);
    position: absolute;
    top: 35px;
    left: 10px;
    width: 200px;
    background: var(--theme-foreground);
    color: var(--theme-background);
    padding: 4px 8px;
    border-radius: 4px;
    white-space: normal;
    font-size: 12px;
    line-height: 1.4;
    pointer-events: none;
    z-index: 100;
  }

  /* Download links below plot */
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
```

# ContrailBench

### `v2`

<!-- Figure -->
```js
const W = Math.min(width - 32, 760);  // subtracting padding of 2rem = 32px
const H = Math.max(250, Math.round(W * (470 / 760)));
const screenAngleDeg = (Math.atan2(H / 100, W / 28) * 180) / Math.PI;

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

