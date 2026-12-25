#pragma once

#include "tabletfx/audio/wasapi_backend.hpp"
#include "tabletfx/audio/effect_switch_transition.hpp"
#include "tabletfx/nam/model_runtime.hpp"

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <string>
#include <string_view>
#include <vector>

#include "tabletfx/effects/clean_boost.hpp"
#include "tabletfx/effects/grunt_boost.hpp"
#include "tabletfx/effects/treble_booster.hpp"
#include "tabletfx/effects/reel_distorted.hpp"
#include "tabletfx/effects/brit_viceroy.hpp"
#include "tabletfx/effects/bass_attack_softener.hpp"
#include "tabletfx/effects/pick_burst.hpp"
#include "tabletfx/effects/auto_swell.hpp"
#include "tabletfx/effects/chorus.hpp"
#include "tabletfx/effects/audio_driven_synth.hpp"
#include "tabletfx/effects/convolution_reverb.hpp"
#include "tabletfx/effects/compressor.hpp"
#include "tabletfx/effects/fet_compressor.hpp"
#include "tabletfx/effects/multiband_compressor.hpp"
#include "tabletfx/effects/mono_guitar_synth.hpp"
#include "tabletfx/effects/fractal_three_voice_synth.hpp"
#include "tabletfx/effects/pre_pedal_pitch_engine.hpp"
#include "tabletfx/effects/optical_compressor.hpp"
#include "tabletfx/effects/pedal_compressor.hpp"
#include "tabletfx/effects/prime_drum_machine.hpp"
#include "tabletfx/effects/prime_rig_width.hpp"
#include "tabletfx/effects/peak_limiter.hpp"
#include "tabletfx/effects/guitar_graphic_eq.hpp"
#include "tabletfx/effects/greer_lightspeed.hpp"
#include "tabletfx/effects/gate_expander.hpp"
#include "tabletfx/effects/fast_hard_gate.hpp"
#include "tabletfx/effects/adaptive_noise_reducer.hpp"
#include "tabletfx/effects/fractal_chromatic_pitch.hpp"
#include "tabletfx/effects/fractal_diatonic_harmonizer.hpp"
#include "tabletfx/effects/diatonic_harmonizer.hpp"
#include "tabletfx/effects/poly_pitch_shifter.hpp"
#include "tabletfx/effects/hall_reverb.hpp"
#include "tabletfx/effects/flanger.hpp"
#include "tabletfx/effects/manual_thru_zero_flanger.hpp"
#include "tabletfx/effects/plate_reverb.hpp"
#include "tabletfx/effects/spring_reverb.hpp"
#include "tabletfx/effects/four_band_resonator.hpp"
#include "tabletfx/effects/multi_delay.hpp"
#include "tabletfx/effects/plex_delay.hpp"
#include "tabletfx/effects/prime_bbd_delay.hpp"
#include "tabletfx/effects/studio_pan_delay.hpp"
#include "tabletfx/effects/formant_filter.hpp"
#include "tabletfx/effects/stereo_filter.hpp"
#include "tabletfx/effects/ten_tap_delay.hpp"
#include "tabletfx/effects/five_band_eq.hpp"
#include "tabletfx/effects/xr1_global_eq.hpp"
#include "tabletfx/effects/step_tremolo.hpp"
#include "tabletfx/effects/stereo_harmonic_tremolo.hpp"
#include "tabletfx/effects/mice_distortion.hpp"
#include "tabletfx/effects/tone_master_tube_bias_tremolo.hpp"
#include "tabletfx/effects/rotary_speaker.hpp"
#include "tabletfx/effects/feedbacker.hpp"
#include "tabletfx/effects/barber_pole_phaser.hpp"
#include "tabletfx/effects/xr1_wow_flutter.hpp"
#include "tabletfx/effects/tesselator_delay.hpp"
#include "tabletfx/effects/poly_sustain.hpp"
#include "tabletfx/effects/looper.hpp"
#include "tabletfx/effects/glooper.hpp"
#include "tabletfx/effects/three_band_drive.hpp"
#include "tabletfx/effects.hpp"
#include "tabletfx/effects/shelf_tilt_eq.hpp"
#include "tabletfx/effects/enhancer.hpp"
#include "tabletfx/audio/realtime_effect_chain.hpp"

namespace tabletfx::audio {

enum class WasapiLiveEffectId : std::uint8_t {
    clean_boost,
    grunt_boost_project_authored,
    peak_limiter,
    pedal_compressor,
    compressor,
    optical_compressor,
    fet_compressor,
    multiband_compressor,
    audio_driven_synth,
    prime_drum_machine,
    prime_drum_machine_count_in,
    mono_guitar_synth,
    guitar_graphic_eq,
    greer_lightspeed,
    gate_expander,
    adaptive_noise_reducer,
    fractal_chromatic_pitch,
    poly_pitch_shifter,
    five_band_parametric_eq,
    flanger,
    manual_thru_zero_flanger,
    plate_reverb,
    four_band_resonator,
    multi_delay,
    room_reverb,
    plex_delay,
    rhythm_tap_delay,
    chorus,
    delay,
    step_tremolo,
    hall_reverb,
    spring_reverb,
    pitch_sequence,
    stereo_harmonic_tremolo,
    mice_distortion,
    tone_master_tube_bias_tremolo,
    stadium_feedbacker,
    barber_pole_phaser,
    xr1_wow_flutter,
    tesselator_delay,
    poly_sustain,
    prime_bbd_delay,
    studio_pan_delay,
    phrase_looper,
    glooper,
    formant_filter,
    fractal_diatonic_harmonizer,
    diatonic_harmonizer,
    auto_swell,
    noise_gate,
    fast_hard_gate,
    convolution_reverb,
    stereo_filter,
    fractal_three_voice_synth,
    treble_booster,
    shuffling_looper,
    shelf_tilt_eq,
    adt_spread,
    three_band_drive,
    nam_amp,
    rotary_speaker,
    reel_distorted,
    brit_viceroy,
    bass_attack_softener,
    pick_burst,
};

struct WasapiGuitarGraphicEQConfig {
    GuitarGraphicEQLayout layout = GuitarGraphicEQLayout::SevenBand;
    GuitarGraphicEQBandwidthMode bandwidth_mode =
        GuitarGraphicEQBandwidthMode::ConstantQ;
    GuitarGraphicEQOuterBandMode outer_band_mode =
        GuitarGraphicEQOuterBandMode::Peaking;
    float master_q = 1.0F;
    std::array<float, GuitarGraphicEQ::kMaximumBands> band_gains_db{};
};

struct WasapiShelfTiltEQConfig {
    ShelfTiltMode mode = ShelfTiltMode::ToneTilt;
    float frequency_hz = ShelfTiltEQ::kToneTiltPivotHz;
    float gain_db = 0.0F;
};

struct WasapiADTSpreadConfig {
    // Keep these bounds synchronized with Enhancer's ADT parameter limits.
    static constexpr float kMinimumOffsetMs = -24.0F;
    static constexpr float kMaximumOffsetMs = 24.0F;
    static constexpr float kMaximumWobblePercent = 100.0F;
    static constexpr float kMinimumCrossoverHz = 32.5F;
    static constexpr float kMaximumCrossoverHz = 520.0F;

    float offset_ms = 15.0F;
    float wobble_percent = 25.0F;
    float crossover_hz = 130.0F;
    float mix = 1.0F;
    bool wobble_enabled = true;
    bool crossover_enabled = true;
    bool diffuse_enabled = true;
};

struct WasapiFiveBandParametricEQConfig {
    std::array<FiveBandEQBand, 5> bands{{
        {100.0F, 0.0F, 0.707F},
        {350.0F, 0.0F, 0.707F},
        {1000.0F, 0.0F, 0.707F},
        {3500.0F, 0.0F, 0.707F},
        {8000.0F, 0.0F, 0.707F},
    }};
};

struct WasapiPolyPitchShifterConfig {
    // Project defaults: +12 semitones, expression heel, fully wet, unity level.
    float target_semitones = 12.0F;
    float expression_position = 0.0F;
    float mix = 1.0F;
    float level_db = 0.0F;
};

struct WasapiStandardDelayConfig {
    float delay_time_ms = 350.0F;
    bool tempo_sync = false;
    float tempo_bpm = 120.0F;
    DelayDivision tap_division = DelayDivision::quarter;
    bool repeat_filters_enabled = false;
    float repeat_low_cut_hz = 120.0F;
    float repeat_high_cut_hz = 6000.0F;
    // Project-authored wet mid/side width. 100% preserves the wet stereo
    // field; 0% centers it and 200% doubles its side signal. Kept last so
    // existing positional aggregate initializers retain their field order.
    float stereo_wet_width_percent = 100.0F;
};

struct WasapiPhraseLooperConfig {
    // Project-authored wet loop-return cutoffs; zero means Off.
    float high_pass_hz = 0.0F;
    float low_pass_hz = 0.0F;
    // Project tempo is local to this looper; no shared transport or MIDI clock
    // is provided by the current Windows host.
    float tempo_bpm = 120.0F;
    bool speed_change_tempo_sync = false;
    bool quantize_speed_changes = false;
    bool half_speed = false;
    float doubler_level_db = 0.0F;
    bool double_speed = false;
};

struct WasapiGlooperConfig {
    // Project-authored shared shift on the summed two-lane loop return.
    float pitch_shift_semitones = 0.0F;
};

enum class WasapiGlooperCommand : std::uint8_t {
    none = 0U,
    record = 1U,
    play = 2U,
    stop = 3U,
    clear = 4U,
};

enum class WasapiShufflingLooperCommand : std::uint8_t {
    none = 0U,
    record = 1U,
    stop_recording = 2U,
    play = 3U,
    stop = 4U,
    randomize = 5U,
    clear = 6U,
};

enum class WasapiPhraseLooperCommand : std::uint8_t {
    none = 0U,
    record = 1U,
    play = 2U,
    stop = 3U,
    half_speed_off = 4U,
    half_speed_on = 5U,
    double_loop = 6U,
    cut_at_playhead = 7U,
    overdub = 8U,
    normal_speed = 9U,
    double_speed_off = 10U,
    double_speed_on = 11U,
};

[[nodiscard]] bool parse_wasapi_live_effect_id(
    std::string_view text, WasapiLiveEffectId& effect) noexcept;
[[nodiscard]] std::string_view wasapi_live_effect_id(
    WasapiLiveEffectId effect) noexcept;

// Prepared before the WASAPI callback is enabled. The selected stage is followed
// by the default-bypassed project output EQ, then a -1 dBFS peak limiter to bound
// rendered peaks. Its callback contains no allocation, mutex, or waiting path.
class WasapiLiveEffectProcessor final {
    struct NoiseGateState {
        NoiseGate effect{48000.0F};
        NoiseGateParameters parameters{};
    };
    struct PendingPhraseLooperLayer {
        std::size_t slot = 0U;
        std::vector<float> samples;
        std::uint16_t channels = 0U;
        std::uint32_t sample_rate_hz = 0U;
    };

public:
    static constexpr std::uint32_t kMaxCallbackFrames = 128U;
    // The live route is limited to two-second IRs and <=48 kHz endpoints;
    // larger/higher-rate profiles did not meet the measured callback margin.
    static constexpr std::uint32_t kMaximumConvolutionIrDurationSeconds = 2U;
    static constexpr std::uint32_t kMaximumConvolutionSampleRateHz = 48000U;

    explicit WasapiLiveEffectProcessor(
        WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter,
        effects::MonoGuitarSynthConfig mono_guitar_synth_config = {},
        WasapiGuitarGraphicEQConfig guitar_graphic_eq_config = {},
        GreerLightspeedParameters greer_lightspeed_config = {},
        GateExpanderParameters gate_expander_config = {},
        AdaptiveNoiseReducerParameters adaptive_noise_reducer_config = {},
        FractalChromaticPitchParameters fractal_chromatic_pitch_config = {},
        WasapiFiveBandParametricEQConfig five_band_eq_config = {},
        ManualThruZeroFlangerParameters manual_thru_zero_flanger_config = {},
        effects::DrumMachineParameters drum_machine_config = {},
        PlateReverbParameters plate_reverb_config = {},
        FourBandResonatorParameters four_band_resonator_config = {},
        MultiDelayParameters multi_delay_config = {},
        RoomReverbParameters room_reverb_config = {},
        PlexDelayParameters plex_delay_config = {},
        bool four_band_resonator_enabled = true,
        RhythmTapDelayParameters rhythm_tap_delay_config = {},
        ChorusParameters chorus_config = {},
        WasapiStandardDelayConfig standard_delay_config = {},
        HallReverbParameters hall_reverb_config = {},
        PrimeBbdDelayParameters prime_bbd_delay_config = {},
        SpringReverbParameters spring_reverb_config = {}) noexcept;

    [[nodiscard]] bool supported() const noexcept { return supported_; }
    [[nodiscard]] bool configure_runtime(
        const WasapiRuntimeInfo& runtime) noexcept;
    // Configure the shared phase source before the WASAPI callback starts.
    [[nodiscard]] bool configure_lfo1_rate_hz(float rate_hz) noexcept;
    // Configure the selected effect block's project-authored wet mix before
    // the WASAPI callback starts. The default is 100% processed signal.
    [[nodiscard]] bool configure_block_mix_percent(
        std::uint32_t wet_percent) noexcept;
    // Select the Fractal Pitch startup bypass before configure_runtime().
    [[nodiscard]] bool configure_fractal_chromatic_pitch_bypassed(
        bool bypassed) noexcept;
    // Configure Grunt Boost gain before configure_runtime().
    [[nodiscard]] bool configure_grunt_boost(
        const GruntBoostParameters& parameters) noexcept;
    // Configure project Treble Booster parameters before WASAPI startup.
    [[nodiscard]] bool configure_treble_booster(
        const TrebleBoosterParameters& parameters) noexcept;
    // Configure the project-authored Reel Distorted before WASAPI startup.
    [[nodiscard]] bool configure_reel_distorted(
        const ReelDistortedParameters& parameters) noexcept;
    // Configure project-authored Brit Viceroy controls before WASAPI startup.
    [[nodiscard]] bool configure_brit_viceroy(
        const BritViceroyParameters& parameters) noexcept;
    // Configure project-authored Bass Attack Softener controls and startup
    // state before WASAPI runtime preparation.
    [[nodiscard]] bool configure_bass_attack_softener(
        const BassAttackSoftenerParameters& parameters,
        bool enabled = false) noexcept;
    // Configure project-authored Pick Burst controls and startup state before
    // WASAPI runtime preparation.
    [[nodiscard]] bool configure_pick_burst(
        const PickBurstParameters& parameters,
        bool enabled = false) noexcept;
    // Configure the project Shelf/Tilt EQ before WASAPI startup.
    [[nodiscard]] bool configure_shelf_tilt_eq(
        const WasapiShelfTiltEQConfig& config) noexcept;
    // Configure the core ADT Spread effect before WASAPI startup.
    [[nodiscard]] bool configure_adt_spread(
        const WasapiADTSpreadConfig& config) noexcept;
    // Configure the selected three-band drive before WASAPI startup.
    [[nodiscard]] bool configure_three_band_drive(
        const ThreeBandDriveParameters& parameters) noexcept;
    // Load and prewarm one bounded, user-supplied A2 model before playback.
    [[nodiscard]] bool configure_nam_model_path(
        std::string_view path,
        float input_compensation_db = 0.0F) noexcept;
    // Queue a lock-free NAM bypass change; the chain crossfades the wet
    // difference over its standard 256-frame transition.
    [[nodiscard]] bool set_nam_model_enabled(bool enabled) noexcept;
    // Configure the selected Poly Pitch Shifter before runtime startup.
    [[nodiscard]] bool configure_poly_pitch_shifter(
        const WasapiPolyPitchShifterConfig& config) noexcept;
    // Prepare the separate pre-pedal pitch stage before runtime startup.
    // It stays outside the selected pedal effect and is constructed off-callback.
    [[nodiscard]] bool configure_pre_pedal_pitch(
        const PrePedalPitchParameters& parameters) noexcept;
    // Queue lock-free PitchEngine parameters for the next audio callback;
    // Off/Transpose/Octaver transitions crossfade without callback allocation.
    [[nodiscard]] bool set_pre_pedal_pitch_parameters(
        const PrePedalPitchParameters& parameters) noexcept;
    // Lock-free expression request consumed at a callback boundary.
    [[nodiscard]] bool set_poly_pitch_shifter_position(
        float position) noexcept;
    // Thread-safe tempo request consumed by the WASAPI callback. The callback
    // retargets the existing Delay ring without allocating or blocking.
    [[nodiscard]] bool set_delay_tap_tempo_bpm(float bpm) noexcept;
    // Lock-free project tap-tempo request; enables tempo sync on the callback.
    [[nodiscard]] bool set_studio_pan_delay_tap_tempo_bpm(float bpm) noexcept;
    // Shared T-key route for the selected Standard or Studio Pan Delay block.
    [[nodiscard]] bool set_project_tap_tempo_bpm(float bpm) noexcept;
    // True when the selected live route has a modulation phase reset hook and
    // the runtime is ready.
    [[nodiscard]] bool supports_modulation_phase_reset() const noexcept;
    // Queue a phase-only reset for the next WASAPI callback. This is separate
    // from tap-tempo measurement and does not allocate or block.
    [[nodiscard]] bool request_modulation_phase_reset() noexcept;
    // Compatibility wrapper for callers that specifically target Chorus.
    [[nodiscard]] bool request_chorus_modulation_phase_reset() noexcept;
    // Configure before configure_runtime(); live callback mutation is rejected.
    [[nodiscard]] bool configure_global_output_eq(
        const XR1GlobalEQParameters& parameters) noexcept;
    // Configure project-authored stereo output width before runtime startup.
    [[nodiscard]] bool configure_prime_rig_width(
        float width_percent) noexcept;
    // Configure the project Step Tremolo before configure_runtime().
    [[nodiscard]] bool configure_step_tremolo(
        const StepTremoloParameters& parameters) noexcept;
    // Configure the generic Flanger before WASAPI startup.
    [[nodiscard]] bool configure_flanger(
        const FlangerParameters& parameters) noexcept;
    // Configure the project Pitch Sequence before configure_runtime().
    [[nodiscard]] bool configure_pitch_sequence(
        const effects::PitchSequenceParameters& parameters) noexcept;
    // Configure the project Stereo Harmonic Tremolo before runtime startup.
    [[nodiscard]] bool configure_stereo_harmonic_tremolo(
        const StereoHarmonicTremoloParameters& parameters) noexcept;
    // Configure the project Mice Distortion before runtime startup.
    [[nodiscard]] bool configure_mice_distortion(
        const MiceDistortionParameters& parameters) noexcept;
    // Configure the project Tube Bias Tremolo before runtime startup.
    [[nodiscard]] bool configure_tone_master_tube_bias_tremolo(
        const ToneMasterTubeBiasTremoloParameters& parameters) noexcept;
    // Configure project Rotary Speaker parameters before WASAPI startup.
    [[nodiscard]] bool configure_rotary_speaker(
        const RotarySpeakerParameters& parameters) noexcept;
    // Configure project Feedbacker before runtime startup. The host keeps it
    // bypassed unless explicitly enabled because it generates a feedback voice.
    [[nodiscard]] bool configure_stadium_feedbacker(
        const effects::FeedbackerParameters& parameters,
        bool enabled) noexcept;
    // Configure the project Barber Pole Phaser before runtime startup.
    [[nodiscard]] bool configure_barber_pole_phaser(
        const BarberPolePhaserParameters& parameters) noexcept;
    // Configure the project Wow Flutter before WASAPI startup.
    [[nodiscard]] bool configure_xr1_wow_flutter(
        const Xr1WowFlutterParameters& parameters) noexcept;
    // Configure the project Tesselator before WASAPI startup. The sequence
    // stays bypassed until its live trigger is pressed.
    [[nodiscard]] bool configure_tesselator_delay(
        const TesselatorParameters& parameters) noexcept;
    // Configure the existing project Poly Sustain before WASAPI startup.
    [[nodiscard]] bool configure_poly_sustain(
        const effects::PolySustainParameters& parameters) noexcept;
    // Configure the project Prime BBD Delay before WASAPI startup.
    [[nodiscard]] bool configure_prime_bbd_delay(
        const PrimeBbdDelayParameters& parameters) noexcept;
    // Configure the project Studio Pan Delay before WASAPI startup.
    [[nodiscard]] bool configure_studio_pan_delay(
        const StudioPanDelayParameters& parameters) noexcept;
    // Configure the project Phrase Looper before WASAPI startup.
    [[nodiscard]] bool configure_phrase_looper(
        const WasapiPhraseLooperConfig& parameters) noexcept;
    // Configure project-authored shared Glooper pitch before startup.
    [[nodiscard]] bool configure_glooper(
        const WasapiGlooperConfig& parameters) noexcept;
    // Queue one bounded lane transport command for the WASAPI callback.
    [[nodiscard]] bool request_glooper_command(
        std::size_t lane, WasapiGlooperCommand command) noexcept;
    // Configure the project Shuffling Looper before WASAPI startup. Its loop
    // buffer is allocated off the audio callback at the fixed four-second
    // default capacity.
    [[nodiscard]] bool configure_shuffling_looper(
        const effects::ShufflingLooperParameters& parameters) noexcept;
    // Queue one transport action. The single-slot lock-free queue rejects a
    // second pending request instead of replacing an earlier command.
    [[nodiscard]] bool request_shuffling_looper_command(
        WasapiShufflingLooperCommand command) noexcept;
    [[nodiscard]] std::size_t shuffling_looper_memory_bytes() const noexcept;
    // Supply one bounded, already-decoded WAV slot before configure_runtime().
    // Decoding and file access stay on the host thread; the prepared Looper
    // copies into its preallocated buffers before the callback is enabled.
    [[nodiscard]] bool configure_phrase_looper_initial_loop(
        std::vector<float>&& interleaved, std::uint16_t channels,
        std::uint32_t sample_rate_hz) noexcept;
    // Supply up to four distinct, bounded WAV accompaniment layers before
    // configure_runtime(). File decoding and preparation stay off the audio
    // callback; ownership moves into the prepared Looper without a second
    // full-size sample copy.
    [[nodiscard]] bool configure_phrase_looper_initial_layer(
        std::size_t slot, std::vector<float>&& interleaved,
        std::uint16_t channels, std::uint32_t sample_rate_hz) noexcept;
    // Call only after the host has stopped its audio backend. Returns the
    // interleaved sample count, or zero when empty/running. Vector allocation
    // is host-side and never occurs in process_callback().
    [[nodiscard]] std::size_t copy_phrase_looper_samples(
        std::vector<float>& interleaved,
        std::uint16_t& channels) const noexcept;
    // Call only after the host has stopped its audio backend.
    [[nodiscard]] bool stop_phrase_looper_after_backend_stops() noexcept;
    // Atomic status of the bounded playback-time Double copy.
    [[nodiscard]] bool phrase_looper_double_pending() const noexcept;
    // Install one WAV/AIFF IR before configure_runtime(); source IRs are capped
    // at two seconds. File decoding and convolution preparation happen before
    // the live callback is enabled; runtime endpoints are capped at 48 kHz.
    [[nodiscard]] bool configure_convolution_reverb_ir(
        std::vector<float>&& interleaved, std::uint16_t ir_channels,
        std::uint32_t ir_sample_rate,
        ConvolutionReverbParameters parameters = {}) noexcept;
    // Queue transport or Half Time changes for the WASAPI callback; no control
    // action copies loop buffers or allocates in the callback.
    [[nodiscard]] bool request_phrase_looper_command(
        WasapiPhraseLooperCommand command) noexcept;
    // Configure the project Formant Filter before WASAPI startup. Expression
    // position is a static software input supplied by host options, not a
    // physical controller/MIDI event route.
    [[nodiscard]] bool configure_formant_filter(
        const FormantFilterParameters& parameters) noexcept;
    // Configure the project Stereo Filter before WASAPI startup.
    [[nodiscard]] bool configure_stereo_filter(
        const StereoFilterParameters& parameters) noexcept;
    // Select a synchronized stereo capture pair for the project Fractal-family
    // harmonizer: channel 0 is the vocal program and channel 1 is a monophonic
    // guitar root-note guide. Both channels must come from one WASAPI endpoint.
    [[nodiscard]] bool configure_fractal_diatonic_external_guide(
        bool enabled) noexcept;
    // Configure project-authored Fractal Diatonic settings before runtime.
    [[nodiscard]] bool configure_fractal_diatonic_harmonizer(
        const effects::FractalDiatonicHarmonizerConfig& parameters) noexcept;
    // Configure the project Diatonic Harmonizer before WASAPI startup.
    [[nodiscard]] bool configure_diatonic_harmonizer(
        const effects::DiatonicHarmonizerConfig& parameters) noexcept;
    // Configure the project three-voice Synth before WASAPI startup.
    [[nodiscard]] bool configure_fractal_three_voice_synth(
        const effects::FractalThreeVoiceSynthConfig& parameters,
        bool bypassed = false) noexcept;
    // Select a synchronized stereo capture pair for the project compressor:
    // channel 0 is the mono program signal and channel 1 is the detector.
    [[nodiscard]] bool configure_compressor_external_sidechain(
        bool enabled) noexcept;
    // Select the project Pedal Compressor's synchronized stereo key input.
    // Left is mono program, Right is the external detector; Block Input stays default.
    [[nodiscard]] bool configure_pedal_compressor_external_sidechain(
        bool enabled) noexcept;
    // Select a synchronized stereo detector for the project Optical Compressor.
    // Left is mono program and Right is its replacement RMS detector.
    [[nodiscard]] bool configure_optical_compressor_external_sidechain(
        bool enabled) noexcept;
    // Select a synchronized stereo detector for the project FET-style Compressor.
    // Left is mono program and Right is its replacement linked-peak detector.
    [[nodiscard]] bool configure_fet_compressor_external_sidechain(
        bool enabled) noexcept;
    // Configure the existing project Multiband Compressor before startup.
    [[nodiscard]] bool configure_multiband_compressor(
        const MultibandCompressorParameters& parameters) noexcept;
    // External Right uses a synchronized stereo pair: Left is the mono
    // program and Right is split into corresponding Low/Mid/High detector bands.
    [[nodiscard]] bool configure_multiband_compressor_external_sidechain(
        bool enabled) noexcept;
    // Configure the project Fast Hard Gate before WASAPI startup. External
    // Right uses a synchronized stereo pair: Left is mono program, Right the
    // detector; the gate then emits the program on both output channels.
    [[nodiscard]] bool configure_fast_hard_gate(
        const FastHardGateParameters& parameters,
        bool external_right_detector = false) noexcept;
    // Configure the project Noise Gate before startup. External Right uses a
    // synchronized stereo pair: Left is mono program, Right is detector.
    [[nodiscard]] bool configure_noise_gate(
        const NoiseGateParameters& parameters,
        bool external_right_detector = false) noexcept;
    // Select a synchronized stereo capture pair for the project Gate/Expander:
    // Left is mono program and Right is the external mono detector.
    [[nodiscard]] bool configure_gate_expander_external_sidechain(
        bool enabled) noexcept;
    // Configure project Auto Swell. External Right uses one synchronized
    // stereo stream: Left is mono program and Right is its swell detector.
    [[nodiscard]] bool configure_auto_swell(
        const AutoSwellParameters& parameters,
        bool external_right_detector = false) noexcept;
    // Queue one project band bypass change. The audio callback consumes it and
    // applies FiveBandParametricEQ's 5 ms crossfade on its own thread.
    [[nodiscard]] bool set_five_band_eq_band_enabled(
        std::size_t band, bool enabled) noexcept;
    // Lock-free request consumed by the WASAPI callback for Rhythm Tap Delay.
    [[nodiscard]] bool set_rhythm_tap_delay_enabled(bool enabled) noexcept;
    // Atomic live trigger for the project Tesselator capture/sequence effect.
    [[nodiscard]] bool set_tesselator_delay_enabled(bool enabled) noexcept;
    // Lock-free host-thread hold/release request consumed by the audio callback.
    [[nodiscard]] bool set_poly_sustain_enabled(bool enabled) noexcept;
    // Lock-free live bypass request; transitions use the chain's 256-frame
    // wet-difference fade and retain the prepared effect state.
    [[nodiscard]] bool set_three_band_drive_enabled(bool enabled) noexcept;
    // Lock-free live bypass request; callback applies the chain's 256-frame
    // wet-difference transition without replacing the prepared effect.
    [[nodiscard]] bool set_bass_attack_softener_enabled(
        bool enabled) noexcept;
    // Queue a lock-free Pick Burst bypass change for the next audio callback.
    [[nodiscard]] bool set_pick_burst_enabled(bool enabled) noexcept;
    // Lock-free request consumed by the audio callback. A release stops the
    // accent only when the selected project One-Shot setting is off.
    [[nodiscard]] bool set_prime_drum_machine_accent_pressed(
        bool pressed) noexcept;
    // Queue a project Drum Machine output mute from the host thread. The
    // callback applies it to generated voices without locking or allocating.
    [[nodiscard]] bool set_prime_drum_machine_muted(bool muted) noexcept;
    // Queue a single project Drum Machine Fill from the host thread. The audio
    // callback consumes this flag without taking a lock or allocating.
    [[nodiscard]] bool request_prime_drum_machine_fill() noexcept;
    // Queue the project-authored Next Pattern button state or double-tap Outro
    // from the host thread. The callback forwards the events to DrumMachine.
    [[nodiscard]] bool set_prime_drum_machine_next_pattern_pressed(
        bool pressed) noexcept;
    [[nodiscard]] bool request_prime_drum_machine_outro() noexcept;
    [[nodiscard]] std::size_t global_output_eq_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t shelf_tilt_eq_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t adt_spread_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t three_band_drive_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t three_band_drive_fixed_latency_frames()
        const noexcept;
    [[nodiscard]] std::size_t nam_model_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t prime_rig_width_memory_bytes() const noexcept {
        return prime_rig_width_.memory_bytes();
    }
    [[nodiscard]] std::size_t pitch_sequence_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t stereo_harmonic_tremolo_memory_bytes()
        const noexcept;
    [[nodiscard]] std::size_t mice_distortion_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t tone_master_tube_bias_tremolo_memory_bytes()
        const noexcept;
    [[nodiscard]] std::size_t stadium_feedbacker_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t barber_pole_phaser_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t xr1_wow_flutter_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t tesselator_delay_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t multi_delay_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t poly_sustain_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t prime_bbd_delay_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t studio_pan_delay_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t spring_reverb_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t hall_reverb_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t convolution_reverb_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t convolution_reverb_impulse_frames() const noexcept;
    [[nodiscard]] std::size_t poly_pitch_shifter_memory_bytes() const noexcept;
    [[nodiscard]] float poly_pitch_shifter_latency_ms() const noexcept;
    [[nodiscard]] std::size_t pre_pedal_pitch_memory_bytes() const noexcept;
    [[nodiscard]] std::uint32_t pre_pedal_pitch_latency_samples() const noexcept;
    [[nodiscard]] std::size_t standard_delay_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t rotary_speaker_memory_bytes() const noexcept {
        return rotary_speaker_ ? rotary_speaker_->memory_bytes() : 0U;
    }
    [[nodiscard]] float standard_delay_time_ms() const noexcept;
    [[nodiscard]] std::size_t fast_hard_gate_memory_bytes() const noexcept {
        return selected_effect_ == WasapiLiveEffectId::fast_hard_gate
                   ? fast_hard_gate_.memory_bytes()
                   : 0U;
    }
    [[nodiscard]] std::size_t noise_gate_memory_bytes() const noexcept {
        return selected_effect_ == WasapiLiveEffectId::noise_gate && noise_gate_
                   ? sizeof(NoiseGateState)
                   : 0U;
    }
    [[nodiscard]] std::size_t phrase_looper_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t glooper_memory_bytes() const noexcept;
    [[nodiscard]] std::uint32_t glooper_algorithmic_latency_frames()
        const noexcept;
    [[nodiscard]] std::size_t formant_filter_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t stereo_filter_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t treble_booster_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t reel_distorted_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t brit_viceroy_memory_bytes() const noexcept;
    [[nodiscard]] std::size_t bass_attack_softener_memory_bytes()
        const noexcept;
    [[nodiscard]] constexpr std::uint32_t
    bass_attack_softener_fixed_latency_frames() const noexcept {
        return 0U;
    }
    [[nodiscard]] std::size_t pick_burst_memory_bytes() const noexcept;
    [[nodiscard]] constexpr std::uint32_t
    pick_burst_fixed_latency_frames() const noexcept {
        return 0U;
    }
    [[nodiscard]] std::size_t fractal_diatonic_harmonizer_memory_bytes()
        const noexcept;
    [[nodiscard]] std::size_t diatonic_harmonizer_memory_bytes()
        const noexcept;
    [[nodiscard]] std::size_t fractal_three_voice_synth_memory_bytes()
        const noexcept;
    // Latest compressor attenuation snapshot, excluding makeup/output gain.
    // The audio callback publishes it with a lock-free atomic store.
    [[nodiscard]] float compressor_gain_reduction_db() const noexcept {
        return compressor_gain_reduction_db_.load(std::memory_order_relaxed);
    }
    [[nodiscard]] bool ready() const noexcept {
        return ready_.load(std::memory_order_acquire);
    }
    [[nodiscard]] bool callback_failed() const noexcept {
        return callback_failed_.load(std::memory_order_acquire);
    }

    static void process_callback(void* context,
                                 const float* input_interleaved,
                                 std::uint16_t input_channels,
                                 float* output_interleaved,
                                 std::uint16_t output_channels,
                                 std::uint32_t frames) noexcept;

private:
    void process(const float* input_interleaved,
                 std::uint16_t input_channels,
                 float* output_interleaved,
                 std::uint16_t output_channels,
                 std::uint32_t frames) noexcept;

    CleanBoost clean_boost_;
    GruntBoostParameters grunt_boost_parameters_{};
    std::unique_ptr<GruntBoost> grunt_boost_;
    TrebleBoosterParameters treble_booster_parameters_{};
    std::unique_ptr<TrebleBooster> treble_booster_;
    ReelDistortedParameters reel_distorted_parameters_{};
    std::unique_ptr<ReelDistorted> reel_distorted_;
    BritViceroyParameters brit_viceroy_parameters_{};
    std::unique_ptr<BritViceroy> brit_viceroy_;
    BassAttackSoftenerParameters bass_attack_softener_parameters_{};
    std::unique_ptr<BassAttackSoftener> bass_attack_softener_;
    bool bass_attack_softener_startup_enabled_ = false;
    std::size_t bass_attack_softener_chain_stage_ = RealtimeEffectChain::kMaxStages;
    std::atomic<bool> bass_attack_softener_enabled_requested_{false};
    bool bass_attack_softener_enabled_applied_ = false;
    PickBurstParameters pick_burst_parameters_{};
    std::unique_ptr<PickBurst> pick_burst_;
    bool pick_burst_startup_enabled_ = false;
    std::size_t pick_burst_chain_stage_ = RealtimeEffectChain::kMaxStages;
    std::atomic<bool> pick_burst_enabled_requested_{false};
    bool pick_burst_enabled_applied_ = false;
    AudioDrivenSynth audio_driven_synth_;
    std::unique_ptr<effects::MonoGuitarSynth> mono_guitar_synth_;
    effects::MonoGuitarSynthConfig mono_guitar_synth_config_{};
    effects::FractalThreeVoiceSynthConfig fractal_three_voice_synth_config_{};
    bool fractal_three_voice_synth_bypassed_ = false;
    std::unique_ptr<effects::FractalThreeVoiceSynth>
        fractal_three_voice_synth_;
    std::unique_ptr<GuitarGraphicEQ> guitar_graphic_eq_;
    WasapiGuitarGraphicEQConfig guitar_graphic_eq_config_{};
    WasapiShelfTiltEQConfig shelf_tilt_eq_config_{};
    std::unique_ptr<ShelfTiltEQ> shelf_tilt_eq_;
    WasapiADTSpreadConfig adt_spread_config_{};
    std::unique_ptr<Enhancer> adt_spread_;
    ThreeBandDriveParameters three_band_drive_config_{};
    std::unique_ptr<ThreeBandDrive> three_band_drive_;
    std::size_t three_band_drive_chain_stage_ = RealtimeEffectChain::kMaxStages;
    std::atomic<bool> three_band_drive_enabled_requested_{true};
    bool three_band_drive_enabled_applied_ = true;
    std::string nam_model_path_;
    float nam_input_compensation_db_ = 0.0F;
    std::unique_ptr<nam::NamAmpModel> nam_model_;
    std::atomic<bool> nam_model_enabled_requested_{true};
    bool nam_model_enabled_applied_ = true;
    std::size_t nam_model_chain_stage_ = RealtimeEffectChain::kMaxStages;
    std::unique_ptr<GreerLightspeed> greer_lightspeed_;
    GreerLightspeedParameters greer_lightspeed_config_{};
    GateExpanderParameters gate_expander_config_{};
    GateExpander gate_expander_{48000.0F};
    AdaptiveNoiseReducerParameters adaptive_noise_reducer_config_{};
    AdaptiveNoiseReducer adaptive_noise_reducer_{48000.0F};
    FractalChromaticPitchParameters fractal_chromatic_pitch_config_{};
    std::unique_ptr<FractalChromaticPitch> fractal_chromatic_pitch_;
    WasapiPolyPitchShifterConfig poly_pitch_shifter_config_{};
    std::unique_ptr<PolyPitchShifter> poly_pitch_shifter_;
    std::atomic<float> poly_pitch_shifter_position_requested_{0.0F};
    float poly_pitch_shifter_position_applied_ = 0.0F;
    PrePedalPitchParameters pre_pedal_pitch_config_{};
    std::unique_ptr<PrePedalPitchEngine> pre_pedal_pitch_;
    WasapiFiveBandParametricEQConfig five_band_eq_config_{};
    std::unique_ptr<FiveBandParametricEQ> five_band_eq_;
    FlangerParameters flanger_config_{};
    ManualThruZeroFlangerParameters manual_thru_zero_flanger_config_{};
    PlateReverbParameters plate_reverb_config_{};
    FourBandResonatorParameters four_band_resonator_config_{};
    bool four_band_resonator_enabled_ = true;
    MultiDelayParameters multi_delay_config_{};
    RoomReverbParameters room_reverb_config_{};
    HallReverbParameters hall_reverb_config_{};
    SpringReverbParameters spring_reverb_config_{};
    PlexDelayParameters plex_delay_config_{};
    RhythmTapDelayParameters rhythm_tap_delay_config_{};
    ChorusParameters chorus_config_{};
    WasapiStandardDelayConfig standard_delay_config_{};
    StepTremoloParameters step_tremolo_config_{};
    StereoHarmonicTremoloParameters stereo_harmonic_tremolo_config_{};
    MiceDistortionParameters mice_distortion_config_{};
    ToneMasterTubeBiasTremoloParameters tone_master_tube_bias_tremolo_config_{};
    RotarySpeakerParameters rotary_speaker_config_{};
    effects::FeedbackerParameters stadium_feedbacker_config_{};
    bool stadium_feedbacker_enabled_ = false;
    BarberPolePhaserParameters barber_pole_phaser_config_{};
    Xr1WowFlutterParameters xr1_wow_flutter_config_{};
    TesselatorParameters tesselator_delay_config_{};
    effects::PolySustainParameters poly_sustain_config_{};
    PrimeBbdDelayParameters prime_bbd_delay_config_{};
    StudioPanDelayParameters studio_pan_delay_config_{};
    WasapiPhraseLooperConfig phrase_looper_config_{};
    WasapiGlooperConfig glooper_config_{};
    effects::ShufflingLooperParameters shuffling_looper_config_{};
    FormantFilterParameters formant_filter_config_{};
    StereoFilterParameters stereo_filter_config_{};
    effects::FractalDiatonicHarmonizerConfig fractal_diatonic_config_{};
    effects::DiatonicHarmonizerConfig diatonic_config_{};
    effects::DrumMachineParameters drum_machine_config_{};
    std::unique_ptr<Flanger> flanger_;
    std::unique_ptr<ManualThruZeroFlanger> manual_thru_zero_flanger_;
    std::unique_ptr<PlateReverb> plate_reverb_;
    std::unique_ptr<FourBandResonator> four_band_resonator_;
    std::unique_ptr<MultiDelay> multi_delay_;
    std::unique_ptr<RoomReverb> room_reverb_;
    std::unique_ptr<HallReverb> hall_reverb_;
    std::unique_ptr<SpringReverb> spring_reverb_;
    std::unique_ptr<ConvolutionReverb> convolution_reverb_;
    std::vector<float> convolution_reverb_pending_ir_;
    ConvolutionReverbParameters convolution_reverb_parameters_{};
    std::uint16_t convolution_reverb_pending_channels_ = 0U;
    std::uint32_t convolution_reverb_pending_sample_rate_ = 0U;
    std::unique_ptr<PlexDelay> plex_delay_;
    std::unique_ptr<RhythmTapDelay> rhythm_tap_delay_;
    std::unique_ptr<Chorus> chorus_;
    std::unique_ptr<Delay> standard_delay_;
    std::unique_ptr<StepTremolo> step_tremolo_;
    std::unique_ptr<StereoHarmonicTremolo> stereo_harmonic_tremolo_;
    std::unique_ptr<MiceDistortion> mice_distortion_;
    std::unique_ptr<ToneMasterTubeBiasTremolo> tone_master_tube_bias_tremolo_;
    std::unique_ptr<RotarySpeaker> rotary_speaker_;
    std::unique_ptr<effects::Feedbacker> stadium_feedbacker_;
    std::unique_ptr<BarberPolePhaser> barber_pole_phaser_;
    std::unique_ptr<Xr1WowFlutter> xr1_wow_flutter_;
    std::unique_ptr<TesselatorDelay> tesselator_delay_;
    std::unique_ptr<effects::PolySustain> poly_sustain_;
    std::unique_ptr<PrimeBbdDelay> prime_bbd_delay_;
    std::unique_ptr<StudioPanDelay> studio_pan_delay_;
    std::unique_ptr<Looper> phrase_looper_;
    std::unique_ptr<effects::Glooper> glooper_;
    std::unique_ptr<effects::ShufflingLooper> shuffling_looper_;
    std::vector<float> phrase_looper_pending_loop_;
    std::uint16_t phrase_looper_pending_channels_ = 0U;
    std::uint32_t phrase_looper_pending_sample_rate_hz_ = 0U;
    std::array<PendingPhraseLooperLayer,
               Looper::kMaximumSavedLoopFileLayers>
        phrase_looper_pending_layers_{};
    std::size_t phrase_looper_pending_layer_count_ = 0U;
    std::unique_ptr<FormantFilter> formant_filter_;
    std::unique_ptr<StereoFilter> stereo_filter_;
    std::unique_ptr<effects::FractalDiatonicHarmonizer>
        fractal_diatonic_harmonizer_;
    std::unique_ptr<effects::DiatonicHarmonizer> diatonic_harmonizer_;
    effects::PitchSequenceParameters pitch_sequence_config_{};
    std::unique_ptr<effects::PitchSequence> pitch_sequence_;
    std::unique_ptr<Effect> compressor_effect_;
    std::array<std::atomic<bool>, 5> five_band_eq_requested_enabled_{};
    std::array<bool, 5> five_band_eq_applied_enabled_{{true, true, true, true, true}};
    std::size_t rhythm_tap_delay_chain_stage_ = RealtimeEffectChain::kMaxStages;
    std::atomic<bool> rhythm_tap_delay_enabled_requested_{true};
    bool rhythm_tap_delay_enabled_applied_ = true;
    std::size_t poly_sustain_chain_stage_ = RealtimeEffectChain::kMaxStages;
    std::atomic<bool> poly_sustain_enabled_requested_{false};
    bool poly_sustain_enabled_applied_ = false;
    std::unique_ptr<effects::DrumMachine> drum_machine_;
    std::atomic<bool> prime_drum_accent_requested_pressed_{false};
    bool prime_drum_accent_applied_pressed_ = false;
    std::atomic<bool> prime_drum_muted_requested_{false};
    std::atomic<bool> prime_drum_fill_requested_{false};
    std::atomic<bool> prime_drum_next_pattern_requested_pressed_{false};
    bool prime_drum_next_pattern_applied_pressed_ = false;
    std::atomic<bool> prime_drum_outro_requested_{false};
    std::unique_ptr<XR1GlobalEQ> global_output_eq_;
    XR1GlobalEQParameters global_output_eq_parameters_{};
    PrimeRigWidth prime_rig_width_{};
    PeakLimiter peak_limiter_;
    RealtimeEffectChain chain_;
    std::atomic<float> compressor_gain_reduction_db_{0.0F};
    std::atomic<float> standard_delay_tempo_request_bpm_{0.0F};
    std::atomic<float> studio_pan_delay_tempo_request_bpm_{0.0F};
    std::atomic<bool> modulation_phase_reset_requested_{false};
    std::atomic<std::uint8_t> phrase_looper_command_requested_{0U};
    std::atomic<std::uint8_t> glooper_command_requested_{0U};
    std::atomic<std::uint8_t> shuffling_looper_command_requested_{0U};
    std::atomic<bool> phrase_looper_double_pending_{false};
    WasapiLiveEffectId selected_effect_ = WasapiLiveEffectId::peak_limiter;
    float lfo1_rate_hz_ = 0.8F;
    std::array<float, kMaxCallbackFrames * 2U> processing_scratch_{};
    std::array<float, kMaxCallbackFrames * 2U> block_mix_scratch_{};
    EffectSwitchTransition startup_transition_{};
    std::uint8_t block_mix_percent_ = kDefaultBlockMixPercent;
    bool fractal_chromatic_pitch_bypassed_ = false;
    std::atomic<bool> ready_{false};
    std::atomic<bool> callback_failed_{false};
    std::uint32_t max_callback_frames_ = 0U;
    std::uint16_t input_channels_ = 0U;
    std::uint16_t output_channels_ = 0U;
    bool compressor_external_sidechain_ = false;
    bool pedal_compressor_external_sidechain_ = false;
    bool optical_compressor_external_sidechain_ = false;
    bool fet_compressor_external_sidechain_ = false;
    MultibandCompressorParameters multiband_compressor_config_{};
    bool multiband_compressor_external_sidechain_ = false;
    FastHardGateParameters fast_hard_gate_config_{};
    FastHardGate fast_hard_gate_{};
    bool fast_hard_gate_external_sidechain_ = false;
    std::unique_ptr<NoiseGateState> noise_gate_;
    bool noise_gate_external_sidechain_ = false;
    bool gate_expander_external_sidechain_ = false;
    AutoSwellParameters auto_swell_config_{};
    AutoSwell auto_swell_{};
    bool auto_swell_external_sidechain_ = false;
    bool fractal_diatonic_external_guide_ = false;
    std::array<float, kMaxCallbackFrames> compressor_detector_scratch_{};
    bool supported_ = false;
};

static_assert(std::atomic<bool>::is_always_lock_free,
              "WASAPI callback status atomics must be lock-free");
static_assert(std::atomic<float>::is_always_lock_free,
              "WASAPI compressor-meter atomics must be lock-free");
static_assert(std::atomic<std::uint8_t>::is_always_lock_free,
              "WASAPI transport command atomics must be lock-free");

} // namespace tabletfx::audio
