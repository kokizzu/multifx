const MAX_DOCUMENT_BYTES = 16 * 1024 * 1024;
const MODEL_MODULE_URL = new URL("/build/web-nam-runtime/nam_runtime.mjs", self.location.origin);
const WASM_DIRECTORY_URL = new URL("/build/web-nam-runtime/", self.location.origin);
const workerNetworkCalls = [];
const crossOriginNetworkCalls = [];

const originalFetch = self.fetch.bind(self);
self.fetch = (input, options) => {
  const url = new URL(typeof input === "string" ? input : input.url, self.location.href);
  if (url.origin !== self.location.origin) {
    crossOriginNetworkCalls.push(url.href);
    return Promise.reject(new Error("Cross-origin Worker network access is blocked by the probe."));
  }
  workerNetworkCalls.push(url.pathname);
  return originalFetch(input, options);
};

function errorDetails(module) {
  const code = Number(module._tf_nam_last_error_code());
  const messagePointer = module._tf_nam_last_error_message();
  const message = messagePointer ? module.UTF8ToString(messagePointer) : "";
  const messageBytes = new TextEncoder().encode(message).byteLength;
  if (messageBytes > 255) throw new Error(`C ABI error text exceeded its 255-byte bound: ${messageBytes}.`);
  return { code, message, messageBytes };
}

function createFromBytes(module, bytes, documentLength = bytes.byteLength) {
  const allocationSize = Math.max(1, bytes.byteLength);
  const pointer = module._malloc(allocationSize);
  if (!pointer) throw new Error(`WASM allocation failed for ${allocationSize} bytes.`);
  try {
    if (bytes.byteLength) module.HEAPU8.set(bytes, pointer);
    const handle = module._tf_nam_create_document(pointer, documentLength, 48000, 128);
    return { handle: Number(handle), error: handle ? null : errorDetails(module) };
  } finally {
    module._free(pointer);
  }
}

function expectRejected(module, label, bytes, length = bytes.byteLength) {
  const result = createFromBytes(module, bytes, length);
  if (result.handle) {
    module._tf_nam_destroy(result.handle);
    throw new Error(`${label} unexpectedly created a NAM model.`);
  }
  if (!result.error || result.error.code === 0) {
    throw new Error(`${label} did not return a bounded nonzero error code.`);
  }
  if (result.error.messageBytes > 255) {
    throw new Error(`${label} error exceeded the message bound.`);
  }
  return result.error;
}

async function loadRuntimeModule() {
  const { default: createNamRuntimeModule } = await import(MODEL_MODULE_URL.href);
  return createNamRuntimeModule({ locateFile: (path) => new URL(path, WASM_DIRECTORY_URL).href });
}

self.addEventListener("message", async (event) => {
  const payload = event.data ?? {};
  const loadStarted = performance.now();
  let module;
  let modelHandle = 0;
  let scratchPointer = 0;
  const cleanup = { modelDestroyed: false, scratchFreed: false };
  try {
    const modelBytes = new Uint8Array(payload.modelBuffer ?? new ArrayBuffer(0));
    const samples = new Float32Array(payload.samplesBuffer ?? new ArrayBuffer(0));
    if (!modelBytes.byteLength || modelBytes.byteLength > MAX_DOCUMENT_BYTES) {
      throw new Error("The valid local A2.nam fixture is empty or exceeds 16 MiB.");
    }
    if (payload.sampleRateHz !== 48000 || payload.blockFrames !== 128 || payload.measuredCalls !== 5000) {
      throw new Error("The browser probe must use 48 kHz, 128-frame blocks, and exactly 5,000 calls.");
    }
    const expectedSamples = (payload.measuredCalls + 32) * payload.blockFrames * 2;
    if (samples.length !== expectedSamples || !Number.isFinite(payload.inputRms) || payload.inputRms < 1e-5) {
      throw new Error("The local Guitar-TECHS DI fixture did not provide the expected finite stereo input.");
    }
    self.postMessage({ phase: "Initializing NAM WASM module in a Dedicated Worker" });
    const moduleStarted = performance.now();
    module = await loadRuntimeModule();
    const moduleInitMs = performance.now() - moduleStarted;
    const moduleMemoryBytesAtInit = module.HEAPU8.buffer.byteLength;
    self.postMessage({ phase: "Loading A2.nam and prewarming the Worker runtime" });
    const createStarted = performance.now();
    const valid = createFromBytes(module, modelBytes);
    modelHandle = valid.handle;
    const documentLoadMs = performance.now() - createStarted;
    if (!modelHandle) {
      throw new Error(`The vendored A2.nam fixture was rejected: ${valid.error?.message || "no C ABI error"}`);
    }
    const validModelError = errorDetails(module);
    if (validModelError.code !== 0) {
      throw new Error(`A2 model load left an error code ${validModelError.code}.`);
    }
    const memoryLowerBoundBytes = Number(module._tf_nam_memory_lower_bound_bytes(modelHandle));
    if (!Number.isFinite(memoryLowerBoundBytes) || memoryLowerBoundBytes <= 0) {
      throw new Error("The loaded model did not report a positive memory lower bound.");
    }
    const wasmMemoryBytesAfterCreate = module.HEAPU8.buffer.byteLength;
    scratchPointer = module._malloc(128 * 2 * Float32Array.BYTES_PER_ELEMENT);
    if (!scratchPointer) throw new Error("WASM could not allocate one 128-frame stereo callback buffer.");
    const scratchFloatOffset = scratchPointer >>> 2;
    const blockSamples = payload.blockFrames * 2;

    for (let call = 0; call < 32; call += 1) {
      const frameOffset = call * payload.blockFrames * 2;
      module.HEAPF32.set(samples.subarray(frameOffset, frameOffset + blockSamples), scratchFloatOffset);
      module._tf_nam_process(modelHandle, scratchPointer, payload.blockFrames, 2);
    }
    if (module._tf_nam_processing_failed(modelHandle)) {
      throw new Error("NAM processing failed during Worker prewarm.");
    }
    const totalLoadToReadyMs = performance.now() - loadStarted;

    const callbackBudgetMs = payload.blockFrames / payload.sampleRateHz * 1000;
    const durationsMs = new Float64Array(payload.measuredCalls);
    let outputPeak = 0;
    let outputSquareSum = 0;
    let outputSamples = 0;
    let nonFiniteOutputSamples = 0;
    for (let call = 0; call < payload.measuredCalls; call += 1) {
      const frameOffset = (call + 32) * payload.blockFrames * 2;
      const inputBlock = samples.subarray(frameOffset, frameOffset + blockSamples);
      const started = performance.now();
      module.HEAPF32.set(inputBlock, scratchFloatOffset);
      module._tf_nam_process(modelHandle, scratchPointer, payload.blockFrames, 2);
      durationsMs[call] = performance.now() - started;
      const output = module.HEAPF32.subarray(scratchFloatOffset, scratchFloatOffset + blockSamples);
      for (let index = 0; index < output.length; index += 1) {
        const sample = output[index];
        if (!Number.isFinite(sample)) {
          nonFiniteOutputSamples += 1;
          continue;
        }
        outputPeak = Math.max(outputPeak, Math.abs(sample));
        outputSquareSum += sample * sample;
        outputSamples += 1;
      }
    }
    if (module._tf_nam_processing_failed(modelHandle)) {
      throw new Error("NAM processing failed during the 5,000-call measurement.");
    }
    durationsMs.sort();
    const percentile = (p) => durationsMs[Math.ceil(durationsMs.length * p) - 1];
    const outputRms = outputSamples ? Math.sqrt(outputSquareSum / outputSamples) : 0;
    if (nonFiniteOutputSamples !== 0 || !Number.isFinite(outputRms) || outputPeak < 1e-5) {
      throw new Error(`NAM output was not finite and audible (peak ${outputPeak}, RMS ${outputRms}).`);
    }

    const malformedError = expectRejected(module, "malformed JSON", new TextEncoder().encode('{"version":'));
    const oneByte = new Uint8Array([0x7b]);
    const oversizedError = expectRejected(module, "oversized document", oneByte, MAX_DOCUMENT_BYTES + 1);
    const modelObject = JSON.parse(new TextDecoder().decode(modelBytes));
    modelObject.weights_hash = `nam-content-v1:${"0".repeat(64)}`;
    const alteredHash = new TextEncoder().encode(JSON.stringify(modelObject));
    const hashError = expectRejected(module, "mismatched weights_hash", alteredHash);
    if (!/hash/i.test(hashError.message)) {
      throw new Error(`Mismatched weights_hash was rejected without a hash-specific error: ${hashError.message}`);
    }

    module._tf_nam_destroy(modelHandle);
    modelHandle = 0;
    cleanup.modelDestroyed = true;
    module._free(scratchPointer);
    scratchPointer = 0;
    cleanup.scratchFreed = true;

    self.postMessage({ result: {
      status: "passed",
      execution: "Dedicated Worker; no AudioWorklet",
      moduleInitMs,
      documentLoadMs,
      totalLoadToReadyMs,
      totalProbeMs: performance.now() - loadStarted,
      prewarmCalls: 32,
      measuredCalls: payload.measuredCalls,
      blockFrames: payload.blockFrames,
      sampleRateHz: payload.sampleRateHz,
      callbackBudgetMs,
      timings: {
        p50Ms: percentile(0.5),
        p95Ms: percentile(0.95),
        maxMs: durationsMs[durationsMs.length - 1],
        p50BudgetPercent: percentile(0.5) / callbackBudgetMs * 100,
        p95BudgetPercent: percentile(0.95) / callbackBudgetMs * 100,
        maxBudgetPercent: durationsMs[durationsMs.length - 1] / callbackBudgetMs * 100,
        includesInputCopy: true,
        excludesMainThreadSchedulingAndAudioOutputCopy: true,
      },
      output: { peak: outputPeak, rms: outputRms, finiteSamples: outputSamples, nonFiniteSamples: nonFiniteOutputSamples },
      memory: {
        wasmLinearBytesAtModuleInit: moduleMemoryBytesAtInit,
        wasmLinearBytesAfterModelLoad: wasmMemoryBytesAfterCreate,
        wasmLinearBytesAfterMeasurementAndBoundsTests: module.HEAPU8.buffer.byteLength,
        namModelLowerBoundBytes: memoryLowerBoundBytes,
        wholeWorkerProcessMemory: "unavailable in the browser sandbox",
      },
      model: { path: "/third_party/NeuralAmpModelerCore/example_models/A2.nam", claimedWeightsHashPresent: false },
      rejectionTests: {
        malformedJson: { passed: true, errorCode: malformedError.code, errorMessageBytes: malformedError.messageBytes },
        oversizedDocument: { passed: true, errorCode: oversizedError.code, errorMessageBytes: oversizedError.messageBytes },
        mismatchedWeightsHash: { passed: true, errorCode: hashError.code, errorMessageBytes: hashError.messageBytes },
      },
      workerCleanup: cleanup,
      network: { sameOriginWorkerFetches: workerNetworkCalls, crossOriginCalls: crossOriginNetworkCalls },
      limitations: [
        "The tight loop estimates callback-budget use; it does not test browser scheduling deadlines.",
        "No live playback, audio-device integration, no-gap switching, or target-device performance was tested.",
      ],
    } });
  } catch (error) {
    self.postMessage({ result: {
      status: "failed",
      error: error instanceof Error ? error.message : String(error),
      network: { sameOriginWorkerFetches: workerNetworkCalls, crossOriginCalls: crossOriginNetworkCalls },
    } });
  } finally {
    if (module && modelHandle) module._tf_nam_destroy(modelHandle);
    if (module && scratchPointer) module._free(scratchPointer);
    self.close();
  }
});
