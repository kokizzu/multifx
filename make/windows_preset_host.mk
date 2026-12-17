.PHONY: test-windows-preset-host-support

# Portable path-safety tests for Windows preset asset handling.
test-windows-preset-host-support:
	$(PYTHON) scripts/run_cmake.py test-target \
		--build-target tabletfx_windows_preset_host_support_tests \
		--test-filter '^tabletfx_windows_preset_host_support_tests$$' --verbose
