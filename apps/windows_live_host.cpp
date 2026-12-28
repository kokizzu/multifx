#define WIN32_LEAN_AND_MEAN
#define NOMINMAX

#include <windows.h>

#include "tabletfx/audio/phrase_looper_slots.hpp"
#include "tabletfx/audio/wasapi_backend.hpp"
#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_live_host_options.hpp"
#include "tabletfx/audio/wasapi_session_recorder.hpp"
#include "tabletfx/audio/tap_tempo.hpp"
#include "windows_wasapi_diagnostics.hpp"
#include "tabletfx/wav.hpp"

#include <chrono>
#include <algorithm>
#include <csignal>
#include <cstdint>
#include <exception>
#include <filesystem>
#include <iomanip>
#include <iostream>
#include <string>
#include <string_view>
#include <thread>
#include <utility>
#include <vector>

namespace {

volatile std::sig_atomic_t stop_requested = 0;

void request_stop(int) noexcept {
    stop_requested = 1;
}

void print_usage(const char* executable) {
    std::cout << "Usage: " << executable
              << " [--effect clean-boost|grunt-boost-project-authored|treble-booster|reel-distorted|brit-viceroy|bass-attack-softener|peak-limiter|pedal-compressor|compressor|"
                 "optical-compressor|fet-compressor|multiband-compressor|audio-driven-synth|"
                 "prime-drum-machine|prime-drum-machine-count-in|"
                 "mono-guitar-synth|fractal-three-voice-synth|guitar-graphic-eq|shelf-tilt-eq|adt-spread|three-band-drive|greer-lightspeed|gate-expander|"
                 "adaptive-noise-reducer|fractal-chromatic-pitch|poly-pitch-shifter|"
                 "five-band-parametric-eq|flanger|manual-thru-zero-flanger|plate-reverb|"
                 "four-band-resonator|formant-filter|fractal-diatonic-harmonizer|diatonic-harmonizer|"
                 "multi-delay|room-reverb|hall-reverb|plex-delay|"
                 "rhythm-tap-delay|chorus|delay|step-tremolo|pitch-sequence|"
                 "stereo-harmonic-tremolo|mice-distortion|"
                 "tone-master-tube-bias-tremolo|stadium-feedbacker|"
                 "barber-pole-phaser|xr1-wow-flutter|tesselator-delay|"
                 "poly-sustain|prime-bbd-delay|studio-pan-delay|phrase-looper|glooper|noise-gate|fast-hard-gate|"
                 "convolution-reverb|shuffling-looper|nam-amp|rotary-speaker] [--convolution-ir IR.wav|aif|aiff]"
                 " [--nam-model MODEL.nam]"
                 " [--nam-input-compensation-db -24..24]"
                 " [--grunt-boost-db 0..20]"
                 " [--diatonic-harmonizer-interval -7..14]"
                 " [--treble-booster-cutoff-hz 200..1800]"
                 " [--treble-booster-boost-db 0..18]"
                 " [--treble-booster-level-db -24..12]"
                 " [--treble-booster-mix 0..1]"
                 " [--treble-booster-smoothing-ms 0..100]"
                 " [--reel-distorted-saturation 0..1]"
                 " [--reel-distorted-tape-speed 0..1]"
                 " [--reel-distorted-texture 0..1]"
                 " [--reel-distorted-low-cut-hz 0..300]"
                 " [--reel-distorted-high-cut 0..1]"
                 " [--reel-distorted-level-db -24..12]"
                 " [--brit-viceroy-gain 0..1]"
                 " [--brit-viceroy-diodes symmetric|asymmetric]"
                 " [--brit-viceroy-bass-db -12..12]"
                 " [--brit-viceroy-mid-db -12..12]"
                 " [--brit-viceroy-treble-db -12..12]"
                 " [--brit-viceroy-volume 0..1]"
                 " [--brit-viceroy-level-db -24..12]"
                 " [--bass-attack-softener-enabled on|off]"
                 " [--bass-attack-softener-sensitivity 0.25..4]"
                 " [--bass-attack-softener-softening 0..1]"
                 " [--bass-attack-softener-tone-hz 800..18000]"
                 " [--bass-attack-softener-mix 0..1]"
                 " [--bass-attack-softener-level-db -24..12]"
                 " [--bass-attack-softener-smoothing-ms 0..100]"
                 " [--pick-burst-enabled on|off]"
                 " [--pick-burst-threshold-db -48..-6]"
                 " [--pick-burst-decay-ms 80..1200]"
                 " [--pick-burst-power 0..1]"
                 " [--pick-burst-tone-hz 300..12000]"
                 " [--pick-burst-mix 0..1]"
                 " [--pick-burst-level-db -24..12]"
                 " [--rhythm-tap-input-gain-db -24..12]"
                 " [--rhythm-tap-balance-percent -100..100]"
                 " [--mono-guitar-synth-waveform sine|triangle|saw|pulse|square|pwm|organ|fm-keys|fm-bass|fm-bell|fm-four-operator]"
                 " [--mono-guitar-synth-fm-algorithm 1..12]"
                 " [--mono-guitar-synth-fm-index 0..4]"
                 " [--mono-guitar-synth-fm-opN-ratio 0.25..8]"
                 " [--mono-guitar-synth-fm-opN-level 0..1]"
                 " [--mono-guitar-synth-fm-opN-feedback 0..0.75]"
                 " [--mono-guitar-synth-arpeggiator on|off]"
                 " [--fractal-three-voice-synth-tracking-mode guitar|bass]"
                 " [--fractal-three-voice-synth-output-level-db -24..12]"
                 " [--fractal-three-voice-synth-mix 0..1]"
                 " [--fractal-three-voice-synth-balance -100..100]"
                 " [--fractal-three-voice-synth-global-mix on|off]"
                 " [--fractal-three-voice-synth-global-mix-offset-percentage-points -50..50]"
                 " [--fractal-three-voice-synth-bypass-mode thru|mute]"
                 " [--fractal-three-voice-synth-bypassed on|off]"
                 " [--fractal-three-voice-synth-voice-1..3-{waveform|tracking|frequency-hz|shift-semitones|tune-cents|duty-cycle|pan|filter-frequency-hz|filter-q|attack-ms|level} value]"
                 " [--lightspeed-drive 0..1] [--lightspeed-freq 0..1]"
                 " [--lightspeed-loudness-db -12..12]"
                 " [--lightspeed-smoothing-ms 0..100]"
                 " [--noise-reducer-frequency 50|60]"
                 " [--noise-reducer-strength 0..100]"
                 " [--noise-reducer-learn-below-dbfs -72..-12]"
                 " [--noise-reducer-quiet-hold-ms 50..2000]"
                 " [--fractal-chromatic-profile eco|balanced|high-quality]"
                 " [--fractal-chromatic-bypass-mode thru|mute-fx-in]"
                 " [--fractal-chromatic-pitch-bypassed on|off]"
                 " [--fractal-chromatic-low-cut-hz 0..20000]"
                 " [--fractal-chromatic-high-cut-hz 0..20000]"
                 " [--fractal-chromatic-kill-dry on|off]"
                 " [--fractal-chromatic-voice-mix 1..4 0..1]"
                 " [--fractal-chromatic-input-gain-db -24..12]"
                 " [--fractal-chromatic-balance-percent -100..100]"
                 " [--fractal-chromatic-block-level-db -24..12]"
                 " [--fractal-chromatic-global-mix on|off]"
                 " [--fractal-chromatic-global-mix-offset-pp -50..50]"
                 " [--fractal-chromatic-formant-correction on|off]"
                 " [--fractal-chromatic-formant-shift-semitones -12..12]"
                 " [--poly-pitch-target-semitones -24..24]"
                 " [--poly-pitch-position 0..1] [--poly-pitch-mix 0..1]"
                 " [--poly-pitch-level-db -24..12]"
                 " [--pre-pedal-pitch-mode off|transpose|octaver]"
                 " [--pre-pedal-pitch-semitones -24..24]"
                 " [--pre-pedal-pitch-{dry|down|up}-percent 0..100]"
                 " [--phrase-looper-high-pass-hz 0..20000]"
                 " [--phrase-looper-low-pass-hz 0..20000]"
                 " [--phrase-looper-half-speed|--phrase-looper-double-speed]"
                 " [--phrase-looper-doubler-level-db -50..0]"
                 " [--phrase-looper-load-slot 1..8]"
                 " [--phrase-looper-layer-slot 1..8 (repeat up to 4 times)]"
                 " [--phrase-looper-save-slot 1..8]"
                 " [--phrase-looper-slot-directory PATH]"
                 " [--glooper-pitch-shift-semitones -12..12]"
                 " [--shuffling-looper-slices 2..16]"
                 " [--shuffling-looper-sequence-length 1..32]"
                 " [--shuffling-looper-{shuffle|pitch-probability|reverse-probability|repeat-probability|smoothing|sequence-drift|playback} 0..1]"
                 " [--shuffling-looper-{low-cut-hz|high-cut-hz} 0|20..20000]"
                 " [--shuffling-looper-interval{1|2}-semitones -12..12]"
                 " [--shuffling-looper-quantize on|off]"
                 " [--shuffling-looper-tempo-bpm 40..300]"
                 " [--formant-filter-control-expression]"
                 " [--formant-filter-expression-position 0..1]"
                 " (startup software position only; no physical/MIDI input route)"
                 " [--stereo-filter-allpass-stages 1..12]"
                 " [--stereo-filter-allpass-feedback -0.95..0.95]"
                 " [--stereo-filter-allpass-lfo on|off]"
                 " [--stereo-filter-allpass-lfo-quantize-steps 0|2..32]"
                 " [--stereo-filter-allpass-lfo-rate-hz 0.05..20]"
                 " [--stereo-filter-allpass-frequency-hz 20..20000]"
                 " [--stereo-filter-allpass-mod-frequency-hz 20..20000]"
                 " [--stereo-filter-lfo on|off]"
                 " [--stereo-filter-lfo-shape sine|triangle|square|saw-up|saw-down|random|log|exponential|trapezoid|astable]"
                 " [--stereo-filter-lfo-beta 0..1 (project scale; Astable only)]"
                 " [--stereo-filter-lfo-rate-hz 0.05..20]"
                 " [--stereo-filter-frequency-hz 20..20000]"
                 " [--stereo-filter-mod-frequency-hz 20..20000]"
                 " [--stereo-filter-lfo-quantize-steps 0|2..32]"
                 " [--fractal-diatonic-guide-source internal|external-right]"
                 " (external-right requires one stereo capture endpoint: left=vocal/program, right=monophonic guitar root guide)"
                 " [--fractal-diatonic-learn on|off]"
                 " (external-right defaults Learn on; use off to keep the manual key)"
                 " [--compressor-sidechain-source block-input|external-right]"
                 " (external-right needs stereo capture: left=program, right=detector)"
                 " [--pedal-compressor-sidechain-source block-input|external-right]"
                 " (project-only external-right requires stereo capture: left=mono program, right=detector)"
                 " [--multiband-compressor-sidechain-source block-input|external-right]"
                 " [--multiband-cross-band-link-percent 0..100]"
                 " [--multiband-low-band-audio-high-pass (project 80 Hz)]"
                 " [--multiband-peak-maximize (project sample-peak, max +24 dB)]"
                 " [--multiband-{low|mid|high}-harmonic-mode clean|dist2|dist3 (project-authored, default clean)]"
                 " [--multiband-{low|mid|high}-threshold-db -60..0]"
                 " [--multiband-{low|mid|high}-ratio 1..20]"
                 " (external-right needs stereo capture: left=mono program, right=per-band detector)"
                 " [--gate-expander-sidechain-source block-input|external-right]"
                 " (external-right needs synchronized stereo capture: left=mono program, right=detector)"
                 " [--fast-hard-gate-sidechain-source block-input|external-right]"
                 " [--fast-hard-gate-threshold-db -120..0]"
                 " [--fast-hard-gate-floor-db -120..0]"
                 " [--fast-hard-gate-hysteresis-db 0..24]"
                 " [--fast-hard-gate-attack-ms 0.05..100]"
                 " [--fast-hard-gate-hold-ms 0..5000]"
                 " [--fast-hard-gate-release-ms 0.5..1000]"
                 " (external-right needs stereo capture: left=mono program, right=detector; output duplicates the program)"
                 " [--noise-gate-sidechain-source block-input|external-right]"
                 " [--noise-gate-threshold-db -120..0]"
                 " [--noise-gate-attenuation-db -96..0]"
                 " [--noise-gate-hysteresis-db 0..24]"
                 " [--noise-gate-attack-ms 0..2000]"
                 " [--noise-gate-hold-ms 0..5000]"
                 " [--noise-gate-release-ms 0..5000]"
                 " (external-right needs stereo capture: left=mono program, right=detector; output duplicates the program)"
                 " [--auto-swell-sidechain-source block-input|external-right]"
                 " (external-right needs synchronized stereo capture: left=mono program, right=swell detector)"
                 " [--lfo1-rate-hz 0.05..8]"
                 " [--block-mix-percent 0..100]"
                 " [--flanger-lfo-quantize-steps 0|2..16]"
                 " [--flanger-lfo-waveform sine|square|triangle|saw-up|saw-down]"
                 " [--manual-thru-zero-flanger-mode off|auto|manual]"
                 " [--manual-thru-zero-flanger-lfo1-sync on|off]"
                 " [--manual-thru-zero-flanger-lfo-waveform sine|triangle|square]"
                 " [--manual-thru-zero-flanger-lfo-high-cut-hz 1..50]"
                 " [--manual-thru-zero-flanger-lfo-rate-hz 0.05..8]"
                 " [--manual-thru-zero-flanger-tempo-sync on|off]"
                 " [--manual-thru-zero-flanger-tempo-bpm 20..300]"
                 " [--manual-thru-zero-flanger-tap-division whole|dotted-half|half|dotted-quarter|quarter|quarter-triplet|dotted-eighth|eighth|eighth-triplet|dotted-sixteenth|sixteenth|sixteenth-triplet|thirty-second|sixty-fourth]"
                 " [--plate-low-tone-db -12..12] [--plate-high-tone-db -12..12]"
                 " [--plate-low-damp-db -12..0]"
                 " [--four-band-resonator-output-level-db -24..12]"
                 " [--four-band-resonator-balance-percent -100..100]"
                 " [--four-band-resonator-enabled on|off]"
                 " [--four-band-resonator-bypass-mode thru|mute]"
                 " [--four-band-resonator-global-mix on|off]"
                 " [--four-band-resonator-global-mix-offset-pp -50..50]"
                 " [--multi-delay-low-cut-slope-db-oct 6|12|18|24|30|36]"
                 " [--multi-delay-topology parallel|series|diffusor|tap|tap-band|tape]"
                 " [--multi-delay-time-1-ms 1..2000]"
                 " [--multi-delay-time-2-ms 1..2000]"
                 " [--multi-delay-time-3-ms 1..2000]"
                 " [--multi-delay-time-4-ms 1..2000]"
                 " [--multi-delay-kill-dry on|off]"
                 " [--multi-delay-echo-drive on|off]"
                 " [--multi-delay-echo-drive-db 0..24]"
                 " [--room-reverb-diffuse-percent 0..90]"
                 " [--room-reverb-size-percent 50..100]"
                 " [--room-reverb-dispersion on|off]"
                 " [--hall-reverb-diffuse-percent 0..90]"
                 " [--hall-reverb-size-percent 50..150]"
                 " [--hall-reverb-low-eq-db -12..12]"
                 " [--hall-reverb-high-eq-db -12..12]"
                 " [--hall-reverb-dispersion on|off]"
                 " [--spring-reverb-wet-tone-db -12..12]"
                 " [--room-reverb-low-eq-db -12..12]"
                 " [--room-reverb-high-eq-db -12..12]"
                 " [--multi-delay-high-cut-slope-db-oct 6|12|18|24|30|36]"
                 " [--plex-delay-lfo-enabled on|off]"
                 " [--plex-delay-lfo-rate-hz 0.05..10]"
                 " [--plex-delay-lfo-depth-ms 0..8]"
                 " [--plex-delay-lfo-tempo-sync on|off]"
                 " [--plex-delay-lfo-division <note-division>]"
                 " [--plex-delay-tempo-bpm 20..300]"
                 " [--plex-delay-bypass-mode thru|mute-fx-in]"
                 " [--rhythm-tap-bypass-mode thru|mute-fx-in]"
                 " [--rhythm-tap-repeat-count 1..10]"
                 " [--rhythm-tap-time 1..10 interval-ms-or-divs]"
                 " [--rhythm-tap-quantize free|whole|half|quarter|eighth|sixteenth|thirty-second]"
                 " [--rhythm-tap-tempo-bpm 20..300]"
                 " [--rhythm-tap-feedback-percent 0..95]"
                 " [--rhythm-tap-mix 0..100]"
                 " [--rhythm-tap-global-mix on|off]"
                 " [--rhythm-tap-global-mix-offset-pp -50..50]"
                 " [--rhythm-tap-mono on|off]"
                 " [--delay-tempo-sync on|off] [--delay-tempo-bpm 20..300]"
                 " [--delay-time-ms 1..16000]"
                 " [--delay-stereo-wet-width-percent 0..200]"
                 " [--delay-tap-division <note-division>]"
                 " [--delay-repeat-filters on|off]"
                 " [--delay-low-cut-hz 20..1000] [--delay-high-cut-hz 2000..20000]"
                 " [--chorus-phase-reverse none|left|right|both]"
                 " [--chorus-lfo1-sync on|off]"
                 " [--chorus-lfo-phase-degrees 0..180]"
                 " [--chorus-right-delay-width-percent 0..100]"
                 " [--step-tremolo-rate-hz 0.05..20]"
                 " [--step-tremolo-depth 0..1] [--step-tremolo-count 1..16]"
                 " [--step-tremolo-level 1..16 0..1]..."
                 " [--step-tremolo-transition-ms 0..100]"
                 " [--pitch-sequence-run on|off] [--pitch-sequence-steps 1..16]"
                 " [--pitch-sequence-step 1..16 -12..12 pitch|glitch|freeze]..."
                 " [--pitch-sequence-time-mode free|sync]"
                 " [--pitch-sequence-division <note-division>]"
                 " [--pitch-sequence-free-step-ms 20..2000]"
                 " [--pitch-sequence-tempo-bpm 30..300]"
                 " [--pitch-sequence-glide-ms 0..250]"
                 " [--pitch-sequence-glitch-depth-semitones 0..12]"
                 " [--pitch-sequence-glitch-interval-ms 10..250]"
                 " [--pitch-sequence-freeze-window-ms 10..120]"
                 " [--pitch-sequence-mix-percent 0..100]"
                 " [--pitch-sequence-level-percent 0..200]"
                 " [--stereo-harmonic-tremolo-rate-hz 0.05..15]"
                 " [--stereo-harmonic-tremolo-depth 0..1]"
                 " [--stereo-harmonic-tremolo-crossover-hz 80..6000]"
                 " [--stereo-harmonic-tremolo-width 0..1]"
                 " [--stereo-harmonic-tremolo-mix 0..1]"
                 " [--stereo-harmonic-tremolo-smoothing-ms 0..100]"
                 " [--mice-distortion-distortion 0..1]"
                 " [--mice-distortion-filter 0..1]"
                 " [--mice-distortion-volume-db -24..12]"
                 " [--mice-distortion-mix 0..1]"
                 " [--mice-distortion-smoothing-ms 0..100]"
                 " [--tube-bias-speed-hz 0.05..20]"
                 " [--tube-bias-tempo-sync on|off]"
                 " [--tube-bias-tempo-bpm 30..300]"
                 " [--tube-bias-tap-division <note-division>]"
                 " [--tube-bias-intensity 0..1]"
                 " [--tube-bias-level-db -24..12]"
                 " [--feedbacker-enabled on|off]"
                 " [--feedbacker-type <supported-project-type>]"
                 " [--feedbacker-feedback-gain 0..1]"
                 " [--feedbacker-attack-ms 0..2000]"
                 " [--feedbacker-release-ms 0..5000]"
                 " [--feedbacker-dry-kill off|on|always]"
                 " [--feedbacker-dry-level 0..1]"
                 " [--feedbacker-silence-threshold-db -90..0]"
                 " [--feedbacker-onset-threshold-db -72..-6]"
                 " [--feedbacker-offset-threshold-db 0..36]"
                 " [--barber-pole-phaser-rate-hz 0.05..8]"
                 " [--barber-pole-phaser-tempo-sync on|off]"
                 " [--barber-pole-phaser-tempo-bpm 20..300]"
                 " [--barber-pole-phaser-tap-division <note-division>]"
                 " [--barber-pole-phaser-depth 0..1]"
                 " [--barber-pole-phaser-feedback 0..0.7]"
                 " [--barber-pole-phaser-manual 0..1]"
                 " [--barber-pole-phaser-filter-q 0.25..6]"
                 " [--barber-pole-phaser-direction up|down]"
                 " [--wow-flutter-wow-rate-hz 0.1..2]"
                 " [--wow-flutter-wow-depth-ms 0..1]"
                 " [--wow-flutter-flutter-rate-hz 2..12]"
                 " [--wow-flutter-flutter-depth-ms 0..0.5]"
                 " [--wow-flutter-mix 0..1]"
                 " [--wow-flutter-smoothing-ms 0..1000]"
                 " [--tesselator-first-ms 20..2000]"
                 " [--tesselator-last-ms 20..2000]"
                 " [--tesselator-steps 1..50]"
                 " [--tesselator-direction forward|reverse|forward-reverse]"
                 " [--tesselator-boomerang on|off]"
                 " [--tesselator-ramp speed|pitch]"
                 " [--tesselator-speed-percent 0..200]"
                 " [--tesselator-pitch-semitones -12..12]"
                 " [--tesselator-hp-filter-hz 20..20000]"
                 " [--tesselator-lp-filter-hz 20..20000]"
                 " [--tesselator-fx-level-db -60..12]"
                 " [--tesselator-level-db -60..12]"
                 " [--tesselator-operation normal|dry-kill|mute-all]"
                 " [--tesselator-transition-ms 0..20]"
                 " [--poly-sustain-interval-semitones -12..12]"
                 " [--poly-sustain-attack-ms 0..2000]"
                 " [--poly-sustain-decay-ms 0..10000]"
                 " [--poly-sustain-fx-level 0..1]"
                 " [--poly-sustain-level-db -24..12]"
                 " [--poly-sustain-operation normal|dry-kill|mute-all]"
                 " [--prime-bbd-mode classic|mod]"
                 " [--prime-bbd-delay-ms 1..2000]"
                 " [--prime-bbd-feedback 0..1] [--prime-bbd-mix 0..1]"
                 " [--studio-pan-delay-time-ms 30..2000]"
                 " [--studio-pan-delay-tempo-sync on|off]"
                 " [--studio-pan-delay-tempo-bpm 20..300]"
                 " [--studio-pan-delay-tap-division whole|dotted-half|half|dotted-quarter|quarter|quarter-triplet|dotted-eighth|eighth|eighth-triplet|dotted-sixteenth|sixteenth|sixteenth-triplet|dotted-thirty-second|thirty-second|dotted-sixty-fourth|sixty-fourth]"
                 " [--studio-pan-delay-feedback 0..0.9] [--studio-pan-delay-mix 0..1]"
                 " [--studio-pan-delay-low-cut-hz 0..20000]"
                 " [--studio-pan-delay-high-cut-hz 0..20000]"
                 " [--studio-pan-delay-mod-rate-hz 0.05..10]"
                 " [--studio-pan-delay-mod-depth-ms 0..10]"
                 " [--studio-pan-delay-mod-mode sine|triangle|random|triggered]"
                 " [--studio-pan-delay-spillover on|off]"
                 " [--studio-pan-delay-pan-rate-hz 0.05..20]"
                 " [--studio-pan-delay-pan-depth 0..1]"
                 " [--studio-pan-delay-pan-mode sine|triangle|envelope]"
                 " [--studio-pan-delay-bypass active|bypassed]"
                 " [--guitar-eq-layout 5|7|10]"
                 " [--guitar-eq-q-mode constant|variable]"
                 " [--guitar-eq-master-q 0.25..4]"
                 " [--guitar-eq-band 1..N gain-db]..."
                 " [--shelf-tilt-mode tone-tilt|low-shelf|high-shelf|tilt]"
                 " [--shelf-tilt-frequency-hz 20..20000] [--shelf-tilt-gain-db dB]"
                 " [--adt-spread-offset-ms -24..24] [--adt-spread-wobble-percent 0..100]"
                 " [--adt-spread-crossover-hz 32.5..520] [--adt-spread-mix-percent 0..100]"
                 " [--adt-spread-wobble on|off] [--adt-spread-crossover on|off]"
                 " [--adt-spread-diffuse on|off]"
                 " [--three-band-drive-low-mid-crossover-hz 40..1000]"
                 " [--three-band-drive-mid-high-crossover-hz 140..76800]"
                 " [--three-band-drive-mid-drive 0..4] [--three-band-drive-high-drive 0..4]"
                 " [--three-band-drive-mid-character soft|tube|grind|fuzz]"
                 " [--three-band-drive-high-character soft|tube|fizz]"
                 " [--three-band-drive-oversampling 1x|4x]"
                 " [--three-band-drive-{low,mid,high}-level-db -24..12]"
                 " [--three-band-drive-{low,mid,high}-{mute,solo} on|off]"
                 " [--five-band-eq-band-enabled 1..5 on|off]..."
                 " [--prime-drum-accent-select kick|snare|hi-hat|tom|crash]"
                 " [--prime-drum-one-shot on|off]"
                 " [--prime-drum-quantize on|off]"
                 " [--prime-drum-accent-volume 0..1]"
                 " [--prime-drum-fill-mode fixed|random|round-robin]"
                 " [--prime-drum-next-pattern-mode bridge|fill|fill-hold]"
                 " [--prime-drum-fill-mask 0..15]"
                 " [--prime-drum-fixed-fill 1..4]"
                 " [--output-eq-bypass on|off]"
                 " [--prime-rig-width 0..100]"
                 " [--output-eq-band 1-5 <type> <assignment> <gain-db>"
                 " <frequency-hz> <q> <bypassed|active>]...\n"
              << "Opens the default WASAPI capture/render endpoints in shared mode.\n"
              << "Default: peak-limiter (-1 dBFS ceiling, 80 ms release).\n"
              << "clean-boost is fixed at 0 dB and followed by the same safety limiter.\n"
              << "grunt-boost-project-authored accepts 0..20 dB and is followed by the same safety limiter.\n"
              << "phrase-looper reserves a four-second mono/stereo loop before audio starts; HP/LP cutoffs default Off. Press R to record, O to overdub, P to play, S to stop, D to double, H for Half Time, X for 2x playback speed, N for normal speed, and C to cut at the current forward playhead. Loop content is volatile and not saved.\n"
              << "glooper provides two project-authored lanes; select 1/2 then press R to record, P to play, S to stop, or C to clear. Pitch shift is shared across loop returns; active pitch adds wet-loop latency.\n"
              << "shuffling-looper reserves a four-second mono/stereo buffer before audio starts. Press R to record, E to finish recording and start sliced playback, P to replay, Z to randomize, S to stop, and C to clear. Parameter bounds/defaults are project-authored; no Line 6 DSP or control parity is claimed.\n"
              << "audio-driven-synth uses the default envelope filter/waveshaper, followed by the limiter.\n"
              << "prime-drum-machine adds the project-authored 120 BPM rhythm; "
                 "prime-drum-machine-count-in plays one bar before the pattern.\n"
              << "Prime Drum Machine accent controls are project-authored; hold "
                 "Space to play the selected accent. Quantize waits for the next "
                 "beat; release cuts it only when One-Shot is off.\n"
              << "Prime Drum Machine Fill Select is project-authored: hold F "
                 "to trigger a fill; choose fixed, random, or round-robin, an "
                 "enabled-fill mask (bit 0 is Fill 1), and fixed fill 1–4.\n"
              << "Prime Drum Machine Next Pattern is project-authored: hold N "
                 "with Bridge or Fill Hold to use the selected hold behavior; "
                 "a second tap within 350 ms requests the project Outro.\n"
              << "standard Delay and Studio Pan Delay tap tempo are project-authored: "
                 "press T twice or more; accepted taps are 20–300 BPM.\n"
              << "Pre-pedal Pitch is a separate project-authored float stage before the selected effect (after a selected input gate); default Off, Transpose defaults to +12 semitones, Octaver defaults to dry 100% / down 50% / up 0%. Press K to cycle Off / Transpose / Octaver; changes warm up and crossfade without stopping audio.\n"
              << "hall-reverb Diffuse is project-authored; its 72% default preserves "
                 "the prior 0.72 coefficient, with a 0..90% range.\n"
              << "hall-reverb Hall Size is project-authored: default 100%, range "
                 "50..150%, with 100% preserving the existing response. This is a "
                 "role-inspired control, not a Fender parameter or DSP claim.\n"
              << "mono-guitar-synth tracks a monophonic guitar input and adds a "
                 "generated synth voice; its arpeggiator defaults off.\n"
              << "fractal-three-voice-synth routes the existing project three-oscillator "
                 "monophonic guitar Synth; tracking, voices and Mix settings are "
                 "project-authored and do not claim Fractal settings, DSP or sound parity.\n"
              << "pitch-sequence uses the project-authored Pitch/Glitch/sample-loop "
                 "Freeze processor; its sequence defaults stopped, and all controls "
                 "are project settings, not Fender parameter or sound parity.\n"
              << "stereo-harmonic-tremolo uses the project-authored alternating-band "
                 "processor and its own defaults; CLI controls are not Fender values "
                 "or sound parity.\n"
              << "mice-distortion uses the project-authored soft-clip/filter stage; "
                 "all controls are project settings, not XR1/RAT values or parity.\n"
              << "tone-master-tube-bias-tremolo uses the project-authored tremolo "
                 "and settings, not Fender values, DSP, or sound parity.\n"
              << "stadium-feedbacker uses the project-authored monophonic feedback "
                 "oscillator and is bypassed unless --feedbacker-enabled on is set; "
                 "it is not Line 6 DSP or sound parity.\n"
              << "barber-pole-phaser uses the project-authored four-branch all-pass "
                 "sweep and project defaults; it is not Fractal DSP or sound parity.\n"
              << "xr1-wow-flutter uses the project-authored bounded wow/flutter "
                 "processor and defaults; it is not XR1 DSP or sound parity.\n"
              << "tesselator-delay uses the existing project-authored captured "
                 "sequence; it stays bypassed until Space is held and is not "
                 "Line 6 DSP or sound parity.\n"
              << "poly-sustain uses the existing project-authored hold; it "
                 "captures while bypassed, holds while Space is pressed, and "
                 "releases its decay tail when Space is released. Defaults and "
                 "numeric controls are project settings, not Line 6 parity.\n"
              << "prime-bbd-delay uses the existing project-authored Classic/Mod "
                 "delay with 350 ms, Feedback 0.35, and Mix 0.25 defaults. "
                 "Controls are project choices, not HeadRush or EHX settings "
                 "or sound parity.\n"
              << "greer-lightspeed uses project-authored Drive, Freq, and "
                 "Loudness mappings from the documented control roles; "
                 "defaults are Drive 0.25, Freq 0.5, Loudness 0 dB.\n"
              << "gate-expander uses project-authored Modern Expander defaults; "
                 "no Fractal DSP or sound parity is claimed.\n"
              << "adaptive-noise-reducer learns coherent 50/60 Hz components "
                 "during quiet input; defaults are 50 Hz, 75%, -36 dBFS, 250 ms. "
                 "Musical partials near mains harmonics can be affected.\n"
              << "fractal-chromatic-pitch uses the project STFT pitch shifter "
                 "(Balanced default, 5.333 ms reported wet latency at 48 kHz); "
                 "--fractal-chromatic-profile selects Eco (2.667 ms), Balanced "
                 "(5.333 ms), or High Quality (10.667 ms). High Quality has not "
                 "passed four-voice realtime deadline checks. Optional first-order "
                 "Low Cut and High Cut affect wet pitch voices only and default "
                 "off. Cutoffs use 0..20000 Hz, with 0 bypassing the filter. "
                 "Kill Dry defaults off; when on, it removes the direct signal "
                 "while preserving Mix-scaled wet output, with a 5 ms de-click "
                 "transition and no added fixed latency. "
                 "--fractal-chromatic-bypass-mode selects the project-authored "
                 "THRU or MUTE FX IN behavior; THRU is default and the exhaustive "
                 "Fractal Pitch mode list is unknown. Startup bypass is selected "
                 "with --fractal-chromatic-pitch-bypassed on|off. "
                 "Per-voice Mix defaults to 100% and blends each shifted voice "
                 "with its latency-aligned dry signal; changes ramp over 5 ms "
                 "without added latency. Select it with "
                 "--fractal-chromatic-voice-mix <1..4> <0..1>. "
                 "Project Formant Correction defaults off; Formant Shift defaults "
                 "0 semitones and spans -12..12, inactive unless Correction is on. "
                 "Input Gain defaults to 0 dB and spans the project-authored "
                 "-24..12 dB range; it affects pitch-voice input only, not dry "
                 "signal or internal Dual feedback returns. "
                 "Balance defaults to center and spans the project-authored "
                 "-100..100% range; it linearly attenuates the opposite stereo "
                 "output channel after the dry/wet mix and leaves mono unchanged. "
                 "The project-local Global Mix option defaults off and applies "
                 "a separately stored -50..50 percentage-point offset to base "
                 "Mix with 0..100% clamping; it is not a shared preset/global "
                 "assignment or Fractal mix-law parity. "
                 "These controls are project-authored and do not claim "
                 "Fractal algorithm or sound parity.\n"
              << "poly-pitch-shifter is a project-authored continuous polyphonic "
                 "pitch effect. Defaults: +12 semitones, heel position, fully wet, "
                 "0 dB level. Press Left/Right to change position by 2%.\n"
              << "manual-thru-zero-flanger is the project-authored through-zero "
                 "modulation effect. Tempo sync defaults off; project default "
                 "tempo/division are 120 BPM and quarter note. Example: select "
                 "mode auto, sync on, and set BPM/division. These controls do "
                 "not claim Fractal ranges or sound parity.\n"
              << "plate-reverb is the project-authored plate-style reverb. "
                 "Low Tone and High Tone apply to its wet path, default to 0 dB, "
                 "and accept -12..12 dB.\n"
              << "four-band-resonator exposes the project-authored four-band "
                 "resonator. Its Mix-page Level (-24..+12 dB), Balance "
                 "(-100..+100%), and optional additive Global Mix offset "
                 "(-50..+50 pp) default neutral/off; these controls do not "
                 "claim Fractal DSP or setting parity.\n"
              << "multi-delay uses the shared project Multi-Delay processor. "
                 "Low/High Cut Slope default to 6 dB/oct; select 6, 12, 18, "
                 "24, 30, or 36 with the corresponding options. Select its "
                 "project-authored Diffusor-like topology and four 1..2,000 ms "
                 "line times with the matching options. These are project "
                 "controls, not Fractal parameter or DSP parity.\n"
              << "room-reverb is the project-authored Room Reverb. Diffuse "
                 "defaults to 68% and accepts 0..90%; Low/High EQ default to "
                 "0 dB and accept -12..12 dB. These project settings do not "
                 "claim Tone Master Pro parameter, algorithm, or DSP parity.\n"
              << "hall-reverb is the project-authored Hall Reverb. Its Diffuse "
                 "control defaults to 72% (the prior 0.72 coefficient) and accepts "
                 "0..90%. Hall Size defaults to 100% and accepts 50..150%; this "
                 "does not claim Fender settings, DSP, or sound parity. Low-frequency "
                 "tail dispersion defaults Off; when enabled the project uses a "
                 "250 Hz split and fixed 4 ms wet low-band delay with a 20 ms ramp. "
                 "These are project values, not Fender settings.\n"
              << "plex-delay is the project-authored Fractal-family matrix delay. "
                 "Its delay-time LFO is off with zero depth by default; enable it "
                 "with a rate of 0.05..10 Hz and depth of 0..8 ms. Tempo sync "
                 "uses the project BPM and note division. These controls do not "
                 "claim Fractal settings or DSP parity.\n"
              << "rhythm-tap-delay is a project-authored selectable repeat-pattern delay. "
                 "Defaults are 4 repeats, 220 ms free intervals, 25% wet mix, and "
                 "25% whole-pattern feedback. Input gain defaults to 0 dB and accepts "
                 "-24..12 dB on the effect input only. Project Balance defaults centered "
                 "and accepts -100..100%; it attenuates the opposite stereo output side "
                 "after wet/dry mixing and leaves mono unchanged. Use --rhythm-tap-time N VALUE for "
                 "inter-repeat intervals; tempo/quantize are project controls and "
                 "Global Mix is an optional project-only additive offset, default Off/0 pp, "
                 "clamped to -50..+50 pp and then to 0..100% effective Mix. These "
                 "controls do not claim Fractal DSP, settings, or sound parity.\n"
              << "chorus phase reverse is project-authored wet-channel polarity control; "
                 "none is the default, with left, right, and both available. It does not "
                 "claim Fractal routing or sound parity.\n"
              << "guitar-graphic-eq provides 5, 7, or 10 fixed-center bands. "
                 "Band gains are -12..12 dB; Master Q is 0.25..4. "
                 "Variable-Q narrows low-gain cuts/boosts and widens stronger ones.\n"
              << "shelf-tilt-eq defaults to neutral Tone Tilt at 1 kHz / 0 dB; "
                 "Tone Tilt gain is limited to +/-6 dB and changes ramp over 20 ms. "
                 "Other project EQ modes use +/-12 dB and a sample-rate-capped "
                 "frequency.\n"
              << "rotary-speaker uses a project-authored wet Tone shelf, neutral "
                 "at 0 dB, adjustable from -12..12 dB with a 10 ms ramp via "
                 "--rotary-tone-db.\n"
              << "adt-spread uses the project Enhancer ADT mode with a 15 ms offset, "
                 "25% wobble, 130 Hz crossover, enabled crossover/diffusion, and "
                 "100% wet mix by default. It requires stereo output; all DSP state "
                 "is prepared before callbacks.\n"
              << "three-band-drive uses the project complementary low/mid/high "
                 "split and mid/high shaping. Crossovers default to 180/2500 Hz, "
                 "Soft voices, drives and levels default neutral, all bands "
                 "default active. Mid accepts Tube/Grind/Fuzz; High accepts "
                 "Tube/Fizz. Voice changes ramp for 10 ms. The core adds no "
                 "fixed audio-path latency; press B to toggle "
                 "with the standard 256-frame transition.\n"
              << "five-band-parametric-eq starts with five neutral, enabled bands. "
                 "Use --five-band-eq-band-enabled N on|off to choose startup state; "
                 "runtime controller changes use a 5 ms project crossfade.\n"
              << "Example: --effect guitar-graphic-eq --guitar-eq-layout 10 "
                 "--guitar-eq-q-mode variable --guitar-eq-master-q 1 "
                 "--guitar-eq-band 5 3\n"
              << "Example: --effect five-band-parametric-eq "
                 "--five-band-eq-band-enabled 3 off\n"
              << "Example: --effect mono-guitar-synth "
                 "--mono-guitar-synth-arpeggiator on\n"
              << "Example: --effect mono-guitar-synth "
                 "--mono-guitar-synth-waveform pwm\n"
              << "Example: --effect mono-guitar-synth "
                 "--mono-guitar-synth-waveform organ\n"
              << "Example: --effect mono-guitar-synth "
                 "--mono-guitar-synth-waveform fm-four-operator "
                 "--mono-guitar-synth-fm-algorithm 12 "
                 "--mono-guitar-synth-fm-index 1.5 "
                 "--mono-guitar-synth-fm-op4-feedback 0.2\n"
              << "Output EQ is separate from the selected effect and defaults bypassed. "
                 "Band types: peak, high-pass, low-pass, high-shelf, low-shelf; "
                 "assignments: stereo, left, right. Gain: -12..12 dB, frequency: "
                 "20..20000 Hz (also capped by the live sample rate), Q: 0.25..10.\n"
              << "Example: --output-eq-band 3 peak stereo 4 1000 0.707 active\n"
              << "Rig Width is project-authored: 0% sums stereo to mono; 100% passes stereo unchanged.\n"
              << "convolution-reverb loads WAV or uncompressed AIFF/AIF via "
                 "--convolution-ir; the Windows live route limits IRs to 2 seconds "
                 "and endpoint rates to 48 kHz. Ogg Opus remains browser-only.\n"
              << "The compressor effects display live project gain reduction in dB; "
                 "the readout excludes makeup/output level. Multiband shows the "
                 "maximum unmuted-band reduction.\n"
              << "Press Ctrl+C to stop.\n";
}

} // namespace

int main(int argc, char** argv) {
    using tabletfx::audio::WasapiBackend;
    using tabletfx::audio::WasapiConfig;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiSessionRecorder;
    using tabletfx::audio::WasapiSessionRecorderState;
    using tabletfx::audio::WasapiSessionRecordingCallbackContext;
    using tabletfx::audio::PhraseLooperSlots;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;
    using tabletfx::audio::TapTempoEstimator;
    using tabletfx::audio::TapTempoResult;

    if (argc == 2 && std::string_view(argv[1]) == "--help") {
        print_usage(argv[0]);
        return 0;
    }

    std::vector<std::string_view> arguments;
    arguments.reserve(static_cast<std::size_t>(argc > 1 ? argc - 1 : 0));
    for (int index = 1; index < argc; ++index) {
        arguments.emplace_back(argv[index]);
    }
    WasapiLiveHostOptions options;
    std::string option_error;
    if (!parse_wasapi_live_host_options(arguments, options, option_error)) {
        std::cerr << "Invalid live-host options: " << option_error << '\n';
        print_usage(argv[0]);
        return 2;
    }
    PhraseLooperSlots phrase_looper_slots(options.phrase_looper_slot_directory);

    tabletfx::AudioBuffer convolution_ir;
    if (options.selected_effect ==
        WasapiLiveEffectId::convolution_reverb) {
        try {
            convolution_ir = tabletfx::read_convolution_ir(
                options.convolution_ir_path);
        } catch (const std::exception& error) {
            std::cerr << "Could not load Convolution Reverb IR: "
                      << error.what() << '\n';
            return 1;
        }
    }

    WasapiLiveEffectProcessor processor(options.selected_effect,
                                        options.mono_guitar_synth,
                                        options.guitar_graphic_eq,
                                        options.greer_lightspeed,
                                        options.gate_expander,
                                        options.adaptive_noise_reducer,
                                        options.fractal_chromatic_pitch,
                                        options.five_band_parametric_eq,
                                        options.manual_thru_zero_flanger,
                                        options.prime_drum_machine,
                                        options.plate_reverb,
                                        options.four_band_resonator,
                                        options.multi_delay,
                                        options.room_reverb,
                                        options.plex_delay,
                                        options.four_band_resonator_enabled,
                                        options.rhythm_tap_delay,
                                        options.chorus,
                                        options.standard_delay,
                                        options.hall_reverb,
                                        options.prime_bbd_delay,
                                        options.spring_reverb);
    if (options.selected_effect == WasapiLiveEffectId::nam_amp &&
        !processor.configure_nam_model_path(
            options.nam_model_path, options.nam_input_compensation_db)) {
        std::cerr << "Could not select the supplied NAM model before WASAPI startup.\n";
        return 1;
    }
    if (!processor.configure_pre_pedal_pitch(options.pre_pedal_pitch)) {
        std::cerr << "Could not configure pre-pedal pitch before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect == WasapiLiveEffectId::shelf_tilt_eq &&
        !processor.configure_shelf_tilt_eq(options.shelf_tilt_eq)) {
        std::cerr << "Could not configure Shelf/Tilt EQ before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect == WasapiLiveEffectId::rotary_speaker &&
        !processor.configure_rotary_speaker(options.rotary_speaker)) {
        std::cerr << "Could not configure Rotary Speaker before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect == WasapiLiveEffectId::adt_spread &&
        !processor.configure_adt_spread(options.adt_spread)) {
        std::cerr << "Could not configure ADT Spread before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect == WasapiLiveEffectId::three_band_drive &&
        !processor.configure_three_band_drive(options.three_band_drive)) {
        std::cerr << "Could not configure Three-Band Drive before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect == WasapiLiveEffectId::treble_booster &&
        !processor.configure_treble_booster(options.treble_booster)) {
        std::cerr << "Could not configure Treble Booster before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect == WasapiLiveEffectId::reel_distorted &&
        !processor.configure_reel_distorted(options.reel_distorted)) {
        std::cerr << "Could not configure Reel Distorted before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect == WasapiLiveEffectId::brit_viceroy &&
        !processor.configure_brit_viceroy(options.brit_viceroy)) {
        std::cerr << "Could not configure Brit Viceroy before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect == WasapiLiveEffectId::bass_attack_softener &&
        !processor.configure_bass_attack_softener(
            options.bass_attack_softener,
            options.bass_attack_softener_enabled)) {
        std::cerr << "Could not configure Bass Attack Softener before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect == WasapiLiveEffectId::pick_burst &&
        !processor.configure_pick_burst(
            options.pick_burst, options.pick_burst_enabled)) {
        std::cerr << "Could not configure Pick Burst before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            WasapiLiveEffectId::fractal_three_voice_synth &&
        !processor.configure_fractal_three_voice_synth(
            options.fractal_three_voice_synth,
            options.fractal_three_voice_synth_bypassed)) {
        std::cerr << "Could not configure Fractal Three-Voice Synth before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            WasapiLiveEffectId::fractal_chromatic_pitch &&
        !processor.configure_fractal_chromatic_pitch_bypassed(
            options.fractal_chromatic_pitch_bypassed)) {
        std::cerr << "Could not configure Fractal Pitch startup bypass.\n";
        return 1;
    }
    if (options.selected_effect == WasapiLiveEffectId::flanger &&
        !processor.configure_flanger(options.flanger)) {
        std::cerr << "Could not configure generic Flanger.\n";
        return 1;
    }
    if (!processor.supported()) {
        std::cerr << "Could not prepare effect ID: "
                  << wasapi_live_effect_id(options.selected_effect) << '\n';
        return 1;
    }
    if (options.selected_effect ==
        WasapiLiveEffectId::convolution_reverb) {
        const auto ir_channels = convolution_ir.channels;
        const auto ir_sample_rate = convolution_ir.sample_rate;
        if (!processor.configure_convolution_reverb_ir(
                std::move(convolution_ir.interleaved), ir_channels,
                ir_sample_rate)) {
            std::cerr << "Could not prepare the Convolution Reverb IR; the "
                         "Windows live route accepts WAV or uncompressed "
                         "AIFF/AIF IRs up to 2 seconds and endpoint rates "
                         "up to 48 kHz.\n";
            return 1;
        }
    }
    if (!processor.configure_lfo1_rate_hz(options.lfo1_rate_hz)) {
        std::cerr << "Could not configure shared LFO1 rate before WASAPI startup.\n";
        return 1;
    }
    if (!processor.configure_block_mix_percent(options.block_mix_percent)) {
        std::cerr << "Could not configure block mix before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            WasapiLiveEffectId::grunt_boost_project_authored &&
        !processor.configure_grunt_boost(options.grunt_boost)) {
        std::cerr << "Could not configure Grunt Boost before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect == WasapiLiveEffectId::poly_pitch_shifter &&
        !processor.configure_poly_pitch_shifter(options.poly_pitch_shifter)) {
        std::cerr << "Could not configure Poly Pitch Shifter before WASAPI startup.\n";
        return 1;
    }
    if (!processor.configure_global_output_eq(options.output_eq)) {
        std::cerr << "Could not configure output EQ before WASAPI startup.\n";
        return 1;
    }
    if (!processor.configure_prime_rig_width(options.prime_rig_width_percent)) {
        std::cerr << "Could not configure Prime Rig Width before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::phrase_looper &&
        !processor.configure_phrase_looper(options.phrase_looper)) {
        std::cerr << "Could not configure Phrase Looper before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::glooper &&
        !processor.configure_glooper(options.glooper)) {
        std::cerr << "Could not configure Glooper before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::shuffling_looper &&
        !processor.configure_shuffling_looper(options.shuffling_looper)) {
        std::cerr << "Could not configure Shuffling Looper before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::formant_filter &&
        !processor.configure_formant_filter(options.formant_filter)) {
        std::cerr << "Could not configure Formant Filter before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::stereo_filter &&
        !processor.configure_stereo_filter(options.stereo_filter)) {
        std::cerr << "Could not configure Stereo Filter before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::gate_expander &&
        !processor.configure_gate_expander_external_sidechain(
            options.gate_expander_external_sidechain)) {
        std::cerr << "Could not configure Gate/Expander detector source before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::fast_hard_gate &&
        !processor.configure_fast_hard_gate(
            options.fast_hard_gate,
            options.fast_hard_gate_external_sidechain)) {
        std::cerr << "Could not configure Fast Hard Gate before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::noise_gate &&
        !processor.configure_noise_gate(
            options.noise_gate,
            options.noise_gate_external_sidechain)) {
        std::cerr << "Could not configure Noise Gate before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::auto_swell &&
        !processor.configure_auto_swell(
            options.auto_swell, options.auto_swell_external_sidechain)) {
        std::cerr << "Could not configure Auto Swell detector source before WASAPI startup.\n";
        return 1;
    }
    if (options.compressor_external_sidechain &&
        !processor.configure_compressor_external_sidechain(true)) {
        std::cerr << "Could not configure the Compressor external detector before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::pedal_compressor &&
        !processor.configure_pedal_compressor_external_sidechain(
            options.pedal_compressor_external_sidechain)) {
        std::cerr << "Could not configure Pedal Compressor detector source before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::optical_compressor &&
        !processor.configure_optical_compressor_external_sidechain(
            options.optical_compressor_external_sidechain)) {
        std::cerr << "Could not configure Optical Compressor detector source before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::fet_compressor &&
        !processor.configure_fet_compressor_external_sidechain(
            options.fet_compressor_external_sidechain)) {
        std::cerr << "Could not configure FET Compressor detector source before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::multiband_compressor &&
        (!processor.configure_multiband_compressor(
             options.multiband_compressor) ||
         !processor.configure_multiband_compressor_external_sidechain(
             options.multiband_compressor_external_sidechain))) {
        std::cerr << "Could not configure Multiband Compressor before WASAPI startup.\n";
        return 1;
    }
    if (options.fractal_diatonic_external_guide &&
        !processor.configure_fractal_diatonic_external_guide(true)) {
        std::cerr << "Could not configure the Fractal Diatonic external guide before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::fractal_diatonic_harmonizer &&
        !processor.configure_fractal_diatonic_harmonizer(
            options.fractal_diatonic_harmonizer)) {
        std::cerr << "Could not configure Fractal Diatonic Harmonizer before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::diatonic_harmonizer &&
        !processor.configure_diatonic_harmonizer(
            options.diatonic_harmonizer)) {
        std::cerr << "Could not configure Diatonic Harmonizer before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::step_tremolo &&
        !processor.configure_step_tremolo(options.step_tremolo)) {
        std::cerr << "Could not configure Step Tremolo before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::pitch_sequence &&
        !processor.configure_pitch_sequence(options.pitch_sequence)) {
        std::cerr << "Could not configure Pitch Sequence before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::stereo_harmonic_tremolo &&
        !processor.configure_stereo_harmonic_tremolo(
            options.stereo_harmonic_tremolo)) {
        std::cerr << "Could not configure Stereo Harmonic Tremolo before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::mice_distortion &&
        !processor.configure_mice_distortion(options.mice_distortion)) {
        std::cerr << "Could not configure Mice Distortion before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::tone_master_tube_bias_tremolo &&
        !processor.configure_tone_master_tube_bias_tremolo(
            options.tone_master_tube_bias_tremolo)) {
        std::cerr << "Could not configure Tube Bias Tremolo before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::stadium_feedbacker &&
        !processor.configure_stadium_feedbacker(
            options.stadium_feedbacker,
            options.stadium_feedbacker_enabled)) {
        std::cerr << "Could not configure Feedbacker before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::barber_pole_phaser &&
        !processor.configure_barber_pole_phaser(
            options.barber_pole_phaser)) {
        std::cerr << "Could not configure Barber Pole Phaser before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::xr1_wow_flutter &&
        !processor.configure_xr1_wow_flutter(options.xr1_wow_flutter)) {
        std::cerr << "Could not configure Wow Flutter before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::tesselator_delay &&
        !processor.configure_tesselator_delay(options.tesselator_delay)) {
        std::cerr << "Could not configure Tesselator Delay before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::poly_sustain &&
        !processor.configure_poly_sustain(options.poly_sustain)) {
        std::cerr << "Could not configure Poly Sustain before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::prime_bbd_delay &&
        !processor.configure_prime_bbd_delay(options.prime_bbd_delay)) {
        std::cerr << "Could not configure Prime BBD Delay before WASAPI startup.\n";
        return 1;
    }
    if (options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::studio_pan_delay &&
        !processor.configure_studio_pan_delay(options.studio_pan_delay)) {
        std::cerr << "Could not configure Studio Pan Delay before WASAPI startup.\n";
        return 1;
    }

    std::signal(SIGINT, request_stop);
    std::signal(SIGTERM, request_stop);

    WasapiSessionRecorder session_recorder;
    WasapiSessionRecordingCallbackContext recording_callback{
        &WasapiLiveEffectProcessor::process_callback, &processor,
        &session_recorder};
    WasapiBackend backend;
    WasapiConfig config;
    config.max_block_frames = WasapiLiveEffectProcessor::kMaxCallbackFrames;
    if (!backend.start(config,
                       &WasapiSessionRecordingCallbackContext::process_callback,
                       &recording_callback)) {
        const std::string error = backend.error_message();
        std::cerr << "Could not start WASAPI: "
                  << (error.empty() ? "unknown backend error" : error) << '\n';
        return 1;
    }

    const auto runtime = backend.runtime_info();
    std::cout << "Press F12 to print a privacy-safe local WASAPI diagnostics snapshot.\n";
    if (options.phrase_looper_load_slot != 0U) {
        const auto slot_channels = std::max(runtime.input_channels,
                                            runtime.output_channels);
        std::vector<float> samples;
        std::string slot_error;
        if (!phrase_looper_slots.load_samples(
                options.phrase_looper_load_slot, slot_channels,
                runtime.sample_rate_hz, samples, &slot_error) ||
            !processor.configure_phrase_looper_initial_loop(
                std::move(samples), slot_channels,
                runtime.sample_rate_hz)) {
            backend.stop();
            std::cerr << "Could not prepare Phrase Looper slot "
                      << options.phrase_looper_load_slot << ": "
                      << (slot_error.empty()
                              ? "the WAV does not match the prepared audio route"
                              : slot_error)
                      << '\n';
            return 1;
        }
    }
    for (std::size_t index = 0U;
         index < options.phrase_looper_layer_slot_count; ++index) {
        const unsigned slot = options.phrase_looper_layer_slots[index];
        const auto slot_channels = std::max(runtime.input_channels,
                                            runtime.output_channels);
        std::vector<float> samples;
        std::string slot_error;
        if (!phrase_looper_slots.load_samples(
                slot, slot_channels, runtime.sample_rate_hz, samples,
                &slot_error) ||
            !processor.configure_phrase_looper_initial_layer(
                slot, std::move(samples), slot_channels,
                runtime.sample_rate_hz)) {
            backend.stop();
            std::cerr << "Could not prepare Phrase Looper layer slot "
                      << slot << ": "
                      << (slot_error.empty()
                              ? "the WAV does not match the prepared audio route"
                              : slot_error)
                      << '\n';
            return 1;
        }
    }
    if (!processor.configure_runtime(runtime)) {
        backend.stop();
        std::cerr << "Unsupported WASAPI route or effect sample rate. The host "
                     "supports 8–192 kHz, mono or stereo endpoints, and callback "
                     "blocks up to 128 frames";
        if (options.selected_effect ==
            WasapiLiveEffectId::convolution_reverb) {
            std::cerr << "; Convolution Reverb requires endpoint rates up to "
                         "48 kHz and an IR no longer than 2 seconds";
        } else if (options.selected_effect ==
                   WasapiLiveEffectId::mono_guitar_synth) {
            std::cerr << "; mono-guitar-synth supports at most 96 kHz";
        } else if (options.selected_effect ==
                   WasapiLiveEffectId::fractal_three_voice_synth) {
            std::cerr << "; fractal-three-voice-synth supports at most 96 kHz";
        } else if (options.selected_effect ==
                   WasapiLiveEffectId::adt_spread) {
            std::cerr << "; adt-spread requires a stereo output endpoint";
        } else if (options.selected_effect ==
                   WasapiLiveEffectId::nam_amp) {
            std::cerr << "; NAM Amp requires a compatible model and 48 kHz endpoint rate";
        }
        std::cerr << ".\n";
        return 1;
    }

    const bool session_recording_available = session_recorder.configure_route(
        runtime.sample_rate_hz, runtime.input_channels,
        runtime.output_channels);
    if (session_recording_available) {
        std::cout << "Press F9 to start/stop paired dry + processed WAV recording "
                     "in ./multifx-recordings (48 kHz graph audio, PCM16).\n";
    } else {
        std::cerr << "Paired session recording is unavailable for this WASAPI route.\n";
    }

    std::cout << "WASAPI live host running: effect="
              << wasapi_live_effect_id(options.selected_effect)
              << ", rate=" << runtime.sample_rate_hz
              << " Hz, input=" << runtime.input_channels
              << " ch, output=" << runtime.output_channels
              << " ch, block-cap=" << runtime.max_block_frames
              << " frames, output_eq="
              << (options.output_eq.bypass ? "bypassed" : "active")
              << ", prime_rig_width=" << options.prime_rig_width_percent << "%";
    if (options.selected_effect ==
        WasapiLiveEffectId::grunt_boost_project_authored) {
        std::cout << ", gain_db=" << options.grunt_boost.gain_db;
    }
    if (options.selected_effect == WasapiLiveEffectId::treble_booster) {
        std::cout << ", cutoff_hz=" << options.treble_booster.cutoff_hz
                  << ", boost_db=" << options.treble_booster.boost_db
                  << ", level_db=" << options.treble_booster.level_db
                  << ", mix=" << options.treble_booster.mix
                  << ", smoothing_ms="
                  << options.treble_booster.smoothing_ms
                  << ", effect_state_bytes="
                  << processor.treble_booster_memory_bytes();
    }
    if (options.selected_effect == WasapiLiveEffectId::reel_distorted) {
        std::cout << ", saturation=" << options.reel_distorted.saturation
                  << ", tape_speed=" << options.reel_distorted.tape_speed
                  << ", texture=" << options.reel_distorted.texture
                  << ", low_cut_hz=" << options.reel_distorted.low_cut_hz
                  << ", high_cut=" << options.reel_distorted.high_cut
                  << ", level_db=" << options.reel_distorted.level_db
                  << ", effect_state_bytes="
                  << processor.reel_distorted_memory_bytes();
    }
    if (options.selected_effect == WasapiLiveEffectId::brit_viceroy) {
        std::cout << ", gain=" << options.brit_viceroy.gain
                  << ", diodes="
                  << (options.brit_viceroy.diodes ==
                          tabletfx::BritViceroyDiodeMode::symmetric
                          ? "symmetric" : "asymmetric")
                  << ", bass_db=" << options.brit_viceroy.bass_db
                  << ", mid_db=" << options.brit_viceroy.mid_db
                  << ", treble_db=" << options.brit_viceroy.treble_db
                  << ", volume=" << options.brit_viceroy.volume
                  << ", level_db=" << options.brit_viceroy.level_db
                  << ", effect_state_bytes="
                  << processor.brit_viceroy_memory_bytes();
    }
    if (options.selected_effect == WasapiLiveEffectId::bass_attack_softener) {
        std::cout << ", sensitivity="
                  << options.bass_attack_softener.sensitivity
                  << ", softening=" << options.bass_attack_softener.softening
                  << ", tone_hz=" << options.bass_attack_softener.tone_hz
                  << ", mix=" << options.bass_attack_softener.mix
                  << ", level_db=" << options.bass_attack_softener.level_db
                  << ", smoothing_ms="
                  << options.bass_attack_softener.smoothing_ms
                  << ", enabled="
                  << (options.bass_attack_softener_enabled ? "yes" : "no")
                  << ", effect_state_bytes="
                  << processor.bass_attack_softener_memory_bytes()
                  << ", fixed_latency_frames="
                  << processor.bass_attack_softener_fixed_latency_frames();
    }
    if (options.selected_effect == WasapiLiveEffectId::pick_burst) {
        std::cout << ", threshold_db=" << options.pick_burst.threshold_db
                  << ", decay_ms=" << options.pick_burst.decay_ms
                  << ", power=" << options.pick_burst.power
                  << ", tone_hz=" << options.pick_burst.tone_hz
                  << ", mix=" << options.pick_burst.mix
                  << ", level_db=" << options.pick_burst.level_db
                  << ", enabled="
                  << (options.pick_burst_enabled ? "yes" : "no")
                  << ", effect_state_bytes="
                  << processor.pick_burst_memory_bytes()
                  << ", fixed_latency_frames="
                  << processor.pick_burst_fixed_latency_frames();
    }
    if (options.selected_effect ==
        WasapiLiveEffectId::convolution_reverb) {
        std::cout << ", ir_frames="
                  << processor.convolution_reverb_impulse_frames()
                  << ", ir_memory_bytes="
                  << processor.convolution_reverb_memory_bytes();
    }
    if (options.selected_effect == WasapiLiveEffectId::nam_amp) {
        std::cout << ", model-memory-lower-bound-bytes="
                  << processor.nam_model_memory_bytes()
                  << " (excludes NAM Core activations/history and allocator overhead)";
    }
    if (options.selected_effect ==
        WasapiLiveEffectId::fractal_three_voice_synth) {
        std::cout << ", effect_state_bytes="
                  << processor.fractal_three_voice_synth_memory_bytes()
                  << ", tracking_mode="
                  << (options.fractal_three_voice_synth.tracking_mode ==
                              tabletfx::effects::FractalSynthTrackingMode::Bass
                          ? "bass"
                          : "guitar")
                  << ", mix=" << options.fractal_three_voice_synth.mix
                  << ", bypassed="
                  << (options.fractal_three_voice_synth_bypassed ? "yes" : "no")
                  << ", bypass_mode="
                  << (options.fractal_three_voice_synth.bypass_mode ==
                              tabletfx::effects::FractalSynthBypassMode::Mute
                          ? "mute"
                          : "thru");
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::mono_guitar_synth) {
        const auto waveform = [&]() noexcept -> std::string_view {
            using Waveform = tabletfx::effects::MonoGuitarSynthWaveform;
            switch (options.mono_guitar_synth.waveform) {
                case Waveform::Sine: return "sine";
                case Waveform::Triangle: return "triangle";
                case Waveform::Sawtooth: return "saw";
                case Waveform::Square: return "square";
                case Waveform::PulseWidthModulated: return "pwm";
                case Waveform::AdditiveOrgan: return "organ";
                case Waveform::FmKeys: return "fm-keys";
                case Waveform::FmBass: return "fm-bass";
                case Waveform::FmBell: return "fm-bell";
                case Waveform::FmFourOperator: return "fm-four-operator";
            }
            return "saw";
        }();
        std::cout << ", waveform=" << waveform << ", arpeggiator="
                  << (options.mono_guitar_synth.arpeggiator_enabled
                          ? "on"
                          : "off");
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::guitar_graphic_eq) {
        std::cout << ", layout="
                  << (options.guitar_graphic_eq.layout ==
                              tabletfx::GuitarGraphicEQLayout::FiveBand
                          ? "5-band"
                          : options.guitar_graphic_eq.layout ==
                                    tabletfx::GuitarGraphicEQLayout::TenBand
                                ? "10-band"
                                : "7-band")
                  << ", q-mode="
                  << (options.guitar_graphic_eq.bandwidth_mode ==
                              tabletfx::GuitarGraphicEQBandwidthMode::VariableQ
                          ? "variable"
                          : "constant")
                  << ", master-q=" << options.guitar_graphic_eq.master_q;
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::shelf_tilt_eq) {
        const auto& eq = options.shelf_tilt_eq;
        const char* mode = eq.mode == tabletfx::ShelfTiltMode::ToneTilt
            ? "tone-tilt"
            : eq.mode == tabletfx::ShelfTiltMode::LowShelf
                ? "low-shelf"
                : eq.mode == tabletfx::ShelfTiltMode::HighShelf
                    ? "high-shelf" : "tilt";
        std::cout << ", mode=" << mode
                  << ", pivot_hz=" << eq.frequency_hz
                  << ", gain_db=" << eq.gain_db
                  << ", effect_state_bytes="
                  << processor.shelf_tilt_eq_memory_bytes()
                  << " (project-authored DSP)";
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::adt_spread) {
        const auto& adt = options.adt_spread;
        std::cout << ", offset_ms=" << adt.offset_ms
                  << ", wobble=" << adt.wobble_percent << "%/"
                  << (adt.wobble_enabled ? "on" : "off")
                  << ", crossover_hz=" << adt.crossover_hz << "/"
                  << (adt.crossover_enabled ? "on" : "off")
                  << ", diffuse=" << (adt.diffuse_enabled ? "on" : "off")
                  << ", mix=" << adt.mix * 100.0F << "%"
                  << ", effect_state_bytes="
                  << processor.adt_spread_memory_bytes()
                  << " (project-authored DSP)";
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::three_band_drive) {
        const auto& drive = options.three_band_drive;
        std::cout << ", low/mid-hz=" << drive.low_mid_crossover_hz
                  << ", mid/high-hz=" << drive.mid_high_crossover_hz
                  << ", mid-drive=" << drive.mid_drive
                  << ", high-drive=" << drive.high_drive
                  << ", effect-state-bytes="
                  << processor.three_band_drive_memory_bytes()
                  << " (zero fixed latency; project-authored DSP)";
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::greer_lightspeed) {
        std::cout << ", drive=" << options.greer_lightspeed.drive
                  << ", freq=" << options.greer_lightspeed.freq
                  << ", loudness-db=" << options.greer_lightspeed.loudness_db
                  << ", smoothing-ms="
                  << options.greer_lightspeed.smoothing_ms;
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::manual_thru_zero_flanger) {
        const auto& flanger = options.manual_thru_zero_flanger;
        const char* mode = flanger.mode == tabletfx::ThruZeroMode::Off
            ? "off"
            : flanger.mode == tabletfx::ThruZeroMode::Auto ? "auto" : "manual";
        const char* waveform =
            flanger.lfo_waveform == tabletfx::ThruZeroLfoWaveform::Triangle
                ? "triangle"
                : flanger.lfo_waveform == tabletfx::ThruZeroLfoWaveform::Square
                    ? "square" : "sine";
        std::cout << ", mode=" << mode
                  << ", lfo_waveform=" << waveform
                  << ", lfo_high_cut_hz=" << flanger.lfo_high_cut_hz
                  << ", tempo_sync=" << (flanger.tempo_sync ? "on" : "off")
                  << ", tempo_bpm=" << flanger.tempo_bpm
                  << ", lfo_rate_hz=" << flanger.lfo_rate_hz
                  << ", lfo1_rate_hz=" << options.lfo1_rate_hz
                  << ", lfo1_sync=" << (flanger.lfo1_sync ? "on" : "off");
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::flanger) {
        const auto steps = options.flanger.lfo_quantize_steps;
        std::cout << ", lfo_quantize_steps="
                  << (steps == 0U ? "off" : std::to_string(steps));
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::chorus) {
        std::cout << ", lfo1_rate_hz=" << options.lfo1_rate_hz
                  << ", lfo1_sync="
                  << (options.chorus.lfo1_sync ? "on" : "off")
                  << ", lfo_phase_degrees="
                  << options.chorus.lfo_phase_degrees;
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::plex_delay) {
        const auto& delay = options.plex_delay;
        const char* bypass_mode =
            delay.bypass_mode == tabletfx::PlexDelayBypassMode::thru
                ? "thru" : "mute-fx-in";
        std::cout << ", delay_lfo="
                  << (delay.delay_lfo_enabled ? "on" : "off")
                  << ", rate_hz=" << delay.delay_lfo_rate_hz
                  << ", depth_ms=" << delay.delay_lfo_depth_ms
                  << ", tempo_sync="
                  << (delay.delay_lfo_tempo_sync ? "on" : "off")
                  << ", tempo_bpm=" << delay.tempo_bpm
                  << ", bypass_mode=" << bypass_mode
                  << " (project-authored choices)";
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::plate_reverb) {
        std::cout << ", low-damp-db=" << options.plate_reverb.low_damp_db
                  << ", low-tone-db=" << options.plate_reverb.low_tone_db
                  << ", high-tone-db=" << options.plate_reverb.high_tone_db;
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::room_reverb) {
        std::cout << ", diffuse-percent="
                  << options.room_reverb.diffuse_percent
                  << ", size-percent="
                  << options.room_reverb.room_size_percent
                  << ", low-eq-db=" << options.room_reverb.low_eq_db
                  << ", high-eq-db=" << options.room_reverb.high_eq_db
                  << ", dispersion="
                  << (options.room_reverb.dispersion_enabled ? "on" : "off")
                  << " (project-authored)";
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::hall_reverb) {
        std::cout << ", dispersion="
                  << (options.hall_reverb.dispersion_enabled ? "on" : "off")
                  << " (project-authored, 250 Hz split / 4 ms wet delay)";
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::four_band_resonator) {
        const auto& resonator = options.four_band_resonator;
        std::cout << ", enabled="
                  << (options.four_band_resonator_enabled ? "on" : "off")
                  << ", bypass-mode="
                  << (resonator.bypass_mode ==
                              tabletfx::FourBandResonatorBypassMode::Thru
                          ? "thru"
                          : "mute")
                  << ", output-level-db=" << resonator.output_level_db
                  << ", balance-percent=" << resonator.balance_percent
                  << ", global-mix="
                  << (resonator.global_mix_enabled ? "on" : "off")
                  << ", global-mix-offset-pp="
                  << resonator.global_mix_offset_percentage_points;
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::multi_delay) {
        std::string_view topology = "parallel";
        switch (options.multi_delay.topology) {
        case tabletfx::MultiDelayTopology::quad_parallel:
            topology = "parallel";
            break;
        case tabletfx::MultiDelayTopology::quad_series:
            topology = "series";
            break;
        case tabletfx::MultiDelayTopology::quad_diffusor:
            topology = "diffusor";
            break;
        case tabletfx::MultiDelayTopology::quad_tap:
            topology = "tap";
            break;
        case tabletfx::MultiDelayTopology::quad_tap_band:
            topology = "tap-band";
            break;
        case tabletfx::MultiDelayTopology::quad_tape:
            topology = "tape";
            break;
        }
        std::cout << ", low-cut-slope-db-oct="
                  << options.multi_delay.low_cut_slope_db_per_octave
                  << ", high-cut-slope-db-oct="
                  << options.multi_delay.high_cut_slope_db_per_octave
                  << ", topology=" << topology
                  << ", line-times-ms="
                  << options.multi_delay.time_ms[0] << '/'
                  << options.multi_delay.time_ms[1] << '/'
                  << options.multi_delay.time_ms[2] << '/'
                  << options.multi_delay.time_ms[3]
                  << ", echo-drive="
                  << (options.multi_delay.echo_drive_enabled ? "on" : "off")
                  << '@' << options.multi_delay.echo_drive_db << "dB";
    }
    const bool standard_delay_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::delay;
    const bool rhythm_tap_delay_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::rhythm_tap_delay;
    const bool nam_amp_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::nam_amp;
    const bool three_band_drive_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::three_band_drive;
    const bool bass_attack_softener_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::bass_attack_softener;
    const bool pick_burst_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::pick_burst;
    const bool tesselator_delay_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::tesselator_delay;
    const bool poly_sustain_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::poly_sustain;
    const bool poly_pitch_shifter_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::poly_pitch_shifter;
    const bool modulation_phase_reset_supported =
        processor.supports_modulation_phase_reset();
    const bool prime_bbd_delay_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::prime_bbd_delay;
    const bool studio_pan_delay_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::studio_pan_delay;
    const bool phrase_looper_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::phrase_looper;
    const bool glooper_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::glooper;
    const bool shuffling_looper_selected = options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::shuffling_looper;
    if (prime_bbd_delay_selected) {
        const auto& delay = options.prime_bbd_delay;
        std::cout << ", mode="
                  << (delay.mode == tabletfx::PrimeBbdDelayMode::classic
                          ? "classic" : "mod")
                  << ", delay-ms=" << delay.delay_ms
                  << ", feedback=" << delay.feedback
                  << ", mix=" << delay.mix
                  << ", effect-state-bytes="
                  << processor.prime_bbd_delay_memory_bytes()
                  << " (project-authored choices)";
    }
    if (studio_pan_delay_selected) {
        const auto& delay = options.studio_pan_delay;
        std::cout << ", time-ms=" << delay.delay_time_ms
                  << ", tempo-sync=" << (delay.tempo_sync ? "on" : "off")
                  << ", tempo-bpm=" << delay.tempo_bpm
                  << ", feedback=" << delay.feedback
                  << ", mix=" << delay.mix
                  << ", bypass=" << (delay.bypass ? "on" : "off")
                  << ", spillover=" << (delay.spillover ? "on" : "off")
                  << ", effect-state-bytes="
                  << processor.studio_pan_delay_memory_bytes()
                  << " (project-authored DSP; no Fender parity claim)";
    }
    if (rhythm_tap_delay_selected) {
        std::cout << ", bypass-mode="
                  << (options.rhythm_tap_delay.bypass_mode ==
                              tabletfx::RhythmTapBypassMode::thru
                          ? "thru"
                          : "mute-fx-in")
                  << " (project-authored choices)";
    }
    if (standard_delay_selected) {
        std::cout << ", delay_time_ms="
                  << processor.standard_delay_time_ms()
                  << ", effect-state-bytes="
                  << processor.standard_delay_memory_bytes()
                  << ", stereo-wet-width-percent="
                  << options.standard_delay.stereo_wet_width_percent
                  << ", tempo_sync="
                  << (options.standard_delay.tempo_sync ? "on" : "off")
                  << ", tempo_bpm=" << options.standard_delay.tempo_bpm
                  << ", repeat_filters="
                  << (options.standard_delay.repeat_filters_enabled ? "on" : "off")
                  << ", repeat_low_cut_hz="
                  << options.standard_delay.repeat_low_cut_hz
                  << ", repeat_high_cut_hz="
                  << options.standard_delay.repeat_high_cut_hz
                  << " (project-authored choices)";
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::fractal_chromatic_pitch) {
        const auto profile = options.fractal_chromatic_pitch.profile;
        const char* profile_name =
            profile == tabletfx::PolyPitchShifterProfile::EcoV1
                ? "eco"
            : profile == tabletfx::PolyPitchShifterProfile::HighQualityV1
                ? "high-quality"
                : "balanced";
        std::cout << ", pitch-profile=" << profile_name;
        std::cout << ", low-cut-hz="
                  << options.fractal_chromatic_pitch.low_cut_hz
                  << ", high-cut-hz="
                  << options.fractal_chromatic_pitch.high_cut_hz
                  << ", input-gain-db="
                  << options.fractal_chromatic_pitch.input_gain_db
                  << ", block-level-db="
                  << options.fractal_chromatic_pitch.block_level_db
                  << ", kill-dry="
                  << (options.fractal_chromatic_pitch.kill_dry ? "on" : "off")
                  << ", formant-correction="
                  << (options.fractal_chromatic_pitch.formant_correction_enabled
                          ? "on"
                          : "off")
                  << ", formant-shift-semitones="
                  << options.fractal_chromatic_pitch.formant_shift_semitones;
        for (std::size_t voice = 0U;
             voice < options.fractal_chromatic_pitch.voices.size(); ++voice) {
            std::cout << ", voice-" << (voice + 1U) << "-mix="
                      << options.fractal_chromatic_pitch.voices[voice].mix;
        }
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::poly_pitch_shifter) {
        std::cout << ", target-semitones="
                  << options.poly_pitch_shifter.target_semitones
                  << ", position-percent="
                  << options.poly_pitch_shifter.expression_position * 100.0F
                  << ", mix=" << options.poly_pitch_shifter.mix
                  << ", level-db=" << options.poly_pitch_shifter.level_db
                  << ", effect-state-bytes="
                  << processor.poly_pitch_shifter_memory_bytes()
                  << ", algorithmic-latency-ms="
                  << processor.poly_pitch_shifter_latency_ms()
                  << " (project-authored DSP)";
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::phrase_looper) {
        std::cout << ", high-pass-hz=" << options.phrase_looper.high_pass_hz
                  << ", low-pass-hz=" << options.phrase_looper.low_pass_hz
                  << ", doubler-level-db="
                  << options.phrase_looper.doubler_level_db
                  << ", effect-state-bytes="
                  << processor.phrase_looper_memory_bytes()
                  << " (project-authored choices)";
    }
    if (glooper_selected) {
        std::cout << ", shared-loop-pitch-semitones="
                  << options.glooper.pitch_shift_semitones
                  << ", effect-state-bytes=" << processor.glooper_memory_bytes()
                  << ", wet-loop-latency-frames="
                  << processor.glooper_algorithmic_latency_frames()
                  << " (project-authored settings)";
    }
    if (shuffling_looper_selected) {
        std::cout << ", slices=" << static_cast<unsigned>(
                          options.shuffling_looper.slices)
                  << ", sequence-length=" << static_cast<unsigned>(
                          options.shuffling_looper.sequence_length)
                  << ", playback=" << options.shuffling_looper.playback
                  << ", effect-state-bytes="
                  << processor.shuffling_looper_memory_bytes()
                  << ", algorithmic-latency-frames=0"
                  << " (project-authored settings)";
    }
    if (options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::five_band_parametric_eq) {
        std::cout << ", band-enabled=";
        for (std::size_t band = 0U;
             band < options.five_band_parametric_eq.bands.size(); ++band) {
            if (band != 0U) std::cout << ',';
            std::cout << (options.five_band_parametric_eq.bands[band].enabled
                              ? "on"
                              : "off");
        }
    }
    const bool prime_drum_machine_selected =
        options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::prime_drum_machine ||
        options.selected_effect ==
            tabletfx::audio::WasapiLiveEffectId::prime_drum_machine_count_in;
    const bool multiband_compressor_selected =
        options.selected_effect ==
        tabletfx::audio::WasapiLiveEffectId::multiband_compressor;
    const bool compressor_selected =
        options.selected_effect == tabletfx::audio::WasapiLiveEffectId::pedal_compressor ||
        options.selected_effect == tabletfx::audio::WasapiLiveEffectId::compressor ||
        options.selected_effect == tabletfx::audio::WasapiLiveEffectId::optical_compressor ||
        options.selected_effect == tabletfx::audio::WasapiLiveEffectId::fet_compressor ||
        multiband_compressor_selected;
    if (prime_drum_machine_selected) {
        const char* accent_name = "crash";
        switch (options.prime_drum_machine.accent_select) {
            case tabletfx::effects::DrumMachineAccent::kick:
                accent_name = "kick";
                break;
            case tabletfx::effects::DrumMachineAccent::snare:
                accent_name = "snare";
                break;
            case tabletfx::effects::DrumMachineAccent::hi_hat:
                accent_name = "hi-hat";
                break;
            case tabletfx::effects::DrumMachineAccent::tom:
                accent_name = "tom";
                break;
            case tabletfx::effects::DrumMachineAccent::crash:
                accent_name = "crash";
                break;
        }
        std::cout << ", accent=" << accent_name
                  << ", one-shot="
                  << (options.prime_drum_machine.accent_one_shot ? "on" : "off")
                  << ", quantize="
                  << (options.prime_drum_machine.accent_quantize ? "on" : "off")
                  << ", accent-volume="
                  << options.prime_drum_machine.accent_volume
                  << ", fill-mode=";
        switch (options.prime_drum_machine.fill_select) {
            case tabletfx::effects::DrumMachineFillSelect::round_robin:
                std::cout << "round-robin";
                break;
            case tabletfx::effects::DrumMachineFillSelect::random:
                std::cout << "random";
                break;
            case tabletfx::effects::DrumMachineFillSelect::fixed:
                std::cout << "fixed";
                break;
        }
        std::cout << ", fill-mask=0x" << std::hex
                  << static_cast<unsigned>(
                         options.prime_drum_machine.fill_enabled_mask)
                  << std::dec
                  << ", fixed-fill="
                  << (static_cast<unsigned>(
                          options.prime_drum_machine.fixed_fill_index) + 1U);
    }
    std::cout << ". Press Ctrl+C to stop.\n";
    std::cout << "Pre-pedal Pitch: "
              << (options.pre_pedal_pitch.mode ==
                          tabletfx::PrePedalPitchMode::Off
                      ? "Off"
                      : options.pre_pedal_pitch.mode ==
                                tabletfx::PrePedalPitchMode::Transpose
                            ? "Transpose"
                            : "Octaver")
              << "; press K to cycle Off / Transpose / Octaver.\n";

    bool accent_pressed = false;
    bool drum_mute_pressed = false;
    bool pre_pedal_pitch_key_pressed = false;
    bool rhythm_tap_bypass_key_pressed = false;
    bool rhythm_tap_delay_enabled = true;
    bool nam_amp_bypass_key_pressed = false;
    bool nam_amp_enabled = true;
    bool three_band_drive_bypass_key_pressed = false;
    bool three_band_drive_enabled = true;
    bool bass_attack_softener_bypass_key_pressed = false;
    bool bass_attack_softener_enabled =
        options.bass_attack_softener_enabled;
    bool pick_burst_bypass_key_pressed = false;
    bool pick_burst_enabled = options.pick_burst_enabled;
    bool tesselator_space_pressed = false;
    bool poly_sustain_space_pressed = false;
    bool poly_pitch_left_pressed = false;
    bool poly_pitch_right_pressed = false;
    float poly_pitch_position = options.poly_pitch_shifter.expression_position;
    auto poly_pitch_next_repeat = std::chrono::steady_clock::now();
    bool phrase_record_key_pressed = false;
    bool phrase_overdub_key_pressed = false;
    bool phrase_play_key_pressed = false;
    bool phrase_stop_key_pressed = false;
    bool phrase_double_key_pressed = false;
    bool phrase_cut_key_pressed = false;
    bool phrase_half_speed_key_pressed = false;
    bool phrase_double_speed_key_pressed = false;
    bool phrase_normal_speed_key_pressed = false;
    bool phrase_double_pending_reported = false;
    bool glooper_lane_one_key_pressed = false;
    bool glooper_lane_two_key_pressed = false;
    bool glooper_record_key_pressed = false;
    bool glooper_play_key_pressed = false;
    bool glooper_stop_key_pressed = false;
    bool glooper_clear_key_pressed = false;
    std::size_t glooper_selected_lane = 0U;
    bool shuffling_record_key_pressed = false;
    bool shuffling_finish_recording_key_pressed = false;
    bool shuffling_play_key_pressed = false;
    bool shuffling_randomize_key_pressed = false;
    bool shuffling_stop_key_pressed = false;
    bool shuffling_clear_key_pressed = false;
    bool fill_pressed = false;
    bool next_pattern_pressed = false;
    bool ignore_next_pattern_release = false;
    auto next_pattern_press_time = std::chrono::steady_clock::time_point::min();
    auto last_next_pattern_tap = std::chrono::steady_clock::time_point::min();
    auto next_compressor_meter_update = std::chrono::steady_clock::now();
    if (prime_drum_machine_selected) {
        std::cout << "Hold M to mute generated drums while the pattern continues.\n";
        std::cout << "Hold Space to trigger the Prime Drum Machine accent.\n";
        std::cout << "Press F to trigger the selected Prime Drum Machine fill.\n";
        std::cout << "Hold N for Next Pattern; release N to finish a project bridge.\n";
    }
    if (standard_delay_selected || studio_pan_delay_selected) {
        std::cout << "Press T to set Project Tempo for the selected delay; "
                     "this WASAPI host runs one effect at a time and uses "
                     "200–3,000 ms spacing and the median of up to four intervals.\n";
    }
    if (modulation_phase_reset_supported) {
        std::cout << "Press M to reset this effect's modulation phase at the next audio callback; this is separate from tap tempo.\n";
    }
    if (rhythm_tap_delay_selected) {
        std::cout << "Press B to toggle Rhythm Tap Delay; MUTE FX IN preserves series tails.\n";
    }
    if (three_band_drive_selected) {
        std::cout << "Three-Band Drive is active. Press B to bypass or re-enable with a 256-frame wet transition.\n";
    }
    if (bass_attack_softener_selected) {
        std::cout << "Bass Attack Softener is "
                  << (options.bass_attack_softener_enabled
                          ? "active"
                          : "bypassed by default")
                  << ". Press B to toggle with a 256-frame wet transition.\n";
    }
    if (pick_burst_selected) {
        std::cout << "Pick Burst is "
                  << (options.pick_burst_enabled
                          ? "active"
                          : "bypassed by default")
                  << ". Press B to toggle with a 256-frame wet transition.\n";
    }
    if (tesselator_delay_selected) {
        std::cout << "Tesselator Delay is bypassed by default. Hold Space to play the captured sequence; release to return to live input.\n";
    }
    if (poly_sustain_selected) {
        std::cout << "Poly Sustain captures while bypassed. Hold Space to sustain the captured chord; release Space to start its decay tail.\n";
    }
    if (poly_pitch_shifter_selected) {
        std::cout << "Poly Pitch Shifter: press or hold Left/Right to sweep expression position; changes apply at the next audio callback.\n";
    }
    if (nam_amp_selected) {
        std::cout << "NAM Amp is active. Press B to bypass or re-enable with a 256-frame wet transition; bypass keeps the recurrent model running for seamless re-enable.\n";
    }
    if (prime_bbd_delay_selected) {
        std::cout << "Prime BBD Delay is active with project-authored settings; no live reconfiguration is supported.\n";
    }
    if (phrase_looper_selected) {
        std::cout << "Press R to record, O to overdub, P to play, S to stop, D to double, and C to cut at the current forward playhead.\n";
        if (options.phrase_looper_load_slot != 0U) {
            std::cout << "Loaded local WAV slot "
                      << options.phrase_looper_load_slot << ".\n";
        }
        if (options.phrase_looper_layer_slot_count != 0U) {
            std::cout << "Loaded " << options.phrase_looper_layer_slot_count
                      << " local WAV layer slot(s):";
            for (std::size_t index = 0U;
                 index < options.phrase_looper_layer_slot_count; ++index) {
                std::cout << (index == 0U ? " " : ", ")
                          << options.phrase_looper_layer_slots[index];
            }
            std::cout << ". Press P to play them together.\n";
        }
        if (options.phrase_looper_save_slot != 0U) {
            std::cout << "Slot " << options.phrase_looper_save_slot
                      << " will be saved after the WASAPI backend stops.\n";
        }
    }
    if (glooper_selected) {
        std::cout << "Glooper pitch is shared across both loop returns; live dry guitar stays immediate.\n"
                     "Select lane 1/2, then press R to record, P to play, S to stop, or C to clear.\n";
    }
    if (shuffling_looper_selected) {
        std::cout << "Press R to record, E to finish recording and start sliced playback, P to replay, Z to randomize, S to stop, or C to clear. The four-second loop buffer is volatile.\n";
    }

    TapTempoEstimator delay_tap_estimator;
    bool delay_tap_key_pressed = false;
    bool modulation_phase_reset_key_pressed = false;
    bool wasapi_diagnostics_key_pressed = false;
    bool session_record_key_pressed = false;
    bool session_recording_completion_reported = false;

    while (stop_requested == 0 && backend.running() &&
           !processor.callback_failed()) {
        const bool current_session_record_key_pressed =
            (GetAsyncKeyState(VK_F9) & 0x8000) != 0;
        if (session_recording_available && current_session_record_key_pressed &&
            !session_record_key_pressed) {
            const auto recorder_state = session_recorder.state();
            if (recorder_state == WasapiSessionRecorderState::recording) {
                if (session_recorder.request_stop()) {
                    std::cout << "Paired recording stop queued.\n";
                }
            } else if (recorder_state == WasapiSessionRecorderState::ready ||
                       recorder_state == WasapiSessionRecorderState::complete) {
                std::string recording_error;
                if (session_recorder.start_recording(
                        "multifx-recordings", recording_error)) {
                    session_recording_completion_reported = false;
                    std::cout << "Paired dry + processed recording started.\n";
                } else {
                    std::cerr << "Could not start paired recording: "
                              << recording_error << '\n';
                }
            } else {
                std::cout << "Paired recorder is busy (state "
                          << static_cast<unsigned>(recorder_state) << ").\n";
            }
        }
        session_record_key_pressed = current_session_record_key_pressed;
        const auto recorder_state = session_recorder.state();
        if (recorder_state == WasapiSessionRecorderState::complete &&
            !session_recording_completion_reported) {
            const auto paths = session_recorder.output_paths();
            const auto recorder_stats = session_recorder.stats();
            std::cout << "Paired recording complete: " << recorder_stats.frames
                      << " aligned frames, " << recorder_stats.dropped_frames
                      << " dropped; fixed memory "
                      << recorder_stats.fixed_memory_bytes
                      << " B; worker conversion/write "
                      << recorder_stats.worker_write_ms << " ms.\n"
                      << "  dry: " << paths[0].string() << '\n'
                      << "  processed: " << paths[1].string() << '\n'
                      << "  manifest: " << session_recorder.manifest_path().string() << '\n'
                      << "  project: " << session_recorder.project_path().string() << '\n';
            session_recording_completion_reported = true;
        } else if (recorder_state == WasapiSessionRecorderState::failed &&
                   !session_recording_completion_reported) {
            std::cerr << "Paired recording failed: "
                      << session_recorder.error_message() << '\n';
            session_recording_completion_reported = true;
        }
        const bool current_wasapi_diagnostics_key_pressed =
            (GetAsyncKeyState(VK_F12) & 0x8000) != 0;
        if (current_wasapi_diagnostics_key_pressed &&
            !wasapi_diagnostics_key_pressed) {
            const tabletfx::audio::WindowsWasapiDiagnosticSnapshot snapshot{
                runtime, backend.counters(), backend.running(),
                processor.callback_failed()};
            std::cout
                << tabletfx::audio::format_windows_wasapi_diagnostics_json(
                       snapshot)
                << std::flush;
        }
        wasapi_diagnostics_key_pressed =
            current_wasapi_diagnostics_key_pressed;

        const bool current_pre_pedal_pitch_key_pressed =
            (GetAsyncKeyState('K') & 0x8000) != 0;
        if (current_pre_pedal_pitch_key_pressed &&
            !pre_pedal_pitch_key_pressed) {
            tabletfx::PrePedalPitchParameters requested =
                options.pre_pedal_pitch;
            if (requested.mode == tabletfx::PrePedalPitchMode::Off) {
                requested.mode = tabletfx::PrePedalPitchMode::Transpose;
            } else if (requested.mode ==
                       tabletfx::PrePedalPitchMode::Transpose) {
                requested.mode = tabletfx::PrePedalPitchMode::Octaver;
            } else {
                requested.mode = tabletfx::PrePedalPitchMode::Off;
            }
            if (processor.set_pre_pedal_pitch_parameters(requested)) {
                options.pre_pedal_pitch = requested;
                const char* mode = requested.mode ==
                        tabletfx::PrePedalPitchMode::Off
                    ? "Off"
                    : requested.mode ==
                              tabletfx::PrePedalPitchMode::Transpose
                        ? "Transpose"
                        : "Octaver";
                std::cout << "Pre-pedal Pitch: " << mode << ".\n";
            }
        }
        pre_pedal_pitch_key_pressed =
            current_pre_pedal_pitch_key_pressed;
        if (modulation_phase_reset_supported) {
            const bool reset_pressed =
                (GetAsyncKeyState('M') & 0x8000) != 0;
            if (reset_pressed && !modulation_phase_reset_key_pressed &&
                processor.request_modulation_phase_reset()) {
                std::cout << "Modulation phase reset queued for the next callback.\n";
            }
            modulation_phase_reset_key_pressed = reset_pressed;
        }
        if (phrase_looper_selected) {
            const bool record_pressed =
                (GetAsyncKeyState('R') & 0x8000) != 0;
            if (record_pressed && !phrase_record_key_pressed &&
                processor.request_phrase_looper_command(
                    tabletfx::audio::WasapiPhraseLooperCommand::record)) {
                std::cout << "Phrase Looper: record command queued.\n";
            }
            phrase_record_key_pressed = record_pressed;
            const bool overdub_pressed =
                (GetAsyncKeyState('O') & 0x8000) != 0;
            if (overdub_pressed && !phrase_overdub_key_pressed &&
                processor.request_phrase_looper_command(
                    tabletfx::audio::WasapiPhraseLooperCommand::overdub)) {
                std::cout << "Phrase Looper: overdub command queued.\n";
            }
            phrase_overdub_key_pressed = overdub_pressed;
            const bool play_pressed =
                (GetAsyncKeyState('P') & 0x8000) != 0;
            if (play_pressed && !phrase_play_key_pressed &&
                processor.request_phrase_looper_command(
                    tabletfx::audio::WasapiPhraseLooperCommand::play)) {
                std::cout << "Phrase Looper: play command queued.\n";
            }
            phrase_play_key_pressed = play_pressed;
            const bool stop_pressed =
                (GetAsyncKeyState('S') & 0x8000) != 0;
            if (stop_pressed && !phrase_stop_key_pressed &&
                processor.request_phrase_looper_command(
                    tabletfx::audio::WasapiPhraseLooperCommand::stop)) {
                std::cout << "Phrase Looper: stop command queued.\n";
            }
            phrase_stop_key_pressed = stop_pressed;
            const bool double_pressed =
                (GetAsyncKeyState('D') & 0x8000) != 0;
            if (double_pressed && !phrase_double_key_pressed &&
                processor.request_phrase_looper_command(
                    tabletfx::audio::WasapiPhraseLooperCommand::double_loop)) {
                std::cout << "Phrase Looper: Double command queued.\n";
            }
            phrase_double_key_pressed = double_pressed;
            const bool half_speed_pressed =
                (GetAsyncKeyState('H') & 0x8000) != 0;
            if (half_speed_pressed && !phrase_half_speed_key_pressed &&
                processor.request_phrase_looper_command(
                    tabletfx::audio::WasapiPhraseLooperCommand::half_speed_on)) {
                std::cout << "Phrase Looper: Half Time queued.\n";
            }
            phrase_half_speed_key_pressed = half_speed_pressed;
            const bool double_speed_pressed =
                (GetAsyncKeyState('X') & 0x8000) != 0;
            if (double_speed_pressed && !phrase_double_speed_key_pressed &&
                processor.request_phrase_looper_command(
                    tabletfx::audio::WasapiPhraseLooperCommand::double_speed_on)) {
                std::cout << "Phrase Looper: 2x playback speed queued.\n";
            }
            phrase_double_speed_key_pressed = double_speed_pressed;
            const bool normal_speed_pressed =
                (GetAsyncKeyState('N') & 0x8000) != 0;
            if (normal_speed_pressed && !phrase_normal_speed_key_pressed &&
                processor.request_phrase_looper_command(
                    tabletfx::audio::WasapiPhraseLooperCommand::normal_speed)) {
                std::cout << "Phrase Looper: normal speed queued.\n";
            }
            phrase_normal_speed_key_pressed = normal_speed_pressed;
            const bool cut_pressed =
                (GetAsyncKeyState('C') & 0x8000) != 0;
            if (cut_pressed && !phrase_cut_key_pressed &&
                processor.request_phrase_looper_command(
                    tabletfx::audio::WasapiPhraseLooperCommand::cut_at_playhead)) {
                std::cout << "Phrase Looper: Cut-at-Playhead command queued.\n";
            }
            phrase_cut_key_pressed = cut_pressed;
            const bool double_pending =
                processor.phrase_looper_double_pending();
            if (double_pending != phrase_double_pending_reported) {
                std::cout << "Phrase Looper: Double copy "
                          << (double_pending ? "pending" : "complete")
                          << ".\n";
                phrase_double_pending_reported = double_pending;
            }
        }
        if (glooper_selected) {
            const bool lane_one_pressed =
                (GetAsyncKeyState('1') & 0x8000) != 0;
            if (lane_one_pressed && !glooper_lane_one_key_pressed) {
                glooper_selected_lane = 0U;
                std::cout << "Glooper: selected lane 1.\n";
            }
            glooper_lane_one_key_pressed = lane_one_pressed;
            const bool lane_two_pressed =
                (GetAsyncKeyState('2') & 0x8000) != 0;
            if (lane_two_pressed && !glooper_lane_two_key_pressed) {
                glooper_selected_lane = 1U;
                std::cout << "Glooper: selected lane 2.\n";
            }
            glooper_lane_two_key_pressed = lane_two_pressed;

            const bool record_pressed =
                (GetAsyncKeyState('R') & 0x8000) != 0;
            if (record_pressed && !glooper_record_key_pressed &&
                processor.request_glooper_command(
                    glooper_selected_lane,
                    tabletfx::audio::WasapiGlooperCommand::record)) {
                std::cout << "Glooper: lane " << (glooper_selected_lane + 1U)
                          << " record queued.\n";
            }
            glooper_record_key_pressed = record_pressed;
            const bool play_pressed =
                (GetAsyncKeyState('P') & 0x8000) != 0;
            if (play_pressed && !glooper_play_key_pressed &&
                processor.request_glooper_command(
                    glooper_selected_lane,
                    tabletfx::audio::WasapiGlooperCommand::play)) {
                std::cout << "Glooper: lane " << (glooper_selected_lane + 1U)
                          << " play queued.\n";
            }
            glooper_play_key_pressed = play_pressed;
            const bool stop_pressed =
                (GetAsyncKeyState('S') & 0x8000) != 0;
            if (stop_pressed && !glooper_stop_key_pressed &&
                processor.request_glooper_command(
                    glooper_selected_lane,
                    tabletfx::audio::WasapiGlooperCommand::stop)) {
                std::cout << "Glooper: lane " << (glooper_selected_lane + 1U)
                          << " stop queued.\n";
            }
            glooper_stop_key_pressed = stop_pressed;
            const bool clear_pressed =
                (GetAsyncKeyState('C') & 0x8000) != 0;
            if (clear_pressed && !glooper_clear_key_pressed &&
                processor.request_glooper_command(
                    glooper_selected_lane,
                    tabletfx::audio::WasapiGlooperCommand::clear)) {
                std::cout << "Glooper: lane " << (glooper_selected_lane + 1U)
                          << " clear queued.\n";
            }
            glooper_clear_key_pressed = clear_pressed;
        }
        if (shuffling_looper_selected) {
            const auto dispatch_shuffling = [&](const int key,
                                                bool& was_pressed,
                                                const tabletfx::audio::WasapiShufflingLooperCommand command,
                                                const char* label) {
                const bool pressed = (GetAsyncKeyState(key) & 0x8000) != 0;
                if (pressed && !was_pressed &&
                    processor.request_shuffling_looper_command(command)) {
                    std::cout << "Shuffling Looper: " << label
                              << " command queued.\n";
                }
                was_pressed = pressed;
            };
            dispatch_shuffling('R', shuffling_record_key_pressed,
                tabletfx::audio::WasapiShufflingLooperCommand::record,
                "record");
            dispatch_shuffling('E', shuffling_finish_recording_key_pressed,
                tabletfx::audio::WasapiShufflingLooperCommand::stop_recording,
                "finish recording/play");
            dispatch_shuffling('P', shuffling_play_key_pressed,
                tabletfx::audio::WasapiShufflingLooperCommand::play, "play");
            dispatch_shuffling('Z', shuffling_randomize_key_pressed,
                tabletfx::audio::WasapiShufflingLooperCommand::randomize,
                "randomize");
            dispatch_shuffling('S', shuffling_stop_key_pressed,
                tabletfx::audio::WasapiShufflingLooperCommand::stop, "stop");
            dispatch_shuffling('C', shuffling_clear_key_pressed,
                tabletfx::audio::WasapiShufflingLooperCommand::clear, "clear");
        }
        if (rhythm_tap_delay_selected) {
            const bool current_bypass_key_pressed =
                (GetAsyncKeyState('B') & 0x8000) != 0;
            if (current_bypass_key_pressed && !rhythm_tap_bypass_key_pressed) {
                const bool requested_enabled = !rhythm_tap_delay_enabled;
                if (processor.set_rhythm_tap_delay_enabled(requested_enabled)) {
                    rhythm_tap_delay_enabled = requested_enabled;
                    std::cout << "Rhythm Tap Delay "
                              << (rhythm_tap_delay_enabled ? "enabled" : "bypassed")
                              << ".\n";
                }
            }
            rhythm_tap_bypass_key_pressed = current_bypass_key_pressed;
        }
        if (three_band_drive_selected) {
            const bool current_bypass_key_pressed =
                (GetAsyncKeyState('B') & 0x8000) != 0;
            if (current_bypass_key_pressed &&
                !three_band_drive_bypass_key_pressed) {
                const bool requested_enabled = !three_band_drive_enabled;
                if (processor.set_three_band_drive_enabled(
                        requested_enabled)) {
                    three_band_drive_enabled = requested_enabled;
                    std::cout << "Three-Band Drive "
                              << (three_band_drive_enabled ? "enabled" : "bypassed")
                              << ".\n";
                }
            }
            three_band_drive_bypass_key_pressed = current_bypass_key_pressed;
        }
        if (bass_attack_softener_selected) {
            const bool current_bypass_key_pressed =
                (GetAsyncKeyState('B') & 0x8000) != 0;
            if (current_bypass_key_pressed &&
                !bass_attack_softener_bypass_key_pressed) {
                const bool requested_enabled = !bass_attack_softener_enabled;
                if (processor.set_bass_attack_softener_enabled(
                        requested_enabled)) {
                    bass_attack_softener_enabled = requested_enabled;
                    std::cout << "Bass Attack Softener "
                              << (bass_attack_softener_enabled
                                      ? "enabled"
                                      : "bypassed")
                              << ".\n";
                }
            }
            bass_attack_softener_bypass_key_pressed =
                current_bypass_key_pressed;
        }
        if (pick_burst_selected) {
            const bool current_bypass_key_pressed =
                (GetAsyncKeyState('B') & 0x8000) != 0;
            if (current_bypass_key_pressed &&
                !pick_burst_bypass_key_pressed) {
                const bool requested_enabled = !pick_burst_enabled;
                if (processor.set_pick_burst_enabled(requested_enabled)) {
                    pick_burst_enabled = requested_enabled;
                    std::cout << "Pick Burst "
                              << (pick_burst_enabled
                                      ? "enabled"
                                      : "bypassed")
                              << ".\n";
                }
            }
            pick_burst_bypass_key_pressed = current_bypass_key_pressed;
        }
        if (nam_amp_selected) {
            const bool current_bypass_key_pressed =
                (GetAsyncKeyState('B') & 0x8000) != 0;
            if (current_bypass_key_pressed && !nam_amp_bypass_key_pressed) {
                const bool requested_enabled = !nam_amp_enabled;
                if (processor.set_nam_model_enabled(requested_enabled)) {
                    nam_amp_enabled = requested_enabled;
                    std::cout << "NAM Amp "
                              << (nam_amp_enabled ? "enabled" : "bypassed")
                              << ".\n";
                }
            }
            nam_amp_bypass_key_pressed = current_bypass_key_pressed;
        }
        if (standard_delay_selected || studio_pan_delay_selected) {
            const bool current_tap_pressed =
                (GetAsyncKeyState('T') & 0x8000) != 0;
            if (current_tap_pressed && !delay_tap_key_pressed) {
                const auto elapsed_ms = std::chrono::duration_cast<
                    std::chrono::milliseconds>(
                        std::chrono::steady_clock::now().time_since_epoch())
                                            .count();
                unsigned bpm = 0U;
                const auto result = delay_tap_estimator.tap(
                    static_cast<std::uint64_t>(elapsed_ms), bpm);
                if (result == TapTempoResult::first_tap) {
                    std::cout << "Tap Tempo: tap again (20–300 BPM).\n";
                } else if (result == TapTempoResult::too_fast) {
                    std::cout << "Tap Tempo: too fast; tap within 20–300 BPM.\n";
                } else if (result == TapTempoResult::too_slow) {
                    std::cout << "Tap Tempo: reset; tap within 20–300 BPM.\n";
                } else if (processor.set_project_tap_tempo_bpm(
                               static_cast<float>(bpm))) {
                    std::cout << "Tap Tempo: " << bpm << " BPM.\n";
                }
            }
            delay_tap_key_pressed = current_tap_pressed;
        }
        if (tesselator_delay_selected) {
            const bool current_space_pressed =
                (GetAsyncKeyState(VK_SPACE) & 0x8000) != 0;
            if (current_space_pressed != tesselator_space_pressed &&
                processor.set_tesselator_delay_enabled(current_space_pressed)) {
                tesselator_space_pressed = current_space_pressed;
            }
        }
        if (poly_sustain_selected) {
            const bool current_space_pressed =
                (GetAsyncKeyState(VK_SPACE) & 0x8000) != 0;
            if (current_space_pressed != poly_sustain_space_pressed &&
                processor.set_poly_sustain_enabled(current_space_pressed)) {
                poly_sustain_space_pressed = current_space_pressed;
            }
        if (poly_pitch_shifter_selected) {
            const bool left_pressed =
                (GetAsyncKeyState(VK_LEFT) & 0x8000) != 0;
            const bool right_pressed =
                (GetAsyncKeyState(VK_RIGHT) & 0x8000) != 0;
            const bool left_edge = left_pressed && !poly_pitch_left_pressed;
            const bool right_edge = right_pressed && !poly_pitch_right_pressed;
            const auto now = std::chrono::steady_clock::now();
            bool moved = false;
            if (left_edge || right_edge) {
                poly_pitch_position += left_edge ? -0.02F : 0.02F;
                poly_pitch_next_repeat = now + std::chrono::milliseconds(300);
                moved = true;
            } else if ((left_pressed || right_pressed) &&
                       now >= poly_pitch_next_repeat) {
                poly_pitch_position += left_pressed ? -0.02F : 0.02F;
                poly_pitch_next_repeat = now + std::chrono::milliseconds(75);
                moved = true;
            }
            poly_pitch_position = std::clamp(poly_pitch_position, 0.0F, 1.0F);
            if (moved && processor.set_poly_pitch_shifter_position(
                             poly_pitch_position)) {
                std::cout << "Poly Pitch Shifter position: "
                          << std::fixed << std::setprecision(0)
                          << poly_pitch_position * 100.0F << "% ("
                          << std::showpos << std::setprecision(2)
                          << options.poly_pitch_shifter.target_semitones *
                                 poly_pitch_position
                          << std::noshowpos << std::defaultfloat
                          << " semitones).\n";
            }
            poly_pitch_left_pressed = left_pressed;
            poly_pitch_right_pressed = right_pressed;
        }
        }
        if (prime_drum_machine_selected) {
            const bool current_drum_mute_pressed =
                (GetAsyncKeyState('M') & 0x8000) != 0;
            if (current_drum_mute_pressed != drum_mute_pressed) {
                (void)processor.set_prime_drum_machine_muted(
                    current_drum_mute_pressed);
                drum_mute_pressed = current_drum_mute_pressed;
            }
            const bool space_pressed = (GetAsyncKeyState(VK_SPACE) & 0x8000) != 0;
            if (space_pressed != accent_pressed) {
                (void)processor.set_prime_drum_machine_accent_pressed(
                    space_pressed);
                accent_pressed = space_pressed;
            }
            const bool current_fill_pressed =
                (GetAsyncKeyState('F') & 0x8000) != 0;
            if (current_fill_pressed && !fill_pressed) {
                (void)processor.request_prime_drum_machine_fill();
            }
            fill_pressed = current_fill_pressed;
            const bool current_next_pattern_pressed =
                (GetAsyncKeyState('N') & 0x8000) != 0;
            if (current_next_pattern_pressed && !next_pattern_pressed) {
                const auto now = std::chrono::steady_clock::now();
                if (last_next_pattern_tap !=
                        std::chrono::steady_clock::time_point::min() &&
                    now - last_next_pattern_tap <=
                        std::chrono::milliseconds(350)) {
                    (void)processor.request_prime_drum_machine_outro();
                    last_next_pattern_tap =
                        std::chrono::steady_clock::time_point::min();
                    ignore_next_pattern_release = true;
                } else {
                    (void)processor.set_prime_drum_machine_next_pattern_pressed(
                        true);
                    next_pattern_press_time = now;
                    ignore_next_pattern_release = false;
                }
                next_pattern_pressed = true;
            } else if (!current_next_pattern_pressed && next_pattern_pressed) {
                const auto now = std::chrono::steady_clock::now();
                if (!ignore_next_pattern_release) {
                    (void)processor.set_prime_drum_machine_next_pattern_pressed(
                        false);
                    if (now - next_pattern_press_time <=
                        std::chrono::milliseconds(350)) {
                        last_next_pattern_tap = now;
                    } else {
                        last_next_pattern_tap =
                            std::chrono::steady_clock::time_point::min();
                    }
                }
                ignore_next_pattern_release = false;
                next_pattern_pressed = false;
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(5));
        } else {
            if (compressor_selected &&
                std::chrono::steady_clock::now() >= next_compressor_meter_update) {
                std::cout << '\r'
                          << (multiband_compressor_selected ? "Max GR: " : "GR: ")
                          << std::fixed << std::setprecision(1)
                          << processor.compressor_gain_reduction_db()
                          << " dB   " << std::flush;
                next_compressor_meter_update =
                    std::chrono::steady_clock::now() +
                    std::chrono::milliseconds(100);
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(
                standard_delay_selected || tesselator_delay_selected ||
                        poly_sustain_selected || three_band_drive_selected
                    ? 5
                    : 25));
        }
    }

    backend.stop();
    session_recorder.audio_stopped();
    const auto final_recorder_state = session_recorder.state();
    if (final_recorder_state == WasapiSessionRecorderState::sealed ||
        final_recorder_state == WasapiSessionRecorderState::finalizing) {
        (void)session_recorder.wait_for_completion(std::chrono::seconds(10));
    }
    if (session_recorder.state() == WasapiSessionRecorderState::complete &&
        !session_recording_completion_reported) {
        const auto paths = session_recorder.output_paths();
        const auto recorder_stats = session_recorder.stats();
        std::cout << "Paired recording complete: " << recorder_stats.frames
                  << " aligned frames, " << recorder_stats.dropped_frames
                  << " dropped; fixed memory "
                  << recorder_stats.fixed_memory_bytes
                  << " B; worker conversion/write "
                  << recorder_stats.worker_write_ms << " ms.\n"
                  << "  dry: " << paths[0].string() << '\n'
                  << "  processed: " << paths[1].string() << '\n'
                  << "  manifest: " << session_recorder.manifest_path().string() << '\n'
                  << "  project: " << session_recorder.project_path().string() << '\n';
    } else if (session_recorder.state() == WasapiSessionRecorderState::failed &&
               !session_recording_completion_reported) {
        std::cerr << "Paired recording failed: "
                  << session_recorder.error_message() << '\n';
    } else if (final_recorder_state == WasapiSessionRecorderState::sealed ||
               final_recorder_state == WasapiSessionRecorderState::finalizing) {
        std::cerr << "Paired recording finalization exceeded 10 seconds; "
                     "partial files remain in ./multifx-recordings.\n";
    }
    if (compressor_selected) std::cout << '\n';
    if (processor.callback_failed()) {
        std::cerr << "WASAPI callback stopped after an unsupported runtime layout.\n";
        return 1;
    }
    const std::string error = backend.error_message();
    if (!error.empty()) {
        std::cerr << "WASAPI stopped: " << error << '\n';
        return 1;
    }
    if (phrase_looper_selected && options.phrase_looper_save_slot != 0U) {
        if (!processor.stop_phrase_looper_after_backend_stops()) {
            std::cerr << "Could not stop the Phrase Looper after WASAPI shutdown.\n";
            return 1;
        }
        std::string slot_error;
        std::vector<float> samples;
        std::uint16_t channels = 0U;
        const std::size_t copied =
            processor.copy_phrase_looper_samples(samples, channels);
        if (copied == 0U ||
            !phrase_looper_slots.save_samples(
                options.phrase_looper_save_slot, samples, channels,
                runtime.sample_rate_hz, &slot_error)) {
            std::cerr << "Could not save Phrase Looper slot "
                      << options.phrase_looper_save_slot << ": "
                      << (slot_error.empty()
                              ? "the loop is empty or the transport did not stop"
                              : slot_error)
                      << '\n';
            return 1;
        }
        std::cout << "Saved local WAV slot " << options.phrase_looper_save_slot
                  << " (" << copied / channels << " frames, " << channels
                  << " ch) to " << phrase_looper_slots.slot_path(
                         options.phrase_looper_save_slot).string()
                  << ".\n";
    }
    std::cout << "WASAPI live host stopped.\n";
    return 0;
}
