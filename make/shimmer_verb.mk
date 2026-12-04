.PHONY: test-project-shimmer-verb bench-project-shimmer-verb


test-project-shimmer-verb:
	python3 scripts/shimmer_verb_harness.py test

bench-project-shimmer-verb:
	python3 scripts/shimmer_verb_harness.py bench

.PHONY: web-test-project-shimmer-verb
web-test-project-shimmer-verb: test-project-shimmer-verb web-build
	$(PYTHON) scripts/web.py test-project-shimmer-verb
