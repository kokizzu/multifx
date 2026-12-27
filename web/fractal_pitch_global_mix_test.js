export async function runFractalPitchGlobalMixBrowserSmokeTest(context) {
  const {
    reference,
    captureView,
    captureBuffer,
    processorReady,
    getWorkletNode,
    getAudioContext,
    enabledEffects,
    stopSource,
    waitForCapture,
    getPlayTask,
    playButton,
    setPlaybackOffset,
    effectMemory,
    updatePitchGlobalMix,
    controls,
  } = context;
  const previousEffects = enabledEffects();
  const previousCategory = controls.category.value;
  const previousValues = {
    mode: controls.mode.value,
    semitones: controls.semitones.value,
    mix: controls.mix.value,
    globalMixEnabled: controls.globalMixEnabled.checked,
    globalMixOffset: controls.globalMixOffset.value,
  };
  let barrierSequence = 0;

  const waitForBarrier = () => new Promise((resolve, reject) => {
    const workletNode = getWorkletNode();
    const token = `fractal-pitch-global-mix-${++barrierSequence}`;
    const timeout = setTimeout(() => {
      workletNode.port.removeEventListener("message", onMessage);
      reject(new Error("Timed out waiting for the Pitch Global Mix worklet barrier."));
    }, 5000);
    const onMessage = (event) => {
      if (event.data?.type !== "test-barrier-ack" || event.data.token !== token) return;
      clearTimeout(timeout);
      workletNode.port.removeEventListener("message", onMessage);
      resolve();
    };
    workletNode.port.addEventListener("message", onMessage);
    workletNode.port.postMessage({ type: "test-barrier", token });
  });

  const rmsDifference = (left, right) => {
    let sum = 0;
    for (let index = 0; index < left.length; index += 1) {
      const difference = left[index] - right[index];
      sum += difference * difference;
    }
    return Math.sqrt(sum / Math.max(1, left.length));
  };

  try {
    await processorReady;
    const workletNode = getWorkletNode();
    const audioContext = getAudioContext();
    if (!workletNode || !audioContext || !reference?.samples?.length) {
      throw new Error("Pitch Global Mix smoke requires local guitar audio and a ready WASM chain.");
    }
    const row = document.querySelector('[data-effect="22"]')?.closest(".effect-row");
    if (row?.dataset.category !== "pitch" ||
        row.querySelector(".effect-category-tag")?.textContent.trim() !== "Pitch" ||
        !row.querySelector(".effect-name")?.textContent.includes("Poly Pitch") ||
        controls.globalMixEnabled.checked || controls.globalMixOffset.value !== "0" ||
        controls.globalMixOffset.min !== "-50" || controls.globalMixOffset.max !== "50" ||
        controls.defaults[0] !== 0 || controls.defaults[1] !== 0 ||
        !(effectMemory[22] > 0)) {
      throw new Error("Pitch category, default-off Mix controls, or picker ID 22 are invalid.");
    }

    await audioContext.resume();
    stopSource(false);
    controls.category.value = "pitch";
    controls.updateCategory();
    document.querySelectorAll("[data-effect]").forEach((checkbox, index) => {
      const enabled = index === 0 || index === 22;
      checkbox.checked = enabled;
      workletNode.port.postMessage({ type: "enable", index, value: enabled });
    });

    const captureAt = async (baseMixPercent, enabled, offsetPoints) => {
      controls.mode.value = "static";
      controls.mode.dispatchEvent(new Event("change", { bubbles: true }));
      controls.semitones.value = "12";
      controls.semitones.dispatchEvent(new Event("input", { bubbles: true }));
      controls.mix.value = String(baseMixPercent);
      controls.mix.dispatchEvent(new Event("input", { bubbles: true }));
      controls.globalMixEnabled.checked = enabled;
      controls.globalMixOffset.value = String(offsetPoints);
      updatePitchGlobalMix();
      await waitForBarrier();

      workletNode.port.postMessage({ type: "reset" });
      workletNode.port.postMessage({ type: "capture-reset", startOnInput: true, resetChainAtInput: true });
      await waitForBarrier();
      Atomics.store(captureView, 0, 0);
      Atomics.store(captureView, 1, 0);
      setPlaybackOffset(0);
      playButton.click();
      await Promise.race([
        getPlayTask(),
        new Promise((_, reject) => setTimeout(
          () => reject(new Error("Timed out starting Pitch Global Mix playback.")), 5000,
        )),
      ]);
      await waitForCapture(captureView, reference.samples.length);
      stopSource(false);
      const output = new Float32Array(captureBuffer, 0, reference.samples.length).slice();
      if (output.some((sample) => !Number.isFinite(sample))) {
        throw new Error("Pitch Global Mix playback produced a non-finite sample.");
      }
      return output;
    };

    const baseline = await captureAt(50, false, 0);
    const disabledStoredOffset = await captureAt(50, false, 20);
    const raised = await captureAt(50, true, 20);
    const lowered = await captureAt(50, true, -20);
    const upperClamped = await captureAt(50, true, 50);
    const fullWet = await captureAt(100, false, 0);
    const lowerClamped = await captureAt(50, true, -50);
    const fullDry = await captureAt(0, false, 0);

    const disabledDifference = rmsDifference(baseline, disabledStoredOffset);
    const raisedDifference = rmsDifference(baseline, raised);
    const loweredDifference = rmsDifference(baseline, lowered);
    const upperClampDifference = rmsDifference(upperClamped, fullWet);
    const lowerClampDifference = rmsDifference(lowerClamped, fullDry);
    if (disabledDifference > 1e-7 || raisedDifference < 1e-5 ||
        loweredDifference < 1e-5 || upperClampDifference > 1e-7 ||
        lowerClampDifference > 1e-7) {
      throw new Error(
        `Pitch Global Mix mismatch: disabled=${disabledDifference}, ` +
        `+20pp=${raisedDifference}, -20pp=${loweredDifference}, ` +
        `upper-clamp=${upperClampDifference}, lower-clamp=${lowerClampDifference}.`,
      );
    }
    return {
      category: "Pitch",
      effectIndex: 22,
      defaults: { enabled: false, offsetPercentagePoints: 0 },
      baseMixPercent: 50,
      disabledStoredOffsetRms: disabledDifference,
      enabledPlus20ppRms: raisedDifference,
      enabledMinus20ppRms: loweredDifference,
      upperClampRms: upperClampDifference,
      lowerClampRms: lowerClampDifference,
      channels: reference.channels,
      frames: reference.frames,
      browserEffectStateBytes: effectMemory[22],
    };
  } finally {
    const workletNode = getWorkletNode();
    stopSource(false);
    controls.mode.value = previousValues.mode;
    controls.mode.dispatchEvent(new Event("change", { bubbles: true }));
    controls.semitones.value = previousValues.semitones;
    controls.semitones.dispatchEvent(new Event("input", { bubbles: true }));
    controls.mix.value = previousValues.mix;
    controls.mix.dispatchEvent(new Event("input", { bubbles: true }));
    controls.globalMixEnabled.checked = previousValues.globalMixEnabled;
    controls.globalMixOffset.value = previousValues.globalMixOffset;
    updatePitchGlobalMix();
    if (workletNode) {
      workletNode.port.postMessage({ type: "active", value: false });
      document.querySelectorAll("[data-effect]").forEach((checkbox, index) => {
        checkbox.checked = previousEffects[index];
        workletNode.port.postMessage({ type: "enable", index, value: previousEffects[index] });
      });
      workletNode.port.postMessage({ type: "reset" });
      workletNode.port.postMessage({ type: "capture-reset" });
    }
    controls.category.value = previousCategory;
    controls.updateCategory();
  }
}
