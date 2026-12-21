# Offline NAM model inspection and import safety.
.PHONY: test-nam-model-inspector test-nam-model-library windows-build-nam-model-library-tests test-nam-model-library-preset-attachment windows-build-nam-model-library-preset-attachment test-nam-model-runtime test-nam-post-processor bench-nam-model-runtime bench-nam-model-library-pack test-nam-model-library-pack-bench windows-build-nam-model-library-pack-bench test-windows-nam-model-library-pack-bench bench-nam-model-quality bench-wasapi-nam-model-route test-wasapi-nam-model-route web-build-nam-inspector web-test-nam-inspector web-build-nam-runtime web-test-nam-runtime-probe web-test-nam-runtime-probe-current web-test-nam-runtime-audio-worklet-probe web-test-nam-runtime-audio-worklet-probe-current web-test-nam-chain web-test-nam-chain-current web-test-nam-model-worklet web-test-nam-model-worklet-current
test-nam-model-inspector:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_nam_model_inspector_tests --test-filter '^tabletfx_nam_model_inspector_tests$$' --verbose

test-nam-model-library:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_nam_model_library_tests --test-filter '^tabletfx_nam_model_library_tests$$' --verbose

windows-build-nam-model-library-tests:
	$(PYTHON) scripts/run_cmake.py windows-test-build-target --build-target tabletfx_nam_model_library_tests

test-nam-model-library-preset-attachment:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_nam_model_library_preset_attachment_tests --test-filter '^tabletfx_nam_model_library_preset_attachment_tests$$' --verbose

windows-build-nam-model-library-preset-attachment:
	$(PYTHON) scripts/run_cmake.py windows-test-build-target --build-target tabletfx_nam_model_library_preset_attachment_tests

web-build-nam-inspector:
	$(PYTHON) scripts/build_nam_inspector_web.py

web-test-nam-inspector: web-build-nam-inspector
	$(PYTHON) scripts/web.py test-nam-inspector

# Offline Emscripten build of the bounded NAM A2 Worker runtime probe.
web-build-nam-runtime:
	$(PYTHON) scripts/build_nam_runtime_web.py

web-test-nam-runtime-probe: web-build-nam-runtime
	$(PYTHON) scripts/web.py web-test-nam-runtime-probe

# Re-run the Worker probe against the most recently built isolated runtime.
web-test-nam-runtime-probe-current:
	$(PYTHON) scripts/web.py web-test-nam-runtime-probe

# Compare one and two standalone NAM handles inside a test-only AudioWorklet.
web-test-nam-runtime-audio-worklet-probe: web-build-nam-runtime
	$(PYTHON) scripts/web.py web-test-nam-runtime-audio-worklet-probe

# Re-run the test-only AudioWorklet probe against the last isolated runtime build.
web-test-nam-runtime-audio-worklet-probe-current:
	$(PYTHON) scripts/web.py web-test-nam-runtime-audio-worklet-probe

# Production browser-WASM NAM chain and AudioWorklet acceptance checks.
web-test-nam-chain: web-build
	$(PYTHON) scripts/web.py test-nam-chain

# Re-run browser assertions against the most recently built production WASM.
web-test-nam-chain-current:
	$(PYTHON) scripts/web.py test-nam-chain

web-test-nam-model-worklet: test web-build
	$(PYTHON) scripts/web.py test-nam-model-worklet

web-test-nam-model-worklet-current:
	$(PYTHON) scripts/web.py test-nam-model-worklet

test-nam-model-runtime:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_nam_model_runtime_tests --test-filter '^tabletfx_nam_model_runtime_tests$$' --verbose

test-nam-post-processor:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_nam_post_processor_tests --test-filter '^tabletfx_nam_post_processor_tests$$' --verbose

bench-nam-model-runtime:
	$(PYTHON) scripts/run_cmake.py bench-nam-model-runtime

bench-nam-model-library-pack:
	$(PYTHON) scripts/run_cmake.py bench-nam-model-library-pack

test-nam-model-library-pack-bench:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_nam_model_library_pack_bench --test-filter '^tabletfx_nam_model_library_pack_bench_smoke$$' --verbose

windows-build-nam-model-library-pack-bench:
	$(PYTHON) scripts/run_cmake.py windows-test-build-target --build-target tabletfx_nam_model_library_pack_bench

test-windows-nam-model-library-pack-bench: windows-build-nam-model-library-pack-bench
	$(PYTHON) scripts/run_cmake.py test-windows-nam-model-library-pack-bench

bench-nam-model-quality:
	$(PYTHON) scripts/run_cmake.py bench-nam-model-quality

bench-wasapi-nam-model-route:
	$(PYTHON) scripts/run_cmake.py bench-wasapi-nam-model-route

test-wasapi-nam-model-route:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_nam_model_route_tests --test-filter '^tabletfx_wasapi_nam_model_route_tests$$' --verbose
