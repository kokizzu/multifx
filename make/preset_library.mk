.PHONY: web-test-preset-library
web-build: web-build-nam-inspector

.PHONY: web-check-preset-library-syntax
web-check-preset-library-syntax:
	$(NODE) --check --input-type=module < web/app.js
	$(NODE) --check --input-type=module < web/preset_edit_snapshot.mjs
	$(NODE) --check --input-type=module < web/preset_process_order.mjs
	$(NODE) --check --input-type=module < web/scene_drives.mjs
	$(NODE) --check --input-type=module < web/audio-worklet.js
	$(NODE) --check --input-type=module < web/preset_library.js
	$(NODE) --check --input-type=module < web/preset_share.js
	$(NODE) --check --input-type=module < web/preset_library_test.js

.PHONY: web-test-preset-replacement
web-test-preset-replacement:
	$(NODE) --test web/preset_replacement_test.mjs

.PHONY: web-test-preset-edit-snapshot
web-test-preset-edit-snapshot: web-test-preset-replacement
	$(NODE) --test web/preset_edit_snapshot_test.mjs

.PHONY: web-test-preset-process-order
web-test-preset-process-order:
	$(NODE) --test web/preset_process_order_test.mjs

web-test-preset-library: web-check-preset-library-syntax web-test-preset-edit-snapshot web-test-preset-process-order web-build-nam-inspector
	$(PYTHON) scripts/web.py test-preset-library

# Exercise the production preset stage editor and local-copy persistence in Chrome.
.PHONY: web-test-preset-stage-editor web-smoke-preset-stage-editor
web-test-preset-stage-editor: web-check-preset-library-syntax web-test-preset-edit-snapshot web-test-preset-process-order web-build
	$(PYTHON) scripts/web.py test-preset-stage-editor

web-smoke-preset-stage-editor: web-check-preset-library-syntax web-test-preset-edit-snapshot web-test-preset-process-order
	$(PYTHON) scripts/web.py test-preset-stage-editor
