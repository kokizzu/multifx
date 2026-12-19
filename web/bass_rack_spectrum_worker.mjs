import {
  BASS_RACK_SNAPSHOT_FRAME_STRIDE,
  BassRackSnapshotConsumer,
} from "./bass_rack_snapshot_ring.mjs";
import {
  BASS_RACK_SPECTRUM_FFT_SIZE,
  createBassRackSpectrumWorkspace,
  analyzeBassRackSpectrum,
} from "./bass_rack_spectrum_fft.mjs";

const DRAW_INTERVAL_MS = 33;
const METER_INTERVAL_MS = 100;
const MIN_FREQUENCY_HZ = 20;
const DB_FLOOR = -120;
const FREQUENCY_MARKS = [20, 100, 1000, 10000];
const FREQUENCY_MARK_LABELS = ["20 Hz", "100 Hz", "1 kHz", "10 kHz"];
const GAIN_REDUCTION_LABELS = ["Low", "Mid", "High"];
const GAIN_REDUCTION_COLORS = ["#61d4a8", "#f0c46a", "#86adff"];

let canvas = null;
let context = null;
let consumer = null;
let running = false;
let timer = null;
let sampleRateHz = 0;
let channels = 0;
let lastMeterPostMs = 0;
let analysisTimeSincePostMs = 0;
const geometry = { width: 0, height: 0, left: 48, right: 0, top: 14, bottom: 0 };
let records = new Float32Array(
  BASS_RACK_SPECTRUM_FFT_SIZE * BASS_RACK_SNAPSHOT_FRAME_STRIDE,
);
const workspace = createBassRackSpectrumWorkspace();

function sendError(message) {
  self.postMessage({ type: "bass-rack-worker-error", message });
}

function estimatedMemoryBytes() {
  const canvasBackingBytes = canvas ? canvas.width * canvas.height * 4 : 0;
  return {
    total: records.byteLength + workspace.memoryBytes + canvasBackingBytes,
    canvasBackingBytes,
  };
}

function drawEmpty(message) {
  if (!context || !canvas) return;
  const width = Math.max(1, canvas.width);
  const height = Math.max(1, canvas.height);
  context.fillStyle = "#101720";
  context.fillRect(0, 0, width, height);
  context.fillStyle = "#aab6c7";
  context.font = "14px sans-serif";
  context.textAlign = "center";
  context.textBaseline = "middle";
  context.fillText(message, width / 2, height / 2);
}

function chartGeometry() {
  geometry.width = Math.max(1, canvas.width);
  geometry.height = Math.max(1, canvas.height);
  geometry.right = geometry.width - 14;
  geometry.bottom = Math.max(100, geometry.height - 76);
  return geometry;
}

function drawGrid(geometry, maximumFrequencyHz) {
  const { width, height, left, right, top, bottom } = geometry;
  const plotWidth = Math.max(1, right - left);
  const plotHeight = Math.max(1, bottom - top);
  const maxFrequency = Math.max(MIN_FREQUENCY_HZ * 1.01, maximumFrequencyHz);
  const logRange = Math.log(maxFrequency / MIN_FREQUENCY_HZ);

  context.fillStyle = "#101720";
  context.fillRect(0, 0, width, height);
  context.font = "11px sans-serif";
  context.textAlign = "right";
  context.textBaseline = "middle";
  context.lineWidth = 1;
  for (let db = 0; db >= DB_FLOOR; db -= 30) {
    const y = top + (-db / -DB_FLOOR) * plotHeight;
    context.strokeStyle = "#283543";
    context.beginPath();
    context.moveTo(left, y);
    context.lineTo(right, y);
    context.stroke();
    context.fillStyle = "#9aa8b8";
    context.fillText(`${db} dBFS`, left - 7, y);
  }

  context.textAlign = "center";
  context.textBaseline = "top";
  let previousX = -Infinity;
  for (let mark = 0; mark <= FREQUENCY_MARKS.length; mark += 1) {
    const frequency = mark < FREQUENCY_MARKS.length
      ? FREQUENCY_MARKS[mark] : maxFrequency;
    if (frequency < MIN_FREQUENCY_HZ || frequency > maxFrequency) continue;
    const x = left + Math.log(frequency / MIN_FREQUENCY_HZ) / logRange * plotWidth;
    if (x - previousX < 48) continue;
    context.strokeStyle = "#283543";
    context.beginPath();
    context.moveTo(x, top);
    context.lineTo(x, bottom);
    context.stroke();
    context.fillStyle = "#9aa8b8";
    context.fillText(mark < FREQUENCY_MARKS.length
      ? FREQUENCY_MARK_LABELS[mark]
      : frequency >= 1000
      ? `${(frequency / 1000).toFixed(frequency % 1000 === 0 ? 0 : 1)} kHz`
      : `${Math.round(frequency)} Hz`, x, bottom + 7);
    previousX = x;
  }
}

function drawCurve(values, geometry, maximumFrequencyHz, color) {
  const { left, right, top, bottom } = geometry;
  const plotWidth = right - left;
  const plotHeight = bottom - top;
  const logRange = Math.log(maximumFrequencyHz / MIN_FREQUENCY_HZ);
  const frequencies = workspace.binFrequenciesHz;
  context.strokeStyle = color;
  context.lineWidth = 1.65;
  context.beginPath();
  let started = false;
  for (let bin = 1; bin < values.length; bin += 1) {
    const frequency = frequencies[bin];
    if (frequency < MIN_FREQUENCY_HZ || frequency > maximumFrequencyHz) continue;
    const x = left + Math.log(frequency / MIN_FREQUENCY_HZ) / logRange * plotWidth;
    const db = Math.max(DB_FLOOR, Math.min(0, values[bin]));
    const y = top + (-db / -DB_FLOOR) * plotHeight;
    if (!started) {
      context.moveTo(x, y);
      started = true;
    } else {
      context.lineTo(x, y);
    }
  }
  context.stroke();
}

function drawGainReduction(geometry, values) {
  const top = geometry.bottom + 31;
  const gap = (geometry.right - geometry.left) / 3;
  context.font = "11px sans-serif";
  context.textBaseline = "middle";
  for (let band = 0; band < 3; band += 1) {
    const start = geometry.left + band * gap;
    const width = Math.max(1, gap - 12);
    const reduction = Math.max(0, Math.min(24, values[band]));
    const barWidth = width * reduction / 24;
    context.fillStyle = "#24303d";
    context.fillRect(start, top, width, 8);
    context.fillStyle = GAIN_REDUCTION_COLORS[band];
    context.fillRect(start, top, barWidth, 8);
    context.fillStyle = GAIN_REDUCTION_COLORS[band];
    context.textAlign = "left";
    context.fillText(`${GAIN_REDUCTION_LABELS[band]} GR ${values[band].toFixed(1)} dB`, start, top + 19);
  }
}

function drawSpectrum(result) {
  const maximumFrequencyHz = Math.min(20000, sampleRateHz / 2);
  const geometry = chartGeometry();
  drawGrid(geometry, maximumFrequencyHz);
  drawCurve(result.preDbfs, geometry, maximumFrequencyHz, "#67aaff");
  drawCurve(result.postDbfs, geometry, maximumFrequencyHz, "#f0b65e");
  drawGainReduction(geometry, result.gainReductionDb);

  context.font = "11px sans-serif";
  context.textAlign = "left";
  context.textBaseline = "bottom";
  context.fillStyle = "#67aaff";
  context.fillText("Pre MBC", geometry.left, geometry.height - 2);
  context.fillStyle = "#f0b65e";
  context.fillText("Post MBC", geometry.left + 74, geometry.height - 2);
}

function stopCapture() {
  running = false;
  if (timer !== null) {
    clearInterval(timer);
    timer = null;
  }
  if (consumer) {
    consumer.dispose();
    consumer = null;
  }
}

function analyzeNewestWindow() {
  if (!running || !consumer) return;
  try {
    if (consumer.availableFrames < BASS_RACK_SPECTRUM_FFT_SIZE) return;
    const frameCount = consumer.readNewest(
      records, BASS_RACK_SPECTRUM_FFT_SIZE,
    );
    if (frameCount !== BASS_RACK_SPECTRUM_FFT_SIZE) return;
    const analysisStartedMs = performance.now();
    const result = analyzeBassRackSpectrum(records, sampleRateHz, workspace);
    drawSpectrum(result);
    const now = performance.now();
    analysisTimeSincePostMs += now - analysisStartedMs;
    if (now - lastMeterPostMs >= METER_INTERVAL_MS) {
      const reportingIntervalMs = now - lastMeterPostMs;
      lastMeterPostMs = now;
      self.postMessage({
        type: "bass-rack-spectrum-ready",
        sampleRateHz,
        channels,
        frames: frameCount,
        droppedBlocks: consumer.droppedBlocks,
        invalidBlocks: consumer.invalidBlocks,
        ...estimatedMemoryBytes(),
        analysisCpuPercent: reportingIntervalMs > 0
          ? analysisTimeSincePostMs / reportingIntervalMs * 100 : 0,
        grLowDb: result.gainReductionDb[0],
        grMidDb: result.gainReductionDb[1],
        grHighDb: result.gainReductionDb[2],
      });
      analysisTimeSincePostMs = 0;
    }
  } catch (error) {
    stopCapture();
    drawEmpty("Spectrum capture stopped");
    sendError(String(error?.message || error));
  }
}

self.onmessage = (event) => {
  const message = event.data;
  if (!message || typeof message.type !== "string") return;

  if (message.type === "initialize") {
    try {
      const requestedCanvas = message.canvas;
      if (!requestedCanvas || typeof requestedCanvas.getContext !== "function") {
        throw new TypeError("Bass Rack needs an OffscreenCanvas.");
      }
      canvas = requestedCanvas;
      context = canvas.getContext("2d", { alpha: false });
      if (!context) throw new Error("Bass Rack could not create a 2D canvas context.");
      drawEmpty("Open the Bass Rack to analyze audio");
      const memory = estimatedMemoryBytes();
      self.postMessage({
        type: "bass-rack-worker-ready",
        memoryBytes: memory.total,
        canvasBackingBytes: memory.canvasBackingBytes,
      });
    } catch (error) {
      sendError(String(error?.message || error));
    }
    return;
  }

  if (message.type === "start") {
    stopCapture();
    try {
      if (!context || !canvas) throw new Error("Bass Rack canvas is not initialized.");
      if (typeof SharedArrayBuffer === "undefined" ||
          !(message.buffer instanceof SharedArrayBuffer)) {
        throw new TypeError("Bass Rack needs an isolated page with SharedArrayBuffer support.");
      }
      if (!Number.isFinite(message.sampleRateHz) ||
          message.sampleRateHz < 8000 || message.sampleRateHz > 192000) {
        throw new RangeError("Bass Rack sample rate is outside its supported range.");
      }
      if (message.channels !== 1 && message.channels !== 2) {
        throw new RangeError("Bass Rack channel count must be mono or stereo.");
      }
      sampleRateHz = message.sampleRateHz;
      channels = message.channels;
      consumer = new BassRackSnapshotConsumer(message.buffer);
      running = true;
      lastMeterPostMs = performance.now();
      analysisTimeSincePostMs = 0;
      drawEmpty("Collecting 2048 frames…");
      self.postMessage({
        type: "bass-rack-capture-started",
        sampleRateHz,
        channels,
        ...estimatedMemoryBytes(),
      });
      timer = setInterval(analyzeNewestWindow, DRAW_INTERVAL_MS);
    } catch (error) {
      stopCapture();
      sendError(String(error?.message || error));
    }
    return;
  }

  if (message.type === "stop") {
    stopCapture();
    if (canvas) drawEmpty("Open the Bass Rack to resume");
    self.postMessage({ type: "bass-rack-capture-stopped" });
    return;
  }

  if (message.type === "dispose") {
    stopCapture();
    context = null;
    canvas = null;
    self.close();
  }
};
