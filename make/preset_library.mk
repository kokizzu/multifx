.PHONY: web-test-preset-library
web-build: web-build-nam-inspector

web-test-preset-library: web-build-nam-inspector
	$(PYTHON) scripts/web.py test-preset-library
