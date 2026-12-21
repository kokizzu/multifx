const resultNode = document.querySelector("#browser-test-result");
const reportNode = document.querySelector("#browser-test-report");
const modelPath = "/third_party/NeuralAmpModelerCore/example_models/A2.nam";
const audioPath = "/testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav";
const sampleRateHz = 48000;
const blockFrames = 128;
const measuredCalls = 5000;
const requiredFrames = measuredCalls * blockFrames + 32 * blockFrames;
const localNetworkCalls = [];
const crossOriginNetworkCalls = [];
const audioDeviceCalls = {
  getUserMedia: 0,
  enumerateDevices: 0,
  AudioContext: 0,
  webkitAudioContext: 0,
  AudioWorkletNode: 0,
};

function watchAudioDeviceApi() {
  const devices = navigator.mediaDevices;
  if (devices) {
    for (const method of ["getUserMedia", "enumerateDevices"]) {
      const original = devices[method];
      if (typeof original !== "function") continue;
      try {
        devices[method] = (..._args) => {
          audioDeviceCalls[method] += 1;
          return Promise.reject(new Error(`Forbidden probe audio-device call: ${method}`));
        };
      } catch {
        // The source-level and CSP checks still cover unavailable/non-writable APIs.
      }
    }
  }
  for (const name of ["AudioContext", "webkitAudioContext", "AudioWorkletNode"]) {
    const original = window[name];
    if (typeof original !== "function") continue;
    try {
      window[name] = new Proxy(original, {
        construct() {
          audioDeviceCalls[name] += 1;
          throw new Error(`Forbidden probe audio-device call: ${name}`);
        },
        apply() {
          audioDeviceCalls[name] += 1;
          throw new Error(`Forbidden probe audio-device call: ${name}`);
        },
      });
    } catch {
      // The probe never uses these constructors; leave non-writable browser APIs alone.
    }
  }
}

function watchFetch() {
  const originalFetch = window.fetch.bind(window);
  window.fetch = (input, options) => {
    const url = new URL(typeof input === "string" ? input : input.url, location.href);
    if (url.origin !== location.origin) {
      crossOriginNetworkCalls.push(url.href);
      return Promise.reject(new Error("Cross-origin network access is blocked by the probe."));
    }
    localNetworkCalls.push(url.pathname);
    return originalFetch(input, options);
  };
}

function parseGuitarTechsPcm24(buffer) {
  const bytes = new DataView(buffer);
  if (bytes.byteLength < 44 || bytes.getUint32(0, false) !== 0x52494646 ||
      bytes.getUint32(8, false) !== 0x57415645) {
    throw new Error("The local Guitar-TECHS file is not a RIFF/WAVE file.");
  }
  let offset = 12;
  let format = null;
  let audioOffset = -1;
  let audioLength = 0;
  while (offset + 8 <= bytes.byteLength) {
    const chunkId = String.fromCharCode(
      bytes.getUint8(offset), bytes.getUint8(offset + 1),
      bytes.getUint8(offset + 2), bytes.getUint8(offset + 3),
    );
    const chunkLength = bytes.getUint32(offset + 4, true);
    const start = offset + 8;
    if (start + chunkLength > bytes.byteLength) {
      throw new Error("The local Guitar-TECHS WAV has a truncated chunk.");
    }
    if (chunkId === "fmt ") {
      if (chunkLength < 16) throw new Error("The local Guitar-TECHS WAV format chunk is too short.");
      format = {
        encoding: bytes.getUint16(start, true),
        channels: bytes.getUint16(start + 2, true),
        sampleRate: bytes.getUint32(start + 4, true),
        bitsPerSample: bytes.getUint16(start + 14, true),
      };
    } else if (chunkId === "data") {
      audioOffset = start;
      audioLength = chunkLength;
    }
    offset = start + chunkLength + (chunkLength & 1);
  }
  if (!format || format.encoding !== 1 || format.channels !== 2 ||
      format.sampleRate !== sampleRateHz || format.bitsPerSample !== 24 || audioOffset < 0) {
    throw new Error("Expected local Guitar-TECHS stereo 24-bit PCM at 48 kHz.");
  }
  const frameCount = Math.floor(audioLength / 6);
  if (frameCount < requiredFrames) {
    throw new Error(`Local Guitar-TECHS DI is too short: ${frameCount} frames, need ${requiredFrames}.`);
  }
  const samples = new Float32Array(requiredFrames * 2);
  let squareSum = 0;
  for (let frame = 0; frame < requiredFrames; frame += 1) {
    const frameOffset = audioOffset + frame * 6;
    for (let channel = 0; channel < 2; channel += 1) {
      const sampleOffset = frameOffset + channel * 3;
      let raw = bytes.getUint8(sampleOffset) |
        (bytes.getUint8(sampleOffset + 1) << 8) |
        (bytes.getUint8(sampleOffset + 2) << 16);
      if (raw & 0x800000) raw -= 0x1000000;
      const sample = raw / 0x800000;
      samples[frame * 2 + channel] = sample;
      squareSum += sample * sample;
    }
  }
  const rms = Math.sqrt(squareSum / samples.length);
  if (!Number.isFinite(rms) || rms < 1e-5) {
    throw new Error("The local Guitar-TECHS DI fixture is silent or non-finite.");
  }
  return { samples, rms, frames: requiredFrames };
}

async function fetchLocal(path) {
  const response = await fetch(path, { cache: "no-store", credentials: "omit", redirect: "error" });
  if (!response.ok || response.url && new URL(response.url).origin !== location.origin) {
    throw new Error(`Could not read local test fixture ${path}: HTTP ${response.status}.`);
  }
  return response.arrayBuffer();
}

async function main() {
  watchAudioDeviceApi();
  watchFetch();
  const [modelBuffer, audioBuffer] = await Promise.all([
    fetchLocal(modelPath),
    fetchLocal(audioPath),
  ]);
  const audio = parseGuitarTechsPcm24(audioBuffer);
  const worker = new Worker("/web/nam_runtime_worker_probe_worker.mjs", { type: "module" });
  let finished = false;
  const report = await new Promise((resolve, reject) => {
    const timeout = setTimeout(() => reject(new Error("NAM Worker probe exceeded 120 seconds.")), 120000);
    worker.addEventListener("message", (event) => {
      const message = event.data ?? {};
      if (message.phase) {
        resultNode.textContent = message.phase;
        return;
      }
      if (message.result) {
        finished = true;
        clearTimeout(timeout);
        resolve(message.result);
      }
    });
    worker.addEventListener("error", (event) => {
      clearTimeout(timeout);
      reject(new Error(event.message || "NAM Worker probe failed."));
    }, { once: true });
    worker.postMessage({
      modelBuffer,
      samplesBuffer: audio.samples.buffer,
      inputRms: audio.rms,
      inputFrames: audio.frames,
      sampleRateHz,
      blockFrames,
      measuredCalls,
    }, [modelBuffer, audio.samples.buffer]);
  });
  worker.terminate();

  const finalReport = {
    ...report,
    fixture: {
      model: modelPath,
      prerecordedAudio: audioPath,
      inputFrames: audio.frames,
      inputRms: audio.rms,
    },
    browserNetwork: {
      crossOriginCalls: crossOriginNetworkCalls,
      sameOriginFixtureCalls: localNetworkCalls,
      csp: "connect-src 'self'",
    },
    audioDeviceCalls,
    workerCleanup: { workerMessageCleanup: report.workerCleanup, pageTerminatedWorker: true },
    claims: {
      livePlayback: false,
      noGapSwitching: false,
      targetDevicePerformance: false,
      wholeWorkerProcessMemory: "unavailable in the browser sandbox",
    },
  };
  const cleanupPassed = report.workerCleanup?.singleModelDestroyed === true &&
    report.workerCleanup?.pairedModelsDestroyed === 2 &&
    report.workerCleanup?.scratchFreed === true;
  const workerNetworkPassed = report.network?.crossOriginCalls?.length === 0;
  const passed = report.status === "passed" && crossOriginNetworkCalls.length === 0 &&
    workerNetworkPassed && cleanupPassed &&
    Object.values(audioDeviceCalls).every((count) => count === 0) && finished;
  finalReport.status = passed ? "passed" : "failed";
  finalReport.passed = passed;
  reportNode.textContent = JSON.stringify(finalReport, null, 2);
  resultNode.dataset.status = finalReport.status;
  resultNode.textContent = passed ? "NAM Dedicated Worker feasibility probe passed." : "NAM Dedicated Worker feasibility probe failed.";
}

main().catch((error) => {
  reportNode.textContent = JSON.stringify({
    status: "failed",
    error: error instanceof Error ? error.message : String(error),
    browserNetwork: { crossOriginCalls: crossOriginNetworkCalls, sameOriginFixtureCalls: localNetworkCalls },
    audioDeviceCalls,
  }, null, 2);
  resultNode.dataset.status = "failed";
  resultNode.textContent = "NAM Dedicated Worker feasibility probe failed.";
});
