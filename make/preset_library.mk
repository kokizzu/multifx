.PHONY: web-test-preset-library
web-build: web-build-nam-inspector

.PHONY: web-check-preset-library-syntax
web-check-preset-library-syntax:
	$(NODE) --check --input-type=module < web/preset_library.js
	$(NODE) --check --input-type=module < web/preset_library_test.js

web-test-preset-library: web-check-preset-library-syntax web-build-nam-inspector
	$(PYTHON) scripts/web.py test-preset-library
