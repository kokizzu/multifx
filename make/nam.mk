# Offline NAM model inspection and import safety.
.PHONY: test-nam-model-inspector
test-nam-model-inspector:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_nam_model_inspector_tests --test-filter '^tabletfx_nam_model_inspector_tests$$' --verbose
