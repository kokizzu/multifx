# MIDI controller core tests; no hardware input or audio device is required.
.PHONY: test-midi-controller
test-midi-controller:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_midi_controller_tests --test-filter '^tabletfx_midi_controller_tests$$' --verbose

# Compile the same platform-neutral regression binary with the Windows toolchain.
.PHONY: windows-cross-build-midi-controller
windows-cross-build-midi-controller:
	$(PYTHON) scripts/run_cmake.py windows-test-build-target --build-target tabletfx_midi_controller_tests

# Bounded global MIDI binding document codec; file I/O stays in host code.
.PHONY: test-midi-binding-document
test-midi-binding-document:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_midi_binding_document_tests --test-filter '^tabletfx_midi_binding_document_tests$$' --verbose

# Compile the platform-neutral binding document test with the Windows toolchain.
.PHONY: windows-cross-build-midi-binding-document
windows-cross-build-midi-binding-document:
	$(PYTHON) scripts/run_cmake.py windows-test-build-target --build-target tabletfx_midi_binding_document_tests
