const result = document.querySelector("#browser-test-result");

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function chooseFile(input, content, name) {
  const transfer = new DataTransfer();
  transfer.items.add(new File([content], name, { type: "application/json" }));
  input.files = transfer.files;
  input.dispatchEvent(new Event("change", { bubbles: true }));
}

async function run() {
  try {
    const {
      buildPortableSceneShare,
      importPortableSceneShare,
    } = await import("./scene_share.js");
    const previewButton = document.querySelector("#scene-share-preview");
    const review = document.querySelector("#scene-share-reviewed");
    const download = document.querySelector("#scene-share-download");
    const preview = document.querySelector("#scene-share-preview-content");
    const status = document.querySelector("#scene-share-status");
    assert(previewButton && review && download && preview && status,
      "Share controls should be mounted.");
    assert(download.disabled && review.disabled,
      "The file must not be downloadable before a preview is generated and reviewed.");

    const start = performance.now();
    previewButton.click();
    const generationMs = performance.now() - start;
    const packageValue = JSON.parse(preview.textContent);
    assert(packageValue.format === "multifx.scene-share" &&
      packageValue.share_schema_version === 1 && packageValue.schemaVersion === 17,
    "The share package should envelope the current versioned scene schema.");
    // The source fixture starts at v15 to exercise legacy-storage migration.
    // Materialize the current projected document for the later v17 mutation
    // cases; preview generation intentionally does not rewrite browser storage.
    localStorage.setItem("tabletfx.effect-scenes.v17", JSON.stringify({
      schemaVersion: packageValue.schemaVersion,
      slots: packageValue.slots,
    }));
    const threeBandSource = JSON.parse(
      localStorage.getItem("tabletfx.effect-scenes.v17"),
    );
    threeBandSource.slots[0].parameters["three-band-drive"] = {
      low_mid_crossover_hz: 220,
      mid_high_crossover_hz: 3100,
      mid_drive: 1.25,
      high_drive: 2.5,
      low_level_db: -1.5,
      mid_level_db: 0.5,
      high_level_db: 2,
      low_mute: false,
      mid_mute: true,
      high_mute: false,
      low_solo: false,
      mid_solo: true,
      high_solo: false,
      mid_character: "tube",
      high_character: "fizz",
      oversampling_4x: true,
      post_eq_80_hz_db: 0.5,
      post_eq_180_hz_db: 1,
      post_eq_400_hz_db: -0.5,
      post_eq_800_hz_db: 2,
      post_eq_1600_hz_db: -1,
      post_eq_3000_hz_db: 1.5,
      post_eq_5000_hz_db: -2,
    };
    const threeBandPackage = buildPortableSceneShare(
      JSON.stringify(threeBandSource), packageValue.dependencies.effect_catalog.slots,
    );
    assert(threeBandPackage.document.schemaVersion === 17 &&
      threeBandPackage.document.slots[0].parameters["three-band-drive"].mid_mute &&
      threeBandPackage.document.slots[0].parameters["three-band-drive"].mid_character === "tube" &&
      threeBandPackage.document.slots[0].parameters["three-band-drive"].high_character === "fizz" &&
      threeBandPackage.document.slots[0].parameters["three-band-drive"].oversampling_4x &&
      threeBandPackage.document.dependencies.parameter_effects.some(({ id }) =>
        id === "three-band-drive"),
    "Schema-v17 portable scenes should preserve all typed Three-Band Drive controls and dependency metadata.");
    const threeBandInV16 = structuredClone(threeBandSource);
    threeBandInV16.schemaVersion = 16;
    let threeBandInV16Rejected = false;
    try {
      buildPortableSceneShare(
        JSON.stringify(threeBandInV16), packageValue.dependencies.effect_catalog.slots,
      );
    } catch {
      threeBandInV16Rejected = true;
    }
    assert(threeBandInV16Rejected,
      "Schema-v16 scenes must reject Three-Band Drive parameters introduced in v17.");
    assert(packageValue.dependencies.effect_catalog.id === "multifx.browser-effect-slots" &&
      packageValue.dependencies.effect_catalog.version === 1 &&
      JSON.stringify(packageValue.dependencies.effect_catalog.slots) ===
        JSON.stringify([
          { slot: 0, name: "Input trim" },
          { slot: 1, name: "Noise Gate" },
          { slot: 2, name: "Clean Boost" },
          { slot: 3, name: "Dattorro Reverb" },
          { slot: 4, name: "Multiband Compressor" },
        ]),
    "The package should capture its exact positional effect dependencies.");
    assert(JSON.stringify(packageValue.dependencies.external_assets) === "[]",
      "The browser scene package should have no external file dependencies.");
    assert(JSON.stringify(packageValue.dependencies.parameter_effects) === JSON.stringify([
      { id: "clean-boost", version: 1 },
      { id: "dattorro-reverb", version: 1 },
      { id: "delay", version: 1 },
      { id: "multiband-compressor", version: 1 },
      { id: "post-chain-output-dsp", version: 1 },
      { id: "tone-tilt", version: 1 },
    ]), "The package should reference only the built-in effect versions it uses.");
    assert(packageValue.slots[0].enabled.join(",") === "true,false,true,true,true" &&
      packageValue.slots[0].cleanBoostDb === 6 &&
      packageValue.slots[0].parameters["dattorro-reverb"].mode === "plate" &&
      JSON.stringify(packageValue.slots[0].parameters.delay) === JSON.stringify({
        time_ms: 350, feedback: 0.25, mix: 0.25,
        tempo_sync: false, bpm: 120, division: 4,
      }) && packageValue.slots[0].parameters["tone-tilt"].gain_db === 2.5,
    "Portable export should retain the saved scene settings.");
    assert(packageValue.slots[0].parameters["multiband-compressor"]
      .peak_maximize === true,
    "Portable export should retain the MBC peak-maximizer setting.");
    assert(packageValue.slots[0].parameters["multiband-compressor"].mix === 1,
      "Portable export should retain MBC Mix's 100% wet default.");
    assert(packageValue.slots[0].outputDsp.reverb.enabled &&
      packageValue.slots[0].outputDsp.reverb.mode === "plate" &&
      packageValue.slots[0].outputDsp.reverb.mix_percent === 28,
    "Portable export should retain post-chain Dattorro settings.");
    assert(JSON.stringify(packageValue.slots[0].outputDsp.spread) === JSON.stringify({
      enabled: true, offset_ms: 12.5, wobble_percent: 37,
      crossover_hz: 165, mix_percent: 85, wobble_enabled: true,
      crossover_enabled: true, diffuse_enabled: false,
    }), "Portable export should retain the separate Stereo Spread output route.");
    const springSource = JSON.parse(localStorage.getItem("tabletfx.effect-scenes.v17"));
    springSource.slots[0].outputDsp.reverb.mode = "spring";
    const springPackage = buildPortableSceneShare(
      JSON.stringify(springSource), packageValue.dependencies.effect_catalog.slots,
    );
    assert(springPackage.document.schemaVersion === 17 &&
      springPackage.document.slots[0].outputDsp.reverb.mode === "spring",
    "Portable export should retain the separate Spring output-reverb route.");
    const springInV11 = JSON.parse(localStorage.getItem("tabletfx.effect-scenes.v17"));
    springInV11.schemaVersion = 11;
    delete springInV11.slots[0].outputDsp.spread;
    delete springInV11.slots[0].parameters["multiband-compressor"];
    const portableV11 = buildPortableSceneShare(
      JSON.stringify(springInV11), packageValue.dependencies.effect_catalog.slots,
    );
    assert(portableV11.document.schemaVersion === 17 &&
      portableV11.document.slots[0].outputDsp.reverb.mode === "plate",
    "Schema-v11 plate settings should still migrate into the current share format.");
    springInV11.slots[0].outputDsp.reverb.mode = "spring";
    let springInV11Rejected = false;
    try {
      buildPortableSceneShare(
        JSON.stringify(springInV11), packageValue.dependencies.effect_catalog.slots,
      );
    } catch {
      springInV11Rejected = true;
    }
    assert(springInV11Rejected,
      "Schema-v11 shares must reject the Spring mode introduced in schema v12.");
    const legacyV10 = JSON.parse(localStorage.getItem("tabletfx.effect-scenes.v17"));
    legacyV10.schemaVersion = 10;
    delete legacyV10.slots[0].parameters["multiband-compressor"];
    let futureOutputDspRejectedByV10 = false;
    try {
      buildPortableSceneShare(
        JSON.stringify(legacyV10), packageValue.dependencies.effect_catalog.slots,
      );
    } catch {
      futureOutputDspRejectedByV10 = true;
    }
    assert(futureOutputDspRejectedByV10,
      "A schema-v10 scene must reject v11 reverb fields instead of silently accepting or discarding them.");
    for (const scene of legacyV10.slots) {
      if (scene?.outputDsp) {
        delete scene.outputDsp.reverb;
        delete scene.outputDsp.spread;
      }
    }
    const migratedV10 = buildPortableSceneShare(
      JSON.stringify(legacyV10), packageValue.dependencies.effect_catalog.slots,
    ).document;
    assert(migratedV10.schemaVersion === 17 &&
      migratedV10.slots[0].outputDsp.reverb.enabled === false &&
      migratedV10.slots[0].outputDsp.reverb.mode === "room" &&
      migratedV10.slots[0].outputDsp.spread.enabled === false,
    "A v10 share should migrate with post-chain reverb safely disabled.");
    const legacyV12 = JSON.parse(localStorage.getItem("tabletfx.effect-scenes.v17"));
    legacyV12.schemaVersion = 12;
    delete legacyV12.slots[0].outputDsp.spread;
    delete legacyV12.slots[0].parameters["multiband-compressor"];
    const migratedV12 = buildPortableSceneShare(
      JSON.stringify(legacyV12), packageValue.dependencies.effect_catalog.slots,
    ).document;
    assert(migratedV12.schemaVersion === 17 &&
      migratedV12.slots[0].outputDsp.reverb.mode === "plate" &&
      migratedV12.slots[0].outputDsp.spread.enabled === false,
    "A v12 share should migrate with the new Stereo Spread route disabled.");
    legacyV12.slots[0].outputDsp.spread = structuredClone(
      packageValue.slots[0].outputDsp.spread,
    );
    let spreadInV12Rejected = false;
    try {
      buildPortableSceneShare(
        JSON.stringify(legacyV12), packageValue.dependencies.effect_catalog.slots,
      );
    } catch {
      spreadInV12Rejected = true;
    }
    assert(spreadInV12Rejected,
      "Schema-v12 scenes must reject the Stereo Spread field introduced in schema v13.");
    const legacyV13 = JSON.parse(localStorage.getItem("tabletfx.effect-scenes.v17"));
    legacyV13.schemaVersion = 13;
    delete legacyV13.slots[0].parameters["multiband-compressor"];
    const migratedV13 = buildPortableSceneShare(
      JSON.stringify(legacyV13), packageValue.dependencies.effect_catalog.slots,
    ).document;
    assert(migratedV13.schemaVersion === 17 &&
      !Object.hasOwn(migratedV13.slots[0].parameters, "multiband-compressor"),
    "Schema-v13 scene export must not invent or retain MBC fields introduced in v14.");
    const legacyV14 = JSON.parse(localStorage.getItem("tabletfx.effect-scenes.v17"));
    legacyV14.schemaVersion = 14;
    delete legacyV14.slots[0].parameters["multiband-compressor"].mix;
    delete legacyV14.slots[0].parameters["multiband-compressor"].low_harmonic_mode;
    delete legacyV14.slots[0].parameters["multiband-compressor"].mid_harmonic_mode;
    delete legacyV14.slots[0].parameters["multiband-compressor"].high_harmonic_mode;
    const migratedV14 = buildPortableSceneShare(
      JSON.stringify(legacyV14), packageValue.dependencies.effect_catalog.slots,
    ).document;
    assert(migratedV14.schemaVersion === 17 &&
      migratedV14.slots[0].parameters["multiband-compressor"].peak_maximize === true &&
      migratedV14.slots[0].parameters["multiband-compressor"].mix === 1,
    "Schema-v14 MBC scenes must preserve Peak Maximize and default the new Mix to 100%.");
    const legacyV15 = JSON.parse(localStorage.getItem("tabletfx.effect-scenes.v17"));
    legacyV15.schemaVersion = 15;
    delete legacyV15.slots[0].parameters["multiband-compressor"].low_harmonic_mode;
    delete legacyV15.slots[0].parameters["multiband-compressor"].mid_harmonic_mode;
    delete legacyV15.slots[0].parameters["multiband-compressor"].high_harmonic_mode;
    const migratedV15 = buildPortableSceneShare(
      JSON.stringify(legacyV15), packageValue.dependencies.effect_catalog.slots,
    ).document;
    assert(migratedV15.schemaVersion === 17 &&
      migratedV15.slots[0].parameters["multiband-compressor"].mix === 1 &&
      migratedV15.slots[0].parameters["multiband-compressor"].low_harmonic_mode === "clean" &&
      migratedV15.slots[0].parameters["multiband-compressor"].mid_harmonic_mode === "clean" &&
      migratedV15.slots[0].parameters["multiband-compressor"].high_harmonic_mode === "clean",
    "Schema-v15 MBC scenes must migrate the three new harmonic modes to Clean.");
    const unsupportedMbcV13 = structuredClone(legacyV13);
    unsupportedMbcV13.slots[0].parameters["multiband-compressor"] = {
      peak_maximize: true,
    };
    let mbcInV13Rejected = false;
    try {
      buildPortableSceneShare(
        JSON.stringify(unsupportedMbcV13),
        packageValue.dependencies.effect_catalog.slots,
      );
    } catch {
      mbcInV13Rejected = true;
    }
    assert(mbcInV13Rejected,
      "Schema-v13 scenes must not claim MBC before it was introduced.");
    const currentSceneStorage = localStorage.getItem("tabletfx.effect-scenes.v17");
    const previousV13SceneStorage = localStorage.getItem("tabletfx.effect-scenes.v13");
    const previousV15SceneStorage = localStorage.getItem("tabletfx.effect-scenes.v15");
    try {
      localStorage.removeItem("tabletfx.effect-scenes.v17");
      localStorage.removeItem("tabletfx.effect-scenes.v15");
      localStorage.setItem("tabletfx.effect-scenes.v13", JSON.stringify(legacyV13));
      previewButton.click();
      const legacyStoragePreview = JSON.parse(preview.textContent);
      assert(legacyStoragePreview.schemaVersion === 17 &&
        !Object.hasOwn(legacyStoragePreview.slots[0].parameters,
          "multiband-compressor"),
      "The share preview should read v13 browser storage without inventing MBC settings.");
    } finally {
      localStorage.setItem("tabletfx.effect-scenes.v17", currentSceneStorage);
      if (previousV13SceneStorage === null) {
        localStorage.removeItem("tabletfx.effect-scenes.v13");
      } else {
        localStorage.setItem("tabletfx.effect-scenes.v13", previousV13SceneStorage);
      }
      if (previousV15SceneStorage === null) {
        localStorage.removeItem("tabletfx.effect-scenes.v15");
      } else {
        localStorage.setItem("tabletfx.effect-scenes.v15", previousV15SceneStorage);
      }
      previewButton.click();
    }
    const packageText = JSON.stringify(packageValue);
    for (const forbidden of [
      "/home/kyz", "private.wav", "alice@example.com", "secret-value",
      "personal_path", "credential", "not-shareable", "private_notes",
    ]) {
      assert(!packageText.includes(forbidden),
        `The share package must exclude private content: ${forbidden}.`);
    }
    assert(packageValue.slots[0].name === "Scene 1",
      "A scene title containing private identifiers should be replaced with a safe label.");
    const privateNameSource = JSON.parse(localStorage.getItem("tabletfx.effect-scenes.v17"));
    for (const privateName of ["alice@example.com", "token=secret-value", "My model path"]) {
      privateNameSource.slots[0].name = privateName;
      const safeTitlePackage = buildPortableSceneShare(
        JSON.stringify(privateNameSource), packageValue.dependencies.effect_catalog.slots,
      ).document;
      assert(safeTitlePackage.slots[0].name === "Scene 1" &&
        !JSON.stringify(safeTitlePackage.slots).includes(privateName),
      `A private scene title should be replaced: ${privateName}.`);
    }
    assert(download.disabled && !review.disabled,
      "Generating a preview should require the separate review acknowledgment.");

    const originalCreateObjectUrl = Object.getOwnPropertyDescriptor(URL, "createObjectURL");
    const originalRevokeObjectUrl = Object.getOwnPropertyDescriptor(URL, "revokeObjectURL");
    const originalAnchorClick = Object.getOwnPropertyDescriptor(HTMLAnchorElement.prototype, "click");
    let downloadedBlob = null;
    let downloadedFilename = "";
    Object.defineProperty(URL, "createObjectURL", {
      configurable: true,
      value: (blob) => {
        downloadedBlob = blob;
        return "blob:scene-share-test";
      },
    });
    Object.defineProperty(URL, "revokeObjectURL", { configurable: true, value: () => {} });
    Object.defineProperty(HTMLAnchorElement.prototype, "click", {
      configurable: true,
      value() { downloadedFilename = this.download; },
    });
    try {
      review.checked = true;
      review.dispatchEvent(new Event("change", { bubbles: true }));
      assert(!download.disabled, "Review acknowledgment should enable the local download.");
      download.click();
      assert(downloadedBlob && downloadedFilename === "multifx-scene-share-v1.json",
        "The reviewed package should download with the neutral Multifx filename.");
      assert(await downloadedBlob.text() === preview.textContent,
        "The downloaded bytes must exactly match the reviewed preview.");
    } finally {
      if (originalCreateObjectUrl === undefined) delete URL.createObjectURL;
      else Object.defineProperty(URL, "createObjectURL", originalCreateObjectUrl);
      if (originalRevokeObjectUrl === undefined) delete URL.revokeObjectURL;
      else Object.defineProperty(URL, "revokeObjectURL", originalRevokeObjectUrl);
      if (originalAnchorClick === undefined) delete HTMLAnchorElement.prototype.click;
      else Object.defineProperty(HTMLAnchorElement.prototype, "click", originalAnchorClick);
    }

    const currentSlots = packageValue.dependencies.effect_catalog.slots;
    const savedStateBeforeRejectedImports = localStorage.getItem("tabletfx.effect-scenes.v17");
    const incompatible = structuredClone(packageValue);
    incompatible.dependencies.effect_catalog.slots[0] = "Reordered effect";
    let mismatchRejected = false;
    try {
      await importPortableSceneShare(incompatible, currentSlots);
    } catch {
      mismatchRejected = true;
    }
    assert(mismatchRejected, "Import must reject a changed effect slot map before mutation.");
    assert(window.__sceneShareImports.length === 0,
      "A dependency mismatch must not reach the host scene importer.");
    assert(localStorage.getItem("tabletfx.effect-scenes.v17") === savedStateBeforeRejectedImports,
      "A dependency mismatch must leave saved scenes untouched.");
    const unsupported = structuredClone(packageValue);
    unsupported.slots[0].cleanBoostDb = 25;
    let invalidSettingRejected = false;
    try {
      await importPortableSceneShare(unsupported, currentSlots);
    } catch {
      invalidSettingRejected = true;
    }
    assert(invalidSettingRejected && window.__sceneShareImports.length === 0,
      "Out-of-range settings must be rejected before the app importer or storage changes.");
    assert(localStorage.getItem("tabletfx.effect-scenes.v17") === savedStateBeforeRejectedImports,
      "An invalid setting must leave saved scenes untouched.");

    const invalidDelay = structuredClone(packageValue);
    invalidDelay.slots[0].parameters.delay.mix = 1.01;
    let invalidDelayRejected = false;
    try {
      await importPortableSceneShare(invalidDelay, currentSlots);
    } catch {
      invalidDelayRejected = true;
    }
    assert(invalidDelayRejected && window.__sceneShareImports.length === 0,
      "Out-of-range in-chain Delay settings must reject before the app importer.");
    assert(localStorage.getItem("tabletfx.effect-scenes.v17") === savedStateBeforeRejectedImports,
      "An invalid in-chain Delay setting must leave saved scenes untouched.");

    const invalidToneTilt = structuredClone(packageValue);
    invalidToneTilt.slots[0].parameters["tone-tilt"].gain_db = 6.1;
    let invalidToneTiltRejected = false;
    try {
      await importPortableSceneShare(invalidToneTilt, currentSlots);
    } catch {
      invalidToneTiltRejected = true;
    }
    assert(invalidToneTiltRejected && window.__sceneShareImports.length === 0,
      "Out-of-range Tone Tilt settings must reject before the app importer.");
    assert(localStorage.getItem("tabletfx.effect-scenes.v17") === savedStateBeforeRejectedImports,
      "An invalid Tone Tilt setting must leave saved scenes untouched.");

    const invalidMbc = structuredClone(packageValue);
    invalidMbc.slots[0].parameters["multiband-compressor"].peak_maximize = "true";
    let invalidMbcRejected = false;
    try {
      await importPortableSceneShare(invalidMbc, currentSlots);
    } catch {
      invalidMbcRejected = true;
    }
    assert(invalidMbcRejected && window.__sceneShareImports.length === 0,
      "Invalid MBC settings must reject before the app importer.");
    assert(localStorage.getItem("tabletfx.effect-scenes.v17") === savedStateBeforeRejectedImports,
      "An invalid MBC setting must leave saved scenes untouched.");
    const invalidMbcMix = structuredClone(packageValue);
    invalidMbcMix.slots[0].parameters["multiband-compressor"].mix = 1.01;
    let invalidMbcMixRejected = false;
    try {
      await importPortableSceneShare(invalidMbcMix, currentSlots);
    } catch {
      invalidMbcMixRejected = true;
    }
    assert(invalidMbcMixRejected && window.__sceneShareImports.length === 0,
      "Out-of-range MBC Mix must reject before the app importer.");
    assert(localStorage.getItem("tabletfx.effect-scenes.v17") === savedStateBeforeRejectedImports,
      "An invalid MBC Mix must leave saved scenes untouched.");
    const invalidThreeBandDrive = structuredClone(threeBandPackage.document);
    invalidThreeBandDrive.slots[0].parameters["three-band-drive"].mid_mute = 1;
    let invalidThreeBandDriveRejected = false;
    try {
      await importPortableSceneShare(invalidThreeBandDrive, currentSlots);
    } catch {
      invalidThreeBandDriveRejected = true;
    }
    assert(invalidThreeBandDriveRejected && window.__sceneShareImports.length === 0 &&
      localStorage.getItem("tabletfx.effect-scenes.v17") === savedStateBeforeRejectedImports,
    "Invalid Three-Band Drive types must reject transactionally before app import.");
    const invalidThreeBandRange = structuredClone(threeBandPackage.document);
    invalidThreeBandRange.slots[0].parameters["three-band-drive"].high_drive = 4.01;
    let invalidThreeBandRangeRejected = false;
    try {
      await importPortableSceneShare(invalidThreeBandRange, currentSlots);
    } catch {
      invalidThreeBandRangeRejected = true;
    }
    assert(invalidThreeBandRangeRejected && window.__sceneShareImports.length === 0 &&
      localStorage.getItem("tabletfx.effect-scenes.v17") === savedStateBeforeRejectedImports,
    "Out-of-range Three-Band Drive values must reject without changing saved scenes.");
    const invalidThreeBandCrossover = structuredClone(threeBandPackage.document);
    invalidThreeBandCrossover.slots[0].parameters[
      "three-band-drive"
    ].mid_high_crossover_hz = 319;
    let invalidThreeBandCrossoverRejected = false;
    try {
      await importPortableSceneShare(invalidThreeBandCrossover, currentSlots);
    } catch {
      invalidThreeBandCrossoverRejected = true;
    }
    assert(invalidThreeBandCrossoverRejected &&
      window.__sceneShareImports.length === 0 &&
      localStorage.getItem("tabletfx.effect-scenes.v17") === savedStateBeforeRejectedImports,
    "Crossovers closer than the native 100 Hz minimum must reject transactionally.");

    chooseFile(
      document.querySelector("#scene-share-import-file"),
      JSON.stringify(threeBandPackage.document),
      "shared-scenes.json",
    );
    const importDeadline = performance.now() + 500;
    while (window.__sceneShareImports.length === 0 && performance.now() < importDeadline) {
      await new Promise((resolve) => setTimeout(resolve, 10));
    }
    const importedSceneCount = packageValue.slots.filter(Boolean).length;
    assert(importedSceneCount === 1, "The compatible share package should import its scene count.");
    assert(window.__sceneShareImports.length === 1 &&
      window.__sceneShareImports[0].schemaVersion === 17 &&
      window.__sceneShareImports[0].slots[0].name === "Scene 1" &&
      window.__sceneShareImports[0].slots[0].parameters[
        "multiband-compressor"
      ].peak_maximize === true &&
      window.__sceneShareImports[0].slots[0].parameters[
        "multiband-compressor"
      ].mix === 1 &&
      window.__sceneShareImports[0].slots[0].parameters[
        "three-band-drive"
      ].mid_character === "tube" &&
      window.__sceneShareImports[0].slots[0].parameters[
        "three-band-drive"
      ].oversampling_4x === true &&
      Object.keys(window.__sceneShareImports[0].slots[0].parameters[
        "three-band-drive"
      ]).length === 23 &&
      Object.entries(threeBandSource.slots[0].parameters[
        "three-band-drive"
      ]).every(([key, value]) =>
        window.__sceneShareImports[0].slots[0].parameters[
          "three-band-drive"
        ][key] === value) &&
      window.__sceneShareImportFilenames[0] ===
        "multifx-shared-scenes-v17.json" &&
      !Object.hasOwn(window.__sceneShareImports[0], "dependencies"),
    `Import should pass only canonical, sanitized scene data to the existing app importer: ${JSON.stringify(window.__sceneShareImports)}.`);
    assert(window.__sceneShareNetworkCalls === 0 && window.__sceneShareDeviceRequests === 0,
      "Sharing must not access remote services or request audio devices.");
    document.querySelector("#effect-scene-save").click();
    assert(download.disabled && !review.checked,
      "Saving scenes after preview must invalidate the reviewed download.");
    assert(Number.isFinite(generationMs), "The bounded preview time should be measurable.");
    result.dataset.status = "passed";
    result.textContent = JSON.stringify({
      status: "passed",
      generated_bytes: new TextEncoder().encode(packageText).byteLength,
      generation_ms: Number(generationMs.toFixed(3)),
      imported_scene_count: importedSceneCount,
      dsp_callback_percent: 0,
      network_calls: window.__sceneShareNetworkCalls,
      device_requests: window.__sceneShareDeviceRequests,
    });
  } catch (error) {
    result.dataset.status = "failed";
    result.textContent = `${error instanceof Error ? error.stack || error.message : String(error)}\nshare status: ${document.querySelector("#scene-share-status")?.textContent || "missing"}`;
  }
}

await run();
