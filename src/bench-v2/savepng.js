/**
 * Save benchmark dash as PNG
 */
export async function savePNG(chart, subtitle, logoUrl, width, height) {
  const svg = chart.querySelector
    ? chart.querySelector("svg") ?? chart
    : chart;
  const clone = svg.cloneNode(true);
  // Remove in-chart forecast legend — will be redrawn as canvas overlay
  for (const el of clone.querySelectorAll(".forecast-inline-legend"))
    el.remove();
  const st = document.createElement("style");
  st.textContent = `svg { font-family: system-ui, sans-serif; }`;
  clone.prepend(st);
  const svgStr = new XMLSerializer().serializeToString(clone);
  const svgBlob = new Blob([svgStr], { type: "image/svg+xml;charset=utf-8" });
  const chartUrl = URL.createObjectURL(svgBlob);

  const scale = 3;
  const chartW = parseInt(svg.getAttribute("width")) || width;
  const chartH = parseInt(svg.getAttribute("height")) || height;
  const pad = 16;
  const headerH = 72;
  const chartMarginLeft = 72; // matches Plot.plot marginLeft
  const chartMarginTop = 24; // matches Plot.plot marginTop

  const canvas = document.createElement("canvas");
  canvas.width = chartW * scale;
  canvas.height = (headerH + chartH) * scale;
  const ctx = canvas.getContext("2d");
  ctx.scale(scale, scale);

  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, chartW, headerH + chartH);
  await document.fonts.ready;

  // Title
  ctx.fillStyle = "#161a26";
  ctx.font = "700 20px Aeonik, system-ui, sans-serif";
  ctx.fillText("ContrailBench v2", pad, pad + 20);

  // Subtitle
  ctx.fillStyle = "#888888";
  ctx.font = "400 13px Aeonik, system-ui, sans-serif";
  ctx.fillText(subtitle, pad, pad + 40);

  // Logo: load /@static/logo-black.svg and draw in top-right
  const logoH = 24;
  const logoW = Math.round((logoH * 796.795) / 132.633);
  await new Promise((res) => {
    const logoImg = new Image();
    logoImg.onload = () => {
      ctx.drawImage(
        logoImg,
        chartW - logoW - pad,
        (headerH - logoH) / 2,
        logoW,
        logoH,
      );
      res();
    };
    logoImg.onerror = (e) => {
      console.warn("PNG logo failed to load", e);
      res();
    };
    logoImg.src = logoUrl;
  });

  // Chart SVG
  await new Promise((res, rej) => {
    const img = new Image();
    img.onload = () => {
      ctx.drawImage(img, 0, headerH);
      res();
    };
    img.onerror = rej;
    img.src = chartUrl;
  });
  URL.revokeObjectURL(chartUrl);

  canvas.toBlob((b) => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(b);
    a.download = `contrailbench-v2.png`;
    a.click();
  }, "image/png");
}

