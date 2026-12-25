export async function runFractalMultitapGlobalMixBrowserSmokeTest(context) {
  const {
    reference,
    captureView,
    captureBuffer,
    processorReady,
    getWorkletNode,
    getDecodedAudio,
    setDecodedAudio,
    getAudioContext,
    enabledEffects,
    stopSource,
    waitForCapture,
    getPlayTask,
    playButton,
    setPlaybackOffset,
    defaults,
    effectNames,
    effectMemory: readEffectMemory,
    updateOptions,
    controls,
  } = context;
  const previousEffectState = enabledEffects();
  const previousControls = controls.all.map((control) =>
    control.type === "checkbox" ? control.checked : control.value);
  const previousDefaults = JSON.stringify(defaults);
  let barrierSequence = 0;
  const waitForBarrier = () => new Promise((resolve, reject) => {
    const port = getWorkletNode().port;
    const token = `fractal-multitap-global-mix-${++barrierSequence}`;
    const timeout = setTimeout(() => {
      port.removeEventListener("message", onMessage);
      reject(new Error("Timed out waiting for the Multitap Global Mix worklet barrier."));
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
  let originalDecodedAudio = null;
  const rmsDifference = (left, right, channels) => {
    const frameCount = Math.floor(Math.min(left.length, right.length) / channels);
    const maximumOffset = Math.min(128, Math.floor(frameCount / 4));
    let bestOffset = 0;
    let bestSparseError = Number.POSITIVE_INFINITY;
    for (let offset = -maximumOffset; offset <= maximumOffset; offset += 1) {
      const firstLeftFrame = Math.max(offset, 0);
      const firstRightFrame = Math.max(-offset, 0);
      const comparedFrames = frameCount - Math.abs(offset);
      let squared = 0;
      let count = 0;
      for (let frame = 0; frame < comparedFrames; frame += 32) {
        for (let channel = 0; channel < channels; channel += 1) {
          const leftSample = left[(firstLeftFrame + frame) * channels + channel];
          const rightSample = right[(firstRightFrame + frame) * channels + channel];
          const difference = leftSample - rightSample;
          squared += difference * difference;
          count += 1;
        }
      }
      const sparseError = squared / Math.max(1, count);
      if (sparseError < bestSparseError) {
        bestSparseError = sparseError;
        bestOffset = offset;
      }
    }
    const firstLeftFrame = Math.max(bestOffset, 0);
    const firstRightFrame = Math.max(-bestOffset, 0);
    const comparedFrames = frameCount - Math.abs(bestOffset);
    let squared = 0;
    for (let frame = 0; frame < comparedFrames; frame += 1) {
      for (let channel = 0; channel < channels; channel += 1) {
        const leftSample = left[(firstLeftFrame + frame) * channels + channel];
        const rightSample = right[(firstRightFrame + frame) * channels + channel];
        const difference = leftSample - rightSample;
        squared += difference * difference;
      }
    }
    return {
      rms: Math.sqrt(squared / Math.max(1, comparedFrames * channels)),
      offsetFrames: bestOffset,
    };
  };
  try {
    await processorReady;
    const workletNode = getWorkletNode();
    const decodedAudio = getDecodedAudio();
    const memoryByEffect = readEffectMemory();
    originalDecodedAudio = decodedAudio;
    const audioContext = getAudioContext();
    if (!workletNode || !decodedAudio || !audioContext) {
      throw new Error("Multitap Global Mix test requires the ready browser chain and local guitar audio.");
    }
    const pickerRow = document.querySelector('[data-effect="72"]')?.closest(".effect-row");
    if (pickerRow?.dataset.category !== "delay" ||
        pickerRow.querySelector(".effect-category-tag")?.textContent.trim() !== "Delay" ||
        !effectNames[72]?.toLowerCase().includes("multi-delay") ||
        !Array.isArray(memoryByEffect) || memoryByEffect.length !== effectNames.length ||
        !(memoryByEffect[72] > 0) ||
        controls.globalMixEnabled.checked ||
        controls.globalMixOffset.value !== "0" ||
        controls.globalMixOffset.min !== "-50" ||
        controls.globalMixOffset.max !== "50" ||
        controls.lineControls.some((line) => line.timeMs.max !== "2000") ||
        !controls.timeLimit?.textContent.includes("2,000 ms per line maximum") ||
        memoryByEffect[72] < 1_500_000 ||
        controls.inputSelect.value !== "2" ||
        controls.lowCutSlope.value !== "6" ||
        controls.highCutSlope.value !== "6" ||
        controls.lowCutSlope.parentElement.querySelector("output")?.value !== "6 dB/oct" ||
        controls.highCutSlope.parentElement.querySelector("output")?.value !== "6 dB/oct" ||
        controls.inputSelect.parentElement.querySelector("output")?.value !== "Sum L+R" ||
        defaults.inputSelect !== 2 ||
        defaults.lowCutSlopeDbPerOctave !== 6 ||
        defaults.highCutSlopeDbPerOctave !== 6 ||
        defaults.globalMixEnabled !== false || defaults.globalMixOffset !== 0 ||
        defaults.ringMod?.masterMix !== 0 ||
        defaults.ringMod?.masterFrequencyScale !== 1 ||
        defaults.ringMod?.frequenciesHz?.some((value) => value !== 440) ||
        defaults.ringMod?.mixes?.some((value) => value !== 0) ||
        defaults.chorus?.masterRateScale !== 1 ||
        defaults.chorus?.masterDepthScale !== 1 ||
        defaults.bandpass?.masterFrequencyScale !== 1 ||
        defaults.bandpass?.masterQScale !== 0 ||
        defaults.bandpass?.lfo?.waveform !== 0 ||
        defaults.bandpass?.lfo?.phaseDegrees !== 90 ||
        defaults.bandpass?.lfo?.rateHz !== 0.5 ||
        defaults.bandpass?.lfo?.tempoSync !== 0 ||
        defaults.bandpass?.lfo?.division !== 4 ||
        defaults.bandpass?.lfo?.depthOctaves !== 0 ||
        defaults.bandpass?.frequenciesHz?.some((value) => value !== 1000) ||
        defaults.bandpass?.q?.some((value) => value !== 1) ||
        defaults.ducker?.thresholdDb !== -30 ||
        defaults.ducker?.attenuationDb !== 0 ||
        defaults.ducker?.releaseMs !== 250 ||
        defaults.diffusorOutput?.q?.some((value) => value !== 0) ||
        defaults.diffusorOutput?.masterFrequencyScale !== 1 ||
        defaults.diffusorOutput?.masterQScale !== 1 ||
        defaults.diffusorOutput?.stereoSpread !== 0 ||
        defaults.diffusorOutput?.lfo?.waveform !== 0 ||
        defaults.diffusorOutput?.lfo?.phaseDegrees !== 90 ||
        defaults.diffusorOutput?.lfo?.rateHz !== 0.5 ||
        defaults.diffusorOutput?.lfo?.tempoSync !== 0 ||
        defaults.diffusorOutput?.lfo?.division !== 4 ||
        defaults.diffusorOutput?.lfo?.depthOctaves !== 0 ||
        defaults.diffusorOutput?.envelope?.enabled !== false ||
        defaults.diffusorOutput?.envelope?.thresholdDb !== -70 ||
        defaults.diffusorOutput?.envelope?.attackMs !== 400 ||
        defaults.diffusorOutput?.envelope?.releaseMs !== 15 ||
        controls.ringModMasterMix.value !== "0" ||
        controls.duckerThreshold.value !== "-30" ||
        controls.duckerAttenuation.value !== "0" ||
        controls.duckerRelease.value !== "250" ||
        controls.bandpassMasterFrequency.value !== "1" ||
        controls.bandpassMasterQ.value !== "0" ||
        controls.filterLfoControls.waveform.value !== "0" ||
        controls.filterLfoControls.phaseDegrees.value !== "90" ||
        controls.filterLfoControls.rateMode.value !== "0" ||
        controls.filterLfoControls.rateHz.value !== "0.5" ||
        controls.filterLfoControls.division.value !== "4" ||
        controls.filterLfoControls.depthOctaves.value !== "0" ||
        controls.diffusorFilterLfoControls.waveform.value !== "0" ||
        controls.diffusorFilterLfoControls.phaseDegrees.value !== "90" ||
        controls.diffusorFilterLfoControls.rateMode.value !== "0" ||
        controls.diffusorFilterLfoControls.rateHz.value !== "0.5" ||
        controls.diffusorFilterLfoControls.division.value !== "4" ||
        controls.diffusorFilterLfoControls.depthOctaves.value !== "0" ||
        controls.diffusorSwellControls.enabled.checked ||
        controls.diffusorSwellControls.thresholdDb.value !== "-70" ||
        controls.diffusorSwellControls.attackMs.value !== "400" ||
        controls.diffusorSwellControls.releaseMs.value !== "15" ||
        controls.chorusMasterRate.value !== "1" ||
        controls.chorusMasterDepth.value !== "1" ||
        controls.lineControls.some((line) =>
          line.chorusRateHz.value !== "0.5" ||
          line.chorusDepthMs.value !== "0" ||
          line.chorusRateHz.disabled || line.chorusDepthMs.disabled) ||
        controls.ringModPanel.classList.contains("is-hidden")) {
      throw new Error("Multi-Delay category, picker ID, SUM input default, or default-off Global Mix/Ring Mod/Chorus controls are invalid.");
    }
    controls.topology.value = "2";
    updateOptions();
    if (!controls.ringModPanel.classList.contains("is-hidden") ||
        !controls.bandpassPanel.classList.contains("is-hidden") ||
        !controls.duckerPanel.classList.contains("is-hidden") ||
        controls.diffusorStereoPanel.classList.contains("is-hidden") ||
        controls.diffusorFilterLfoPanel.classList.contains("is-hidden") ||
        controls.diffusorSwellPanel.classList.contains("is-hidden") ||
        controls.diffusorFrequencyLeft.disabled ||
        controls.diffusorFilterLfoControls.depthOctaves.disabled ||
        controls.diffusorSwellControls.enabled.disabled ||
        !controls.diffusorSwellControls.thresholdDb.disabled ||
        !controls.duckerThreshold.disabled ||
        !controls.lineControls[0].ringModMix.disabled ||
        !controls.filterLfoControls.depthOctaves.disabled) {
      throw new Error("Multi-Delay Ring Mod/feedback filters must be unavailable on Quad Diffusor.");
    }
    controls.topology.value = "1";
    updateOptions();
    if (controls.ringModPanel.classList.contains("is-hidden") ||
        controls.bandpassPanel.classList.contains("is-hidden") ||
        controls.duckerPanel.classList.contains("is-hidden") ||
        !controls.diffusorStereoPanel.classList.contains("is-hidden") ||
        !controls.diffusorFilterLfoPanel.classList.contains("is-hidden") ||
        !controls.diffusorSwellPanel.classList.contains("is-hidden") ||
        !controls.diffusorFrequencyLeft.disabled ||
        !controls.diffusorFilterLfoControls.depthOctaves.disabled ||
        !controls.diffusorSwellControls.enabled.disabled ||
        !controls.diffusorSwellControls.thresholdDb.disabled ||
        controls.lineControls.some((line) => line.ringModMix.disabled)) {
      throw new Error("Multi-Delay Ring Mod and feedback filters must be available in Quad Series.");
    }
    controls.topology.value = "3";
    updateOptions();
    if (controls.duckerPanel.classList.contains("is-hidden")) {
      throw new Error("Multi-Delay Ducker must be available in Quad-Tap.");
    }
    controls.topology.value = "4";
    updateOptions();
    if (controls.bandpassPanel.classList.contains("is-hidden") ||
        !controls.duckerPanel.classList.contains("is-hidden") ||
        !controls.bandpassHint.textContent.includes("outside Quad Tap Band feedback")) {
      throw new Error("Quad Tap Band must expose its output-only band-pass controls and routing note.");
    }
    controls.topology.value = "5";
    updateOptions();
    if (!controls.duckerPanel.classList.contains("is-hidden") ||
        controls.lineControls.some((line) =>
      !line.chorusRateHz.disabled || !line.chorusDepthMs.disabled) ||
        !controls.chorusMasterRate.disabled || !controls.chorusMasterDepth.disabled) {
      throw new Error("Multi-Delay Chorus LFO controls must be disabled on Quad Tape.");
    }
    controls.topology.value = "1";
    updateOptions();
    if (controls.lineControls.some((line) =>
      line.chorusRateHz.disabled || line.chorusDepthMs.disabled) ||
        controls.chorusMasterRate.disabled || controls.chorusMasterDepth.disabled) {
      throw new Error("Multi-Delay Chorus LFO controls must be available outside Quad Tape.");
    }
    await audioContext.resume();
    stopSource(false);
    const testEnabled = previousEffectState.map((_, index) => index === 72);
    document.querySelectorAll("[data-effect]").forEach((checkbox, index) => {
      checkbox.checked = testEnabled[index];
      workletNode.port.postMessage({ type: "enable", index, value: testEnabled[index] });
    });
    const setControls = () => {
      const times = [45, 90, 135, 180];
      const pans = [0, 33, 67, 100];
      controls.lineControls.forEach((line, index) => {
        line.timeMs.value = String(times[index]);
        line.timeMode.value = "0";
        line.division.value = "4";
        line.feedback.value = "0";
        line.crossFeedback.value = "0";
        line.level.value = "100";
        line.pan.value = String(pans[index]);
        line.ringModFrequencyHz.value = "440";
        line.ringModMix.value = "0";
        line.chorusRateHz.value = "0.5";
        line.chorusDepthMs.value = "0";
        line.bandpassFrequencyHz.value = "1000";
        line.bandpassQ.value = "1";
      });
      controls.lfoControls.forEach((lfo) => {
        lfo.waveform.value = "0";
        lfo.phaseDegrees.value = "90";
        lfo.rateHz.value = "0.5";
        lfo.rateMode.value = "0";
        lfo.division.value = "4";
        lfo.depthMs.value = "0";
      });
      controls.topology.value = "0";
      controls.inputSelect.value = "2";
      controls.tempo.value = "120";
      controls.lowCut.value = "20";
      controls.lowCutSlope.value = "6";
      controls.highCut.value = "20000";
      controls.highCutSlope.value = "6";
      controls.inputGain.value = "0";
      controls.mix.value = "25";
      controls.level.value = "0";
      controls.seriesFeedback.value = "0";
      controls.seriesSend.value = "3";
      controls.seriesReturn.value = "0";
      controls.diffusorMasterTime.value = "100";
      controls.diffusorMasterFeedback.value = "50";
      controls.diffusorFrequencyLeft.value = "1000";
      controls.diffusorFrequencyRight.value = "1000";
      controls.diffusorQLeft.value = "0";
      controls.diffusorQRight.value = "0";
      controls.diffusorMasterFrequency.value = "1";
      controls.diffusorMasterQ.value = "1";
      controls.diffusorStereoSpread.value = "0";
      controls.motorSpeed.value = "1";
      controls.ringModMasterFrequency.value = "1";
      controls.ringModMasterMix.value = "0";
      controls.chorusMasterRate.value = "1";
      controls.chorusMasterDepth.value = "1";
      controls.bandpassMasterFrequency.value = "1";
      controls.bandpassMasterQ.value = "0";
      controls.duckerThreshold.value = "-30";
      controls.duckerAttenuation.value = "0";
      controls.duckerRelease.value = "250";
      controls.filterLfoControls.waveform.value = "0";
      controls.filterLfoControls.phaseDegrees.value = "90";
      controls.filterLfoControls.rateMode.value = "0";
      controls.filterLfoControls.rateHz.value = "0.5";
      controls.filterLfoControls.division.value = "4";
      controls.filterLfoControls.depthOctaves.value = "0";
      controls.diffusorFilterLfoControls.waveform.value = "0";
      controls.diffusorFilterLfoControls.phaseDegrees.value = "90";
      controls.diffusorFilterLfoControls.rateMode.value = "0";
      controls.diffusorFilterLfoControls.rateHz.value = "0.5";
      controls.diffusorFilterLfoControls.division.value = "4";
      controls.diffusorFilterLfoControls.depthOctaves.value = "0";
      controls.diffusorSwellControls.enabled.checked = false;
      controls.diffusorSwellControls.thresholdDb.value = "-70";
      controls.diffusorSwellControls.attackMs.value = "400";
      controls.diffusorSwellControls.releaseMs.value = "15";
    };
    const captureAt = async (
      enabled, offsetPoints, ringModEnabled = false, chorusEnabled = false,
      bandpassMasterQ = null, bandpassLfoDepthOctaves = null,
      duckerSettings = null, diffusorSettings = null, inputSelect = null,
      cutSlopeSettings = null,
    ) => {
      setControls();
      controls.globalMixEnabled.checked = enabled;
      controls.globalMixOffset.value = String(offsetPoints);
      if (duckerSettings) {
        controls.topology.value = String(duckerSettings.topology);
        controls.mix.value = String(duckerSettings.mix);
        controls.duckerThreshold.value = String(duckerSettings.thresholdDb);
        controls.duckerAttenuation.value =
          String(duckerSettings.attenuationDb);
        controls.duckerRelease.value = String(duckerSettings.releaseMs);
      }
      if (diffusorSettings) {
        controls.topology.value = "2";
        controls.mix.value = String(diffusorSettings.mix);
        controls.diffusorMasterFeedback.value =
          String(diffusorSettings.masterFeedbackPercent ?? 50);
        controls.diffusorFrequencyLeft.value =
          String(diffusorSettings.frequencyLeftHz);
        controls.diffusorFrequencyRight.value =
          String(diffusorSettings.frequencyRightHz);
        controls.diffusorQLeft.value = String(diffusorSettings.qLeft);
        controls.diffusorQRight.value = String(diffusorSettings.qRight);
        controls.diffusorMasterFrequency.value =
          String(diffusorSettings.masterFrequencyScale ?? 1);
        controls.diffusorMasterQ.value =
          String(diffusorSettings.masterQScale ?? 1);
        controls.diffusorStereoSpread.value =
          String(diffusorSettings.spreadPercent);
        if (diffusorSettings.filterLfoDepthOctaves !== undefined) {
          controls.diffusorFilterLfoControls.waveform.value = "0";
          controls.diffusorFilterLfoControls.phaseDegrees.value = "90";
          controls.diffusorFilterLfoControls.rateMode.value = "0";
          controls.diffusorFilterLfoControls.rateHz.value = "3";
          controls.diffusorFilterLfoControls.division.value = "4";
          controls.diffusorFilterLfoControls.depthOctaves.value =
            String(diffusorSettings.filterLfoDepthOctaves);
        }
        if (diffusorSettings.timeLfoDepthMs !== undefined) {
          const timeLfo = controls.lfoControls[0];
          timeLfo.waveform.value = "0";
          timeLfo.phaseDegrees.value = "90";
          timeLfo.rateMode.value = "0";
          timeLfo.rateHz.value = "3";
          timeLfo.depthMs.value = String(diffusorSettings.timeLfoDepthMs);
        }
        if (diffusorSettings.swell) {
          const swell = diffusorSettings.swell;
          controls.diffusorSwellControls.enabled.checked = !!swell.enabled;
          controls.diffusorSwellControls.thresholdDb.value =
            String(swell.thresholdDb ?? -70);
          controls.diffusorSwellControls.attackMs.value =
            String(swell.attackMs ?? 400);
          controls.diffusorSwellControls.releaseMs.value =
            String(swell.releaseMs ?? 15);
        }
      }
      if (inputSelect !== null) {
        controls.inputSelect.value = String(inputSelect);
        controls.topology.value = "3";
        controls.mix.value = "100";
        controls.lineControls.forEach((line, index) => {
          line.level.value = index === 0 ? "100" : "0";
          line.pan.value = "50";
        });
      }
      if (cutSlopeSettings) {
        controls.topology.value = "3";
        controls.inputSelect.value = "2";
        controls.mix.value = "100";
        controls.lowCut.value = String(cutSlopeSettings.lowCutHz);
        controls.lowCutSlope.value = String(cutSlopeSettings.lowCutSlope);
        controls.highCut.value = String(cutSlopeSettings.highCutHz);
        controls.highCutSlope.value = String(cutSlopeSettings.highCutSlope);
        controls.lineControls.forEach((line, index) => {
          line.level.value = index === 0 ? "100" : "0";
          line.pan.value = "50";
          line.feedback.value = "0";
          line.crossFeedback.value = "0";
        });
      }
      if (chorusEnabled) {
        controls.lineControls[0].timeMs.value = "10";
        controls.lineControls[0].chorusRateHz.value = "2";
        controls.lineControls[0].chorusDepthMs.value = "4";
      }
      if (ringModEnabled) {
        controls.lineControls[0].ringModFrequencyHz.value = "713";
        controls.lineControls[0].ringModMix.value = "100";
        controls.ringModMasterFrequency.value = "1.25";
        controls.ringModMasterMix.value = "100";
      }
      if (bandpassMasterQ !== null) {
        controls.topology.value = "3";
        controls.lineControls.forEach((line, index) => {
          line.level.value = index === 0 ? "100" : "0";
        });
        controls.lineControls[0].timeMs.value = "10";
        controls.lineControls[0].feedback.value = "45";
        controls.lineControls[0].bandpassFrequencyHz.value = "587";
        controls.lineControls[0].bandpassQ.value = "2";
        controls.bandpassMasterQ.value = String(bandpassMasterQ);
        if (bandpassLfoDepthOctaves !== null) {
          controls.filterLfoControls.rateHz.value = "7";
          controls.filterLfoControls.depthOctaves.value =
            String(bandpassLfoDepthOctaves);
        }
      }
      updateOptions();
      await waitForBarrier();
      workletNode.port.postMessage({ type: "reset" });
      workletNode.port.postMessage({
        type: "capture-reset",
        startOnInput: true,
        resetChainAtInput: true,
      });
      await waitForBarrier();
      Atomics.store(captureView, 0, 0);
      Atomics.store(captureView, 1, 0);
      setPlaybackOffset(0);
      playButton.click();
      await Promise.race([
        getPlayTask(),
        new Promise((_, reject) => setTimeout(
          () => reject(new Error("Timed out starting Multitap Global Mix playback.")), 5000,
        )),
      ]);
      await waitForCapture(captureView, reference.samples.length);
      stopSource(false);
      const output = Float32Array.from(
        new Float32Array(captureBuffer, 0, reference.samples.length),
      );
      for (let i = 0; i < output.length; i += 1) {
        if (!Number.isFinite(output[i])) {
          throw new Error(`Multitap Global Mix output is not finite at sample ${i}.`);
        }
      }
      return output;
    };
    if (context.capacityOnly) {
      const output = await captureAt(false, 0);
      let peak = 0;
      let squared = 0;
      for (const sample of output) {
        peak = Math.max(peak, Math.abs(sample));
        squared += sample * sample;
      }
      const rms = Math.sqrt(squared / Math.max(1, output.length));
      if (peak < 0.001 || rms < 0.0001) {
        throw new Error(
          `Multi-Delay capacity Play produced no measurable guitar output (peak ${peak}, RMS ${rms}).`,
        );
      }
      return {
        category: "Delay",
        effectIndex: 72,
        effectMemoryBytes: memoryByEffect[72],
        maximumLineTimeMs: controls.lineControls[0].timeMs.max,
        timeLimit: controls.timeLimit.textContent,
        playPath: "normal browser Play button",
        frames: reference.frames,
        peak,
        rms,
      };
    }
    const baseline = await captureAt(false, 0);
    const repeatedBaseline = await captureAt(false, 0);
    const baselineRepeatRms = rmsDifference(
      baseline, repeatedBaseline, reference.channels,
    );
    const storedDisabled = await captureAt(false, 20);
    const enabled = await captureAt(true, 20);
    const inputLeft = await captureAt(false, 0, false, false,
      null, null, null, null, 0);
    const inputRight = await captureAt(false, 0, false, false,
      null, null, null, null, 1);
    const inputSum = await captureAt(false, 0, false, false,
      null, null, null, null, 2);
    const syntheticInput = audioContext.createBuffer(
      2, decodedAudio.length, audioContext.sampleRate,
    );
    const syntheticLeftChannel = syntheticInput.getChannelData(0);
    const syntheticRightChannel = syntheticInput.getChannelData(1);
    for (let frame = 0; frame < syntheticInput.length; frame += 1) {
      const time = frame / audioContext.sampleRate;
      syntheticLeftChannel[frame] = 0.25 * Math.sin(2 * Math.PI * 220 * time);
      syntheticRightChannel[frame] = 0.25 * Math.sin(2 * Math.PI * 440 * time);
    }
    setDecodedAudio(syntheticInput);
    const syntheticInputLeft = await captureAt(false, 0, false, false,
      null, null, null, null, 0);
    const syntheticInputRight = await captureAt(false, 0, false, false,
      null, null, null, null, 1);
    const syntheticInputSum = await captureAt(false, 0, false, false,
      null, null, null, null, 2);
    setDecodedAudio(decodedAudio);
    const ringModEnabled = await captureAt(false, 0, true);
    const chorusEnabled = await captureAt(false, 0, false, true);
    const bandpassBypassed = await captureAt(false, 0, false, false, 0);
    const bandpassEnabled = await captureAt(false, 0, false, false, 1);
    const bandpassLfoEnabled = await captureAt(false, 0, false, false, 1, 1);
    const diffusorFilterOff = await captureAt(
      false, 0, false, false, null, null, null,
      { mix: 100, frequencyLeftHz: 350, frequencyRightHz: 2800,
        qLeft: 0, qRight: 0, spreadPercent: 100 },
    );
    const diffusorMono = await captureAt(
      false, 0, false, false, null, null, null,
      { mix: 100, frequencyLeftHz: 350, frequencyRightHz: 2800,
        qLeft: 1.5, qRight: 2.5, spreadPercent: 0 },
    );
    const diffusorWide = await captureAt(
      false, 0, false, false, null, null, null,
      { mix: 100, frequencyLeftHz: 350, frequencyRightHz: 2800,
        qLeft: 1.5, qRight: 2.5, spreadPercent: 100 },
    );
    const diffusorTimeLfoOff = await captureAt(
      false, 0, false, false, null, null, null,
      { mix: 100, frequencyLeftHz: 1000, frequencyRightHz: 1000,
        qLeft: 0, qRight: 0, spreadPercent: 0, timeLfoDepthMs: 0 },
    );
    const diffusorTimeLfoOn = await captureAt(
      false, 0, false, false, null, null, null,
      { mix: 100, frequencyLeftHz: 1000, frequencyRightHz: 1000,
        qLeft: 0, qRight: 0, spreadPercent: 0, timeLfoDepthMs: 4 },
    );
    const diffusorFilterLfoOff = await captureAt(
      false, 0, false, false, null, null, null,
      { mix: 100, frequencyLeftHz: 350, frequencyRightHz: 2800,
        qLeft: 1.5, qRight: 2.5, spreadPercent: 100,
        filterLfoDepthOctaves: 0 },
    );
    const diffusorFilterLfoOn = await captureAt(
      false, 0, false, false, null, null, null,
      { mix: 100, frequencyLeftHz: 350, frequencyRightHz: 2800,
        qLeft: 1.5, qRight: 2.5, spreadPercent: 100,
        filterLfoDepthOctaves: 1 },
    );
    const diffusorSwellOff = await captureAt(
      false, 0, false, false, null, null, null,
      { mix: 100, frequencyLeftHz: 1000, frequencyRightHz: 1000,
        qLeft: 0, qRight: 0, spreadPercent: 0,
        swell: { enabled: false } },
    );
    const diffusorSwellOn = await captureAt(
      false, 0, false, false, null, null, null,
      { mix: 100, frequencyLeftHz: 1000, frequencyRightHz: 1000,
        qLeft: 0, qRight: 0, spreadPercent: 0,
        swell: { enabled: true, thresholdDb: -70, attackMs: 400, releaseMs: 15 } },
    );
    const dryDiffusorSwellOff = await captureAt(
      false, 0, false, false, null, null, null,
      { mix: 0, frequencyLeftHz: 1000, frequencyRightHz: 1000,
        qLeft: 0, qRight: 0, spreadPercent: 0,
        swell: { enabled: false } },
    );
    const dryDiffusorSwellOn = await captureAt(
      false, 0, false, false, null, null, null,
      { mix: 0, frequencyLeftHz: 1000, frequencyRightHz: 1000,
        qLeft: 0, qRight: 0, spreadPercent: 0,
        swell: { enabled: true, thresholdDb: -70, attackMs: 400, releaseMs: 15 } },
    );
    const lowCutSlope6 = await captureAt(
      false, 0, false, false, null, null, null, null, null,
      { lowCutHz: 700, lowCutSlope: 6, highCutHz: 20000, highCutSlope: 6 },
    );
    const lowCutSlope36 = await captureAt(
      false, 0, false, false, null, null, null, null, null,
      { lowCutHz: 700, lowCutSlope: 36, highCutHz: 20000, highCutSlope: 6 },
    );
    const highCutSlope6 = await captureAt(
      false, 0, false, false, null, null, null, null, null,
      { lowCutHz: 0, lowCutSlope: 6, highCutHz: 2500, highCutSlope: 6 },
    );
    const highCutSlope36 = await captureAt(
      false, 0, false, false, null, null, null, null, null,
      { lowCutHz: 0, lowCutSlope: 6, highCutHz: 2500, highCutSlope: 36 },
    );
    const duckerCaptures = [];
    for (const [topology, name] of [
      [0, "quad-parallel"], [1, "quad-series"], [3, "quad-tap"],
    ]) {
      const settings = {
        topology, mix: 100, thresholdDb: -45, releaseMs: 250,
      };
      const unDucked = await captureAt(false, 0, false, false, null, null, {
        ...settings, attenuationDb: 0,
      });
      const ducked = await captureAt(false, 0, false, false, null, null, {
        ...settings, attenuationDb: 24,
      });
      const difference = rmsDifference(
        unDucked, ducked, reference.channels,
      );
      if (difference.rms < 1.0e-5) {
        throw new Error(
          `Multi-Delay Ducker did not change local-guitar Play output in ${name} (RMS ${difference.rms}).`,
        );
      }
      duckerCaptures.push({ topology: name, outputDifferenceRms: difference.rms });
    }
    const dryDuckerOff = await captureAt(false, 0, false, false, null, null, {
      topology: 0, mix: 0, thresholdDb: -45, attenuationDb: 0, releaseMs: 250,
    });
    const dryDuckerOn = await captureAt(false, 0, false, false, null, null, {
      topology: 0, mix: 0, thresholdDb: -45, attenuationDb: 24, releaseMs: 250,
    });
    const dryDuckerDifference = rmsDifference(
      dryDuckerOff, dryDuckerOn, reference.channels,
    );
    const disabledRms = rmsDifference(
      repeatedBaseline, storedDisabled, reference.channels,
    );
    const enabledRms = rmsDifference(baseline, enabled, reference.channels);
    const inputSourceDifference = rmsDifference(
      inputLeft, inputRight, reference.channels,
    );
    const selectedInputAverage = new Float32Array(inputSum.length);
    for (let index = 0; index < selectedInputAverage.length; index += 1) {
      selectedInputAverage[index] = 0.5 * (inputLeft[index] + inputRight[index]);
    }
    const inputSumAverage = rmsDifference(
      inputSum, selectedInputAverage, reference.channels,
    );
    const syntheticInputDifference = rmsDifference(
      syntheticInputLeft, syntheticInputRight, reference.channels,
    );
    const syntheticInputAverage = new Float32Array(syntheticInputSum.length);
    for (let index = 0; index < syntheticInputAverage.length; index += 1) {
      syntheticInputAverage[index] = 0.5 *
        (syntheticInputLeft[index] + syntheticInputRight[index]);
    }
    const syntheticInputSumAverage = rmsDifference(
      syntheticInputSum, syntheticInputAverage, reference.channels,
    );
    const ringModRms = rmsDifference(baseline, ringModEnabled, reference.channels);
    const chorusRms = rmsDifference(baseline, chorusEnabled, reference.channels);
    const bandpassRms = rmsDifference(
      bandpassBypassed, bandpassEnabled, reference.channels,
    );
    const bandpassLfoRms = rmsDifference(
      bandpassEnabled, bandpassLfoEnabled, reference.channels,
    );
    const diffusorFilterRms = rmsDifference(
      diffusorFilterOff, diffusorMono, reference.channels,
    );
    const diffusorSpreadRms = rmsDifference(
      diffusorMono, diffusorWide, reference.channels,
    );
    const diffusorTimeLfoRms = rmsDifference(
      diffusorTimeLfoOff, diffusorTimeLfoOn, reference.channels,
    );
    const diffusorFilterLfoRms = rmsDifference(
      diffusorFilterLfoOff, diffusorFilterLfoOn, reference.channels,
    );
    const diffusorSwellRms = rmsDifference(
      diffusorSwellOff, diffusorSwellOn, reference.channels,
    );
    const dryDiffusorSwellDifference = rmsDifference(
      dryDiffusorSwellOff, dryDiffusorSwellOn, reference.channels,
    );
    const lowCutSlopeDifference = rmsDifference(
      lowCutSlope6, lowCutSlope36, reference.channels,
    );
    const highCutSlopeDifference = rmsDifference(
      highCutSlope6, highCutSlope36, reference.channels,
    );
    if (baselineRepeatRms.rms > 1.0e-7 || baselineRepeatRms.offsetFrames !== 0 ||
        disabledRms.rms > 1.0e-7 || disabledRms.offsetFrames !== 0 ||
        enabledRms.rms < 1.0e-5 ||
        ringModRms.rms < 1.0e-5 || chorusRms.rms < 1.0e-5 ||
        bandpassRms.rms < 1.0e-5 || bandpassLfoRms.rms < 1.0e-5 ||
        diffusorFilterRms.rms < 1.0e-5 || diffusorSpreadRms.rms < 1.0e-5 ||
        diffusorTimeLfoRms.rms < 1.0e-5 || diffusorFilterLfoRms.rms < 1.0e-5 ||
        diffusorSwellRms.rms < 1.0e-5) {
      throw new Error(
        `Multi-Delay controls failed: repeated baseline RMS ${baselineRepeatRms.rms} ` +
        `(offset ${baselineRepeatRms.offsetFrames} frames), ` +
        `disabled Global Mix RMS ${disabledRms.rms} ` +
        `(offset ${disabledRms.offsetFrames} frames), enabled Global Mix RMS ` +
        `${enabledRms.rms} (offset ${enabledRms.offsetFrames} frames), Ring Mod ` +
        `RMS ${ringModRms.rms} (offset ${ringModRms.offsetFrames} frames), Chorus ` +
        `RMS ${chorusRms.rms} (offset ${chorusRms.offsetFrames} frames), Feedback BPF ` +
        `RMS ${bandpassRms.rms} (offset ${bandpassRms.offsetFrames} frames), Filter LFO ` +
        `RMS ${bandpassLfoRms.rms} (offset ${bandpassLfoRms.offsetFrames} frames), Diffusor filters ` +
        `RMS ${diffusorFilterRms.rms}, spread RMS ${diffusorSpreadRms.rms}, ` +
        `Diffusor Time LFO RMS ${diffusorTimeLfoRms.rms}, Diffusor output Filter LFO RMS ` +
        `${diffusorFilterLfoRms.rms}.`,
      );
    }
    if (inputSumAverage.rms > 1.0e-6 || inputSumAverage.offsetFrames !== 0) {
      throw new Error(
        `Multi-Delay SUM input selection must average the selected Left and Right wet paths ` +
        `(RMS ${inputSumAverage.rms}, offset ${inputSumAverage.offsetFrames}, ` +
        `slopes ${controls.lowCutSlope.value}/${controls.highCutSlope.value}, ` +
        `first samples SUM=${Array.from(inputSum.slice(0, 8)).join(",")}, ` +
        `average=${Array.from(selectedInputAverage.slice(0, 8)).join(",")}).`,
      );
    }
    if (syntheticInputDifference.rms < 1.0e-5 ||
        syntheticInputSumAverage.rms > 1.0e-6 ||
        syntheticInputSumAverage.offsetFrames !== 0) {
      throw new Error(
        `Multi-Delay input selection must route distinct stereo browser input and SUM must match the wet average (difference ${syntheticInputDifference.rms}, SUM RMS ${syntheticInputSumAverage.rms}, offset ${syntheticInputSumAverage.offsetFrames}).`,
      );
    }
    if (dryDiffusorSwellDifference.rms > 1.0e-7 ||
        dryDiffusorSwellDifference.offsetFrames !== 0) {
      throw new Error(
        `Diffusor input swell changed the dry-only Play capture (RMS ${dryDiffusorSwellDifference.rms}, offset ${dryDiffusorSwellDifference.offsetFrames}).`,
      );
    }
    if (dryDuckerDifference.rms > 1.0e-7 ||
        dryDuckerDifference.offsetFrames !== 0) {
      throw new Error(
        `Multi-Delay Ducker changed the dry-only capture (RMS ${dryDuckerDifference.rms}, offset ${dryDuckerDifference.offsetFrames}).`,
      );
    }
    if (lowCutSlopeDifference.rms < 1.0e-5 ||
        highCutSlopeDifference.rms < 1.0e-5) {
      throw new Error(
        `Multi-Delay cut slopes did not alter local guitar playback enough ` +
        `(low ${lowCutSlopeDifference.rms}, high ${highCutSlopeDifference.rms}).`,
      );
    }
    return {
      category: "Delay",
      effectIndex: 72,
      effectMemoryBytes: memoryByEffect[72],
      defaultEnabled: false,
      defaultOffsetPoints: 0,
      repeatedBaselineRms: baselineRepeatRms.rms,
      disabledOffsetRms: disabledRms.rms,
      disabledCaptureOffsetFrames: disabledRms.offsetFrames,
      enabledPlus20ppRms: enabledRms.rms,
      enabledCaptureOffsetFrames: enabledRms.offsetFrames,
      inputLeftRightOutputDifferenceRms: inputSourceDifference.rms,
      inputSumVsAverageRms: inputSumAverage.rms,
      inputSumCaptureOffsetFrames: inputSumAverage.offsetFrames,
      syntheticLeftRightOutputDifferenceRms: syntheticInputDifference.rms,
      syntheticSumVsAverageRms: syntheticInputSumAverage.rms,
      syntheticSumCaptureOffsetFrames: syntheticInputSumAverage.offsetFrames,
      ringModOutputDifferenceRms: ringModRms.rms,
      ringModCaptureOffsetFrames: ringModRms.offsetFrames,
      chorusOutputDifferenceRms: chorusRms.rms,
      chorusCaptureOffsetFrames: chorusRms.offsetFrames,
      feedbackBandpassOutputDifferenceRms: bandpassRms.rms,
      feedbackBandpassCaptureOffsetFrames: bandpassRms.offsetFrames,
      feedbackBandpassLfoOutputDifferenceRms: bandpassLfoRms.rms,
      feedbackBandpassLfoCaptureOffsetFrames: bandpassLfoRms.offsetFrames,
      diffusorFilterOutputDifferenceRms: diffusorFilterRms.rms,
      diffusorStereoSpreadOutputDifferenceRms: diffusorSpreadRms.rms,
      diffusorTimeLfoOutputDifferenceRms: diffusorTimeLfoRms.rms,
      diffusorFilterLfoOutputDifferenceRms: diffusorFilterLfoRms.rms,
      diffusorSwellOutputDifferenceRms: diffusorSwellRms.rms,
      lowCutSlope6Vs36Rms: lowCutSlopeDifference.rms,
      highCutSlope6Vs36Rms: highCutSlopeDifference.rms,
      dryDiffusorSwellOutputDifferenceRms: dryDiffusorSwellDifference.rms,
      duckerTopologies: duckerCaptures,
      dryDuckerOutputDifferenceRms: dryDuckerDifference.rms,
      channels: reference.channels,
      frames: reference.frames,
    };
  } finally {
    const workletNode = getWorkletNode();
    setDecodedAudio(originalDecodedAudio);
    stopSource(false);
    if (workletNode) {
      workletNode.port.postMessage({ type: "active", value: false });
      controls.all.forEach((control, index) => {
        if (control.type === "checkbox") control.checked = previousControls[index];
        else control.value = previousControls[index];
      });
      updateOptions();
      if (JSON.stringify(defaults) !== previousDefaults) {
        Object.assign(defaults, JSON.parse(previousDefaults));
      }
      document.querySelectorAll("[data-effect]").forEach((checkbox, index) => {
        checkbox.checked = previousEffectState[index];
        workletNode.port.postMessage({ type: "enable", index, value: previousEffectState[index] });
      });
      workletNode.port.postMessage({ type: "reset" });
      workletNode.port.postMessage({ type: "capture-reset" });
    }
  }
}
