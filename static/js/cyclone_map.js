/* ChakraView — Interactive Leaflet Satellite + Cyclone Track Map */
(function (window) {
  "use strict";

  function unwrapLonNear(lon, refLon) {
    let out = lon;
    while (out - refLon > 180) out -= 360;
    while (out - refLon < -180) out += 360;
    return out;
  }

  function splitTrackSegments(points) {
    const segments = [];
    let current = [];
    let prevLon = null;

    points.forEach((p) => {
      if (p.lat == null || p.lon == null) return;
      if (prevLon !== null && Math.abs(p.lon - prevLon) > 180) {
        if (current.length) segments.push(current);
        current = [];
      }
      current.push([p.lat, p.lon]);
      prevLon = p.lon;
    });
    if (current.length) segments.push(current);
    return segments;
  }

  function unwrapPolyline(points) {
    const coords = [];
    let prevLon = null;
    points.forEach((p) => {
      if (p.lat == null || p.lon == null) return;
      const lon = prevLon === null ? p.lon : unwrapLonNear(p.lon, prevLon);
      coords.push([p.lat, lon]);
      prevLon = lon;
    });
    return coords;
  }

  function unwrapConeGeoJSON(cone) {
    if (!cone || !cone.geometry || cone.geometry.type !== "Polygon") return null;
    const rings = cone.geometry.coordinates || [];
    const fixedRings = rings.map((ring) => {
      let prevLon = null;
      return ring.map(([lon, lat]) => {
        const uLon = prevLon === null ? lon : unwrapLonNear(lon, prevLon);
        prevLon = uLon;
        return [uLon, lat];
      });
    });

    // Reject degenerate polygons spanning more than 90 degrees longitude
    if (fixedRings[0] && fixedRings[0].length > 2) {
      const lons = fixedRings[0].map((pt) => pt[0]);
      if (Math.max(...lons) - Math.min(...lons) > 90) {
        return null;
      }
    }

    return {
      type: "Feature",
      properties: cone.properties || {},
      geometry: { type: "Polygon", coordinates: fixedRings },
    };
  }

  function createBaseMap(elementId, options) {
    const el = document.getElementById(elementId);
    if (!el || typeof L === "undefined") return null;

    const opts = Object.assign(
      { center: [14.5, 82.0], zoom: 4, minZoom: 2, maxZoom: 10 },
      options || {}
    );

    const map = L.map(elementId, {
      center: opts.center,
      zoom: opts.zoom,
      minZoom: opts.minZoom,
      maxZoom: opts.maxZoom,
      worldCopyJump: true,
    });

    // Keyless Esri World Dark Gray Canvas (zero API keys, zero watermarks)
    const darkBase = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
      {
        attribution: "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ",
        maxZoom: 16,
      }
    ).addTo(map);

    const darkLabels = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
      {
        attribution: "",
        maxZoom: 16,
        opacity: 0.72,
        pane: "overlayPane",
      }
    ).addTo(map);

    map._cvDarkBase = darkBase;
    map._cvDarkLabels = darkLabels;
    map._cvSatelliteLayers = {};
    map._cvActiveSat = null;
    map._cvActiveOverlay = null;
    map._cvStormGroup = L.layerGroup().addTo(map);
    return map;
  }

  function registerSatelliteToolbar(map, layers, toolbarId) {
    if (!map || !Array.isArray(layers) || !layers.length) return;
    const toolbar = document.getElementById(toolbarId);
    if (!toolbar) return;

    const baseBtn = document.createElement("button");
    baseBtn.type = "button";
    baseBtn.className = "layer-chip active";
    baseBtn.textContent = "Dark Base";
    baseBtn.addEventListener("click", () => {
      if (map._cvActiveSat) {
        map.removeLayer(map._cvActiveSat);
        map._cvActiveSat = null;
      }
      if (map._cvActiveOverlay) {
        map.removeLayer(map._cvActiveOverlay);
        map._cvActiveOverlay = null;
      }
      if (map._cvDarkLabels && !map.hasLayer(map._cvDarkLabels)) {
        map._cvDarkLabels.addTo(map);
      }
      toolbar.querySelectorAll(".layer-chip").forEach((b) => b.classList.remove("active"));
      baseBtn.classList.add("active");
    });
    toolbar.appendChild(baseBtn);

    layers.forEach((layer) => {
      const tileOpts = {
        minZoom: layer.min_zoom || 1,
        maxNativeZoom: layer.max_zoom || 6,
        maxZoom: 10,
        opacity: layer.is_overlay ? layer.opacity || 0.78 : 0.92,
        attribution: layer.attribution || "NASA EOSDIS GIBS",
      };
      if (layer.url && layer.url.includes("{s}")) {
        tileOpts.subdomains = "abc";
      }
      const tileLayer = L.tileLayer(layer.url, tileOpts);
      map._cvSatelliteLayers[layer.id] = tileLayer;

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "layer-chip";
      const shortName = layer.title
        .replace("Corrected Reflectance ", "")
        .replace(" (Daily)", "")
        .replace(" (L4 MUR)", "");
      btn.textContent = shortName;
      btn.title = `${layer.title} — ${layer.date || "latest"}`;

      btn.addEventListener("click", () => {
        if (layer.is_overlay) {
          if (map._cvActiveOverlay === tileLayer) {
            map.removeLayer(tileLayer);
            map._cvActiveOverlay = null;
            btn.classList.remove("active");
            return;
          }
          if (map._cvActiveOverlay) {
            map.removeLayer(map._cvActiveOverlay);
            toolbar.querySelectorAll(".layer-chip[data-overlay='true']").forEach((b) =>
              b.classList.remove("active")
            );
          }
          tileLayer.addTo(map);
          map._cvActiveOverlay = tileLayer;
          btn.dataset.overlay = "true";
          btn.classList.add("active");
          baseBtn.classList.remove("active");
        } else {
          if (map._cvActiveSat) map.removeLayer(map._cvActiveSat);
          tileLayer.addTo(map);
          if (map._cvDarkBase) map._cvDarkBase.bringToBack();
          map._cvActiveSat = tileLayer;
          toolbar.querySelectorAll(".layer-chip:not([data-overlay='true'])").forEach((b) =>
            b.classList.remove("active")
          );
          btn.classList.add("active");
        }
      });
      toolbar.appendChild(btn);
    });
  }

  function renderCyclones(map, cyclones, fitBounds) {
    if (!map || !Array.isArray(cyclones)) return;
    map._cvStormGroup.clearLayers();
    const allCoords = [];

    cyclones.forEach((c) => {
      const color = c.color || "#22d3ee";

      // Observed Track Polylines (split cleanly at the antimeridian ±180°)
      if (Array.isArray(c.track) && c.track.length > 0) {
        const segments = splitTrackSegments(c.track);
        segments.forEach((seg) => {
          seg.forEach((ll) => allCoords.push(ll));
          L.polyline(seg, {
            color: color,
            weight: c.is_live ? 3.5 : 2.6,
            opacity: 0.92,
          }).addTo(map._cvStormGroup);
        });

        c.track.forEach((p, idx) => {
          if (idx % 2 === 0 || idx === c.track.length - 1) {
            L.circleMarker([p.lat, p.lon], {
              radius: idx === c.track.length - 1 ? 6 : 3.2,
              color: "#fff",
              weight: idx === c.track.length - 1 ? 1.5 : 0.7,
              fillColor: color,
              fillOpacity: 0.95,
            })
              .bindPopup(
                `<strong>${c.name}</strong> (${c.basin} ${c.season})<br>` +
                  `Wind: ${p.wind_kt ?? "N/A"} kt | Pressure: ${p.pressure_hpa ?? "N/A"} hPa<br>` +
                  `Stage: ${p.cls || c.category_code || "TC"}<br>` +
                  `<span style="color:#94a3b8">${(p.time || "").replace("T", " ").slice(0, 16)} UTC</span>`
              )
              .addTo(map._cvStormGroup);
          }
        });
      } else if (c.current_lat != null && c.current_lon != null) {
        allCoords.push([c.current_lat, c.current_lon]);
        L.circleMarker([c.current_lat, c.current_lon], {
          radius: c.is_live ? 8 : 6,
          color: "#fff",
          weight: 2,
          fillColor: color,
          fillOpacity: 0.95,
        })
          .bindPopup(
            `<strong>${c.name}</strong><br>${c.category || ""}<br>` +
              `Max Wind: ${c.max_wind_kt ?? "N/A"} kt | Pressure: ${c.min_pressure_hpa ?? "N/A"} hPa`
          )
          .addTo(map._cvStormGroup);
      }

      // Forecast Cone of Uncertainty Polygon (unwrapped safely across ±180°)
      const safeCone = unwrapConeGeoJSON(c.cone);
      if (safeCone) {
        L.geoJSON(safeCone, {
          style: {
            color: "#38bdf8",
            weight: 1.4,
            dashArray: "5 5",
            fillColor: "#22d3ee",
            fillOpacity: 0.16,
          },
        }).addTo(map._cvStormGroup);
      }

      // Forecast Track Points (unwrapped safely across ±180°)
      const fcPts = c.forecast || c.points || [];
      if (Array.isArray(fcPts) && fcPts.length > 1) {
        const fcLatLngs = unwrapPolyline(fcPts);
        L.polyline(fcLatLngs, {
          color: "#f8fafc",
          weight: 2.2,
          dashArray: "6 6",
          opacity: 0.92,
        }).addTo(map._cvStormGroup);

        fcPts.forEach((fp, i) => {
          const [lat, lon] = fcLatLngs[i];
          L.circleMarker([lat, lon], {
            radius: 4.2,
            color: "#0ea5e9",
            weight: 1.5,
            fillColor: "#f8fafc",
            fillOpacity: 1,
          })
            .bindPopup(
              `<strong>${c.name} Forecast (+${fp.lead_hours}h)</strong><br>` +
                `Wind: ${fp.wind_kt ?? "N/A"} kt | Pressure: ${fp.pressure_hpa ?? "N/A"} hPa<br>` +
                `Uncertainty: &plusmn;${fp.radius_km ?? "?"} km`
            )
            .addTo(map._cvStormGroup);
        });
      }
    });

    if (fitBounds && allCoords.length >= 2) {
      map.fitBounds(L.latLngBounds(allCoords).pad(0.22), { maxZoom: 6 });
    } else if (fitBounds && allCoords.length === 1) {
      map.setView(allCoords[0], 5);
    }
  }

  window.ChakraMap = {
    createBaseMap,
    registerSatelliteToolbar,
    renderCyclones,
  };
})(window);
