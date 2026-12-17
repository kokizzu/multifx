# Offline NAM model inspection and import safety.
.PHONY: test-nam-model-inspector test-nam-model-runtime test-nam-post-processor bench-nam-model-runtime bench-wasapi-nam-model-route test-wasapi-nam-model-route web-build-nam-inspector web-test-nam-inspector
test-nam-model-inspector:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_nam_model_inspector_tests --test-filter '^tabletfx_nam_model_inspector_tests$$' --verbose

web-build-nam-inspector:
	$(PYTHON) scripts/build_nam_inspector_web.py

web-test-nam-inspector: web-build-nam-inspector
	$(PYTHON) scripts/web.py test-nam-inspector

test-nam-model-runtime:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_nam_model_runtime_tests --test-filter '^tabletfx_nam_model_runtime_tests$$' --verbose

test-nam-post-processor:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_nam_post_processor_tests --test-filter '^tabletfx_nam_post_processor_tests$$' --verbose

bench-nam-model-runtime:
	$(PYTHON) scripts/run_cmake.py bench-nam-model-runtime

bench-wasapi-nam-model-route:
	$(PYTHON) scripts/run_cmake.py bench-wasapi-nam-model-route

test-wasapi-nam-model-route:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_nam_model_route_tests --test-filter '^tabletfx_wasapi_nam_model_route_tests$$' --verbose
