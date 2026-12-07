PUBLISH_CHECKPOINTS := \
	all dly08 effect-modules picker room-reverb hall-reverb plate-reverb spring-reverb \
	auto-swell rotary-speaker ring-mod rhythmic-slicer step-filter notch-filter \
	reverse-delay ducking-delay modulated-delay filtered-delay sweep-delay \
	formant-filter fm9-formant-morph harmonic-resonator multiband-compressor bit-crusher \
	dimension-chorus triple-double-chorus four-band-resonator diatonic-harmonizer \
	grain-delay pitch-arpeggiator pitch-feedback-delay feedback-generator \
	shimmer-reverb convolution-reverb mono-guitar-synth flagship-catalog \
 five-band-eq phrase-looper note-generator enhancer resonant-delay harmonic-tremolo \
  auto-swell-delay shuffling-looper ten-tap-delay auto-pan megatap-delay de-esser \
  dual-engine-distortion vibe multi-delay porta-preamp pitch-sequence rhythm-tap-delay plex-delay flagship-delays \
    celestial-reverb cloud-reverb mercator-dist fractal-three-voice-synth fractal-tzf octobot am-ring-mod tape-echo octave-fuzz fractal-xvr asheville-pattrn rock-box-dist rock-box-boost stereo-panner headrush-bbd-mode headrush-cverb-ten-second-ir poly-sustain step-filter-delay fractal-volume-pan deluxe-looper
PUBLISH_CHECKPOINTS += fender-pitch-sequence-audit
PUBLISH_CHECKPOINTS += fender-virtual-capo-mix
PUBLISH_CHECKPOINTS += fender-studio-delay-pan
PUBLISH_CHECKPOINTS += fender-studio-delay-repeat-eq
PUBLISH_CHECKPOINTS += studio-delay-tempo-sync
PUBLISH_CHECKPOINTS += fractal-tremolo-ducking-core-fix
PUBLISH_CHECKPOINTS += fractal-flanger-lfo-high-cut
PUBLISH_CHECKPOINTS += fender-volume-pedal-mute
PUBLISH_CHECKPOINTS += fm9-formant-control-lfo
PUBLISH_CHECKPOINTS += headrush-prime-drop-tune
PUBLISH_CHECKPOINTS += fender-stereo-flanger-phase
PUBLISH_CHECKPOINTS += fender-flanger-tap-division
PUBLISH_CHECKPOINTS += fender-phaser-90-tap-division
PUBLISH_CHECKPOINTS += fender-harmonic-tremolo-mode
PUBLISH_CHECKPOINTS += fender-tremolo-lfo-clip
PUBLISH_CHECKPOINTS += fender-tremolo-duty-cycle
PUBLISH_CHECKPOINTS += fractal-source-correction
PUBLISH_CHECKPOINTS += fractal-chorus-voice-count
PUBLISH_CHECKPOINTS += fractal-chorus-delay-range
PUBLISH_CHECKPOINTS += axom-source-audit
PUBLISH_CHECKPOINTS += phaser-stage-controls

.PHONY: inspect-stadium-delay-trails
inspect-stadium-delay-trails:
	$(PYTHON) scripts/inspect_delay_trails.py
PUBLISH_CHECKPOINTS += stadium-delay-trails

.PHONY: test-delay-unit
test-delay-unit:
	$(PYTHON) scripts/run_cmake.py test-delay-unit

.PHONY: test-stadium-delay-trails web-test-stadium-delay-trails
test-stadium-delay-trails:
	$(PYTHON) scripts/run_cmake.py build
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_delay_tests
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-stadium-delay-trails: test-stadium-delay-trails web-build
	$(PYTHON) scripts/web.py test-stadium-delay-trails

.PHONY: test-fender-tremolo-duty-cycle web-test-fender-tremolo-duty-cycle
test-fender-tremolo-duty-cycle:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_tremolo_tests
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-fender-tremolo-duty-cycle: test-fender-tremolo-duty-cycle web-build
	$(PYTHON) scripts/web.py test-fender-tremolo-duty-cycle

.PHONY: bench-fender-tremolo-duty-cycle
bench-fender-tremolo-duty-cycle:
	$(PYTHON) scripts/run_cmake.py bench-fender-tremolo-duty-cycle

.PHONY: test-fender-harmonic-tremolo-mode web-test-fender-harmonic-tremolo-mode bench-fender-harmonic-tremolo-mode
test-fender-harmonic-tremolo-mode:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_harmonic_tremolo_tests
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-fender-harmonic-tremolo-mode: test-fender-harmonic-tremolo-mode web-build
	$(PYTHON) scripts/web.py test-fender-harmonic-tremolo-mode

bench-fender-harmonic-tremolo-mode:
	$(PYTHON) scripts/run_cmake.py bench-fender-harmonic-tremolo-mode



PUBLISH_CHECKPOINTS += fractal-tzf-auto

.PHONY: test-fender-stereo-flanger-phase web-test-fender-stereo-flanger-phase
test-fender-stereo-flanger-phase:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_flanger_tests

web-test-fender-stereo-flanger-phase: test web-build
	$(PYTHON) scripts/web.py test-fender-stereo-flanger-phase

.PHONY: test-fender-flanger-tap-division web-test-fender-flanger-tap-division
test-fender-flanger-tap-division:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_flanger_tests
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-fender-flanger-tap-division: test web-build
	$(PYTHON) scripts/web.py test-fender-flanger-tap-division

.PHONY: test-fender-phaser-90-tap-division web-test-fender-phaser-90-tap-division
test-fender-phaser-90-tap-division:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_phaser_tests
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-fender-phaser-90-tap-division: test web-build
	$(PYTHON) scripts/web.py test-fender-phaser-90-tap-division

.PHONY: test-fender-tremolo-lfo-clip web-test-fender-tremolo-lfo-clip
test-fender-tremolo-lfo-clip:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_tremolo_tests
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-fender-tremolo-lfo-clip: test web-build
	$(PYTHON) scripts/web.py test-fender-tremolo-lfo-clip

.PHONY: test-fractal-tremolo-ducking web-test-fractal-tremolo-ducking
test-fractal-tremolo-ducking:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_tremolo_tests

web-test-fractal-tremolo-ducking: test-fractal-tremolo-ducking web-build
	$(PYTHON) scripts/web.py test-fractal-tremolo-ducking
.PHONY: test-fractal-tremolo-start-phase web-test-fractal-tremolo-start-phase
test-fractal-tremolo-start-phase:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_tremolo_tests

web-test-fractal-tremolo-start-phase: test-fractal-tremolo-start-phase test-optical-tremolo web-build
	$(PYTHON) scripts/web.py test-fractal-tremolo-start-phase

.PHONY: fractal-tremolo-start-phase-plan fractal-tremolo-start-phase-stage fractal-tremolo-start-phase-publish
fractal-tremolo-start-phase-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fractal-tremolo-start-phase

fractal-tremolo-start-phase-stage:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint fractal-tremolo-start-phase

fractal-tremolo-start-phase-publish:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint fractal-tremolo-start-phase

.PHONY: tremolo-ducking-header-fix-plan tremolo-ducking-header-fix-stage tremolo-ducking-header-fix-publish
tremolo-ducking-header-fix-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint tremolo-ducking-header-fix

tremolo-ducking-header-fix-stage:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint tremolo-ducking-header-fix

tremolo-ducking-header-fix-publish:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint tremolo-ducking-header-fix


.PHONY: test-fractal-tzf-auto web-test-fractal-tzf-auto
test-fractal-tzf-auto:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_manual_thru_zero_flanger_tests
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-fractal-tzf-auto: test web-build
	$(PYTHON) scripts/web.py test-fractal-tzf-auto

PUBLISH_CHECKPOINTS += fractal-vco-response
PUBLISH_CHECKPOINTS += fractal-flanger-lfo-bypass-reset

.PHONY: test-fractal-vco-response web-test-fractal-vco-response bench-fractal-flanger-vco
test-fractal-vco-response:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_manual_thru_zero_flanger_tests
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-fractal-vco-response: test-fractal-vco-response web-build
	$(PYTHON) scripts/web.py test-fractal-tzf-auto

bench-fractal-flanger-vco:
	$(PYTHON) scripts/run_cmake.py bench-fractal-flanger-vco

.PHONY: bench-fractal-tzf-bass-focus
bench-fractal-tzf-bass-focus:
	/usr/bin/cmake --build build/native --target tabletfx_fractal_tzf_bass_focus_bench
	build/native/tabletfx_fractal_tzf_bass_focus_bench
.PHONY: isolated-fractal-tzf-bass-focus-publish
isolated-fractal-tzf-bass-focus-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish fractal-tzf-bass-focus
.PHONY: publish-plan publish-checkpoint
PUBLISH_CHECKPOINTS += volume-pan
PUBLISH_CHECKPOINTS += stereo-filter
PUBLISH_CHECKPOINTS += step-tremolo
PUBLISH_CHECKPOINTS += fractal-ring-mod-tracking
PUBLISH_CHECKPOINTS += fractal-peq-types-solo
PUBLISH_CHECKPOINTS += fractal-filter-auto-wah
PUBLISH_CHECKPOINTS += fractal-filter-envelope
PUBLISH_CHECKPOINTS += fractal-filter-ladder
PUBLISH_CHECKPOINTS += chromatic-pitch-delay
PUBLISH_CHECKPOINTS += fractal-rotary-depth
PUBLISH_CHECKPOINTS += xr1-cabinet-ir
PUBLISH_CHECKPOINTS += xr1-global-eq
PUBLISH_CHECKPOINTS += fractal-octave-divider
PUBLISH_CHECKPOINTS += line6-double-take
PUBLISH_CHECKPOINTS += fender-eq5-graphic
PUBLISH_CHECKPOINTS += fractal-optical-tremolo
PUBLISH_CHECKPOINTS += fractal-bias-trem
PUBLISH_CHECKPOINTS += fender-vibratone fender-universe-vibe line6-four-osc-generator line6-poly-detune
PUBLISH_CHECKPOINTS += fractal-poly-pitch-range
PUBLISH_CHECKPOINTS += fractal-diatonic-custom-scale
PUBLISH_CHECKPOINTS += fender-pedal-shifter
PUBLISH_CHECKPOINTS += fender-pedal-detune
PUBLISH_CHECKPOINTS += fractal-touch-wah-mix
PUBLISH_CHECKPOINTS += flagship-control-routing
PUBLISH_CHECKPOINTS += stadium-mutant-filter
PUBLISH_CHECKPOINTS += fractal-chromatic-harmonizer
PUBLISH_CHECKPOINTS += fractal-diatonic-harmonizer
PUBLISH_CHECKPOINTS += feedback-generator-modes
PUBLISH_CHECKPOINTS += line6-stadium-3osc-research
PUBLISH_CHECKPOINTS += fractal-resonator-input-gain
PUBLISH_CHECKPOINTS += stadium-seven-band-peq
PUBLISH_CHECKPOINTS += fractal-chorus-tempo
PUBLISH_CHECKPOINTS += fractal-global-mix-chorus
PUBLISH_CHECKPOINTS += fractal-global-mix-flanger
PUBLISH_CHECKPOINTS += fractal-flanger-auto-depth
PUBLISH_CHECKPOINTS += fractal-synth-bass-latency
PUBLISH_CHECKPOINTS += fractal-tremolo-ducking
PUBLISH_CHECKPOINTS += fractal-tremolo-start-phase
PUBLISH_CHECKPOINTS += tremolo-ducking-header-fix
PUBLISH_CHECKPOINTS += fender-studio-delay-modulation

.PHONY: fender-studio-delay-modulation-plan fender-studio-delay-modulation-stage fender-studio-delay-modulation-publish inspect-fender-studio-delay-modulation-diff
fender-studio-delay-modulation-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fender-studio-delay-modulation

fender-studio-delay-modulation-stage:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint fender-studio-delay-modulation

fender-studio-delay-modulation-publish:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint fender-studio-delay-modulation

inspect-fender-studio-delay-modulation-diff:
	$(PYTHON) scripts/publish_checkpoint.py diff --checkpoint fender-studio-delay-modulation --match studio --match studio_pan_delay --match studioPanDelay --match "Studio Pan Delay" --match fender-studio-delay --match modulation --match Modulation --match mod_rate --match mod_depth --match mod_mode --match "Mod Rate" --match "Mod Depth" --match "Mod Mode" --match spillover --match Spillover

inspect-studio-delay-modulation-code-diff:
	$(PYTHON) scripts/publish_checkpoint.py diff --checkpoint fender-studio-delay-modulation --path apps/studio_pan_delay_bench.cpp --path include/tabletfx/effects/studio_pan_delay.hpp --path src/effects/studio_pan_delay.cpp --path tests/test_studio_pan_delay.cpp

inspect-studio-delay-modulation-browser-diff:
	$(PYTHON) scripts/publish_checkpoint.py diff --checkpoint fender-studio-delay-modulation --path src/web/wasm_chain.cpp --path web/app.js --path web/audio-worklet.js --path web/index.html --match studio --match studio_pan_delay --match studioPanDelay --match "Studio Pan Delay" --match mod_rate --match mod_depth --match mod_mode --match spillover

inspect-studio-delay-modulation-tooling-diff:
	$(PYTHON) scripts/publish_checkpoint.py diff --checkpoint fender-studio-delay-modulation --path make/effects.mk --path make/publish.mk --path scripts/checkpoint_line_selectors.py --path scripts/publish_checkpoint.py --path scripts/test_checkpoint_line_selectors.py --path scripts/web.py --match studio --match Studio --match fender-studio-delay --match FENDER_STUDIO_DELAY_MODULATION --match spillover

inspect-studio-delay-modulation-docs-diff:
	$(PYTHON) scripts/publish_checkpoint.py diff --checkpoint fender-studio-delay-modulation --path EFFECTS_MATRIX.md --path FLAGSHIP_EFFECT_COMPARISON.md --path IMPLEMENTATION_CHECKLIST.md --path LATENCY_AND_QUALITY.md --path research-state.json --match studio-pan-delay --match "Studio Pan Delay" --match "Studio Delay" --match fender-studio-delay --match spillover


.PHONY: test-fractal-chorus-tempo web-test-fractal-chorus-tempo bench-fractal-chorus-tempo
test-fractal-chorus-tempo:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_chorus_tests
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-fractal-chorus-tempo: test-fractal-chorus-tempo web-build
	$(PYTHON) scripts/web.py test-fractal-chorus-tempo

bench-fractal-chorus-tempo:
	$(PYTHON) scripts/run_cmake.py bench-fractal-chorus-tempo

.PHONY: test-fractal-global-mix-chorus web-test-fractal-global-mix-chorus bench-fractal-global-mix-chorus
test-fractal-global-mix-chorus:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_chorus_tests
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-fractal-global-mix-chorus: test-fractal-global-mix-chorus web-build
	$(PYTHON) scripts/web.py test-fractal-global-mix-chorus

bench-fractal-global-mix-chorus:
	$(PYTHON) scripts/run_cmake.py bench-fractal-chorus-tempo

.PHONY: test-fractal-global-mix-flanger web-test-fractal-global-mix-flanger bench-fractal-global-mix-flanger
test-fractal-global-mix-flanger:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_flanger_tests
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-fractal-global-mix-flanger: test-fractal-global-mix-flanger web-build
	$(PYTHON) scripts/web.py test-fractal-global-mix-flanger

bench-fractal-global-mix-flanger:
	$(PYTHON) scripts/run_cmake.py bench-fractal-global-mix-flanger

.PHONY: publish-plan-fractal-global-mix-flanger
publish-plan-fractal-global-mix-flanger:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fractal-global-mix-flanger

.PHONY: fractal-synth-bass-latency-plan fractal-synth-bass-latency-stage fractal-synth-bass-latency-publish
fractal-synth-bass-latency-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fractal-synth-bass-latency
fractal-synth-bass-latency-stage:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint fractal-synth-bass-latency
fractal-synth-bass-latency-publish:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint fractal-synth-bass-latency
.PHONY: publish-plan-fractal-global-mix-chorus
publish-plan-fractal-global-mix-chorus:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fractal-global-mix-chorus

.PHONY: publish-volume-pan-plan publish-volume-pan

.PHONY: inspect-effect-api
inspect-effect-api:
	python3 scripts/inspect_effect_api.py

.PHONY: inspect-web-effect-path
inspect-web-effect-path:
	python3 scripts/inspect_web_effect_path.py
.PHONY: test-convolution-reverb
.PHONY: test-fender-pedal-detune web-test-fender-pedal-detune
test-fender-pedal-detune:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_pedal_detune_tests
.PHONY: fractal-flanger-auto-depth-plan fractal-flanger-auto-depth-stage fractal-flanger-auto-depth-publish
fractal-flanger-auto-depth-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fractal-flanger-auto-depth

fractal-flanger-auto-depth-stage:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint fractal-flanger-auto-depth

fractal-flanger-auto-depth-publish:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint fractal-flanger-auto-depth


web-test-fender-pedal-detune: web-build
	$(PYTHON) scripts/web.py test-fender-pedal-detune
.PHONY: test-pitch-sequence test-poly-sustain
.PHONY: test-volume-pan test-stereo-filter web-test-volume-pan web-test-stereo-filter
.PHONY: test-volume-pedal web-test-volume-pedal
.PHONY: test-formant-filter web-test-formant-control-lfo

.PHONY: inspect-volume-pan-path
inspect-volume-pan-path:
	$(PYTHON) scripts/inspect_volume_pan_path.py



test-convolution-reverb:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_convolution_reverb_tests

test-pitch-sequence:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_pitch_sequence_tests

test-poly-sustain:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_poly_sustain_tests

test-volume-pan:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_volume_pan_tests

test-stereo-filter:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_stereo_filter_tests

web-test-volume-pan:
	$(PYTHON) scripts/web.py test-volume-pan

web-test-stereo-filter:
	$(PYTHON) scripts/web.py test-stereo-filter

.PHONY: test-fractal-resonator-input-gain web-test-fractal-resonator-input-gain
test-fractal-resonator-input-gain:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_four_band_resonator_tests
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-fractal-resonator-input-gain: web-build
	$(PYTHON) scripts/web.py test-fractal-resonator-input-gain

.PHONY: test-fractal-resonator web-test-fractal-resonator
test-fractal-resonator:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_resonator_tests

web-test-fractal-resonator: test-fractal-resonator web-build
	$(PYTHON) scripts/web.py test-fractal-resonator

.PHONY: test-fractal-three-voice-synth-mix web-test-fractal-three-voice-synth-mix
test-fractal-three-voice-synth-mix:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_fractal_three_voice_synth_tests

web-test-fractal-three-voice-synth-mix: test-fractal-three-voice-synth-mix web-build
	$(PYTHON) scripts/web.py test-fractal-three-voice-synth-mix

.PHONY: bench-fractal-three-voice-synth-mix
bench-fractal-three-voice-synth-mix:
	$(PYTHON) scripts/run_cmake.py bench-fractal-three-voice-synth-mix

.PHONY: isolated-browser-test-stability-plan isolated-browser-test-stability-publish
isolated-browser-test-stability-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan browser-test-stability

isolated-browser-test-stability-publish:
.PHONY: test-step-tremolo web-test-step-tremolo inspect-web-build-path inspect-web-smoke-path
.PHONY: test-optical-tremolo test-fractal-bias-trem web-test-fractal-bias-trem
.PHONY: test-vibe test-vibratone test-note-generator web-test-fender-vibratone web-test-fender-universe-vibe web-test-line6-four-osc-generator test-poly-detune web-test-line6-poly-detune web-test-fractal-poly-pitch-range web-test-fender-pedal-shifter web-test-fractal-diatonic-custom-scale test-fender-pedal-shifter
test-vibe:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_vibe_tests

test-step-tremolo:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_step_tremolo_tests

test-optical-tremolo:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_optical_tremolo_tests

test-fractal-bias-trem:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_fractal_bias_trem_tests

web-test-fractal-bias-trem: web-build
	$(PYTHON) scripts/web.py test-fractal-bias-trem

test-vibratone:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_vibratone_tests

test-note-generator:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_note_generator_tests

web-test-fender-vibratone: web-build
	$(PYTHON) scripts/web.py test-fender-vibratone

web-test-fender-universe-vibe: web-build
	$(PYTHON) scripts/web.py test-fender-universe-vibe

web-test-line6-four-osc-generator: web-build
	$(PYTHON) scripts/web.py test-line6-four-osc-generator

test-poly-detune:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_poly_detune_tests

web-test-line6-poly-detune: web-build
	$(PYTHON) scripts/web.py test-line6-poly-detune

web-test-fractal-poly-pitch-range: web-build
	$(PYTHON) scripts/web.py test-fractal-poly-pitch-range

.PHONY: web-test-fractal-pitch-global-mix
web-test-fractal-pitch-global-mix: web-build
	$(PYTHON) scripts/web.py test-fractal-pitch-global-mix

.PHONY: web-test-fractal-global-mix-additional
web-test-fractal-global-mix-additional: test web-build
	$(PYTHON) scripts/web.py test-fractal-global-mix-additional

.PHONY: bench-fractal-global-mix-additional
bench-fractal-global-mix-additional:
	$(PYTHON) scripts/run_cmake.py bench-fractal-global-mix-additional

test-fender-pedal-shifter:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_poly_pitch_shifter_tests

web-test-fender-pedal-shifter: web-build
	$(PYTHON) scripts/web.py test-fender-pedal-shifter

web-test-fractal-diatonic-custom-scale: web-build
	$(PYTHON) scripts/web.py test-fractal-diatonic-custom-scale

web-test-step-tremolo:
	$(PYTHON) scripts/web.py test-step-tremolo

inspect-web-build-path:
	$(PYTHON) scripts/web.py inspect-build-path

inspect-web-smoke-path:
	$(PYTHON) scripts/web.py inspect-smoke-path

.PHONY: inspect-stage-helper
inspect-stage-helper:
	$(PYTHON) scripts/inspect_stage_helper.py

.PHONY: validate-phaser-staged-index
validate-phaser-staged-index:
	$(PYTHON) scripts/validate_phaser_staged_index.py
.PHONY: inspect-effect-draft-sources
inspect-effect-draft-sources:
	$(PYTHON) scripts/inspect_effect_draft_sources.py

.PHONY: inspect-prime-drum-machine-draft inspect-loop-quantizer-draft inspect-studio-pan-delay-draft
inspect-prime-drum-machine-draft:
	$(PYTHON) scripts/inspect_effect_draft_sources.py include/tabletfx/effects/prime_drum_machine.hpp src/effects/prime_drum_machine.cpp tests/test_prime_drum_machine.cpp apps/prime_drum_machine_bench.cpp

inspect-loop-quantizer-draft:
	$(PYTHON) scripts/inspect_effect_draft_sources.py include/tabletfx/effects/loop_quantizer.hpp src/effects/loop_quantizer.cpp tests/test_loop_quantizer.cpp

inspect-studio-pan-delay-draft:
	$(PYTHON) scripts/inspect_effect_draft_sources.py include/tabletfx/effects/studio_pan_delay.hpp src/effects/studio_pan_delay.cpp tests/test_studio_pan_delay.cpp apps/studio_pan_delay_bench.cpp

.PHONY: inspect-phaser-effect-integration
inspect-phaser-effect-integration:
	$(PYTHON) scripts/inspect_effect_draft_sources.py --phaser-integration

PUBLISH_CHECKPOINTS += prime-reverb-tails
PUBLISH_CHECKPOINTS += fractal-synth-output-level
PUBLISH_CHECKPOINTS += fender-3d-chorus
PUBLISH_CHECKPOINTS += fractal-surround-delay
PUBLISH_CHECKPOINTS += tone-master-small-hall
PUBLISH_CHECKPOINTS += fractal-plex-shift
PUBLISH_CHECKPOINTS += fractal-plex-detune
PUBLISH_CHECKPOINTS += fractal-plex-bypass
PUBLISH_CHECKPOINTS += pitch-ring-mod
PUBLISH_CHECKPOINTS += headrush-phaser-stereo
PUBLISH_CHECKPOINTS += headrush-phase-invert
PUBLISH_CHECKPOINTS += stadium-dynamics-sidechain
PUBLISH_CHECKPOINTS += fractal-global-mix-delay
PUBLISH_CHECKPOINTS += fractal-megatap-global-mix
PUBLISH_CHECKPOINTS += fractal-multitap-global-mix
PUBLISH_CHECKPOINTS += fractal-phaser-global-mix
PUBLISH_CHECKPOINTS += fractal-global-mix-additional
PUBLISH_CHECKPOINTS += essex-vibe
PUBLISH_CHECKPOINTS += euclidean-delay
PUBLISH_CHECKPOINTS += synth-texture-reverb
PUBLISH_CHECKPOINTS += prime-drum-machine
PUBLISH_CHECKPOINTS += make-optional-inspect
PUBLISH_CHECKPOINTS += fractal-plex-verb

.PHONY: test-publish-checkpoint-line-selector
test-publish-checkpoint-line-selector:
	python3 scripts/test_checkpoint_line_selectors.py
	python3 scripts/test_checkpoint_line_replacements.py
	python3 scripts/test_checkpoint_patch_rebase.py

.PHONY: inspect-publish-checkpoint-line-selector
inspect-publish-checkpoint-line-selector:
	python3 scripts/inspect_checkpoint_line_selectors.py

.PHONY: inspect-checkpoint-line-operations
inspect-checkpoint-line-operations:
	python3 scripts/inspect_checkpoint_line_operations.py

.PHONY: inspect-synth-selector-ranges
inspect-synth-selector-ranges:
	python3 scripts/inspect_synth_selector_ranges.py



PUBLISH_CHECKPOINTS += prime-global-eq
PUBLISH_CHECKPOINTS += cached-index-verify
PUBLISH_CHECKPOINTS += fractal-tremolo-start-phase-core-fix
.PHONY: $(foreach checkpoint,$(PUBLISH_CHECKPOINTS),publish-$(checkpoint)-plan stage-$(checkpoint) publish-$(checkpoint))

publish-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint "$(CHECKPOINT)"

publish-checkpoint:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint "$(CHECKPOINT)"



.PHONY: publish-tone-master-modulated-large-hall-plan stage-tone-master-modulated-large-hall
publish-tone-master-modulated-large-hall-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint "tone-master-modulated-large-hall"

stage-tone-master-modulated-large-hall:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint "tone-master-modulated-large-hall"

inspect-prime-doc-sections:
	$(PYTHON) scripts/inspect_prime_docs.py

inspect-studio-delay-memory:
	$(PYTHON) scripts/inspect_studio_delay_memory.py

define publish-checkpoint-rules
publish-$(1)-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint "$(1)"

stage-$(1):
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint "$(1)"

publish-$(1):
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint "$(1)"
endef

$(foreach checkpoint,$(PUBLISH_CHECKPOINTS),$(eval $(call publish-checkpoint-rules,$(checkpoint))))
.PHONY: publish-%-apply
publish-%-apply:
	python3 scripts/publish_checkpoint.py publish --checkpoint "$*"
.PHONY: unstage-%
unstage-%:
	$(PYTHON) scripts/publish_checkpoint.py unstage --checkpoint "$*"
inspect-effect-picker:
	python3 scripts/inspect_effect_picker.py

.PHONY: inspect-pitch-ring-mod-draft
inspect-pitch-ring-mod-draft:
	python3 scripts/inspect_effect_draft.py "pitch_ring_mod"





.PHONY: inspect-stereo-crossover-integration
.PHONY: inspect-publish-checkpoint
inspect-publish-checkpoint:
	python3 scripts/inspect_publish_checkpoint.py

.PHONY: test-mutant-filter web-test-mutant-filter
test-mutant-filter:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_mutant_filter_tests

web-test-mutant-filter: web-build
	$(PYTHON) scripts/web.py test-mutant-filter

.PHONY: test-fractal-chromatic-harmonizer web-test-fractal-chromatic-harmonizer
test-fractal-chromatic-harmonizer:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_fractal_chromatic_harmonizer_tests

web-test-fractal-chromatic-harmonizer: web-build
	$(PYTHON) scripts/web.py test-fractal-chromatic-harmonizer

.PHONY: test-fractal-diatonic-harmonizer web-test-fractal-diatonic-harmonizer bench-fractal-diatonic-harmonizer
test-fractal-diatonic-harmonizer:
	$(PYTHON) scripts/run_cmake.py test --verbose --test-filter "tabletfx_fractal_(diatonic|chromatic)_harmonizer_tests"

web-test-fractal-diatonic-harmonizer: web-build
	$(PYTHON) scripts/web.py test-fractal-diatonic-harmonizer

bench-fractal-diatonic-harmonizer:
	$(PYTHON) scripts/run_cmake.py bench-fractal-diatonic-harmonizer

.PHONY: bench-headrush-phaser-stereo
bench-headrush-phaser-stereo:
	$(PYTHON) scripts/run_cmake.py bench-headrush-phaser-stereo

.PHONY: sync-primary-main-plan sync-primary-main-apply
sync-primary-main-plan:
	$(PYTHON) scripts/sync_published_main.py plan

sync-primary-main-apply:
	$(PYTHON) scripts/sync_published_main.py apply

.PHONY: bench-feedback-generator
bench-feedback-generator:
	$(PYTHON) scripts/run_cmake.py bench-feedback-generator

.PHONY: bench-shuffling-looper
bench-shuffling-looper:
	$(PYTHON) scripts/run_cmake.py bench-shuffling-looper

.PHONY: web-test-stereo-panner
web-test-stereo-panner: test web-build
	$(PYTHON) scripts/web.py test-stereo-panner

test-volume-pedal:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_volume_pedal_tests

web-test-volume-pedal: test web-build
	$(PYTHON) scripts/web.py test-volume-pedal

test-formant-filter:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_formant_filter_tests

web-test-formant-control-lfo: test web-build
	$(PYTHON) scripts/web.py test-formant-control-lfo

.PHONY: web-test-headrush-drop-tune
web-test-headrush-drop-tune: test web-build
	$(PYTHON) scripts/web.py test-headrush-drop-tune

.PHONY: publish-fender-memory-delay-plan stage-fender-memory-delay publish-fender-memory-delay
publish-fender-memory-delay-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fender-memory-delay

stage-fender-memory-delay:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint fender-memory-delay

publish-fender-memory-delay:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint fender-memory-delay

.PHONY: test-fender-memory-delay web-test-fender-memory-delay bench-fender-memory-delay
test-fender-memory-delay:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_modulated_delay_tests

web-test-fender-memory-delay: test-fender-memory-delay web-build
	$(PYTHON) scripts/web.py test

bench-fender-memory-delay:
	$(PYTHON) scripts/run_cmake.py bench-fender-memory-delay
 .PHONY: inspect-stadium-delay-probe
inspect-stadium-delay-probe:
	python3 scripts/inspect_stadium_delay_probe.py

.PHONY: test-headrush-phase-invert web-test-headrush-phase-invert bench-headrush-phase-invert
test-headrush-phase-invert:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_phase_invert_tests

web-test-headrush-phase-invert: test-headrush-phase-invert web-build
	$(PYTHON) scripts/web.py test-headrush-phase-invert

bench-headrush-phase-invert:
	$(PYTHON) scripts/run_cmake.py bench-headrush-phase-invert

.PHONY: test-stadium-dynamics-sidechain web-test-stadium-dynamics-sidechain bench-stadium-dynamics-sidechain
test-stadium-dynamics-sidechain:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_compressor_tests

web-test-stadium-dynamics-sidechain: test-stadium-dynamics-sidechain web-build
	$(PYTHON) scripts/web.py test-stadium-dynamics-sidechain

bench-stadium-dynamics-sidechain:
	$(PYTHON) scripts/run_cmake.py bench-stadium-dynamics-sidechain

.PHONY: test-fractal-global-mix-delay web-test-fractal-global-mix-delay bench-fractal-global-mix-delay
test-fractal-global-mix-delay:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_delay_tests
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

web-test-fractal-global-mix-delay: test-fractal-global-mix-delay web-build
	$(PYTHON) scripts/web.py test-fractal-global-mix-delay

bench-fractal-global-mix-delay:
	$(PYTHON) scripts/run_cmake.py bench-fractal-global-mix-delay

.PHONY: test-fractal-surround-delay web-test-fractal-surround-delay bench-fractal-surround-delay
test-fractal-surround-delay:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_fractal_surround_delay_tests

web-test-fractal-surround-delay: test-fractal-surround-delay web-build
	$(PYTHON) scripts/web.py test-fractal-surround-delay

bench-fractal-surround-delay:
	$(PYTHON) scripts/run_cmake.py bench-fractal-surround-delay

.PHONY: test-fractal-megatap-global-mix web-test-fractal-megatap-global-mix bench-fractal-megatap-global-mix
test-fractal-megatap-global-mix:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_megatap_delay_tests

web-test-fractal-megatap-global-mix: test-fractal-megatap-global-mix web-build
	$(PYTHON) scripts/web.py test-fractal-megatap-global-mix

bench-fractal-megatap-global-mix:
	$(PYTHON) scripts/run_cmake.py bench-fractal-megatap-global-mix

.PHONY: test-fractal-multitap-global-mix web-test-fractal-multitap-global-mix bench-fractal-multitap-global-mix
test-fractal-multitap-global-mix:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_multi_delay_tests --test-filter '^tabletfx_multi_delay_tests$$'

web-test-fractal-multitap-global-mix: test-fractal-multitap-global-mix web-build
	$(PYTHON) scripts/web.py test-fractal-multitap-global-mix

bench-fractal-multitap-global-mix:
	$(PYTHON) scripts/run_cmake.py bench-fractal-multitap-global-mix

.PHONY: test-fractal-phaser-global-mix web-test-fractal-phaser-global-mix bench-fractal-phaser-global-mix
test-fractal-phaser-global-mix:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_phaser_tests

web-test-fractal-phaser-global-mix: test-fractal-phaser-global-mix web-build
	$(PYTHON) scripts/web.py test-fractal-phaser-global-mix

bench-fractal-phaser-global-mix:
	$(PYTHON) scripts/run_cmake.py bench-fractal-phaser-global-mix
.PHONY: publish-plan-fractal-global-mix-delay
publish-plan-fractal-global-mix-delay:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fractal-global-mix-delay
.PHONY: inspect-resonator-context
inspect-resonator-context:
	python3 scripts/inspect_effect_context.py CMakeLists.txt include/tabletfx/effects.hpp src/effects.cpp src/web/wasm_chain.cpp::effect_count web/audio-worklet.js::const EFFECTS web/app.js::EFFECT_NAMES web/app.js::effect-category-filter web/app.js::expectedEffectIds web/index.html::data-effect="121"
.PHONY: inspect-checkpoint-selection
inspect-checkpoint-selection:
	python3 scripts/inspect_checkpoint_selection.py
.PHONY: inspect-resonator-api
inspect-resonator-api:
	python3 scripts/inspect_effect_context.py CMakeLists.txt::tabletfx_core include/tabletfx/effects.hpp::class src/effects.cpp::class src/web/wasm_chain.cpp::effect_count web/audio-worklet.js::EFFECTS web/app.js::EFFECT_NAMES web/app.js::effect-category-filter web/app.js::expectedEffectIds
.PHONY: inspect-resonator-web
inspect-resonator-web:
	python3 scripts/inspect_effect_context.py src/web/wasm_chain.cpp::effect_count src/web/wasm_chain.cpp::process_effect src/web/wasm_chain.cpp::set_enabled web/audio-worklet.js::EFFECTS web/app.js::EFFECT_NAMES web/app.js::EFFECT_CATEGORIES web/app.js::expectedEffectIds web/index.html::data-effect
.PHONY: inspect-resonator-bench-context
inspect-resonator-bench-context:
	python3 scripts/inspect_effect_context.py apps/resonator_bench.cpp::callback apps/studio_pan_delay_bench.cpp::elapsed_nanoseconds scripts/run_cmake.py::bench-fractal-phaser-global-mix
.PHONY: bench-resonator
bench-resonator:
	$(PYTHON) scripts/run_cmake.py bench-resonator
.PHONY: inspect-resonator-module
inspect-resonator-module:
	python3 scripts/inspect_effect_context.py include/tabletfx/effects/resonator.hpp src/effects/resonator.cpp

.PHONY: inspect-resonator-web-focused
inspect-resonator-web-focused:
	python3 scripts/inspect_effect_context.py src/web/wasm_chain.cpp::121U src/web/wasm_chain.cpp::pitch_ring_mod_ src/web/wasm_chain.cpp::tf_chain_set_pitch_ring_mod web/audio-worklet.js::pitchRingMod web/app.js::pitchRingMod web/app.js::runPitchRingModBrowserSmokeTest web/app.js::expectedEffectIds web/index.html::pitch-ring-mod scripts/web.py::pitch_ring_mod
.PHONY: inspect-loop-runtime-context
inspect-loop-runtime-context:
	python3 scripts/inspect_effect_context.py 'include/tabletfx/effects/looper.hpp::[[nodiscard]] bool record() noexcept' 'include/tabletfx/effects/looper.hpp::LooperState state()' 'include/tabletfx/effects/looper.hpp::void process(std::span<float>' 'include/tabletfx/effects/looper.hpp::if (state_ == LooperState::Recording)' 'include/tabletfx/effects/looper.hpp::const std::size_t destination = loop_frames_ * channels_;' 'include/tabletfx/effects/looper.hpp::void stop()' 'include/tabletfx/effects/looper.hpp::stop();' 'include/tabletfx/effects/looper.hpp::void begin_replacement_recording' 'include/tabletfx/effects/looper.hpp::std::unique_ptr<float[]>' 'include/tabletfx/effects/looper.hpp::auto_record_enabled_' 'tests/test_looper.cpp::#include' 'tests/test_looper.cpp::operator new(std::size_t' 'tests/test_looper.cpp::test_process_does_not_allocate' 'CMakeLists.txt::src/effects.cpp' 'CMakeLists.txt::tabletfx_looper_tests' 'tests/test_looper.cpp::int main'

.PHONY: inspect-resonator-wasm-header
inspect-resonator-wasm-header:
	python3 scripts/inspect_effect_context.py src/web/wasm_chain.cpp::tabletfx/effects.hpp src/web/wasm_chain.cpp::tf_chain_set_pitch_ring_mod

.PHONY: inspect-resonator-picker-category
inspect-resonator-picker-category:
	python3 scripts/inspect_effect_context.py web/index.html::data-effect=\"121\" web/index.html::effect-category-filter web/index.html::id=\"effect-search\" web/app.js::function\ updateEffectBrowser web/app.js::Pitch\ Ring\ Mod web/app.js::pitchRingMod: web/app.js::expectedEffectIds web/app.js::runPitchRingModBrowserSmokeTest

.PHONY: inspect-resonator-bridge-review
inspect-resonator-bridge-review:
	python3 scripts/inspect_effect_context.py src/web/wasm_chain.cpp::configure_resonator src/web/wasm_chain.cpp::parameters.mode src/web/wasm_chain.cpp::manual_frequency_hz src/web/wasm_chain.cpp::filter_location src/web/wasm_chain.cpp::input_mode 'src/web/wasm_chain.cpp::resonator_->set_parameters' src/web/wasm_chain.cpp::tf_chain_set_resonator 'src/web/wasm_chain.cpp::resonator_->reset' 'src/web/wasm_chain.cpp::make_unique<tabletfx::Resonator>' src/web/wasm_chain.cpp::122U src/web/wasm_chain.cpp::effect_count web/audio-worklet.js::resonator web/app.js::resonatorControls web/app.js::runResonatorBrowserSmokeTest web/app.js::resonator: web/index.html::Fractal\ Resonator\ controls scripts/web.py::resonator.cpp

.PHONY: inspect-fender-phaser-docs
inspect-fender-phaser-docs:
	python3 scripts/inspect_effect_context.py 'IMPLEMENTATION_CHECKLIST.md::stage-count gap' 'FLAGSHIP_EFFECT_COMPARISON.md::Phaser' 'FLAGSHIP_EFFECT_COMPARISON.md::PHASER' 'research-state.json::phaser' 'research-state.json::next'

.PHONY: inspect-flagship-checklist
inspect-flagship-checklist:
	python3 scripts/inspect_effect_context.py IMPLEMENTATION_CHECKLIST.md::AXOM IMPLEMENTATION_CHECKLIST.md::ToneMaster IMPLEMENTATION_CHECKLIST.md::Stadium IMPLEMENTATION_CHECKLIST.md::FM9 IMPLEMENTATION_CHECKLIST.md::HeadRush IMPLEMENTATION_CHECKLIST.md::XR1 FLAGSHIP_EFFECT_COMPARISON.md::AXOM FLAGSHIP_EFFECT_COMPARISON.md::ToneMaster FLAGSHIP_EFFECT_COMPARISON.md::Stadium FLAGSHIP_EFFECT_COMPARISON.md::FM9 FLAGSHIP_EFFECT_COMPARISON.md::HeadRush FLAGSHIP_EFFECT_COMPARISON.md::XR1

.PHONY: inspect-main-goal-prompt
inspect-main-goal-prompt:
	python3 scripts/inspect_main_goal_prompt.py

.PHONY: inspect-resonator-web-layout
inspect-resonator-web-layout:
	python3 scripts/inspect_effect_context.py web/app.js::EFFECT_NAMES web/app.js::EFFECT_CATEGORIES web/app.js::pitchRingMod: web/app.js::runPitchRingModBrowserSmokeTest web/app.js::expectedEffectIds web/index.html::Pitch\ Ring\ Mod\ controls scripts/web.py::pitch_ring_mod.cpp scripts/run_cmake.py::def\ bench_resonator make/publish.mk::bench-resonator

.PHONY: bench-studio-pan-delay
bench-studio-pan-delay:
	$(PYTHON) scripts/run_cmake.py bench-studio-pan-delay

.PHONY: bench-headrush-bbd-mode
bench-headrush-bbd-mode:
	$(PYTHON) scripts/run_cmake.py bench-headrush-bbd-mode

.PHONY: inspect-current-feature-docs
inspect-current-feature-docs:
	@python3 scripts/inspect_effect_context.py src/effects.cpp::resonator src/effects.cpp::studio_pan_delay include/tabletfx/effects.hpp::resonator.hpp include/tabletfx/effects.hpp::studio_pan_delay.hpp

.PHONY: inspect-studio-web-layout
inspect-studio-web-layout:
	@python3 scripts/inspect_effect_context.py web/index.html::data-effect=\"122\" web/index.html::data-category=\"filter\" web/app.js::The\ Delay\ category\ must\ include\ the\ current\ delay\ effects web/app.js::let\ resonatorSmoke web/app.js::runResonatorBrowserSmokeTest web/app.js::Checking\ Fractal\ Resonator scripts/web.py::_tf_chain_set_resonator scripts/web.py::expectedEffectIds scripts/web.py::resonator src/web/wasm_chain.cpp::tf_chain_set_resonator web/audio-worklet.js::resonator

.PHONY: publish-fractal-resonator-effect-plan stage-fractal-resonator-effect publish-fractal-resonator-effect
publish-fractal-resonator-effect-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint "fractal-resonator-effect"

stage-fractal-resonator-effect:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint "fractal-resonator-effect"

publish-fractal-resonator-effect:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint "fractal-resonator-effect"

.PHONY: bench-essex-vibe
bench-essex-vibe:
	$(PYTHON) scripts/run_cmake.py bench-essex-vibe
PUBLISH_CHECKPOINTS += fast-hard-gate
.PHONY: publish-fast-hard-gate-plan stage-fast-hard-gate publish-fast-hard-gate
publish-fast-hard-gate-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint "fast-hard-gate"
stage-fast-hard-gate:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint "fast-hard-gate"
publish-fast-hard-gate:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint "fast-hard-gate"
	$(PYTHON) scripts/publish_checkpoint.py diff --checkpoint "fast-hard-gate" --path web/app.js --match fastHardGate --match "Fast Hard Gate" --match "length !== 129" --match "length: 129" --match "length, 129" --match "parityEnabled[128] = false"
	$(PYTHON) scripts/publish_checkpoint.py diff --checkpoint "fast-hard-gate" --path research-state.json --match "Line 6 Helix Stadium XL Hard Gate audit"

PUBLISH_CHECKPOINTS += muff-fuzz
PUBLISH_CHECKPOINTS += porta-box424-classification
PUBLISH_CHECKPOINTS += fractal-ladder-filter-effect

.PHONY: publish-fractal-ladder-filter-effect-plan stage-fractal-ladder-filter-effect publish-fractal-ladder-filter-effect
publish-fractal-ladder-filter-effect-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint "fractal-ladder-filter-effect"

stage-fractal-ladder-filter-effect:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint "fractal-ladder-filter-effect"

publish-fractal-ladder-filter-effect:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint "fractal-ladder-filter-effect"
.PHONY: publish-porta-box424-classification-plan stage-porta-box424-classification publish-porta-box424-classification
publish-porta-box424-classification-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint "porta-box424-classification"
stage-porta-box424-classification:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint "porta-box424-classification"
publish-porta-box424-classification:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint "porta-box424-classification"
.PHONY: publish-muff-fuzz-plan stage-muff-fuzz publish-muff-fuzz
publish-muff-fuzz-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint "muff-fuzz"

stage-muff-fuzz:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint "muff-fuzz"

publish-muff-fuzz:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint "muff-fuzz"

.PHONY: fractal-tremolo-trigger-threshold-browser-plan fractal-tremolo-trigger-threshold-browser-stage fractal-tremolo-trigger-threshold-browser-unstage fractal-tremolo-trigger-threshold-browser-publish
fractal-tremolo-trigger-threshold-browser-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fractal-tremolo-trigger-threshold-browser

fractal-tremolo-trigger-threshold-browser-stage:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint fractal-tremolo-trigger-threshold-browser

fractal-tremolo-trigger-threshold-browser-unstage:
	$(PYTHON) scripts/publish_checkpoint.py unstage --checkpoint fractal-tremolo-trigger-threshold-browser

fractal-tremolo-trigger-threshold-browser-publish:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint fractal-tremolo-trigger-threshold-browser
.PHONY: publish-fender-stereo-harmonic-tremolo-plan stage-fender-stereo-harmonic-tremolo publish-fender-stereo-harmonic-tremolo
publish-fender-stereo-harmonic-tremolo-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fender-stereo-harmonic-tremolo
stage-fender-stereo-harmonic-tremolo:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint fender-stereo-harmonic-tremolo
publish-fender-stereo-harmonic-tremolo:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint fender-stereo-harmonic-tremolo
.PHONY: publish-stadium-ratchet-plan stage-stadium-ratchet publish-stadium-ratchet
publish-stadium-ratchet-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint stadium-ratchet
stage-stadium-ratchet:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint stadium-ratchet
publish-stadium-ratchet:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint stadium-ratchet
PUBLISH_CHECKPOINTS += stadium-nonlinear-reverb
.PHONY: publish-stadium-nonlinear-reverb-plan stage-stadium-nonlinear-reverb publish-stadium-nonlinear-reverb
publish-stadium-nonlinear-reverb-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint stadium-nonlinear-reverb

stage-stadium-nonlinear-reverb:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint stadium-nonlinear-reverb

publish-stadium-nonlinear-reverb:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint stadium-nonlinear-reverb
PUBLISH_CHECKPOINTS += stadium-heliosphere-delay
.PHONY: publish-stadium-heliosphere-delay-plan stage-stadium-heliosphere-delay publish-stadium-heliosphere-delay
publish-stadium-heliosphere-delay-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint stadium-heliosphere-delay

stage-stadium-heliosphere-delay:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint stadium-heliosphere-delay

publish-stadium-heliosphere-delay:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint stadium-heliosphere-delay
PUBLISH_CHECKPOINTS += stadium-dynamic-bloom
.PHONY: publish-stadium-dynamic-bloom-plan stage-stadium-dynamic-bloom publish-stadium-dynamic-bloom
publish-stadium-dynamic-bloom-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint stadium-dynamic-bloom

stage-stadium-dynamic-bloom:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint stadium-dynamic-bloom

publish-stadium-dynamic-bloom:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint stadium-dynamic-bloom

PUBLISH_CHECKPOINTS += fractal-crystal-echoes
.PHONY: publish-fractal-crystal-echoes-plan stage-fractal-crystal-echoes publish-fractal-crystal-echoes
publish-fractal-crystal-echoes-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fractal-crystal-echoes

stage-fractal-crystal-echoes:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint fractal-crystal-echoes

publish-fractal-crystal-echoes:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint fractal-crystal-echoes

PUBLISH_CHECKPOINTS += crisscross-delay
.PHONY: publish-crisscross-delay-plan stage-crisscross-delay unstage-crisscross-delay publish-crisscross-delay inspect-crisscross-delay-staged-index
publish-crisscross-delay-plan:
	$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint crisscross-delay

stage-crisscross-delay:
	$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint crisscross-delay

unstage-crisscross-delay:
	$(PYTHON) scripts/publish_checkpoint.py unstage --checkpoint crisscross-delay

publish-crisscross-delay:
	$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint crisscross-delay

inspect-crisscross-delay-staged-index:
	$(PYTHON) scripts/inspect_checkpoint_line_operations.py --checkpoint crisscross-delay $(INSPECT_PATHS)

inspect-fractal-crystal-echoes-staged-index:
	$(PYTHON) scripts/inspect_checkpoint_line_operations.py --checkpoint fractal-crystal-echoes
PUBLISH_CHECKPOINTS += tesselator-delay
.PHONY: isolated-tesselator-delay-plan isolated-tesselator-delay-publish
isolated-tesselator-delay-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan tesselator-delay

isolated-tesselator-delay-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish tesselator-delay
PUBLISH_CHECKPOINTS += fractal-tzf-auto-depth-reset
.PHONY: isolated-fractal-tzf-auto-depth-reset-plan isolated-fractal-tzf-auto-depth-reset-publish
isolated-fractal-tzf-auto-depth-reset-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan fractal-tzf-auto-depth-reset
isolated-fractal-tzf-auto-depth-reset-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish fractal-tzf-auto-depth-reset
.PHONY: isolated-porta-box424-effect-plan isolated-porta-box424-effect-publish
isolated-porta-box424-effect-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan porta-box424-effect
isolated-porta-box424-effect-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish porta-box424-effect
.PHONY: isolated-feedbacker-effect-plan isolated-feedbacker-effect-publish
isolated-feedbacker-effect-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan feedbacker-effect
isolated-feedbacker-effect-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish feedbacker-effect
.PHONY: isolated-fractal-multitap-ring-mod-plan isolated-fractal-multitap-ring-mod-publish
isolated-fractal-multitap-ring-mod-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan fractal-multitap-ring-mod
isolated-fractal-multitap-ring-mod-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish fractal-multitap-ring-mod
.PHONY: isolated-poly-sustain-plan isolated-poly-sustain-publish test-poly-sustain-isolated-publisher
isolated-poly-sustain-plan:
	$(PYTHON) scripts/poly_sustain_isolated.py plan

isolated-poly-sustain-publish:
	$(PYTHON) scripts/poly_sustain_isolated.py publish

test-poly-sustain-isolated-publisher:
	$(PYTHON) scripts/test_poly_sustain_isolated.py
PUBLISH_CHECKPOINTS += fractal-custom-shifter
PUBLISH_CHECKPOINTS += effect-runtime-142-145
.PHONY: isolated-effect-runtime-142-145-plan isolated-effect-runtime-142-145-publish
isolated-effect-runtime-142-145-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan effect-runtime-142-145
isolated-effect-runtime-142-145-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish effect-runtime-142-145
.PHONY: test-sweep-delay-goose-selectors isolated-sweep-delay-goose-plan isolated-sweep-delay-goose-verify isolated-sweep-delay-goose-publish
PUBLISH_CHECKPOINTS += sweep-delay-goose
test-sweep-delay-goose-selectors:
	$(PYTHON) scripts/test_checkpoint_line_selectors.py SweepDelayGooseSelectorTests
isolated-sweep-delay-goose-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan sweep-delay-goose
isolated-sweep-delay-goose-verify: test-sweep-delay-goose-selectors isolated-sweep-delay-goose-plan
isolated-sweep-delay-goose-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish sweep-delay-goose
.PHONY: isolated-fractal-plex-detune-plan isolated-fractal-plex-detune-publish
isolated-fractal-plex-detune-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan fractal-plex-detune

isolated-fractal-plex-detune-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish fractal-plex-detune
.PHONY: isolated-fractal-plex-bypass-plan isolated-fractal-plex-bypass-publish
isolated-fractal-plex-bypass-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan fractal-plex-bypass

isolated-fractal-plex-bypass-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish fractal-plex-bypass
.PHONY: test-fractal-plex-bypass-selector
test-fractal-plex-bypass-selector:
	$(PYTHON) scripts/test_checkpoint_line_selectors.py FractalPlexBypassSelectorTests
.PHONY: test-fractal-plex-bypass-isolated
test-fractal-plex-bypass-isolated:
	$(PYTHON) scripts/test_publish_isolated_checkpoint.py IsolatedCheckpointTests.test_fractal_plex_bypass_plan_uses_narrow_paths_and_preserves_real_index
.PHONY: isolated-wasapi-period-plan isolated-wasapi-period-publish
isolated-wasapi-period-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan wasapi-period
isolated-wasapi-period-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish wasapi-period

.PHONY: isolated-cathode-effect-descriptor-plan isolated-cathode-effect-descriptor-publish
.PHONY: inspect-cathode-effect-descriptor-web-diff
inspect-cathode-effect-descriptor-web-diff:
	$(PYTHON) scripts/publish_checkpoint.py diff --checkpoint cathode-effect-descriptor --path web/app.js --match stopBrowserSmokePlaybackAndWait --match waitForCaptureReset --match resetChainAtInput --match capturedSamples --match updateTesselatorDelay --match firstCapture --match replayCapture
isolated-cathode-effect-descriptor-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan cathode-effect-descriptor
isolated-cathode-effect-descriptor-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish cathode-effect-descriptor

.PHONY: windows-wasapi-live-host-plan windows-wasapi-live-host-publish
windows-wasapi-live-host-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan windows-wasapi-live-host
windows-wasapi-live-host-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish windows-wasapi-live-host
PUBLISH_CHECKPOINTS += standard-delay-tempo-divisions
.PHONY: isolated-standard-delay-tempo-divisions-plan isolated-standard-delay-tempo-divisions-publish
isolated-standard-delay-tempo-divisions-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan standard-delay-tempo-divisions
isolated-standard-delay-tempo-divisions-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish standard-delay-tempo-divisions
PUBLISH_CHECKPOINTS += fractal-notes-chords-tracking-audit
.PHONY: isolated-fractal-notes-chords-tracking-audit-plan isolated-fractal-notes-chords-tracking-audit-publish
isolated-fractal-notes-chords-tracking-audit-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan fractal-notes-chords-tracking-audit
isolated-fractal-notes-chords-tracking-audit-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish fractal-notes-chords-tracking-audit
.PHONY: isolated-audio-driven-synth-filter-plan isolated-audio-driven-synth-filter-publish
isolated-audio-driven-synth-filter-plan:
	$(PYTHON) scripts/publish_isolated_checkpoint.py plan audio-driven-synth-filter

isolated-audio-driven-synth-filter-publish:
	$(PYTHON) scripts/publish_isolated_checkpoint.py publish audio-driven-synth-filter
