.PHONY: test-windows-wasapi-diagnostics

# Portable formatting/privacy tests for the Windows WASAPI host report.
test-windows-wasapi-diagnostics:
	$(PYTHON) scripts/run_cmake.py test-target \
		--build-target tabletfx_wasapi_diagnostics_tests \
		--test-filter '^tabletfx_wasapi_diagnostics_tests$$' --verbose
