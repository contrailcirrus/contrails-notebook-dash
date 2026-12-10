---
title: Heathrow Flights
style: dashboard.css
footer: false
---

<!--
  A custom HTML page served by Framework. Everything below is plain HTML: no
  js code cells, no Observable runtime features. The style front matter swaps
  the site stylesheet for ./dashboard.css. Framework copies the stylesheet and
  ./flights.js into the build because this page references them.
  Keep dollar-brace expressions out of this file: Framework would evaluate them.
  Put all logic in flights.js instead.
-->

<script src="https://cdn.jsdelivr.net/npm/deck.gl@9.3.3/dist.min.js"></script>
<script type="module" src="./flights.js"></script>

<h1>Flights around Heathrow</h1>
<p class="small">Flight paths of 22 aircraft near London Heathrow, coloured by altitude. A standalone deck.gl demo.</p>

<div class="grid grid-4">
  <div class="card kpi"><div class="label">Flights shown</div><div class="value" id="kpi-flights">–</div></div>
  <div class="card kpi"><div class="label">Track segments</div><div class="value" id="kpi-segments">–</div></div>
  <div class="card kpi"><div class="label">Median cruise altitude</div><div class="value"><span id="kpi-cruise">–</span> <span class="unit">km</span></div></div>
  <div class="card kpi"><div class="label">Track above 8 km</div><div class="value"><span id="kpi-high">–</span><span class="unit">%</span></div></div>
</div>

<div class="controls">
  <label>Origin country <select id="country"><option value="">All</option></select></label>
  <label>Minimum altitude <input type="range" id="min-alt" min="0" max="12000" step="500" value="0"> <output id="min-alt-out">0 m</output></label>
  <button type="button" id="reset">Reset</button>
</div>

<div class="grid grid-map">
  <div>
    <div class="card map-card">
      <div id="map">
        <div class="status" id="status">Loading flights…</div>
        <div class="attribution">© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors © <a href="https://carto.com/attributions">CARTO</a></div>
      </div>
    </div>
    <div class="legend"><span>0 km</span><div class="ramp" id="ramp"></div><span>12 km</span></div>
  </div>
  <div class="card">
    <h2>Flights</h2>
    <div class="small">Click to highlight; click again to clear.</div>
    <ul class="flights" id="flights"></ul>
  </div>
</div>

<div class="small">Data: <a id="data-link" href="https://github.com/visgl/deck.gl-data">heathrow-flights.json</a> from the <a href="https://github.com/visgl/deck.gl-data">deck.gl example data</a>. Basemap © OpenStreetMap contributors, © CARTO.</div>

<details>
  <summary>About this page</summary>
  <p>This page is plain HTML, CSS and JavaScript served by Observable Framework. It loads deck.gl from a CDN and does not use Framework's reactive runtime, but borrows the fonts and colours from the dashboard stylesheet. Each row of the data is one short segment of a flight track, with start and end positions as longitude, latitude and altitude in metres.</p>
</details>

<div class="footer"><a href="https://contrails.org">Contrails.org</a></div>
