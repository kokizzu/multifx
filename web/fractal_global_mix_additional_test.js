export async function runFractalGlobalMixAdditionalBrowserSmokeTest(context) {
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
    effectNames,
    category,
    updateCategory,
    plex,
    tenTap,
    hall,
    defaults,
  } = context;
  const previousEffects = enabledEffects();
  const previousCategory = category.value;
  const specs = [plex, tenTap, hall];
  const previousControls = specs.map((spec) => spec.controls.map((control) =>
    control.type === "checkbox" ? control.checked : control.value));
  let barrierSequence = 0;

  const waitForBarrier = () => new Promise((resolve, reject) => {
    const port = getWorkletNode().port;
    const token = `fractal-global-mix-extra-${++barrierSequence}`;
    const timeout = setTimeout(() => {
      port.removeEventListener("message", onMessage);
      reject(new Error("Timed out waiting for a Global Mix worklet barrier."));
    }, 5000);
    const onMessage = (event) => {
      if (event.data?.type !== "test-barrier-ack" || event.data.token !== token) return;
      clearTimeout(timeout);
      port.removeEventListener("message", onMessage);
      resolve();
    };
    port.addEventListener("message", onMessage);
    port.postMessage({ type: "test-barrier", token });
  });

  const rmsDifference = (left, right) => {
    let squared = 0;
    for (let index = 0; index < left.length; index += 1) {
      const difference = left[index] - right[index];
      squared += difference * difference;
    }
    return Math.sqrt(squared / Math.max(1, left.length));
  };

  const capture = async (spec, enabled, offset) => {
    spec.globalEnabled.checked = enabled;
    spec.globalOffset.value = String(offset);
    spec.update();
    await waitForBarrier();
    const port = getWorkletNode().port;
    port.postMessage({ type: "reset" });
    port.postMessage({ type: "capture-reset" });
    await waitForBarrier();
    Atomics.store(captureView, 0, 0);
    Atomics.store(captureView, 1, 0);
    setPlaybackOffset(0);
    playButton.click();
    await Promise.race([
      getPlayTask(),
      new Promise((_, reject) => setTimeout(
        () => reject(new Error(`Timed out starting ${spec.name} playback.`)), 5000,
      )),
    ]);
    await waitForCapture(captureView, reference.samples.length);
    stopSource(false);
    const output = Float32Array.from(new Float32Array(captureBuffer));
    if (output.some((sample) => !Number.isFinite(sample))) {
      throw new Error(`${spec.name} Global Mix produced a non-finite sample.`);
    }
    return output;
  };

  try {
    await processorReady;
    const workletNode = getWorkletNode();
    const audioContext = getAudioContext();
    if (!workletNode || !audioContext || !reference?.samples?.length) {
      throw new Error("Global Mix smoke requires local guitar audio and a ready WASM chain.");
    }
    for (const spec of specs) {
      const row = document.querySelector(`[data-effect="${spec.index}"]`)
        ?.closest(".effect-row");
      const defaultsValid = spec.defaults.enabled === false &&
        spec.defaults.offset === 0 && spec.globalEnabled.checked === false &&
        spec.globalOffset.value === "0" && spec.globalOffset.min === "-50" &&
        spec.globalOffset.max === "50" && effectMemory[spec.index] > 0;
      if (!row || row.dataset.category !== spec.category.toLowerCase() ||
          row.querySelector(".effect-category-tag")?.textContent.trim() !== spec.category ||
          !effectNames[spec.index]?.toLowerCase().includes(spec.name.toLowerCase()) ||
          !defaultsValid) {
        throw new Error(`${spec.name} category, picker ID, or default-off controls are invalid.`);
      }
    }

    await audioContext.resume();
    stopSource(false);
    const results = [];
    for (const spec of specs) {
      category.value = spec.category.toLowerCase();
      updateCategory();
      document.querySelectorAll("[data-effect]").forEach((checkbox, index) => {
        const enabled = index === 0 || index === spec.index;
        checkbox.checked = enabled;
        workletNode.port.postMessage({ type: "enable", index, value: enabled });
      });
      spec.mix.value = "50";
      spec.update();
      await waitForBarrier();

      const baseline = await capture(spec, false, 0);
      const storedDisabled = await capture(spec, false, 20);
      const raised = await capture(spec, true, 20);
      const lowered = await capture(spec, true, -20);
      const disabledRms = rmsDifference(baseline, storedDisabled);
      const raisedRms = rmsDifference(baseline, raised);
      const loweredRms = rmsDifference(baseline, lowered);
      if (disabledRms > 1e-7 || raisedRms < 1e-6 || loweredRms < 1e-6) {
        throw new Error(
          `${spec.name} Global Mix mismatch: disabled=${disabledRms}, ` +
          `+20pp=${raisedRms}, -20pp=${loweredRms}.`,
        );
      }
      results.push({
        name: spec.name,
        category: spec.category,
        effectIndex: spec.index,
        defaultEnabled: spec.defaults.enabled,
        defaultOffsetPoints: spec.defaults.offset,
        disabledOffsetRms: disabledRms,
        enabledPlus20ppRms: raisedRms,
        enabledMinus20ppRms: loweredRms,
        effectStateBytes: effectMemory[spec.index],
      });
    }
    return {
      sampleRate: audioContext.sampleRate,
      channels: reference.channels,
      frames: reference.frames,
      effects: results,
    };
  } finally {
    stopSource(false);
    for (const [specIndex, spec] of specs.entries()) {
      spec.controls.forEach((control, controlIndex) => {
        const value = previousControls[specIndex][controlIndex];
        if (control.type === "checkbox") control.checked = value;
        else control.value = value;
      });
      spec.update();
    }
    const workletNode = getWorkletNode();
    if (workletNode) {
      workletNode.port.postMessage({ type: "active", value: false });
      document.querySelectorAll("[data-effect]").forEach((checkbox, index) => {
        checkbox.checked = previousEffects[index];
        workletNode.port.postMessage({ type: "enable", index, value: previousEffects[index] });
      });
      workletNode.port.postMessage({ type: "reset" });
      workletNode.port.postMessage({ type: "capture-reset" });
    }
    category.value = previousCategory;
    updateCategory();
  }
}
