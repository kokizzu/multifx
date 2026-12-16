NODE ?= node

.PHONY: test-session-recorder-codec
test-session-recorder-codec:
	$(NODE) --check web/session_recorder.mjs
	$(NODE) --check web/session_recorder_worker.js
	$(NODE) --test tests/test_session_recorder_codec.mjs
	$(NODE) tests/bench_session_recorder_ring.mjs

.PHONY: web-test-session-recorder
web-test-session-recorder: web-build
	$(PYTHON) scripts/web.py test-session-recorder

.PHONY: web-test-session-recorder-cached
web-test-session-recorder-cached:
	$(PYTHON) scripts/web.py test-session-recorder
