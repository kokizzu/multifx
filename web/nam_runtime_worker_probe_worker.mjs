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

function summarizeDurations(durationsMs, callbackBudgetMs) {
  let processingBudgetExceedances = 0;
  for (const duration of durationsMs) {
    if (duration > callbackBudgetMs) processingBudgetExceedances += 1;
  }
  const ordered = Float64Array.from(durationsMs);
  ordered.sort();
  const percentile = (p) => ordered[Math.ceil(ordered.length * p) - 1];
  return {
    measuredBlocks: ordered.length,
    p50Ms: percentile(0.5),
    p95Ms: percentile(0.95),
    p99Ms: percentile(0.99),
    maxMs: ordered[ordered.length - 1],
    p50BudgetPercent: percentile(0.5) / callbackBudgetMs * 100,
    p95BudgetPercent: percentile(0.95) / callbackBudgetMs * 100,
    p99BudgetPercent: percentile(0.99) / callbackBudgetMs * 100,
    maxBudgetPercent: ordered[ordered.length - 1] / callbackBudgetMs * 100,
    processingBudgetExceedances,
    actualAudioDeadlineMisses: "not measured; the probe runs in a Dedicated Worker, not an AudioWorklet",
  };
}

function inspectOutput(module, scratchFloatOffset, blockSamples) {
  const output = module.HEAPF32.subarray(
    scratchFloatOffset, scratchFloatOffset + blockSamples,
  );
  let peak = 0;
  let squareSum = 0;
  let nonFiniteSamples = 0;
  for (const sample of output) {
    if (!Number.isFinite(sample)) {
      nonFiniteSamples += 1;
      continue;
    }
    peak = Math.max(peak, Math.abs(sample));
    squareSum += sample * sample;
  }
  return {
    peak,
    rms: output.length > nonFiniteSamples
      ? Math.sqrt(squareSum / (output.length - nonFiniteSamples)) : 0,
    finiteSamples: output.length - nonFiniteSamples,
    nonFiniteSamples,
  };
}

self.addEventListener("message", async (event) => {
  const payload = event.data ?? {};
  const loadStarted = performance.now();
  let module;
  let modelHandle = 0;
  let pairFirstHandle = 0;
  let pairSecondHandle = 0;
  let scratchPointer = 0;
  const cleanup = {
    singleModelDestroyed: false,
    pairedModelsDestroyed: 0,
    scratchFreed: false,
  };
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
    self.postMessage({ phase: "Loading and measuring one A2.nam baseline" });
    const singleLoadStarted = performance.now();
    const single = createFromBytes(module, modelBytes);
    modelHandle = single.handle;
    const singleDocumentLoadMs = performance.now() - singleLoadStarted;
    if (!modelHandle) {
      throw new Error(`The vendored A2.nam fixture was rejected: ${single.error?.message || "no C ABI error"}`);
    }
    const singleModelError = errorDetails(module);
    if (singleModelError.code !== 0) {
      throw new Error(`A2 single-model load left an error code ${singleModelError.code}.`);
    }
    const singleMemoryLowerBoundBytes = Number(module._tf_nam_memory_lower_bound_bytes(modelHandle));
    if (!Number.isFinite(singleMemoryLowerBoundBytes) || singleMemoryLowerBoundBytes <= 0) {
      throw new Error("The single loaded model did not report a positive memory lower bound.");
    }
    const wasmMemoryBytesAfterSingleLoad = module.HEAPU8.buffer.byteLength;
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
      throw new Error("Single-model NAM processing failed during Worker prewarm.");
    }
    const singleLoadAndPrewarmMs = performance.now() - singleLoadStarted;
    const callbackBudgetMs = payload.blockFrames / payload.sampleRateHz * 1000;
    const singleDurationsMs = new Float64Array(payload.measuredCalls);
    let singleOutput = null;
    for (let call = 0; call < payload.measuredCalls; call += 1) {
      const frameOffset = (call + 32) * payload.blockFrames * 2;
      const inputBlock = samples.subarray(frameOffset, frameOffset + blockSamples);
      const started = performance.now();
      module.HEAPF32.set(inputBlock, scratchFloatOffset);
      module._tf_nam_process(modelHandle, scratchPointer, payload.blockFrames, 2);
      singleDurationsMs[call] = performance.now() - started;
      singleOutput = inspectOutput(module, scratchFloatOffset, blockSamples);
    }
    if (module._tf_nam_processing_failed(modelHandle)) {
      throw new Error("Single-model NAM processing failed during the 5,000-call measurement.");
    }
    if (!singleOutput || singleOutput.nonFiniteSamples !== 0 || !Number.isFinite(singleOutput.rms) || singleOutput.peak < 1e-5) {
      throw new Error(`Single-model NAM output was not finite and audible (peak ${singleOutput?.peak}, RMS ${singleOutput?.rms}).`);
    }
    const singleModelTimings = summarizeDurations(singleDurationsMs, callbackBudgetMs);

    module._tf_nam_destroy(modelHandle);
    modelHandle = 0;
    cleanup.singleModelDestroyed = true;
    const wasmMemoryBytesAfterSingleDestroy = module.HEAPU8.buffer.byteLength;

    self.postMessage({ phase: "Loading two independent A2.nam handles and measuring serial processing" });
    const pairLoadStarted = performance.now();
    const first = createFromBytes(module, modelBytes);
    pairFirstHandle = first.handle;
    if (!pairFirstHandle) {
      throw new Error(`The first paired A2 handle was rejected: ${first.error?.message || "no C ABI error"}`);
    }
    const wasmMemoryBytesAfterFirstPairLoad = module.HEAPU8.buffer.byteLength;
    const firstPairMemoryLowerBoundBytes = Number(module._tf_nam_memory_lower_bound_bytes(pairFirstHandle));
    const second = createFromBytes(module, modelBytes);
    pairSecondHandle = second.handle;
    const pairDocumentLoadMs = performance.now() - pairLoadStarted;
    if (!pairSecondHandle) {
      throw new Error(`The second paired A2 handle was rejected: ${second.error?.message || "no C ABI error"}`);
    }
    if (pairFirstHandle === pairSecondHandle) {
      throw new Error("The C ABI returned the same pointer for two supposedly independent NAM handles.");
    }
    const wasmMemoryBytesAfterBothPairLoads = module.HEAPU8.buffer.byteLength;
    const secondPairMemoryLowerBoundBytes = Number(module._tf_nam_memory_lower_bound_bytes(pairSecondHandle));
    if (![firstPairMemoryLowerBoundBytes, secondPairMemoryLowerBoundBytes].every(
      (value) => Number.isFinite(value) && value > 0,
    )) {
      throw new Error("One paired model did not report a positive memory lower bound.");
    }
    if (errorDetails(module).code !== 0) {
      throw new Error("Paired A2 model loading left a nonzero C ABI error.");
    }

    for (let call = 0; call < 32; call += 1) {
      const frameOffset = call * payload.blockFrames * 2;
      module.HEAPF32.set(samples.subarray(frameOffset, frameOffset + blockSamples), scratchFloatOffset);
      module._tf_nam_process(pairFirstHandle, scratchPointer, payload.blockFrames, 2);
      module._tf_nam_process(pairSecondHandle, scratchPointer, payload.blockFrames, 2);
    }
    if (module._tf_nam_processing_failed(pairFirstHandle) || module._tf_nam_processing_failed(pairSecondHandle)) {
      throw new Error("Paired NAM processing failed during Worker prewarm.");
    }
    const pairLoadAndPrewarmMs = performance.now() - pairLoadStarted;

    const pairDurationsMs = new Float64Array(payload.measuredCalls);
    let pairOutput = null;
    for (let call = 0; call < payload.measuredCalls; call += 1) {
      const frameOffset = (call + 32) * payload.blockFrames * 2;
      const inputBlock = samples.subarray(frameOffset, frameOffset + blockSamples);
      const started = performance.now();
      module.HEAPF32.set(inputBlock, scratchFloatOffset);
      module._tf_nam_process(pairFirstHandle, scratchPointer, payload.blockFrames, 2);
      module._tf_nam_process(pairSecondHandle, scratchPointer, payload.blockFrames, 2);
      pairDurationsMs[call] = performance.now() - started;
      pairOutput = inspectOutput(module, scratchFloatOffset, blockSamples);
    }
    if (module._tf_nam_processing_failed(pairFirstHandle) || module._tf_nam_processing_failed(pairSecondHandle)) {
      throw new Error("Paired NAM processing failed during the 5,000-call measurement.");
    }
    if (!pairOutput || pairOutput.nonFiniteSamples !== 0 || !Number.isFinite(pairOutput.rms) || pairOutput.peak < 1e-5) {
      throw new Error(`Paired NAM output was not finite and audible (peak ${pairOutput?.peak}, RMS ${pairOutput?.rms}).`);
    }
    const twoModelTimings = summarizeDurations(pairDurationsMs, callbackBudgetMs);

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

    module._tf_nam_destroy(pairFirstHandle);
    pairFirstHandle = 0;
    cleanup.pairedModelsDestroyed += 1;
    module._tf_nam_destroy(pairSecondHandle);
    pairSecondHandle = 0;
    cleanup.pairedModelsDestroyed += 1;
    module._free(scratchPointer);
    scratchPointer = 0;
    cleanup.scratchFreed = true;

    self.postMessage({ result: {
      status: "passed",
      execution: "Dedicated Worker; no AudioWorklet",
      moduleInitMs,
      singleDocumentLoadMs,
      singleLoadAndPrewarmMs,
      pairDocumentLoadMs,
      pairLoadAndPrewarmMs,
      totalProbeMs: performance.now() - loadStarted,
      prewarmCalls: 32,
      measuredCalls: payload.measuredCalls,
      blockFrames: payload.blockFrames,
      sampleRateHz: payload.sampleRateHz,
      callbackBudgetMs,
      singleModelBaseline: {
        modelHandleCount: 1,
        timings: singleModelTimings,
        output: singleOutput,
      },
      twoModelSerial: {
        modelHandleCount: 2,
        handlesAreDistinct: true,
        bothHandlesUseSameLocalModel: true,
        processingOrder: "copy input once; A2 handle 1 in place; A2 handle 2 in place",
        timings: twoModelTimings,
        output: pairOutput,
      },
      memory: {
        wasmLinearBytesAtModuleInit: moduleMemoryBytesAtInit,
        wasmLinearBytesAfterSingleModelLoad: wasmMemoryBytesAfterSingleLoad,
        wasmLinearBytesAfterSingleModelDestroy: wasmMemoryBytesAfterSingleDestroy,
        wasmLinearBytesAfterFirstPairedModelLoad: wasmMemoryBytesAfterFirstPairLoad,
        wasmLinearBytesAfterBothPairedModelLoads: wasmMemoryBytesAfterBothPairLoads,
        wasmLinearBytesAfterMeasurementAndBoundsTests: module.HEAPU8.buffer.byteLength,
        singleModelLowerBoundBytes: singleMemoryLowerBoundBytes,
        firstPairedModelLowerBoundBytes: firstPairMemoryLowerBoundBytes,
        secondPairedModelLowerBoundBytes: secondPairMemoryLowerBoundBytes,
        pairedModelLowerBoundSumBytes: firstPairMemoryLowerBoundBytes + secondPairMemoryLowerBoundBytes,
        wholeWorkerProcessMemory: "unavailable in the browser sandbox",
      },
      model: {
        path: "/third_party/NeuralAmpModelerCore/example_models/A2.nam",
        claimedWeightsHashPresent: false,
        pairedHandlesUseSameModel: true,
        distinctModelPairCapability: "not measured; both runtime handles load the same local fixture",
      },
      rejectionTests: {
        malformedJson: { passed: true, errorCode: malformedError.code, errorMessageBytes: malformedError.messageBytes },
        oversizedDocument: { passed: true, errorCode: oversizedError.code, errorMessageBytes: oversizedError.messageBytes },
        mismatchedWeightsHash: { passed: true, errorCode: hashError.code, errorMessageBytes: hashError.messageBytes },
      },
      workerCleanup: cleanup,
      network: { sameOriginWorkerFetches: workerNetworkCalls, crossOriginCalls: crossOriginNetworkCalls },
      limitations: [
        "The timing interval includes input copy and NAM processing, but excludes output inspection, worker scheduling gaps, and audio output transfer.",
        "Processing-budget exceedances are synchronous elapsed intervals, not observed AudioWorklet deadline misses.",
        "Both handles load the same A2 fixture; this does not measure unlike models, varied model sizes, or simultaneous effect-chain placement.",
        "The probe runs in a Dedicated Worker and does not test the production AudioWorklet, actual browser scheduling deadlines, or gapless switching.",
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
    if (module && pairFirstHandle) module._tf_nam_destroy(pairFirstHandle);
    if (module && pairSecondHandle) module._tf_nam_destroy(pairSecondHandle);
    if (module && scratchPointer) module._free(scratchPointer);
    self.close();
  }
});
