const resultNode = document.querySelector("#browser-test-result");
const reportNode = document.querySelector("#browser-test-report");
const modelPath = "/third_party/NeuralAmpModelerCore/example_models/A2.nam";
const audioPath = "/testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav";
const wasmModulePath = "/build/web/tabletfx_wasm.js";
const sampleRateHz = 48000;
const blockFrames = 128;
const measuredCalls = 5000;
const prewarmCalls = 32;
const maxDocumentBytes = 16 * 1024 * 1024;
const blockSamples = blockFrames * 2;
const callbackBudgetMs = blockFrames / sampleRateHz * 1000;
const transitionCommands = new Map([
  [500, 0], [504, 1],
  [2000, 0], [2004, 1],
  [4000, 0], [4004, 1],
]);
const observedRequests = [];
const rejectedCrossOriginRequests = [];
const audioDeviceCalls = {
  getUserMedia: 0,
  enumerateDevices: 0,
  AudioContext: 0,
  webkitAudioContext: 0,
  AudioWorkletNode: 0,
};
const report = {
  status: "running",
  execution: "main-thread test of the production WasmChain C API; no AudioWorklet",
  claims: {
    livePlayback: false,
    browserAudioScheduling: false,
    wholeAppPresetGraphSwitching: false,
    targetDevicePerformance: false,
    wholeProcessMemory: "unavailable in the browser sandbox",
  },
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
          return Promise.reject(new Error(`Forbidden audio-device call: ${method}`));
        };
      } catch {
        // The test never calls these APIs; CSP and source inspection remain in force.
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
          throw new Error(`Forbidden audio-device API use: ${name}`);
        },
        apply() {
          audioDeviceCalls[name] += 1;
          throw new Error(`Forbidden audio-device API use: ${name}`);
        },
      });
    } catch {
      // The test never constructs audio APIs, even if a browser makes one non-writable.
    }
  }
}

function watchNetwork() {
  const originalFetch = window.fetch.bind(window);
  window.fetch = (input, options) => {
    const url = new URL(typeof input === "string" ? input : input.url, location.href);
    if (url.origin !== location.origin) {
      rejectedCrossOriginRequests.push(url.href);
      return Promise.reject(new Error("Cross-origin requests are forbidden in this test."));
    }
    observedRequests.push({ method: "fetch", path: url.pathname });
    return originalFetch(input, options);
  };

  const originalXhrOpen = XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open = function (method, target, ...rest) {
    const url = new URL(target, location.href);
    if (url.origin !== location.origin) {
      rejectedCrossOriginRequests.push(url.href);
      throw new Error("Cross-origin requests are forbidden in this test.");
    }
    observedRequests.push({ method: "XMLHttpRequest", path: url.pathname });
    return originalXhrOpen.call(this, method, target, ...rest);
  };
}

function parseGuitarTechsPcm24(buffer, requiredFrames) {
  const bytes = new DataView(buffer);
  if (bytes.byteLength < 44 || bytes.getUint32(0, false) !== 0x52494646 ||
      bytes.getUint32(8, false) !== 0x57415645) {
    throw new Error("The local Guitar-TECHS asset is not a RIFF/WAVE file.");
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
      throw new Error("The local Guitar-TECHS WAV contains a truncated chunk.");
    }
    if (chunkId === "fmt ") {
      if (chunkLength < 16) throw new Error("The local WAV format chunk is too short.");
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
    throw new Error("Expected local stereo, 24-bit PCM at 48 kHz.");
  }
  const availableFrames = Math.floor(audioLength / 6);
  if (availableFrames < requiredFrames) {
    throw new Error(`The local WAV has ${availableFrames} frames; ${requiredFrames} are required.`);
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
    throw new Error("The local Guitar-TECHS DI input is silent or non-finite.");
  }
  return { samples, rms, frames: requiredFrames };
}

async function fetchLocal(path) {
  const response = await fetch(path, {
    cache: "no-store",
    credentials: "omit",
    redirect: "error",
  });
  if (!response.ok || (response.url && new URL(response.url).origin !== location.origin)) {
    throw new Error(`Could not read local fixture ${path}: HTTP ${response.status}.`);
  }
  return response.arrayBuffer();
}

function errorDetails(module, chain) {
  const pointer = Number(module._tf_chain_nam_last_error_message(chain));
  const message = pointer ? module.UTF8ToString(pointer) : "";
  const messageBytes = new TextEncoder().encode(message).byteLength;
  if (messageBytes > 255) {
    throw new Error(`The bounded NAM C API error message exceeded 255 bytes (${messageBytes}).`);
  }
  return { message, messageBytes };
}

function loadDocument(module, chain, bytes, declaredLength = bytes.byteLength) {
  const pointer = module._malloc(Math.max(1, bytes.byteLength));
  if (!pointer) throw new Error(`WASM could not allocate ${Math.max(1, bytes.byteLength)} document bytes.`);
  try {
    if (bytes.byteLength) module.HEAPU8.set(bytes, pointer);
    const accepted = Number(module._tf_chain_load_nam_document(chain, pointer, declaredLength)) === 1;
    return { accepted, error: accepted ? null : errorDetails(module, chain) };
  } finally {
    module._free(pointer);
  }
}

function loadNamSlotDocument(module, chain, slotIndex, bytes) {
  const documentPointer = module._malloc(Math.max(1, bytes.byteLength));
  const options = new Float32Array([
    0, 0, 0, 0, 0, 0, 0, 80, 0, 8000,
    250, 0, 1, 3000, 0, 1, 0, 100, 0,
  ]);
  const optionsPointer = module._malloc(options.byteLength);
  if (!documentPointer || !optionsPointer) {
    if (documentPointer) module._free(documentPointer);
    if (optionsPointer) module._free(optionsPointer);
    throw new Error("WASM could not allocate NAM slot import buffers.");
  }
  try {
    module.HEAPU8.set(bytes, documentPointer);
    module.HEAPF32.set(options, optionsPointer >>> 2);
    const accepted = Number(module._tf_chain_load_nam_slot_document_with_post_processing(
      chain, slotIndex, documentPointer, bytes.byteLength,
      optionsPointer, options.length, 0, 0, 0,
    )) === 1;
    return { accepted, error: accepted ? null : errorDetails(module, chain) };
  } finally {
    module._free(optionsPointer);
    module._free(documentPointer);
  }
}

function rms(values) {
  let sum = 0;
  for (const value of values) sum += value * value;
  return values.length ? Math.sqrt(sum / values.length) : 0;
}

function percentiles(values) {
  const sorted = Array.from(values).sort((a, b) => a - b);
  const at = (p) => sorted[Math.ceil(sorted.length * p) - 1];
  const p50 = at(0.5);
  const p95 = at(0.95);
  const max = sorted[sorted.length - 1];
  return {
    p50Ms: p50,
    p95Ms: p95,
    maxMs: max,
    p50BudgetPercent: p50 / callbackBudgetMs * 100,
    p95BudgetPercent: p95 / callbackBudgetMs * 100,
    maxBudgetPercent: max / callbackBudgetMs * 100,
    budgetMs: callbackBudgetMs,
    inputCopyIncluded: false,
    outputCopyIncluded: false,
  };
}

function resourceAudit() {
  const externalResources = performance.getEntriesByType("resource")
    .map((entry) => entry.name)
    .filter((name) => {
      try { return new URL(name, location.href).origin !== location.origin; }
      catch { return true; }
    });
  return {
    csp: "connect-src 'self'; default-src 'none'",
    sameOriginFetches: observedRequests,
    crossOriginFetchAttempts: rejectedCrossOriginRequests,
    crossOriginResourceEntries: externalResources,
    noOffOriginNetwork: rejectedCrossOriginRequests.length === 0 && externalResources.length === 0,
  };
}

async function main() {
  let module;
  let chain = 0;
  let cleanup = { chainDestroyed: false };
  watchAudioDeviceApi();
  watchNetwork();

  try {
    const requiredFrames = (prewarmCalls + measuredCalls + 8) * blockFrames;
    const [modelBuffer, audioBuffer] = await Promise.all([
      fetchLocal(modelPath),
      fetchLocal(audioPath),
    ]);
    const modelBytes = new Uint8Array(modelBuffer);
    const audio = parseGuitarTechsPcm24(audioBuffer, requiredFrames);
    const modelObject = JSON.parse(new TextDecoder().decode(modelBytes));
    const claimedWeightsHashPresent = Object.prototype.hasOwnProperty.call(modelObject, "weights_hash") &&
      modelObject.weights_hash !== null;

    const moduleStarted = performance.now();
    const { default: createWasmModule } = await import(wasmModulePath);
    module = await createWasmModule({ noInitialRun: true });
    report.moduleInitMs = performance.now() - moduleStarted;
    const wasmMemoryAtModuleInitBytes = module.HEAPU8.buffer.byteLength;
    const requiredMultiNamExports = [
      "_tf_chain_load_nam_slot_document_with_post_processing",
      "_tf_chain_set_nam_slot_enabled",
      "_tf_chain_nam_slot_memory_lower_bound_bytes",
      "_tf_chain_active_nam_slot_count",
      "_tf_chain_nam_slot_is_loaded",
      "_tf_chain_nam_slot_is_enabled",
      "_tf_chain_set_nam_slot_input_compensation_db",
      "_tf_chain_set_nam_slot_tone_tilt_gain_db",
      "_tf_chain_set_nam_slot_post_processing",
      "_tf_chain_nam_slot_post_processing_transition_frames",
      "_tf_chain_nam_slot_slimmable_quality_applied",
    ];
    const missingMultiNamExports = requiredMultiNamExports.filter((name) =>
      typeof module[name] !== "function");
    if (missingMultiNamExports.length > 0) {
      throw new Error(`Production WasmChain does not expose the bounded multi-NAM slot API: ${missingMultiNamExports.join(", ")}.`);
    }

    const chainCreateStarted = performance.now();
    chain = module._tf_chain_create(sampleRateHz, 2, blockFrames);
    if (!chain) throw new Error("The production WasmChain C API could not create a stereo chain.");
    report.chainCreateMs = performance.now() - chainCreateStarted;
    const inputOffset = Number(module._tf_chain_input_buffer(chain)) >>> 2;
    const outputOffset = Number(module._tf_chain_output_buffer(chain)) >>> 2;
    if (!inputOffset || !outputOffset) throw new Error("The chain did not expose valid PCM buffers.");

    const modelLoadStarted = performance.now();
    const loaded = loadDocument(module, chain, modelBytes);
    report.modelLoadMs = performance.now() - modelLoadStarted;
    if (!loaded.accepted) {
      throw new Error(`The vendored A2.nam model was rejected: ${loaded.error?.message || "no error message"}`);
    }
    const modelMemoryLowerBoundBytes = Number(module._tf_chain_nam_memory_lower_bound_bytes(chain));
    if (!Number.isFinite(modelMemoryLowerBoundBytes) || modelMemoryLowerBoundBytes <= 0) {
      throw new Error("The production chain did not report a positive NAM model memory lower bound.");
    }
    const wasmMemoryAfterModelLoadBytes = module.HEAPU8.buffer.byteLength;

    const runBlock = (audioBlockIndex, enabled = null, target = null, targetOffset = 0) => {
      const inputOffsetSamples = audioBlockIndex * blockSamples;
      const input = audio.samples.subarray(inputOffsetSamples, inputOffsetSamples + blockSamples);
      module.HEAPF32.set(input, inputOffset);
      const started = performance.now();
      if (enabled !== null && Number(module._tf_chain_set_nam_enabled(chain, enabled)) !== 1) {
        throw new Error(`The chain rejected NAM enabled=${enabled}.`);
      }
      if (Number(module._tf_chain_begin(chain, blockFrames)) !== blockFrames) {
        throw new Error("The production chain rejected a 128-frame block.");
      }
      module._tf_chain_finish(chain, blockFrames);
      const namStarted = performance.now();
      module._tf_chain_process_nam(chain);
      const namElapsedMs = performance.now() - namStarted;
      const elapsedMs = performance.now() - started;
      const output = module.HEAPF32.subarray(outputOffset, outputOffset + blockSamples);
      if (target) target.set(output, targetOffset);
      return { elapsedMs, namElapsedMs, input, output };
    };

    const prewarmStarted = performance.now();
    let firstActiveDifferenceRms = 0;
    for (let call = 0; call < prewarmCalls; call += 1) {
      const block = runBlock(call, call === 0 ? 1 : null);
      if (call === prewarmCalls - 1) {
        let differenceSquares = 0;
        for (let index = 0; index < blockSamples; index += 1) {
          const difference = block.output[index] - block.input[index];
          differenceSquares += difference * difference;
        }
        firstActiveDifferenceRms = Math.sqrt(differenceSquares / blockSamples);
      }
    }
    report.prewarmMs = performance.now() - prewarmStarted;
    report.loadToReadyMs = performance.now() - moduleStarted;
    const wasmMemoryAfterPrewarmBytes = module.HEAPU8.buffer.byteLength;

    const measuredOutput = new Float32Array(measuredCalls * blockSamples);
    const durationsMs = new Float64Array(measuredCalls);
    const namStageDurationsMs = new Float64Array(measuredCalls);
    const toggleEvents = [];
    for (let call = 0; call < measuredCalls; call += 1) {
      const targetEnabled = transitionCommands.get(call);
      const block = runBlock(
        prewarmCalls + call,
        targetEnabled === undefined ? null : targetEnabled,
        measuredOutput,
        call * blockSamples,
      );
      durationsMs[call] = block.elapsedMs;
      namStageDurationsMs[call] = block.namElapsedMs;
      if (targetEnabled !== undefined) {
        toggleEvents.push({
          block: call,
          enabled: targetEnabled === 1,
          inputRms: rms(block.input),
        });
      }
    }

    let finiteOutputSamples = 0;
    let nonFiniteOutputSamples = 0;
    let nonZeroOutputSamples = 0;
    let outputPeak = 0;
    let outputSquareSum = 0;
    let maximumAdjacentSampleStep = 0;
    let zeroOutputBlocks = 0;
    for (let frame = 0; frame < measuredCalls * blockFrames; frame += 1) {
      for (let channel = 0; channel < 2; channel += 1) {
        const sampleIndex = frame * 2 + channel;
        const sample = measuredOutput[sampleIndex];
        if (!Number.isFinite(sample)) {
          nonFiniteOutputSamples += 1;
          continue;
        }
        finiteOutputSamples += 1;
        if (sample !== 0) nonZeroOutputSamples += 1;
        outputPeak = Math.max(outputPeak, Math.abs(sample));
        outputSquareSum += sample * sample;
        if (frame > 0) {
          maximumAdjacentSampleStep = Math.max(
            maximumAdjacentSampleStep,
            Math.abs(sample - measuredOutput[sampleIndex - 2]),
          );
        }
      }
    }
    const outputRms = finiteOutputSamples ? Math.sqrt(outputSquareSum / finiteOutputSamples) : 0;
    for (let block = 0; block < measuredCalls; block += 1) {
      const offset = block * blockSamples;
      const outputBlock = measuredOutput.subarray(offset, offset + blockSamples);
      const value = rms(outputBlock);
      if (value < 1e-8) zeroOutputBlocks += 1;
    }
    if (nonFiniteOutputSamples !== 0 || !Number.isFinite(outputRms) || outputPeak < 1e-5 ||
        nonZeroOutputSamples === 0 || firstActiveDifferenceRms < 1e-6) {
      throw new Error(`NAM output failed finite/audible checks (peak=${outputPeak}, rms=${outputRms}, first active-vs-dry difference=${firstActiveDifferenceRms}).`);
    }

    const transitionWindows = toggleEvents.map((event) => {
      const startBlock = Math.max(0, event.block - 1);
      const endBlock = Math.min(measuredCalls, event.block + 3);
      const output = measuredOutput.subarray(startBlock * blockSamples, endBlock * blockSamples);
      let maxStep = 0;
      for (let frame = 1; frame < (endBlock - startBlock) * blockFrames; frame += 1) {
        maxStep = Math.max(
          maxStep,
          Math.abs(output[frame * 2] - output[(frame - 1) * 2]),
          Math.abs(output[frame * 2 + 1] - output[(frame - 1) * 2 + 1]),
        );
      }
      const transitionBlocks = [];
      for (let block = startBlock; block < endBlock; block += 1) {
        const inputOffset = (prewarmCalls + block) * blockSamples;
        const outputOffset = block * blockSamples;
        const inputBlock = audio.samples.subarray(inputOffset, inputOffset + blockSamples);
        const outputBlock = measuredOutput.subarray(outputOffset, outputOffset + blockSamples);
        transitionBlocks.push({
          block,
          inputRms: rms(inputBlock),
          outputRms: rms(outputBlock),
        });
      }
      const inputRms = Math.sqrt(transitionBlocks.reduce(
        (sum, block) => sum + block.inputRms * block.inputRms * blockSamples,
        0,
      ) / (transitionBlocks.length * blockSamples));
      const outputRms = rms(output);
      const silentAudibleBlocks = transitionBlocks.filter((block) =>
        block.inputRms > 1e-4 && block.outputRms < 1e-7).length;
      return {
        ...event,
        measuredWindowBlocks: endBlock - startBlock,
        inputWindowRms: inputRms,
        outputWindowRms: outputRms,
        transitionBlocks,
        maximumAdjacentSampleStep: maxStep,
        silentAudibleBlocks,
        silentWindowWithAudibleInput: silentAudibleBlocks > 0,
      };
    });
    const silentTransitionWindows = transitionWindows.filter((window) => window.silentWindowWithAudibleInput).length;
    if (silentTransitionWindows > 0) {
      throw new Error(`${silentTransitionWindows} NAM toggle windows went silent while the input was audible.`);
    }

    const modelMemoryBeforeRejectionsBytes = Number(module._tf_chain_nam_memory_lower_bound_bytes(chain));
    const rejectionInputs = [
      {
        label: "malformed JSON",
        bytes: new TextEncoder().encode('{"version":'),
      },
      {
        label: "oversized document",
        // The C API must reject the declared length before reading the one-byte buffer.
        bytes: new Uint8Array([0x7b]),
        declaredLength: maxDocumentBytes + 1,
      },
      {
        label: "mismatched weights_hash",
        bytes: (() => {
          const altered = { ...modelObject, weights_hash: `nam-content-v1:${"0".repeat(64)}` };
          return new TextEncoder().encode(JSON.stringify(altered));
        })(),
      },
    ];
    const rejectionResults = [];
    for (let index = 0; index < rejectionInputs.length; index += 1) {
      const testCase = rejectionInputs[index];
      const rejected = loadDocument(module, chain, testCase.bytes, testCase.declaredLength ?? testCase.bytes.byteLength);
      if (rejected.accepted) throw new Error(`${testCase.label} was unexpectedly accepted.`);
      if (!rejected.error?.message || rejected.error.messageBytes > 255) {
        throw new Error(`${testCase.label} did not return a bounded C API error message.`);
      }
      if (testCase.label === "mismatched weights_hash" && !/hash/i.test(rejected.error.message)) {
        throw new Error(`The mismatched hash error was not hash-specific: ${rejected.error.message}`);
      }
      const memoryAfterFailure = Number(module._tf_chain_nam_memory_lower_bound_bytes(chain));
      if (memoryAfterFailure !== modelMemoryBeforeRejectionsBytes) {
        throw new Error(`${testCase.label} changed the loaded NAM memory lower bound.`);
      }
      const preservedBlock = runBlock(prewarmCalls + measuredCalls + index);
      let differenceSquares = 0;
      for (let sample = 0; sample < blockSamples; sample += 1) {
        const difference = preservedBlock.output[sample] - preservedBlock.input[sample];
        differenceSquares += difference * difference;
      }
      const activeDifferenceRms = Math.sqrt(differenceSquares / blockSamples);
      if (rms(preservedBlock.output) < 1e-6 || activeDifferenceRms < 1e-6) {
        throw new Error(`${testCase.label} did not preserve audible, enabled NAM processing.`);
      }
      rejectionResults.push({
        label: testCase.label,
        passed: true,
        errorMessage: rejected.error.message,
        errorMessageBytes: rejected.error.messageBytes,
        modelLowerBoundBytesBefore: modelMemoryBeforeRejectionsBytes,
        modelLowerBoundBytesAfter: memoryAfterFailure,
        preservedOutputRms: rms(preservedBlock.output),
        preservedNamVersusDryRms: activeDifferenceRms,
      });
    }

    const singleSlotStageTimings = percentiles(namStageDurationsMs);
    const slotImportStarted = performance.now();
    const secondSlotLoad = loadNamSlotDocument(module, chain, 1, modelBytes);
    const secondSlotLoadMs = performance.now() - slotImportStarted;
    if (!secondSlotLoad.accepted) {
      throw new Error(`The production chain rejected NAM slot 2: ${secondSlotLoad.error?.message || "no error message"}`);
    }
    const firstSlotMemoryBytes = Number(
      module._tf_chain_nam_slot_memory_lower_bound_bytes(chain, 0),
    );
    const secondSlotMemoryBytes = Number(
      module._tf_chain_nam_slot_memory_lower_bound_bytes(chain, 1),
    );
    const totalSlotMemoryBytes = Number(module._tf_chain_nam_memory_lower_bound_bytes(chain));
    if (!Number(module._tf_chain_nam_slot_is_loaded(chain, 1)) ||
        Number(module._tf_chain_nam_slot_is_enabled(chain, 1)) ||
        firstSlotMemoryBytes <= 0 || secondSlotMemoryBytes <= 0 ||
        totalSlotMemoryBytes !== firstSlotMemoryBytes + secondSlotMemoryBytes ||
        Number(module._tf_chain_active_nam_slot_count(chain)) !== 1) {
      throw new Error("Loading NAM slot 2 did not preserve independent slot state and memory accounting.");
    }

    const defaultPostProcessing = new Float32Array([
      0, 0, 0, 0, 0, 0, 0, 80, 0, 8000,
      250, 0, 1, 3000, 0, 1, 0, 100, 0,
    ]);
    const postProcessingPointer = module._malloc(defaultPostProcessing.byteLength);
    if (!postProcessingPointer) throw new Error("WASM could not allocate NAM post-processing test values.");
    try {
      module.HEAPF32.set(defaultPostProcessing, postProcessingPointer >>> 2);
      const transitionFrames = Number(
        module._tf_chain_nam_slot_post_processing_transition_frames(chain, 1),
      );
      const postProcessingAccepted = Number(module._tf_chain_set_nam_slot_post_processing(
        chain, 1, postProcessingPointer, defaultPostProcessing.length,
      ));
      const slimmableQualityApplied = Number(
        module._tf_chain_nam_slot_slimmable_quality_applied(chain, 1),
      );
      const slot0SlimmableQualityApplied = Number(
        module._tf_chain_nam_slimmable_quality_applied(chain),
      );
      if (postProcessingAccepted !== 1 ||
          slimmableQualityApplied !== slot0SlimmableQualityApplied ||
          !Number.isFinite(transitionFrames) || transitionFrames < 0) {
        throw new Error(`NAM slot 2 did not preserve valid post-processing and quality state (accepted=${postProcessingAccepted}, slot0Slimmable=${slot0SlimmableQualityApplied}, slot1Slimmable=${slimmableQualityApplied}, transitionFrames=${transitionFrames}).`);
      }
    } finally {
      module._free(postProcessingPointer);
    }
    if (Number(module._tf_chain_set_nam_slot_input_compensation_db(chain, 1, 2.0)) !== 1 ||
        Number(module._tf_chain_set_nam_slot_tone_tilt_gain_db(chain, 1, 0.5)) !== 1) {
      throw new Error("NAM slot 2 rejected its slot-local input compensation or Tone Tilt controls.");
    }
    const invalidSlotLoad = loadNamSlotDocument(module, chain, 2, modelBytes);
    const memoryAfterInvalidSlot = Number(module._tf_chain_nam_memory_lower_bound_bytes(chain));
    if (invalidSlotLoad.accepted || memoryAfterInvalidSlot !== totalSlotMemoryBytes ||
        Number(module._tf_chain_set_nam_slot_enabled(chain, 2, 1)) !== 0) {
      throw new Error("An out-of-range NAM slot changed or was accepted by the production chain.");
    }

    const dualNamCalls = 1200;
    const dualNamDurationsMs = new Float64Array(dualNamCalls);
    const dualNamOutput = new Float32Array(dualNamCalls * blockSamples);
    const dualNamToggleEvents = [];
    const dualNamTransitionBlocks = [];
    const availableAudioBlocks = Math.floor(audio.frames / blockFrames);
    const runDualNamBlock = (audioBlockIndex, enabledSlot1 = null, target = null, targetOffset = 0) => {
      const safeBlockIndex = audioBlockIndex % availableAudioBlocks;
      const inputOffsetSamples = safeBlockIndex * blockSamples;
      const input = audio.samples.subarray(inputOffsetSamples, inputOffsetSamples + blockSamples);
      module.HEAPF32.set(input, inputOffset);
      if (enabledSlot1 !== null && Number(module._tf_chain_set_nam_slot_enabled(
        chain, 1, enabledSlot1,
      )) !== 1) {
        throw new Error(`The chain rejected NAM slot 2 enabled=${enabledSlot1}.`);
      }
      if (Number(module._tf_chain_begin(chain, blockFrames)) !== blockFrames) {
        throw new Error("The production chain rejected a dual-NAM 128-frame block.");
      }
      module._tf_chain_finish(chain, blockFrames);
      const started = performance.now();
      module._tf_chain_process_nam(chain);
      const namElapsedMs = performance.now() - started;
      const output = module.HEAPF32.subarray(outputOffset, outputOffset + blockSamples);
      if (target) target.set(output, targetOffset);
      return { namElapsedMs, input, output };
    };
    for (let call = 0; call < 32; call += 1) {
      runDualNamBlock(prewarmCalls + measuredCalls + rejectionInputs.length + call);
    }
    for (let call = 0; call < 8; call += 1) {
      const targetEnabled = call === 0 ? 1 : call === 4 ? 0 : null;
      const block = runDualNamBlock(
        prewarmCalls + measuredCalls + rejectionInputs.length + 32 + call,
        targetEnabled,
        dualNamOutput,
        call * blockSamples,
      );
      if (targetEnabled !== null) {
        dualNamToggleEvents.push({
          block: call,
          enabled: targetEnabled === 1,
          inputRms: rms(block.input),
        });
      }
      if (call < 8) {
        dualNamTransitionBlocks.push({
          block: call,
          inputRms: rms(block.input),
          outputRms: rms(block.output),
        });
      }
    }
    const silentDualTransitionBlocks = dualNamTransitionBlocks.filter((block) =>
      block.inputRms > 1e-4 && block.outputRms < 1e-7).length;
    if (silentDualTransitionBlocks > 0 ||
        Number(module._tf_chain_active_nam_slot_count(chain)) !== 1) {
      throw new Error("NAM slot 2 switching introduced silent blocks or left the wrong active-slot count.");
    }
    if (Number(module._tf_chain_set_nam_slot_enabled(chain, 1, 1)) !== 1 ||
        Number(module._tf_chain_active_nam_slot_count(chain)) !== 2) {
      throw new Error("The production chain did not enable both NAM slots independently.");
    }
    for (let call = 0; call < dualNamCalls; call += 1) {
      const audioBlockIndex = prewarmCalls + measuredCalls + rejectionInputs.length + 40 + call;
      const block = runDualNamBlock(audioBlockIndex, null, dualNamOutput, call * blockSamples);
      dualNamDurationsMs[call] = block.namElapsedMs;
      if (block.output.some((sample) => !Number.isFinite(sample)) || rms(block.output) < 1e-8) {
        throw new Error(`Dual-NAM processing produced invalid or silent output at block ${call}.`);
      }
    }
    const dualNamTimings = percentiles(dualNamDurationsMs);
    const dualNamOutputRms = rms(dualNamOutput);
    if (!Number.isFinite(dualNamOutputRms) || dualNamOutputRms < 1e-6 ||
        dualNamTimings.p95Ms > callbackBudgetMs) {
      throw new Error(`Dual-NAM regression exceeded the block budget or produced inaudible output (p95=${dualNamTimings.p95Ms} ms, budget=${callbackBudgetMs} ms).`);
    }

    const timings = percentiles(durationsMs);
    const namStageTimings = percentiles(namStageDurationsMs);
    const switchDistances = toggleEvents.slice(1).map((event, index) =>
      (event.block - toggleEvents[index].block) * blockFrames);
    report.status = "passed";
    report.fixtures = {
      model: modelPath,
      modelBytes: modelBytes.byteLength,
      claimedWeightsHashPresent,
      prerecordedGuitarAudio: audioPath,
      audioBytes: audioBuffer.byteLength,
      inputFramesUsed: audio.frames,
      inputRms: audio.rms,
    };
    report.configuration = {
      sampleRateHz,
      channels: 2,
      blockFrames,
      measuredCalls,
      prewarmCalls,
      toggleCommands: toggleEvents,
      minimumFramesBetweenToggleCommands: Math.min(...switchDistances),
    };
    report.load = {
      moduleInitMs: report.moduleInitMs,
      chainCreateMs: report.chainCreateMs,
      modelLoadMs: report.modelLoadMs,
      prewarmMs: report.prewarmMs,
      loadToReadyMs: report.loadToReadyMs,
    };
    report.output = {
      finiteSamples: finiteOutputSamples,
      nonFiniteSamples: nonFiniteOutputSamples,
      nonZeroSamples: nonZeroOutputSamples,
      peak: outputPeak,
      rms: outputRms,
      zeroOutputBlocks,
      maximumAdjacentSampleStep,
      transitionWindows,
      silentTransitionWindows,
      chainToggleGapCheck: "passed for the captured four-block windows; not a whole-app/live scheduler claim",
    };
    report.timings = {
      ...timings,
      namStage: {
        ...namStageTimings,
        measuredCall: "production _tf_chain_process_nam only",
        includesWasmInputCopy: false,
        includesWasmOutputCopy: false,
        bypassContinuesModelInference: true,
      },
      p95WithinSingleCallbackBudget: timings.p95Ms <= callbackBudgetMs,
      maxWithinSingleCallbackBudget: timings.maxMs <= callbackBudgetMs,
      singleNamBeforeSecondSlot: singleSlotStageTimings,
      dualNam: {
        ...dualNamTimings,
        activeModels: 2,
        sameBundledModelInBothSlots: true,
        bypassedLoadedSlotStillAdvancesModel: true,
        p95WithinSingleCallbackBudget: dualNamTimings.p95Ms <= callbackBudgetMs,
        maximumWithinSingleCallbackBudget: dualNamTimings.maxMs <= callbackBudgetMs,
      },
    };
    report.memory = {
      wasmLinearBytesAtModuleInit: wasmMemoryAtModuleInitBytes,
      wasmLinearBytesAfterModelLoad: wasmMemoryAfterModelLoadBytes,
      wasmLinearBytesAfterPrewarm: wasmMemoryAfterPrewarmBytes,
      wasmLinearBytesAfterRejectionTests: module.HEAPU8.buffer.byteLength,
      namModelLowerBoundBytes: modelMemoryLowerBoundBytes,
      multiNam: {
        slotCapacity: 2,
        slot0LowerBoundBytes: firstSlotMemoryBytes,
        slot1LowerBoundBytes: secondSlotMemoryBytes,
        totalLowerBoundBytes: totalSlotMemoryBytes,
        bytesPerModelLowerBound: secondSlotMemoryBytes,
        secondSlotLoadMs,
      },
      totalWorkerOrProcessMemory: "unavailable; test runs in the browser page",
    };
    report.rejectionTests = rejectionResults;
    report.multiNam = {
      modelFixturePerSlot: modelPath,
      distinctModelPair: false,
      invalidSlotRejectedWithoutChangingMemory: true,
      independentSlotControlSetters: true,
      activeSlotCountAfterLoad: 1,
      activeSlotCountWithBothEnabled: 2,
      toggleEvents: dualNamToggleEvents,
      transitionBlocks: dualNamTransitionBlocks,
      silentTransitionBlocks: silentDualTransitionBlocks,
      outputRms: dualNamOutputRms,
      measuredCallbacks: dualNamCalls,
    };
  } catch (error) {
    report.status = "failed";
    report.error = error instanceof Error ? error.message : String(error);
  } finally {
    if (module && chain) {
      try {
        module._tf_chain_destroy(chain);
        cleanup.chainDestroyed = true;
      } catch (error) {
        cleanup.error = error instanceof Error ? error.message : String(error);
        report.status = "failed";
      }
    }
    report.cleanup = cleanup;
    report.audioDeviceCalls = audioDeviceCalls;
    report.network = resourceAudit();
    const noAudioDeviceCalls = Object.values(audioDeviceCalls).every((count) => count === 0);
    if (!noAudioDeviceCalls || !report.network.noOffOriginNetwork) report.status = "failed";
    report.passed = report.status === "passed";
    resultNode.dataset.status = report.status;
    resultNode.textContent = report.passed
      ? "Production WASM NAM chain regression test passed."
      : "Production WASM NAM chain regression test failed.";
    reportNode.textContent = JSON.stringify(report, null, 2);
  }
}

main();
