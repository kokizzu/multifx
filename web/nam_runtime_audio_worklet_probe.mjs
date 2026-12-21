const MODEL_PATH = "/third_party/NeuralAmpModelerCore/example_models/A2.nam";
const WASM_PATH = "/build/web-nam-runtime/nam_runtime.wasm";
const AUDIO_PATH = "/testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav";
const PROCESSOR_PATH = "/web/nam_runtime_audio_worklet_probe_processor.mjs";
const SAMPLE_RATE_HZ = 48000;
const BLOCK_FRAMES = 128;
const PREWARM_CALLS = 32;
const MEASURED_CALLS = 5000;
const EXPECTED_CALLS = PREWARM_CALLS + MEASURED_CALLS;
const localFetches = [];
const crossOriginFetches = [];
const resultNode = document.querySelector("#browser-test-result");
const reportNode = document.querySelector("#browser-test-report");

function watchFetch() {
  const original = window.fetch.bind(window);
  window.fetch = (input, options) => {
    const url = new URL(typeof input === "string" ? input : input.url, location.href);
    if (url.origin !== location.origin) {
      crossOriginFetches.push(url.href);
      return Promise.reject(new Error("Cross-origin fetch is blocked by the local probe."));
    }
    localFetches.push(url.pathname);
    return original(input, options);
  };
}

async function fetchLocal(path) {
  const response = await fetch(path, {
    cache: "no-store", credentials: "omit", redirect: "error",
  });
  if (!response.ok || response.url && new URL(response.url).origin !== location.origin) {
    throw new Error(`Could not read local fixture ${path}: HTTP ${response.status}.`);
  }
  return response.arrayBuffer();
}

function parseGuitarTechsPcm24(buffer) {
  const bytes = new DataView(buffer);
  if (bytes.byteLength < 44 || bytes.getUint32(0, false) !== 0x52494646 ||
      bytes.getUint32(8, false) !== 0x57415645) {
    throw new Error("The local Guitar-TECHS fixture is not a RIFF/WAVE file.");
  }
  let offset = 12;
  let format = null;
  let audioOffset = -1;
  let audioLength = 0;
  while (offset + 8 <= bytes.byteLength) {
    const id = String.fromCharCode(
      bytes.getUint8(offset), bytes.getUint8(offset + 1),
      bytes.getUint8(offset + 2), bytes.getUint8(offset + 3),
    );
    const length = bytes.getUint32(offset + 4, true);
    const start = offset + 8;
    if (start + length > bytes.byteLength) throw new Error("The local Guitar-TECHS WAV is truncated.");
    if (id === "fmt ") {
      if (length < 16) throw new Error("The local Guitar-TECHS WAV format chunk is too short.");
      format = {
        encoding: bytes.getUint16(start, true),
        channels: bytes.getUint16(start + 2, true),
        sampleRate: bytes.getUint32(start + 4, true),
        bitsPerSample: bytes.getUint16(start + 14, true),
      };
    } else if (id === "data") {
      audioOffset = start;
      audioLength = length;
    }
    offset = start + length + (length & 1);
  }
  if (!format || format.encoding !== 1 || format.channels !== 2 ||
      format.sampleRate !== SAMPLE_RATE_HZ || format.bitsPerSample !== 24 || audioOffset < 0) {
    throw new Error("Expected local stereo 24-bit PCM at 48 kHz.");
  }
  const frameCount = Math.floor(audioLength / 6);
  const expectedFrames = EXPECTED_CALLS * BLOCK_FRAMES;
  if (frameCount < expectedFrames) {
    throw new Error(`The local Guitar-TECHS DI has ${frameCount} frames; need ${expectedFrames}.`);
  }
  const samples = new Float32Array(expectedFrames * 2);
  let squareSum = 0;
  for (let frame = 0; frame < expectedFrames; frame += 1) {
    const frameOffset = audioOffset + frame * 6;
    for (let channel = 0; channel < 2; channel += 1) {
      const at = frameOffset + channel * 3;
      let raw = bytes.getUint8(at) | (bytes.getUint8(at + 1) << 8) |
        (bytes.getUint8(at + 2) << 16);
      if (raw & 0x800000) raw -= 0x1000000;
      const sample = raw / 0x800000;
      samples[frame * 2 + channel] = sample;
      squareSum += sample * sample;
    }
  }
  const rms = Math.sqrt(squareSum / samples.length);
  if (!Number.isFinite(rms) || rms < 1e-5) throw new Error("The local Guitar-TECHS DI is silent or invalid.");
  return { samples, rms, frames: expectedFrames };
}

function summarizeDurations(values, budgetMs) {
  const sorted = Array.from(values);
  if (sorted.length !== MEASURED_CALLS || sorted.some((value) => !Number.isFinite(value) || value < 0)) {
    throw new Error("AudioWorklet returned an invalid timing sample array.");
  }
  sorted.sort((left, right) => left - right);
  const percentile = (p) => sorted[Math.ceil(sorted.length * p) - 1];
  return {
    measuredCalls: sorted.length,
    p50Ms: percentile(0.5),
    p95Ms: percentile(0.95),
    p99Ms: percentile(0.99),
    maxMs: sorted[sorted.length - 1],
    p50BudgetPercent: percentile(0.5) / budgetMs * 100,
    p95BudgetPercent: percentile(0.95) / budgetMs * 100,
    p99BudgetPercent: percentile(0.99) / budgetMs * 100,
    maxBudgetPercent: sorted[sorted.length - 1] / budgetMs * 100,
    budgetExceedances: sorted.filter((value) => value > budgetMs).length,
  };
}

function summarizeRun(raw) {
  const budgetMs = raw.callbackBudgetMs;
  const namCall = summarizeDurations(raw.namCallDurationsMs, budgetMs);
  const firstHandle = summarizeDurations(raw.firstHandleDurationsMs, budgetMs);
  const secondHandle = raw.secondHandleDurationsMs
    ? summarizeDurations(raw.secondHandleDurationsMs, budgetMs) : null;
  const callback = summarizeDurations(raw.callbackDurationsMs, budgetMs);
  const outputSamplesExpected = MEASURED_CALLS * BLOCK_FRAMES * 2;
  if (raw.output?.nonFiniteSamples > 0) throw new Error(`${raw.mode} output contains non-finite samples.`);
  if (!raw.output || raw.output.finiteSamples !== outputSamplesExpected ||
      !Number.isFinite(raw.output.rms) || raw.output.peak < 1e-5) {
    throw new Error(`${raw.mode} output was not finite and audible.`);
  }
  if (raw.audioClock.callbacksObserved !== EXPECTED_CALLS || raw.totalCalls !== EXPECTED_CALLS ||
      raw.measuredCalls !== MEASURED_CALLS) {
    throw new Error(`${raw.mode} AudioWorklet probe did not complete all scheduled measurements.`);
  }
  if (raw.audioClock.inputBlocksWithoutChannels !== 0) {
    throw new Error(`${raw.mode} run observed AudioWorklet blocks without input channels.`);
  }
  return {
    mode: raw.mode,
    modelHandleCount: raw.modelHandleCount,
    sameLocalModelInBothHandles: raw.sameLocalModelInBothHandles,
    prewarmCalls: raw.prewarmCalls,
    totalCalls: raw.totalCalls,
    measuredCalls: raw.measuredCalls,
    callbackBudgetMs: budgetMs,
    namProcess: namCall,
    firstHandleCall: firstHandle,
    secondHandleCall: secondHandle,
    fullAudioWorkletCallback: callback,
    audioClock: {
      ...raw.audioClock,
      continuous: raw.audioClock.missedQuanta === 0 && raw.audioClock.currentFrameGaps === 0 &&
        raw.audioClock.nonMonotonicFrameCount === 0,
    },
    output: raw.output,
    memory: raw.memory,
    callbackBudgetExceedances: raw.callbackBudgetExceedances,
    namBudgetExceedances: raw.namBudgetExceedances,
  };
}

function messageReceiver(port) {
  const queued = new Map();
  const pending = new Map();
  let failure = null;
  port.onmessage = (event) => {
    const message = event.data ?? {};
    if (message.type === "probe-error") {
      failure = new Error(message.error || "NAM AudioWorklet probe failed.");
      for (const [type, waiters] of pending) {
        for (const waiter of waiters) waiter.reject(failure);
        pending.delete(type);
      }
      return;
    }
    const waiters = pending.get(message.type);
    if (waiters?.length) {
      waiters.shift().resolve(message);
      if (waiters.length === 0) pending.delete(message.type);
    } else {
      const messages = queued.get(message.type) ?? [];
      messages.push(message);
      queued.set(message.type, messages);
    }
  };
  return (type, timeoutMs = 30000) => {
    if (failure) return Promise.reject(failure);
    const messages = queued.get(type);
    if (messages?.length) return Promise.resolve(messages.shift());
    return new Promise((resolve, reject) => {
      const waiters = pending.get(type) ?? [];
      const waiter = {
        resolve: (message) => { clearTimeout(timer); resolve(message); },
        reject: (error) => { clearTimeout(timer); reject(error); },
      };
      const timer = setTimeout(() => {
        const current = pending.get(type) ?? [];
        const index = current.indexOf(waiter);
        if (index >= 0) current.splice(index, 1);
        reject(new Error(`Timed out waiting for AudioWorklet message: ${type}.`));
      }, timeoutMs);
      waiters.push(waiter);
      pending.set(type, waiters);
    });
  };
}

function createAudioBuffer(context, audio) {
  const paddingFrames = SAMPLE_RATE_HZ;
  const buffer = context.createBuffer(2, audio.frames + paddingFrames, SAMPLE_RATE_HZ);
  const left = buffer.getChannelData(0);
  const right = buffer.getChannelData(1);
  for (let frame = 0; frame < audio.frames; frame += 1) {
    left[frame] = audio.samples[frame * 2];
    right[frame] = audio.samples[frame * 2 + 1];
  }
  return buffer;
}

async function main() {
  watchFetch();
  resultNode.dataset.status = "running";
  resultNode.textContent = "Loading local NAM and Guitar-TECHS fixtures…";
  const [modelBuffer, wasmBinary, audioBuffer] = await Promise.all([
    fetchLocal(MODEL_PATH), fetchLocal(WASM_PATH), fetchLocal(AUDIO_PATH),
  ]);
  const audio = parseGuitarTechsPcm24(audioBuffer);
  const context = new AudioContext({ sampleRate: SAMPLE_RATE_HZ, latencyHint: "interactive" });
  let node = null;
  const sources = [];
  try {
    if (context.sampleRate !== SAMPLE_RATE_HZ) {
      throw new Error(`AudioContext opened at ${context.sampleRate} Hz, expected 48 kHz.`);
    }
    await context.audioWorklet.addModule(PROCESSOR_PATH);
    node = new AudioWorkletNode(context, "nam-runtime-audio-worklet-probe", {
      numberOfInputs: 1,
      numberOfOutputs: 1,
      channelCount: 2,
      channelCountMode: "explicit",
      outputChannelCount: [2],
      processorOptions: { wasmBinary, modelBuffer },
    });
    node.connect(context.destination);
    const waitForMessage = messageReceiver(node.port);
    node.addEventListener("processorerror", () => {
      resultNode.dataset.status = "failed";
      resultNode.textContent = "NAM AudioWorklet probe processor failed.";
    });
    resultNode.textContent = "Initializing the local NAM runtime inside AudioWorklet…";
    const ready = await waitForMessage("runtime-ready", 30000);
    const preparedBuffer = createAudioBuffer(context, audio);
    await context.resume();

    async function runMode(mode) {
      const startFrame = Math.ceil(
        (context.currentTime + 0.15) * SAMPLE_RATE_HZ / BLOCK_FRAMES,
      ) * BLOCK_FRAMES;
      const source = context.createBufferSource();
      sources.push(source);
      source.buffer = preparedBuffer;
      source.connect(node);
      const completedPromise = waitForMessage("run-complete", 45000);
      node.port.postMessage({ type: "start", mode, startFrame });
      source.start(startFrame / SAMPLE_RATE_HZ);
      const completed = await completedPromise;
      return summarizeRun(completed.run);
    }

    resultNode.textContent = "Playing local Guitar-TECHS DI through one NAM handle…";
    const singleModelBaseline = await runMode("single");
    resultNode.textContent = "Preparing two fresh independent handles for the same A2 model…";
    const pairReadyPromise = waitForMessage("pair-ready", 30000);
    node.port.postMessage({ type: "prepare-pair" });
    const pairReady = await pairReadyPromise;
    if (pairReady.handlesAreDistinct !== true) throw new Error("AudioWorklet pair handles were not distinct.");
    resultNode.textContent = "Playing the same local DI through two serial NAM handles…";
    const twoModelSerial = await runMode("pair");

    const disposedPromise = waitForMessage("disposed", 5000);
    node.port.postMessage({ type: "dispose" });
    const disposed = await disposedPromise;
    if (disposed.handlesDestroyed !== true || disposed.scratchFreed !== true) {
      throw new Error("AudioWorklet did not destroy every NAM handle and free its scratch buffers.");
    }
    const report = {
      passed: true,
      status: "passed",
      execution: "test-only AudioWorklet; independent tf_nam_* runtime handles; not the production chain",
      audioContext: {
        sampleRateHz: context.sampleRate,
        latencyHint: "interactive",
        physicalDeviceTested: false,
        inputDeviceUsed: false,
      },
      fixture: {
        model: MODEL_PATH,
        audio: AUDIO_PATH,
        inputFrames: audio.frames,
        inputRms: audio.rms,
      },
      runtimeReady: ready,
      pairReady,
      singleModelBaseline,
      twoModelSerial,
      sameLocalModelTwice: true,
      pairInputPolicy: "Each independent handle received a fresh copy of the same original Float32 block.",
      cleanup: { audioWorkletHandlesDestroyed: disposed.handlesDestroyed, scratchFreed: disposed.scratchFreed },
      browserNetwork: { localFetches, crossOriginFetches },
      limitations: [
        "This test-only processor invokes the standalone tf_nam_process C API in an AudioWorklet; it does not exercise the production tf_chain_process_nam route.",
        "The production browser chain still owns one NamAmpModel and one NAM stage per chain.",
        "Two handles use the same A2 fixture; unlike models, larger captures, and multi-stage effect-chain placement are not measured.",
        "AudioWorklet callback timings and currentFrame gaps are measured in HeadlessChrome with muted output, not on a physical audio device.",
      "AudioWorkletGlobalScope does not expose performance.now here; per-call timing uses Date.now and its observed resolution is reported, so sub-millisecond percentiles are not reliable.",
      ],
    };
    reportNode.textContent = JSON.stringify(report, null, 2);
    resultNode.dataset.status = "passed";
    resultNode.textContent = "NAM AudioWorklet single/two-handle probe passed.";
  } finally {
    for (const source of sources) {
      try { source.stop(); } catch { /* The source may already have ended. */ }
    }
    if (node) node.disconnect();
    if (context.state !== "closed") await context.close();
  }
}

main().catch((error) => {
  const report = {
    status: "failed",
    error: error instanceof Error ? error.message : String(error),
    localFetches,
    crossOriginFetches,
    AudioContextCalls: 1,
    getUserMediaCalls: 0,
  };
  reportNode.textContent = JSON.stringify(report, null, 2);
  resultNode.dataset.status = "failed";
  resultNode.textContent = "NAM AudioWorklet probe failed.";
});
