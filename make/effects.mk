.PHONY: test-euclidean-delay web-test-euclidean-delay bench-euclidean-delay

.PHONY: web-test-studio-pan-delay
web-test-studio-pan-delay: web-build
	$(PYTHON) scripts/web.py test-studio-pan-delay

test-euclidean-delay:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_euclidean_delay_tests

web-test-euclidean-delay: test-euclidean-delay web-build
	$(PYTHON) scripts/web.py test-euclidean-delay

bench-euclidean-delay:
	$(PYTHON) scripts/run_cmake.py bench-euclidean-delay

.PHONY: test-synth-texture-reverb web-test-synth-texture-reverb bench-synth-texture-reverb

test-synth-texture-reverb:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_synth_texture_reverb_tests

web-test-synth-texture-reverb: test-synth-texture-reverb web-build
	$(PYTHON) scripts/web.py test-synth-texture-reverb

bench-synth-texture-reverb:
	$(PYTHON) scripts/run_cmake.py bench-synth-texture-reverb

.PHONY: test-prime-drum-machine web-test-prime-drum-machine bench-prime-drum-machine
test-prime-drum-machine:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_prime_drum_machine_tests

web-test-prime-drum-machine: test-prime-drum-machine web-build
	$(PYTHON) scripts/web.py test-prime-drum-machine

bench-prime-drum-machine:
	$(PYTHON) scripts/run_cmake.py bench-prime-drum-machine
.PHONY: bench-fractal-three-voice-synth-bass
bench-fractal-three-voice-synth-bass:
	$(PYTHON) scripts/run_cmake.py bench-fractal-three-voice-synth-bass
.PHONY: inspect-fractal-synth-bass-benchmark
inspect-fractal-synth-bass-benchmark:
	$(PYTHON) scripts/inspect_fractal_synth_bass_benchmark.py

.PHONY: bench-step-tremolo

bench-step-tremolo:
	$(PYTHON) scripts/run_cmake.py bench-step-tremolo

.PHONY: bench-fractal-tremolo-ducking
bench-fractal-tremolo-ducking:
	$(PYTHON) scripts/run_cmake.py bench-fractal-tremolo-ducking
.PHONY: bench-prime-global-eq
bench-prime-global-eq:
.PHONY: test-tone-master-tube-bias-tremolo bench-tone-master-tube-bias-tremolo
test-tone-master-tube-bias-tremolo:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_tone_master_tube_bias_tremolo_tests --test-filter '^tabletfx_tone_master_tube_bias_tremolo_tests$$' --verbose

bench-tone-master-tube-bias-tremolo:
	$(PYTHON) scripts/run_cmake.py bench-tone-master-tube-bias-tremolo
	python3 scripts/run_cmake.py bench-prime-global-eq
.PHONY: web-test-prime-global-eq
web-test-prime-global-eq: web-build
	$(PYTHON) scripts/web.py test-prime-global-eq

.PHONY: test-fast-hard-gate web-test-fast-hard-gate bench-fast-hard-gate
test-fast-hard-gate:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_fast_hard_gate_tests

web-test-fast-hard-gate: test-fast-hard-gate web-build
	$(PYTHON) scripts/web.py test-fast-hard-gate

bench-fast-hard-gate:
	$(PYTHON) scripts/run_cmake.py bench-fast-hard-gate

.PHONY: test-plex-verb web-test-fractal-plex-verb bench-plex-verb
test-plex-verb:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_plex_verb_tests

web-test-fractal-plex-verb: test-plex-verb web-build
	$(PYTHON) scripts/web.py test-fractal-plex-verb

bench-plex-verb:
	$(PYTHON) scripts/run_cmake.py bench-plex-verb

.PHONY: test-fractal-ladder-filter web-test-fractal-ladder-filter bench-fractal-ladder-filter
test-fractal-ladder-filter:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_ladder_filter_tests

web-test-fractal-ladder-filter: test-fractal-ladder-filter web-build
	$(PYTHON) scripts/web.py test-fractal-ladder-filter

bench-fractal-ladder-filter:
	$(PYTHON) scripts/run_cmake.py bench-fractal-ladder-filter

.PHONY: web-test-fender-tremolo-controls
web-test-fender-tremolo-controls: web-build
	$(PYTHON) scripts/web.py test-fender-tremolo-controls

.PHONY: inspect-fender-tremolo-control-context
inspect-fender-tremolo-control-context:
	$(PYTHON) scripts/inspect_effect_context.py 'tests/test_tremolo.cpp::void test_lfo_clip_shape_and_default_identity' 'tests/test_tremolo.cpp::LFO clip' 'tests/test_tremolo.cpp::clipped_samples'

.PHONY: test-stereo-harmonic-tremolo web-test-stereo-harmonic-tremolo bench-stereo-harmonic-tremolo
test-stereo-harmonic-tremolo:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_stereo_harmonic_tremolo_tests

web-test-stereo-harmonic-tremolo: test-stereo-harmonic-tremolo web-build
	$(PYTHON) scripts/web.py test-stereo-harmonic-tremolo

bench-stereo-harmonic-tremolo:
	$(PYTHON) scripts/run_cmake.py bench-stereo-harmonic-tremolo

.PHONY: test-ratchet web-test-ratchet bench-ratchet
test-ratchet:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_ratchet_tests

web-test-ratchet: test-ratchet web-build
	$(PYTHON) scripts/web.py test-ratchet

bench-ratchet:
	$(PYTHON) scripts/run_cmake.py bench-ratchet
.PHONY: test-nonlinear-reverb
test-nonlinear-reverb:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_nonlinear_reverb_tests

.PHONY: web-test-nonlinear-reverb web-smoke-nonlinear-reverb bench-nonlinear-reverb
web-test-nonlinear-reverb: test-nonlinear-reverb web-build
	$(PYTHON) scripts/web.py test-nonlinear-reverb
web-smoke-nonlinear-reverb: ## Run focused browser checks against the existing WASM build.
	$(PYTHON) scripts/web.py test-nonlinear-reverb

bench-nonlinear-reverb:
	$(PYTHON) scripts/run_cmake.py bench-nonlinear-reverb

.PHONY: test-heliosphere-delay web-test-heliosphere-delay web-smoke-heliosphere-delay
test-heliosphere-delay:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_heliosphere_delay_tests

web-test-heliosphere-delay: test-heliosphere-delay web-build
	$(PYTHON) scripts/web.py test-heliosphere-delay

web-smoke-heliosphere-delay:
	$(PYTHON) scripts/web.py test-heliosphere-delay

.PHONY: bench-heliosphere-delay
bench-heliosphere-delay:
	$(PYTHON) scripts/run_cmake.py bench-heliosphere-delay

.PHONY: test-crystal-echoes web-test-crystal-echoes web-smoke-crystal-echoes bench-crystal-echoes
test-crystal-echoes:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_crystal_echoes_tests --test-filter tabletfx_crystal_echoes_tests --verbose

web-test-crystal-echoes: test-crystal-echoes web-build
	$(PYTHON) scripts/web.py test-crystal-echoes

web-smoke-crystal-echoes:
	$(PYTHON) scripts/web.py test-crystal-echoes

bench-crystal-echoes:
	$(PYTHON) scripts/run_cmake.py bench-crystal-echoes

.PHONY: test-crisscross-delay web-test-crisscross-delay web-smoke-crisscross-delay bench-crisscross-delay
test-crisscross-delay:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_crisscross_delay_tests --test-filter tabletfx_crisscross_delay_tests --verbose

web-test-crisscross-delay: test-crisscross-delay web-build
	$(PYTHON) scripts/web.py test-crisscross-delay

web-smoke-crisscross-delay:
	$(PYTHON) scripts/web.py test-crisscross-delay

bench-crisscross-delay:
	$(PYTHON) scripts/run_cmake.py bench-crisscross-delay

.PHONY: test-tesselator-delay web-test-tesselator-delay web-smoke-tesselator-delay bench-tesselator-delay
test-tesselator-delay:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_tesselator_delay_tests --test-filter tabletfx_tesselator_delay_tests --verbose

web-test-tesselator-delay: test-tesselator-delay web-build
	$(PYTHON) scripts/web.py test-tesselator-delay

web-smoke-tesselator-delay:
	$(PYTHON) scripts/web.py test-tesselator-delay

bench-tesselator-delay:
	$(PYTHON) scripts/run_cmake.py bench-tesselator-delay
.PHONY: test-acoustic-simulator bench-acoustic-simulator
test-acoustic-simulator:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_acoustic_simulator_tests --test-filter tabletfx_acoustic_simulator_tests --verbose
bench-acoustic-simulator:
	$(PYTHON) scripts/run_cmake.py bench-acoustic-simulator
.PHONY: test-porta-box424 bench-porta-box424
test-porta-box424:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_porta_box424_tests --test-filter tabletfx_porta_box424_tests --verbose

bench-porta-box424:
	$(PYTHON) scripts/run_cmake.py bench-porta-box424

.PHONY: web-test-porta-box424 web-smoke-porta-box424
web-test-porta-box424: test-porta-box424 web-build
	$(PYTHON) scripts/web.py test-porta-box424

web-smoke-porta-box424:
	$(PYTHON) scripts/web.py test-porta-box424

.PHONY: inspect-wasm-effect-exports
inspect-wasm-effect-exports:
	$(PYTHON) scripts/inspect_wasm_effect_exports.py

.PHONY: inspect-porta-box424-context
inspect-porta-box424-context:
	$(PYTHON) scripts/inspect_effect_context.py 'make/effects.mk::test-prime-eleven-reverb' 'make/effects.mk::bench-prime-eleven-reverb' 'make/effects.mk::web-test-prime-eleven-reverb' 'scripts/run_cmake.py::bench-prime-eleven-reverb' 'scripts/run_cmake.py::bench_prime_eleven_reverb' 'scripts/checkpoint_line_selectors.py::src/web/wasm_chain.cpp' 'scripts/checkpoint_line_selectors.py::porta_box424'

.PHONY: inspect-porta-flagship-context
inspect-porta-flagship-context:
	$(PYTHON) scripts/inspect_effect_context.py 'FLAGSHIP_EFFECT_COMPARISON.md::PortaBox 424' 'research-state.json::Tesselator' 'research-state.json::active_goal_checkpoints' 'research-state.json::acoustic-simulator'
	$(PYTHON) scripts/inspect_effect_context.py 'scripts/checkpoint_line_selectors.py::porta-box424-effect' 'scripts/checkpoint_line_selectors.py::STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-effect"]' 'scripts/checkpoint_line_selectors.py::hunk_headers' 'scripts/publish_isolated_checkpoint.py::record_name' 'web/app.js::selftest' 'web/app.js::porta-box424' 'web/app.js::runPortaBox424BrowserSmokeTest'

.PHONY: inspect-porta-app-diff
inspect-porta-app-diff:
	$(PYTHON) scripts/inspect_porta_effect_diff.py web/app.js porta-box424

.PHONY: web-test-acoustic-simulator web-smoke-acoustic-simulator
web-test-acoustic-simulator: test-acoustic-simulator web-build
	$(PYTHON) scripts/web.py test-acoustic-simulator
web-smoke-acoustic-simulator:
	$(PYTHON) scripts/web.py test-acoustic-simulator
.PHONY: web-test-poly-sustain web-smoke-poly-sustain bench-poly-sustain

web-test-poly-sustain: test-poly-sustain web-build
	$(PYTHON) scripts/web.py test-poly-sustain

web-smoke-poly-sustain:
	$(PYTHON) scripts/web.py test-poly-sustain

bench-poly-sustain:
	$(PYTHON) scripts/run_cmake.py bench-poly-sustain
.PHONY: test-multiband-compressor web-test-multiband-compressor bench-multiband-compressor test-multiband-publish-selector
test-multiband-compressor:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_multiband_compressor_tests --test-filter tabletfx_multiband_compressor_tests --verbose

web-test-multiband-compressor: test-multiband-compressor web-build
	$(PYTHON) scripts/web.py test-multiband-compressor

bench-multiband-compressor:
	$(PYTHON) scripts/run_cmake.py bench-multiband-compressor

test-multiband-publish-selector:
	$(PYTHON) scripts/test_multiband_checkpoint_selector.py

.PHONY: test-dynamic-bloom web-test-dynamic-bloom web-smoke-dynamic-bloom bench-dynamic-bloom
test-dynamic-bloom:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_dynamic_bloom_tests

web-test-dynamic-bloom: test-dynamic-bloom web-build
	$(PYTHON) scripts/web.py test-dynamic-bloom

web-smoke-dynamic-bloom:
	$(PYTHON) scripts/web.py test-dynamic-bloom

bench-dynamic-bloom:
	$(PYTHON) scripts/run_cmake.py bench-dynamic-bloom

.PHONY: test-xr1-cabinet-ir test-xr1-cabinet-ir-filters web-test-xr1-cabinet-ir-filters bench-xr1-cabinet-ir-filters
test-xr1-cabinet-ir:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_cabinet_ir_tests

test-xr1-cabinet-ir-filters: web-build
	$(PYTHON) scripts/web.py test-xr1-cabinet-ir-filters

web-test-xr1-cabinet-ir-filters: test-xr1-cabinet-ir test-xr1-cabinet-ir-filters

bench-xr1-cabinet-ir-filters:
	$(PYTHON) scripts/run_cmake.py bench-xr1-cabinet-ir-filters

.PHONY: test-muff-fuzz web-test-muff-fuzz
test-muff-fuzz:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_muff_fuzz_tests

web-test-muff-fuzz: test-muff-fuzz web-build
	$(PYTHON) scripts/web.py test-muff-fuzz
.PHONY: test-glooper web-test-glooper bench-glooper
test-glooper:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_glooper_tests
web-test-glooper: test-glooper web-build
	$(PYTHON) scripts/web.py test-glooper
bench-glooper:
	$(PYTHON) scripts/run_cmake.py bench-glooper
.PHONY: bench-porta-preamp
bench-porta-preamp:
	python3 scripts/run_cmake.py bench-porta-preamp


inspect-ladder-publisher-context:

inspect-porta-browser-context:
	python3 scripts/inspect_porta_browser_context.py

.PHONY: test-prime-eleven-reverb bench-prime-eleven-reverb
test-prime-eleven-reverb:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_prime_eleven_reverb_tests --test-filter tabletfx_prime_eleven_reverb_tests --verbose

bench-prime-eleven-reverb:
	$(PYTHON) scripts/run_cmake.py bench-prime-eleven-reverb

.PHONY: web-test-prime-eleven-reverb web-smoke-prime-eleven-reverb
web-test-prime-eleven-reverb: test-prime-eleven-reverb web-build
	$(PYTHON) scripts/web.py test-prime-eleven-reverb

web-smoke-prime-eleven-reverb:
	$(PYTHON) scripts/web.py test-prime-eleven-reverb

.PHONY: test-prime-bbd-delay bench-prime-bbd-delay web-test-prime-bbd-delay web-smoke-prime-bbd-delay
test-prime-bbd-delay:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_prime_bbd_delay_tests --test-filter tabletfx_prime_bbd_delay_tests --verbose


bench-prime-bbd-delay:
	$(PYTHON) scripts/run_cmake.py bench-prime-bbd-delay

web-test-prime-bbd-delay: test-prime-bbd-delay web-build
	$(PYTHON) scripts/web.py test-prime-bbd-delay

web-smoke-prime-bbd-delay:
	$(PYTHON) scripts/web.py test-prime-bbd-delay

.PHONY: test-reverse-reverb web-test-reverse-reverb web-smoke-reverse-reverb bench-reverse-reverb
test-reverse-reverb:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_reverse_reverb_tests --test-filter tabletfx_reverse_reverb_tests --verbose

web-test-reverse-reverb: test-reverse-reverb web-build
	$(PYTHON) scripts/web.py test-reverse-reverb

web-smoke-reverse-reverb:
	$(PYTHON) scripts/web.py test-reverse-reverb

bench-reverse-reverb:
	$(PYTHON) scripts/run_cmake.py bench-reverse-reverb

.PHONY: test-barber-pole-phaser web-test-barber-pole-phaser web-smoke-barber-pole-phaser bench-barber-pole-phaser
test-barber-pole-phaser:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_barber_pole_phaser_tests --test-filter tabletfx_barber_pole_phaser_tests --verbose

web-test-barber-pole-phaser: test-barber-pole-phaser web-build
	$(PYTHON) scripts/web.py test-barber-pole-phaser

web-smoke-barber-pole-phaser:
	$(PYTHON) scripts/web.py test-barber-pole-phaser

bench-barber-pole-phaser:
	$(PYTHON) scripts/run_cmake.py bench-barber-pole-phaser

.PHONY: test-deluxe-looper web-test-deluxe-looper
test-deluxe-looper:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_deluxe_looper_tests --test-filter tabletfx_deluxe_looper_tests

web-test-deluxe-looper: test web-build
	$(PYTHON) scripts/web.py test-deluxe-looper

.PHONY: bench-deluxe-looper
bench-deluxe-looper:
	$(PYTHON) scripts/run_cmake.py bench-deluxe-looper

.PHONY: test-phrase-looper web-test-phrase-looper bench-phrase-looper
test-phrase-looper:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_looper_tests --test-filter tabletfx_looper_tests --verbose
web-test-phrase-looper: test-phrase-looper web-build
	$(PYTHON) scripts/web.py test-phrase-looper
bench-phrase-looper:
	$(PYTHON) scripts/run_cmake.py bench-phrase-looper
.PHONY: test-fractal-custom-shifter
test-fractal-custom-shifter:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_fractal_custom_shifter_tests --test-filter tabletfx_fractal_custom_shifter_tests --verbose
.PHONY: test-fractal-chromatic-pitch web-test-fractal-chromatic-pitch web-smoke-fractal-chromatic-pitch bench-fractal-chromatic-pitch
test-fractal-chromatic-pitch:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_fractal_chromatic_pitch_tests --test-filter tabletfx_fractal_chromatic_pitch_tests --verbose

web-test-fractal-chromatic-pitch: test-fractal-chromatic-pitch web-build
	$(PYTHON) scripts/web.py test-fractal-chromatic-pitch

web-smoke-fractal-chromatic-pitch: web-build
	$(PYTHON) scripts/web.py test-fractal-chromatic-pitch

bench-fractal-chromatic-pitch:
	$(PYTHON) scripts/run_cmake.py bench-fractal-chromatic-pitch
.PHONY: test-feedbacker web-test-feedbacker bench-feedbacker
test-feedbacker:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_feedbacker_tests --verbose
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-feedbacker: test-feedbacker web-build
	$(PYTHON) scripts/web.py test-feedbacker
bench-feedbacker:
	$(PYTHON) scripts/run_cmake.py bench-feedbacker
.PHONY: test-plex-delay-bypass-metrics
test-plex-delay-bypass-metrics:
	$(PYTHON) scripts/run_cmake.py test-plex-delay-bypass-metrics
include $(dir $(lastword $(MAKEFILE_LIST)))shimmer_verb.mk
.PHONY: test-mice-distortion web-test-mice-distortion bench-mice-distortion
test-mice-distortion:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_mice_distortion_tests --test-filter '^tabletfx_mice_distortion_tests$$' --verbose
web-test-mice-distortion: test-mice-distortion web-build
	$(PYTHON) scripts/web.py test-mice-distortion
bench-mice-distortion:
	$(PYTHON) scripts/run_cmake.py bench-mice-distortion
.PHONY: test-twelve-string-doubler web-test-twelve-string-doubler web-smoke-twelve-string-doubler bench-twelve-string-doubler
test-twelve-string-doubler:
web-test-twelve-string-doubler: test-twelve-string-doubler web-build
	$(PYTHON) scripts/web.py test-twelve-string-doubler
web-smoke-twelve-string-doubler:
	$(PYTHON) scripts/web.py test-twelve-string-doubler
bench-twelve-string-doubler:
	$(PYTHON) scripts/run_cmake.py bench-twelve-string-doubler
.PHONY: test-audio-driven-synth web-test-audio-driven-synth bench-audio-driven-synth
test-audio-driven-synth:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_audio_driven_synth_tests --test-filter '^tabletfx_audio_driven_synth_tests$$' --verbose

web-test-audio-driven-synth: test-audio-driven-synth web-build
	$(PYTHON) scripts/web.py test-audio-driven-synth

bench-audio-driven-synth:
	$(PYTHON) scripts/run_cmake.py bench-audio-driven-synth
