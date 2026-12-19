import {
  bassRackSnapshotBufferByteLength,
  createBassRackSnapshotBuffer,
} from "./bass_rack_snapshot_ring.mjs";

const RING_CAPACITY_FRAMES = 8192;
const WORKLET_MAX_BLOCK_FRAMES = 8192;

const panel = document.querySelector("#bass-rack-analysis");
const canvas = document.querySelector("#bass-rack-spectrum");
const status = document.querySelector("#bass-rack-status");
const lowGainReduction = document.querySelector("#bass-rack-low-gr");
const midGainReduction = document.querySelector("#bass-rack-mid-gr");
const highGainReduction = document.querySelector("#bass-rack-high-gr");

let worker = null;
let workerReady = false;
let workerFailed = false;
let activeNode = null;
let activeBuffer = null;
let captureRequested = false;
let nodeMessageHandler = null;
let latestWorkerMemoryBytes = 0;
let latestWorkerCanvasBytes = 0;
let activeScratchBytes = 0;

function setStatus(message, state = "idle") {
  if (!status) return;
  status.textContent = message;
  status.dataset.state = state;
}

function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes < 0) return "unknown";
  if (bytes < 1024) return `${Math.round(bytes)} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KiB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MiB`;
}

function formatGainReduction(value) {
  const decibels = Number(value);
  return `${(Number.isFinite(decibels) ? Math.max(0, decibels) : 0).toFixed(1)} dB`;
}

function updateGainReduction(message) {
  if (lowGainReduction) lowGainReduction.value = formatGainReduction(message.grLowDb);
  if (midGainReduction) midGainReduction.value = formatGainReduction(message.grMidDb);
  if (highGainReduction) highGainReduction.value = formatGainReduction(message.grHighDb);
}

function stopWorkerCapture() {
  if (worker) worker.postMessage({ type: "stop" });
}

function stopCapture(statusMessage = "Bass Rack analysis stopped.") {
  if (activeNode && captureRequested) {
    activeNode.port.postMessage({ type: "bass-rack-snapshot-stop" });
  }
  if (activeNode && nodeMessageHandler) {
    activeNode.port.removeEventListener("message", nodeMessageHandler);
  }
  stopWorkerCapture();
  nodeMessageHandler = null;
  captureRequested = false;
  activeBuffer = null;
  activeScratchBytes = 0;
  if (lowGainReduction) lowGainReduction.value = "— dB";
  if (midGainReduction) midGainReduction.value = "— dB";
  if (highGainReduction) highGainReduction.value = "— dB";
  setStatus(statusMessage, "idle");
}

function ensureWorker() {
  if (worker || workerFailed) return;
  if (!canvas || typeof canvas.transferControlToOffscreen !== "function" ||
      typeof Worker !== "function") {
    workerFailed = true;
    setStatus("This browser does not support the off-thread Bass Rack canvas.", "error");
    return;
  }

  try {
    const offscreenCanvas = canvas.transferControlToOffscreen();
    worker = new Worker(
      new URL("./bass_rack_spectrum_worker.mjs", import.meta.url),
      { type: "module", name: "multifx-bass-rack" },
    );
    worker.addEventListener("message", (event) => {
      const message = event.data;
      if (message?.type === "bass-rack-worker-ready") {
        workerReady = true;
        latestWorkerMemoryBytes = Number(message.memoryBytes) || 0;
        latestWorkerCanvasBytes = Number(message.canvasBackingBytes) || 0;
        if (panel?.open) startCaptureIfReady();
      } else if (message?.type === "bass-rack-capture-started") {
        latestWorkerMemoryBytes = Number(message.memoryBytes) || latestWorkerMemoryBytes;
        latestWorkerCanvasBytes = Number(message.canvasBackingBytes) || latestWorkerCanvasBytes;
        setStatus("Collecting a 2048-frame window from the shared Float32 chain…", "active");
      } else if (message?.type === "bass-rack-spectrum-ready") {
        latestWorkerMemoryBytes = Number(message.memoryBytes) || latestWorkerMemoryBytes;
        latestWorkerCanvasBytes = Number(message.canvasBackingBytes) || latestWorkerCanvasBytes;
        updateGainReduction(message);
        const ringBytes = activeBuffer?.byteLength || 0;
        const drops = Number(message.droppedBlocks) || 0;
        const analysisCpuPercent = Number(message.analysisCpuPercent);
        const cpuNote = Number.isFinite(analysisCpuPercent)
          ? ` · FFT/canvas worker ${analysisCpuPercent.toFixed(2)}%` : "";
        const canvasNote = latestWorkerCanvasBytes
          ? ` · canvas backing estimate ${formatBytes(latestWorkerCanvasBytes)}` : "";
        const dropNote = drops ? ` · ${drops} whole blocks dropped under ring pressure` : "";
        setStatus(
          `${message.sampleRateHz} Hz · 2048-frame ${message.channels === 1 ? "mono" : "stereo"} window · ring ${formatBytes(ringBytes)} · tap scratch ${formatBytes(activeScratchBytes)} · worker ${formatBytes(latestWorkerMemoryBytes)}${canvasNote}${cpuNote}${dropNote}`,
          drops ? "warning" : "active",
        );
      } else if (message?.type === "bass-rack-worker-error") {
        const reason = String(message.message || "Bass Rack worker failed.");
        stopCapture(reason);
        workerFailed = true;
      }
    });
    worker.addEventListener("error", (event) => {
      workerFailed = true;
      stopCapture(`Bass Rack worker stopped: ${event.message || "unknown worker error"}`);
    });
    worker.postMessage({ type: "initialize", canvas: offscreenCanvas }, [offscreenCanvas]);
  } catch (error) {
    workerFailed = true;
    setStatus(`Bass Rack setup failed: ${String(error?.message || error)}`, "error");
  }
}

function startCaptureIfReady() {
  if (!panel?.open) return;
  if (!window.crossOriginIsolated || typeof SharedArrayBuffer === "undefined") {
    setStatus("Bass Rack needs cross-origin isolation and SharedArrayBuffer. Use the local isolated web server.", "error");
    return;
  }
  if (!activeNode) {
    setStatus("Waiting for the audio Worklet. Load guitar audio and press Play.", "idle");
    return;
  }
  if (captureRequested || workerFailed) return;
  ensureWorker();
  if (!worker) return;
  if (!workerReady) {
    setStatus("Preparing the off-thread spectrum analyzer…", "pending");
    return;
  }

  try {
    activeBuffer = createBassRackSnapshotBuffer(RING_CAPACITY_FRAMES);
    const preScratch = new Float32Array(WORKLET_MAX_BLOCK_FRAMES * 2);
    activeScratchBytes = preScratch.byteLength;
    const expectedBytes = bassRackSnapshotBufferByteLength(RING_CAPACITY_FRAMES);
    if (activeBuffer.byteLength !== expectedBytes) {
      throw new Error("Bass Rack snapshot buffer size did not match its validated layout.");
    }
    captureRequested = true;
    nodeMessageHandler = (event) => {
      const message = event.data;
      if (message?.type === "bass-rack-snapshot-started") {
        setStatus("Collecting a 2048-frame window from the shared Float32 chain…", "active");
      } else if (message?.type === "bass-rack-snapshot-error") {
        const reason = String(message.message || "Audio Worklet rejected Bass Rack capture.");
        stopCapture(reason);
      }
    };
    activeNode.port.addEventListener("message", nodeMessageHandler);
    activeNode.port.start();
    activeNode.port.postMessage({
      type: "bass-rack-snapshot-start",
      buffer: activeBuffer,
      preScratch,
      sampleRateHz: Number(activeNode.sampleRate) || Number(panel.dataset.sampleRate) || 48000,
      channels: Number(panel.dataset.channels) || 2,
    }, [preScratch.buffer]);
    worker.postMessage({
      type: "start",
      buffer: activeBuffer,
      sampleRateHz: Number(activeNode.sampleRate) || Number(panel.dataset.sampleRate) || 48000,
      channels: Number(panel.dataset.channels) || 2,
    });
  } catch (error) {
    stopCapture(`Bass Rack capture failed: ${String(error?.message || error)}`);
  }
}

function onWorkletReady(event) {
  const detail = event.detail;
  const node = detail?.node;
  if (!node?.port) return;
  activeNode = node;
  panel.dataset.sampleRate = String(Number(detail.sampleRate) || 0);
  panel.dataset.channels = String(Number(detail.channels) || 0);
  if (panel.open) startCaptureIfReady();
}

function onWorkletDisposed(event) {
  if (event.detail?.node !== activeNode) return;
  stopCapture("Audio Worklet changed; open the panel again after playback resumes.");
  activeNode = null;
}

panel?.addEventListener("toggle", () => {
  if (panel.open) {
    setStatus("Preparing Bass Rack capture…", "pending");
    startCaptureIfReady();
  } else {
    stopCapture("Bass Rack analysis paused while the panel is closed.");
  }
});

window.addEventListener("tabletfx-worklet-ready", onWorkletReady);
window.addEventListener("tabletfx-worklet-disposed", onWorkletDisposed);
window.addEventListener("pagehide", () => {
  stopCapture("Bass Rack analysis stopped.");
  if (worker) {
    worker.postMessage({ type: "dispose" });
    worker = null;
  }
});

setStatus("Open this panel while playing stereo guitar audio to analyze the signal around the Multiband Compressor.");
