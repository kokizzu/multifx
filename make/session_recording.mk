NODE ?= node
PYTHON ?= python3
MP3_INPUT ?=
MP3_OUTPUT ?=
MP3_ENCODER ?=

# Optional offline MP3 export through a user-installed encoder.
.PHONY: export-mp3 test-mp3-export
export-mp3:
	$(PYTHON) scripts/export_mp3.py --encoder "$(MP3_ENCODER)" \
		--input "$(MP3_INPUT)" --output "$(MP3_OUTPUT)"

test-mp3-export:
	$(PYTHON) scripts/test_mp3_export.py

.PHONY: plan-mp3-export-checkpoint apply-mp3-export-checkpoint \
	verify-mp3-export-checkpoint test-mp3-export-checkpoint
plan-mp3-export-checkpoint:
	$(PYTHON) scripts/record_tonegrid_mp3_export_checkpoint.py plan

apply-mp3-export-checkpoint:
	$(PYTHON) scripts/record_tonegrid_mp3_export_checkpoint.py apply

verify-mp3-export-checkpoint:
	$(PYTHON) scripts/record_tonegrid_mp3_export_checkpoint.py verify

test-mp3-export-checkpoint:
	$(PYTHON) scripts/test_tonegrid_mp3_export_checkpoint.py

.PHONY: plan-youtube-video-deferral-checkpoint \
	apply-youtube-video-deferral-checkpoint \
	verify-youtube-video-deferral-checkpoint \
	test-youtube-video-deferral-checkpoint
plan-youtube-video-deferral-checkpoint:
	$(PYTHON) scripts/record_tonegrid_video_reference_deferral.py plan

apply-youtube-video-deferral-checkpoint:
	$(PYTHON) scripts/record_tonegrid_video_reference_deferral.py apply

verify-youtube-video-deferral-checkpoint:
	$(PYTHON) scripts/record_tonegrid_video_reference_deferral.py verify

test-youtube-video-deferral-checkpoint:
	$(PYTHON) scripts/test_tonegrid_video_reference_deferral.py

.PHONY: test-paired-session-recorder test-windows-session-recorder
test-paired-session-recorder:
	$(PYTHON) scripts/run_cmake.py test-target \
		--build-target tabletfx_wasapi_session_recorder_tests \
		--test-filter '^tabletfx_wasapi_session_recorder_tests$$' --verbose

test-windows-session-recorder: test-paired-session-recorder

.PHONY: test-session-recorder-codec
test-session-recorder-codec:
	$(NODE) --check web/app.js
	$(NODE) --check web/audio-worklet.js
	$(NODE) --check web/session_recorder_ring.mjs
	$(NODE) --check tests/bench_session_recorder_ring.mjs
	$(NODE) --check web/session_recorder.mjs
	$(NODE) --check web/session_recorder_worker.js
	$(NODE) --check web/session_tone_snapshot.mjs
	$(NODE) --check web/session_project_document.mjs
	$(NODE) --test tests/test_session_recorder_codec.mjs
	$(NODE) --test tests/test_session_recorder_manifest.mjs
	$(NODE) --test tests/test_session_project_document.mjs
	$(NODE) --check web/session_recorder_manifest.mjs
	$(NODE) --test tests/test_session_tone_snapshot.mjs
	$(NODE) tests/bench_session_recorder_ring.mjs
	$(NODE) --test tests/test_session_project_render.mjs

.PHONY: test-session-project-render
test-session-project-render:
	$(NODE) --check web/session_project_render.mjs
	$(NODE) --test tests/test_session_project_render.mjs

.PHONY: test-session-project-document
test-session-project-document:
	$(NODE) --check web/session_project_document.mjs
	$(NODE) --test tests/test_session_project_document.mjs
	$(NODE) --test tests/test_session_project_backing.mjs

.PHONY: test-session-project-edit
test-session-project-edit:
	$(NODE) --check web/session_project_edit.mjs
	$(NODE) --test tests/test_session_project_edit.mjs

.PHONY: test-session-project-mix
test-session-project-mix:
	$(NODE) --check web/session_project_mix.mjs
	$(NODE) --test tests/test_session_project_mix.mjs

.PHONY: test-session-project-store
test-session-project-store:
	$(NODE) --check web/session_project_store.mjs
	$(NODE) --test tests/test_session_project_store.mjs

.PHONY: test-session-project-editor
test-session-project-editor: test-session-project-waveform
	$(NODE) --check web/session_project_editor.mjs
	$(NODE) --test tests/test_session_project_editor.mjs

.PHONY: test-session-project-waveform
test-session-project-waveform:
	$(NODE) --check web/session_project_waveform.mjs
	$(NODE) --test tests/test_session_project_waveform.mjs

.PHONY: bench-session-project-waveform
bench-session-project-waveform:
	$(NODE) --check tests/bench_session_project_waveform.mjs
	$(NODE) tests/bench_session_project_waveform.mjs

.PHONY: web-test-session-project-store
web-test-session-project-store:
	$(PYTHON) scripts/web.py test-session-project-store

.PHONY: web-test-session-project-editor
web-test-session-project-editor:
	$(PYTHON) scripts/web.py test-session-project-editor

.PHONY: bench-session-project-editor-export
bench-session-project-editor-export:
	$(NODE) --check tests/bench_session_project_editor_export.mjs
	/usr/bin/time -v $(NODE) --expose-gc tests/bench_session_project_editor_export.mjs

.PHONY: web-test-session-recorder
web-test-session-recorder: web-build
	$(PYTHON) scripts/web.py test-session-recorder

.PHONY: web-test-session-recorder-cached
web-test-session-recorder-cached:
	$(PYTHON) scripts/web.py test-session-recorder
