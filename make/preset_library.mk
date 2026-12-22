.PHONY: web-test-preset-library
web-build: web-build-nam-inspector

.PHONY: web-check-preset-library-syntax
web-check-preset-library-syntax:
	$(NODE) --check --input-type=module < web/app.js
	$(NODE) --check --input-type=module < web/preset_edit_snapshot.mjs
	$(NODE) --check --input-type=module < web/preset_library.js
	$(NODE) --check --input-type=module < web/preset_library_test.js

.PHONY: web-test-preset-edit-snapshot
web-test-preset-edit-snapshot:
	$(NODE) --test web/preset_edit_snapshot_test.mjs

web-test-preset-library: web-check-preset-library-syntax web-test-preset-edit-snapshot web-build-nam-inspector
	$(PYTHON) scripts/web.py test-preset-library
