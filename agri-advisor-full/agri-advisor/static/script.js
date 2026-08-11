const form = document.getElementById("analyze-form");
const imageInput = document.getElementById("image-input");
const dropzone = document.getElementById("dropzone");
const dropzoneEmpty = document.getElementById("dropzone-empty");
const previewImg = document.getElementById("preview-img");
const placeInput = document.getElementById("place-input");
const latInput = document.getElementById("lat-input");
const lonInput = document.getElementById("lon-input");
const gpsBtn = document.getElementById("use-gps");
const gpsStatus = document.getElementById("gps-status");
const submitBtn = document.getElementById("submit-btn");
const errorMsg = document.getElementById("error-msg");

const leafPreview = document.getElementById("leaf-preview");
const leafPreviewLoading = document.getElementById("leaf-preview-loading");
const leafPreviewResult = document.getElementById("leaf-preview-result");
const leafPreviewError = document.getElementById("leaf-preview-error");

const resultPanel = document.getElementById("result-panel");
const loadingState = document.getElementById("loading-state");
const resultContent = document.getElementById("result-content");

// ---------- icon library ----------
// A single set of hand-tuned line icons (feather-style, 1.6-1.8 stroke,
// currentColor) used everywhere instead of emoji, so the UI reads as one
// deliberate visual system rather than platform-dependent emoji glyphs.
const ICONS = {
  leaf: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 21c8-1 13-6 14-15C10 7 5 12 5 21z"/><path d="M5 21c3-4 6-7 12-11"/></svg>',
  blade: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21c-1-8 0-14 3-18 1 6 1 13-3 18z"/><path d="M12 21c1-6 3-10 6-12"/></svg>',
  clover: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 12c0-3.3-2.2-5.5-5-5.5S2 8.7 2 12s2.2 5.5 5 5.5S12 15.3 12 12z"/><path d="M12 12c0-3.3 2.2-5.5 5-5.5s5 2.2 5 5.5-2.2 5.5-5 5.5-5-2.2-5-5.5z"/><path d="M12 12v9"/></svg>',
  sprout: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22v-9"/><path d="M12 13C7 13 5 9.5 5 5c5 0 7 2.5 7 8z"/><path d="M12 13c5 0 7-3.5 7-8-5 0-7 2.5-7 8z"/></svg>',
  sun: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4.3"/><path d="M12 2.5v2.6M12 18.9v2.6M4.6 4.6l1.8 1.8M17.6 17.6l1.8 1.8M2.5 12h2.6M18.9 12h2.6M4.6 19.4l1.8-1.8M17.6 6.4l1.8-1.8"/></svg>',
  cloudSun: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="7.5" cy="7.5" r="3"/><path d="M7.5 2.6v1.4M11.5 7.5h1.4M4.1 4.1l1 1M3.5 10.9l1-1"/><path d="M17.5 20H8a3.5 3.5 0 0 1-.7-6.93A4.5 4.5 0 0 1 15.9 11H16a4 4 0 0 1 1.5 9z"/></svg>',
  cloud: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M17.5 19H6.5a4.5 4.5 0 0 1-1-8.88A5.5 5.5 0 0 1 16 8.5h.1A4.9 4.9 0 0 1 17.5 19z"/></svg>',
  fog: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M16.5 15H7a4 4 0 0 1-.8-7.92A5 5 0 0 1 15.7 6.1H15.8A4.4 4.4 0 0 1 16.5 15z"/><path d="M4 19h16M6 22h12"/></svg>',
  rain: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M17.5 13H7a4.5 4.5 0 0 1-1-8.88A5.5 5.5 0 0 1 16 3.5h.1A4.9 4.9 0 0 1 17.5 13z"/><path d="M9 17l-1.2 3M13 17l-1.2 3M17 17l-1.2 3"/></svg>',
  snow: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M17.5 13H7a4.5 4.5 0 0 1-1-8.88A5.5 5.5 0 0 1 16 3.5h.1A4.9 4.9 0 0 1 17.5 13z"/><path d="M8 18h.01M12 20h.01M16 18h.01M12 16h.01"/></svg>',
  storm: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M17 11.5H7a4.5 4.5 0 0 1-.9-8.9A5.5 5.5 0 0 1 15.6 2h.1a4.9 4.9 0 0 1 1.3 9.5z"/><path d="M13 13l-3.5 5.5H12L10.5 22 15 15.5h-2.7z"/></svg>',
  thermometer: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V5.5a2.5 2.5 0 0 0-5 0V15a4 4 0 1 0 5 0z"/></svg>',
};

const WEATHER_ICONS = {
  "Clear sky": ICONS.sun, "Mainly clear": ICONS.sun, "Partly cloudy": ICONS.cloudSun, "Overcast": ICONS.cloud,
  "Fog": ICONS.fog, "Depositing rime fog": ICONS.fog,
  "Light drizzle": ICONS.rain, "Drizzle": ICONS.rain, "Dense drizzle": ICONS.rain,
  "Slight rain": ICONS.rain, "Rain": ICONS.rain, "Heavy rain": ICONS.storm,
  "Slight snow": ICONS.snow, "Snow": ICONS.snow, "Heavy snow": ICONS.snow,
  "Slight rain showers": ICONS.rain, "Rain showers": ICONS.rain, "Violent rain showers": ICONS.storm,
  "Thunderstorm": ICONS.storm, "Thunderstorm w/ hail": ICONS.storm, "Severe thunderstorm w/ hail": ICONS.storm,
};

// leaf-shape key -> icon (independent of the emoji the backend sends, so the
// icon set stays visually consistent regardless of which ID engine responded)
const LEAF_TYPE_ICONS = {
  broadleaf: ICONS.leaf,
  narrow_blade: ICONS.blade,
  compound_serrated: ICONS.clover,
  other: ICONS.sprout,
};

// ---------- image preview / drag & drop ----------
function showPreview(file) {
  const reader = new FileReader();
  reader.onload = (e) => {
    previewImg.src = e.target.result;
    previewImg.hidden = false;
    dropzoneEmpty.hidden = true;
  };
  reader.readAsDataURL(file);
}

imageInput.addEventListener("change", () => {
  if (imageInput.files[0]) {
    showPreview(imageInput.files[0]);
    requestLeafTypePreview(imageInput.files[0]);
  }
});

["dragover", "dragenter"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => { e.preventDefault(); dropzone.classList.add("dragover"); })
);
["dragleave", "drop"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => { e.preventDefault(); dropzone.classList.remove("dragover"); })
);
dropzone.addEventListener("drop", (e) => {
  const file = e.dataTransfer.files[0];
  if (file) {
    imageInput.files = e.dataTransfer.files;
    showPreview(file);
    requestLeafTypePreview(file);
  }
});

// ---------- instant leaf-type preview (fires as soon as a photo is chosen) ----------
let previewAbortController = null;

async function requestLeafTypePreview(file) {
  // cancel any in-flight preview call so a fast photo swap can't show stale results
  if (previewAbortController) previewAbortController.abort();
  previewAbortController = new AbortController();
  const { signal } = previewAbortController;

  leafPreview.hidden = false;
  leafPreviewLoading.hidden = false;
  leafPreviewResult.hidden = true;
  leafPreviewError.hidden = true;

  try {
    const compressed = await compressImage(file);
    const formData = new FormData();
    formData.append("image", compressed);

    const res = await fetch("/api/identify-leaf", { method: "POST", body: formData, signal });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Couldn't read the leaf type.");

    const lt = (data.plant_id && data.plant_id.leaf_type) || {};
    document.getElementById("preview-leaf-icon").innerHTML = LEAF_TYPE_ICONS[lt.key] || ICONS.sprout;
    document.getElementById("preview-leaf-label").textContent = lt.label || "Unknown";
    document.getElementById("preview-leaf-pct").textContent = `${Math.round((lt.confidence || 0) * 100)}%`;

    leafPreviewLoading.hidden = true;
    leafPreviewResult.hidden = false;
  } catch (err) {
    if (err.name === "AbortError") return; // superseded by a newer photo, not a real error
    leafPreviewLoading.hidden = true;
    leafPreviewError.textContent = err.message || "Couldn't read the leaf type.";
    leafPreviewError.hidden = false;
  }
}

// ---------- GPS ----------
gpsBtn.addEventListener("click", () => {
  if (!navigator.geolocation) {
    gpsStatus.textContent = "Geolocation not supported by this browser.";
    return;
  }
  gpsStatus.textContent = "Locating…";
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      latInput.value = pos.coords.latitude;
      lonInput.value = pos.coords.longitude;
      placeInput.value = "";
      gpsStatus.textContent = `Using current location (${pos.coords.latitude.toFixed(3)}, ${pos.coords.longitude.toFixed(3)})`;
    },
    () => { gpsStatus.textContent = "Couldn't get GPS location — type a place name instead."; }
  );
});

// clear GPS coords if user types a place manually
placeInput.addEventListener("input", () => {
  latInput.value = "";
  lonInput.value = "";
});

// ---------- client-side image compression (faster uploads on slow/rural connections) ----------
function compressImage(file, maxDim = 1280, quality = 0.85) {
  return new Promise((resolve) => {
    // skip compression for already-small files or non-image types the browser can't decode reliably
    if (!file.type.startsWith("image/") || file.size < 250 * 1024) {
      resolve(file);
      return;
    }
    const img = new Image();
    const url = URL.createObjectURL(file);
    img.onload = () => {
      URL.revokeObjectURL(url);
      let { width, height } = img;
      if (width > maxDim || height > maxDim) {
        const scale = maxDim / Math.max(width, height);
        width = Math.round(width * scale);
        height = Math.round(height * scale);
      }
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(img, 0, 0, width, height);
      canvas.toBlob(
        (blob) => resolve(blob ? new File([blob], file.name.replace(/\.\w+$/, ".jpg"), { type: "image/jpeg" }) : file),
        "image/jpeg",
        quality
      );
    };
    img.onerror = () => { URL.revokeObjectURL(url); resolve(file); };
    img.src = url;
  });
}

// ---------- submit ----------
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  errorMsg.hidden = true;

  if (!imageInput.files[0]) return;
  if (!placeInput.value.trim() && !(latInput.value && lonInput.value)) {
    errorMsg.textContent = "Add a location (type a place, or tap 'Use GPS').";
    errorMsg.hidden = false;
    return;
  }

  const uploadFile = await compressImage(imageInput.files[0]);

  const formData = new FormData();
  formData.append("image", uploadFile);
  if (latInput.value && lonInput.value) {
    formData.append("lat", latInput.value);
    formData.append("lon", lonInput.value);
  } else {
    formData.append("place", placeInput.value.trim());
  }

  submitBtn.disabled = true;
  resultPanel.hidden = false;
  resultContent.hidden = true;
  loadingState.hidden = false;
  resultPanel.scrollIntoView({ behavior: "smooth", block: "start" });

  try {
    const res = await fetch("/api/analyze", { method: "POST", body: formData });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Something went wrong.");
    renderResult(data);
  } catch (err) {
    loadingState.hidden = true;
    errorMsg.textContent = err.message;
    errorMsg.hidden = false;
    resultPanel.hidden = true;
  } finally {
    submitBtn.disabled = false;
  }
});

// small helper: never let one missing/renamed DOM element throw and kill the
// rest of renderResult — each field degrades independently instead of
// cascading into a silent, hard-to-diagnose blank UI
function setText(id, text) {
  const el = document.getElementById(id);
  if (el) el.textContent = text;
  else console.warn(`[renderResult] expected element #${id} not found in DOM`);
  return el;
}
function setWidth(id, pct) {
  const el = document.getElementById(id);
  if (el) requestAnimationFrame(() => { el.style.width = `${pct}%`; });
}

function renderResult(data) {
  loadingState.hidden = true;
  resultContent.hidden = false;

  const thumb = document.getElementById("result-thumb");
  if (thumb) thumb.src = data.thumbnail;

  setText("diagnosis-label", data.diagnosis.label);
  setText("location-line", `${data.location.name} · confidence ${Math.round(data.diagnosis.confidence * 100)}%`);
  setText("summary-text", data.diagnosis.summary);

  const p = data.plant_id;
  const ENGINE_LABEL = { gemini: "via Gemini vision", plantnet: "via Pl@ntNet", heuristic: "via shape heuristic" };
  const engineBadge = setText("engine-badge", ENGINE_LABEL[p.mode] || p.mode || "");
  if (engineBadge) engineBadge.className = "engine-badge " + (p.mode || "");

  const identified = !!p.identified;
  const identifiedEl = document.getElementById("plant-id-identified");
  const unidentifiedEl = document.getElementById("plant-id-unidentified");
  if (identifiedEl) identifiedEl.hidden = !identified;
  if (unidentifiedEl) unidentifiedEl.hidden = identified;

  if (identified) {
    setText("plant-id-name", p.name);
    setText("plant-id-sci", p.scientific_name ? `(${p.scientific_name})` : "");
    const pct = Math.round((p.confidence || 0) * 100);
    setText("plant-id-pct", `${pct}%`);
    setWidth("plant-id-fill", pct);
  }
  setText("plant-id-note", p.note);

  const lt = p.leaf_type || {};
  const leafIconEl = document.getElementById("leaf-type-icon");
  if (leafIconEl) leafIconEl.innerHTML = LEAF_TYPE_ICONS[lt.key] || ICONS.sprout;
  setText("leaf-type-label", lt.label || "Unknown");
  setText("leaf-type-note", lt.note || "");
  const ltPct = Math.round((lt.confidence || 0) * 100);
  setText("leaf-type-pct", `${ltPct}%`);
  setWidth("leaf-type-fill", ltPct);

  setText("treatment-text", data.diagnosis.treatment);
  setText("action-line", data.advisory.recommended_action);
  setText("signals-json", JSON.stringify(data.diagnosis.signals, null, 2));

  const chip = document.getElementById("urgency-chip");
  if (chip) {
    chip.textContent = data.diagnosis.urgency + " urgency";
    chip.className = "urgency-chip " + data.diagnosis.urgency;
  }

  // signature gauge: fraction of the next 5 days that are safe to treat
  const days = data.advisory.days;
  const safeCount = days.filter((d) => d.safe_to_act).length;
  const fraction = days.length ? safeCount / days.length : 0;
  const circumference = 326.7; // 2 * PI * r(52)
  const gaugeValue = document.getElementById("gauge-value");
  setText("gauge-number", `${safeCount}/${days.length}`);
  if (gaugeValue) {
    // color the ring: green if mostly safe, ochre if mixed, rust if mostly unsafe
    gaugeValue.style.stroke = fraction >= 0.6 ? "#6FA84B" : fraction >= 0.3 ? "#E0A93F" : "#A6472A";
    // set full first (so the transition always animates from empty), then animate to target on next frame
    gaugeValue.style.strokeDashoffset = circumference;
    requestAnimationFrame(() => {
      gaugeValue.style.strokeDashoffset = String(circumference * (1 - fraction));
    });
  }

  const strip = document.getElementById("day-strip");
  if (strip) {
    strip.innerHTML = "";
    days.forEach((day) => {
      const el = document.createElement("div");
      el.className = "day-chip " + (day.safe_to_act ? "safe" : "unsafe");
      const dateShort = day.date.slice(5); // MM-DD
      const icon = WEATHER_ICONS[day.condition] || ICONS.thermometer;
      el.innerHTML = `
        <span class="day-date">${dateShort}</span>
        <span class="day-icon">${icon}</span>
        <span class="day-stat">${Math.round(day.precip_probability ?? 0)}% rain</span>
        <span class="day-stat">${Math.round(day.wind_kmh ?? 0)} km/h</span>
      `;
      strip.appendChild(el);
    });
  }
}
