// Main Client Application Logic for Termux GPS Running Spoof

let map = null;
let routePolyline = null;
let runnerMarker = null;
let accuracyCircle = null;
let eventSource = null;
let currentTargetPace = "05:30";
let currentState = "STOPPED";

// Initialize on page load
document.addEventListener("DOMContentLoaded", () => {
  initMap();
  loadRouteData();
  connectSSE();
});

// 1. Initialize Leaflet Map
function initMap() {
  // Default centered at Hanoi / Hoan Kiem Lake
  map = L.map("map", {
    zoomControl: false,
    attributionControl: false
  }).setView([21.0285, 105.8542], 15);

  // CartoDB Dark Matter / OSM Tiles
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
  }).addTo(map);

  L.control.zoom({ position: "bottomright" }).addTo(map);
}

// 2. Load Route Data & Render Polyline
async function loadRouteData() {
  try {
    const res = await fetch("/api/route");
    const data = await res.json();

    if (data.points && data.points.length > 0) {
      const latlngs = data.points.map(p => [p[0], p[1]]);

      if (routePolyline) {
        map.removeLayer(routePolyline);
      }

      // Neon glowing route line
      routePolyline = L.polyline(latlngs, {
        color: "#00f2fe",
        weight: 5,
        opacity: 0.9,
        lineCap: "round",
        lineJoin: "round"
      }).addTo(map);

      map.fitBounds(routePolyline.getBounds(), { padding: [30, 30] });

      document.getElementById("total-dist-km").textContent = data.total_distance_km.toFixed(2);
      document.getElementById("current-gpx-name").textContent = data.name || "Custom Route";

      // Put initial runner marker at start point
      const startPt = latlngs[0];
      updateRunnerPosition(startPt[0], startPt[1], 0, 3.0);
    }
  } catch (err) {
    console.error("Failed to load route:", err);
  }
}

// 3. Connect to Server-Sent Events (SSE)
function connectSSE() {
  if (eventSource) {
    eventSource.close();
  }

  eventSource = new EventSource("/api/stream");

  eventSource.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      handleLocationUpdate(data);
    } catch (e) {
      console.error("SSE parse error:", e);
    }
  };

  eventSource.onerror = () => {
    console.warn("SSE connection lost. Reconnecting in 3s...");
    eventSource.close();
    setTimeout(connectSSE, 3000);
  };
}

// 4. Update UI with Incoming Location Data
function handleLocationUpdate(loc) {
  if (!loc) return;

  currentState = loc.state || "STOPPED";
  updateStatusPill(currentState);

  // Update runner map marker
  if (loc.lat && loc.lon) {
    updateRunnerPosition(loc.lat, loc.lon, loc.bearing || 0, loc.accuracy || 3.0);
  }

  // Running Metrics
  if (loc.current_pace) {
    document.getElementById("current-pace").textContent = loc.current_pace;
  }
  if (loc.target_pace) {
    currentTargetPace = loc.target_pace;
    document.getElementById("display-target-pace").textContent = loc.target_pace;
    document.getElementById("input-target-pace").value = loc.target_pace;
  }
  if (loc.avg_pace) {
    document.getElementById("avg-pace").textContent = loc.avg_pace;
  }

  // Distance & Progress
  if (loc.distance_km !== undefined) {
    document.getElementById("distance-km").textContent = Number(loc.distance_km).toFixed(2);
  }
  if (loc.progress_percent !== undefined) {
    const pct = loc.progress_percent.toFixed(1);
    document.getElementById("progress-percent").textContent = `${pct}%`;
    document.getElementById("progress-bar-fill").style.width = `${pct}%`;
  }

  // Speed & Cadence
  if (loc.speed_kmh !== undefined) {
    document.getElementById("speed-kmh").textContent = loc.speed_kmh.toFixed(1);
  }
  if (loc.cadence !== undefined) {
    document.getElementById("cadence").textContent = loc.cadence;
  }

  // Accuracy & Bearing
  if (loc.accuracy !== undefined) {
    document.getElementById("accuracy-radius").textContent = `±${loc.accuracy.toFixed(1)}`;
  }
  if (loc.bearing !== undefined) {
    document.getElementById("heading-bearing").textContent = `${Math.round(loc.bearing)}°`;
  }

  // Time & Lap
  if (loc.elapsed_formatted) {
    document.getElementById("elapsed-time").textContent = loc.elapsed_formatted;
  }
  if (loc.eta_formatted) {
    document.getElementById("eta-time").textContent = loc.eta_formatted;
  }
  if (loc.lap !== undefined) {
    document.getElementById("lap-count").textContent = loc.lap;
  }
}

// 5. Update Runner Marker on Map
function updateRunnerPosition(lat, lon, bearing, accuracy) {
  const customIcon = L.divIcon({
    className: "custom-runner-icon",
    html: `<div class="runner-marker" style="transform: rotate(${bearing}deg);"><span style="font-size:12px;">▲</span></div>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });

  if (!runnerMarker) {
    runnerMarker = L.marker([lat, lon], { icon: customIcon }).addTo(map);
  } else {
    runnerMarker.setLatLng([lat, lon]);
    runnerMarker.setIcon(customIcon);
  }

  // Jitter / Accuracy Circle (radar pulse)
  if (!accuracyCircle) {
    accuracyCircle = L.circle([lat, lon], {
      radius: accuracy,
      color: "#00f5a0",
      weight: 1,
      fillColor: "#00f5a0",
      fillOpacity: 0.15
    }).addTo(map);
  } else {
    accuracyCircle.setLatLng([lat, lon]);
    accuracyCircle.setRadius(accuracy);
  }

  // Keep map auto-following if running
  if (currentState === "RUNNING") {
    map.panTo([lat, lon], { animate: true, duration: 0.5 });
  }
}

// 6. Status Pill & Button States
function updateStatusPill(state) {
  const pill = document.getElementById("status-pill");
  const txt = document.getElementById("status-text");
  const btnStart = document.getElementById("btn-start");
  const btnPause = document.getElementById("btn-pause");
  const btnStop = document.getElementById("btn-stop");

  pill.className = "status-pill";

  if (state === "RUNNING") {
    pill.classList.add("status-running");
    txt.textContent = "RUNNING";
    btnStart.disabled = true;
    btnPause.disabled = false;
    btnStop.disabled = false;
  } else if (state === "PAUSED") {
    pill.classList.add("status-paused");
    txt.textContent = "PAUSED";
    btnStart.disabled = false;
    btnStart.innerHTML = `<span class="btn-icon">▶</span> RESUME`;
    btnPause.disabled = true;
    btnStop.disabled = false;
  } else {
    pill.classList.add("status-stopped");
    txt.textContent = "STOPPED";
    btnStart.disabled = false;
    btnStart.innerHTML = `<span class="btn-icon">▶</span> START RUN`;
    btnPause.disabled = true;
    btnStop.disabled = true;
  }
}

// 7. Simulation Control Handlers
async function startSimulation() {
  await fetch("/api/start", { method: "POST" });
}

async function pauseSimulation() {
  await fetch("/api/pause", { method: "POST" });
}

async function stopSimulation() {
  await fetch("/api/stop", { method: "POST" });
}

// 8. Pace Adjustment
function adjustPaceDelta(deltaSeconds) {
  const parts = currentTargetPace.split(":");
  let totalSec = parseInt(parts[0], 10) * 60 + parseInt(parts[1], 10);
  totalSec = Math.max(120, Math.min(900, totalSec + deltaSeconds)); // 2:00 to 15:00 min/km

  const m = Math.floor(totalSec / 60);
  const s = totalSec % 60;
  const newPace = `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;

  document.getElementById("input-target-pace").value = newPace;
  sendPaceUpdate(newPace);
}

function applyCustomPace() {
  const paceVal = document.getElementById("input-target-pace").value.trim();
  sendPaceUpdate(paceVal);
}

async function sendPaceUpdate(pace) {
  try {
    const res = await fetch("/api/pace", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pace: pace })
    });
    const data = await res.json();
    if (data.success) {
      currentTargetPace = data.target_pace;
      document.getElementById("display-target-pace").textContent = currentTargetPace;
    }
  } catch (err) {
    console.error("Error setting pace:", err);
  }
}

// 9. Jitter Slider Tuning
let jitterTimeout = null;
function onJitterSliderChange() {
  const radius = parseFloat(document.getElementById("range-jitter-radius").value);
  const variance = parseFloat(document.getElementById("range-pace-variance").value);
  const timeDrift = parseFloat(document.getElementById("range-time-drift").value);

  document.getElementById("val-jitter-radius").textContent = `${radius.toFixed(1)} m`;
  document.getElementById("val-pace-variance").textContent = `${variance.toFixed(1)} %`;
  document.getElementById("val-time-drift").textContent = `${timeDrift.toFixed(2)} s`;

  // Debounced API call
  clearTimeout(jitterTimeout);
  jitterTimeout = setTimeout(async () => {
    await fetch("/api/jitter", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        gps_jitter_radius_meters: radius,
        pace_variance_percent: variance,
        time_jitter_seconds: timeDrift
      })
    });
  }, 250);
}

// 10. GPX Upload Handler
async function handleGPXUpload(event) {
  const file = event.target.files[0];
  if (!file) return;

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/api/upload_gpx", {
      method: "POST",
      body: formData
    });
    const data = await res.json();
    if (data.success) {
      alert(`Đã nạp file GPX thành công: ${data.name} (${data.distance_km} km)`);
      loadRouteData();
    } else {
      alert(`Lỗi nạp GPX: ${data.error}`);
    }
  } catch (e) {
    alert("Lỗi upload: " + e.message);
  }
}

// 11. Offline Realistic GPX Export
async function exportRealisticGPX() {
  const laps = parseInt(document.getElementById("export-laps").value, 10);
  try {
    const res = await fetch("/api/export_gpx", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        laps: laps,
        pace: currentTargetPace
      })
    });

    if (res.ok) {
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `realistic_run_${currentTargetPace.replace(':', '_')}.gpx`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } else {
      alert("Lỗi khi xuất file GPX");
    }
  } catch (e) {
    alert("Lỗi xuất GPX: " + e.message);
  }
}

// 12. Accordion Toggle
function toggleTuningPanel() {
  const body = document.getElementById("tuning-body");
  const arrow = document.getElementById("tuning-arrow");
  if (body.style.display === "none") {
    body.style.display = "flex";
    arrow.style.transform = "rotate(0deg)";
  } else {
    body.style.display = "none";
    arrow.style.transform = "rotate(-90deg)";
  }
}
