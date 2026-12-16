.PHONY: test-android-audio-boundary

# Native contract tests for the Android PCM/float boundary and duplex adapter.
# The test build uses a tiny Oboe API stub; it never downloads Android/Oboe SDKs.
test-android-audio-boundary:
	python3 scripts/android_oboe_host.py test
