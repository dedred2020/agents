"use strict";

// --- Constants -------------------------------------------------------------
const M_PER_FT = 0.3048;
const KNOTS_PER_MPS = 1.9438444924406; // 1 m/s = 1.9438... knots
const FT_PER_M = 1 / M_PER_FT;
const EARTH_R = 6371000; // metres, for haversine fallback
const SPEED_ALPHA = 0.4; // smoothing factor for ground speed (0..1, higher = snappier)
const MIN_SPEED_MPS = 0.5; // below this we treat speed as "stationary"

// --- DOM -------------------------------------------------------------------
const el = (id) => document.getElementById(id);
const speedKnotsEl = el("speedKnots");
const speedDetailEl = el("speedDetail");
const sepSecondsEl = el("sepSeconds");
const sepDetailEl = el("sepDetail");
const distInput = el("distInput");
const distMinus = el("distMinus");
const distPlus = el("distPlus");
const presetEls = Array.from(document.querySelectorAll(".preset"));
const timerCard = el("timerCard");
const timerValueEl = el("timerValue");
const timerTargetEl = el("timerTarget");
const countBtn = el("countBtn");
const resetBtn = el("resetBtn");
const tickToggle = el("tickToggle");
const gpsBtn = el("gpsBtn");
const statusEl = el("status");
const goFlash = el("goFlash");

// --- State -----------------------------------------------------------------
let watchId = null;
let smoothedMps = null; // smoothed ground speed
let lastFix = null; // { lat, lon, t } for haversine fallback
let targetFeet = 1000;

let timerRunning = false;
let timerStart = 0;
let timerTargetSec = null; // captured separation seconds when COUNT pressed
let lastWholeSec = -1;
let signalled = false;
let rafId = null;

let audioCtx = null;
let wakeLock = null;

// --- Audio / haptics -------------------------------------------------------
function ensureAudio() {
  if (!audioCtx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (AC) audioCtx = new AC();
  }
  if (audioCtx && audioCtx.state === "suspended") audioCtx.resume();
}

function beep(freq, durationMs, gain = 0.25) {
  if (!audioCtx) return;
  const osc = audioCtx.createOscillator();
  const g = audioCtx.createGain();
  osc.type = "sine";
  osc.frequency.value = freq;
  g.gain.value = gain;
  osc.connect(g).connect(audioCtx.destination);
  const now = audioCtx.currentTime;
  osc.start(now);
  // brief fade out to avoid clicks
  g.gain.setValueAtTime(gain, now);
  g.gain.exponentialRampToValueAtTime(0.0001, now + durationMs / 1000);
  osc.stop(now + durationMs / 1000 + 0.02);
}

function vibrate(pattern) {
  if (navigator.vibrate) navigator.vibrate(pattern);
}

// --- Wake lock (keep screen on while in use) -------------------------------
async function acquireWakeLock() {
  try {
    if ("wakeLock" in navigator) {
      wakeLock = await navigator.wakeLock.request("screen");
    }
  } catch (_) {
    /* ignore — non-critical */
  }
}
function releaseWakeLock() {
  if (wakeLock) {
    wakeLock.release().catch(() => {});
    wakeLock = null;
  }
}
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible" && watchId !== null && !wakeLock) {
    acquireWakeLock();
  }
});

// --- Math ------------------------------------------------------------------
function haversineMeters(a, b) {
  const dLat = ((b.lat - a.lat) * Math.PI) / 180;
  const dLon = ((b.lon - a.lon) * Math.PI) / 180;
  const la1 = (a.lat * Math.PI) / 180;
  const la2 = (b.lat * Math.PI) / 180;
  const h =
    Math.sin(dLat / 2) ** 2 + Math.cos(la1) * Math.cos(la2) * Math.sin(dLon / 2) ** 2;
  return 2 * EARTH_R * Math.asin(Math.min(1, Math.sqrt(h)));
}

// Seconds needed to travel `targetFeet` at the given ground speed.
function separationSeconds(mps) {
  if (!mps || mps < MIN_SPEED_MPS) return null;
  return (targetFeet * M_PER_FT) / mps;
}

// --- Rendering -------------------------------------------------------------
function renderSpeed() {
  if (smoothedMps === null) {
    speedKnotsEl.textContent = "--";
    sepSecondsEl.textContent = "--";
    return;
  }
  const knots = smoothedMps * KNOTS_PER_MPS;
  speedKnotsEl.textContent = knots < MIN_SPEED_MPS * KNOTS_PER_MPS ? "0" : Math.round(knots);

  const sec = separationSeconds(smoothedMps);
  if (sec === null) {
    sepSecondsEl.textContent = "--";
    sepDetailEl.textContent = `for ${targetFeet} ft · need ground speed`;
  } else {
    sepSecondsEl.textContent = sec.toFixed(1);
    sepDetailEl.textContent = `for ${targetFeet} ft`;
  }
}

function renderSpeedDetail(accuracyM, fromFallback) {
  if (smoothedMps === null) {
    speedDetailEl.textContent = "GPS off";
    return;
  }
  const ftPerSec = smoothedMps * FT_PER_M;
  const acc = accuracyM != null ? ` · ±${Math.round(accuracyM)} m` : "";
  const src = fromFallback ? " · est" : "";
  speedDetailEl.textContent = `${ftPerSec.toFixed(0)} ft/s · GPS ✓${acc}${src}`;
}

function renderDistance() {
  distInput.value = String(targetFeet);
  presetEls.forEach((b) =>
    b.classList.toggle("is-active", Number(b.dataset.ft) === targetFeet),
  );
  renderSpeed();
}

// --- Geolocation -----------------------------------------------------------
function onPosition(pos) {
  const { latitude, longitude, speed, accuracy } = pos.coords;
  const t = pos.timestamp;
  let instMps;
  let fromFallback = false;

  if (typeof speed === "number" && isFinite(speed) && speed >= 0) {
    instMps = speed;
  } else if (lastFix) {
    // Derive speed from successive fixes when the device omits it.
    const dt = (t - lastFix.t) / 1000;
    if (dt > 0) {
      instMps = haversineMeters(lastFix, { lat: latitude, lon: longitude }) / dt;
      fromFallback = true;
    }
  }
  lastFix = { lat: latitude, lon: longitude, t };

  if (instMps == null) return;

  smoothedMps =
    smoothedMps === null ? instMps : SPEED_ALPHA * instMps + (1 - SPEED_ALPHA) * smoothedMps;

  renderSpeed();
  renderSpeedDetail(accuracy, fromFallback);
}

function onPositionError(err) {
  statusEl.classList.add("error");
  const map = {
    1: "Location permission denied. Enable it in your browser/site settings.",
    2: "Position unavailable. Move where the sky is visible and retry.",
    3: "GPS timed out. Retrying…",
  };
  statusEl.textContent = map[err.code] || `GPS error: ${err.message}`;
}

function startGps() {
  if (!("geolocation" in navigator)) {
    statusEl.classList.add("error");
    statusEl.textContent = "This device/browser has no Geolocation support.";
    return;
  }
  ensureAudio();
  acquireWakeLock();
  watchId = navigator.geolocation.watchPosition(onPosition, onPositionError, {
    enableHighAccuracy: true,
    maximumAge: 0,
    timeout: 12000,
  });
  gpsBtn.textContent = "STOP GPS";
  gpsBtn.classList.add("on");
  countBtn.disabled = false;
  statusEl.classList.remove("error");
  statusEl.textContent = "Acquiring GPS… hold steady on jump run.";
}

function stopGps() {
  if (watchId !== null) navigator.geolocation.clearWatch(watchId);
  watchId = null;
  smoothedMps = null;
  lastFix = null;
  releaseWakeLock();
  gpsBtn.textContent = "START GPS";
  gpsBtn.classList.remove("on");
  countBtn.disabled = true;
  renderSpeed();
  speedDetailEl.textContent = "GPS off";
  statusEl.classList.remove("error");
  statusEl.textContent = "GPS stopped.";
}

gpsBtn.addEventListener("click", () => (watchId === null ? startGps() : stopGps()));

// --- Distance controls -----------------------------------------------------
function setDistance(ft) {
  targetFeet = Math.max(100, Math.min(6000, Math.round(ft / 100) * 100));
  renderDistance();
}
distMinus.addEventListener("click", () => setDistance(targetFeet - 100));
distPlus.addEventListener("click", () => setDistance(targetFeet + 100));
distInput.addEventListener("change", () => {
  const v = Number(distInput.value);
  if (isFinite(v) && v > 0) setDistance(v);
  else renderDistance();
});
presetEls.forEach((b) =>
  b.addEventListener("click", () => setDistance(Number(b.dataset.ft))),
);

// --- Count timer -----------------------------------------------------------
function tickLoop() {
  const elapsed = (performance.now() - timerStart) / 1000;
  timerValueEl.textContent = elapsed.toFixed(1);

  const whole = Math.floor(elapsed);
  if (whole !== lastWholeSec) {
    lastWholeSec = whole;
    if (whole > 0 && tickToggle.checked && (timerTargetSec == null || elapsed < timerTargetSec)) {
      beep(880, 60, 0.18);
      vibrate(30);
    }
  }

  if (!signalled && timerTargetSec != null && elapsed >= timerTargetSec) {
    signalled = true;
    fireGoSignal();
  }

  rafId = requestAnimationFrame(tickLoop);
}

function fireGoSignal() {
  timerCard.classList.add("ready");
  // distinct rising two-tone
  beep(660, 140, 0.3);
  setTimeout(() => beep(990, 220, 0.3), 150);
  vibrate([120, 60, 120, 60, 200]);
  goFlash.classList.add("show");
  setTimeout(() => goFlash.classList.remove("show"), 1400);
}

function startCount() {
  ensureAudio();
  timerRunning = true;
  signalled = false;
  lastWholeSec = -1;
  timerStart = performance.now();
  timerTargetSec = separationSeconds(smoothedMps); // lock target at this instant
  timerCard.classList.remove("ready");
  timerTargetEl.textContent =
    timerTargetSec == null
      ? "target -- s (no ground speed)"
      : `target ${timerTargetSec.toFixed(1)} s · ${targetFeet} ft`;
  countBtn.textContent = "RESTART";
  countBtn.classList.add("counting");
  vibrate(40);
  if (rafId) cancelAnimationFrame(rafId);
  rafId = requestAnimationFrame(tickLoop);
}

function resetCount() {
  timerRunning = false;
  if (rafId) cancelAnimationFrame(rafId);
  rafId = null;
  timerValueEl.textContent = "0.0";
  timerTargetEl.textContent = "target -- s";
  timerCard.classList.remove("ready");
  countBtn.textContent = "COUNT";
  countBtn.classList.remove("counting");
  signalled = false;
}

countBtn.addEventListener("click", startCount);
resetBtn.addEventListener("click", resetCount);

// --- Init ------------------------------------------------------------------
renderDistance();
if (!window.isSecureContext) {
  statusEl.classList.add("error");
  statusEl.textContent =
    "GPS needs a secure context — open this page over HTTPS (or localhost).";
}
