.PHONY: bootstrap-goose-for-benchmark bench-language-dsp test-goose-host-bridge publish-dsp-performance-checkpoint-plan publish-dsp-performance-checkpoint
bootstrap-goose-for-benchmark:
	$(PYTHON) scripts/bootstrap_goose_for_benchmark.py

bench-language-dsp:
	$(PYTHON) scripts/benchmark_language_dsp.py


.PHONY: bench-rhythm-tap-input-gain
bench-rhythm-tap-input-gain:
	$(PYTHON) scripts/run_cmake.py bench-rhythm-tap-input-gain

.PHONY: bench-lfo1-sync
bench-lfo1-sync:
	$(PYTHON) scripts/run_cmake.py bench-lfo1-sync

.PHONY: bench-realtime-graph-switcher
bench-realtime-graph-switcher:
	$(PYTHON) scripts/run_cmake.py build --build-target tabletfx_realtime_graph_switcher_bench
	build/native/tabletfx_realtime_graph_switcher_bench

.PHONY: bench-rock-box-dist
bench-rock-box-dist:
	$(PYTHON) scripts/run_cmake.py build --build-target tabletfx_rock_box_dist_bench
	build/native/tabletfx_rock_box_dist_bench

.PHONY: bench-rock-box-boost
bench-rock-box-boost:
	$(PYTHON) scripts/run_cmake.py build --build-target tabletfx_rock_box_boost_bench
	build/native/tabletfx_rock_box_boost_bench

test-goose-host-bridge:
	$(PYTHON) scripts/test_goose_host_bridge.py

publish-dsp-performance-checkpoint-plan:
	$(PYTHON) scripts/publish_dsp_performance_checkpoint.py plan

publish-dsp-performance-checkpoint:
	$(PYTHON) scripts/publish_dsp_performance_checkpoint.py publish

.PHONY: test-sweep-delay-goose bench-sweep-delay-goose
test-sweep-delay-goose:
	$(PYTHON) scripts/benchmark_fractal_sweep_delay_goose.py --mode test

bench-sweep-delay-goose:
	$(PYTHON) scripts/benchmark_fractal_sweep_delay_goose.py --mode bench

.PHONY: bench-dattorro-reverb-goose
bench-dattorro-reverb-goose:
	$(PYTHON) scripts/benchmark_dattorro_reverb_goose.py

.PHONY: generate-sweep-delay-goose
generate-sweep-delay-goose: ## Generate the checked-in C output for the Goose SweepDelay kernel.
	$(PYTHON) scripts/generate_sweep_delay_goose.py

.PHONY: generate-greer-lightspeed-goose
generate-greer-lightspeed-goose:
	$(PYTHON) scripts/generate_greer_lightspeed_goose.py
