.PHONY: web-test-three-band-drive web-smoke-three-band-drive
web-test-three-band-drive: test-three-band-drive web-build
	$(PYTHON) scripts/web.py test-three-band-drive

web-smoke-three-band-drive:
	$(PYTHON) scripts/web.py test-three-band-drive
