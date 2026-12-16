.PHONY: build-linux-jack-host test-linux-jack-host \
	build-linux-jack-preset-graph test-linux-jack-preset-graph

# Linux real-time audio backends and host-side callback adapter checks.
build-linux-jack-host:
	$(PYTHON) scripts/linux_jack_host.py build

test-linux-jack-host:
	$(PYTHON) scripts/linux_jack_host.py test

# This portable preset-graph bridge and prerecorded-audio test do not require
# JACK development headers or a running JACK server.
build-linux-jack-preset-graph:
	$(PYTHON) scripts/linux_jack_host.py graph-build

test-linux-jack-preset-graph:
	$(PYTHON) scripts/linux_jack_host.py graph-test
