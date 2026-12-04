.PHONY: inspect-dsp-performance-requirements inspect-performance-makefile inspect-tabletfx-full-goal-prompt bootstrap-goose-for-benchmark bench-language-dsp test-goose-host-bridge publish-dsp-performance-checkpoint-plan publish-dsp-performance-checkpoint
inspect-dsp-performance-requirements:
	$(PYTHON) scripts/inspect_source_lines.py "DSP_PERFORMANCE_REQUIREMENTS.md" 1 220

inspect-tabletfx-full-goal-prompt:
	$(PYTHON) scripts/inspect_source_lines.py "/tmp/TabletFX_Full_Goal_Prompt.md" 1 600

inspect-performance-makefile:
	$(PYTHON) scripts/inspect_source_lines.py "Makefile" 1 260

bootstrap-goose-for-benchmark:
	$(PYTHON) scripts/bootstrap_goose_for_benchmark.py

bench-language-dsp:
	$(PYTHON) scripts/benchmark_language_dsp.py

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
.PHONY: goose-bridge-publish-plan goose-bridge-publish
goose_bridge_checkpoint_paths := \
	--path DSP_PERFORMANCE_REQUIREMENTS.md \
	--path benchmarks/goose_host_bridge.goose \
	--path benchmarks/goose_host_bridge_native.cpp \
	--path benchmarks/goose_host_bridge_wasm.cpp \
	--path benchmarks/goose_host_bridge_windows.cpp \
	--path scripts/test_goose_host_bridge.py \
	--path make/performance.mk
goose_bridge_checkpoint_message := test: verify Goose C ABI across native, WASM, Windows build

goose-bridge-publish-plan:
	$(PYTHON) scripts/publish_isolated_paths.py plan $(goose_bridge_checkpoint_paths) --message "$(goose_bridge_checkpoint_message)"

goose-bridge-publish:
	$(PYTHON) scripts/publish_isolated_paths.py publish $(goose_bridge_checkpoint_paths) --message "$(goose_bridge_checkpoint_message)"
