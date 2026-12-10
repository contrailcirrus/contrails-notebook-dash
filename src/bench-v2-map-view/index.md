---
title: ContrailBench v2 (map view)
---

<style>
#map { position: relative; height: 500px; border-radius: 8px; overflow: hidden; background: #eaf1f6; }
</style>

```js
// Resize observer. Required to update parent `iframe` height dynamically.
// See README for script tag required in post body.
import "../@components/observer.js";
```

```js
import "npm:deck.gl@9.3.3/dist.min.js";
const {DeckGL, MapView, GeoJsonLayer, TextLayer} = globalThis.deck;
```

```js
const land = FileAttachment("../@static/ne_110m_land.geojson").href;
const {regions} = await FileAttachment("data/regions.json").json();
```

```js
// bounds are [west, east, south, north]
const regionShapes = regions.map(({key, name, bounds: [w, e, s, n]}) => ({
  type: "Feature",
  properties: {key, name},
  geometry: {type: "Polygon", coordinates: [[[w, s], [e, s], [e, n], [w, n], [w, s]]]},
}));
```

```js
// deck.gl draws text to a canvas, so the font has to load first
await document.fonts.load("13px Aeonik");
```

```js
const deckInstance = new DeckGL({
  container: document.getElementById("map"),
  style: {position: "relative"},
  views: new MapView({repeat: true}),
  initialViewState: {longitude: -50, latitude: 40, zoom: 1.2, minZoom: 0, maxZoom: 6},
  controller: {scrollZoom: true, dragRotate: false, touchRotate: false},
  layers: [
    new GeoJsonLayer({id: "land", data: land, stroked: false, getFillColor: [214, 214, 208]}),
    new GeoJsonLayer({
      id: "regions",
      data: regionShapes,
      getFillColor: [16, 147, 255, 40],
      getLineColor: [16, 147, 255],
      getLineWidth: 1.5,
      lineWidthUnits: "pixels",
    }),
    new TextLayer({
      id: "region-names",
      data: regions,
      getText: (d) => d.name,
      getPosition: ({bounds: [w, e, s, n]}) => [(w + e) / 2, (s + n) / 2],
      getSize: 13,
      getColor: [22, 26, 38],
      fontFamily: "Aeonik",
    }),
  ],
});

invalidation.then(() => deckInstance.finalize());
```

# ContrailBench

### `v2 map view`

How much observational data is behind the ContrailBench v2 scores.

<div id="map"></div>
