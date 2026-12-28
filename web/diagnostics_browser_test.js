const result = document.querySelector("#browser-test-result");

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function run() {
  try {
    const { redactDiagnosticText } = await import("./diagnostics.js");
    const {
      buildBrowserPresetDiagnosticSummary,
      publishBrowserPresetDiagnosticSummary,
    } = await import("./preset_diagnostic.js");
    const panel = document.querySelector("#local-diagnostics");
    const includeDevice = document.querySelector("#diagnostics-include-device");
    const includeControls = document.querySelector("#diagnostics-include-controls");
    const includePreset = document.querySelector("#diagnostics-include-preset");
    const previewButton = document.querySelector("#diagnostics-preview");
    const downloadButton = document.querySelector("#diagnostics-download");
    const preview = document.querySelector("#diagnostics-preview-content");

    assert(panel && includeDevice && includeControls && includePreset && previewButton && downloadButton && preview,
      "The local diagnostics panel should be mounted with labelled choices and actions.");
    assert(includeDevice.labels.length > 0 && includeControls.labels.length > 0 &&
      includePreset.labels.length > 0
      && previewButton.textContent.trim() && downloadButton.textContent.trim()
      && preview.tabIndex === 0 && document.querySelector("#diagnostics-status").getAttribute("role") === "status",
    "The consent controls and report preview should have accessible labels and focus/status semantics.");
    assert(!includeDevice.checked && !includeControls.checked && !includePreset.checked,
      "Optional device, effect, and preset data must be excluded by default.");
    assert(downloadButton.disabled, "Export should remain unavailable until the user generates a preview.");
    assert(panel.textContent.toLowerCase().includes("not sent")
      && panel.textContent.toLowerCase().includes("recording"),
    "The panel should state that reports stay local and exclude recordings.");

    previewButton.click();
    const baseReport = JSON.parse(preview.textContent);
    assert(baseReport.schema === "multifx.local-diagnostic" && baseReport.schema_version === 2,
      "The report should use the new explicit schema version.");
    assert(baseReport.dsp_callback_load_percent === null,
      "The diagnostic must mark unavailable callback-load measurements as unknown, not report 0%.");
    assert(!("device" in baseReport) && !("effect_settings" in baseReport) &&
      !("preset_summary" in baseReport),
    "The default report should omit optional device, effect, and preset data.");

    const privatePreset = {
      format: "multifx.preset",
      schema_version: 3,
      id: "preset.private-user-name",
      name: "/home/kyz/private-preset.json",
      revision: 4,
      routing: { mode: "serial", input_layout: "stereo", output_layout: "stereo" },
      tempo: { bpm: 120, sync: false },
      quality: { profile: "balanced", oversampling: 1 },
      output_dsp: {
        modulation: {
          enabled: false,
          type: "chorus",
          voices: {
            chorus: { rate_hz: 1, depth_percent: 35, level_percent: 35 },
            tremolo: { rate_hz: 4, depth_percent: 55, level_percent: 100 },
            phaser: { rate_hz: 0.6, depth_percent: 55, level_percent: 65 },
            flanger: { rate_hz: 0.25, depth_percent: 35, level_percent: 35 },
          },
        },
        delay: { enabled: false, time_ms: 320, feedback_percent: 25, mix_percent: 18 },
      },
      stages: [{
        id: "stage.private-personal-id",
        effect_id: "clean-boost",
        effect_version: 1,
        enabled: true,
        parameters: [{ id: "gain_db", type: "number", value: 6 }],
      }],
      assets: [],
      controllers: [],
      scenes: [{
        id: "scene.private-id",
        name: "owner@example.test",
        overrides: [{
          stage_id: "stage.private-personal-id",
          enabled: false,
          parameters: [{ id: "gain_db", type: "number", value: 3 }],
        }],
      }],
    };
    const presetSummary = buildBrowserPresetDiagnosticSummary(privatePreset);
    assert(presetSummary.stages[0].parameters[0].value === 6 &&
      presetSummary.scenes[0].overrides[0].stage_slot === 0 &&
      presetSummary.scenes[0].overrides[0].parameters[0].value === 3,
    "The validated preset summary should keep supported effect settings and map scene overrides by slot.");
    const presetSummaryText = JSON.stringify(presetSummary);
    for (const privateText of [
      "private-user-name", "private-preset.json", "private-personal-id",
      "private-id", "owner@example.test",
    ]) {
      assert(!presetSummaryText.includes(privateText),
        `Preset summary must omit private names and IDs: ${privateText}`);
    }
    assert(!("assets" in presetSummary) && !("controllers" in presetSummary),
      "Preset summary must not attach asset references or controller/device IDs.");
    const polyPitchPresetForSummary = structuredClone(privatePreset);
    polyPitchPresetForSummary.schema_version = 13;
    polyPitchPresetForSummary.output_dsp.reverb = {
      enabled: false, mode: "room", time_seconds: 1.5,
      predelay_ms: 12, color_percent: 40, mix_percent: 15,
    };
    polyPitchPresetForSummary.output_dsp.spread = {
      enabled: false, offset_ms: 0, wobble_percent: 0,
      crossover_hz: 200, mix_percent: 100, wobble_enabled: false,
      crossover_enabled: false, diffuse_enabled: false,
    };
    polyPitchPresetForSummary.stages = [{
      id: "stage.private-poly-pitch",
      effect_id: "poly-pitch",
      effect_version: 1,
      enabled: true,
      parameters: [
        ["mode", 0], ["pitch_semitones", 7.5],
        ["expression_target_semitones", -12], ["expression_position_percent", 60],
        ["mix", 0.7], ["level_db", -1.5], ["global_mix_enabled", 1],
        ["global_mix_offset_pp", -20], ["pre_drop_pitch_semitones", 7.5],
        ["pre_drop_mix", 0.7],
      ].map(([id, value]) => ({ id, type: "number", value })),
    }];
    polyPitchPresetForSummary.scenes = [{
      id: "scene.private-poly-pitch",
      name: "Drop Tune",
      overrides: [{
        stage_id: "stage.private-poly-pitch",
        enabled: true,
        parameters: [
          { id: "mode", type: "number", value: 2 },
          { id: "pitch_semitones", type: "number", value: -12 },
          { id: "mix", type: "number", value: 1 },
          { id: "global_mix_enabled", type: "number", value: 1 },
        ],
      }],
    }];
    const polyPitchSummary = buildBrowserPresetDiagnosticSummary(polyPitchPresetForSummary);
    assert(polyPitchSummary.source_schema_version === 13 &&
      polyPitchSummary.stages[0].effect_id === "poly-pitch" &&
      polyPitchSummary.scenes[0].overrides[0].parameters.some((parameter) =>
        parameter.id === "pitch_semitones" && parameter.value === -12),
    "The diagnostic summary should accept Poly Pitch v13 stages and Drop Tune scenes.");
    const v4PresetForSummary = structuredClone(privatePreset);
    v4PresetForSummary.schema_version = 4;
    v4PresetForSummary.output_dsp.reverb = {
      enabled: true, mode: "plate", time_seconds: 2.4,
      predelay_ms: 18, color_percent: 52, mix_percent: 28,
    };
    v4PresetForSummary.scenes[0].output_dsp = structuredClone(
      v4PresetForSummary.output_dsp,
    );
    const v4PresetSummary = buildBrowserPresetDiagnosticSummary(v4PresetForSummary);
    assert(v4PresetSummary.source_schema_version === 4 &&
      v4PresetSummary.output_dsp.reverb.mode === "plate" &&
      v4PresetSummary.scenes[0].output_dsp.reverb.mix_percent === 28,
    "The diagnostic summary should preserve safe native-v4 post-chain reverb settings.");
    const springPresetForSummary = structuredClone(v4PresetForSummary);
    springPresetForSummary.schema_version = 5;
    springPresetForSummary.output_dsp.reverb.mode = "spring";
    springPresetForSummary.scenes[0].output_dsp.reverb.mode = "spring";
    const springPresetSummary = buildBrowserPresetDiagnosticSummary(
      springPresetForSummary,
    );
    assert(springPresetSummary.source_schema_version === 5 &&
      springPresetSummary.output_dsp.reverb.mode === "spring" &&
      springPresetSummary.scenes[0].output_dsp.reverb.mode === "spring",
    "The diagnostic summary should preserve schema-v5 Spring output settings.");
    const spreadPresetForSummary = structuredClone(springPresetForSummary);
    spreadPresetForSummary.schema_version = 6;
    const spreadParameters = {
      enabled: true,
      offset_ms: 12.5,
      wobble_percent: 37,
      crossover_hz: 165,
      mix_percent: 85,
      wobble_enabled: true,
      crossover_enabled: true,
      diffuse_enabled: false,
    };
    spreadPresetForSummary.output_dsp.spread = structuredClone(spreadParameters);
    spreadPresetForSummary.scenes[0].output_dsp.spread = structuredClone(
      spreadParameters,
    );
    const spreadPresetSummary = buildBrowserPresetDiagnosticSummary(
      spreadPresetForSummary,
    );
    assert(spreadPresetSummary.source_schema_version === 6 &&
      spreadPresetSummary.output_dsp.spread.offset_ms === 12.5 &&
      spreadPresetSummary.scenes[0].output_dsp.spread.enabled === true,
    "The diagnostic summary should preserve validated native-v6 Stereo Spread settings.");
    const monoGuitarSynthPresetForSummary = structuredClone(spreadPresetForSummary);
    monoGuitarSynthPresetForSummary.schema_version = 11;
    monoGuitarSynthPresetForSummary.stages = [{
      id: "private-mono-synth-stage",
      effect_id: "mono-guitar-synth",
      effect_version: 1,
      enabled: true,
      parameters: Object.entries({
        waveform: "pwm", mix: 0.4, level: 0.85, gate_threshold_db: -36,
        attack_ms: 12, release_ms: 300, portamento_ms: 24,
        arpeggiator_enabled: true, arpeggiator_steps: 5,
        arpeggiator_division: "free", arpeggiator_tempo_bpm: 300,
        arpeggiator_gate_percent: 55, arpeggiator_release_ms: 12,
        arpeggiator_free_step_ms: 700,
        ...Object.fromEntries(Array.from({ length: 16 }, (_, index) => [
          `arp_step_${index + 1}_semitones`, index === 15 ? 24 : index - 3,
        ])),
      }).map(([id, value]) => ({
        id,
        type: typeof value === "boolean" ? "boolean"
          : typeof value === "number" ? "number" : "choice",
        value,
      })),
    }];
    monoGuitarSynthPresetForSummary.scenes = [{
      id: "private-mono-synth-scene",
      name: "private mono synth scene",
      output_dsp: structuredClone(monoGuitarSynthPresetForSummary.output_dsp),
      overrides: [{
        stage_id: "private-mono-synth-stage",
        enabled: false,
        parameters: [
          { id: "waveform", type: "choice", value: "square" },
          { id: "arp_step_16_semitones", type: "number", value: -24 },
        ],
      }],
    }];
    const monoGuitarSynthPresetSummary = buildBrowserPresetDiagnosticSummary(
      monoGuitarSynthPresetForSummary,
    );
    const monoSynthSummaryParameters = new Map(
      monoGuitarSynthPresetSummary.stages[0].parameters.map((parameter) =>
        [parameter.id, parameter.value]),
    );
    const monoSynthSummaryOverride =
      monoGuitarSynthPresetSummary.scenes[0].overrides[0];
    assert(monoGuitarSynthPresetSummary.source_schema_version === 11 &&
      monoSynthSummaryParameters.size === 30 &&
      monoSynthSummaryParameters.get("waveform") === "pwm" &&
      monoSynthSummaryParameters.get("arpeggiator_enabled") === true &&
      monoSynthSummaryParameters.get("arp_step_16_semitones") === 24 &&
      monoSynthSummaryOverride.enabled === false &&
      monoSynthSummaryOverride.parameters.find((parameter) =>
        parameter.id === "arp_step_16_semitones")?.value === -24 &&
      !JSON.stringify(monoGuitarSynthPresetSummary).includes("private-mono-synth"),
    "Native-v11 diagnostic summaries should safely retain all 30 Mono Guitar Synth controls and scene overrides while redacting source IDs.");
    const monoGuitarSynthV2PresetForSummary =
      structuredClone(monoGuitarSynthPresetForSummary);
    monoGuitarSynthV2PresetForSummary.stages[0].effect_version = 2;
    monoGuitarSynthV2PresetForSummary.stages[0].parameters.find(
      (parameter) => parameter.id === "waveform",
    ).value = "organ";
    monoGuitarSynthV2PresetForSummary.scenes[0].overrides[0]
      .parameters[0].value = "organ";
    const monoGuitarSynthV2Summary = buildBrowserPresetDiagnosticSummary(
      monoGuitarSynthV2PresetForSummary,
    );
    assert(monoGuitarSynthV2Summary.stages[0].effect_version === 2 &&
      monoGuitarSynthV2Summary.stages[0].parameters.find(
        (parameter) => parameter.id === "waveform",
      )?.value === "organ" &&
      monoGuitarSynthV2Summary.scenes[0].overrides[0].parameters.find(
        (parameter) => parameter.id === "waveform",
      )?.value === "organ",
    "Native-v11 diagnostic summaries should preserve the versioned additive-organ waveform in the base stage and scene override.");
    const monoGuitarSynthV3PresetForSummary =
      structuredClone(monoGuitarSynthV2PresetForSummary);
    monoGuitarSynthV3PresetForSummary.schema_version = 13;
    monoGuitarSynthV3PresetForSummary.stages[0].effect_version = 3;
    monoGuitarSynthV3PresetForSummary.stages[0].parameters.find(
      (parameter) => parameter.id === "waveform",
    ).value = "fm-four-operator";
    monoGuitarSynthV3PresetForSummary.stages[0].parameters.push(
      { id: "fm_algorithm", type: "choice", value: "routing-12" },
      { id: "fm_index", type: "number", value: 1.5 },
      ...[1, 2, 3, 3.5].map((value, index) => ({
        id: `fm_op${index + 1}_ratio`, type: "number", value,
      })),
      ...[1, 0.75, 0.5, 0.65].map((value, index) => ({
        id: `fm_op${index + 1}_level`, type: "number", value,
      })),
      ...[0, 0, 0, 0.4].map((value, index) => ({
        id: `fm_op${index + 1}_feedback`, type: "number", value,
      })),
    );
    monoGuitarSynthV3PresetForSummary.scenes[0].overrides[0].parameters.push(
      { id: "fm_algorithm", type: "choice", value: "routing-10" },
      { id: "fm_op4_feedback", type: "number", value: 0.3 },
    );
    const monoGuitarSynthV3Summary = buildBrowserPresetDiagnosticSummary(
      monoGuitarSynthV3PresetForSummary,
    );
    const monoSynthV3SummaryParameters = new Map(
      monoGuitarSynthV3Summary.stages[0].parameters.map((parameter) =>
        [parameter.id, parameter.value]),
    );
    assert(monoGuitarSynthV3Summary.source_schema_version === 13 &&
      monoGuitarSynthV3Summary.stages[0].effect_version === 3 &&
      monoSynthV3SummaryParameters.size === 44 &&
      monoSynthV3SummaryParameters.get("waveform") === "fm-four-operator" &&
      monoSynthV3SummaryParameters.get("fm_algorithm") === "routing-12" &&
      monoSynthV3SummaryParameters.get("fm_index") === 1.5 &&
      monoSynthV3SummaryParameters.get("fm_op4_ratio") === 3.5 &&
      monoSynthV3SummaryParameters.get("fm_op4_level") === 0.65 &&
      monoSynthV3SummaryParameters.get("fm_op4_feedback") === 0.4 &&
      monoGuitarSynthV3Summary.scenes[0].overrides[0].parameters.find(
        (parameter) => parameter.id === "fm_algorithm",
      )?.value === "routing-10" &&
      monoGuitarSynthV3Summary.scenes[0].overrides[0].parameters.find(
        (parameter) => parameter.id === "fm_op4_feedback",
      )?.value === 0.3,
    "Native-v13 diagnostics should preserve all 44 Mono Guitar Synth v3 controls and scene overrides.");
    const monoGuitarSynthV3BeforeSchema13 =
      structuredClone(monoGuitarSynthV3PresetForSummary);
    monoGuitarSynthV3BeforeSchema13.schema_version = 12;
    let v3BeforeSchema13SummaryRejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(monoGuitarSynthV3BeforeSchema13);
    } catch {
      v3BeforeSchema13SummaryRejected = true;
    }
    assert(v3BeforeSchema13SummaryRejected,
      "Native-v13 diagnostics must reject the Mono Guitar Synth v3 stage in schema v12.");
    const organInMonoGuitarSynthV1 =
      structuredClone(monoGuitarSynthPresetForSummary);
    organInMonoGuitarSynthV1.stages[0].parameters.find(
      (parameter) => parameter.id === "waveform",
    ).value = "organ";
    let v1OrganSummaryRejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(organInMonoGuitarSynthV1);
    } catch {
      v1OrganSummaryRejected = true;
    }
    assert(v1OrganSummaryRejected,
      "Native-v11 v1 diagnostics must reject the v2-only additive-organ waveform.");
    const peakMaximizePresetForSummary = structuredClone(spreadPresetForSummary);
    peakMaximizePresetForSummary.schema_version = 8;
    peakMaximizePresetForSummary.stages.push({
      id: "private-mbc-stage",
      effect_id: "multiband-compressor",
      effect_version: 1,
      enabled: true,
      parameters: [{ id: "peak_maximize", type: "boolean", value: true }],
    });
    peakMaximizePresetForSummary.scenes[0].overrides.push({
      stage_id: "private-mbc-stage",
      enabled: true,
      parameters: [{ id: "peak_maximize", type: "boolean", value: false }],
    });
    const peakMaximizePresetSummary = buildBrowserPresetDiagnosticSummary(
      peakMaximizePresetForSummary,
    );
    assert(peakMaximizePresetSummary.source_schema_version === 8 &&
      peakMaximizePresetSummary.stages[1].parameters[0].value === true &&
      peakMaximizePresetSummary.scenes[0].overrides[1].parameters[0].value === false,
    "The diagnostic summary should preserve native-v8 MBC boolean state safely.");
    const mbcMixPresetForSummary = structuredClone(peakMaximizePresetForSummary);
    mbcMixPresetForSummary.schema_version = 9;
    mbcMixPresetForSummary.stages[1].parameters.push({
      id: "mix", type: "number", value: 0.6,
    });
    mbcMixPresetForSummary.scenes[0].overrides[1].parameters.push({
      id: "mix", type: "number", value: 0.4,
    });
    const mbcMixPresetSummary = buildBrowserPresetDiagnosticSummary(
      mbcMixPresetForSummary,
    );
    assert(mbcMixPresetSummary.source_schema_version === 9 &&
      mbcMixPresetSummary.stages[1].parameters[1].id === "mix" &&
      mbcMixPresetSummary.stages[1].parameters[1].value === 0.6 &&
      mbcMixPresetSummary.scenes[0].overrides[1].parameters[1].value === 0.4,
    "The diagnostic summary should preserve native-v9 MBC base and scene Mix values.");
    const mixInV8Preset = structuredClone(peakMaximizePresetForSummary);
    mixInV8Preset.stages[1].parameters.push({
      id: "mix", type: "number", value: 0.5,
    });
    let mixInV8SummaryRejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(mixInV8Preset);
    } catch {
      mixInV8SummaryRejected = true;
    }
    assert(mixInV8SummaryRejected,
      "The diagnostic summary must reject MBC Mix in a native-v8 preset.");
    const invalidV9MixPreset = structuredClone(mbcMixPresetForSummary);
    invalidV9MixPreset.stages[1].parameters[1].value = 1.01;
    let invalidV9MixSummaryRejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(invalidV9MixPreset);
    } catch {
      invalidV9MixSummaryRejected = true;
    }
    assert(invalidV9MixSummaryRejected,
      "The diagnostic summary must reject out-of-range native-v9 MBC Mix values.");
    const spreadInV5Preset = structuredClone(spreadPresetForSummary);
    spreadInV5Preset.schema_version = 5;
    let spreadInV5Rejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(spreadInV5Preset);
    } catch {
      spreadInV5Rejected = true;
    }
    assert(spreadInV5Rejected,
      "The diagnostic summary must reject Stereo Spread in a native-v5 preset.");
    const missingV6Spread = structuredClone(spreadPresetForSummary);
    delete missingV6Spread.output_dsp.spread;
    let missingV6SpreadRejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(missingV6Spread);
    } catch {
      missingV6SpreadRejected = true;
    }
    assert(missingV6SpreadRejected,
      "The diagnostic summary must reject a native-v6 preset without its required Stereo Spread state.");
    const springInV4Preset = structuredClone(v4PresetForSummary);
    springInV4Preset.output_dsp.reverb.mode = "spring";
    let springInV4Rejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(springInV4Preset);
    } catch {
      springInV4Rejected = true;
    }
    assert(springInV4Rejected,
      "The diagnostic summary must reject Spring in a native-v4 preset.");
    const futureOutputDspInV3 = structuredClone(privatePreset);
    futureOutputDspInV3.output_dsp.reverb =
      structuredClone(v4PresetForSummary.output_dsp.reverb);
    let futureOutputDspV3Rejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(futureOutputDspInV3);
    } catch {
      futureOutputDspV3Rejected = true;
    }
    assert(futureOutputDspV3Rejected,
      "A native-v3 diagnostic must reject a native-v4 reverb field.");
    const malformedV4Preset = structuredClone(v4PresetForSummary);
    malformedV4Preset.output_dsp.reverb.time_seconds = 10.1;
    let malformedV4Rejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(malformedV4Preset);
    } catch {
      malformedV4Rejected = true;
    }
    assert(malformedV4Rejected,
      "The diagnostic summary should reject out-of-range native-v4 reverb values.");
    const assetBearingPreset = structuredClone(privatePreset);
    assetBearingPreset.assets = [{
      id: "asset.private", kind: "nam_model", path: "models/private.nam",
      sha256: "a".repeat(64),
      provenance: { origin: "private-origin", license: "private-license", attribution: "private-owner" },
    }];
    let assetPresetRejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(assetBearingPreset);
    } catch {
      assetPresetRejected = true;
    }
    assert(assetPresetRejected,
      "Preset summaries must fail closed when a native document contains asset references.");
    const localNamPreset = structuredClone(privatePreset);
    localNamPreset.output_dsp = structuredClone(spreadPresetForSummary.output_dsp);
    localNamPreset.schema_version = 10;
    localNamPreset.stages = [{
      id: "stage.private-nam-id",
      effect_id: "nam-amp",
      effect_version: 1,
      enabled: true,
      parameters: [
        { id: "model", type: "asset", value: "asset.private" },
        { id: "input_compensation_db", type: "number", value: 6 },
        { id: "normalization_enabled", type: "boolean", value: true },
        { id: "normalization_trim_db", type: "number", value: 2.5 },
        { id: "amp_eq_enabled", type: "boolean", value: true },
        { id: "amp_eq_bass_db", type: "number", value: 3 },
        { id: "amp_eq_low_cut_enabled", type: "boolean", value: true },
        { id: "amp_eq_low_cut_hz", type: "number", value: 100 },
        { id: "amp_eq_low_mid_hz", type: "number", value: 420 },
        { id: "amp_eq_low_mid_q", type: "number", value: 0.8 },
      ],
    }];
    localNamPreset.assets = [{
      id: "asset.private", kind: "nam_model", path: "models/private.nam",
      sha256: "a".repeat(64),
      provenance: { origin: "private-origin", license: "private-license", attribution: "private-owner" },
    }];
    localNamPreset.scenes = [{
      id: "scene.private-nam-scene",
      name: "private-nam-scene-name",
      overrides: [{
        stage_id: "stage.private-nam-id", enabled: false,
        parameters: [
          { id: "input_compensation_db", type: "number", value: -6 },
          { id: "normalization_enabled", type: "boolean", value: false },
          { id: "normalization_trim_db", type: "number", value: -1.5 },
          { id: "amp_eq_treble_db", type: "number", value: -2 },
          { id: "amp_eq_high_cut_enabled", type: "boolean", value: true },
          { id: "amp_eq_high_cut_hz", type: "number", value: 6500 },
          { id: "amp_eq_presence_q", type: "number", value: 1.2 },
        ],
      }],
    }];
    const localNamSummary = buildBrowserPresetDiagnosticSummary(localNamPreset);
    const localNamSummaryText = JSON.stringify(localNamSummary);
    assert(localNamSummary.stages[0].effect_id === "nam-amp" &&
      localNamSummary.stages[0].has_model_asset === true &&
      localNamSummary.stages[0].parameters.length === 0 &&
      localNamSummary.scenes[0].overrides[0].enabled === false &&
      localNamSummary.scenes[0].overrides[0].parameters.length === 0 &&
      !localNamSummaryText.includes("input_compensation_db") &&
      !localNamSummaryText.includes("normalization_") &&
      !localNamSummaryText.includes("amp_eq_"),
    "A valid final NAM stage should summarize only its presence and scene bypass state.");
    for (const privateText of [
      "private-nam-id", "private-nam-scene-name", "private-origin",
      "private-license", "private-owner", "models/private.nam", "a".repeat(64),
    ]) {
      assert(!localNamSummaryText.includes(privateText),
        `NAM diagnostic summaries must omit asset paths, hashes, provenance, and private labels: ${privateText}`);
    }
    const liteNamPreset = structuredClone(localNamPreset);
    liteNamPreset.schema_version = 10;
    liteNamPreset.output_dsp = structuredClone(spreadPresetForSummary.output_dsp);
    liteNamPreset.stages[0].effect_version = 2;
    liteNamPreset.stages[0].parameters.push(
      { id: "model_quality", type: "choice", value: "lite" },
      { id: "model_quality_sha256", type: "string", value: "a".repeat(64) },
    );
    const liteNamSummary = buildBrowserPresetDiagnosticSummary(liteNamPreset);
    const liteNamSummaryText = JSON.stringify(liteNamSummary);
    assert(liteNamSummary.stages[0].effect_version === 2 &&
      liteNamSummary.stages[0].model_quality === "lite" &&
      !liteNamSummaryText.includes("a".repeat(64)),
    "The diagnostic summary should report Full/Lite without exposing the exact model hash.");
    const currentNativeNamPreset = structuredClone(liteNamPreset);
    currentNativeNamPreset.schema_version = 11;
    const currentNativeNamSummary = buildBrowserPresetDiagnosticSummary(
      currentNativeNamPreset,
    );
    assert(currentNativeNamSummary.source_schema_version === 11 &&
      currentNativeNamSummary.stages[0].model_quality === "lite",
    "The diagnostic summary should accept the current native-v11 NAM preset while redacting per-model settings.");
    const mismatchedNamQualityHash = structuredClone(liteNamPreset);
    mismatchedNamQualityHash.stages[0].parameters.find((parameter) =>
      parameter.id === "model_quality_sha256").value = "b".repeat(64);
    let mismatchedNamQualityHashRejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(mismatchedNamQualityHash);
    } catch {
      mismatchedNamQualityHashRejected = true;
    }
    assert(mismatchedNamQualityHashRejected,
      "The diagnostic summary must reject NAM quality bound to another asset hash.");
    const outOfRangeNamCompensation = structuredClone(localNamPreset);
    outOfRangeNamCompensation.stages[0].parameters[1].value = 24.01;
    let outOfRangeNamCompensationRejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(outOfRangeNamCompensation);
    } catch {
      outOfRangeNamCompensationRejected = true;
    }
    assert(outOfRangeNamCompensationRejected,
      "NAM diagnostic validation must reject input compensation outside -24..+24 dB.");
    const outOfRangeNamNormalization = structuredClone(localNamPreset);
    outOfRangeNamNormalization.stages[0].parameters.find((parameter) =>
      parameter.id === "normalization_trim_db").value = 24.01;
    let outOfRangeNamNormalizationRejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(outOfRangeNamNormalization);
    } catch {
      outOfRangeNamNormalizationRejected = true;
    }
    assert(outOfRangeNamNormalizationRejected,
      "NAM diagnostic validation must reject normalization trim outside -24..+24 dB.");
    const outOfRangeNamAmpEq = structuredClone(localNamPreset);
    outOfRangeNamAmpEq.stages[0].parameters.find((parameter) =>
      parameter.id === "amp_eq_low_mid_q").value = 4.01;
    let outOfRangeNamAmpEqRejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(outOfRangeNamAmpEq);
    } catch {
      outOfRangeNamAmpEqRejected = true;
    }
    assert(outOfRangeNamAmpEqRejected,
      "NAM diagnostic validation must reject Amp EQ Q outside its supported range.");
    const oldNamPostProcessing = structuredClone(localNamPreset);
    oldNamPostProcessing.schema_version = 6;
    let oldNamPostProcessingRejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(oldNamPostProcessing);
    } catch {
      oldNamPostProcessingRejected = true;
    }
    assert(oldNamPostProcessingRejected,
      "Pre-v7 NAM presets must reject non-neutral model post-processing values.");
    const invalidPresetSetting = structuredClone(privatePreset);
    invalidPresetSetting.stages[0].parameters[0].value = 25;
    let invalidPresetRejected = false;
    try {
      buildBrowserPresetDiagnosticSummary(invalidPresetSetting);
    } catch {
      invalidPresetRejected = true;
    }
    assert(invalidPresetRejected,
      "Preset summaries must reject values outside the supported native effect range.");
    publishBrowserPresetDiagnosticSummary(privatePreset);
    includePreset.checked = true;
    includePreset.dispatchEvent(new Event("change", { bubbles: true }));
    assert(downloadButton.disabled,
      "Choosing preset diagnostics should invalidate any existing preview.");
    previewButton.click();
    const withPresetReport = JSON.parse(preview.textContent);
    assert(withPresetReport.schema_version === 2 &&
      withPresetReport.preset_summary.stages[0].parameters[0].value === 6,
    "Explicit opt-in should attach the validated preset summary to the version-2 report.");
    for (const privateText of [
      "private-user-name", "private-preset.json", "private-personal-id",
      "private-id", "owner@example.test",
    ]) {
      assert(!preview.textContent.includes(privateText),
        `Diagnostic preview must omit private preset text: ${privateText}`);
    }
    includePreset.checked = false;
    includePreset.dispatchEvent(new Event("change", { bubbles: true }));
    previewButton.click();

    includeDevice.checked = true;
    includeDevice.dispatchEvent(new Event("change", { bubbles: true }));
    includeControls.checked = true;
    includeControls.dispatchEvent(new Event("change", { bubbles: true }));
    assert(downloadButton.disabled, "Changing inclusion choices should invalidate the prior preview.");
    previewButton.click();
    const fullReport = JSON.parse(preview.textContent);
    assert(fullReport.device.sample_rate_hz === 48000 && fullReport.device.block_size_frames === 128,
      "Device data should use only the coarse displayed sample rate and block size.");
    assert(["Android", "iOS", "Windows", "macOS", "Linux", "Other"].includes(fullReport.device.os_family)
      && typeof fullReport.device.browser.family === "string"
      && !("user_agent" in fullReport.device) && !("device_id" in fullReport.device),
    "Device details should use coarse platform/browser fields without a full user-agent or device ID.");
    assert(fullReport.effect_settings.enabled_effects.some((effect) => effect.id === 9 && effect.enabled),
      "The optional effect snapshot should contain the selected stable effect ID and bypass state.");
    assert(fullReport.effect_settings.controls["clean-boost-gain-db"] === 12,
      "The optional effect snapshot should include current numeric controls.");
    assert(fullReport.effect_settings.controls["tape-echo-record-level"] === 25,
      "A musical effect parameter containing the word record should not be mistaken for recording data.");
    assert(fullReport.effect_settings.controls["global-bypass"] === true,
      "Boolean effect-chain state should be represented as a boolean.");
    assert(fullReport.effect_settings.controls["saved-profile"] === "[REDACTED_PATH]",
      "Private paths in a selected option must be redacted before preview.");
    for (const forbidden of ["api-token", "api-key", "model-bytes", "recording-data", "file-name"]) {
      assert(!(forbidden in fullReport.effect_settings.controls), `${forbidden} must never be included.`);
    }
    const serialized = JSON.stringify(fullReport);
    assert(!serialized.includes("/home/kyz") && !serialized.includes("private-guitar.wav")
      && !serialized.includes("private-profile") && !serialized.includes("1234")
      && !serialized.includes("67890"),
    "The preview must not expose the fixture's private paths, filenames, or token-like value.");
    assert(redactDiagnosticText("path=/home/kyz/private/report token=abc123")
      === "path=[REDACTED_PATH] token=[REDACTED]",
    "The redactor should remove POSIX paths and secret-shaped text.");
    assert(redactDiagnosticText("contact=private@example.test") === "contact=[REDACTED_EMAIL]",
      "The redactor should remove email addresses from free-form selected values.");
    assert(redactDiagnosticText("source=C:\\Users\\kyz\\model.nam") === "source=[REDACTED_PATH]"
      && redactDiagnosticText("file=file:///home/kyz/private.wav") === "file=[REDACTED_PATH]",
    "The redactor should cover Windows paths and file URLs.");
    const pathSamples = [
      redactDiagnosticText("/home/kyz/My Documents/private profile.wav"),
      redactDiagnosticText("C:\\Users\\kyz\\My Documents\\private.wav"),
      redactDiagnosticText("profiles/private/rig.json"),
    ];
    assert(pathSamples.every((sample) => sample === "[REDACTED_PATH]"),
      `Whole selected path-like values should be redacted: ${JSON.stringify(pathSamples)}`);
    assert(window.__diagnosticAudioContextCreates === 0,
      "Generating a diagnostic report must not initialize audio.");
    assert(window.__diagnosticNetworkCalls === 0 && window.__diagnosticDeviceRequests === 0,
      "Generating a report must not send a network request or ask for audio-device access.");

    const chain = document.querySelector(".chain-panel");
    for (let index = 0; index < 140; index += 1) {
      const extra = document.createElement("input");
      extra.type = "range";
      extra.id = `extra-control-${index}`;
      extra.value = String(index);
      chain.append(extra);
    }
    document.querySelector("#clean-boost-gain-db").value = "13";
    document.querySelector("#clean-boost-gain-db").dispatchEvent(new Event("input", { bubbles: true }));
    assert(downloadButton.disabled, "Changing an effect value should invalidate its reviewed preview.");
    const previewStarted = performance.now();
    previewButton.click();
    const cappedPreviewDurationMs = performance.now() - previewStarted;
    const boundedSerialized = preview.textContent;
    const boundedReport = JSON.parse(boundedSerialized);
    assert(boundedReport.effect_settings.included_control_count <= 128
      && boundedReport.effect_settings.truncated_controls,
    "Effect settings must be capped and report when optional controls were omitted.");
    assert(new TextEncoder().encode(boundedSerialized).byteLength <= 65536,
      "The serialized report must remain within its 64 KiB limit.");

    let capturedBlob = null;
    let capturedFilename = "";
    const originalCreateObjectURL = URL.createObjectURL;
    const originalRevokeObjectURL = URL.revokeObjectURL;
    const originalAnchorClick = HTMLAnchorElement.prototype.click;
    URL.createObjectURL = (blob) => {
      capturedBlob = blob;
      return "blob:diagnostic-test";
    };
    URL.revokeObjectURL = () => {};
    HTMLAnchorElement.prototype.click = function () {
      capturedFilename = this.download;
    };
    try {
      downloadButton.click();
      assert(capturedFilename === "multifx-diagnostic-v2.json" && capturedBlob,
        "Downloading should use a generic filename and a local JSON Blob.");
      assert(await capturedBlob.text() === boundedSerialized,
        "The downloaded file should match the reviewed preview exactly.");
    } finally {
      URL.createObjectURL = originalCreateObjectURL;
      URL.revokeObjectURL = originalRevokeObjectURL;
      HTMLAnchorElement.prototype.click = originalAnchorClick;
    }

    result.dataset.status = "passed";
    result.textContent = JSON.stringify({
      passed: true,
      checks: ["default exclusions", "explicit inclusion", "path/secret redaction", "sanitized preset summary", "local reviewed download", "no AudioContext"],
      reportBytes: new Blob([boundedSerialized]).size,
      includedControlCount: Object.keys(boundedReport.effect_settings.controls).length,
      cappedPreviewDurationMs,
      networkCalls: window.__diagnosticNetworkCalls,
      audioDeviceRequests: window.__diagnosticDeviceRequests,
      dspLoadPercent: null,
    });
  } catch (error) {
    result.dataset.status = "failed";
    result.textContent = error?.stack || String(error);
  }
}

run();
