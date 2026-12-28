.PHONY: build-linux-jack-host test-linux-jack-host \
	build-linux-jack-preset-graph test-linux-jack-preset-graph \
	test-linux-jack-nam-library test-linux-jack-preset-share \
	test-linux-jack-mbc-profile-save-as \
	test-linux-jack-stage-parameter-save-as

# Linux real-time audio backends and host-side callback adapter checks.
build-linux-jack-host:
	$(PYTHON) scripts/linux_jack_host.py build

test-linux-jack-host:
	$(PYTHON) scripts/linux_jack_host.py test

# CLI library import/list/save-selection routes use the JACK host executable,
# but require no live JACK server. Keep them separate from audio callback tests.
test-linux-jack-nam-library:
	$(PYTHON) scripts/linux_jack_host.py nam-library-test

# Portable preset-share commands run without opening a JACK audio endpoint.
test-linux-jack-preset-share:
	$(PYTHON) scripts/linux_jack_host.py preset-share-test

# Pass an actual browser share through both offline host commands and back.
.PHONY: test-linux-browser-preset-share
test-linux-browser-preset-share: build-linux-jack-host
	$(PYTHON) scripts/web.py test-linux-browser-preset-share

# Saved MBC profile selection and Save As run offline, without opening JACK.
test-linux-jack-mbc-profile-save-as:
	$(PYTHON) scripts/linux_jack_host.py mbc-profile-save-as-test

# Typed parameter edits, stage removal/reordering, and configured asset-free
# stage insertion are saved offline as a new sibling preset. Keep the historical
# target name for compatibility.
test-linux-jack-stage-parameter-save-as:
	$(PYTHON) scripts/linux_jack_host.py stage-parameter-save-as-test

# This portable preset-graph bridge and prerecorded-audio test do not require
# JACK development headers or a running JACK server.
build-linux-jack-preset-graph:
	$(PYTHON) scripts/linux_jack_host.py graph-build

test-linux-jack-preset-graph:
	$(PYTHON) scripts/linux_jack_host.py graph-test
