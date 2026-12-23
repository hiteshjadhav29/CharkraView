/* ChakraView — Interactive Chart.js Visualizations */
(function (window) {
  "use strict";

  const PALETTE = ["#22d3ee", "#3b82f6", "#a78bfa", "#f59e0b", "#f43f5e", "#22c55e", "#38bdf8"];

  function baseOptions(extra) {
    return Object.assign(
      {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { labels: { color: "#cbd5e1", font: { size: 11 } } },
          tooltip: {
            backgroundColor: "#0c172a",
            borderColor: "rgba(34,211,238,0.35)",
            borderWidth: 1,
            titleColor: "#f8fafc",
            bodyColor: "#cbd5e1",
          },
        },
        scales: {
          x: {
            ticks: { color: "#94a3b8", font: { size: 11 } },
            grid: { color: "rgba(148,163,184,0.08)" },
          },
          y: {
            ticks: { color: "#94a3b8", font: { size: 11 } },
            grid: { color: "rgba(148,163,184,0.08)" },
          },
        },
      },
      extra || {}
    );
  }

  function renderSeasonChart(canvasId, rows) {
    const el = document.getElementById(canvasId);
    if (!el || typeof Chart === "undefined" || !Array.isArray(rows) || !rows.length) return;
    new Chart(el, {
      type: "bar",
      data: {
        labels: rows.map((r) => r.season),
        datasets: [
          {
            label: "Storm Count",
            data: rows.map((r) => r.count),
            backgroundColor: "rgba(34,211,238,0.65)",
            borderColor: "#22d3ee",
            borderWidth: 1,
            borderRadius: 6,
            yAxisID: "y",
          },
          {
            label: "Peak Wind (kt)",
            data: rows.map((r) => r.max_wind || r.peak_wind || 0),
            type: "line",
            borderColor: "#f59e0b",
            backgroundColor: "rgba(245,158,11,0.2)",
            tension: 0.35,
            yAxisID: "y1",
          },
        ],
      },
      options: baseOptions({
        scales: {
          x: { ticks: { color: "#94a3b8" }, grid: { color: "rgba(148,163,184,0.08)" } },
          y: {
            position: "left",
            ticks: { color: "#67e8f9" },
            grid: { color: "rgba(148,163,184,0.08)" },
            title: { display: true, text: "Cyclones", color: "#67e8f9" },
          },
          y1: {
            position: "right",
            ticks: { color: "#fcd34d" },
            grid: { drawOnChartArea: false },
            title: { display: true, text: "Peak Wind (kt)", color: "#fcd34d" },
          },
        },
      }),
    });
  }

  function renderBasinChart(canvasId, rows) {
    const el = document.getElementById(canvasId);
    if (!el || typeof Chart === "undefined" || !Array.isArray(rows) || !rows.length) return;
    new Chart(el, {
      type: "doughnut",
      data: {
        labels: rows.map((r) => r.basin),
        datasets: [
          {
            data: rows.map((r) => r.count),
            backgroundColor: PALETTE,
            borderColor: "#0b1628",
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: "right",
            labels: { color: "#cbd5e1", font: { size: 11 } },
          },
        },
      },
    });
  }

  function renderCategoryChart(canvasId, rows) {
    const el = document.getElementById(canvasId);
    if (!el || typeof Chart === "undefined" || !Array.isArray(rows) || !rows.length) return;
    new Chart(el, {
      type: "bar",
      data: {
        labels: rows.map((r) => r.category),
        datasets: [
          {
            label: "Cyclones",
            data: rows.map((r) => r.count),
            backgroundColor: ["#64748b", "#38bdf8", "#06b6d4", "#facc15", "#ff9f1c", "#ff5e3a", "#ff2e63"],
            borderRadius: 6,
          },
        ],
      },
      options: baseOptions({ plugins: { legend: { display: false } } }),
    });
  }

  function renderPressureWindScatter(canvasId, pairs) {
    const el = document.getElementById(canvasId);
    if (!el || typeof Chart === "undefined" || !Array.isArray(pairs) || !pairs.length) return;
    new Chart(el, {
      type: "scatter",
      data: {
        datasets: [
          {
            label: "Storm Peak (Wind vs Pressure)",
            data: pairs.map((p) => ({
              x: p.pressure_hpa,
              y: p.wind_kt,
              label: p.name,
            })),
            backgroundColor: pairs.map((p) => p.color || "#22d3ee"),
            pointRadius: 6,
          },
        ],
      },
      options: baseOptions({
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const raw = ctx.raw;
                return `${raw.label}: ${raw.y} kt @ ${raw.x} hPa`;
              },
            },
          },
        },
        scales: {
          x: {
            ticks: { color: "#94a3b8" },
            grid: { color: "rgba(148,163,184,0.08)" },
            title: { display: true, text: "Min Central Pressure (hPa)", color: "#94a3b8" },
          },
          y: {
            ticks: { color: "#94a3b8" },
            grid: { color: "rgba(148,163,184,0.08)" },
            title: { display: true, text: "Max Sustained Wind (kt)", color: "#94a3b8" },
          },
        },
      }),
    });
  }

  function renderIntensityTimeline(canvasId, trackPoints, forecastPoints) {
    const el = document.getElementById(canvasId);
    if (!el || typeof Chart === "undefined") return;
    const obsLabels = (trackPoints || []).map((p) => (p.observed_at || "").slice(5, 16).replace("T", " "));
    const fcLabels = (forecastPoints || []).slice(1).map((p) => `+${p.lead_hours}h`);
    const labels = obsLabels.concat(fcLabels);

    const obsWind = (trackPoints || []).map((p) => p.wind_kt);
    const obsPres = (trackPoints || []).map((p) => p.pressure_hpa);
    const fcWindPad = new Array(Math.max(obsWind.length - 1, 0)).fill(null);
    if (forecastPoints && forecastPoints.length > 0) {
      fcWindPad.push(forecastPoints[0].wind_kt);
      forecastPoints.slice(1).forEach((p) => fcWindPad.push(p.wind_kt));
    }

    const datasets = [
      {
        label: "Observed Wind (kt)",
        data: obsWind,
        borderColor: "#22d3ee",
        backgroundColor: "rgba(34,211,238,0.14)",
        fill: true,
        tension: 0.3,
        yAxisID: "y",
      },
      {
        label: "Pressure (hPa)",
        data: obsPres,
        borderColor: "#f43f5e",
        borderDash: [4, 4],
        tension: 0.3,
        yAxisID: "y1",
      },
    ];
    if (forecastPoints && forecastPoints.length > 1) {
      datasets.push({
        label: "Forecast Wind (kt)",
        data: fcWindPad,
        borderColor: "#f59e0b",
        borderDash: [6, 4],
        tension: 0.3,
        yAxisID: "y",
      });
    }

    new Chart(el, {
      type: "line",
      data: { labels, datasets },
      options: baseOptions({
        scales: {
          x: { ticks: { color: "#94a3b8", maxRotation: 40, font: { size: 10 } }, grid: { color: "rgba(148,163,184,0.06)" } },
          y: {
            position: "left",
            ticks: { color: "#67e8f9" },
            grid: { color: "rgba(148,163,184,0.08)" },
            title: { display: true, text: "Wind (kt)", color: "#67e8f9" },
          },
          y1: {
            position: "right",
            ticks: { color: "#fda4af" },
            grid: { drawOnChartArea: false },
            title: { display: true, text: "Pressure (hPa)", color: "#fda4af" },
          },
        },
      }),
    });
  }

  window.ChakraCharts = {
    renderSeasonChart,
    renderBasinChart,
    renderCategoryChart,
    renderPressureWindScatter,
    renderIntensityTimeline,
  };
})(window);
