.PHONY: inspect-dsp-performance-requirements inspect-performance-makefile bootstrap-goose-for-benchmark bench-language-dsp publish-dsp-performance-checkpoint-plan publish-dsp-performance-checkpoint
inspect-dsp-performance-requirements:
	$(PYTHON) scripts/inspect_source_lines.py "DSP_PERFORMANCE_REQUIREMENTS.md" 1 220

inspect-performance-makefile:
	$(PYTHON) scripts/inspect_source_lines.py "Makefile" 1 260

bootstrap-goose-for-benchmark:
	$(PYTHON) scripts/bootstrap_goose_for_benchmark.py

bench-language-dsp:
	$(PYTHON) scripts/benchmark_language_dsp.py

publish-dsp-performance-checkpoint-plan:
	$(PYTHON) scripts/publish_dsp_performance_checkpoint.py plan

publish-dsp-performance-checkpoint:
	$(PYTHON) scripts/publish_dsp_performance_checkpoint.py publish
