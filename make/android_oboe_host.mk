.PHONY: test-android-audio-boundary

# Android Oboe callback-boundary contract tests; uses a local Oboe stub.
test-android-audio-boundary:
	$(MAKE) -f android/Makefile test-android-audio-boundary
