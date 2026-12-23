.PHONY: web-test-three-band-drive web-smoke-three-band-drive
web-test-three-band-drive: test-three-band-drive web-build
	$(PYTHON) scripts/web.py test-three-band-drive

web-smoke-three-band-drive:
	$(PYTHON) scripts/web.py test-three-band-drive

NODE ?= node

# Rerun the complete HeadlessChrome suite after a build without repeating CTest.
.PHONY: web-test-browser
web-test-browser: web-build
	$(PYTHON) scripts/web.py test

.PHONY: web-smoke-browser
web-smoke-browser:
	$(PYTHON) scripts/web.py test

# Exercise A–B practice looping in the existing local-audio browser player.
.PHONY: web-test-practice-loop web-smoke-practice-loop
web-test-practice-loop: web-build
	$(PYTHON) scripts/web.py test-practice-loop

web-smoke-practice-loop:
	$(PYTHON) scripts/web.py test-practice-loop

# Bounded browser-local visual skins stay outside the audio route.
.PHONY: test-pedal-skins web-test-pedal-skins
test-pedal-skins:
	$(NODE) --check web/pedal_skins.mjs
	$(NODE) --check web/pedal_skins_ui.mjs
	$(NODE) --check web/pedal_skins_browser_test.mjs
	$(NODE) --test web/pedal_skins_test.mjs

web-test-pedal-skins: test-pedal-skins
	$(PYTHON) scripts/web.py test-pedal-skins

.PHONY: test-bass-rack-spectrum-fft
test-bass-rack-spectrum-fft:
	$(NODE) --check web/bass_rack_spectrum_fft.mjs
	$(NODE) --test web/bass_rack_spectrum_fft_test.mjs

.PHONY: test-bass-rack-view test-bass-rack
test-bass-rack-view:
	$(NODE) --check web/bass_rack_view.mjs
	$(NODE) --test web/bass_rack_view_test.mjs

test-bass-rack: test-multiband-compressor test-bass-rack-snapshot-ring test-bass-rack-spectrum-fft test-bass-rack-view
	$(NODE) --check web/bass_rack_spectrum_worker.mjs

.PHONY: web-test-bass-rack
web-test-bass-rack: test-bass-rack web-build
	$(PYTHON) scripts/web.py test-bass-rack

# Reuse the already-built WASM module for fast browser-test iteration.
.PHONY: web-smoke-bass-rack
web-smoke-bass-rack: test-bass-rack
	$(PYTHON) scripts/web.py test-bass-rack
