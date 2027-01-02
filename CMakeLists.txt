cmake_minimum_required(VERSION 3.20)
project(TabletFX VERSION 0.1.0 LANGUAGES C CXX)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(tabletfx_core
    src/effects.cpp
    src/effects/fast_hard_gate.cpp
    src/effects/gate_expander.cpp
    src/effects/adaptive_noise_reducer.cpp
    src/effects/plex_verb.cpp
    src/effects/loop_quantizer.cpp
    src/audio/phrase_looper_slots.cpp
    src/audio/preset_document.cpp
    src/audio/preset_share.cpp
    src/audio/input_calibration_profile.cpp
    src/audio/global_audio_settings.cpp
    src/audio/input_calibration_measurement.cpp
    src/audio/output_dsp.cpp
    src/audio/preset_graph_runtime.cpp
    src/channel_conversion.cpp
    src/parallel_mixer.cpp
    src/tuner.cpp
    src/effects/clean_boost.cpp
    src/effects/grunt_boost.cpp
    src/effects/chorus.cpp
    src/effects/tone_master_pro_3d_chorus.cpp
    src/effects/fractal_surround_delay.cpp
    src/effects/triple_double_chorus.cpp
    src/effects/dimension_chorus.cpp
    src/effects/poly_detune.cpp
    src/effects/pedal_detune.cpp
    src/effects/four_band_resonator.cpp
    src/effects/resonator.cpp
    src/effects/diatonic_harmonizer.cpp
    src/effects/pitch_arpeggiator.cpp
    src/effects/mono_guitar_synth.cpp
    src/effects/audio_driven_synth.cpp
    src/effects/fractal_three_voice_synth.cpp
    src/effects/euclidean_delay.cpp
    src/effects/synth_texture_reverb.cpp
    src/effects/prime_drum_machine.cpp
    src/effects/prime_global_eq.cpp
    src/effects/pitch_feedback_delay.cpp
    src/effects/feedback_generator.cpp
    src/effects/feedbacker.cpp
    src/effects/shimmer_reverb.cpp
    src/effects/spectral_reverb.cpp
    src/effects/shimmer_verb.cpp
    src/effects/convolution_reverb.cpp
    src/effects/cabinet_ir.cpp
    src/effects/octave_divider.cpp
    src/effects/double_take.cpp
    src/effects/eq5_graphic.cpp
    src/effects/xr1_global_eq.cpp
    src/effects/optical_tremolo.cpp
    src/effects/fractal_bias_trem.cpp
    src/effects/grain_delay.cpp
    src/effects/envelope_wah.cpp
    src/effects/mutant_filter.cpp
    src/effects/flanger.cpp
    src/effects/manual_thru_zero_flanger.cpp
    src/effects/octobot.cpp
    src/effects/octave_fuzz.cpp
    src/effects/rock_box_dist.cpp
    src/effects/greer_lightspeed.cpp
    src/effects/mice_distortion.cpp
    src/effects/treble_booster.cpp
    src/effects/reel_distorted.cpp
    src/effects/brit_viceroy.cpp
    src/effects/twelve_string_doubler.cpp
    src/effects/rock_box_boost.cpp
    src/effects/stereo_panner.cpp
    src/effects/phaser.cpp
    src/effects/overdrive.cpp
    src/effects/mid_overdrive.cpp
    src/effects/high_gain_distortion.cpp
    src/effects/round_fuzz.cpp
    src/effects/muff_fuzz.cpp
    src/effects/glooper.cpp
    src/effects/filters.cpp
    src/effects/pedal_compressor.cpp
    src/effects/optical_compressor.cpp
    src/effects/fet_compressor.cpp
    src/effects/guitar_graphic_eq.cpp
    src/effects/bass_graphic_eq.cpp
    src/effects/shelf_tilt_eq.cpp
    src/effects/peak_limiter.cpp
    src/effects/phase_invert.cpp
    src/effects/poly_pitch_shifter.cpp
    src/effects/pre_pedal_pitch_engine.cpp
    src/effects/fractal_chromatic_harmonizer.cpp
    src/effects/fractal_chromatic_pitch.cpp
    src/effects/fractal_diatonic_harmonizer.cpp
    src/effects/fractal_custom_shifter.cpp
    src/effects/chromatic_pitch_delay.cpp
    src/effects/tremolo.cpp
    src/effects/tone_master_tube_bias_tremolo.cpp
    src/effects/harmonic_tremolo.cpp
    src/effects/stereo_harmonic_tremolo.cpp
    src/effects/ratchet.cpp
    src/effects/nonlinear_reverb.cpp
    src/effects/heliosphere_delay.cpp
    src/effects/dynamic_bloom.cpp
    src/effects/crystal_echoes.cpp
    src/effects/crisscross_delay.cpp
    src/effects/tesselator_delay.cpp
    src/effects/reverse_reverb.cpp
    src/effects/barber_pole_phaser.cpp
    src/effects/acoustic_simulator.cpp
    src/effects/bass_attack_softener.cpp
    src/effects/pick_burst.cpp
    src/effects/porta_box424.cpp
    src/effects/auto_swell_delay.cpp
    src/effects/shuffling_looper.cpp
    src/effects/ten_tap_delay.cpp
    src/effects/auto_pan.cpp
    src/effects/megatap_delay.cpp
    src/effects/de_esser.cpp
    src/effects/pugilist.cpp
    src/effects/mercator_distortion.cpp
    src/effects/vibe.cpp
    src/effects/essex_vibe.cpp
    src/effects/multi_delay.cpp
    src/effects/ladder_filter.cpp
    src/effects/plex_delay.cpp
    src/effects/celestial_reverb.cpp
    src/effects/cloud_reverb.cpp
    src/effects/tone_master_small_hall.cpp
    src/effects/tone_master_modulated_large_hall.cpp
    src/effects/porta_preamp.cpp
    src/effects/pitch_sequence.cpp
    src/effects/poly_sustain.cpp
    src/effects/step_filter_delay.cpp
    src/effects/vibrato.cpp
    src/effects/room_reverb.cpp
    src/effects/hall_reverb.cpp
    src/effects/chamber_reverb.cpp
    src/effects/prime_eleven_reverb.cpp
    src/effects/prime_bbd_delay.cpp
    src/effects/plate_reverb.cpp
    src/effects/dattorro_reverb.cpp
    src/effects/spring_reverb.cpp
    src/effects/auto_swell.cpp
    src/effects/rotary_speaker.cpp
    src/effects/vibratone.cpp
    src/effects/ring_modulator.cpp
    src/effects/am_ring_mod.cpp
    src/effects/pitch_ring_mod.cpp
    src/effects/tape_echo.cpp
    src/effects/xr1_wow_flutter.cpp
    src/effects/rhythmic_slicer.cpp
    src/effects/step_filter.cpp
    src/effects/step_tremolo.cpp
    src/effects/asheville_pattrn.cpp
    src/effects/notch_filter.cpp
    src/effects/formant_filter.cpp
    src/effects/harmonic_resonator.cpp
    src/effects/multiband_compressor.cpp
    src/effects/three_band_drive.cpp
    src/effects/bit_crusher.cpp
    src/effects/reverse_delay.cpp
    src/effects/ducking_delay.cpp
    src/effects/modulated_delay.cpp
    src/effects/filtered_delay.cpp
    src/effects/resonant_delay.cpp
    src/effects/sweep_delay.cpp
 src/effects/generated/fractal_sweep_delay_goose.c
    src/effects/stereo_crossover.cpp
    src/wav.cpp
    src/effects/volume_pedal.cpp
    src/effects/volume_pan.cpp
    src/effects/studio_pan_delay.cpp
    src/effects/stereo_filter.cpp
    src/effects/wah.cpp
    src/level_meter.cpp
    src/signal_controls.cpp
)
target_include_directories(tabletfx_core PUBLIC include)
target_include_directories(tabletfx_core SYSTEM PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}/third_party/NeuralAmpModelerCore/Dependencies/nlohmann")
target_include_directories(tabletfx_core SYSTEM PRIVATE
    third_party/stft-pitch-shift
)
target_compile_definitions(tabletfx_core PUBLIC TABLETFX_BUILD_TYPE="$<CONFIG>")
if(MSVC)
    target_compile_options(tabletfx_core PRIVATE /W4 /permissive-)
else()
    target_compile_options(tabletfx_core PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow)
endif()

# Goose is an optional benchmark reference for the production C++ Grunt Boost
# implementation. Its checked-in generated C allows that benchmark to build
# offline; no Goose runtime is linked into core, WASM, or Windows products.
set(TABLETFX_GRUNT_BOOST_GOOSE_SOURCE
    "${CMAKE_CURRENT_SOURCE_DIR}/dsp/grunt_boost.goose")
set(TABLETFX_GRUNT_BOOST_GOOSE_C
    "${CMAKE_CURRENT_SOURCE_DIR}/src/effects/generated/grunt_boost_goose.c")
set(TABLETFX_GRUNT_BOOST_GOOSE_H
    "${CMAKE_CURRENT_SOURCE_DIR}/src/effects/generated/grunt_boost_goose.h")
set(TABLETFX_GOOSE_COMPILER "" CACHE FILEPATH
    "Optional Goose compiler used to regenerate Grunt Boost's checked-in C kernel")
if(NOT TABLETFX_GOOSE_COMPILER)
    find_program(TABLETFX_DISCOVERED_GOOSE_COMPILER NAMES goose
        HINTS
            "$ENV{HOME}/.local/bin"
            "$ENV{HOME}/go/bin")
    if(TABLETFX_DISCOVERED_GOOSE_COMPILER)
        set(TABLETFX_GOOSE_COMPILER "${TABLETFX_DISCOVERED_GOOSE_COMPILER}")
    endif()
endif()
if(TABLETFX_GOOSE_COMPILER)
    add_custom_command(
        OUTPUT "${TABLETFX_GRUNT_BOOST_GOOSE_C}"
               "${TABLETFX_GRUNT_BOOST_GOOSE_H}"
        COMMAND "${TABLETFX_GOOSE_COMPILER}" --offline --standalone
                --header "${TABLETFX_GRUNT_BOOST_GOOSE_H}"
                -o "${TABLETFX_GRUNT_BOOST_GOOSE_C}"
                "dsp/grunt_boost.goose"
        DEPENDS "${TABLETFX_GRUNT_BOOST_GOOSE_SOURCE}"
        COMMENT "Generating the Grunt Boost Goose C kernel"
        WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
        VERBATIM)
    set_source_files_properties("${TABLETFX_GRUNT_BOOST_GOOSE_C}"
        PROPERTIES GENERATED TRUE)
elseif(NOT EXISTS "${TABLETFX_GRUNT_BOOST_GOOSE_C}" OR
       NOT EXISTS "${TABLETFX_GRUNT_BOOST_GOOSE_H}")
    message(FATAL_ERROR
        "Grunt Boost generated Goose C files are missing and no Goose compiler was found")
endif()
add_library(tabletfx_grunt_boost_goose_kernel EXCLUDE_FROM_ALL STATIC
    "${TABLETFX_GRUNT_BOOST_GOOSE_C}")
target_include_directories(tabletfx_grunt_boost_goose_kernel
    PUBLIC src/effects/generated)
target_compile_definitions(tabletfx_grunt_boost_goose_kernel PRIVATE
    goose_init=tfx_grunt_boost_goose_init
    goose_exit=tfx_grunt_boost_goose_exit)
if(TABLETFX_GOOSE_COMPILER)
    add_custom_target(tabletfx_grunt_boost_goose_codegen DEPENDS
        "${TABLETFX_GRUNT_BOOST_GOOSE_C}"
        "${TABLETFX_GRUNT_BOOST_GOOSE_H}")
    add_dependencies(tabletfx_grunt_boost_goose_kernel
        tabletfx_grunt_boost_goose_codegen)
endif()
if(MSVC)
    target_compile_options(tabletfx_grunt_boost_goose_kernel PRIVATE /W0)
else()
    target_compile_options(tabletfx_grunt_boost_goose_kernel PRIVATE -w)
endif()
# Keep the separate Greer Lightspeed Goose comparison kernel out of the core;
# Greer's production processor is C++, and its tests/benchmark compare the
# experimental generated kernel against that implementation.
add_library(tabletfx_greer_lightspeed_goose_reference STATIC
    src/effects/generated/greer_lightspeed_goose.c)
target_include_directories(tabletfx_greer_lightspeed_goose_reference
    PUBLIC src/effects/generated)
target_compile_definitions(tabletfx_greer_lightspeed_goose_reference PRIVATE
    goose_init=tfx_greer_lightspeed_goose_init
    goose_exit=tfx_greer_lightspeed_goose_exit)
if(MSVC)
    target_compile_options(tabletfx_greer_lightspeed_goose_reference PRIVATE /W0)
else()
    target_compile_options(tabletfx_greer_lightspeed_goose_reference PRIVATE -w)
endif()

add_executable(tabletfx_greer_lightspeed_bench apps/greer_lightspeed_bench.cpp)
target_link_libraries(tabletfx_greer_lightspeed_bench
    PRIVATE tabletfx_core tabletfx_greer_lightspeed_goose_reference)

add_executable(tabletfx_grunt_boost_bench EXCLUDE_FROM_ALL
    apps/grunt_boost_bench.cpp)
target_link_libraries(tabletfx_grunt_boost_bench
    PRIVATE tabletfx_core tabletfx_grunt_boost_goose_kernel)
target_compile_definitions(tabletfx_grunt_boost_bench PRIVATE
    goose_init=tfx_grunt_boost_goose_init
    goose_exit=tfx_grunt_boost_goose_exit)

# The Goose Treble Booster reference is opt-in benchmark code only. The shared
# production C++ processor remains the sole native, WASM, and Windows path.
set(TABLETFX_TREBLE_BOOSTER_GOOSE_SOURCE
    "${CMAKE_CURRENT_SOURCE_DIR}/dsp/treble_booster.goose")
set(TABLETFX_TREBLE_BOOSTER_GOOSE_C
    "${CMAKE_CURRENT_SOURCE_DIR}/src/effects/generated/treble_booster_goose.c")
set(TABLETFX_TREBLE_BOOSTER_GOOSE_H
    "${CMAKE_CURRENT_SOURCE_DIR}/src/effects/generated/treble_booster_goose.h")
if(TABLETFX_GOOSE_COMPILER)
    add_custom_command(
        OUTPUT "${TABLETFX_TREBLE_BOOSTER_GOOSE_C}"
               "${TABLETFX_TREBLE_BOOSTER_GOOSE_H}"
        COMMAND "${TABLETFX_GOOSE_COMPILER}" --offline --standalone
                --header "${TABLETFX_TREBLE_BOOSTER_GOOSE_H}"
                -o "${TABLETFX_TREBLE_BOOSTER_GOOSE_C}"
                "dsp/treble_booster.goose"
        DEPENDS "${TABLETFX_TREBLE_BOOSTER_GOOSE_SOURCE}"
        COMMENT "Generating the Treble Booster Goose reference kernel"
        WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
        VERBATIM)
    set_source_files_properties("${TABLETFX_TREBLE_BOOSTER_GOOSE_C}"
        PROPERTIES GENERATED TRUE)
elseif(NOT EXISTS "${TABLETFX_TREBLE_BOOSTER_GOOSE_C}" OR
       NOT EXISTS "${TABLETFX_TREBLE_BOOSTER_GOOSE_H}")
    message(FATAL_ERROR
        "Treble Booster generated Goose reference files are missing and no Goose compiler was found")
endif()
add_library(tabletfx_treble_booster_goose_kernel EXCLUDE_FROM_ALL STATIC
    "${TABLETFX_TREBLE_BOOSTER_GOOSE_C}")
target_include_directories(tabletfx_treble_booster_goose_kernel
    PUBLIC src/effects/generated)
target_compile_definitions(tabletfx_treble_booster_goose_kernel PRIVATE
    goose_init=tfx_treble_booster_goose_init
    goose_exit=tfx_treble_booster_goose_exit)
if(TABLETFX_GOOSE_COMPILER)
    add_custom_target(tabletfx_treble_booster_goose_codegen DEPENDS
        "${TABLETFX_TREBLE_BOOSTER_GOOSE_C}"
        "${TABLETFX_TREBLE_BOOSTER_GOOSE_H}")
    add_dependencies(tabletfx_treble_booster_goose_kernel
        tabletfx_treble_booster_goose_codegen)
endif()
if(MSVC)
    target_compile_options(tabletfx_treble_booster_goose_kernel PRIVATE /W0)
else()
    target_compile_options(tabletfx_treble_booster_goose_kernel PRIVATE -w)
endif()
add_executable(tabletfx_treble_booster_language_bench EXCLUDE_FROM_ALL
    apps/treble_booster_language_bench.cpp)
target_link_libraries(tabletfx_treble_booster_language_bench
    PRIVATE tabletfx_core tabletfx_treble_booster_goose_kernel)
target_compile_definitions(tabletfx_treble_booster_language_bench PRIVATE
    goose_init=tfx_treble_booster_goose_init
    goose_exit=tfx_treble_booster_goose_exit)

add_executable(tabletfx_fractal_global_mix_delay_bench
    apps/fractal_global_mix_delay_bench.cpp)
target_link_libraries(tabletfx_fractal_global_mix_delay_bench PRIVATE tabletfx_core)

add_executable(tabletfx_delay_tap_tempo_bench apps/delay_tap_tempo_bench.cpp)
target_link_libraries(tabletfx_delay_tap_tempo_bench PRIVATE tabletfx_core)

add_executable(tabletfx_standard_delay_range_bench
    apps/standard_delay_range_bench.cpp)
target_link_libraries(tabletfx_standard_delay_range_bench PRIVATE tabletfx_core)

add_executable(tabletfx_rhythm_tap_input_gain_bench
    apps/rhythm_tap_input_gain_bench.cpp)
target_link_libraries(tabletfx_rhythm_tap_input_gain_bench PRIVATE tabletfx_core)

add_executable(tabletfx_headrush_bbd_mode_bench
    apps/headrush_bbd_mode_bench.cpp)
target_link_libraries(tabletfx_headrush_bbd_mode_bench PRIVATE tabletfx_core)

add_executable(tabletfx_offline apps/offline_render.cpp)
target_link_libraries(tabletfx_offline PRIVATE tabletfx_core)

add_executable(tabletfx_effect_descriptor_manifest apps/effect_descriptor_manifest.cpp)
target_include_directories(tabletfx_effect_descriptor_manifest PRIVATE include)
set_target_properties(tabletfx_effect_descriptor_manifest PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/tools")
foreach(config DEBUG RELEASE RELWITHDEBINFO MINSIZEREL)
    set_target_properties(tabletfx_effect_descriptor_manifest PROPERTIES
        RUNTIME_OUTPUT_DIRECTORY_${config} "${CMAKE_BINARY_DIR}/tools")
endforeach()

add_library(tabletfx_wasapi_live_processor STATIC
    src/audio/wasapi_live_effect_processor.cpp
    src/audio/wasapi_live_host_options.cpp
    src/audio/wasapi_preset_graph_processor.cpp
    src/audio/wasapi_session_recorder.cpp)
target_include_directories(tabletfx_wasapi_live_processor PUBLIC include)
target_include_directories(tabletfx_wasapi_live_processor SYSTEM PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}/third_party/NeuralAmpModelerCore/Dependencies/nlohmann")
target_link_libraries(tabletfx_wasapi_live_processor PUBLIC tabletfx_core)

add_executable(tabletfx_wasapi_live_processor_tests
    tests/test_wasapi_live_effect_processor.cpp)
target_link_libraries(tabletfx_wasapi_live_processor_tests
    PRIVATE tabletfx_wasapi_live_processor)
if(MINGW)
    target_link_options(tabletfx_wasapi_live_processor_tests PRIVATE
        -static -static-libgcc -static-libstdc++)
endif()
target_compile_definitions(tabletfx_wasapi_live_processor_tests PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")

add_executable(tabletfx_wasapi_session_recorder_tests
    tests/test_wasapi_session_recorder.cpp)
target_link_libraries(tabletfx_wasapi_session_recorder_tests
    PRIVATE tabletfx_wasapi_live_processor)
target_compile_definitions(tabletfx_wasapi_session_recorder_tests PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")
target_include_directories(tabletfx_wasapi_session_recorder_tests SYSTEM PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}/third_party/NeuralAmpModelerCore/Dependencies/nlohmann")

add_executable(tabletfx_wasapi_pre_pedal_pitch_engine_tests
    tests/test_wasapi_pre_pedal_pitch_engine.cpp)
target_link_libraries(tabletfx_wasapi_pre_pedal_pitch_engine_tests
    PRIVATE tabletfx_wasapi_live_processor)

add_executable(tabletfx_wasapi_diatonic_harmonizer_tests
    tests/test_wasapi_diatonic_harmonizer.cpp)
target_link_libraries(tabletfx_wasapi_diatonic_harmonizer_tests
    PRIVATE tabletfx_wasapi_live_processor)
target_compile_definitions(tabletfx_wasapi_diatonic_harmonizer_tests PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")

add_executable(tabletfx_wasapi_shelf_tilt_eq_tests
    tests/test_wasapi_shelf_tilt_eq.cpp)
target_link_libraries(tabletfx_wasapi_shelf_tilt_eq_tests
    PRIVATE tabletfx_wasapi_live_processor)
target_compile_definitions(tabletfx_wasapi_shelf_tilt_eq_tests PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")

add_executable(tabletfx_wasapi_rotary_speaker_tests
    tests/test_wasapi_rotary_speaker.cpp)
target_link_libraries(tabletfx_wasapi_rotary_speaker_tests
    PRIVATE tabletfx_wasapi_live_processor)
target_compile_definitions(tabletfx_wasapi_rotary_speaker_tests PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")

add_executable(tabletfx_wasapi_adt_spread_tests
    tests/test_wasapi_adt_spread.cpp)
target_link_libraries(tabletfx_wasapi_adt_spread_tests
    PRIVATE tabletfx_wasapi_live_processor)
target_compile_definitions(tabletfx_wasapi_adt_spread_tests PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")

add_executable(tabletfx_wasapi_three_band_drive_tests
    tests/test_wasapi_three_band_drive.cpp)
target_link_libraries(tabletfx_wasapi_three_band_drive_tests
    PRIVATE tabletfx_wasapi_live_processor)
target_compile_definitions(tabletfx_wasapi_three_band_drive_tests PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")

add_executable(tabletfx_wasapi_stadium_tap_chorus_tests
    tests/test_wasapi_stadium_tap_chorus.cpp)
target_link_libraries(tabletfx_wasapi_stadium_tap_chorus_tests
    PRIVATE tabletfx_wasapi_live_processor)

add_executable(tabletfx_wasapi_tap_modulation_reset_tests
    tests/test_wasapi_tap_modulation_reset.cpp)
target_link_libraries(tabletfx_wasapi_tap_modulation_reset_tests
    PRIVATE tabletfx_wasapi_live_processor)

add_executable(tabletfx_wasapi_chorus_width_tests
    tests/test_wasapi_chorus_width.cpp)
target_link_libraries(tabletfx_wasapi_chorus_width_tests
    PRIVATE tabletfx_wasapi_live_processor)

add_executable(tabletfx_wasapi_treble_booster_tests
    tests/test_wasapi_treble_booster.cpp)
target_link_libraries(tabletfx_wasapi_treble_booster_tests
    PRIVATE tabletfx_wasapi_live_processor)
target_compile_definitions(tabletfx_wasapi_treble_booster_tests PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")

add_executable(tabletfx_wasapi_reel_distorted_tests
    tests/test_wasapi_reel_distorted.cpp)
target_link_libraries(tabletfx_wasapi_reel_distorted_tests
    PRIVATE tabletfx_wasapi_live_processor)
target_compile_definitions(tabletfx_wasapi_reel_distorted_tests PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")

add_executable(tabletfx_wasapi_brit_viceroy_tests
    tests/test_wasapi_brit_viceroy.cpp)
target_link_libraries(tabletfx_wasapi_brit_viceroy_tests
    PRIVATE tabletfx_wasapi_live_processor)
target_compile_definitions(tabletfx_wasapi_brit_viceroy_tests PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")

add_executable(tabletfx_wasapi_hall_dispersion_tests
    tests/test_wasapi_hall_dispersion.cpp)
target_link_libraries(tabletfx_wasapi_hall_dispersion_tests
    PRIVATE tabletfx_wasapi_live_processor)
target_compile_definitions(tabletfx_wasapi_hall_dispersion_tests PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")

add_executable(tabletfx_wasapi_room_reverb_size_tests
    tests/test_wasapi_room_reverb_size.cpp)
target_link_libraries(tabletfx_wasapi_room_reverb_size_tests
    PRIVATE tabletfx_wasapi_live_processor)
target_compile_definitions(tabletfx_wasapi_room_reverb_size_tests PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")

add_executable(tabletfx_wasapi_stereo_filter_random_lfo_tests
    tests/test_wasapi_stereo_filter_random_lfo.cpp)
target_link_libraries(tabletfx_wasapi_stereo_filter_random_lfo_tests
    PRIVATE tabletfx_wasapi_live_processor)

add_executable(tabletfx_wasapi_fractal_three_voice_synth_tests
    tests/test_wasapi_fractal_three_voice_synth.cpp)
target_link_libraries(tabletfx_wasapi_fractal_three_voice_synth_tests
    PRIVATE tabletfx_wasapi_live_processor)
target_compile_definitions(tabletfx_wasapi_fractal_three_voice_synth_tests PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")

add_executable(tabletfx_xr1_global_eq_bench apps/xr1_global_eq_bench.cpp)
target_link_libraries(tabletfx_xr1_global_eq_bench PRIVATE tabletfx_core)

add_executable(tabletfx_prime_global_eq_bench apps/prime_global_eq_bench.cpp)
target_link_libraries(tabletfx_prime_global_eq_bench PRIVATE tabletfx_core)

add_executable(tabletfx_prime_rig_width_bench apps/prime_rig_width_bench.cpp)
target_link_libraries(tabletfx_prime_rig_width_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fender_virtual_capo_mix_bench
    apps/fender_virtual_capo_mix_bench.cpp)
target_link_libraries(tabletfx_fender_virtual_capo_mix_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fractal_diatonic_harmonizer_bench
    apps/fractal_diatonic_harmonizer_bench.cpp)
target_link_libraries(tabletfx_fractal_diatonic_harmonizer_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fractal_three_voice_synth_mix_bench
    apps/fractal_three_voice_synth_mix_bench.cpp)
target_link_libraries(tabletfx_fractal_three_voice_synth_mix_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fractal_three_voice_synth_bass_latency_bench
    apps/fractal_three_voice_synth_bass_latency_bench.cpp)
target_link_libraries(tabletfx_fractal_three_voice_synth_bass_latency_bench
    PRIVATE tabletfx_core)

add_executable(tabletfx_euclidean_delay_bench apps/euclidean_delay_bench.cpp)
target_link_libraries(tabletfx_euclidean_delay_bench PRIVATE tabletfx_core)

add_executable(tabletfx_synth_texture_reverb_bench
    apps/synth_texture_reverb_bench.cpp)
target_link_libraries(tabletfx_synth_texture_reverb_bench PRIVATE tabletfx_core)

add_executable(tabletfx_shimmer_reverb_bench apps/shimmer_reverb_bench.cpp)
target_link_libraries(tabletfx_shimmer_reverb_bench PRIVATE tabletfx_core)

add_executable(tabletfx_celestial_reverb_bench
    apps/celestial_reverb_bench.cpp)
target_link_libraries(tabletfx_celestial_reverb_bench PRIVATE tabletfx_core)

add_executable(tabletfx_spectral_reverb_bench apps/spectral_reverb_bench.cpp)
target_link_libraries(tabletfx_spectral_reverb_bench PRIVATE tabletfx_core)

add_executable(tabletfx_feedback_generator_bench
    apps/feedback_generator_bench.cpp)
target_link_libraries(tabletfx_feedback_generator_bench PRIVATE tabletfx_core)

add_executable(tabletfx_feedbacker_bench apps/feedbacker_bench.cpp)
target_link_libraries(tabletfx_feedbacker_bench PRIVATE tabletfx_core)

add_executable(tabletfx_prime_drum_machine_bench
    apps/prime_drum_machine_bench.cpp)
target_link_libraries(tabletfx_prime_drum_machine_bench PRIVATE tabletfx_core)

add_executable(tabletfx_mercator_distortion_bench
    apps/mercator_distortion_bench.cpp)
target_link_libraries(tabletfx_mercator_distortion_bench PRIVATE tabletfx_core)

add_executable(tabletfx_resonator_bench apps/resonator_bench.cpp)
target_link_libraries(tabletfx_resonator_bench PRIVATE tabletfx_core)

add_executable(tabletfx_studio_pan_delay_bench apps/studio_pan_delay_bench.cpp)
target_link_libraries(tabletfx_studio_pan_delay_bench PRIVATE tabletfx_core)

add_executable(tabletfx_shuffling_looper_bench
    apps/shuffling_looper_bench.cpp)
target_link_libraries(tabletfx_shuffling_looper_bench PRIVATE tabletfx_core)
add_executable(tabletfx_stereo_panner_bench apps/stereo_panner_bench.cpp)
target_link_libraries(tabletfx_stereo_panner_bench PRIVATE tabletfx_core)
add_executable(tabletfx_fractal_chorus_tempo_bench
    apps/fractal_chorus_tempo_bench.cpp)
target_link_libraries(tabletfx_fractal_chorus_tempo_bench PRIVATE tabletfx_core)
add_executable(tabletfx_fractal_global_mix_flanger_bench
    apps/fractal_global_mix_flanger_bench.cpp)
target_link_libraries(tabletfx_fractal_global_mix_flanger_bench PRIVATE tabletfx_core)
add_executable(tabletfx_fender_tremolo_duty_cycle_bench
    apps/fender_tremolo_duty_cycle_bench.cpp)
target_link_libraries(tabletfx_fender_tremolo_duty_cycle_bench PRIVATE tabletfx_core)

add_executable(tabletfx_headrush_phaser_stereo_bench
    apps/headrush_phaser_stereo_bench.cpp)
target_link_libraries(tabletfx_headrush_phaser_stereo_bench PRIVATE tabletfx_core)

add_executable(tabletfx_stadium_dynamics_sidechain_bench
    apps/stadium_dynamics_sidechain_bench.cpp)
target_link_libraries(tabletfx_stadium_dynamics_sidechain_bench PRIVATE tabletfx_core)

add_executable(tabletfx_compressor_gain_reduction_bench
    apps/compressor_gain_reduction_bench.cpp)
target_link_libraries(tabletfx_compressor_gain_reduction_bench PRIVATE tabletfx_core)

add_executable(tabletfx_auto_swell_sidechain_bench
    apps/auto_swell_sidechain_bench.cpp)
target_link_libraries(tabletfx_auto_swell_sidechain_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fast_hard_gate_bench apps/fast_hard_gate_bench.cpp)
target_link_libraries(tabletfx_fast_hard_gate_bench PRIVATE tabletfx_core)

add_executable(tabletfx_de_esser_bench apps/de_esser_bench.cpp)
target_link_libraries(tabletfx_de_esser_bench PRIVATE tabletfx_core)

add_executable(tabletfx_gate_expander_bench apps/gate_expander_bench.cpp)
target_link_libraries(tabletfx_gate_expander_bench PRIVATE tabletfx_core)

add_executable(tabletfx_adaptive_noise_reducer_bench
    apps/adaptive_noise_reducer_bench.cpp)
target_link_libraries(tabletfx_adaptive_noise_reducer_bench PRIVATE tabletfx_core)

add_executable(tabletfx_three_band_drive_bench
    apps/three_band_drive_bench.cpp)
target_link_libraries(tabletfx_three_band_drive_bench PRIVATE tabletfx_core)
add_custom_target(tabletfx_three_band_drive_bench_run
    COMMAND $<TARGET_FILE:tabletfx_three_band_drive_bench>
    DEPENDS tabletfx_three_band_drive_bench
    USES_TERMINAL)

add_executable(tabletfx_plex_verb_bench apps/plex_verb_bench.cpp)
target_link_libraries(tabletfx_plex_verb_bench PRIVATE tabletfx_core)

add_executable(tabletfx_ladder_filter_bench apps/ladder_filter_bench.cpp)
target_link_libraries(tabletfx_ladder_filter_bench PRIVATE tabletfx_core)

add_executable(tabletfx_stereo_filter_comb_bench
    apps/stereo_filter_comb_bench.cpp)
target_link_libraries(tabletfx_stereo_filter_comb_bench PRIVATE tabletfx_core)

add_executable(tabletfx_stereo_filter_lfo_shapes_bench EXCLUDE_FROM_ALL
    apps/stereo_filter_lfo_shapes_bench.cpp)
target_link_libraries(tabletfx_stereo_filter_lfo_shapes_bench PRIVATE tabletfx_core)

add_executable(tabletfx_stereo_harmonic_tremolo_bench
    apps/stereo_harmonic_tremolo_bench.cpp)
target_link_libraries(tabletfx_stereo_harmonic_tremolo_bench PRIVATE tabletfx_core)

add_executable(tabletfx_ratchet_bench apps/ratchet_bench.cpp)
target_link_libraries(tabletfx_ratchet_bench PRIVATE tabletfx_core)

add_executable(tabletfx_nonlinear_reverb_bench apps/nonlinear_reverb_bench.cpp)
target_link_libraries(tabletfx_nonlinear_reverb_bench PRIVATE tabletfx_core)
add_executable(tabletfx_prime_eleven_reverb_bench apps/prime_eleven_reverb_bench.cpp)
target_link_libraries(tabletfx_prime_eleven_reverb_bench PRIVATE tabletfx_core)
add_executable(tabletfx_prime_bbd_delay_bench apps/prime_bbd_delay_bench.cpp)
target_link_libraries(tabletfx_prime_bbd_delay_bench PRIVATE tabletfx_core)
add_executable(tabletfx_heliosphere_delay_bench apps/heliosphere_delay_bench.cpp)
target_link_libraries(tabletfx_heliosphere_delay_bench PRIVATE tabletfx_core)
add_executable(tabletfx_dynamic_bloom_bench apps/dynamic_bloom_bench.cpp)
target_link_libraries(tabletfx_dynamic_bloom_bench PRIVATE tabletfx_core)
add_executable(tabletfx_crystal_echoes_bench apps/crystal_echoes_bench.cpp)
target_link_libraries(tabletfx_crystal_echoes_bench PRIVATE tabletfx_core)
add_executable(tabletfx_crisscross_delay_bench apps/crisscross_delay_bench.cpp)
target_link_libraries(tabletfx_crisscross_delay_bench PRIVATE tabletfx_core)
add_executable(tabletfx_multiband_compressor_bench apps/multiband_compressor_bench.cpp)
target_link_libraries(tabletfx_multiband_compressor_bench PRIVATE tabletfx_core)
add_executable(tabletfx_tesselator_delay_bench apps/tesselator_delay_bench.cpp)
target_link_libraries(tabletfx_tesselator_delay_bench PRIVATE tabletfx_core)
add_executable(tabletfx_reverse_reverb_bench apps/reverse_reverb_bench.cpp)
target_link_libraries(tabletfx_reverse_reverb_bench PRIVATE tabletfx_core)
add_executable(tabletfx_barber_pole_phaser_bench apps/barber_pole_phaser_bench.cpp)
target_link_libraries(tabletfx_barber_pole_phaser_bench PRIVATE tabletfx_core)
add_executable(tabletfx_acoustic_simulator_bench apps/acoustic_simulator_bench.cpp)
target_link_libraries(tabletfx_acoustic_simulator_bench PRIVATE tabletfx_core)
add_executable(tabletfx_bass_attack_softener_bench
    apps/bass_attack_softener_bench.cpp)
target_link_libraries(tabletfx_bass_attack_softener_bench PRIVATE tabletfx_core)
add_executable(tabletfx_pick_burst_bench apps/pick_burst_bench.cpp)
target_link_libraries(tabletfx_pick_burst_bench PRIVATE tabletfx_core)

add_executable(tabletfx_porta_box424_bench apps/porta_box424_bench.cpp)
target_link_libraries(tabletfx_porta_box424_bench PRIVATE tabletfx_core)

add_executable(tabletfx_cabinet_ir_filter_bench
    apps/cabinet_ir_filter_bench.cpp)
target_link_libraries(tabletfx_cabinet_ir_filter_bench PRIVATE tabletfx_core)

add_executable(tabletfx_preset_graph_runtime_bench
    apps/preset_graph_runtime_bench.cpp)
target_link_libraries(tabletfx_preset_graph_runtime_bench
    PRIVATE tabletfx_wasapi_live_processor)

add_executable(tabletfx_output_dsp_bench apps/output_dsp_bench.cpp)
target_link_libraries(tabletfx_output_dsp_bench
    PRIVATE tabletfx_wasapi_live_processor)

add_executable(tabletfx_tone_master_pro_3d_chorus_bench
    apps/tone_master_pro_3d_chorus_bench.cpp)
target_link_libraries(tabletfx_tone_master_pro_3d_chorus_bench PRIVATE tabletfx_core)

add_executable(tabletfx_essex_vibe_bench apps/essex_vibe_bench.cpp)
target_link_libraries(tabletfx_essex_vibe_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fractal_surround_delay_bench
    apps/fractal_surround_delay_bench.cpp)
target_link_libraries(tabletfx_fractal_surround_delay_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fractal_megatap_global_mix_bench
    apps/fractal_megatap_global_mix_bench.cpp)
target_link_libraries(tabletfx_fractal_megatap_global_mix_bench PRIVATE tabletfx_core)

add_executable(tabletfx_multi_delay_echo_drive_bench
    apps/multi_delay_echo_drive_bench.cpp)
target_link_libraries(tabletfx_multi_delay_echo_drive_bench PRIVATE tabletfx_core)

add_executable(tabletfx_multi_delay_ringmod_bench
    apps/multi_delay_ringmod_bench.cpp)
target_link_libraries(tabletfx_multi_delay_ringmod_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fractal_plex_shift_bench
    apps/fractal_plex_shift_bench.cpp)
target_link_libraries(tabletfx_fractal_plex_shift_bench PRIVATE tabletfx_core)

add_executable(tabletfx_plex_delay_time_lfo_bench
    apps/plex_delay_time_lfo_bench.cpp)
target_link_libraries(tabletfx_plex_delay_time_lfo_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fender_memory_delay_bench
    apps/fender_memory_delay_bench.cpp)
target_link_libraries(tabletfx_fender_memory_delay_bench PRIVATE tabletfx_core)

add_executable(tabletfx_tone_master_small_hall_bench
    apps/tone_master_small_hall_bench.cpp)
target_link_libraries(tabletfx_tone_master_small_hall_bench PRIVATE tabletfx_core)

add_executable(tabletfx_hall_reverb_diffuse_bench
    apps/hall_reverb_diffuse_bench.cpp)
target_link_libraries(tabletfx_hall_reverb_diffuse_bench PRIVATE tabletfx_core)

add_executable(tabletfx_room_reverb_freeze_bench
    apps/room_reverb_freeze_bench.cpp)
target_link_libraries(tabletfx_room_reverb_freeze_bench PRIVATE tabletfx_core)

add_executable(tabletfx_chamber_reverb_bench apps/chamber_reverb_bench.cpp)
target_link_libraries(tabletfx_chamber_reverb_bench PRIVATE tabletfx_core)

add_executable(tabletfx_plate_reverb_bench apps/plate_reverb_bench.cpp)
target_link_libraries(tabletfx_plate_reverb_bench PRIVATE tabletfx_core)

add_executable(tabletfx_dattorro_reverb_bench
    apps/dattorro_reverb_bench.cpp src/effects/dattorro_reverb.cpp)
target_include_directories(tabletfx_dattorro_reverb_bench
    PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/include")

add_executable(tabletfx_envelope_wah_bench apps/envelope_wah_bench.cpp)
target_link_libraries(tabletfx_envelope_wah_bench PRIVATE tabletfx_core)

add_executable(tabletfx_studio_compressor_bank_bench
    apps/studio_compressor_bank_bench.cpp)
target_link_libraries(tabletfx_studio_compressor_bank_bench PRIVATE tabletfx_core)

add_executable(tabletfx_spring_reverb_wet_tone_bench
    apps/spring_reverb_wet_tone_bench.cpp)
target_link_libraries(tabletfx_spring_reverb_wet_tone_bench PRIVATE tabletfx_core)

add_executable(tabletfx_tone_master_modulated_large_hall_bench
    apps/tone_master_modulated_large_hall_bench.cpp)
target_link_libraries(tabletfx_tone_master_modulated_large_hall_bench PRIVATE tabletfx_core)

add_executable(tabletfx_pitch_ring_mod_bench apps/pitch_ring_mod_bench.cpp)
target_link_libraries(tabletfx_pitch_ring_mod_bench PRIVATE tabletfx_core)

add_executable(tabletfx_headrush_phase_invert_bench
    apps/headrush_phase_invert_bench.cpp)
target_link_libraries(tabletfx_headrush_phase_invert_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fractal_flanger_vco_bench
    apps/fractal_flanger_vco_bench.cpp)
target_link_libraries(tabletfx_fractal_flanger_vco_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fractal_tzf_bass_focus_bench
    apps/fractal_tzf_bass_focus_bench.cpp)
target_link_libraries(tabletfx_fractal_tzf_bass_focus_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fender_harmonic_tremolo_mode_bench
    apps/fender_harmonic_tremolo_mode_bench.cpp)
target_link_libraries(tabletfx_fender_harmonic_tremolo_mode_bench PRIVATE tabletfx_core)

add_executable(tabletfx_step_tremolo_bench apps/step_tremolo_bench.cpp)
target_link_libraries(tabletfx_step_tremolo_bench PRIVATE tabletfx_core)

add_executable(tabletfx_realtime_graph_switcher_bench
    apps/realtime_graph_switcher_bench.cpp)
target_link_libraries(tabletfx_realtime_graph_switcher_bench PRIVATE tabletfx_core)

add_executable(tabletfx_tone_master_tube_bias_tremolo_bench
    benchmarks/tone_master_tube_bias_tremolo.cpp)
target_link_libraries(tabletfx_tone_master_tube_bias_tremolo_bench PRIVATE tabletfx_core)

add_executable(tabletfx_muff_fuzz_bench apps/muff_fuzz_bench.cpp)
target_link_libraries(tabletfx_muff_fuzz_bench PRIVATE tabletfx_core)

add_executable(tabletfx_rock_box_dist_bench apps/rock_box_dist_bench.cpp)
target_link_libraries(tabletfx_rock_box_dist_bench PRIVATE tabletfx_core)

add_executable(tabletfx_rock_box_boost_bench apps/rock_box_boost_bench.cpp)
target_link_libraries(tabletfx_rock_box_boost_bench PRIVATE tabletfx_core)

add_executable(tabletfx_mice_distortion_bench apps/mice_distortion_bench.cpp)
target_link_libraries(tabletfx_mice_distortion_bench PRIVATE tabletfx_core)

add_executable(tabletfx_treble_booster_bench apps/treble_booster_bench.cpp)
target_link_libraries(tabletfx_treble_booster_bench PRIVATE tabletfx_core)
add_executable(tabletfx_reel_distorted_bench apps/reel_distorted_bench.cpp)
target_link_libraries(tabletfx_reel_distorted_bench PRIVATE tabletfx_core)
add_executable(tabletfx_brit_viceroy_bench apps/brit_viceroy_bench.cpp)
target_link_libraries(tabletfx_brit_viceroy_bench PRIVATE tabletfx_core)
add_executable(tabletfx_twelve_string_doubler_bench apps/twelve_string_doubler_bench.cpp)
target_link_libraries(tabletfx_twelve_string_doubler_bench PRIVATE tabletfx_core)
add_executable(tabletfx_audio_driven_synth_bench apps/audio_driven_synth_bench.cpp)
target_link_libraries(tabletfx_audio_driven_synth_bench PRIVATE tabletfx_core)

add_executable(tabletfx_mono_guitar_synth_arpeggiator_bench
    apps/mono_guitar_synth_arpeggiator_bench.cpp)
target_link_libraries(tabletfx_mono_guitar_synth_arpeggiator_bench
    PRIVATE tabletfx_core)

add_executable(tabletfx_fractal_tremolo_ducking_bench
    apps/fractal_tremolo_ducking_bench.cpp)
target_link_libraries(tabletfx_fractal_tremolo_ducking_bench PRIVATE tabletfx_core)

add_executable(tabletfx_glooper_bench apps/glooper_bench.cpp)
target_link_libraries(tabletfx_glooper_bench PRIVATE tabletfx_core)

add_executable(tabletfx_deluxe_looper_bench apps/deluxe_looper_bench.cpp)
target_link_libraries(tabletfx_deluxe_looper_bench PRIVATE tabletfx_core)

add_executable(tabletfx_phrase_looper_bench apps/phrase_looper_bench.cpp)
target_link_libraries(tabletfx_phrase_looper_bench PRIVATE tabletfx_core)

add_executable(tabletfx_porta_preamp_bench apps/porta_preamp_bench.cpp)
target_link_libraries(tabletfx_porta_preamp_bench PRIVATE tabletfx_core)

set(TABLETFX_NAM_CORE_ROOT
    "${CMAKE_CURRENT_SOURCE_DIR}/third_party/NeuralAmpModelerCore")
if(NOT EXISTS "${TABLETFX_NAM_CORE_ROOT}/NAM/get_dsp.cpp" OR
   NOT EXISTS "${TABLETFX_NAM_CORE_ROOT}/Dependencies/eigen/Eigen/Core")
    message(FATAL_ERROR
        "NAM Core v0.6.2 submodule is missing or incomplete. Run "
        "git submodule update --init --recursive third_party/NeuralAmpModelerCore")
endif()

# Build the pinned NAM Core sources as objects so architecture parser
# registration initializers are retained by static linkers.
add_library(tabletfx_nam_core OBJECT
    "${TABLETFX_NAM_CORE_ROOT}/NAM/activations.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/conv1d.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/convnet.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/container.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/dsp.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/get_dsp.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/linear.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/lstm.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/nam_file.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/ring_buffer.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/sequential.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/util.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/wav.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/wavenet/a2_fast.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/wavenet/model.cpp"
    "${TABLETFX_NAM_CORE_ROOT}/NAM/wavenet/slimmable.cpp")
target_include_directories(tabletfx_nam_core SYSTEM PUBLIC
    "${TABLETFX_NAM_CORE_ROOT}/NAM"
    "${TABLETFX_NAM_CORE_ROOT}/Dependencies/eigen"
    "${TABLETFX_NAM_CORE_ROOT}/Dependencies/nlohmann")
target_compile_features(tabletfx_nam_core PUBLIC cxx_std_20)
target_compile_definitions(tabletfx_nam_core PUBLIC
    NAM_SAMPLE_FLOAT
    NAM_ENABLE_A2_FAST)
set_target_properties(tabletfx_nam_core PROPERTIES POSITION_INDEPENDENT_CODE ON)

add_library(tabletfx_nam_inspector STATIC
    src/nam/model_inspector.cpp
    src/nam/sha256.cpp)
target_include_directories(tabletfx_nam_inspector PUBLIC include)

add_library(tabletfx_cabinet_ir_library STATIC
    src/audio/cabinet_ir_library.cpp
    src/audio/cabinet_ir_library_index.cpp
    src/audio/cabinet_ir_preset_attachment.cpp)
target_include_directories(tabletfx_cabinet_ir_library PUBLIC include)
target_include_directories(tabletfx_cabinet_ir_library SYSTEM PRIVATE
    "${TABLETFX_NAM_CORE_ROOT}/Dependencies/nlohmann")
target_link_libraries(tabletfx_cabinet_ir_library
    PUBLIC tabletfx_core tabletfx_nam_inspector)

add_library(tabletfx_nam_runtime_objects OBJECT
    src/nam/model_runtime.cpp
    src/nam/post_processor.cpp
    src/nam/weights_hash.cpp)
target_include_directories(tabletfx_nam_runtime_objects PUBLIC include)
target_include_directories(tabletfx_nam_runtime_objects SYSTEM PRIVATE
    "${TABLETFX_NAM_CORE_ROOT}/NAM"
    "${TABLETFX_NAM_CORE_ROOT}/Dependencies/eigen"
    "${TABLETFX_NAM_CORE_ROOT}/Dependencies/nlohmann")
target_compile_features(tabletfx_nam_runtime_objects PRIVATE cxx_std_20)
target_compile_definitions(tabletfx_nam_runtime_objects PRIVATE
    NAM_SAMPLE_FLOAT
    NAM_ENABLE_A2_FAST)

# Inject both object libraries directly into consumers. NAM Core registers its
# architecture parsers through static initializers, which static archives may
# discard when no ordinary symbol reference points at each parser object.
add_library(tabletfx_nam_runtime INTERFACE)
target_sources(tabletfx_nam_runtime INTERFACE
    $<TARGET_OBJECTS:tabletfx_nam_runtime_objects>
    $<TARGET_OBJECTS:tabletfx_nam_core>)
target_include_directories(tabletfx_nam_runtime INTERFACE include)
target_link_libraries(tabletfx_nam_runtime INTERFACE tabletfx_nam_inspector)

# User-owned, content-addressed NAM captures and their per-slot local index.
# Import and refresh validate models away from the audio callback.
add_library(tabletfx_nam_user_library STATIC
    src/nam/model_library.cpp
    src/nam/model_library_preset_attachment.cpp)
target_include_directories(tabletfx_nam_user_library PUBLIC include)
target_include_directories(tabletfx_nam_user_library SYSTEM PRIVATE
    "${TABLETFX_NAM_CORE_ROOT}/Dependencies/nlohmann")
target_link_libraries(tabletfx_nam_user_library
    PUBLIC tabletfx_nam_runtime tabletfx_core)

target_link_libraries(tabletfx_wasapi_live_processor PUBLIC tabletfx_nam_runtime)

add_executable(tabletfx_nam_model_runtime_bench
    apps/nam_model_runtime_bench.cpp)
target_link_libraries(tabletfx_nam_model_runtime_bench
    PRIVATE tabletfx_nam_runtime tabletfx_core)

add_executable(tabletfx_nam_model_library_pack_bench
    apps/nam_model_library_pack_bench.cpp)
target_compile_definitions(tabletfx_nam_model_library_pack_bench PRIVATE
    TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")
target_link_libraries(tabletfx_nam_model_library_pack_bench
    PRIVATE tabletfx_nam_user_library)
if(WIN32)
    target_link_libraries(tabletfx_nam_model_library_pack_bench PRIVATE psapi)
endif()
if(MINGW)
    target_link_options(tabletfx_nam_model_library_pack_bench PRIVATE
        -static -static-libgcc -static-libstdc++)
endif()

add_executable(tabletfx_cabinet_ir_library_bench
    apps/cabinet_ir_library_bench.cpp)
target_link_libraries(tabletfx_cabinet_ir_library_bench
    PRIVATE tabletfx_cabinet_ir_library)
if(WIN32)
    target_link_libraries(tabletfx_cabinet_ir_library_bench PRIVATE psapi)
endif()
if(MINGW)
    target_link_options(tabletfx_cabinet_ir_library_bench PRIVATE
        -static -static-libgcc -static-libstdc++)
endif()

add_executable(tabletfx_wasapi_nam_model_route_bench
    apps/wasapi_nam_model_route_bench.cpp)
target_link_libraries(tabletfx_wasapi_nam_model_route_bench
    PRIVATE tabletfx_wasapi_live_processor)


include(CTest)
if(BUILD_TESTING)
    find_package(Threads REQUIRED)
    add_executable(tabletfx_midi_controller_tests
        tests/test_midi_controller.cpp)
    target_include_directories(tabletfx_midi_controller_tests
        PRIVATE include)
    target_link_libraries(tabletfx_midi_controller_tests
        PRIVATE Threads::Threads)
    add_test(NAME tabletfx_midi_controller_tests
        COMMAND tabletfx_midi_controller_tests)

    add_executable(tabletfx_midi_binding_document_tests
        tests/test_midi_binding_document.cpp)
    target_include_directories(tabletfx_midi_binding_document_tests
        PRIVATE include)
    add_test(NAME tabletfx_midi_binding_document_tests
        COMMAND tabletfx_midi_binding_document_tests)

    add_executable(tabletfx_preset_document_tests
        tests/test_preset_document.cpp)
    target_link_libraries(tabletfx_preset_document_tests
        PRIVATE tabletfx_core)
    add_test(NAME tabletfx_preset_document_tests
        COMMAND tabletfx_preset_document_tests)

    add_executable(tabletfx_preset_share_tests
        tests/test_preset_share.cpp)
    target_link_libraries(tabletfx_preset_share_tests
        PRIVATE tabletfx_core)
    add_test(NAME tabletfx_preset_share_tests
        COMMAND tabletfx_preset_share_tests)

    add_executable(tabletfx_input_calibration_profile_tests
        tests/test_input_calibration_profile.cpp)
    target_link_libraries(tabletfx_input_calibration_profile_tests
        PRIVATE tabletfx_core)
    add_test(NAME tabletfx_input_calibration_profile_tests
        COMMAND tabletfx_input_calibration_profile_tests)

    add_executable(tabletfx_global_audio_settings_tests
        tests/test_global_audio_settings.cpp)
    target_link_libraries(tabletfx_global_audio_settings_tests
        PRIVATE tabletfx_core)
    add_test(NAME tabletfx_global_audio_settings_tests
        COMMAND tabletfx_global_audio_settings_tests)

    add_executable(tabletfx_input_calibration_measurement_tests
        tests/test_input_calibration_measurement.cpp)
    target_include_directories(tabletfx_input_calibration_measurement_tests
        PRIVATE apps)
    target_link_libraries(tabletfx_input_calibration_measurement_tests
        PRIVATE tabletfx_core)
    add_test(NAME tabletfx_input_calibration_measurement_tests
        COMMAND tabletfx_input_calibration_measurement_tests)

    add_executable(tabletfx_preset_graph_runtime_tests
        tests/test_preset_graph_runtime.cpp)
    target_compile_definitions(tabletfx_preset_graph_runtime_tests PRIVATE
        TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")
    target_link_libraries(tabletfx_preset_graph_runtime_tests
        PRIVATE tabletfx_core tabletfx_nam_runtime)
    add_test(NAME tabletfx_preset_graph_runtime_tests
        COMMAND tabletfx_preset_graph_runtime_tests)

    add_executable(tabletfx_wasapi_preset_graph_processor_tests
        src/audio/android_pcm_float_bridge.cpp
        src/audio/android_oboe_full_duplex.cpp
        tests/test_wasapi_preset_graph_processor.cpp)
    target_include_directories(tabletfx_wasapi_preset_graph_processor_tests PRIVATE
        apps
        android/tests/oboe_stub)
    target_compile_definitions(tabletfx_wasapi_preset_graph_processor_tests PRIVATE
        TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")
    target_link_libraries(tabletfx_wasapi_preset_graph_processor_tests
        PRIVATE tabletfx_wasapi_live_processor)
    add_test(NAME tabletfx_wasapi_preset_graph_processor_tests
        COMMAND tabletfx_wasapi_preset_graph_processor_tests)

    add_executable(tabletfx_wasapi_pcm_boundary_tests
        tests/test_wasapi_pcm_boundary.cpp)
    target_link_libraries(tabletfx_wasapi_pcm_boundary_tests
        PRIVATE tabletfx_core)
    add_test(NAME tabletfx_wasapi_pcm_boundary_tests
        COMMAND tabletfx_wasapi_pcm_boundary_tests)

    add_executable(tabletfx_nam_model_inspector_tests
        tests/test_nam_model_inspector.cpp)
    target_link_libraries(tabletfx_nam_model_inspector_tests
        PRIVATE tabletfx_nam_inspector)
    add_test(NAME tabletfx_nam_model_inspector_tests
        COMMAND tabletfx_nam_model_inspector_tests)

    add_executable(tabletfx_nam_model_library_tests
        tests/test_nam_model_library.cpp)
    target_compile_definitions(tabletfx_nam_model_library_tests PRIVATE
        TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")
    target_link_libraries(tabletfx_nam_model_library_tests
        PRIVATE tabletfx_nam_user_library)
    add_test(NAME tabletfx_nam_model_library_tests
        COMMAND tabletfx_nam_model_library_tests)

    add_test(NAME tabletfx_nam_model_library_pack_bench_smoke
        COMMAND tabletfx_nam_model_library_pack_bench --smoke)

    add_test(NAME tabletfx_cabinet_ir_library_bench_smoke
        COMMAND tabletfx_cabinet_ir_library_bench --smoke)

    add_executable(tabletfx_nam_model_library_preset_attachment_tests
        tests/test_nam_model_library_preset_attachment.cpp)
    target_compile_definitions(tabletfx_nam_model_library_preset_attachment_tests
        PRIVATE TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")
    target_link_libraries(tabletfx_nam_model_library_preset_attachment_tests
        PRIVATE tabletfx_nam_user_library)
    add_test(NAME tabletfx_nam_model_library_preset_attachment_tests
        COMMAND tabletfx_nam_model_library_preset_attachment_tests)

    add_executable(tabletfx_nam_model_runtime_tests
        tests/test_nam_model_runtime.cpp)
    target_compile_definitions(tabletfx_nam_model_runtime_tests PRIVATE
        TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")
    target_link_libraries(tabletfx_nam_model_runtime_tests
        PRIVATE tabletfx_nam_runtime tabletfx_core)
    add_test(NAME tabletfx_nam_model_runtime_tests
        COMMAND tabletfx_nam_model_runtime_tests)

    add_executable(tabletfx_wasapi_nam_model_route_tests
        tests/test_wasapi_nam_model_route.cpp)
    target_compile_definitions(tabletfx_wasapi_nam_model_route_tests PRIVATE
        TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")
    target_link_libraries(tabletfx_wasapi_nam_model_route_tests
        PRIVATE tabletfx_wasapi_live_processor)
    add_test(NAME tabletfx_wasapi_nam_model_route_tests
        COMMAND tabletfx_wasapi_nam_model_route_tests)

    add_executable(tabletfx_nam_post_processor_tests
        tests/test_nam_post_processor.cpp)
    target_link_libraries(tabletfx_nam_post_processor_tests
        PRIVATE tabletfx_nam_runtime tabletfx_core)
    add_test(NAME tabletfx_nam_post_processor_tests
        COMMAND tabletfx_nam_post_processor_tests)

    add_executable(tabletfx_essex_vibe_tests tests/test_essex_vibe.cpp)
    target_link_libraries(tabletfx_essex_vibe_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_essex_vibe_tests COMMAND tabletfx_essex_vibe_tests)

    add_executable(tabletfx_tests tests/test_dsp.cpp)
    target_link_libraries(tabletfx_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_tests COMMAND tabletfx_tests)

    add_executable(tabletfx_xr1_wow_flutter_tests tests/test_xr1_wow_flutter.cpp)
    target_link_libraries(tabletfx_xr1_wow_flutter_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_xr1_wow_flutter_tests COMMAND tabletfx_xr1_wow_flutter_tests)

    add_executable(tabletfx_mice_distortion_tests tests/test_mice_distortion.cpp)
    target_link_libraries(tabletfx_mice_distortion_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_mice_distortion_tests COMMAND tabletfx_mice_distortion_tests)

    add_executable(tabletfx_treble_booster_tests tests/test_treble_booster.cpp)
    target_link_libraries(tabletfx_treble_booster_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_treble_booster_tests COMMAND tabletfx_treble_booster_tests)

    add_executable(tabletfx_reel_distorted_tests tests/test_reel_distorted.cpp)
    target_link_libraries(tabletfx_reel_distorted_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_reel_distorted_tests COMMAND tabletfx_reel_distorted_tests)

    add_executable(tabletfx_brit_viceroy_tests tests/test_brit_viceroy.cpp)
    target_link_libraries(tabletfx_brit_viceroy_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_brit_viceroy_tests COMMAND tabletfx_brit_viceroy_tests)

    add_executable(tabletfx_twelve_string_doubler_tests tests/test_twelve_string_doubler.cpp)
    target_link_libraries(tabletfx_twelve_string_doubler_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_twelve_string_doubler_tests COMMAND tabletfx_twelve_string_doubler_tests)

    add_executable(tabletfx_audio_driven_synth_tests tests/test_audio_driven_synth.cpp)
    target_link_libraries(tabletfx_audio_driven_synth_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_audio_driven_synth_tests COMMAND tabletfx_audio_driven_synth_tests)

    add_executable(tabletfx_phase_invert_tests tests/test_phase_invert.cpp)
    target_link_libraries(tabletfx_phase_invert_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_phase_invert_tests COMMAND tabletfx_phase_invert_tests)

    add_executable(tabletfx_compressor_tests tests/test_compressor.cpp)
    target_link_libraries(tabletfx_compressor_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_compressor_tests COMMAND tabletfx_compressor_tests)

    add_executable(tabletfx_compressor_gain_reduction_tests
        tests/test_compressor_gain_reduction.cpp)
    target_link_libraries(tabletfx_compressor_gain_reduction_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_compressor_gain_reduction_tests
        COMMAND tabletfx_compressor_gain_reduction_tests)

    add_executable(tabletfx_three_band_eq_tests tests/test_three_band_eq.cpp)
    target_link_libraries(tabletfx_three_band_eq_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_three_band_eq_tests COMMAND tabletfx_three_band_eq_tests)

    add_executable(tabletfx_five_band_eq_tests tests/test_five_band_eq.cpp)
    target_link_libraries(tabletfx_five_band_eq_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_five_band_eq_tests COMMAND tabletfx_five_band_eq_tests)

    add_executable(tabletfx_stadium_seven_band_peq_tests
        tests/test_stadium_seven_band_peq.cpp)
    target_link_libraries(tabletfx_stadium_seven_band_peq_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_stadium_seven_band_peq_tests
        COMMAND tabletfx_stadium_seven_band_peq_tests)

    add_executable(tabletfx_xr1_global_eq_tests tests/test_xr1_global_eq.cpp)
    target_link_libraries(tabletfx_xr1_global_eq_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_xr1_global_eq_tests COMMAND tabletfx_xr1_global_eq_tests)

add_executable(tabletfx_prime_global_eq_tests tests/test_prime_global_eq.cpp)
target_link_libraries(tabletfx_prime_global_eq_tests PRIVATE tabletfx_core)
add_test(NAME tabletfx_prime_global_eq_tests COMMAND tabletfx_prime_global_eq_tests)

    add_executable(tabletfx_prime_rig_width_tests
        tests/test_prime_rig_width.cpp)
    target_link_libraries(tabletfx_prime_rig_width_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_prime_rig_width_tests
        COMMAND tabletfx_prime_rig_width_tests)

    add_executable(tabletfx_filter_tests tests/test_filters.cpp)
    target_link_libraries(tabletfx_filter_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_filter_tests COMMAND tabletfx_filter_tests)

    add_executable(tabletfx_pedal_compressor_tests tests/test_pedal_compressor.cpp)
    target_link_libraries(tabletfx_pedal_compressor_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_pedal_compressor_tests COMMAND tabletfx_pedal_compressor_tests)

    add_executable(tabletfx_optical_compressor_tests tests/test_optical_compressor.cpp)
    target_link_libraries(tabletfx_optical_compressor_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_optical_compressor_tests COMMAND tabletfx_optical_compressor_tests)

    add_executable(tabletfx_fet_compressor_tests tests/test_fet_compressor.cpp)
    target_link_libraries(tabletfx_fet_compressor_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_fet_compressor_tests COMMAND tabletfx_fet_compressor_tests)

    add_executable(tabletfx_guitar_graphic_eq_tests tests/test_guitar_graphic_eq.cpp)
    target_link_libraries(tabletfx_guitar_graphic_eq_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_guitar_graphic_eq_tests COMMAND tabletfx_guitar_graphic_eq_tests)

    add_executable(tabletfx_bass_graphic_eq_tests tests/test_bass_graphic_eq.cpp)
    target_link_libraries(tabletfx_bass_graphic_eq_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_bass_graphic_eq_tests COMMAND tabletfx_bass_graphic_eq_tests)

    add_executable(tabletfx_shelf_tilt_eq_tests tests/test_shelf_tilt_eq.cpp)
    target_link_libraries(tabletfx_shelf_tilt_eq_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_shelf_tilt_eq_tests COMMAND tabletfx_shelf_tilt_eq_tests)

    add_executable(tabletfx_noise_gate_tests tests/test_noise_gate.cpp)
    target_link_libraries(tabletfx_noise_gate_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_noise_gate_tests COMMAND tabletfx_noise_gate_tests)

    add_executable(tabletfx_fast_hard_gate_tests tests/test_fast_hard_gate.cpp)
    target_link_libraries(tabletfx_fast_hard_gate_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_fast_hard_gate_tests COMMAND tabletfx_fast_hard_gate_tests)

    add_executable(tabletfx_gate_expander_tests tests/test_gate_expander.cpp)
    target_link_libraries(tabletfx_gate_expander_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_gate_expander_tests COMMAND tabletfx_gate_expander_tests)

    add_executable(tabletfx_adaptive_noise_reducer_tests
        tests/test_adaptive_noise_reducer.cpp)
    target_link_libraries(tabletfx_adaptive_noise_reducer_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_adaptive_noise_reducer_tests
        COMMAND tabletfx_adaptive_noise_reducer_tests)

    add_executable(tabletfx_three_band_drive_tests
        tests/test_three_band_drive.cpp)
    target_link_libraries(tabletfx_three_band_drive_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_three_band_drive_tests
        COMMAND tabletfx_three_band_drive_tests)

    add_executable(tabletfx_plex_verb_tests tests/test_plex_verb.cpp)
    target_link_libraries(tabletfx_plex_verb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_plex_verb_tests COMMAND tabletfx_plex_verb_tests)

    add_executable(tabletfx_clean_boost_tests tests/test_clean_boost.cpp)
    target_link_libraries(tabletfx_clean_boost_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_clean_boost_tests COMMAND tabletfx_clean_boost_tests)

    add_executable(tabletfx_grunt_boost_tests tests/test_grunt_boost.cpp)
    target_link_libraries(tabletfx_grunt_boost_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_grunt_boost_tests COMMAND tabletfx_grunt_boost_tests)

    add_executable(tabletfx_chorus_tests tests/test_chorus.cpp)
    target_link_libraries(tabletfx_chorus_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_chorus_tests COMMAND tabletfx_chorus_tests)

    add_executable(tabletfx_tone_master_pro_3d_chorus_tests
        tests/test_tone_master_pro_3d_chorus.cpp)
    target_link_libraries(tabletfx_tone_master_pro_3d_chorus_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_tone_master_pro_3d_chorus_tests
        COMMAND tabletfx_tone_master_pro_3d_chorus_tests)

    add_executable(tabletfx_fractal_surround_delay_tests
        tests/test_fractal_surround_delay.cpp)
    target_link_libraries(tabletfx_fractal_surround_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_fractal_surround_delay_tests
        COMMAND tabletfx_fractal_surround_delay_tests)

    add_executable(tabletfx_dimension_chorus_tests tests/test_dimension_chorus.cpp)
    target_link_libraries(tabletfx_dimension_chorus_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_dimension_chorus_tests COMMAND tabletfx_dimension_chorus_tests)

    add_executable(tabletfx_triple_double_chorus_tests tests/test_triple_double_chorus.cpp)
    target_link_libraries(tabletfx_triple_double_chorus_tests PRIVATE tabletfx_core)
    # Keep assert-based regression checks active in Release test builds.
    target_compile_options(tabletfx_triple_double_chorus_tests PRIVATE
        $<$<CXX_COMPILER_ID:GNU,Clang,AppleClang>:-UNDEBUG>
        $<$<CXX_COMPILER_ID:MSVC>:/UNDEBUG>)
    add_test(NAME tabletfx_triple_double_chorus_tests COMMAND tabletfx_triple_double_chorus_tests)

    add_executable(tabletfx_four_band_resonator_tests tests/test_four_band_resonator.cpp)
    target_link_libraries(tabletfx_four_band_resonator_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_four_band_resonator_tests COMMAND tabletfx_four_band_resonator_tests)

    add_executable(tabletfx_resonator_tests tests/test_resonator.cpp)
    target_link_libraries(tabletfx_resonator_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_resonator_tests COMMAND tabletfx_resonator_tests)

    add_executable(tabletfx_ladder_filter_tests tests/test_ladder_filter.cpp)
    target_link_libraries(tabletfx_ladder_filter_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_ladder_filter_tests COMMAND tabletfx_ladder_filter_tests)

    add_executable(tabletfx_stereo_harmonic_tremolo_tests
        tests/test_stereo_harmonic_tremolo.cpp)
    target_link_libraries(tabletfx_stereo_harmonic_tremolo_tests PRIVATE tabletfx_core)
    target_compile_definitions(tabletfx_stereo_harmonic_tremolo_tests PRIVATE
        TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")
    add_test(NAME tabletfx_stereo_harmonic_tremolo_tests
        COMMAND tabletfx_stereo_harmonic_tremolo_tests)

    add_executable(tabletfx_ratchet_tests tests/test_ratchet.cpp)
    target_link_libraries(tabletfx_ratchet_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_ratchet_tests COMMAND tabletfx_ratchet_tests)

    add_executable(tabletfx_nonlinear_reverb_tests
        tests/test_nonlinear_reverb.cpp)
    target_link_libraries(tabletfx_nonlinear_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_nonlinear_reverb_tests
        COMMAND tabletfx_nonlinear_reverb_tests)
    add_executable(tabletfx_heliosphere_delay_tests
        tests/test_heliosphere_delay.cpp)
    target_link_libraries(tabletfx_heliosphere_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_heliosphere_delay_tests
        COMMAND tabletfx_heliosphere_delay_tests)
    add_executable(tabletfx_dynamic_bloom_tests tests/test_dynamic_bloom.cpp)
    target_link_libraries(tabletfx_dynamic_bloom_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_dynamic_bloom_tests COMMAND tabletfx_dynamic_bloom_tests)
    add_executable(tabletfx_crystal_echoes_tests tests/test_crystal_echoes.cpp)
    target_link_libraries(tabletfx_crystal_echoes_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_crystal_echoes_tests COMMAND tabletfx_crystal_echoes_tests)
    add_executable(tabletfx_crisscross_delay_tests tests/test_crisscross_delay.cpp)
    target_link_libraries(tabletfx_crisscross_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_crisscross_delay_tests COMMAND tabletfx_crisscross_delay_tests)
    add_executable(tabletfx_tesselator_delay_tests tests/test_tesselator_delay.cpp)
    target_link_libraries(tabletfx_tesselator_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_tesselator_delay_tests COMMAND tabletfx_tesselator_delay_tests)
    add_executable(tabletfx_reverse_reverb_tests tests/test_reverse_reverb.cpp)
    target_link_libraries(tabletfx_reverse_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_reverse_reverb_tests COMMAND tabletfx_reverse_reverb_tests)
    add_executable(tabletfx_barber_pole_phaser_tests tests/test_barber_pole_phaser.cpp)
    target_link_libraries(tabletfx_barber_pole_phaser_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_barber_pole_phaser_tests COMMAND tabletfx_barber_pole_phaser_tests)
    add_executable(tabletfx_acoustic_simulator_tests tests/test_acoustic_simulator.cpp)
    target_link_libraries(tabletfx_acoustic_simulator_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_acoustic_simulator_tests COMMAND tabletfx_acoustic_simulator_tests)

    add_executable(tabletfx_bass_attack_softener_tests tests/test_bass_attack_softener.cpp)
    target_link_libraries(tabletfx_bass_attack_softener_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_bass_attack_softener_tests COMMAND tabletfx_bass_attack_softener_tests)

    add_executable(tabletfx_pick_burst_tests tests/test_pick_burst.cpp)
    target_link_libraries(tabletfx_pick_burst_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_pick_burst_tests COMMAND tabletfx_pick_burst_tests)

    add_executable(tabletfx_porta_box424_tests tests/test_porta_box424.cpp)
    target_link_libraries(tabletfx_porta_box424_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_porta_box424_tests COMMAND tabletfx_porta_box424_tests)

    add_executable(tabletfx_studio_pan_delay_tests tests/test_studio_pan_delay.cpp)
    target_link_libraries(tabletfx_studio_pan_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_studio_pan_delay_tests COMMAND tabletfx_studio_pan_delay_tests)

    add_executable(tabletfx_diatonic_harmonizer_tests tests/test_diatonic_harmonizer.cpp)
    target_link_libraries(tabletfx_diatonic_harmonizer_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_diatonic_harmonizer_tests COMMAND tabletfx_diatonic_harmonizer_tests)

    add_executable(tabletfx_pitch_arpeggiator_tests tests/test_pitch_arpeggiator.cpp)
    target_link_libraries(tabletfx_pitch_arpeggiator_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_pitch_arpeggiator_tests COMMAND tabletfx_pitch_arpeggiator_tests)

    add_executable(tabletfx_mono_guitar_synth_tests tests/test_mono_guitar_synth.cpp)
    target_link_libraries(tabletfx_mono_guitar_synth_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_mono_guitar_synth_tests COMMAND tabletfx_mono_guitar_synth_tests)

    add_executable(tabletfx_note_generator_tests tests/test_note_generator.cpp)
    target_link_libraries(tabletfx_note_generator_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_note_generator_tests COMMAND tabletfx_note_generator_tests)

    add_executable(tabletfx_poly_detune_tests tests/test_poly_detune.cpp)
    target_link_libraries(tabletfx_poly_detune_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_poly_detune_tests COMMAND tabletfx_poly_detune_tests)

    add_executable(tabletfx_pedal_detune_tests tests/test_pedal_detune.cpp)
    target_link_libraries(tabletfx_pedal_detune_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_pedal_detune_tests COMMAND tabletfx_pedal_detune_tests)

    add_executable(tabletfx_fractal_three_voice_synth_tests
        tests/test_fractal_three_voice_synth.cpp)
    target_link_libraries(tabletfx_fractal_three_voice_synth_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_fractal_three_voice_synth_tests
        COMMAND tabletfx_fractal_three_voice_synth_tests)

    add_executable(tabletfx_euclidean_delay_tests tests/test_euclidean_delay.cpp)
    target_link_libraries(tabletfx_euclidean_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_euclidean_delay_tests COMMAND tabletfx_euclidean_delay_tests)

    add_executable(tabletfx_synth_texture_reverb_tests
        tests/test_synth_texture_reverb.cpp)
    target_link_libraries(tabletfx_synth_texture_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_synth_texture_reverb_tests
        COMMAND tabletfx_synth_texture_reverb_tests)

    add_executable(tabletfx_spectral_reverb_tests tests/test_spectral_reverb.cpp)
    target_link_libraries(tabletfx_spectral_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_spectral_reverb_tests
        COMMAND tabletfx_spectral_reverb_tests)

    add_executable(tabletfx_prime_drum_machine_tests
        tests/test_prime_drum_machine.cpp)
    target_link_libraries(tabletfx_prime_drum_machine_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_prime_drum_machine_tests
        COMMAND tabletfx_prime_drum_machine_tests)

    add_executable(tabletfx_enhancer_tests tests/test_enhancer.cpp)
    target_link_libraries(tabletfx_enhancer_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_enhancer_tests COMMAND tabletfx_enhancer_tests)

    add_executable(tabletfx_looper_tests tests/test_looper.cpp)
    target_link_libraries(tabletfx_looper_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_looper_tests COMMAND tabletfx_looper_tests)

    add_executable(tabletfx_phrase_looper_slots_tests
        tests/test_phrase_looper_slots.cpp)
    target_link_libraries(tabletfx_phrase_looper_slots_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_phrase_looper_slots_tests
        COMMAND tabletfx_phrase_looper_slots_tests)

    add_executable(tabletfx_glooper_tests tests/test_glooper.cpp)
    target_link_libraries(tabletfx_glooper_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_glooper_tests COMMAND tabletfx_glooper_tests)

    add_executable(tabletfx_loop_quantizer_tests tests/test_loop_quantizer.cpp)
    target_link_libraries(tabletfx_loop_quantizer_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_loop_quantizer_tests COMMAND tabletfx_loop_quantizer_tests)

    add_executable(tabletfx_deluxe_looper_tests tests/test_deluxe_looper.cpp)
    target_link_libraries(tabletfx_deluxe_looper_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_deluxe_looper_tests COMMAND tabletfx_deluxe_looper_tests)

    add_executable(tabletfx_pitch_feedback_delay_tests tests/test_pitch_feedback_delay.cpp)
    target_link_libraries(tabletfx_pitch_feedback_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_pitch_feedback_delay_tests COMMAND tabletfx_pitch_feedback_delay_tests)

    add_executable(tabletfx_feedback_generator_tests tests/test_feedback_generator.cpp)
    target_link_libraries(tabletfx_feedback_generator_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_feedback_generator_tests COMMAND tabletfx_feedback_generator_tests)

    add_executable(tabletfx_feedbacker_tests tests/test_feedbacker.cpp)
    target_link_libraries(tabletfx_feedbacker_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_feedbacker_tests COMMAND tabletfx_feedbacker_tests)

    add_executable(tabletfx_shimmer_reverb_tests tests/test_shimmer_reverb.cpp)
    target_link_libraries(tabletfx_shimmer_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_shimmer_reverb_tests COMMAND tabletfx_shimmer_reverb_tests)

    add_executable(tabletfx_shimmer_verb_tests tests/test_shimmer_verb.cpp)
    target_link_libraries(tabletfx_shimmer_verb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_shimmer_verb_tests COMMAND tabletfx_shimmer_verb_tests)

    add_executable(tabletfx_convolution_reverb_tests tests/test_convolution_reverb.cpp)
    target_link_libraries(tabletfx_convolution_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_convolution_reverb_tests COMMAND tabletfx_convolution_reverb_tests)

    add_executable(tabletfx_cabinet_ir_tests tests/test_cabinet_ir.cpp)
    target_link_libraries(tabletfx_cabinet_ir_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_cabinet_ir_tests COMMAND tabletfx_cabinet_ir_tests)

    add_executable(tabletfx_preset_graph_cabinet_ir_tests
        tests/test_preset_graph_cabinet_ir.cpp)
    target_link_libraries(tabletfx_preset_graph_cabinet_ir_tests
        PRIVATE tabletfx_core tabletfx_nam_runtime
                tabletfx_cabinet_ir_library)
    add_test(NAME tabletfx_preset_graph_cabinet_ir_tests
        COMMAND tabletfx_preset_graph_cabinet_ir_tests)

    add_executable(tabletfx_cabinet_ir_library_tests
        tests/test_cabinet_ir_library.cpp)
    target_link_libraries(tabletfx_cabinet_ir_library_tests
        PRIVATE tabletfx_cabinet_ir_library)
    add_test(NAME tabletfx_cabinet_ir_library_tests
        COMMAND tabletfx_cabinet_ir_library_tests)

    add_executable(tabletfx_cabinet_ir_preset_attachment_tests
        tests/test_cabinet_ir_preset_attachment.cpp)
    target_link_libraries(tabletfx_cabinet_ir_preset_attachment_tests
        PRIVATE tabletfx_nam_runtime tabletfx_cabinet_ir_library)
    add_test(NAME tabletfx_cabinet_ir_preset_attachment_tests
        COMMAND tabletfx_cabinet_ir_preset_attachment_tests)

    add_executable(tabletfx_octave_divider_tests tests/test_octave_divider.cpp)
    target_link_libraries(tabletfx_octave_divider_tests PRIVATE tabletfx_core)
    # Keep assert-based regression checks active in Release test builds.
    target_compile_options(tabletfx_octave_divider_tests PRIVATE
        $<$<CXX_COMPILER_ID:GNU,Clang,AppleClang>:-UNDEBUG>
        $<$<CXX_COMPILER_ID:MSVC>:/UNDEBUG>)
    add_test(NAME tabletfx_octave_divider_tests COMMAND tabletfx_octave_divider_tests)

    add_executable(tabletfx_double_take_tests tests/test_double_take.cpp)
    target_link_libraries(tabletfx_double_take_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_double_take_tests COMMAND tabletfx_double_take_tests)

    add_executable(tabletfx_eq5_graphic_tests tests/test_eq5_graphic.cpp)
    target_link_libraries(tabletfx_eq5_graphic_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_eq5_graphic_tests COMMAND tabletfx_eq5_graphic_tests)

    add_executable(tabletfx_optical_tremolo_tests tests/test_optical_tremolo.cpp)
    target_link_libraries(tabletfx_optical_tremolo_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_optical_tremolo_tests COMMAND tabletfx_optical_tremolo_tests)

    add_executable(tabletfx_fractal_bias_trem_tests tests/test_fractal_bias_trem.cpp)
    target_link_libraries(tabletfx_fractal_bias_trem_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_fractal_bias_trem_tests COMMAND tabletfx_fractal_bias_trem_tests)

    add_executable(tabletfx_grain_delay_tests tests/test_grain_delay.cpp)
    target_link_libraries(tabletfx_grain_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_grain_delay_tests COMMAND tabletfx_grain_delay_tests)

    add_executable(tabletfx_flanger_tests tests/test_flanger.cpp)
    target_link_libraries(tabletfx_flanger_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_flanger_tests COMMAND tabletfx_flanger_tests)

    add_executable(tabletfx_manual_thru_zero_flanger_tests
        tests/test_manual_thru_zero_flanger.cpp)
    target_link_libraries(tabletfx_manual_thru_zero_flanger_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_manual_thru_zero_flanger_tests
        COMMAND tabletfx_manual_thru_zero_flanger_tests)

    add_executable(tabletfx_octobot_tests tests/test_octobot.cpp)
    target_link_libraries(tabletfx_octobot_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_octobot_tests COMMAND tabletfx_octobot_tests)

    add_executable(tabletfx_octave_fuzz_tests tests/test_octave_fuzz.cpp)
    target_link_libraries(tabletfx_octave_fuzz_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_octave_fuzz_tests COMMAND tabletfx_octave_fuzz_tests)

    add_executable(tabletfx_rock_box_dist_tests tests/test_rock_box_dist.cpp)
    target_link_libraries(tabletfx_rock_box_dist_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_rock_box_dist_tests COMMAND tabletfx_rock_box_dist_tests)

    add_executable(tabletfx_greer_lightspeed_tests tests/test_greer_lightspeed.cpp)
    target_link_libraries(tabletfx_greer_lightspeed_tests
        PRIVATE tabletfx_core tabletfx_greer_lightspeed_goose_reference)
    add_test(NAME tabletfx_greer_lightspeed_tests
        COMMAND tabletfx_greer_lightspeed_tests)

    add_executable(tabletfx_rock_box_boost_tests tests/test_rock_box_boost.cpp)
    target_link_libraries(tabletfx_rock_box_boost_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_rock_box_boost_tests COMMAND tabletfx_rock_box_boost_tests)

    add_executable(tabletfx_stereo_panner_tests tests/test_stereo_panner.cpp)
    target_link_libraries(tabletfx_stereo_panner_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_stereo_panner_tests COMMAND tabletfx_stereo_panner_tests)

    add_executable(tabletfx_phaser_tests tests/test_phaser.cpp)
    target_link_libraries(tabletfx_phaser_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_phaser_tests COMMAND tabletfx_phaser_tests)

    add_executable(tabletfx_envelope_wah_tests tests/test_envelope_wah.cpp)
    target_link_libraries(tabletfx_envelope_wah_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_envelope_wah_tests COMMAND tabletfx_envelope_wah_tests)

    add_executable(tabletfx_mutant_filter_tests tests/test_mutant_filter.cpp)
    target_link_libraries(tabletfx_mutant_filter_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_mutant_filter_tests COMMAND tabletfx_mutant_filter_tests)

    add_executable(tabletfx_signal_controls_tests tests/test_signal_controls.cpp)
    target_link_libraries(tabletfx_signal_controls_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_signal_controls_tests COMMAND tabletfx_signal_controls_tests)

    add_executable(tabletfx_level_meter_tests tests/test_level_meter.cpp)
    target_link_libraries(tabletfx_level_meter_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_level_meter_tests COMMAND tabletfx_level_meter_tests)

    add_executable(tabletfx_channel_conversion_tests tests/test_channel_conversion.cpp)
    target_link_libraries(tabletfx_channel_conversion_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_channel_conversion_tests COMMAND tabletfx_channel_conversion_tests)

    add_executable(tabletfx_parallel_mixer_tests tests/test_parallel_mixer.cpp)
    target_link_libraries(tabletfx_parallel_mixer_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_parallel_mixer_tests COMMAND tabletfx_parallel_mixer_tests)

    add_executable(tabletfx_tuner_tests tests/test_tuner.cpp)
    target_link_libraries(tabletfx_tuner_tests PRIVATE tabletfx_core)
    target_compile_definitions(tabletfx_tuner_tests PRIVATE
        TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")
    add_test(NAME tabletfx_tuner_tests COMMAND tabletfx_tuner_tests)

    add_executable(tabletfx_poly_pitch_shifter_tests tests/test_poly_pitch_shifter.cpp)
    target_link_libraries(tabletfx_poly_pitch_shifter_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_poly_pitch_shifter_tests COMMAND tabletfx_poly_pitch_shifter_tests)

    add_executable(tabletfx_pre_pedal_pitch_engine_tests
        tests/test_pre_pedal_pitch_engine.cpp)
    target_link_libraries(tabletfx_pre_pedal_pitch_engine_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_pre_pedal_pitch_engine_tests
        COMMAND tabletfx_pre_pedal_pitch_engine_tests)

    add_executable(tabletfx_fractal_chromatic_harmonizer_tests
        tests/test_fractal_chromatic_harmonizer.cpp)
    target_link_libraries(tabletfx_fractal_chromatic_harmonizer_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_fractal_chromatic_harmonizer_tests
        COMMAND tabletfx_fractal_chromatic_harmonizer_tests)

    add_executable(tabletfx_fractal_chromatic_pitch_tests
        tests/test_fractal_chromatic_pitch.cpp)
    target_link_libraries(tabletfx_fractal_chromatic_pitch_tests PRIVATE tabletfx_core)
    # Keep assert-based regression checks active in Release test builds.
    target_compile_options(tabletfx_fractal_chromatic_pitch_tests PRIVATE
        $<$<CXX_COMPILER_ID:GNU,Clang,AppleClang>:-UNDEBUG>
        $<$<CXX_COMPILER_ID:MSVC>:/UNDEBUG>)
    add_test(NAME tabletfx_fractal_chromatic_pitch_tests
        COMMAND tabletfx_fractal_chromatic_pitch_tests)

    add_executable(tabletfx_fractal_diatonic_harmonizer_tests
        tests/test_fractal_diatonic_harmonizer.cpp)
    target_link_libraries(tabletfx_fractal_diatonic_harmonizer_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_fractal_diatonic_harmonizer_tests
        COMMAND tabletfx_fractal_diatonic_harmonizer_tests)

    add_executable(tabletfx_fractal_custom_shifter_tests
        tests/test_fractal_custom_shifter.cpp)
    target_link_libraries(tabletfx_fractal_custom_shifter_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_fractal_custom_shifter_tests
        COMMAND tabletfx_fractal_custom_shifter_tests)

    add_executable(tabletfx_chromatic_pitch_delay_tests tests/test_chromatic_pitch_delay.cpp)
    target_link_libraries(tabletfx_chromatic_pitch_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_chromatic_pitch_delay_tests COMMAND tabletfx_chromatic_pitch_delay_tests)

    add_executable(tabletfx_gain_tests tests/test_gain.cpp)
    target_link_libraries(tabletfx_gain_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_gain_tests COMMAND tabletfx_gain_tests)

    add_executable(tabletfx_peak_limiter_tests tests/test_peak_limiter.cpp)
    target_link_libraries(tabletfx_peak_limiter_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_peak_limiter_tests COMMAND tabletfx_peak_limiter_tests)

    add_executable(tabletfx_volume_pedal_tests tests/test_volume_pedal.cpp)
    target_link_libraries(tabletfx_volume_pedal_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_volume_pedal_tests COMMAND tabletfx_volume_pedal_tests)

    add_executable(tabletfx_volume_pan_tests tests/test_volume_pan.cpp)
    target_link_libraries(tabletfx_volume_pan_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_volume_pan_tests COMMAND tabletfx_volume_pan_tests)

    add_executable(tabletfx_stereo_filter_tests tests/test_stereo_filter.cpp)
    target_link_libraries(tabletfx_stereo_filter_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_stereo_filter_tests COMMAND tabletfx_stereo_filter_tests)

    add_executable(tabletfx_tremolo_tests tests/test_tremolo.cpp)
    target_link_libraries(tabletfx_tremolo_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_tremolo_tests COMMAND tabletfx_tremolo_tests)

    add_executable(tabletfx_step_tremolo_tests tests/test_step_tremolo.cpp)
    target_link_libraries(tabletfx_step_tremolo_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_step_tremolo_tests COMMAND tabletfx_step_tremolo_tests)

    add_executable(tabletfx_tone_master_tube_bias_tremolo_tests
        tests/test_tone_master_tube_bias_tremolo.cpp)
    target_link_libraries(tabletfx_tone_master_tube_bias_tremolo_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_tone_master_tube_bias_tremolo_tests
        COMMAND tabletfx_tone_master_tube_bias_tremolo_tests)

    add_executable(tabletfx_harmonic_tremolo_tests tests/test_harmonic_tremolo.cpp)
    target_link_libraries(tabletfx_harmonic_tremolo_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_harmonic_tremolo_tests COMMAND tabletfx_harmonic_tremolo_tests)

    add_executable(tabletfx_auto_swell_delay_tests tests/test_auto_swell_delay.cpp)
    target_link_libraries(tabletfx_auto_swell_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_auto_swell_delay_tests COMMAND tabletfx_auto_swell_delay_tests)

    add_executable(tabletfx_shuffling_looper_tests tests/test_shuffling_looper.cpp)
    target_link_libraries(tabletfx_shuffling_looper_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_shuffling_looper_tests COMMAND tabletfx_shuffling_looper_tests)

    add_executable(tabletfx_ten_tap_delay_tests tests/test_ten_tap_delay.cpp)
    target_link_libraries(tabletfx_ten_tap_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_ten_tap_delay_tests COMMAND tabletfx_ten_tap_delay_tests)

    add_executable(tabletfx_auto_pan_tests tests/test_auto_pan.cpp)
    target_link_libraries(tabletfx_auto_pan_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_auto_pan_tests COMMAND tabletfx_auto_pan_tests)

    add_executable(tabletfx_megatap_delay_tests tests/test_megatap_delay.cpp)
    target_link_libraries(tabletfx_megatap_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_megatap_delay_tests COMMAND tabletfx_megatap_delay_tests)

    add_executable(tabletfx_de_esser_tests tests/test_de_esser.cpp)
    target_link_libraries(tabletfx_de_esser_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_de_esser_tests COMMAND tabletfx_de_esser_tests)

    add_executable(tabletfx_pugilist_tests tests/test_pugilist.cpp)
    target_link_libraries(tabletfx_pugilist_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_pugilist_tests COMMAND tabletfx_pugilist_tests)

    add_executable(tabletfx_mercator_distortion_tests
        tests/test_mercator_distortion.cpp)
    target_link_libraries(tabletfx_mercator_distortion_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_mercator_distortion_tests
        COMMAND tabletfx_mercator_distortion_tests)

    add_executable(tabletfx_vibe_tests tests/test_vibe.cpp)
    target_link_libraries(tabletfx_vibe_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_vibe_tests COMMAND tabletfx_vibe_tests)

    add_executable(tabletfx_multi_delay_tests tests/test_multi_delay.cpp)
    target_link_libraries(tabletfx_multi_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_multi_delay_tests COMMAND tabletfx_multi_delay_tests)

    add_executable(tabletfx_plex_delay_tests tests/test_plex_delay.cpp)
    target_link_libraries(tabletfx_plex_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_plex_delay_tests COMMAND tabletfx_plex_delay_tests)

    add_executable(tabletfx_celestial_reverb_tests tests/test_celestial_reverb.cpp)
    target_link_libraries(tabletfx_celestial_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_celestial_reverb_tests COMMAND tabletfx_celestial_reverb_tests)

    add_executable(tabletfx_porta_preamp_tests tests/test_porta_preamp.cpp)
    target_link_libraries(tabletfx_porta_preamp_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_porta_preamp_tests COMMAND tabletfx_porta_preamp_tests)

    add_executable(tabletfx_pitch_sequence_tests tests/test_pitch_sequence.cpp)
    target_link_libraries(tabletfx_pitch_sequence_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_pitch_sequence_tests COMMAND tabletfx_pitch_sequence_tests)

    add_executable(tabletfx_poly_sustain_tests tests/test_poly_sustain.cpp)
    target_link_libraries(tabletfx_poly_sustain_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_poly_sustain_tests COMMAND tabletfx_poly_sustain_tests)

    add_executable(tabletfx_step_filter_delay_tests tests/test_step_filter_delay.cpp)
    target_link_libraries(tabletfx_step_filter_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_step_filter_delay_tests COMMAND tabletfx_step_filter_delay_tests)

    add_executable(tabletfx_vibrato_tests tests/test_vibrato.cpp)
    target_link_libraries(tabletfx_vibrato_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_vibrato_tests COMMAND tabletfx_vibrato_tests)

    add_executable(tabletfx_overdrive_tests tests/test_overdrive.cpp)
    target_link_libraries(tabletfx_overdrive_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_overdrive_tests COMMAND tabletfx_overdrive_tests)

    add_executable(tabletfx_mid_overdrive_tests tests/test_mid_overdrive.cpp)
    target_link_libraries(tabletfx_mid_overdrive_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_mid_overdrive_tests COMMAND tabletfx_mid_overdrive_tests)

    add_executable(tabletfx_high_gain_distortion_tests tests/test_high_gain_distortion.cpp)
    target_link_libraries(tabletfx_high_gain_distortion_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_high_gain_distortion_tests COMMAND tabletfx_high_gain_distortion_tests)

    add_executable(tabletfx_round_fuzz_tests tests/test_round_fuzz.cpp)
    target_link_libraries(tabletfx_round_fuzz_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_round_fuzz_tests COMMAND tabletfx_round_fuzz_tests)

    add_executable(tabletfx_muff_fuzz_tests tests/test_muff_fuzz.cpp)
    target_link_libraries(tabletfx_muff_fuzz_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_muff_fuzz_tests COMMAND tabletfx_muff_fuzz_tests)

    add_executable(tabletfx_delay_tests tests/test_delay.cpp)
    target_link_libraries(tabletfx_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_delay_tests COMMAND tabletfx_delay_tests)

    add_executable(tabletfx_room_reverb_tests tests/test_room_reverb.cpp)
    target_link_libraries(tabletfx_room_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_room_reverb_tests COMMAND tabletfx_room_reverb_tests)

    add_executable(tabletfx_hall_reverb_tests tests/test_hall_reverb.cpp)
    target_link_libraries(tabletfx_hall_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_hall_reverb_tests COMMAND tabletfx_hall_reverb_tests)

    add_executable(tabletfx_chamber_reverb_tests tests/test_chamber_reverb.cpp)
    target_link_libraries(tabletfx_chamber_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_chamber_reverb_tests
        COMMAND tabletfx_chamber_reverb_tests)

    add_executable(tabletfx_prime_eleven_reverb_tests
        tests/test_prime_eleven_reverb.cpp)
    target_link_libraries(tabletfx_prime_eleven_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_prime_eleven_reverb_tests
        COMMAND tabletfx_prime_eleven_reverb_tests)

    add_executable(tabletfx_prime_bbd_delay_tests tests/test_prime_bbd_delay.cpp)
    target_link_libraries(tabletfx_prime_bbd_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_prime_bbd_delay_tests COMMAND tabletfx_prime_bbd_delay_tests)

    add_executable(tabletfx_plate_reverb_tests tests/test_plate_reverb.cpp)
    target_link_libraries(tabletfx_plate_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_plate_reverb_tests COMMAND tabletfx_plate_reverb_tests)

    add_executable(tabletfx_dattorro_reverb_tests
        tests/test_dattorro_reverb.cpp src/effects/dattorro_reverb.cpp)
    target_include_directories(tabletfx_dattorro_reverb_tests
        PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/include")
    add_test(NAME tabletfx_dattorro_reverb_tests
        COMMAND tabletfx_dattorro_reverb_tests)

    add_executable(tabletfx_spring_reverb_tests tests/test_spring_reverb.cpp)
    target_link_libraries(tabletfx_spring_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_spring_reverb_tests COMMAND tabletfx_spring_reverb_tests)

    add_executable(tabletfx_cloud_reverb_tests tests/test_cloud_reverb.cpp)
    target_link_libraries(tabletfx_cloud_reverb_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_cloud_reverb_tests COMMAND tabletfx_cloud_reverb_tests)

    add_executable(tabletfx_tone_master_small_hall_tests
        tests/test_tone_master_small_hall.cpp)
    target_link_libraries(tabletfx_tone_master_small_hall_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_tone_master_small_hall_tests
        COMMAND tabletfx_tone_master_small_hall_tests)

    add_executable(tabletfx_tone_master_modulated_large_hall_tests
        tests/test_tone_master_modulated_large_hall.cpp)
    target_link_libraries(tabletfx_tone_master_modulated_large_hall_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_tone_master_modulated_large_hall_tests
        COMMAND tabletfx_tone_master_modulated_large_hall_tests)

    add_executable(tabletfx_auto_swell_tests tests/test_auto_swell.cpp)
    target_link_libraries(tabletfx_auto_swell_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_auto_swell_tests COMMAND tabletfx_auto_swell_tests)

    add_executable(tabletfx_rotary_speaker_tests tests/test_rotary_speaker.cpp)
    target_link_libraries(tabletfx_rotary_speaker_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_rotary_speaker_tests COMMAND tabletfx_rotary_speaker_tests)

    add_executable(tabletfx_vibratone_tests tests/test_vibratone.cpp)
    target_link_libraries(tabletfx_vibratone_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_vibratone_tests COMMAND tabletfx_vibratone_tests)

    add_executable(tabletfx_ring_modulator_tests tests/test_ring_modulator.cpp)
    target_link_libraries(tabletfx_ring_modulator_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_ring_modulator_tests COMMAND tabletfx_ring_modulator_tests)

    add_executable(tabletfx_am_ring_mod_tests tests/test_am_ring_mod.cpp)
    target_link_libraries(tabletfx_am_ring_mod_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_am_ring_mod_tests COMMAND tabletfx_am_ring_mod_tests)

    add_executable(tabletfx_pitch_ring_mod_tests tests/test_pitch_ring_mod.cpp)
    target_link_libraries(tabletfx_pitch_ring_mod_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_pitch_ring_mod_tests COMMAND tabletfx_pitch_ring_mod_tests)

    add_executable(tabletfx_tape_echo_tests tests/test_tape_echo.cpp)
    target_link_libraries(tabletfx_tape_echo_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_tape_echo_tests COMMAND tabletfx_tape_echo_tests)

    add_executable(tabletfx_rhythmic_slicer_tests tests/test_rhythmic_slicer.cpp)
    target_link_libraries(tabletfx_rhythmic_slicer_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_rhythmic_slicer_tests COMMAND tabletfx_rhythmic_slicer_tests)

    add_executable(tabletfx_step_filter_tests tests/test_step_filter.cpp)
    target_link_libraries(tabletfx_step_filter_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_step_filter_tests COMMAND tabletfx_step_filter_tests)

    add_executable(tabletfx_asheville_pattrn_tests tests/test_asheville_pattrn.cpp)
    target_link_libraries(tabletfx_asheville_pattrn_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_asheville_pattrn_tests COMMAND tabletfx_asheville_pattrn_tests)

    add_executable(tabletfx_notch_filter_tests tests/test_notch_filter.cpp)
    target_link_libraries(tabletfx_notch_filter_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_notch_filter_tests COMMAND tabletfx_notch_filter_tests)

    add_executable(tabletfx_formant_filter_tests tests/test_formant_filter.cpp)
    target_link_libraries(tabletfx_formant_filter_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_formant_filter_tests COMMAND tabletfx_formant_filter_tests)

    add_executable(tabletfx_harmonic_resonator_tests tests/test_harmonic_resonator.cpp)
    target_link_libraries(tabletfx_harmonic_resonator_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_harmonic_resonator_tests COMMAND tabletfx_harmonic_resonator_tests)

    add_executable(tabletfx_multiband_compressor_tests tests/test_multiband_compressor.cpp)
    target_link_libraries(tabletfx_multiband_compressor_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_multiband_compressor_tests COMMAND tabletfx_multiband_compressor_tests)

    add_executable(tabletfx_bit_crusher_tests tests/test_bit_crusher.cpp)
    target_link_libraries(tabletfx_bit_crusher_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_bit_crusher_tests COMMAND tabletfx_bit_crusher_tests)

    add_executable(tabletfx_reverse_delay_tests tests/test_reverse_delay.cpp)
    target_link_libraries(tabletfx_reverse_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_reverse_delay_tests COMMAND tabletfx_reverse_delay_tests)

    add_executable(tabletfx_ducking_delay_tests tests/test_ducking_delay.cpp)
    target_link_libraries(tabletfx_ducking_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_ducking_delay_tests COMMAND tabletfx_ducking_delay_tests)

    add_executable(tabletfx_modulated_delay_tests tests/test_modulated_delay.cpp)
    target_link_libraries(tabletfx_modulated_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_modulated_delay_tests COMMAND tabletfx_modulated_delay_tests)

    add_executable(tabletfx_filtered_delay_tests tests/test_filtered_delay.cpp)
    target_link_libraries(tabletfx_filtered_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_filtered_delay_tests COMMAND tabletfx_filtered_delay_tests)
    add_executable(tabletfx_resonant_delay_tests tests/test_resonant_delay.cpp)
    target_link_libraries(tabletfx_resonant_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_resonant_delay_tests COMMAND tabletfx_resonant_delay_tests)

add_executable(tabletfx_sweep_delay_tests
 tests/test_sweep_delay.cpp
 tests/support/sweep_delay_cpp_reference.cpp)
target_include_directories(tabletfx_sweep_delay_tests PRIVATE tests/support)
    target_link_libraries(tabletfx_sweep_delay_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_sweep_delay_tests COMMAND tabletfx_sweep_delay_tests)

add_executable(tabletfx_sweep_delay_goose_parity_tests
 tests/test_sweep_delay_goose_parity.cpp
 tests/support/sweep_delay_cpp_reference.cpp)
target_include_directories(tabletfx_sweep_delay_goose_parity_tests PRIVATE tests/support)
target_link_libraries(tabletfx_sweep_delay_goose_parity_tests PRIVATE tabletfx_core)
add_test(NAME tabletfx_sweep_delay_goose_parity_tests
 COMMAND tabletfx_sweep_delay_goose_parity_tests)

    add_executable(tabletfx_wasapi_period_selection_tests
        tests/test_wasapi_period_selection.cpp)
    target_include_directories(tabletfx_wasapi_period_selection_tests PRIVATE include)
    add_test(NAME tabletfx_wasapi_period_selection_tests
        COMMAND tabletfx_wasapi_period_selection_tests)

    add_test(NAME tabletfx_wasapi_live_effect_processor_tests
        COMMAND tabletfx_wasapi_live_processor_tests)
    add_test(NAME tabletfx_wasapi_session_recorder_tests
        COMMAND tabletfx_wasapi_session_recorder_tests)
    add_test(NAME tabletfx_wasapi_pre_pedal_pitch_engine_tests
        COMMAND tabletfx_wasapi_pre_pedal_pitch_engine_tests)
    add_test(NAME tabletfx_wasapi_diatonic_harmonizer_tests
        COMMAND tabletfx_wasapi_diatonic_harmonizer_tests)
    add_test(NAME tabletfx_wasapi_shelf_tilt_eq_tests
        COMMAND tabletfx_wasapi_shelf_tilt_eq_tests)
    add_test(NAME tabletfx_wasapi_rotary_speaker_tests
        COMMAND tabletfx_wasapi_rotary_speaker_tests)
    add_test(NAME tabletfx_wasapi_adt_spread_tests
        COMMAND tabletfx_wasapi_adt_spread_tests)
    add_test(NAME tabletfx_wasapi_three_band_drive_tests
        COMMAND tabletfx_wasapi_three_band_drive_tests)
    add_test(NAME tabletfx_wasapi_switch_continuity_tests
        COMMAND tabletfx_wasapi_live_processor_tests --switch-continuity-only)
    add_test(NAME tabletfx_wasapi_multi_delay_echo_drive_tests
        COMMAND tabletfx_wasapi_live_processor_tests --multi-delay-echo-drive-only)
    add_test(NAME tabletfx_wasapi_stadium_tap_chorus_tests
        COMMAND tabletfx_wasapi_stadium_tap_chorus_tests)
    add_test(NAME tabletfx_wasapi_tap_modulation_reset_tests
        COMMAND tabletfx_wasapi_tap_modulation_reset_tests)
    add_test(NAME tabletfx_wasapi_chorus_width_tests
        COMMAND tabletfx_wasapi_chorus_width_tests)
    add_test(NAME tabletfx_wasapi_treble_booster_tests
        COMMAND tabletfx_wasapi_treble_booster_tests)
    add_test(NAME tabletfx_wasapi_reel_distorted_tests
        COMMAND tabletfx_wasapi_reel_distorted_tests)
    add_test(NAME tabletfx_wasapi_brit_viceroy_tests
        COMMAND tabletfx_wasapi_brit_viceroy_tests)
    add_test(NAME tabletfx_wasapi_hall_dispersion_tests
        COMMAND tabletfx_wasapi_hall_dispersion_tests)
    add_test(NAME tabletfx_wasapi_room_reverb_size_tests
        COMMAND tabletfx_wasapi_room_reverb_size_tests)
    add_test(NAME tabletfx_wasapi_stereo_filter_random_lfo_tests
        COMMAND tabletfx_wasapi_stereo_filter_random_lfo_tests)
    add_test(NAME tabletfx_wasapi_fractal_three_voice_synth_tests
        COMMAND tabletfx_wasapi_fractal_three_voice_synth_tests)
    add_test(NAME tabletfx_wasapi_fractal_pitch_balance_tests
        COMMAND tabletfx_wasapi_live_processor_tests --fractal-pitch-balance-only)
    add_test(NAME tabletfx_wasapi_fractal_pitch_global_mix_route_tests
        COMMAND tabletfx_wasapi_live_processor_tests --fractal-pitch-global-mix-only)
    add_test(NAME tabletfx_wasapi_fractal_pitch_global_mix_parser_tests
        COMMAND tabletfx_wasapi_live_processor_tests --fractal-pitch-global-mix-parser-only)
    add_test(NAME tabletfx_wasapi_fractal_pitch_bypass_tests
        COMMAND tabletfx_wasapi_live_processor_tests --fractal-pitch-bypass-only)
    add_test(NAME tabletfx_wasapi_flanger_lfo_waveforms_tests
        COMMAND tabletfx_wasapi_live_processor_tests --flanger-lfo-waveforms-only)
    add_test(NAME tabletfx_wasapi_grunt_boost_tests
        COMMAND tabletfx_wasapi_live_processor_tests --grunt-boost-only)
    add_test(NAME tabletfx_wasapi_block_mix_tests
        COMMAND tabletfx_wasapi_live_processor_tests --block-mix-only)
    add_test(NAME tabletfx_wasapi_poly_pitch_shifter_tests
        COMMAND tabletfx_wasapi_live_processor_tests --poly-pitch-shifter-only)
    add_test(NAME tabletfx_wasapi_stereo_filter_tests
        COMMAND tabletfx_wasapi_live_processor_tests --stereo-filter-only)
    add_test(NAME tabletfx_wasapi_convolution_reverb_tests
        COMMAND tabletfx_wasapi_live_processor_tests --convolution-reverb-only)
    add_test(NAME tabletfx_wasapi_standard_delay_range_tests
        COMMAND tabletfx_wasapi_live_processor_tests --standard-delay-range-only)
    add_test(NAME tabletfx_wasapi_phrase_looper_tests
        COMMAND tabletfx_wasapi_live_processor_tests --phrase-looper-only)
    add_test(NAME tabletfx_wasapi_glooper_tests
        COMMAND tabletfx_wasapi_live_processor_tests --glooper-only)
    add_test(NAME tabletfx_wasapi_shuffling_looper_tests
        COMMAND tabletfx_wasapi_live_processor_tests --shuffling-looper-only)
    add_test(NAME tabletfx_wasapi_phrase_looper_double_tests
        COMMAND tabletfx_wasapi_live_processor_tests --phrase-looper-double-only)
    add_test(NAME tabletfx_wasapi_compressor_sidechain_tests
        COMMAND tabletfx_wasapi_live_processor_tests --compressor-sidechain-only)
    add_test(NAME tabletfx_wasapi_pedal_compressor_sidechain_tests
        COMMAND tabletfx_wasapi_live_processor_tests --pedal-compressor-sidechain-only)
    add_test(NAME tabletfx_wasapi_optical_compressor_sidechain_tests
        COMMAND tabletfx_wasapi_live_processor_tests --optical-compressor-sidechain-only)
    add_test(NAME tabletfx_wasapi_fet_compressor_sidechain_tests
        COMMAND tabletfx_wasapi_live_processor_tests --fet-compressor-sidechain-only)
    add_test(NAME tabletfx_wasapi_multiband_compressor_sidechain_tests
        COMMAND tabletfx_wasapi_live_processor_tests --multiband-compressor-sidechain-only)
    add_test(NAME tabletfx_wasapi_fast_hard_gate_sidechain_tests
        COMMAND tabletfx_wasapi_live_processor_tests --fast-hard-gate-sidechain-only)
    add_test(NAME tabletfx_wasapi_noise_gate_sidechain_tests
        COMMAND tabletfx_wasapi_live_processor_tests --noise-gate-sidechain-only)
    add_test(NAME tabletfx_wasapi_auto_swell_sidechain_tests
        COMMAND tabletfx_wasapi_live_processor_tests --auto-swell-sidechain-only)
    add_test(NAME tabletfx_wasapi_fractal_diatonic_guide_tests
        COMMAND tabletfx_wasapi_live_processor_tests --fractal-diatonic-guide-only)

    add_executable(tabletfx_wah_tests tests/test_wah.cpp)
    target_link_libraries(tabletfx_wah_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_wah_tests COMMAND tabletfx_wah_tests)

    add_executable(tabletfx_stereo_crossover_tests tests/test_stereo_crossover.cpp)
    target_link_libraries(tabletfx_stereo_crossover_tests PRIVATE tabletfx_core)
    add_test(NAME tabletfx_stereo_crossover_tests COMMAND tabletfx_stereo_crossover_tests)

    find_package(Python3 COMPONENTS Interpreter QUIET)
    if(Python3_Interpreter_FOUND)
        add_test(
            NAME tabletfx_offline_cli_test
            COMMAND ${Python3_EXECUTABLE} ${CMAKE_SOURCE_DIR}/scripts/test_offline_cli.py
                    --executable $<TARGET_FILE:tabletfx_offline>
        )
    endif()
endif()

if(WIN32)
    add_library(tabletfx_wasapi STATIC
        src/audio/wasapi_backend.cpp)
    target_include_directories(tabletfx_wasapi PUBLIC include)
    if(MSVC)
        target_compile_options(tabletfx_wasapi PRIVATE /W4 /permissive-)
    else()
        target_compile_options(tabletfx_wasapi PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow)
    endif()
    target_link_libraries(tabletfx_wasapi PRIVATE ole32 avrt uuid)

    add_executable(tabletfx_wasapi_compile tests/wasapi_compile.cpp)
    target_link_libraries(tabletfx_wasapi_compile PRIVATE tabletfx_wasapi)
    add_executable(tabletfx_windows_live_host apps/windows_live_host.cpp)
    target_link_libraries(tabletfx_windows_live_host
        PRIVATE tabletfx_wasapi_live_processor tabletfx_wasapi)
    add_executable(tabletfx_windows_preset_host
        apps/windows_preset_host.cpp
        apps/windows_midi_input.cpp)
    target_link_libraries(tabletfx_windows_preset_host
        PRIVATE tabletfx_wasapi_live_processor tabletfx_wasapi
                tabletfx_cabinet_ir_library tabletfx_nam_user_library winmm)
    if(MINGW)
        target_link_options(tabletfx_windows_preset_host PRIVATE
            -static -static-libgcc -static-libstdc++)
    endif()
    if(BUILD_TESTING)
        add_test(NAME tabletfx_wasapi_compile_test COMMAND tabletfx_wasapi_compile)
        if(Python3_Interpreter_FOUND)
            find_program(TABLETFX_WINE_EXECUTABLE NAMES wine)
            if(TABLETFX_WINE_EXECUTABLE)
                add_test(
                    NAME tabletfx_windows_preset_host_nam_library_cli_test
                    COMMAND ${Python3_EXECUTABLE}
                            ${CMAKE_SOURCE_DIR}/scripts/test_windows_preset_host.py)
                set_tests_properties(
                    tabletfx_windows_preset_host_nam_library_cli_test
                    PROPERTIES LABELS "windows;preset-host;nam-library")
            endif()
        endif()
    endif()
endif()

add_executable(tabletfx_fractal_multitap_global_mix_bench
    apps/fractal_multitap_global_mix_bench.cpp)
target_link_libraries(tabletfx_fractal_multitap_global_mix_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fractal_phaser_global_mix_bench
    apps/fractal_phaser_global_mix_bench.cpp)
target_link_libraries(tabletfx_fractal_phaser_global_mix_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fractal_chromatic_pitch_bench
    apps/fractal_chromatic_pitch_bench.cpp)
target_link_libraries(tabletfx_fractal_chromatic_pitch_bench PRIVATE tabletfx_core)

add_executable(tabletfx_fractal_global_mix_additional_bench
    apps/fractal_global_mix_additional_bench.cpp)
target_link_libraries(tabletfx_fractal_global_mix_additional_bench PRIVATE tabletfx_core)

add_executable(tabletfx_poly_sustain_bench apps/poly_sustain_bench.cpp)
target_link_libraries(tabletfx_poly_sustain_bench PRIVATE tabletfx_core)

add_executable(tabletfx_pre_pedal_pitch_engine_bench
    apps/pre_pedal_pitch_engine_bench.cpp)
target_link_libraries(tabletfx_pre_pedal_pitch_engine_bench PRIVATE tabletfx_core)

add_executable(tabletfx_lfo1_sync_bench apps/lfo1_sync_bench.cpp)
target_link_libraries(tabletfx_lfo1_sync_bench PRIVATE tabletfx_core)

include(cmake/LinuxJackHost.cmake)
include(cmake/AndroidOboeHost.cmake)
include(cmake/WasapiDiagnostics.cmake)
include(cmake/WindowsPresetHostSupport.cmake)
