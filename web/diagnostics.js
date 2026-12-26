import {
  PRESET_DIAGNOSTIC_EVENT,
  sanitizeBrowserPresetDiagnosticSummary,
} from "./preset_diagnostic.js";

const REPORT_SCHEMA = "multifx.local-diagnostic";
const REPORT_VERSION = 2;
const REPORT_MAX_BYTES = 64 * 1024;
const CONTROL_LIMIT = 128;
const EFFECT_LIMIT = 128;

const PRIVATE_CONTROL_KEY = /(?:^|-)\s*(?:path|file|filename|token|secret|password|credential|key|email|serial|account|calibration|user|notes?|log|url|cookie|authorization|recordings?)\s*(?:-|$)|(?:^|-)model-(?:bytes|path|data)(?:-|$)|(?:^|-)recording-(?:bytes|data|file|path)(?:-|$)/i;

function isPrivateControlKey(value) {
  const normalized = String(value).replace(/([a-z])([A-Z])/g, "$1-$2")
    .toLowerCase().replace(/[^a-z0-9]+/g, "-");
  return PRIVATE_CONTROL_KEY.test(normalized);
}

export function redactDiagnosticText(value) {
  let text = String(value ?? "");
  const trimmed = text.trim();
  if (/^(?:\/.+|[a-z]:[\\/].*|\\\\.*|file:\/\/.+|\.\.?\/.+|(?:[a-z0-9_.-]+\/)+[a-z0-9_.-]+(?:\.[a-z0-9_-]+)?)$/i.test(trimmed)) {
    return "[REDACTED_PATH]";
  }
  text = text.replace(/\b(token|secret|password|api[_-]?key|authorization)\s*[:=]\s*[^\s,;]+/gi,
    (_match, key) => `${key}=[REDACTED]`);
  text = text.replace(/\b(path|file(?:name)?)\s*[:=]\s*(?:"[^"]*"|'[^']*'|[^\s,;]+)/gi,
    (_match, key) => `${key}=[REDACTED_PATH]`);
  text = text.replace(/\b(?:https?|file):\/\/[^\s"'<>]+/gi, "[REDACTED_URL]");
  text = text.replace(/\b[A-Za-z]:\\(?:[^\\\s"'<>]+\\)*[^\\\s"'<>]*/g, "[REDACTED_PATH]");
  text = text.replace(/(?:\\\\|\/\/)[A-Za-z0-9._-]+[\\/][^\s"'<>]*/g, "[REDACTED_PATH]");
  text = text.replace(/(^|[\s=(])\/(?:[^/\s"'<>]+\/)*[^/\s"'<>]*/g,
    (_match, prefix) => `${prefix}[REDACTED_PATH]`);
  text = text.replace(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi, "[REDACTED_EMAIL]");
  return text;
}

function coarseBrowser(userAgent) {
  const candidates = [
    ["Edge", /(?:Edg|EdgA|EdgiOS)\/(\d+)/i],
    ["Firefox", /(?:Firefox|FxiOS)\/(\d+)/i],
    ["Chrome", /(?:Chrome|CriOS|HeadlessChrome)\/(\d+)/i],
    ["Safari", /Version\/(\d+).*Safari/i],
  ];
  for (const [name, pattern] of candidates) {
    const match = userAgent.match(pattern);
    if (match) return { family: name, major_version: Number(match[1]) };
  }
  return { family: "Other", major_version: null };
}

function coarsePlatform(userAgent, platform) {
  const value = `${userAgent} ${platform}`.toLowerCase();
  if (value.includes("android")) return "Android";
  if (value.includes("iphone") || value.includes("ipad") || value.includes("ios")) return "iOS";
  if (value.includes("windows")) return "Windows";
  if (value.includes("macintosh") || value.includes("macintel") || value.includes("macos")) return "macOS";
  if (value.includes("linux")) return "Linux";
  return "Other";
}

function parseDisplayedNumber(id, pattern, scale = () => 1) {
  const text = document.getElementById(id)?.textContent ?? "";
  const match = text.match(pattern);
  if (!match) return null;
  const parsed = Number(match[1].replaceAll(",", ""));
  return Number.isFinite(parsed) ? parsed * scale(match) : null;
}

function collectDeviceDetails() {
  const userAgent = navigator.userAgent || "";
  const device = {
    os_family: coarsePlatform(userAgent, navigator.platform || ""),
    browser: coarseBrowser(userAgent),
    hardware_threads: Number.isInteger(navigator.hardwareConcurrency)
      ? Math.min(Math.max(navigator.hardwareConcurrency, 1), 256)
      : null,
  };
  const sampleRate = parseDisplayedNumber("sample-rate", /([\d,.]+)\s*(k?hz)/i,
    (match) => match[2].toLowerCase() === "khz" ? 1000 : 1);
  const blockSize = parseDisplayedNumber("block-size", /([\d,.]+)\s*(?:frames?|samples?)/i);
  if (sampleRate !== null) device.sample_rate_hz = sampleRate;
  if (blockSize !== null) device.block_size_frames = blockSize;
  return device;
}

function collectEffectSettings() {
  const chain = document.querySelector(".chain-panel");
  if (!chain) {
    return {
      enabled_effects: [],
      controls: {},
      included_control_count: 0,
      truncated_controls: false,
    };
  }

  const effectMap = new Map();
  let omittedEffects = 0;
  for (const control of chain.querySelectorAll("[data-effect]")) {
    const id = Number.parseInt(control.dataset.effect, 10);
    if (!Number.isInteger(id) || id < 0 || !("checked" in control)) continue;
    if (effectMap.has(id)) continue;
    if (effectMap.size >= EFFECT_LIMIT) {
      omittedEffects += 1;
      continue;
    }
    effectMap.set(id, { id, enabled: Boolean(control.checked) });
  }

  const controls = {};
  let truncatedControls = false;
  for (const control of chain.querySelectorAll("input[id], select[id]")) {
    const type = control instanceof HTMLInputElement ? control.type.toLowerCase() : "select";
    if (!(type === "range" || type === "number" || type === "checkbox" || type === "select")) continue;
    if (control.hasAttribute("data-effect")) continue;
    if (isPrivateControlKey(`${control.id} ${control.name || ""}`)) continue;
    if (Object.keys(controls).length >= CONTROL_LIMIT) {
      truncatedControls = true;
      break;
    }
    const key = control.id.replace(/[^a-z0-9_-]/gi, "_").slice(0, 80);
    if (!key || isPrivateControlKey(key)) continue;
    if (type === "checkbox") {
      controls[key] = Boolean(control.checked);
    } else if (type === "range" || type === "number") {
      const numeric = Number(control.value);
      if (Number.isFinite(numeric)) controls[key] = numeric;
    } else {
      controls[key] = redactDiagnosticText(control.value).slice(0, 120);
    }
  }

  return {
    enabled_effects: [...effectMap.values()],
    omitted_effect_count: omittedEffects,
    controls,
    included_control_count: Object.keys(controls).length,
    truncated_controls: truncatedControls,
  };
}

export function buildDiagnosticReport({
  includeDevice = false,
  includeControls = false,
  includePreset = false,
  presetSummary = null,
} = {}) {
  const report = {
    schema: REPORT_SCHEMA,
    schema_version: REPORT_VERSION,
    generated_at: new Date().toISOString(),
    application: "Multifx browser app",
    dsp_callback_load_percent: null,
    limits: { max_serialized_bytes: REPORT_MAX_BYTES },
  };
  if (includeDevice) report.device = collectDeviceDetails();
  if (includeControls) report.effect_settings = collectEffectSettings();
  if (includePreset) {
    report.preset_summary = sanitizeBrowserPresetDiagnosticSummary(presetSummary);
  }

  let serialized = JSON.stringify(report, null, 2);
  const byteLength = new TextEncoder().encode(serialized).byteLength;
  if (byteLength > REPORT_MAX_BYTES) {
    throw new Error("The selected report exceeds the local size limit.");
  }
  return { report, serialized, byteLength };
}

export function initDiagnosticExport() {
  const panel = document.getElementById("local-diagnostics");
  const includeDevice = document.getElementById("diagnostics-include-device");
  const includeControls = document.getElementById("diagnostics-include-controls");
  const includePreset = document.getElementById("diagnostics-include-preset");
  const previewButton = document.getElementById("diagnostics-preview");
  const downloadButton = document.getElementById("diagnostics-download");
  const preview = document.getElementById("diagnostics-preview-content");
  const status = document.getElementById("diagnostics-status");
  if (!panel || !includeDevice || !includeControls || !includePreset || !previewButton || !downloadButton || !preview || !status) return;

  let currentSerialized = null;
  let currentPresetSummary = null;
  const invalidate = () => {
    currentSerialized = null;
    downloadButton.disabled = true;
    preview.textContent = "Settings changed. Generate a new preview before downloading.";
    status.textContent = "Preview cleared because the selected settings changed.";
  };

  includeDevice.addEventListener("change", invalidate);
  includeControls.addEventListener("change", invalidate);
  includePreset.addEventListener("change", invalidate);
  window.addEventListener(PRESET_DIAGNOSTIC_EVENT, (event) => {
    try {
      currentPresetSummary = sanitizeBrowserPresetDiagnosticSummary(event.detail?.summary);
    } catch {
      currentPresetSummary = null;
    }
    invalidate();
  });
  const chain = document.querySelector(".chain-panel");
  chain?.addEventListener("input", invalidate, true);
  chain?.addEventListener("change", invalidate, true);

  previewButton.addEventListener("click", () => {
    try {
      const result = buildDiagnosticReport({
        includeDevice: includeDevice.checked,
        includeControls: includeControls.checked,
        includePreset: includePreset.checked,
        presetSummary: currentPresetSummary,
      });
      currentSerialized = result.serialized;
      preview.textContent = currentSerialized;
      downloadButton.disabled = false;
      status.textContent = `Review this ${result.byteLength.toLocaleString()}-byte report. It stays on this device unless you choose to save it.`;
    } catch {
      invalidate();
      preview.textContent = "The report could not be prepared. No data was sent.";
      status.textContent = "Report preparation failed; no data was sent.";
    }
  });

  downloadButton.addEventListener("click", () => {
    if (currentSerialized === null || downloadButton.disabled) return;
    const blob = new Blob([currentSerialized], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "multifx-diagnostic-v2.json";
    anchor.hidden = true;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 0);
    status.textContent = `Saved locally as ${anchor.download}. Nothing was sent.`;
  });
}

initDiagnosticExport();
