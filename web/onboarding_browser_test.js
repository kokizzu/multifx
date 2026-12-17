const result = document.querySelector("#browser-test-result");
const storageKey = "multifx.firstRunAudioSetup.dismissed.v1";

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function waitForFocus(element) {
  if (document.activeElement === element) return Promise.resolve();
  return new Promise((resolve) => element.addEventListener("focus", resolve, { once: true }));
}

function waitForClose(dialog) {
  if (!dialog.open) return Promise.resolve();
  return new Promise((resolve) => dialog.addEventListener("close", resolve, { once: true }));
}

async function run() {
  try {
    const dialog = document.querySelector("#first-run-audio-setup");
    const notNow = document.querySelector("#first-run-audio-setup-not-now");
    const dismiss = document.querySelector("#first-run-audio-setup-dismiss");
    const phase = new URLSearchParams(location.search).get("phase");

    if (phase === "selftest") {
      assert(dialog instanceof HTMLDialogElement && !dialog.open,
        "A browser self-test query should suppress first-run onboarding.");
      assert(localStorage.getItem(storageKey) === null,
        "The test-only suppression path should not save a preference.");
      assert(window.__onboardingAudioContextCreates === 0,
        "The onboarding must not construct an AudioContext.");
      result.dataset.status = "passed";
      result.textContent = JSON.stringify({
        passed: true,
        checks: ["preference survives reload", "dialog stays dismissed", "self-tests skip onboarding", "no AudioContext"],
        dspLoadPercent: 0,
      });
      return;
    }

    if (phase === "saved") {
      assert(localStorage.getItem(storageKey) === "1", "The explicit preference should survive reload.");
      assert(dialog instanceof HTMLDialogElement && !dialog.open,
        "A saved preference should keep the first-run dialog closed after reload.");
      assert(window.__onboardingAudioContextCreates === 0,
        "The onboarding must not construct an AudioContext.");
      localStorage.removeItem(storageKey);
      const next = new URL(location.href);
      next.searchParams.set("phase", "selftest");
      next.searchParams.set("selftest", "isolated-onboarding-check");
      location.replace(next);
      return;
    }

    localStorage.removeItem(storageKey);
    assert(dialog instanceof HTMLDialogElement && dialog.open,
      "A first visit should open a native modal dialog.");
    assert(dialog.getAttribute("aria-labelledby") === "first-run-audio-setup-title"
      && document.getElementById("first-run-audio-setup-title"),
    "The dialog should expose its heading to assistive technology.");
    assert(dialog.getAttribute("aria-describedby") === "first-run-audio-setup-description"
      && document.getElementById("first-run-audio-setup-description"),
    "The dialog should expose its setup instructions to assistive technology.");
    assert(document.activeElement === notNow, "Initial focus should land on the non-persistent dismiss button.");
    assert(notNow.type === "button" && dismiss.type === "button",
      "Both dialog controls should be explicit buttons.");
    assert(dialog.textContent.toLowerCase().includes("local")
      && dialog.textContent.toLowerCase().includes("not uploaded"),
      "The setup guide should explain local playback and privacy.");

    const focusDismiss = waitForFocus(dismiss);
    result.dataset.status = "waiting-for-tab";
    await focusDismiss;
    assert(document.activeElement === dismiss, "Tab should move focus to the explicit preference button.");

    const escaped = waitForClose(dialog);
    result.dataset.status = "waiting-for-escape";
    await escaped;
    assert(localStorage.getItem(storageKey) === null,
      "Escape should dismiss only for this visit and must not save the preference.");

    dialog.showModal();
    notNow.click();
    assert(!dialog.open && localStorage.getItem(storageKey) === null,
      "Not now should close the dialog without saving a preference.");

    dialog.showModal();
    dismiss.click();
    assert(!dialog.open && localStorage.getItem(storageKey) === "1",
      "Only the explicit don't-show-again button should save the local preference.");

    const next = new URL(location.href);
    next.searchParams.set("phase", "saved");
    location.replace(next);
  } catch (error) {
    localStorage.removeItem(storageKey);
    result.dataset.status = "failed";
    result.textContent = error?.stack || String(error);
  }
}

run();
