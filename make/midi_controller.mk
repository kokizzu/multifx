# MIDI controller core tests; no hardware input or audio device is required.
.PHONY: test-midi-controller
test-midi-controller:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_midi_controller_tests --test-filter '^tabletfx_midi_controller_tests$$' --verbose

# Compile the same platform-neutral regression binary with the Windows toolchain.
.PHONY: windows-cross-build-midi-controller
windows-cross-build-midi-controller:
	$(PYTHON) scripts/run_cmake.py windows-test-build-target --build-target tabletfx_midi_controller_tests
