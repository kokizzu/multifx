.PHONY: test-project-shimmer-verb bench-project-shimmer-verb


test-project-shimmer-verb:
	python3 scripts/shimmer_verb_harness.py test

bench-project-shimmer-verb:
	python3 scripts/shimmer_verb_harness.py bench

.PHONY: web-test-project-shimmer-verb
web-test-project-shimmer-verb: test-project-shimmer-verb web-build
	$(PYTHON) scripts/web.py test-project-shimmer-verb

.PHONY: web-smoke-project-shimmer-verb
web-smoke-project-shimmer-verb:
	$(PYTHON) scripts/web.py test-project-shimmer-verb

.PHONY: isolated-project-shimmer-verb-plan isolated-project-shimmer-verb-publish
isolated-project-shimmer-verb-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan project-shimmer-verb

isolated-project-shimmer-verb-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish project-shimmer-verb

.PHONY: isolated-restore-muff-fuzz-wasm-adapter-plan isolated-restore-muff-fuzz-wasm-adapter-publish
isolated-restore-muff-fuzz-wasm-adapter-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan restore-muff-fuzz-wasm-adapter

isolated-restore-muff-fuzz-wasm-adapter-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish restore-muff-fuzz-wasm-adapter
