const result = document.querySelector("#browser-test-result");

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function run() {
  try {
    const { redactDiagnosticText } = await import("./diagnostics.js");
    const panel = document.querySelector("#local-diagnostics");
    const includeDevice = document.querySelector("#diagnostics-include-device");
    const includeControls = document.querySelector("#diagnostics-include-controls");
    const previewButton = document.querySelector("#diagnostics-preview");
    const downloadButton = document.querySelector("#diagnostics-download");
    const preview = document.querySelector("#diagnostics-preview-content");

    assert(panel && includeDevice && includeControls && previewButton && downloadButton && preview,
      "The local diagnostics panel should be mounted with labelled choices and actions.");
    assert(includeDevice.labels.length > 0 && includeControls.labels.length > 0
      && previewButton.textContent.trim() && downloadButton.textContent.trim()
      && preview.tabIndex === 0 && document.querySelector("#diagnostics-status").getAttribute("role") === "status",
    "The consent controls and report preview should have accessible labels and focus/status semantics.");
    assert(!includeDevice.checked && !includeControls.checked,
      "Optional device and effect data must be excluded by default.");
    assert(downloadButton.disabled, "Export should remain unavailable until the user generates a preview.");
    assert(panel.textContent.toLowerCase().includes("not sent")
      && panel.textContent.toLowerCase().includes("recording"),
    "The panel should state that reports stay local and exclude recordings.");

    previewButton.click();
    const baseReport = JSON.parse(preview.textContent);
    assert(baseReport.schema === "multifx.local-diagnostic" && baseReport.schema_version === 1,
      "The base report should use an explicit versioned schema.");
    assert(!("device" in baseReport) && !("effect_settings" in baseReport),
      "The default report should omit optional device and effect data.");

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
      assert(capturedFilename === "multifx-diagnostic-v1.json" && capturedBlob,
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
      checks: ["default exclusions", "explicit inclusion", "path/secret redaction", "local reviewed download", "no AudioContext"],
      reportBytes: new Blob([boundedSerialized]).size,
      includedControlCount: Object.keys(boundedReport.effect_settings.controls).length,
      cappedPreviewDurationMs,
      networkCalls: window.__diagnosticNetworkCalls,
      audioDeviceRequests: window.__diagnosticDeviceRequests,
      dspLoadPercent: 0,
    });
  } catch (error) {
    result.dataset.status = "failed";
    result.textContent = error?.stack || String(error);
  }
}

run();
