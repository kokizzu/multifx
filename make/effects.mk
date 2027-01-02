.PHONY: test-euclidean-delay web-test-euclidean-delay bench-euclidean-delay
.PHONY: test-stereo-correlation-meter
.PHONY: test-euclidean-delay web-test-euclidean-delay bench-euclidean-delay
.PHONY: test-tone-master-pro-3d-chorus
test-tone-master-pro-3d-chorus:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_tone_master_pro_3d_chorus_tests --test-filter '^tabletfx_tone_master_pro_3d_chorus_tests$$' --verbose

.PHONY: test-auto-pan
test-auto-pan:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_auto_pan_tests --test-filter '^tabletfx_auto_pan_tests$$' --verbose

.PHONY: test-chromatic-pitch-delay
test-chromatic-pitch-delay:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_chromatic_pitch_delay_tests --test-filter '^tabletfx_chromatic_pitch_delay_tests$$' --verbose

.PHONY: test-stadium-seven-band-peq
test-stadium-seven-band-peq:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_stadium_seven_band_peq_tests --test-filter '^tabletfx_stadium_seven_band_peq_tests$$' --verbose

.PHONY: test-eq5-graphic
test-eq5-graphic:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_eq5_graphic_tests --test-filter '^tabletfx_eq5_graphic_tests$$' --verbose

.PHONY: test-double-take
test-double-take:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_double_take_tests --test-filter '^tabletfx_double_take_tests$$' --verbose

.PHONY: test-octave-divider
test-octave-divider:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_octave_divider_tests --test-filter '^tabletfx_octave_divider_tests$$' --verbose

.PHONY: test-pitch-arpeggiator
test-pitch-arpeggiator:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_pitch_arpeggiator_tests --test-filter '^tabletfx_pitch_arpeggiator_tests$$' --verbose

.PHONY: test-filtered-delay
test-filtered-delay:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_filtered_delay_tests --test-filter '^tabletfx_filtered_delay_tests$$' --verbose

.PHONY: test-grain-delay
test-grain-delay:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_grain_delay_tests --test-filter '^tabletfx_grain_delay_tests$$' --verbose

.PHONY: test-pitch-feedback-delay
test-pitch-feedback-delay:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_pitch_feedback_delay_tests --test-filter '^tabletfx_pitch_feedback_delay_tests$$' --verbose

.PHONY: test-resonant-delay
test-resonant-delay:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_resonant_delay_tests --test-filter '^tabletfx_resonant_delay_tests$$' --verbose

.PHONY: test-feedback-generator
test-feedback-generator:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_feedback_generator_tests --test-filter '^tabletfx_feedback_generator_tests$$' --verbose

.PHONY: test-shimmer-reverb
test-shimmer-reverb:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_shimmer_reverb_tests --test-filter '^tabletfx_shimmer_reverb_tests$$' --verbose

.PHONY: test-sweep-delay
test-sweep-delay:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_sweep_delay_tests --test-filter '^tabletfx_sweep_delay_tests$$' --verbose
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_sweep_delay_goose_parity_tests --test-filter '^tabletfx_sweep_delay_goose_parity_tests$$' --verbose

.PHONY: web-test-studio-pan-delay
web-test-studio-pan-delay: web-build
	$(PYTHON) scripts/web.py test-studio-pan-delay
.PHONY: web-test-delay-tap-tempo
web-test-delay-tap-tempo: test-fractal-global-mix-delay web-build
	$(PYTHON) scripts/web.py test-delay-tap-tempo
.PHONY: web-test-project-tap-tempo
web-test-project-tap-tempo: test-fractal-global-mix-delay web-build
	$(PYTHON) scripts/web.py test-project-tap-tempo
test-euclidean-delay:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_euclidean_delay_tests

test-stereo-correlation-meter:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_level_meter_tests --test-filter '^tabletfx_level_meter_tests$$' --verbose

web-test-euclidean-delay: test-euclidean-delay web-build
	$(PYTHON) scripts/web.py test-euclidean-delay

bench-euclidean-delay:
	$(PYTHON) scripts/run_cmake.py bench-euclidean-delay

.PHONY: bench-delay-tap-tempo
bench-delay-tap-tempo:
	$(PYTHON) scripts/run_cmake.py bench-delay-tap-tempo

.PHONY: bench-essex-vibe
bench-essex-vibe:
	$(PYTHON) scripts/run_cmake.py bench-essex-vibe

.PHONY: test-synth-texture-reverb web-test-synth-texture-reverb bench-synth-texture-reverb

test-synth-texture-reverb:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_synth_texture_reverb_tests

web-test-synth-texture-reverb: test-synth-texture-reverb web-build
	$(PYTHON) scripts/web.py test-synth-texture-reverb

bench-synth-texture-reverb:
	$(PYTHON) scripts/run_cmake.py bench-synth-texture-reverb

.PHONY: test-spectral-reverb web-test-spectral-reverb web-smoke-spectral-reverb bench-spectral-reverb
test-spectral-reverb:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_spectral_reverb_tests --test-filter '^tabletfx_spectral_reverb_tests$$'

web-test-spectral-reverb: test-spectral-reverb web-build
	$(PYTHON) scripts/web.py test-spectral-reverb

web-smoke-spectral-reverb:
	$(PYTHON) scripts/web.py test-spectral-reverb

bench-spectral-reverb:
	$(PYTHON) scripts/run_cmake.py bench-spectral-reverb

.PHONY: test-plate-reverb web-test-plate-reverb web-smoke-plate-reverb bench-plate-reverb
test-plate-reverb:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_plate_reverb_tests --test-filter '^tabletfx_plate_reverb_tests$$' --verbose

web-test-plate-reverb: test-plate-reverb web-build
	$(PYTHON) scripts/web.py test-plate-reverb

web-smoke-plate-reverb:
	$(PYTHON) scripts/web.py test-plate-reverb

bench-plate-reverb:
	$(PYTHON) scripts/run_cmake.py bench-plate-reverb

.PHONY: test-dattorro-reverb web-test-dattorro-reverb web-smoke-dattorro-reverb bench-dattorro-reverb
test-dattorro-reverb:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_dattorro_reverb_tests --test-filter '^tabletfx_dattorro_reverb_tests$$' --verbose

web-test-dattorro-reverb: test-dattorro-reverb web-build
	$(PYTHON) scripts/web.py test-dattorro-reverb

web-smoke-dattorro-reverb:
	$(PYTHON) scripts/web.py test-dattorro-reverb

bench-dattorro-reverb:
	$(PYTHON) scripts/run_cmake.py bench-dattorro-reverb

.PHONY: test-chamber-reverb web-test-chamber-reverb bench-chamber-reverb
test-chamber-reverb:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_chamber_reverb_tests --test-filter '^tabletfx_chamber_reverb_tests$$'

web-test-chamber-reverb: test-chamber-reverb web-build
	$(PYTHON) scripts/web.py test-chamber-reverb

bench-chamber-reverb:
	$(PYTHON) scripts/run_cmake.py bench-chamber-reverb

.PHONY: test-cloud-reverb
test-cloud-reverb:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_cloud_reverb_tests --test-filter '^tabletfx_cloud_reverb_tests$$'

.PHONY: test-celestial-reverb web-test-celestial-reverb bench-celestial-reverb
test-celestial-reverb:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_celestial_reverb_tests --test-filter '^tabletfx_celestial_reverb_tests$$'

web-test-celestial-reverb: test-celestial-reverb web-build
	$(PYTHON) scripts/web.py test-celestial-reverb

bench-celestial-reverb:
	$(PYTHON) scripts/run_cmake.py bench-celestial-reverb

.PHONY: test-prime-drum-machine web-test-prime-drum-machine bench-prime-drum-machine
test-prime-drum-machine:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_prime_drum_machine_tests

.PHONY: test-windows-prime-drum-machine
test-windows-prime-drum-machine:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_live_effect_processor_tests$$' --verbose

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

.PHONY: test-rotary-speaker
test-rotary-speaker:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_rotary_speaker_tests --test-filter '^tabletfx_rotary_speaker_tests$$' --verbose
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_offline --test-filter '^tabletfx_offline_cli_test$$' --verbose

.PHONY: test-wasapi-rotary-speaker
test-wasapi-rotary-speaker:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_rotary_speaker_tests --test-filter '^tabletfx_wasapi_rotary_speaker_tests$$' --verbose

.PHONY: web-test-rotary-tone bench-rotary-tone
web-test-rotary-tone: test-rotary-speaker web-build
	$(PYTHON) scripts/web.py test-rotary-tone

bench-rotary-tone:
	$(PYTHON) scripts/run_cmake.py bench-rotary-tone

.PHONY: test-tone-master-tube-bias-tremolo bench-tone-master-tube-bias-tremolo
test-tone-master-tube-bias-tremolo:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_tone_master_tube_bias_tremolo_tests --test-filter '^tabletfx_tone_master_tube_bias_tremolo_tests$$' --verbose

bench-tone-master-tube-bias-tremolo:
	$(PYTHON) scripts/run_cmake.py bench-tone-master-tube-bias-tremolo

.PHONY: web-test-tone-master-tube-bias-tremolo
web-test-tone-master-tube-bias-tremolo: test-tone-master-tube-bias-tremolo web-build
	$(PYTHON) scripts/web.py test-tone-master-tube-bias-tremolo

.PHONY: bench-fractal-tremolo-ducking
bench-fractal-tremolo-ducking:
	$(PYTHON) scripts/run_cmake.py bench-fractal-tremolo-ducking
.PHONY: bench-prime-global-eq
bench-prime-global-eq:
	python3 scripts/run_cmake.py bench-prime-global-eq

.PHONY: bench-prime-rig-width
bench-prime-rig-width:
	$(PYTHON) scripts/run_cmake.py bench-prime-rig-width

.PHONY: test-prime-rig-width
test-prime-rig-width:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_prime_rig_width_tests --test-filter '^tabletfx_prime_rig_width_tests$$' --verbose

.PHONY: test-windows-prime-rig-width
test-windows-prime-rig-width:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_live_effect_processor_tests$$' --verbose

.PHONY: web-test-prime-global-eq
web-test-prime-global-eq: web-build
	$(PYTHON) scripts/web.py test-prime-global-eq

.PHONY: web-test-prime-rig-width
web-test-prime-rig-width: test-prime-rig-width web-build
	$(PYTHON) scripts/web.py test-prime-rig-width

.PHONY: test-block-mix web-test-prime-block-mix
test-block-mix:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_tests --test-filter '^tabletfx_tests$$' --verbose

.PHONY: test-realtime-graph-switcher
test-realtime-graph-switcher:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_tests --test-filter '^tabletfx_tests$$' --verbose

.PHONY: test-preset-document
test-preset-document:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_preset_document_tests --test-filter '^tabletfx_preset_document_tests$$' --verbose

# Portable, privacy-filtered preset share codec and offline file safety.
.PHONY: test-preset-share
test-preset-share:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_preset_share_tests --test-filter '^tabletfx_preset_share_tests$$' --verbose

# Local audio-input profile storage; no audio callback or endpoint dependency.
.PHONY: test-input-calibration-profile
test-input-calibration-profile:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_input_calibration_profile_tests --test-filter '^tabletfx_input_calibration_profile_tests$$' --verbose

# Separate per-user global gain/gate settings; independent of calibration and MIDI data.
.PHONY: test-global-audio-settings
test-global-audio-settings:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_global_audio_settings_tests --test-filter '^tabletfx_global_audio_settings_tests$$' --verbose

.PHONY: test-input-calibration-measurement
test-input-calibration-measurement:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_input_calibration_measurement_tests --test-filter '^tabletfx_input_calibration_measurement_tests$$' --verbose

.PHONY: test-preset-graph-runtime
test-preset-graph-runtime:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_preset_graph_runtime_tests --test-filter '^tabletfx_preset_graph_runtime_tests$$' --verbose

.PHONY: test-wasapi-preset-graph-processor
test-wasapi-preset-graph-processor:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_preset_graph_processor_tests --test-filter '^tabletfx_wasapi_preset_graph_processor_tests$$' --verbose

# Portable PCM decode/Float32 callback/PCM encode regression for the WASAPI boundary.
.PHONY: test-wasapi-pcm-boundary
test-wasapi-pcm-boundary:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_pcm_boundary_tests --test-filter '^tabletfx_wasapi_pcm_boundary_tests$$' --verbose

.PHONY: test-windows-preset-host test-windows-preset-fir-persistence
test-windows-preset-host: windows-cross-build
	$(PYTHON) scripts/test_windows_preset_host.py

# Focused Wine test for native ThreeBandDrive v2 coefficient and scene persistence.
test-windows-preset-fir-persistence: windows-cross-build
	$(PYTHON) scripts/test_windows_preset_host.py --fir-persistence-only

.PHONY: bench-preset-graph-runtime
bench-preset-graph-runtime:
	$(PYTHON) scripts/run_cmake.py bench-preset-graph-runtime

.PHONY: bench-output-dsp
bench-output-dsp:
	$(PYTHON) scripts/run_cmake.py bench-output-dsp

web-test-prime-block-mix: test-block-mix web-build
	$(PYTHON) scripts/web.py test-prime-block-mix

# Reuse the current WASM build for browser-only revisions to this smoke test.
.PHONY: web-test-prime-block-mix-cached
web-test-prime-block-mix-cached:
	$(PYTHON) scripts/web.py test-prime-block-mix

.PHONY: web-test-effect-switch-continuity
web-test-effect-switch-continuity: web-build
	$(PYTHON) scripts/web.py test-effect-switch-continuity

.PHONY: web-test-global-input-stage
web-test-global-input-stage: web-build
	$(PYTHON) scripts/web.py test-global-input-stage

.PHONY: web-test-global-input-stage-cached
web-test-global-input-stage-cached:
	$(PYTHON) scripts/web.py test-global-input-stage

.PHONY: web-test-pre-pedal-pitch-engine
web-test-pre-pedal-pitch-engine: test-pre-pedal-pitch-engine web-test-effect-switch-continuity

.PHONY: web-test-effect-switch-continuity-cached
web-test-effect-switch-continuity-cached:
	$(PYTHON) scripts/web.py test-effect-switch-continuity

# Focused local-guitar regression for the combined MBC-enable scene restore.
.PHONY: web-test-mbc-peak-maximize-scene web-test-mbc-peak-maximize-scene-cached
web-test-mbc-peak-maximize-scene: web-build
	$(PYTHON) scripts/web.py test-mbc-peak-maximize-scene

web-test-mbc-peak-maximize-scene-cached:
	$(PYTHON) scripts/web.py test-mbc-peak-maximize-scene

# All eight Clean Boost comparison values are covered inside the existing
# scene/preset browser continuity test on local prerecorded guitar audio.
.PHONY: web-test-tonegrid-clean-boost-bank
web-test-tonegrid-clean-boost-bank: web-test-effect-switch-continuity-cached

.PHONY: test-xr1-global-output-eq web-test-xr1-global-output-eq bench-xr1-global-output-eq
test-xr1-global-output-eq:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_xr1_global_eq_tests --test-filter '^tabletfx_xr1_global_eq_tests$$' --verbose

web-test-xr1-global-output-eq: test-xr1-global-output-eq web-build
	$(PYTHON) scripts/web.py test-xr1-global-output-eq

.PHONY: web-test-xr1-global-output-eq-cached
web-test-xr1-global-output-eq-cached:
	$(PYTHON) scripts/web.py test-xr1-global-output-eq

bench-xr1-global-output-eq:
	$(PYTHON) scripts/run_cmake.py bench-xr1-global-output-eq

.PHONY: test-clean-boost test-guitar-graphic-eq web-test-guitar-graphic-eq web-smoke-guitar-graphic-eq bench-guitar-graphic-eq
test-clean-boost:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_clean_boost_tests --test-filter '^tabletfx_clean_boost_tests$$' --verbose

test-guitar-graphic-eq:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_guitar_graphic_eq_tests --test-filter '^tabletfx_guitar_graphic_eq_tests$$' --verbose

.PHONY: test-bass-graphic-eq
test-bass-graphic-eq:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_bass_graphic_eq_tests --test-filter '^tabletfx_bass_graphic_eq_tests$$' --verbose

web-test-guitar-graphic-eq: test-guitar-graphic-eq web-build
	$(PYTHON) scripts/web.py test-guitar-graphic-eq

web-smoke-guitar-graphic-eq:
	$(PYTHON) scripts/web.py test-guitar-graphic-eq

bench-guitar-graphic-eq:
	$(PYTHON) scripts/run_cmake.py bench-guitar-graphic-eq

.PHONY: test-shelf-tilt-eq test-windows-shelf-tilt-eq web-test-shelf-tilt-eq bench-shelf-tilt-eq
.PHONY: test-windows-adt-spread web-test-adt-spread
.PHONY: test-windows-three-band-drive
test-shelf-tilt-eq:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_shelf_tilt_eq_tests --test-filter '^tabletfx_shelf_tilt_eq_tests$$' --verbose
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_offline --test-filter '^tabletfx_offline_cli_test$$' --verbose

test-windows-shelf-tilt-eq:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_shelf_tilt_eq_tests --test-filter '^tabletfx_wasapi_shelf_tilt_eq_tests$$' --verbose

web-test-shelf-tilt-eq: test-shelf-tilt-eq web-build
	$(PYTHON) scripts/web.py test-tone-tilt

.PHONY: web-test-shelf-tilt-eq-cached
web-test-shelf-tilt-eq-cached:
	$(PYTHON) scripts/web.py test-tone-tilt

bench-shelf-tilt-eq:
	$(PYTHON) scripts/run_cmake.py bench-shelf-tilt-eq

.PHONY: test-enhancer bench-adt-spread
test-enhancer:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_enhancer_tests --test-filter '^tabletfx_enhancer_tests$$' --verbose
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_offline --test-filter '^tabletfx_offline_cli_test$$' --verbose

test-windows-adt-spread:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_adt_spread_tests --test-filter '^tabletfx_wasapi_adt_spread_tests$$' --verbose

test-windows-three-band-drive:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_three_band_drive_tests --test-filter '^tabletfx_wasapi_three_band_drive_tests$$' --verbose

web-test-adt-spread: test-enhancer web-build
	$(PYTHON) scripts/web.py test-enhancer-adt

.PHONY: web-test-adt-spread-switch
web-test-adt-spread-switch: test-enhancer web-build
	$(PYTHON) scripts/web.py test-enhancer-adt-switch

bench-adt-spread:
	$(PYTHON) scripts/run_cmake.py bench-adt-spread

.PHONY: test-three-band-eq
test-three-band-eq:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_three_band_eq_tests --test-filter '^tabletfx_three_band_eq_tests$$' --verbose

.PHONY: test-five-band-eq web-test-five-band-eq
test-five-band-eq:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_five_band_eq_tests --test-filter '^tabletfx_five_band_eq_tests$$' --verbose
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_live_effect_processor_tests$$' --verbose

web-test-five-band-eq: test-five-band-eq web-build
	$(PYTHON) scripts/web.py test-five-band-eq

.PHONY: test-fast-hard-gate web-test-fast-hard-gate bench-fast-hard-gate
test-fast-hard-gate:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_fast_hard_gate_tests --test-filter '^tabletfx_fast_hard_gate_tests$$'

.PHONY: test-noise-gate
test-noise-gate:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_noise_gate_tests --test-filter '^tabletfx_noise_gate_tests$$'

.PHONY: test-de-esser bench-de-esser
test-de-esser:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_de_esser_tests --test-filter '^tabletfx_de_esser_tests$$' --verbose

bench-de-esser:
	$(PYTHON) scripts/run_cmake.py bench-de-esser

.PHONY: test-auto-swell web-test-auto-swell-sidechain bench-auto-swell-sidechain
test-auto-swell:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_auto_swell_tests --test-filter '^tabletfx_auto_swell_tests$$' --verbose

web-test-auto-swell-sidechain: test-auto-swell web-build
	$(PYTHON) scripts/web.py test-stadium-dynamics-sidechain

bench-auto-swell-sidechain:
	$(PYTHON) scripts/run_cmake.py bench-auto-swell-sidechain

.PHONY: test-stadium-tap-phaser web-test-stadium-tap-phaser
test-stadium-tap-phaser:
	$(PYTHON) scripts/run_cmake.py test --test-filter '^tabletfx_phaser_tests$$'

web-test-stadium-tap-phaser: test-stadium-tap-phaser web-build
	$(PYTHON) scripts/web.py test-stadium-tap-phaser

.PHONY: test-dimension-chorus
test-dimension-chorus:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_dimension_chorus_tests --test-filter '^tabletfx_dimension_chorus_tests$$' --verbose

.PHONY: test-triple-double-chorus
test-triple-double-chorus:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_triple_double_chorus_tests --test-filter '^tabletfx_triple_double_chorus_tests$$' --verbose

.PHONY: test-four-band-resonator
test-four-band-resonator:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_four_band_resonator_tests --test-filter '^tabletfx_four_band_resonator_tests$$' --verbose

.PHONY: test-stadium-tap-chorus web-test-stadium-tap-chorus
test-stadium-tap-chorus:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_chorus_tests --test-filter '^tabletfx_chorus_tests$$'

web-test-stadium-tap-chorus: test-stadium-tap-chorus web-build
	$(PYTHON) scripts/web.py test-stadium-tap-chorus

.PHONY: test-windows-stadium-tap-chorus
test-windows-stadium-tap-chorus:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_stadium_tap_chorus_tests --test-filter '^tabletfx_wasapi_stadium_tap_chorus_tests$$' --verbose

.PHONY: test-windows-stadium-tap-modulation-reset
test-windows-stadium-tap-modulation-reset:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_tap_modulation_reset_tests --test-filter '^tabletfx_wasapi_tap_modulation_reset_tests$$' --verbose

.PHONY: test-windows-fractal-chorus-width
test-windows-fractal-chorus-width:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_chorus_width_tests --test-filter '^tabletfx_wasapi_chorus_width_tests$$' --verbose

.PHONY: web-test-noise-gate-sidechain
web-test-noise-gate-sidechain: test-noise-gate web-build
	$(PYTHON) scripts/web.py test-noise-gate-sidechain

web-test-fast-hard-gate: test-fast-hard-gate web-build
	$(PYTHON) scripts/web.py test-fast-hard-gate

.PHONY: web-test-fast-hard-gate-cached
web-test-fast-hard-gate-cached:
	$(PYTHON) scripts/web.py test-fast-hard-gate

bench-fast-hard-gate:
	$(PYTHON) scripts/run_cmake.py bench-fast-hard-gate

.PHONY: test-gate-expander web-test-gate-expander bench-gate-expander
test-gate-expander:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_gate_expander_tests

web-test-gate-expander: test-gate-expander web-build
	$(PYTHON) scripts/web.py test-gate-expander

bench-gate-expander:
	$(PYTHON) scripts/run_cmake.py bench-gate-expander

.PHONY: test-adaptive-noise-reducer web-test-adaptive-noise-reducer bench-adaptive-noise-reducer
test-adaptive-noise-reducer:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_adaptive_noise_reducer_tests

web-test-adaptive-noise-reducer: test-adaptive-noise-reducer web-build
	$(PYTHON) scripts/web.py test-adaptive-noise-reducer

bench-adaptive-noise-reducer:
	$(PYTHON) scripts/run_cmake.py bench-adaptive-noise-reducer

.PHONY: test-plex-verb web-test-fractal-plex-verb bench-plex-verb
test-plex-verb:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_plex_verb_tests

web-test-fractal-plex-verb: test-plex-verb web-build
	$(PYTHON) scripts/web.py test-fractal-plex-verb





bench-plex-verb:
	$(PYTHON) scripts/run_cmake.py bench-plex-verb

.PHONY: test-filter-pair
test-filter-pair:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_filter_tests --test-filter '^tabletfx_filter_tests$$' --verbose

.PHONY: test-fractal-ladder-filter web-test-fractal-ladder-filter bench-fractal-ladder-filter
test-fractal-ladder-filter:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_ladder_filter_tests

web-test-fractal-ladder-filter: test-fractal-ladder-filter web-build
	$(PYTHON) scripts/web.py test-fractal-ladder-filter

bench-fractal-ladder-filter:
	$(PYTHON) scripts/run_cmake.py bench-fractal-ladder-filter

.PHONY: test-envelope-wah
test-envelope-wah:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_envelope_wah_tests --test-filter '^tabletfx_envelope_wah_tests$$' --verbose

.PHONY: bench-envelope-wah
bench-envelope-wah:
	$(PYTHON) scripts/run_cmake.py bench-envelope-wah

.PHONY: bench-fractal-feedforward-comb
bench-fractal-feedforward-comb:
	$(PYTHON) scripts/run_cmake.py bench-fractal-feedforward-comb

.PHONY: web-test-fender-tremolo-controls
web-test-fender-tremolo-controls: web-build
	$(PYTHON) scripts/web.py test-fender-tremolo-controls

.PHONY: web-test-pitch-sequence-glide
web-test-pitch-sequence-glide: web-build
	$(PYTHON) scripts/web.py test-pitch-sequence-glide

.PHONY: inspect-pitch-sequencer-glide-context
inspect-pitch-sequencer-glide-context:
	$(PYTHON) scripts/inspect_effect_context.py 'web/app.js::get("selftest") === "pitch-sequence-glide"' 'web/app.js::get("selftest") === "fender-tremolo-controls"' 'web/app.js::testResult.dataset.status' 'scripts/web.py::if result.get("status") != "passed"'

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

.PHONY: inspect-crystal-wasm-adapter
inspect-crystal-wasm-adapter:
	$(PYTHON) scripts/inspect_effect_context.py include/tabletfx/effects/crystal_echoes.hpp::CrystalEchoesParameters include/tabletfx/effects/crystal_echoes.hpp::set_parameters apps/crystal_echoes_bench.cpp::feedback_mode src/web/wasm_chain.cpp::configure_crystal_echoes web/app.js::crystalEchoes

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

.PHONY: test-bass-attack-softener bench-bass-attack-softener
test-bass-attack-softener:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_bass_attack_softener_tests --test-filter '^tabletfx_bass_attack_softener_tests$$' --verbose
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_offline --test-filter '^tabletfx_offline_cli_test$$' --verbose

bench-bass-attack-softener:
	$(PYTHON) scripts/run_cmake.py bench-bass-attack-softener

.PHONY: test-pick-burst bench-pick-burst
test-pick-burst:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_pick_burst_tests --test-filter '^tabletfx_pick_burst_tests$$' --verbose
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_offline --test-filter '^tabletfx_offline_cli_test$$' --verbose

bench-pick-burst:
	$(PYTHON) scripts/run_cmake.py bench-pick-burst

.PHONY: web-test-pick-burst web-smoke-pick-burst
web-test-pick-burst: test-pick-burst web-build
	$(PYTHON) scripts/web.py test-pick-burst

web-smoke-pick-burst:
	$(PYTHON) scripts/web.py test-pick-burst

.PHONY: test-porta-preamp
test-porta-preamp:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_porta_preamp_tests --test-filter '^tabletfx_porta_preamp_tests$$'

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

.PHONY: web-test-bass-attack-softener web-smoke-bass-attack-softener
web-test-bass-attack-softener: test-bass-attack-softener web-build
	$(PYTHON) scripts/web.py test-bass-attack-softener

web-smoke-bass-attack-softener:
	$(PYTHON) scripts/web.py test-bass-attack-softener

.PHONY: web-test-poly-sustain web-smoke-poly-sustain bench-poly-sustain

web-test-poly-sustain: test-poly-sustain web-build
	$(PYTHON) scripts/web.py test-poly-sustain

web-smoke-poly-sustain:
	$(PYTHON) scripts/web.py test-poly-sustain

bench-poly-sustain:
	$(PYTHON) scripts/run_cmake.py bench-poly-sustain



.PHONY: test-multiband-compressor web-test-multiband-compressor web-test-multiband-compressor-cached bench-multiband-compressor test-multiband-publish-selector test-bass-rack-snapshot-ring
# Native three-band bass drive DSP verification and callback benchmark.
.PHONY: test-three-band-drive bench-three-band-drive
test-three-band-drive:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_three_band_drive_tests --test-filter '^tabletfx_three_band_drive_tests$$' --verbose

bench-three-band-drive:
	$(PYTHON) scripts/run_cmake.py build --build-target tabletfx_three_band_drive_bench_run

test-multiband-compressor:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_multiband_compressor_tests --test-filter tabletfx_multiband_compressor_tests --verbose
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter tabletfx_wasapi_multiband_compressor_sidechain_tests --verbose
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_offline --test-filter '^tabletfx_offline_cli_test$$' --verbose

# Race-free browser/WASM Bass Rack snapshot transport tests.
test-bass-rack-snapshot-ring:
	$(NODE) --check web/bass_rack_snapshot_ring.mjs
	$(NODE) --test web/bass_rack_snapshot_ring_test.mjs

web-test-multiband-compressor: test-multiband-compressor web-build
	$(PYTHON) scripts/web.py test-multiband-compressor

# Reuse the last successful WASM build for fast browser-test iterations.
web-test-multiband-compressor-cached:
	$(PYTHON) scripts/web.py test-multiband-compressor

bench-multiband-compressor:
	$(PYTHON) scripts/run_cmake.py bench-multiband-compressor

test-multiband-publish-selector:
	$(PYTHON) scripts/test_multiband_checkpoint_selector.py

.PHONY: test-optical-compressor web-test-optical-compressor-sidechain
test-optical-compressor:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_optical_compressor_tests --test-filter '^tabletfx_optical_compressor_tests$$' --verbose

.PHONY: test-tonegrid-studio-compressor bench-tonegrid-studio-compressor
test-tonegrid-studio-compressor:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_compressor_tests --test-filter '^tabletfx_compressor_tests$$' --verbose

bench-tonegrid-studio-compressor:
	$(PYTHON) scripts/run_cmake.py bench-tonegrid-studio-compressor

web-test-optical-compressor-sidechain: test-optical-compressor web-build
	$(PYTHON) scripts/web.py test-optical-compressor-sidechain

.PHONY: test-fet-compressor web-test-fet-compressor-sidechain
test-fet-compressor:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_fet_compressor_tests --test-filter '^tabletfx_fet_compressor_tests$$' --verbose

web-test-fet-compressor-sidechain: test-fet-compressor web-build
	$(PYTHON) scripts/web.py test-fet-compressor-sidechain

.PHONY: test-pedal-compressor web-test-pedal-compressor-sidechain test-compressor-gain-reduction web-test-compressor-gain-reduction web-smoke-compressor-gain-reduction bench-compressor-gain-reduction
test-pedal-compressor:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_pedal_compressor_tests --test-filter '^tabletfx_pedal_compressor_tests$$' --verbose

web-test-pedal-compressor-sidechain: test-pedal-compressor web-build
	$(PYTHON) scripts/web.py test-pedal-compressor-sidechain

test-compressor-gain-reduction:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_compressor_gain_reduction_tests --test-filter '^tabletfx_compressor_gain_reduction_tests$$' --verbose

web-test-compressor-gain-reduction: test-compressor-gain-reduction web-build
	$(PYTHON) scripts/web.py test-compressor-gain-reduction

web-smoke-compressor-gain-reduction:
	$(PYTHON) scripts/web.py test-compressor-gain-reduction

bench-compressor-gain-reduction:
	$(PYTHON) scripts/run_cmake.py bench-compressor-gain-reduction

.PHONY: test-dynamic-bloom web-test-dynamic-bloom web-smoke-dynamic-bloom bench-dynamic-bloom
test-dynamic-bloom:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_dynamic_bloom_tests

web-test-dynamic-bloom: test-dynamic-bloom web-build
	$(PYTHON) scripts/web.py test-dynamic-bloom

web-smoke-dynamic-bloom:
	$(PYTHON) scripts/web.py test-dynamic-bloom

bench-dynamic-bloom:
	$(PYTHON) scripts/run_cmake.py bench-dynamic-bloom



.PHONY: inspect-heliosphere-integration-context
inspect-heliosphere-integration-context:
	$(PYTHON) scripts/inspect_heliosphere_integration_context.py


.PHONY: test-xr1-cabinet-ir test-xr1-cabinet-ir-filters web-test-xr1-cabinet-ir-filters test-cabinet-ir-library-browser web-smoke-cabinet-ir-library web-test-cabinet-ir-library test-cabinet-ir-library-native test-cabinet-ir-library-bench windows-build-cabinet-ir-library-bench test-windows-cabinet-ir-library-bench bench-cabinet-ir-library bench-xr1-cabinet-ir-filters
test-xr1-cabinet-ir:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_cabinet_ir_tests

# Preset-backed native Cabinet IR asset validation and callback-safe handoff.
.PHONY: test-preset-graph-cabinet-ir
test-preset-graph-cabinet-ir:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_preset_graph_cabinet_ir_tests --test-filter '^tabletfx_preset_graph_cabinet_ir_tests$$' --verbose

test-xr1-cabinet-ir-filters: web-build
	$(PYTHON) scripts/web.py test-xr1-cabinet-ir-filters

web-test-xr1-cabinet-ir-filters: test-xr1-cabinet-ir test-xr1-cabinet-ir-filters

test-cabinet-ir-library-browser:
	$(PYTHON) scripts/web.py test-cabinet-ir-library

web-smoke-cabinet-ir-library: test-cabinet-ir-library-browser
	$(PYTHON) scripts/web.py test-xr1-cabinet-ir-filters

web-test-cabinet-ir-library: web-build test-cabinet-ir-library-browser
	$(PYTHON) scripts/web.py test-xr1-cabinet-ir-filters

# Native user/factory Cabinet IR index scan and provenance validation.
test-cabinet-ir-library-native:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_cabinet_ir_library_tests --test-filter '^tabletfx_cabinet_ir_library_tests$$' --verbose

# Bounded generated-WAV scan, index, and content-addressed package benchmark.
test-cabinet-ir-library-bench:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_cabinet_ir_library_bench --test-filter '^tabletfx_cabinet_ir_library_bench_smoke$$' --verbose

windows-build-cabinet-ir-library-bench:
	$(PYTHON) scripts/run_cmake.py windows-test-build-target --build-target tabletfx_cabinet_ir_library_bench

test-windows-cabinet-ir-library-bench: windows-build-cabinet-ir-library-bench
	$(PYTHON) scripts/run_cmake.py test-windows-cabinet-ir-library-bench

bench-cabinet-ir-library:
	$(PYTHON) scripts/run_cmake.py bench-cabinet-ir-library

# Transactional preset attachment and prepared-graph playback of a library IR.
.PHONY: test-cabinet-ir-preset-attachment
test-cabinet-ir-preset-attachment:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_cabinet_ir_preset_attachment_tests --test-filter '^tabletfx_cabinet_ir_preset_attachment_tests$$' --verbose

bench-xr1-cabinet-ir-filters:
	$(PYTHON) scripts/run_cmake.py bench-xr1-cabinet-ir-filters

.PHONY: test-dual-distortion
test-dual-distortion:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_pugilist_tests --test-filter '^tabletfx_pugilist_tests$$'

.PHONY: test-muff-fuzz web-test-muff-fuzz
test-muff-fuzz:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_muff_fuzz_tests

web-test-muff-fuzz: test-muff-fuzz web-build
	$(PYTHON) scripts/web.py test-muff-fuzz

.PHONY: test-glooper web-test-glooper bench-glooper
test-glooper:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_glooper_tests --test-filter '^tabletfx_glooper_tests$$'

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

.PHONY: test-spring-reverb web-test-spring-reverb web-smoke-spring-reverb bench-spring-reverb-wet-tone
test-spring-reverb:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_spring_reverb_tests --test-filter tabletfx_spring_reverb_tests --verbose

web-test-spring-reverb: test-spring-reverb web-build
	$(PYTHON) scripts/web.py test-spring-reverb

web-smoke-spring-reverb:
	$(PYTHON) scripts/web.py test-spring-reverb

bench-spring-reverb-wet-tone:
	$(PYTHON) scripts/run_cmake.py bench-spring-reverb-wet-tone

.PHONY: test-room-reverb test-room-reverb-cli web-test-room-reverb-tail-modes web-test-room-reverb-size web-smoke-room-reverb-tail-modes web-test-room-reverb-freeze web-smoke-room-reverb-freeze bench-room-reverb-freeze bench-room-reverb-size test-windows-room-reverb-size plan-fender-room-size-docs apply-fender-room-size-docs test-hall-reverb web-test-hall-reverb-ducking web-test-hall-reverb-diffuse web-test-hall-reverb-size web-test-hall-reverb-eq web-test-hall-reverb-dispersion web-test-hall-reverb-mod-depth test-windows-hall-reverb-dispersion test-windows-hall-reverb-mod-depth bench-hall-reverb-diffuse bench-hall-reverb-size bench-hall-reverb-eq bench-hall-reverb-dispersion bench-hall-reverb-mod-depth update-fender-hall-eq-docs
test-room-reverb:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_room_reverb_tests --test-filter tabletfx_room_reverb_tests --verbose

plan-fender-room-size-docs:
	$(PYTHON) scripts/record_fender_room_size_checkpoint.py docs-plan

apply-fender-room-size-docs:
	$(PYTHON) scripts/record_fender_room_size_checkpoint.py docs-apply

test-room-reverb-cli:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_offline --test-filter tabletfx_offline_cli_test --verbose

web-test-room-reverb-tail-modes: test-room-reverb web-build
	$(PYTHON) scripts/web.py test-room-reverb-tail-modes

web-test-room-reverb-size: test-room-reverb web-build
	$(PYTHON) scripts/web.py test-room-reverb-tail-modes

web-smoke-room-reverb-tail-modes:
	$(PYTHON) scripts/web.py test-room-reverb-tail-modes

web-test-room-reverb-freeze: web-test-room-reverb-tail-modes

web-smoke-room-reverb-freeze: web-smoke-room-reverb-tail-modes

bench-room-reverb-freeze:
	$(PYTHON) scripts/run_cmake.py bench-room-reverb-freeze

bench-room-reverb-size:
	$(PYTHON) scripts/run_cmake.py bench-room-reverb-freeze

test-windows-room-reverb-size:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_room_reverb_size_tests --test-filter tabletfx_wasapi_room_reverb_size_tests --verbose

test-hall-reverb:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_hall_reverb_tests --test-filter tabletfx_hall_reverb_tests --verbose

web-test-hall-reverb-ducking: test-hall-reverb web-build
	$(PYTHON) scripts/web.py test-hall-reverb-ducking

web-test-hall-reverb-diffuse: test-hall-reverb web-build
	$(PYTHON) scripts/web.py test-hall-reverb-ducking

web-test-hall-reverb-size: web-test-hall-reverb-ducking

web-test-hall-reverb-eq: web-test-hall-reverb-size

web-test-hall-reverb-dispersion: test-hall-reverb web-build
	$(PYTHON) scripts/web.py test-hall-reverb-dispersion

web-test-hall-reverb-mod-depth: test-hall-reverb web-build
	$(PYTHON) scripts/web.py test-hall-reverb-mod-depth

test-windows-hall-reverb-dispersion:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_hall_dispersion_tests --test-filter tabletfx_wasapi_hall_dispersion_tests --verbose

test-windows-hall-reverb-mod-depth: test-windows-hall-reverb-dispersion

bench-hall-reverb-diffuse:
	$(PYTHON) scripts/run_cmake.py bench-hall-reverb-diffuse

bench-hall-reverb-size: bench-hall-reverb-diffuse

bench-hall-reverb-eq: bench-hall-reverb-size

bench-hall-reverb-dispersion:
	$(PYTHON) scripts/run_cmake.py bench-hall-reverb-dispersion

bench-hall-reverb-mod-depth: bench-hall-reverb-dispersion

update-fender-hall-eq-docs:
	$(PYTHON) scripts/update_fender_hall_eq_docs.py

.PHONY: bench-shimmer-reverb
bench-shimmer-reverb:
	$(PYTHON) scripts/run_cmake.py bench-shimmer-reverb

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

.PHONY: test-stereo-crossover web-test-stereo-crossover web-smoke-stereo-crossover
test-stereo-crossover:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_stereo_crossover_tests

web-test-stereo-crossover:
	$(PYTHON) scripts/run_cmake.py build
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_stereo_crossover_tests
	$(PYTHON) scripts/web.py build
	$(PYTHON) scripts/web.py test-stereo-crossover

web-smoke-stereo-crossover:
	$(PYTHON) scripts/web.py test-stereo-crossover

.PHONY: test-deluxe-looper web-test-deluxe-looper
test-deluxe-looper:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_deluxe_looper_tests --test-filter tabletfx_deluxe_looper_tests

web-test-deluxe-looper: test web-build
	$(PYTHON) scripts/web.py test-deluxe-looper

.PHONY: bench-deluxe-looper
bench-deluxe-looper:
	$(PYTHON) scripts/run_cmake.py bench-deluxe-looper

.PHONY: test-loop-quantizer test-phrase-looper test-phrase-looper-slots test-phrase-looper-wasapi test-phrase-looper-double-wasapi web-test-phrase-looper bench-phrase-looper
test-loop-quantizer:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_loop_quantizer_tests --test-filter tabletfx_loop_quantizer_tests --verbose

test-phrase-looper: test-phrase-looper-slots
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_looper_tests --test-filter tabletfx_looper_tests --verbose

test-phrase-looper-wasapi:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_phrase_looper_tests$$' --verbose

test-phrase-looper-double-wasapi:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_phrase_looper_double_tests$$' --verbose

test-phrase-looper-slots:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_phrase_looper_slots_tests --test-filter '^tabletfx_phrase_looper_slots_tests$$' --verbose

web-test-phrase-looper: test-phrase-looper web-build
	$(PYTHON) scripts/web.py test-phrase-looper

bench-phrase-looper:
	$(PYTHON) scripts/run_cmake.py bench-phrase-looper


.PHONY: inspect-xr1-doc-hunks
inspect-xr1-doc-hunks:
	$(PYTHON) scripts/inspect_xr1_doc_hunks.py

.PHONY: inspect-xr1-phrase-selectors
inspect-xr1-phrase-selectors:
	$(PYTHON) scripts/inspect_xr1_phrase_selectors.py

.PHONY: inspect-xr1-phrase-capture-docs
inspect-xr1-phrase-capture-docs:
	$(PYTHON) scripts/inspect_xr1_phrase_capture_docs.py



.PHONY: test-fractal-custom-shifter

inspect-custom-shifter-implementation:
	$(PYTHON) scripts/inspect_custom_shifter_implementation.py

test-fractal-custom-shifter:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_fractal_custom_shifter_tests --test-filter tabletfx_fractal_custom_shifter_tests --verbose

.PHONY: inspect-effect-source
INSPECT_EFFECT ?= fractal-chromatic-feedback
inspect-effect-source:
	$(PYTHON) scripts/inspect_effect_source.py --effect $(INSPECT_EFFECT)

.PHONY: inspect-effect-publish-diff-fractal-chromatic-pitch inspect-effect-publish-diff-fractal-custom-shifter
inspect-effect-publish-diff-fractal-chromatic-pitch:
	$(PYTHON) scripts/inspect_effect_publish_diff.py fractal-chromatic-pitch

inspect-effect-publish-diff-fractal-custom-shifter:
	$(PYTHON) scripts/inspect_effect_publish_diff.py fractal-custom-shifter


.PHONY: test-fractal-chromatic-pitch test-windows-fractal-chromatic-pitch-balance test-windows-fractal-chromatic-pitch-global-mix test-windows-fractal-chromatic-pitch-bypass web-test-fractal-chromatic-pitch web-test-fractal-chromatic-pitch-bypass web-smoke-fractal-chromatic-pitch bench-fractal-chromatic-pitch bench-fractal-chromatic-pitch-profiles bench-fractal-chromatic-pitch-balance bench-fractal-chromatic-pitch-global-mix bench-fractal-chromatic-pitch-bypass
test-fractal-chromatic-pitch:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_fractal_chromatic_pitch_tests --test-filter tabletfx_fractal_chromatic_pitch_tests --verbose

test-windows-fractal-chromatic-pitch-balance:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter tabletfx_wasapi_fractal_pitch_balance_tests --verbose

test-windows-fractal-chromatic-pitch-global-mix:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_fractal_pitch_global_mix_.*_tests$$' --verbose

test-windows-fractal-chromatic-pitch-bypass:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter tabletfx_wasapi_fractal_pitch_bypass_tests --verbose

web-test-fractal-chromatic-pitch: test-fractal-chromatic-pitch web-build
	$(PYTHON) scripts/web.py test-fractal-chromatic-pitch

web-test-fractal-chromatic-pitch-bypass: test-fractal-chromatic-pitch web-build
	$(PYTHON) scripts/web.py test-fractal-chromatic-pitch-bypass

web-smoke-fractal-chromatic-pitch: web-build
	$(PYTHON) scripts/web.py test-fractal-chromatic-pitch

bench-fractal-chromatic-pitch:
	$(PYTHON) scripts/run_cmake.py bench-fractal-chromatic-pitch

bench-fractal-chromatic-pitch-profiles:
	$(PYTHON) scripts/run_cmake.py bench-fractal-chromatic-pitch-profiles

bench-fractal-chromatic-pitch-balance:
	$(PYTHON) scripts/run_cmake.py bench-fractal-chromatic-pitch-balance

bench-fractal-chromatic-pitch-global-mix:
	$(PYTHON) scripts/run_cmake.py bench-fractal-chromatic-pitch-global-mix

bench-fractal-chromatic-pitch-bypass:
	$(PYTHON) scripts/run_cmake.py bench-fractal-chromatic-pitch-bypass

.PHONY: inspect-phrase-looper-benchmark
.PHONY: inspect-xr1-checkpoint-selector
inspect-xr1-checkpoint-selector:
	$(PYTHON) scripts/inspect_xr1_checkpoint_selector.py

.PHONY: inspect-xr1-checkpoint-registries
inspect-xr1-checkpoint-registries:
	$(PYTHON) scripts/inspect_xr1_checkpoint_registries.py

.PHONY: inspect-xr1-selector-material
.PHONY: test-xr1-phrase-looper-checkpoint
test-xr1-phrase-looper-checkpoint: test-xr1-phrase-looper-double-cut

probe-xr1-focused-list-independence:
	$(PYTHON) scripts/probe_xr1_focused_list_independence.py

inspect-xr1-focused-allowlist:
	$(PYTHON) scripts/inspect_xr1_focused_allowlist.py

inspect-xr1-browser-operations:
	$(PYTHON) scripts/inspect_xr1_browser_operations.py

inspect-xr1-signature-repr:
	$(PYTHON) scripts/inspect_xr1_signature_repr.py

inspect-xr1-html-diff:
	$(PYTHON) scripts/inspect_xr1_html_diff.py

inspect-xr1-selector-schema:
	$(PYTHON) scripts/inspect_xr1_selector_schema.py

inspect-xr1-selector-material:
	$(PYTHON) scripts/inspect_xr1_selector_material.py

inspect-phrase-looper-benchmark:
	python3 scripts/inspect_source_lines.py FLAGSHIP_EFFECT_COMPARISON.md 465 465
	python3 scripts/inspect_source_lines.py IMPLEMENTATION_CHECKLIST.md 629 629
	python3 scripts/inspect_source_lines.py IMPLEMENTATION_CHECKLIST.md 646 647
	python3 scripts/inspect_source_lines.py research-state.json 1338 1340
	python3 scripts/inspect_source_lines.py scripts/inspect_matching_lines.py 1 180
	python3 scripts/inspect_source_lines.py scripts/test_xr1_phrase_looper_double_cut_checkpoint.py 1 140
	python3 scripts/inspect_source_lines.py scripts/checkpoint_line_selectors.py 1600 1880
	python3 scripts/inspect_source_lines.py scripts/checkpoint_line_selectors.py 1858 1990
	python3 scripts/inspect_source_lines.py scripts/checkpoint_line_selectors.py 1984 2055
	python3 scripts/inspect_source_lines.py scripts/checkpoint_line_selectors.py 2050 2188

.PHONY: update-xr1-phrase-looper-benchmark
update-xr1-phrase-looper-benchmark:
	python3 scripts/update_xr1_phrase_looper_benchmark.py

.PHONY: inspect-xr1-flagship-loop-hash
inspect-xr1-flagship-loop-hash:
	python3 scripts/inspect_xr1_flagship_loop_hash.py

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

.PHONY: test-plex-delay-modulation
test-plex-delay-modulation:
	$(PYTHON) scripts/run_cmake.py test --test-filter '^tabletfx_plex_delay_tests$$' --verbose
	$(PYTHON) scripts/test_offline_cli.py --executable build/native/tabletfx_offline

.PHONY: bench-plex-delay-time-lfo
bench-plex-delay-time-lfo:
	$(PYTHON) scripts/run_cmake.py bench-plex-delay-time-lfo

include $(dir $(lastword $(MAKEFILE_LIST)))shimmer_verb.mk

.PHONY: test-mice-distortion web-test-mice-distortion bench-mice-distortion
test-mice-distortion:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_mice_distortion_tests --test-filter '^tabletfx_mice_distortion_tests$$' --verbose

web-test-mice-distortion: test-mice-distortion web-build
	$(PYTHON) scripts/web.py test-mice-distortion

bench-mice-distortion:
	$(PYTHON) scripts/run_cmake.py bench-mice-distortion

.PHONY: test-rock-box-dist
test-rock-box-dist:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_rock_box_dist_tests --test-filter '^tabletfx_rock_box_dist_tests$$' --verbose

.PHONY: test-rock-box-boost
test-rock-box-boost:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_rock_box_boost_tests --test-filter '^tabletfx_rock_box_boost_tests$$' --verbose

.PHONY: test-treble-booster web-test-treble-booster bench-treble-booster bench-treble-booster-language
test-treble-booster:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_treble_booster_tests --test-filter '^tabletfx_treble_booster_tests$$' --verbose

web-test-treble-booster: test-treble-booster web-build
	$(PYTHON) scripts/web.py test-treble-booster

bench-treble-booster:
	$(PYTHON) scripts/run_cmake.py bench-treble-booster

# Opt-in Goose-vs-C++ comparison; Goose remains excluded from production targets.
bench-treble-booster-language:
	$(PYTHON) scripts/run_cmake.py bench-treble-booster-language

.PHONY: test-reel-distorted test-windows-reel-distorted web-test-reel-distorted web-smoke-reel-distorted bench-reel-distorted
test-reel-distorted:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_reel_distorted_tests --test-filter '^tabletfx_reel_distorted_tests$$' --verbose

test-windows-reel-distorted:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_reel_distorted_tests --test-filter '^tabletfx_wasapi_reel_distorted_tests$$' --verbose

web-test-reel-distorted: test-reel-distorted test-windows-reel-distorted web-build
	$(PYTHON) scripts/web.py test-reel-distorted

web-smoke-reel-distorted:
	$(PYTHON) scripts/web.py test-reel-distorted

bench-reel-distorted:
	$(PYTHON) scripts/run_cmake.py bench-reel-distorted

.PHONY: test-brit-viceroy test-windows-brit-viceroy web-test-brit-viceroy web-smoke-brit-viceroy bench-brit-viceroy
test-brit-viceroy:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_brit_viceroy_tests --test-filter '^tabletfx_brit_viceroy_tests$$' --verbose

test-windows-brit-viceroy:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_brit_viceroy_tests --test-filter '^tabletfx_wasapi_brit_viceroy_tests$$' --verbose

web-test-brit-viceroy: test-brit-viceroy test-windows-brit-viceroy web-build
	$(PYTHON) scripts/web.py test-brit-viceroy

web-smoke-brit-viceroy:
	$(PYTHON) scripts/web.py test-brit-viceroy

bench-brit-viceroy:
	$(PYTHON) scripts/run_cmake.py bench-brit-viceroy

.PHONY: test-greer-lightspeed web-test-greer-lightspeed web-smoke-greer-lightspeed
test-greer-lightspeed:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_greer_lightspeed_tests --test-filter '^tabletfx_greer_lightspeed_tests$$' --verbose

web-test-greer-lightspeed: test-greer-lightspeed web-build
	$(PYTHON) scripts/web.py test-greer-lightspeed

web-smoke-greer-lightspeed:
	$(PYTHON) scripts/web.py test-greer-lightspeed

.PHONY: bench-greer-lightspeed
bench-greer-lightspeed:
	$(PYTHON) scripts/run_cmake.py bench-greer-lightspeed

.PHONY: test-grunt-boost web-test-grunt-boost web-smoke-grunt-boost bench-grunt-boost
test-grunt-boost:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_grunt_boost_tests --test-filter '^tabletfx_grunt_boost_tests$$' --verbose
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_grunt_boost_tests$$' --verbose

web-test-grunt-boost: test-grunt-boost web-build
	$(PYTHON) scripts/web.py test-grunt-boost

web-smoke-grunt-boost:
	$(PYTHON) scripts/web.py test-grunt-boost

bench-grunt-boost:
	$(PYTHON) scripts/run_cmake.py bench-grunt-boost

.PHONY: test-twelve-string-doubler web-test-twelve-string-doubler web-smoke-twelve-string-doubler bench-twelve-string-doubler
test-twelve-string-doubler:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_twelve_string_doubler_tests --test-filter '^tabletfx_twelve_string_doubler_tests$$' --verbose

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

.PHONY: test-mono-guitar-synth-arpeggiator test-mono-guitar-synth-offline-cli bench-mono-guitar-synth-arpeggiator
test-mono-guitar-synth-arpeggiator:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_mono_guitar_synth_tests --test-filter '^tabletfx_mono_guitar_synth_tests$$' --verbose

test-mono-guitar-synth-offline-cli:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_offline --test-filter '^tabletfx_offline_cli_test$$' --verbose

bench-mono-guitar-synth-arpeggiator:
	$(PYTHON) scripts/run_cmake.py bench-mono-guitar-synth-arpeggiator
