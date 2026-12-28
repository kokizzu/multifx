export async function runMuffFuzzBrowserSmokeTest({ reference, captureView, captureBuffer, processorReady, getAppState }) {
  await processorReady;
  const {
    enabledEffects, effectCategoryFilter, effectSearch, muffFuzzControls,
    DEFAULT_PARAMETERS, workletNode, decodedAudio, audioContext, EFFECT_NAMES,
    effectMemory, muffFuzzSustain, muffFuzzLevel, muffFuzzTone,
    muffFuzzCleanBlend, muffFuzzMids, muffFuzzCleanBlendValue,
    updateEffectBrowser, stopSource, resetPlaybackOffset, playButton,
    getPlayTask, nextBarrierToken, waitForCapture, chainMemoryBytes,
    wasmMemoryBytes, updateMuffFuzz, stopBrowserSmokePlaybackAndWait, waitForWorkletBarrier,
  } = getAppState();
  const effectIndex = 130;
  const previousEffectState = enabledEffects();
  const previousCategory = effectCategoryFilter.value;
  const previousSearch = effectSearch.value;
  const previousControls = muffFuzzControls.map((control) => control.value);
  const previousParameters = [...DEFAULT_PARAMETERS.muffFuzz];
  try {
    await processorReady;
    if (!workletNode || !decodedAudio || !audioContext || !reference ||
        reference.channels !== decodedAudio.numberOfChannels || reference.channels !== 2) {
      throw new Error("Two-Stage Fuzz smoke requires the local stereo prerecorded guitar DI fixture.");
    }
    const row = document.querySelector(`[data-effect="${effectIndex}"]`)?.closest(".effect-row");
    if (!row || row.dataset.category !== "drive" ||
        row.querySelector(".effect-category-tag")?.textContent.trim() !== "Drive & fuzz" ||
        !EFFECT_NAMES[effectIndex]?.startsWith("Two-Stage Fuzz · project-authored") ||
        muffFuzzControls.length !== 5 || previousEffectState[effectIndex] ||
        previousParameters.join(",") !== "0.65,0,0.5,0,0.5" ||
        effectMemory.length !== EFFECT_NAMES.length) {
      throw new Error("Two-Stage Fuzz category, defaults, or state length is invalid.");
    }
    for (const [control, minimum, maximum] of [
      [muffFuzzSustain, "0", "1"],
      [muffFuzzLevel, "-24", "12"],
      [muffFuzzTone, "0", "1"],
      [muffFuzzCleanBlend, "0", "1"],
      [muffFuzzMids, "0", "1"],
    ]) {
      if (control.min !== minimum || control.max !== maximum) {
        throw new Error(`Two-Stage Fuzz project bounds mismatch for ${control.id}.`);
      }
    }
    if (muffFuzzCleanBlendValue.value !== "0% clean" ||
        !document.querySelector('[aria-label="Two-Stage Fuzz project-authored controls"]')
          ?.previousElementSibling?.textContent.includes("100% = clean only")) {
      throw new Error("Clean signal Blend must say 0% is fuzz-only and 100% is clean-only.");
    }

    effectCategoryFilter.value = "drive";
    effectSearch.value = "two-stage fuzz";
    updateEffectBrowser();
    if (row.hidden) throw new Error("Drive & fuzz picker cannot find Two-Stage Fuzz.");
    await audioContext.resume();
    const firstFrame = decodedAudio.getChannelData(0).findIndex(sample => Math.abs(sample) > 1e-6);
    const sampleCount = Math.min(reference.samples.length,
      (decodedAudio.length - firstFrame) * reference.channels);
    if (firstFrame < 0 || sampleCount < audioContext.sampleRate * 0.1 * reference.channels)
      throw new Error("Insufficient active guitar input for aligned fuzz playback.");

    const capture = async (fuzzEnabled) => {
      await stopBrowserSmokePlaybackAndWait();
      document.querySelectorAll("[data-effect]").forEach((box, index) => {
        box.checked = index === 0 || (fuzzEnabled && index === effectIndex);
        workletNode.port.postMessage({ type: "enable", index, value: box.checked });
      });
      await waitForWorkletBarrier(workletNode.port, `fuzz-config-${nextBarrierToken()}`);
      workletNode.port.postMessage({ type: "reset" });
      // Trigger on the guitar, independent of how long Play takes to start.
      workletNode.port.postMessage({
        type: "capture-reset", startOnInput: true, resetChainAtInput: true,
      });
      await waitForWorkletBarrier(workletNode.port, `fuzz-reset-${nextBarrierToken()}`);
      Atomics.store(captureView, 0, 0);
      Atomics.store(captureView, 1, 0);
      resetPlaybackOffset();
      playButton.click();
      await Promise.race([
        getPlayTask(),
        new Promise((_, reject) => setTimeout(
          () => reject(new Error("Timed out starting Two-Stage Fuzz local-audio playback.")), 5000,
        )),
      ]);
      await waitForCapture(captureView, sampleCount);
      await stopBrowserSmokePlaybackAndWait();
      return new Float32Array(captureBuffer, 0, sampleCount).slice();
    };

    const dry = await capture(false);
    const fuzzed = await capture(true);
    const readActiveEffectMemory = () => new Promise((resolve, reject) => {
      const token = `muff-fuzz-memory-${nextBarrierToken()}`;
      const port = workletNode.port;
      const timeout = setTimeout(() => {
        port.removeEventListener("message", onMessage);
        reject(new Error("Timed out reading Two-Stage Fuzz state memory."));
      }, 3000);
      const onMessage = (event) => {
        if (event.data?.type !== "test-effect-memory-result" || event.data.token !== token) return;
        clearTimeout(timeout);
        port.removeEventListener("message", onMessage);
        resolve(Number(event.data.bytes));
      };
      port.addEventListener("message", onMessage);
      port.postMessage({ type: "test-effect-memory", token, index: effectIndex });
    });
    const effectStateBytes = await readActiveEffectMemory();
    if (!(effectStateBytes > 0 && effectStateBytes <= 1024)) {
      throw new Error(`Two-Stage Fuzz state memory is outside its fixed project bound: ${effectStateBytes}.`);
    }

    let differenceSquares = 0;
    let drySquares = 0;
    let fuzzSquares = 0;
    for (let index = 0; index < dry.length; index += 1) {
      if (!Number.isFinite(dry[index]) || !Number.isFinite(fuzzed[index])) {
        throw new Error("Two-Stage Fuzz produced non-finite browser output.");
      }
      const difference = fuzzed[index] - dry[index];
      differenceSquares += difference * difference;
      drySquares += dry[index] * dry[index];
      fuzzSquares += fuzzed[index] * fuzzed[index];
    }
    const dryRms = Math.sqrt(drySquares / Math.max(1, dry.length));
    const fuzzRms = Math.sqrt(fuzzSquares / Math.max(1, fuzzed.length));
    const relativeDifferenceRms = Math.sqrt(differenceSquares / Math.max(1, dry.length)) /
      Math.max(dryRms, 1e-12);
    if (!(dryRms > 1e-6) || relativeDifferenceRms < 0.02) {
      throw new Error(`Two-Stage Fuzz did not change prerecorded guitar playback enough (dry=${dryRms}, fuzz=${fuzzRms}, relative difference=${relativeDifferenceRms}).`);
    }

    muffFuzzCleanBlend.value = "1";
    updateMuffFuzz();
    const cleanOnly = await capture(true);
    const settledSamples = Math.min(
      cleanOnly.length,
      Math.floor(audioContext.sampleRate * 0.05) * reference.channels,
    );
    let cleanBlendErrorSquares = 0;
    let cleanOnlySquares = 0;
    for (let index = settledSamples; index < cleanOnly.length; index += 1) {
      if (!Number.isFinite(cleanOnly[index])) {
        throw new Error("Two-Stage Fuzz clean-only blend produced non-finite browser output.");
      }
      const difference = cleanOnly[index] - dry[index];
      cleanBlendErrorSquares += difference * difference;
      cleanOnlySquares += cleanOnly[index] * cleanOnly[index];
    }
    const cleanBlendErrorRms = Math.sqrt(
      cleanBlendErrorSquares / Math.max(1, cleanOnly.length - settledSamples),
    );
    const cleanOnlyRms = Math.sqrt(
      cleanOnlySquares / Math.max(1, cleanOnly.length - settledSamples),
    );
    if (!(cleanOnlyRms > 1e-6) || cleanBlendErrorRms > Math.max(1e-6, cleanOnlyRms * 1e-4)) {
      throw new Error(`100% clean signal Blend did not return the dry signal after its ramp (dry=${cleanOnlyRms}, error=${cleanBlendErrorRms}).`);
    }

    return {
      category: "Drive & fuzz",
      effectId: effectIndex,
      effectName: EFFECT_NAMES[effectIndex],
      controlOrigin: "project-authored; no Tone Master Pro circuit, setting, or sound parity claim",
      cleanSignalBlend: "0% = fuzz only; 100% = clean only",
      dryRms,
      fuzzRms,
      relativeDifferenceRms,
      cleanOnlyRms,
      cleanBlendErrorRms,
      effectStateBytes,
      chainMemoryBytes,
      wasmLinearMemoryBytes: wasmMemoryBytes || null,
      algorithmicLatencyFrames: 0,
      fixedLatencyFrames: 0,
      fixedLatencyMsAt48000Hz: 0,
      playback: "existing local prerecorded stereo Guitar-TECHS DI through Play/capture",
    };
  } finally {
    stopSource(false);
    document.querySelectorAll("[data-effect]").forEach((box, index) => {
      box.checked = previousEffectState[index];
      workletNode?.port.postMessage({ type: "enable", index, value: previousEffectState[index] });
    });
    muffFuzzControls.forEach((control, index) => {
      control.value = previousControls[index];
    });
    DEFAULT_PARAMETERS.muffFuzz = previousParameters;
    updateMuffFuzz();
    effectCategoryFilter.value = previousCategory;
    effectSearch.value = previousSearch;
    updateEffectBrowser();
    workletNode?.port.postMessage({ type: "reset" });
    workletNode?.port.postMessage({ type: "capture-reset" });
  }
}
