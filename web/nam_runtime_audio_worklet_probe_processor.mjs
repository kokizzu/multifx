import createNamRuntimeModule from "/build/web-nam-runtime/nam_runtime.mjs";

const SAMPLE_RATE_HZ = 48000;
const BLOCK_FRAMES = 128;
const CHANNELS = 2;
const PREWARM_CALLS = 32;
const MEASURED_CALLS = 5000;
const BLOCK_SAMPLES = BLOCK_FRAMES * CHANNELS;
const CALLBACK_BUDGET_MS = BLOCK_FRAMES / SAMPLE_RATE_HZ * 1000;

function clockNowMs() {
  return Date.now();
}

function probeClockResolutionMs() {
  let previous = clockNowMs();
  let minimumStep = Infinity;
  let observedSteps = 0;
  for (let iteration = 0; iteration < 200000 && observedSteps < 8; iteration += 1) {
    const current = clockNowMs();
    if (current > previous) {
      minimumStep = Math.min(minimumStep, current - previous);
      observedSteps += 1;
    }
    previous = current;
  }
  return Number.isFinite(minimumStep) ? minimumStep : null;
}

function moduleError(module) {
  const code = Number(module._tf_nam_last_error_code());
  const messagePointer = module._tf_nam_last_error_message();
  const message = messagePointer ? module.UTF8ToString(messagePointer) : "";
  return { code, message };
}

function createHandle(module, modelBytes) {
  const pointer = module._malloc(modelBytes.byteLength);
  if (!pointer) throw new Error("WASM could not allocate space for the local A2 model.");
  try {
    module.HEAPU8.set(modelBytes, pointer);
    const handle = Number(module._tf_nam_create_document(
      pointer, modelBytes.byteLength, SAMPLE_RATE_HZ, BLOCK_FRAMES,
    ));
    if (!handle) {
      const error = moduleError(module);
      throw new Error(`A2 model load failed (${error.code}): ${error.message}`);
    }
    return handle;
  } finally {
    module._free(pointer);
  }
}

class NamRuntimeAudioWorkletProbe extends AudioWorkletProcessor {
  constructor(options) {
    super();
    const config = options.processorOptions ?? {};
    this.modelBytes = new Uint8Array(config.modelBuffer ?? new ArrayBuffer(0));
    this.module = null;
    this.inputScratchPointer = 0;
    this.firstProcessScratchPointer = 0;
    this.secondProcessScratchPointer = 0;
    this.inputScratchFloatOffset = 0;
    this.firstProcessScratchFloatOffset = 0;
    this.secondProcessScratchFloatOffset = 0;
    this.singleHandle = 0;
    this.firstPairHandle = 0;
    this.secondPairHandle = 0;
    this.singleLowerBoundBytes = 0;
    this.firstPairLowerBoundBytes = 0;
    this.secondPairLowerBoundBytes = 0;
    this.memory = {};
    this.run = null;
    this.failed = false;
    this.port.onmessage = (event) => { void this.handleMessage(event.data ?? {}); };
    void this.initialize(config);
  }

  async initialize(config) {
    try {
      if (this.modelBytes.byteLength === 0 || this.modelBytes.byteLength > 16 * 1024 * 1024) {
        throw new Error("The local A2 fixture is empty or exceeds the 16 MiB bound.");
      }
      const wasmBytes = new Uint8Array(config.wasmBinary ?? new ArrayBuffer(0));
      if (wasmBytes.byteLength === 0) throw new Error("The local NAM WASM module is empty.");
      const clockResolutionMs = probeClockResolutionMs();
      const started = clockNowMs();
      this.module = await createNamRuntimeModule({ wasmBinary: wasmBytes });
      const moduleInitMs = clockNowMs() - started;
      this.memory.wasmLinearBytesAtModuleInit = this.module.HEAPU8.buffer.byteLength;
      this.memory.wasmLinearBytesBeforeSingleModel = this.module.HEAPU8.buffer.byteLength;
      this.singleHandle = createHandle(this.module, this.modelBytes);
      this.singleLowerBoundBytes = Number(
        this.module._tf_nam_memory_lower_bound_bytes(this.singleHandle),
      );
      this.memory.wasmLinearBytesAfterSingleModelLoad = this.module.HEAPU8.buffer.byteLength;
      if (!Number.isFinite(this.singleLowerBoundBytes) || this.singleLowerBoundBytes <= 0) {
        throw new Error("Single model did not report a positive memory lower bound.");
      }
      const scratchBytes = BLOCK_SAMPLES * Float32Array.BYTES_PER_ELEMENT;
      this.inputScratchPointer = this.module._malloc(scratchBytes);
      this.firstProcessScratchPointer = this.module._malloc(scratchBytes);
      this.secondProcessScratchPointer = this.module._malloc(scratchBytes);
      if (!this.inputScratchPointer || !this.firstProcessScratchPointer || !this.secondProcessScratchPointer) {
        throw new Error("WASM could not allocate three stereo block buffers.");
      }
      this.inputScratchFloatOffset = this.inputScratchPointer >>> 2;
      this.firstProcessScratchFloatOffset = this.firstProcessScratchPointer >>> 2;
      this.secondProcessScratchFloatOffset = this.secondProcessScratchPointer >>> 2;
      this.memory.wasmLinearBytesAfterScratchAllocation = this.module.HEAPU8.buffer.byteLength;
      this.port.postMessage({
        type: "runtime-ready",
        moduleInitMs,
        singleModelLoadMs: clockNowMs() - started - moduleInitMs,
        timingClock: "Date.now in AudioWorkletGlobalScope",
        timingClockMinimumObservedStepMs: clockResolutionMs,
        memory: { ...this.memory, singleModelLowerBoundBytes: this.singleLowerBoundBytes },
      });
    } catch (error) {
      this.fail(error);
    }
  }

  async handleMessage(message) {
    if (this.failed) return;
    try {
      if (message.type === "prepare-pair") {
        if (!this.module || !this.singleHandle || this.run) {
          throw new Error("Cannot prepare paired handles before the baseline is ready or during a run.");
        }
        this.module._tf_nam_destroy(this.singleHandle);
        this.singleHandle = 0;
        this.memory.wasmLinearBytesAfterSingleModelDestroy = this.module.HEAPU8.buffer.byteLength;
        this.memory.wasmLinearBytesBeforeFirstPairModel = this.module.HEAPU8.buffer.byteLength;
        this.firstPairHandle = createHandle(this.module, this.modelBytes);
        this.firstPairLowerBoundBytes = Number(
          this.module._tf_nam_memory_lower_bound_bytes(this.firstPairHandle),
        );
        this.memory.wasmLinearBytesAfterFirstPairModelLoad = this.module.HEAPU8.buffer.byteLength;
        this.memory.wasmLinearBytesBeforeSecondPairModel = this.module.HEAPU8.buffer.byteLength;
        this.secondPairHandle = createHandle(this.module, this.modelBytes);
        this.secondPairLowerBoundBytes = Number(
          this.module._tf_nam_memory_lower_bound_bytes(this.secondPairHandle),
        );
        this.memory.wasmLinearBytesAfterBothPairModelsLoad = this.module.HEAPU8.buffer.byteLength;
        if (this.firstPairHandle === this.secondPairHandle) {
          throw new Error("The C API did not return distinct pointers for both paired handles.");
        }
        if (![this.firstPairLowerBoundBytes, this.secondPairLowerBoundBytes]
          .every((value) => Number.isFinite(value) && value > 0)) {
          throw new Error("A paired model did not report a positive memory lower bound.");
        }
        this.port.postMessage({
          type: "pair-ready",
          handlesAreDistinct: true,
          firstPairModelLowerBoundBytes: this.firstPairLowerBoundBytes,
          secondPairModelLowerBoundBytes: this.secondPairLowerBoundBytes,
          memory: { ...this.memory },
        });
        return;
      }
      if (message.type === "start") {
        if (this.run || !this.module) throw new Error("AudioWorklet probe is not idle and ready.");
        if (message.mode !== "single" && message.mode !== "pair") {
          throw new Error("AudioWorklet probe received an unknown run mode.");
        }
        if (message.mode === "single" && !this.singleHandle) {
          throw new Error("Single NAM baseline handle is unavailable.");
        }
        if (message.mode === "pair" && (!this.firstPairHandle || !this.secondPairHandle)) {
          throw new Error("The two NAM pair handles are unavailable.");
        }
        if (!Number.isInteger(message.startFrame) || message.startFrame < 0) {
          throw new Error("AudioWorklet probe received an invalid audio-clock start frame.");
        }
        this.run = {
          mode: message.mode,
          startFrame: message.startFrame,
          totalCalls: 0,
          measuredCalls: 0,
          firstCurrentFrame: null,
          lastCurrentFrame: null,
          currentFrameGaps: 0,
          missedQuanta: 0,
          nonMonotonicFrameCount: 0,
          inputBlocksWithoutChannels: 0,
          namCallDurationsMs: new Float64Array(MEASURED_CALLS),
          firstHandleDurationsMs: new Float64Array(MEASURED_CALLS),
          secondHandleDurationsMs: message.mode === "pair"
            ? new Float64Array(MEASURED_CALLS) : null,
          callbackDurationsMs: new Float64Array(MEASURED_CALLS),
          outputPeak: 0,
          outputSquareSum: 0,
          finiteSamples: 0,
          nonFiniteSamples: 0,
          silentMeasuredBlocks: 0,
          callbackBudgetExceedances: 0,
          namBudgetExceedances: 0,
        };
        return;
      }
      if (message.type === "dispose") {
        this.destroyHandles();
        if (this.module && this.inputScratchPointer) this.module._free(this.inputScratchPointer);
        if (this.module && this.firstProcessScratchPointer) this.module._free(this.firstProcessScratchPointer);
        if (this.module && this.secondProcessScratchPointer) this.module._free(this.secondProcessScratchPointer);
        this.inputScratchPointer = 0;
        this.firstProcessScratchPointer = 0;
        this.secondProcessScratchPointer = 0;
        this.port.postMessage({
          type: "disposed",
          handlesDestroyed: this.singleHandle === 0 && this.firstPairHandle === 0 && this.secondPairHandle === 0,
          scratchFreed: this.inputScratchPointer === 0 && this.firstProcessScratchPointer === 0 &&
            this.secondProcessScratchPointer === 0,
        });
      }
    } catch (error) {
      this.fail(error);
    }
  }

  clearOutput(outputChannels) {
    for (const channel of outputChannels) channel.fill(0);
  }

  destroyHandles() {
    if (!this.module) return;
    if (this.singleHandle) this.module._tf_nam_destroy(this.singleHandle);
    if (this.firstPairHandle) this.module._tf_nam_destroy(this.firstPairHandle);
    if (this.secondPairHandle) this.module._tf_nam_destroy(this.secondPairHandle);
    this.singleHandle = 0;
    this.firstPairHandle = 0;
    this.secondPairHandle = 0;
  }

  fail(error) {
    this.failed = true;
    this.run = null;
    this.port.postMessage({
      type: "probe-error",
      error: error instanceof Error ? error.message : String(error),
    });
  }

  finishRun(run) {
    this.memory.wasmLinearBytesAfterMeasurement = this.module.HEAPU8.buffer.byteLength;
    const totalMs = run.namCallDurationsMs;
    const firstMs = run.firstHandleDurationsMs;
    const secondMs = run.secondHandleDurationsMs;
    const callbackMs = run.callbackDurationsMs;
    this.run = null;
    const transfers = [totalMs.buffer, firstMs.buffer, callbackMs.buffer];
    if (secondMs) transfers.push(secondMs.buffer);
    this.port.postMessage({
      type: "run-complete",
      run: {
        mode: run.mode,
        modelHandleCount: run.mode === "pair" ? 2 : 1,
        sameLocalModelInBothHandles: run.mode === "pair",
        prewarmCalls: PREWARM_CALLS,
        measuredCalls: run.measuredCalls,
        totalCalls: run.totalCalls,
        startFrame: run.startFrame,
        audioClock: {
          firstCurrentFrame: run.firstCurrentFrame,
          lastCurrentFrame: run.lastCurrentFrame,
          expectedQuantumFrames: BLOCK_FRAMES,
          callbacksObserved: run.totalCalls,
          currentFrameGaps: run.currentFrameGaps,
          missedQuanta: run.missedQuanta,
          nonMonotonicFrameCount: run.nonMonotonicFrameCount,
          inputBlocksWithoutChannels: run.inputBlocksWithoutChannels,
        },
        output: {
          peak: run.outputPeak,
          rms: run.finiteSamples
            ? Math.sqrt(run.outputSquareSum / run.finiteSamples) : 0,
          finiteSamples: run.finiteSamples,
          nonFiniteSamples: run.nonFiniteSamples,
          silentMeasuredBlocks: run.silentMeasuredBlocks,
        },
        callbackBudgetMs: CALLBACK_BUDGET_MS,
        callbackBudgetExceedances: run.callbackBudgetExceedances,
        namBudgetExceedances: run.namBudgetExceedances,
        namCallDurationsMs: totalMs,
        firstHandleDurationsMs: firstMs,
        secondHandleDurationsMs: secondMs,
        callbackDurationsMs: callbackMs,
        memory: {
          ...this.memory,
          singleModelLowerBoundBytes: this.singleLowerBoundBytes,
          firstPairModelLowerBoundBytes: this.firstPairLowerBoundBytes,
          secondPairModelLowerBoundBytes: this.secondPairLowerBoundBytes,
          pairedModelLowerBoundSumBytes:
            this.firstPairLowerBoundBytes + this.secondPairLowerBoundBytes,
        },
      },
    }, transfers);
  }

  process(inputs, outputs) {
    const outputChannels = outputs[0];
    if (!outputChannels || outputChannels.length === 0) return true;
    const run = this.run;
    if (!run || !this.module || this.failed) {
      this.clearOutput(outputChannels);
      return true;
    }

    const frames = outputChannels[0].length;
    const renderFrame = Number(globalThis.currentFrame);
    if (frames !== BLOCK_FRAMES || outputChannels.length !== CHANNELS ||
        !Number.isInteger(renderFrame)) {
      this.clearOutput(outputChannels);
      this.fail(new Error(`Unexpected AudioWorklet quantum: frames=${frames}, channels=${outputChannels.length}, currentFrame=${renderFrame}.`));
      return true;
    }
    if (renderFrame < run.startFrame) {
      this.clearOutput(outputChannels);
      return true;
    }
    if (run.firstCurrentFrame === null) {
      run.firstCurrentFrame = renderFrame;
      const initialGapFrames = renderFrame - run.startFrame;
      if (initialGapFrames > 0) {
        run.currentFrameGaps += 1;
        run.missedQuanta += Math.floor(initialGapFrames / BLOCK_FRAMES);
      }
      if (initialGapFrames < 0 || initialGapFrames % BLOCK_FRAMES !== 0) {
        run.nonMonotonicFrameCount += 1;
      }
    } else {
      const delta = renderFrame - run.lastCurrentFrame;
      if (delta !== BLOCK_FRAMES) run.currentFrameGaps += 1;
      if (delta > BLOCK_FRAMES) run.missedQuanta += Math.floor((delta - BLOCK_FRAMES) / BLOCK_FRAMES);
      if (delta <= 0 || delta % BLOCK_FRAMES !== 0) run.nonMonotonicFrameCount += 1;
    }
    run.lastCurrentFrame = renderFrame;

    const measured = run.totalCalls >= PREWARM_CALLS;
    const callbackStart = measured ? clockNowMs() : 0;
    const inputChannels = inputs[0] ?? [];
    const leftInput = inputChannels[0] ?? null;
    const rightInput = inputChannels[1] ?? leftInput;
    if (!leftInput) run.inputBlocksWithoutChannels += 1;
    const heap = this.module.HEAPF32;
    for (let frame = 0; frame < frames; frame += 1) {
      const left = leftInput ? leftInput[frame] : 0;
      const right = rightInput ? rightInput[frame] : left;
      heap[this.inputScratchFloatOffset + frame * CHANNELS] = left;
      heap[this.inputScratchFloatOffset + frame * CHANNELS + 1] = right;
    }

    const primaryHandle = run.mode === "single" ? this.singleHandle : this.firstPairHandle;
    const secondHandle = run.mode === "pair" ? this.secondPairHandle : 0;
    heap.set(
      heap.subarray(this.inputScratchFloatOffset, this.inputScratchFloatOffset + BLOCK_SAMPLES),
      this.firstProcessScratchFloatOffset,
    );
    if (secondHandle) {
      heap.set(
        heap.subarray(this.inputScratchFloatOffset, this.inputScratchFloatOffset + BLOCK_SAMPLES),
        this.secondProcessScratchFloatOffset,
      );
    }
    let namCallMs = 0;
    let firstHandleMs = 0;
    let secondHandleMs = 0;
    if (measured) {
      const firstStarted = clockNowMs();
      this.module._tf_nam_process(primaryHandle, this.firstProcessScratchPointer, BLOCK_FRAMES, CHANNELS);
      firstHandleMs = clockNowMs() - firstStarted;
      if (secondHandle) {
        const secondStarted = clockNowMs();
        this.module._tf_nam_process(secondHandle, this.secondProcessScratchPointer, BLOCK_FRAMES, CHANNELS);
        secondHandleMs = clockNowMs() - secondStarted;
      }
      namCallMs = firstHandleMs + secondHandleMs;
      run.namCallDurationsMs[run.measuredCalls] = namCallMs;
      run.firstHandleDurationsMs[run.measuredCalls] = firstHandleMs;
      if (run.secondHandleDurationsMs) {
        run.secondHandleDurationsMs[run.measuredCalls] = secondHandleMs;
      }
    } else {
      this.module._tf_nam_process(primaryHandle, this.firstProcessScratchPointer, BLOCK_FRAMES, CHANNELS);
      if (secondHandle) {
        this.module._tf_nam_process(secondHandle, this.secondProcessScratchPointer, BLOCK_FRAMES, CHANNELS);
      }
    }

    const processingFailed = this.module._tf_nam_processing_failed(primaryHandle) ||
      (secondHandle && this.module._tf_nam_processing_failed(secondHandle));
    if (processingFailed) {
      this.clearOutput(outputChannels);
      const error = moduleError(this.module);
      this.fail(new Error(`NAM C API processing failed (${error.code}): ${error.message}`));
      return true;
    }

    let blockPeak = 0;
    let blockHasNonFinite = false;
    const outputFloatOffset = secondHandle
      ? this.secondProcessScratchFloatOffset : this.firstProcessScratchFloatOffset;
    for (let frame = 0; frame < frames; frame += 1) {
      for (let channel = 0; channel < CHANNELS; channel += 1) {
        const sample = heap[outputFloatOffset + frame * CHANNELS + channel];
        outputChannels[channel][frame] = sample;
        if (!measured) continue;
        if (!Number.isFinite(sample)) {
          run.nonFiniteSamples += 1;
          blockHasNonFinite = true;
          continue;
        }
        const magnitude = Math.abs(sample);
        blockPeak = Math.max(blockPeak, magnitude);
        run.outputPeak = Math.max(run.outputPeak, magnitude);
        run.outputSquareSum += sample * sample;
        run.finiteSamples += 1;
      }
    }

    run.totalCalls += 1;
    if (measured) {
      const callbackMs = clockNowMs() - callbackStart;
      run.callbackDurationsMs[run.measuredCalls] = callbackMs;
      if (callbackMs > CALLBACK_BUDGET_MS) run.callbackBudgetExceedances += 1;
      if (namCallMs > CALLBACK_BUDGET_MS) run.namBudgetExceedances += 1;
      if (!blockHasNonFinite && blockPeak < 1e-5) run.silentMeasuredBlocks += 1;
      run.measuredCalls += 1;
      if (run.measuredCalls === MEASURED_CALLS) this.finishRun(run);
    }
    return true;
  }
}

registerProcessor("nam-runtime-audio-worklet-probe", NamRuntimeAudioWorkletProbe);
