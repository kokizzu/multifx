.PHONY: build-linux-jack-host test-linux-jack-host

# Linux real-time audio backend and host-side callback adapter checks.
build-linux-jack-host:
	$(PYTHON) scripts/linux_jack_host.py build

test-linux-jack-host:
	$(PYTHON) scripts/linux_jack_host.py test
