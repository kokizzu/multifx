.PHONY: test-windows-preset-host-support test-windows-nam-library-host \
	test-windows-preset-share test-windows-preset-fir-authoring \
	test-windows-bass-attack-softener test-windows-pick-burst

# Portable path-safety tests for Windows preset asset handling.
test-windows-preset-host-support:
	$(PYTHON) scripts/run_cmake.py test-target \
		--build-target tabletfx_windows_preset_host_support_tests \
		--test-filter '^tabletfx_windows_preset_host_support_tests$$' --verbose

# Cross-build and exercise the Windows host's user NAM library CLI under Wine.
test-windows-nam-library-host: windows-cross-build
	$(PYTHON) scripts/test_windows_preset_host.py

# Focused offline import/export, privacy, and source-protection smoke under Wine.
test-windows-preset-share: windows-cross-build
	$(PYTHON) scripts/test_windows_preset_share_cli.py

# Offline ThreeBandDrive WAV import and explicit enable/bypass Save As under Wine.
test-windows-preset-fir-authoring: windows-cross-build
	$(PYTHON) scripts/test_windows_preset_host.py --fir-authoring-only

# Run the Bass Attack Softener's local-DI callback acceptance case in Wine.
test-windows-bass-attack-softener: windows-cross-build
	$(PYTHON) scripts/test_windows_bass_attack_softener.py

# Cross-build and exercise Pick Burst controls and live switching in Wine.
test-windows-pick-burst: windows-cross-build
	$(PYTHON) scripts/test_windows_pick_burst.py
