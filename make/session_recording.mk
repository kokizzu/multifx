NODE ?= node

.PHONY: test-session-recorder-codec
test-session-recorder-codec:
	$(NODE) --test tests/test_session_recorder_codec.mjs
	$(NODE) tests/bench_session_recorder_ring.mjs
