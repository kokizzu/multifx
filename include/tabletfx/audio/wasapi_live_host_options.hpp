#pragma once

#include "tabletfx/audio/wasapi_live_effect_processor.hpp"

#include <array>
#include <cstddef>
#include <span>
#include <string>
#include <string_view>

namespace tabletfx::audio {

struct WasapiLiveHostOptions {
    WasapiLiveEffectId selected_effect = WasapiLiveEffectId::peak_limiter;
    std::string convolution_ir_path;
    std::string nam_model_path;
    float nam_input_compensation_db = 0.0F;
    GruntBoostParameters grunt_boost{};
    TrebleBoosterParameters treble_booster{};
    ReelDistortedParameters reel_distorted{};
    BritViceroyParameters brit_viceroy{};
    BassAttackSoftenerParameters bass_attack_softener{};
    bool bass_attack_softener_enabled = false;
    PickBurstParameters pick_burst{};
    bool pick_burst_enabled = false;
    // Chain-level shared phase source for effects opting into LFO1 routing.
    float lfo1_rate_hz = 0.8F;
    // Project-authored wet mix for the selected Windows effect block.
    unsigned block_mix_percent = 100U;
    effects::MonoGuitarSynthConfig mono_guitar_synth{};
    effects::FractalThreeVoiceSynthConfig fractal_three_voice_synth{};
    bool fractal_three_voice_synth_bypassed = false;
    WasapiGuitarGraphicEQConfig guitar_graphic_eq{};
    WasapiShelfTiltEQConfig shelf_tilt_eq{};
    WasapiADTSpreadConfig adt_spread{};
    ThreeBandDriveParameters three_band_drive{};
    GreerLightspeedParameters greer_lightspeed{};
    GateExpanderParameters gate_expander{};
    bool gate_expander_external_sidechain = false;
    AutoSwellParameters auto_swell{};
    bool auto_swell_external_sidechain = false;
    NoiseGateParameters noise_gate{};
    bool noise_gate_external_sidechain = false;
    AdaptiveNoiseReducerParameters adaptive_noise_reducer{};
    FractalChromaticPitchParameters fractal_chromatic_pitch{};
    bool fractal_chromatic_pitch_bypassed = false;
    WasapiPolyPitchShifterConfig poly_pitch_shifter{};
    WasapiFiveBandParametricEQConfig five_band_parametric_eq{};
    FlangerParameters flanger{};
    ManualThruZeroFlangerParameters manual_thru_zero_flanger{};
    effects::DrumMachineParameters prime_drum_machine{};
    PlateReverbParameters plate_reverb{};
    FourBandResonatorParameters four_band_resonator{};
    bool four_band_resonator_enabled = true;
    MultiDelayParameters multi_delay{};
    RoomReverbParameters room_reverb{};
    HallReverbParameters hall_reverb{};
    SpringReverbParameters spring_reverb{};
    PlexDelayParameters plex_delay{};
    RhythmTapDelayParameters rhythm_tap_delay{};
    ChorusParameters chorus{};
    WasapiStandardDelayConfig standard_delay{};
    StepTremoloParameters step_tremolo{};
    StereoHarmonicTremoloParameters stereo_harmonic_tremolo{};
    MiceDistortionParameters mice_distortion{};
    ToneMasterTubeBiasTremoloParameters tone_master_tube_bias_tremolo{};
    RotarySpeakerParameters rotary_speaker{};
    effects::FeedbackerParameters stadium_feedbacker{};
    bool stadium_feedbacker_enabled = false;
    BarberPolePhaserParameters barber_pole_phaser{};
    Xr1WowFlutterParameters xr1_wow_flutter{};
    TesselatorParameters tesselator_delay{};
    effects::PolySustainParameters poly_sustain{};
    PrimeBbdDelayParameters prime_bbd_delay{};
    StudioPanDelayParameters studio_pan_delay{};
    WasapiPhraseLooperConfig phrase_looper{};
    std::string phrase_looper_slot_directory = "phrase-loop-slots";
    unsigned phrase_looper_load_slot = 0U;
    unsigned phrase_looper_save_slot = 0U;
    std::array<unsigned, Looper::kMaximumSavedLoopFileLayers>
        phrase_looper_layer_slots{};
    std::size_t phrase_looper_layer_slot_count = 0U;
    tabletfx::PrePedalPitchParameters pre_pedal_pitch{};
    WasapiGlooperConfig glooper{};
    effects::ShufflingLooperParameters shuffling_looper{};
    effects::PitchSequenceParameters pitch_sequence{};
    FormantFilterParameters formant_filter{};
    StereoFilterParameters stereo_filter{};
    bool pedal_compressor_external_sidechain = false;
    bool optical_compressor_external_sidechain = false;
    bool fet_compressor_external_sidechain = false;
    MultibandCompressorParameters multiband_compressor{};
    bool multiband_compressor_external_sidechain = false;
    bool compressor_external_sidechain = false;
    FastHardGateParameters fast_hard_gate{};
    bool fast_hard_gate_external_sidechain = false;
    bool fractal_diatonic_external_guide = false;
    effects::FractalDiatonicHarmonizerConfig fractal_diatonic_harmonizer{};
    effects::DiatonicHarmonizerConfig diatonic_harmonizer{};
    XR1GlobalEQParameters output_eq{};
    float prime_rig_width_percent = PrimeRigWidth::kDefaultPercent;

    WasapiLiveHostOptions() noexcept {
        output_eq.bypass = true;
        pre_pedal_pitch.semitones = 12;
    }
};

// Parse command-line arguments after argv[0]. The output is only changed on
// success. Output EQ starts master-bypassed; an active band automatically
// enables it unless --output-eq-bypass explicitly overrides that choice.
[[nodiscard]] bool parse_wasapi_live_host_options(
    std::span<const std::string_view> arguments,
    WasapiLiveHostOptions& options,
    std::string& error);

} // namespace tabletfx::audio
