#include "tabletfx/audio/wasapi_live_effect_processor.hpp"

#include "tabletfx/channel_conversion.hpp"

#include <algorithm>
#include <cmath>
#include <span>

namespace tabletfx::audio {
namespace {

constexpr std::uint32_t kMinimumSampleRate = 8000U;
constexpr std::uint32_t kMaximumSampleRate = 192000U;
constexpr std::uint16_t kMaximumBackendChannels = 8U;
constexpr float kLimiterCeilingDb = -1.0F;
constexpr float kLimiterReleaseMs = 80.0F;

[[nodiscard]] bool supported_processor_channels(
    std::uint16_t channels) noexcept {
    return channels == 1U || channels == 2U;
}

[[nodiscard]] bool supported_guitar_graphic_eq_layout(
    GuitarGraphicEQLayout layout) noexcept {
    return layout == GuitarGraphicEQLayout::FiveBand ||
           layout == GuitarGraphicEQLayout::SevenBand ||
           layout == GuitarGraphicEQLayout::TenBand;
}

[[nodiscard]] bool supported_shelf_tilt_mode(ShelfTiltMode mode) noexcept {
    return mode == ShelfTiltMode::LowShelf ||
           mode == ShelfTiltMode::HighShelf || mode == ShelfTiltMode::Tilt ||
           mode == ShelfTiltMode::ToneTilt;
}

[[nodiscard]] bool supported_shelf_tilt_config(
    const WasapiShelfTiltEQConfig& config) noexcept {
    if (!supported_shelf_tilt_mode(config.mode) ||
        !std::isfinite(config.frequency_hz) ||
        !std::isfinite(config.gain_db) ||
        config.frequency_hz < ShelfTiltEQ::kMinimumFrequencyHz ||
        config.frequency_hz > 20000.0F) {
        return false;
    }
    if (config.mode == ShelfTiltMode::ToneTilt) {
        return config.frequency_hz == ShelfTiltEQ::kToneTiltPivotHz &&
               config.gain_db >= ShelfTiltEQ::kToneTiltMinimumGainDb &&
               config.gain_db <= ShelfTiltEQ::kToneTiltMaximumGainDb;
    }
    return config.gain_db >= ShelfTiltEQ::kMinimumGainDb &&
           config.gain_db <= ShelfTiltEQ::kMaximumGainDb;
}

[[nodiscard]] bool supported_adt_spread_config(
    const WasapiADTSpreadConfig& config) noexcept {
    return std::isfinite(config.offset_ms) &&
           std::isfinite(config.wobble_percent) &&
           std::isfinite(config.crossover_hz) && std::isfinite(config.mix) &&
           config.offset_ms >= WasapiADTSpreadConfig::kMinimumOffsetMs &&
           config.offset_ms <= WasapiADTSpreadConfig::kMaximumOffsetMs &&
           config.wobble_percent >= 0.0F &&
           config.wobble_percent <=
               WasapiADTSpreadConfig::kMaximumWobblePercent &&
           config.crossover_hz >=
               WasapiADTSpreadConfig::kMinimumCrossoverHz &&
           config.crossover_hz <=
               WasapiADTSpreadConfig::kMaximumCrossoverHz &&
           config.mix >= 0.0F && config.mix <= 1.0F;
}

[[nodiscard]] bool supported_three_band_drive_parameters(
    const ThreeBandDriveParameters& parameters,
    const float sample_rate_hz) noexcept {
    const float low_mid_max = std::min(1000.0F, sample_rate_hz * 0.12F);
    const float mid_high_max = sample_rate_hz * 0.40F;
    const bool valid_mid_character =
        parameters.mid_character == ThreeBandDriveCharacter::Soft ||
        parameters.mid_character == ThreeBandDriveCharacter::Tube ||
        parameters.mid_character == ThreeBandDriveCharacter::Grind ||
        parameters.mid_character == ThreeBandDriveCharacter::Fuzz;
    const bool valid_high_character =
        parameters.high_character == ThreeBandDriveCharacter::Soft ||
        parameters.high_character == ThreeBandDriveCharacter::Tube ||
        parameters.high_character == ThreeBandDriveCharacter::Fizz;
    return std::isfinite(parameters.low_mid_crossover_hz) &&
           std::isfinite(parameters.mid_high_crossover_hz) &&
           std::isfinite(parameters.mid_drive) &&
           std::isfinite(parameters.high_drive) &&
           std::isfinite(parameters.low_level_db) &&
           std::isfinite(parameters.mid_level_db) &&
           std::isfinite(parameters.high_level_db) &&
           parameters.low_mid_crossover_hz >= 40.0F &&
           parameters.low_mid_crossover_hz <= low_mid_max &&
           parameters.mid_high_crossover_hz >=
               parameters.low_mid_crossover_hz + 100.0F &&
           parameters.mid_high_crossover_hz <= mid_high_max &&
           parameters.mid_drive >= 0.0F && parameters.mid_drive <= 4.0F &&
           parameters.high_drive >= 0.0F && parameters.high_drive <= 4.0F &&
           parameters.low_level_db >= -24.0F &&
           parameters.low_level_db <= 12.0F &&
           parameters.mid_level_db >= -24.0F &&
           parameters.mid_level_db <= 12.0F &&
           parameters.high_level_db >= -24.0F &&
           parameters.high_level_db <= 12.0F && valid_mid_character &&
           valid_high_character;
}

[[nodiscard]] bool has_modulation_phase_reset_hook(
    WasapiLiveEffectId effect) noexcept {
    switch (effect) {
    case WasapiLiveEffectId::chorus:
    case WasapiLiveEffectId::flanger:
    case WasapiLiveEffectId::manual_thru_zero_flanger:
    case WasapiLiveEffectId::step_tremolo:
    case WasapiLiveEffectId::stereo_harmonic_tremolo:
    case WasapiLiveEffectId::tone_master_tube_bias_tremolo:
    case WasapiLiveEffectId::barber_pole_phaser:
    case WasapiLiveEffectId::xr1_wow_flutter:
        return true;
    default:
        return false;
    }
}

} // namespace

bool parse_wasapi_live_effect_id(std::string_view text,
                                WasapiLiveEffectId& effect) noexcept {
    if (text == "clean-boost") {
        effect = WasapiLiveEffectId::clean_boost;
        return true;
    }
    if (text == "grunt-boost-project-authored") {
        effect = WasapiLiveEffectId::grunt_boost_project_authored;
        return true;
    }
    if (text == "treble-booster") {
        effect = WasapiLiveEffectId::treble_booster;
        return true;
    }
    if (text == "reel-distorted") {
        effect = WasapiLiveEffectId::reel_distorted;
        return true;
    }
    if (text == "brit-viceroy") {
        effect = WasapiLiveEffectId::brit_viceroy;
        return true;
    }
    if (text == "bass-attack-softener") {
        effect = WasapiLiveEffectId::bass_attack_softener;
        return true;
    }
    if (text == "pick-burst") {
        effect = WasapiLiveEffectId::pick_burst;
        return true;
    }
    if (text == "peak-limiter") {
        effect = WasapiLiveEffectId::peak_limiter;
        return true;
    }
    if (text == "pedal-compressor") {
        effect = WasapiLiveEffectId::pedal_compressor;
        return true;
    }
    if (text == "compressor") {
        effect = WasapiLiveEffectId::compressor;
        return true;
    }
    if (text == "optical-compressor") {
        effect = WasapiLiveEffectId::optical_compressor;
        return true;
    }
    if (text == "fet-compressor") {
        effect = WasapiLiveEffectId::fet_compressor;
        return true;
    }
    if (text == "multiband-compressor") {
        effect = WasapiLiveEffectId::multiband_compressor;
        return true;
    }
    if (text == "audio-driven-synth") {
        effect = WasapiLiveEffectId::audio_driven_synth;
        return true;
    }
    if (text == "prime-drum-machine") {
        effect = WasapiLiveEffectId::prime_drum_machine;
        return true;
    }
    if (text == "prime-drum-machine-count-in") {
        effect = WasapiLiveEffectId::prime_drum_machine_count_in;
        return true;
    }
    if (text == "mono-guitar-synth") {
        effect = WasapiLiveEffectId::mono_guitar_synth;
        return true;
    }
    if (text == "fractal-three-voice-synth") {
        effect = WasapiLiveEffectId::fractal_three_voice_synth;
        return true;
    }
    if (text == "guitar-graphic-eq") {
        effect = WasapiLiveEffectId::guitar_graphic_eq;
        return true;
    }
    if (text == "shelf-tilt-eq") {
        effect = WasapiLiveEffectId::shelf_tilt_eq;
        return true;
    }
    if (text == "adt-spread") {
        effect = WasapiLiveEffectId::adt_spread;
        return true;
    }
    if (text == "three-band-drive") {
        effect = WasapiLiveEffectId::three_band_drive;
        return true;
    }
    if (text == "greer-lightspeed") {
        effect = WasapiLiveEffectId::greer_lightspeed;
        return true;
    }
    if (text == "gate-expander") {
        effect = WasapiLiveEffectId::gate_expander;
        return true;
    }
    if (text == "adaptive-noise-reducer") {
        effect = WasapiLiveEffectId::adaptive_noise_reducer;
        return true;
    }
    if (text == "fractal-chromatic-pitch") {
        effect = WasapiLiveEffectId::fractal_chromatic_pitch;
        return true;
    }
    if (text == "poly-pitch-shifter") {
        effect = WasapiLiveEffectId::poly_pitch_shifter;
        return true;
    }
    if (text == "five-band-parametric-eq") {
        effect = WasapiLiveEffectId::five_band_parametric_eq;
        return true;
    }
    if (text == "flanger") {
        effect = WasapiLiveEffectId::flanger;
        return true;
    }
    if (text == "manual-thru-zero-flanger") {
        effect = WasapiLiveEffectId::manual_thru_zero_flanger;
        return true;
    }
    if (text == "plate-reverb") {
        effect = WasapiLiveEffectId::plate_reverb;
        return true;
    }
    if (text == "four-band-resonator") {
        effect = WasapiLiveEffectId::four_band_resonator;
        return true;
    }
    if (text == "multi-delay") {
        effect = WasapiLiveEffectId::multi_delay;
        return true;
    }
    if (text == "room-reverb") {
        effect = WasapiLiveEffectId::room_reverb;
        return true;
    }
    if (text == "hall-reverb") {
        effect = WasapiLiveEffectId::hall_reverb;
        return true;
    }
    if (text == "spring-reverb") {
        effect = WasapiLiveEffectId::spring_reverb;
        return true;
    }
    if (text == "plex-delay") {
        effect = WasapiLiveEffectId::plex_delay;
        return true;
    }
    if (text == "rhythm-tap-delay") {
        effect = WasapiLiveEffectId::rhythm_tap_delay;
        return true;
    }
    if (text == "chorus") {
        effect = WasapiLiveEffectId::chorus;
        return true;
    }
    if (text == "delay") {
        effect = WasapiLiveEffectId::delay;
        return true;
    }
    if (text == "step-tremolo") {
        effect = WasapiLiveEffectId::step_tremolo;
        return true;
    }
    if (text == "pitch-sequence") {
        effect = WasapiLiveEffectId::pitch_sequence;
        return true;
    }
    if (text == "stereo-harmonic-tremolo") {
        effect = WasapiLiveEffectId::stereo_harmonic_tremolo;
        return true;
    }
    if (text == "mice-distortion") {
        effect = WasapiLiveEffectId::mice_distortion;
        return true;
    }
    if (text == "tone-master-tube-bias-tremolo") {
        effect = WasapiLiveEffectId::tone_master_tube_bias_tremolo;
        return true;
    }
    if (text == "stadium-feedbacker") {
        effect = WasapiLiveEffectId::stadium_feedbacker;
        return true;
    }
    if (text == "barber-pole-phaser") {
        effect = WasapiLiveEffectId::barber_pole_phaser;
        return true;
    }
    if (text == "xr1-wow-flutter") {
        effect = WasapiLiveEffectId::xr1_wow_flutter;
        return true;
    }
    if (text == "tesselator-delay") {
        effect = WasapiLiveEffectId::tesselator_delay;
        return true;
    }
    if (text == "poly-sustain") {
        effect = WasapiLiveEffectId::poly_sustain;
        return true;
    }
    if (text == "prime-bbd-delay") {
        effect = WasapiLiveEffectId::prime_bbd_delay;
        return true;
    }
    if (text == "studio-pan-delay") {
        effect = WasapiLiveEffectId::studio_pan_delay;
        return true;
    }
    if (text == "phrase-looper") {
        effect = WasapiLiveEffectId::phrase_looper;
        return true;
    }
    if (text == "glooper") {
        effect = WasapiLiveEffectId::glooper;
        return true;
    }
    if (text == "formant-filter") {
        effect = WasapiLiveEffectId::formant_filter;
        return true;
    }
    if (text == "fractal-diatonic-harmonizer") {
        effect = WasapiLiveEffectId::fractal_diatonic_harmonizer;
        return true;
    }
    if (text == "diatonic-harmonizer") {
        effect = WasapiLiveEffectId::diatonic_harmonizer;
        return true;
    }
    if (text == "auto-swell") {
        effect = WasapiLiveEffectId::auto_swell;
        return true;
    }
    if (text == "fast-hard-gate") {
        effect = WasapiLiveEffectId::fast_hard_gate;
        return true;
    }
    if (text == "noise-gate") {
        effect = WasapiLiveEffectId::noise_gate;
        return true;
    }
    if (text == "convolution-reverb") {
        effect = WasapiLiveEffectId::convolution_reverb;
        return true;
    }
    if (text == "stereo-filter") {
        effect = WasapiLiveEffectId::stereo_filter;
        return true;
    }
    if (text == "shuffling-looper") {
        effect = WasapiLiveEffectId::shuffling_looper;
        return true;
    }
    if (text == "nam-amp") {
        effect = WasapiLiveEffectId::nam_amp;
        return true;
    }
    if (text == "rotary-speaker") {
        effect = WasapiLiveEffectId::rotary_speaker;
        return true;
    }
    return false;
}

std::string_view wasapi_live_effect_id(WasapiLiveEffectId effect) noexcept {
    switch (effect) {
    case WasapiLiveEffectId::clean_boost:
        return "clean-boost";
    case WasapiLiveEffectId::grunt_boost_project_authored:
        return "grunt-boost-project-authored";
    case WasapiLiveEffectId::treble_booster:
        return "treble-booster";
    case WasapiLiveEffectId::reel_distorted:
        return "reel-distorted";
    case WasapiLiveEffectId::brit_viceroy:
        return "brit-viceroy";
    case WasapiLiveEffectId::bass_attack_softener:
        return "bass-attack-softener";
    case WasapiLiveEffectId::pick_burst:
        return "pick-burst";
    case WasapiLiveEffectId::peak_limiter:
        return "peak-limiter";
    case WasapiLiveEffectId::pedal_compressor:
        return "pedal-compressor";
    case WasapiLiveEffectId::compressor:
        return "compressor";
    case WasapiLiveEffectId::optical_compressor:
        return "optical-compressor";
    case WasapiLiveEffectId::fet_compressor:
        return "fet-compressor";
    case WasapiLiveEffectId::multiband_compressor:
        return "multiband-compressor";
    case WasapiLiveEffectId::audio_driven_synth:
        return "audio-driven-synth";
    case WasapiLiveEffectId::prime_drum_machine:
        return "prime-drum-machine";
    case WasapiLiveEffectId::prime_drum_machine_count_in:
        return "prime-drum-machine-count-in";
    case WasapiLiveEffectId::mono_guitar_synth:
        return "mono-guitar-synth";
    case WasapiLiveEffectId::fractal_three_voice_synth:
        return "fractal-three-voice-synth";
    case WasapiLiveEffectId::guitar_graphic_eq:
        return "guitar-graphic-eq";
    case WasapiLiveEffectId::shelf_tilt_eq:
        return "shelf-tilt-eq";
    case WasapiLiveEffectId::adt_spread:
        return "adt-spread";
    case WasapiLiveEffectId::three_band_drive:
        return "three-band-drive";
    case WasapiLiveEffectId::greer_lightspeed:
        return "greer-lightspeed";
    case WasapiLiveEffectId::gate_expander:
        return "gate-expander";
    case WasapiLiveEffectId::adaptive_noise_reducer:
        return "adaptive-noise-reducer";
    case WasapiLiveEffectId::fractal_chromatic_pitch:
        return "fractal-chromatic-pitch";
    case WasapiLiveEffectId::poly_pitch_shifter:
        return "poly-pitch-shifter";
    case WasapiLiveEffectId::five_band_parametric_eq:
        return "five-band-parametric-eq";
    case WasapiLiveEffectId::manual_thru_zero_flanger:
        return "manual-thru-zero-flanger";
    case WasapiLiveEffectId::flanger:
        return "flanger";
    case WasapiLiveEffectId::plate_reverb:
        return "plate-reverb";
    case WasapiLiveEffectId::four_band_resonator:
        return "four-band-resonator";
    case WasapiLiveEffectId::multi_delay:
        return "multi-delay";
    case WasapiLiveEffectId::room_reverb:
        return "room-reverb";
    case WasapiLiveEffectId::hall_reverb:
        return "hall-reverb";
    case WasapiLiveEffectId::spring_reverb:
        return "spring-reverb";
    case WasapiLiveEffectId::plex_delay:
        return "plex-delay";
    case WasapiLiveEffectId::rhythm_tap_delay:
        return "rhythm-tap-delay";
    case WasapiLiveEffectId::chorus:
        return "chorus";
    case WasapiLiveEffectId::delay:
        return "delay";
    case WasapiLiveEffectId::step_tremolo:
        return "step-tremolo";
    case WasapiLiveEffectId::pitch_sequence:
        return "pitch-sequence";
    case WasapiLiveEffectId::stereo_harmonic_tremolo:
        return "stereo-harmonic-tremolo";
    case WasapiLiveEffectId::mice_distortion:
        return "mice-distortion";
    case WasapiLiveEffectId::tone_master_tube_bias_tremolo:
        return "tone-master-tube-bias-tremolo";
    case WasapiLiveEffectId::stadium_feedbacker:
        return "stadium-feedbacker";
    case WasapiLiveEffectId::barber_pole_phaser:
        return "barber-pole-phaser";
    case WasapiLiveEffectId::xr1_wow_flutter:
        return "xr1-wow-flutter";
    case WasapiLiveEffectId::tesselator_delay:
        return "tesselator-delay";
    case WasapiLiveEffectId::poly_sustain:
        return "poly-sustain";
    case WasapiLiveEffectId::prime_bbd_delay:
        return "prime-bbd-delay";
    case WasapiLiveEffectId::studio_pan_delay:
        return "studio-pan-delay";
    case WasapiLiveEffectId::phrase_looper:
        return "phrase-looper";
    case WasapiLiveEffectId::glooper:
        return "glooper";
    case WasapiLiveEffectId::formant_filter:
        return "formant-filter";
    case WasapiLiveEffectId::fractal_diatonic_harmonizer:
        return "fractal-diatonic-harmonizer";
    case WasapiLiveEffectId::diatonic_harmonizer:
        return "diatonic-harmonizer";
    case WasapiLiveEffectId::auto_swell:
        return "auto-swell";
    case WasapiLiveEffectId::noise_gate:
        return "noise-gate";
    case WasapiLiveEffectId::fast_hard_gate:
        return "fast-hard-gate";
    case WasapiLiveEffectId::convolution_reverb:
        return "convolution-reverb";
    case WasapiLiveEffectId::stereo_filter:
        return "stereo-filter";
    case WasapiLiveEffectId::shuffling_looper:
        return "shuffling-looper";
    case WasapiLiveEffectId::nam_amp:
        return "nam-amp";
    case WasapiLiveEffectId::rotary_speaker:
        return "rotary-speaker";
    }
    return {};
}

WasapiLiveEffectProcessor::WasapiLiveEffectProcessor(
    WasapiLiveEffectId effect,
    effects::MonoGuitarSynthConfig mono_guitar_synth_config,
    WasapiGuitarGraphicEQConfig guitar_graphic_eq_config,
    GreerLightspeedParameters greer_lightspeed_config,
    GateExpanderParameters gate_expander_config,
    AdaptiveNoiseReducerParameters adaptive_noise_reducer_config,
    FractalChromaticPitchParameters fractal_chromatic_pitch_config,
    WasapiFiveBandParametricEQConfig five_band_eq_config,
    ManualThruZeroFlangerParameters manual_thru_zero_flanger_config,
    effects::DrumMachineParameters drum_machine_config,
    PlateReverbParameters plate_reverb_config,
    FourBandResonatorParameters four_band_resonator_config,
    MultiDelayParameters multi_delay_config,
    RoomReverbParameters room_reverb_config,
    PlexDelayParameters plex_delay_config,
    bool four_band_resonator_enabled,
    RhythmTapDelayParameters rhythm_tap_delay_config,
    ChorusParameters chorus_config,
    WasapiStandardDelayConfig standard_delay_config,
    HallReverbParameters hall_reverb_config,
    PrimeBbdDelayParameters prime_bbd_delay_config,
    SpringReverbParameters spring_reverb_config) noexcept
    : clean_boost_(0.0F, 48000.0F, 10.0F),
      audio_driven_synth_(48000.0F),
      mono_guitar_synth_config_(mono_guitar_synth_config),
      guitar_graphic_eq_config_(guitar_graphic_eq_config),
      greer_lightspeed_config_(greer_lightspeed_config),
      gate_expander_config_(gate_expander_config),
      gate_expander_(48000.0F, gate_expander_config),
      adaptive_noise_reducer_config_(adaptive_noise_reducer_config),
      adaptive_noise_reducer_(48000.0F, adaptive_noise_reducer_config),
      fractal_chromatic_pitch_config_(fractal_chromatic_pitch_config),
      five_band_eq_config_(five_band_eq_config),
      manual_thru_zero_flanger_config_(manual_thru_zero_flanger_config),
      plate_reverb_config_(plate_reverb_config),
      four_band_resonator_config_(four_band_resonator_config),
      four_band_resonator_enabled_(four_band_resonator_enabled),
      multi_delay_config_(multi_delay_config),
      room_reverb_config_(room_reverb_config),
      hall_reverb_config_(hall_reverb_config),
      spring_reverb_config_(spring_reverb_config),
      plex_delay_config_(plex_delay_config),
      rhythm_tap_delay_config_(rhythm_tap_delay_config),
      chorus_config_(chorus_config),
      standard_delay_config_(standard_delay_config),
      prime_bbd_delay_config_(prime_bbd_delay_config),
      drum_machine_config_(drum_machine_config),
      peak_limiter_(48000.0F, kLimiterCeilingDb, kLimiterReleaseMs),
      selected_effect_(effect) {
    global_output_eq_parameters_.bypass = true;
    if (wasapi_live_effect_id(effect).empty()) {
        return;
    }

    if (effect == WasapiLiveEffectId::clean_boost &&
        !chain_.add(clean_boost_, true)) {
        return;
    }
    if (effect == WasapiLiveEffectId::audio_driven_synth &&
        !chain_.add(audio_driven_synth_, true)) {
        return;
    }
    if (effect == WasapiLiveEffectId::gate_expander &&
        !chain_.add(gate_expander_, true)) {
        return;
    }
    if (effect == WasapiLiveEffectId::adaptive_noise_reducer &&
        !chain_.add(adaptive_noise_reducer_, true)) {
        return;
    }
    if (effect == WasapiLiveEffectId::noise_gate) {
        try {
            noise_gate_ = std::make_unique<NoiseGateState>();
        } catch (...) {
            return;
        }
        if (!chain_.add(noise_gate_->effect, true)) {
            noise_gate_.reset();
            return;
        }
    }
    if (effect == WasapiLiveEffectId::auto_swell &&
        !chain_.add(auto_swell_, true)) {
        return;
    }
    if (effect == WasapiLiveEffectId::guitar_graphic_eq &&
        (!supported_guitar_graphic_eq_layout(guitar_graphic_eq_config_.layout) ||
         (guitar_graphic_eq_config_.bandwidth_mode !=
              GuitarGraphicEQBandwidthMode::ConstantQ &&
          guitar_graphic_eq_config_.bandwidth_mode !=
              GuitarGraphicEQBandwidthMode::VariableQ) ||
         (guitar_graphic_eq_config_.outer_band_mode !=
              GuitarGraphicEQOuterBandMode::Peaking &&
          guitar_graphic_eq_config_.outer_band_mode !=
              GuitarGraphicEQOuterBandMode::Shelving) ||
         !std::isfinite(guitar_graphic_eq_config_.master_q) ||
         guitar_graphic_eq_config_.master_q < GuitarGraphicEQ::kMinimumMasterQ ||
         guitar_graphic_eq_config_.master_q > GuitarGraphicEQ::kMaximumMasterQ)) {
        return;
    }
    if (effect == WasapiLiveEffectId::prime_drum_machine ||
        effect == WasapiLiveEffectId::prime_drum_machine_count_in) {
        try {
            drum_machine_ = std::make_unique<effects::DrumMachine>(
                48000.0F, 2U, drum_machine_config_);
        } catch (...) {
            return;
        }
        if (!chain_.add(*drum_machine_, true)) return;
    }
    supported_ = true;
}

bool WasapiLiveEffectProcessor::configure_global_output_eq(
    const XR1GlobalEQParameters& parameters) noexcept {
    if (!supported_ || ready_.load(std::memory_order_acquire)) {
        return false;
    }
    global_output_eq_parameters_ = parameters;
    if (global_output_eq_) {
        global_output_eq_->configure(parameters);
    }
    return true;
}

bool WasapiLiveEffectProcessor::configure_prime_rig_width(
    const float width_percent) noexcept {
    return supported_ && !ready_.load(std::memory_order_acquire) &&
           prime_rig_width_.configure(width_percent);
}

bool WasapiLiveEffectProcessor::configure_lfo1_rate_hz(
    const float rate_hz) noexcept {
    if (!supported_ || ready_.load(std::memory_order_acquire) ||
        !std::isfinite(rate_hz) ||
        rate_hz < Lfo1Controller::kMinimumRateHz ||
        rate_hz > Lfo1Controller::kMaximumRateHz) {
        return false;
    }
    lfo1_rate_hz_ = rate_hz;
    return true;
}

bool WasapiLiveEffectProcessor::configure_block_mix_percent(
    const std::uint32_t wet_percent) noexcept {
    if (!supported_ || ready_.load(std::memory_order_acquire) ||
        wet_percent > 100U ||
        (selected_effect_ == WasapiLiveEffectId::peak_limiter &&
         wet_percent != kDefaultBlockMixPercent)) {
        return false;
    }
    block_mix_percent_ = static_cast<std::uint8_t>(wet_percent);
    return true;
}

bool WasapiLiveEffectProcessor::configure_fractal_chromatic_pitch_bypassed(
    const bool bypassed) noexcept {
    if (!supported_ || ready_.load(std::memory_order_acquire) ||
        selected_effect_ != WasapiLiveEffectId::fractal_chromatic_pitch) {
        return false;
    }
    fractal_chromatic_pitch_bypassed_ = bypassed;
    return true;
}

bool WasapiLiveEffectProcessor::configure_grunt_boost(
    const GruntBoostParameters& parameters) noexcept {
    if (!supported_ ||
        selected_effect_ != WasapiLiveEffectId::grunt_boost_project_authored ||
        ready_.load(std::memory_order_acquire) ||
        !std::isfinite(parameters.gain_db) || parameters.gain_db < 0.0F ||
        parameters.gain_db > 20.0F) {
        return false;
    }
    grunt_boost_parameters_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_treble_booster(
    const TrebleBoosterParameters& parameters) noexcept {
    if (!supported_ ||
        selected_effect_ != WasapiLiveEffectId::treble_booster ||
        ready_.load(std::memory_order_acquire) ||
        !std::isfinite(parameters.cutoff_hz) ||
        !std::isfinite(parameters.boost_db) ||
        !std::isfinite(parameters.level_db) ||
        !std::isfinite(parameters.mix) ||
        !std::isfinite(parameters.smoothing_ms) ||
        parameters.cutoff_hz < 200.0F || parameters.cutoff_hz > 1800.0F ||
        parameters.boost_db < 0.0F || parameters.boost_db > 18.0F ||
        parameters.level_db < -24.0F || parameters.level_db > 12.0F ||
        parameters.mix < 0.0F || parameters.mix > 1.0F ||
        parameters.smoothing_ms < 0.0F || parameters.smoothing_ms > 100.0F) {
        return false;
    }
    treble_booster_parameters_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_reel_distorted(
    const ReelDistortedParameters& parameters) noexcept {
    if (!supported_ ||
        selected_effect_ != WasapiLiveEffectId::reel_distorted ||
        ready_.load(std::memory_order_acquire) ||
        !std::isfinite(parameters.saturation) ||
        !std::isfinite(parameters.tape_speed) ||
        !std::isfinite(parameters.texture) ||
        !std::isfinite(parameters.low_cut_hz) ||
        !std::isfinite(parameters.high_cut) ||
        !std::isfinite(parameters.level_db) ||
        parameters.saturation < 0.0F || parameters.saturation > 1.0F ||
        parameters.tape_speed < 0.0F || parameters.tape_speed > 1.0F ||
        parameters.texture < 0.0F || parameters.texture > 1.0F ||
        parameters.low_cut_hz < 0.0F || parameters.low_cut_hz > 300.0F ||
        parameters.high_cut < 0.0F || parameters.high_cut > 1.0F ||
        parameters.level_db < -24.0F || parameters.level_db > 12.0F) {
        return false;
    }
    reel_distorted_parameters_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_brit_viceroy(
    const BritViceroyParameters& parameters) noexcept {
    if (!supported_ || selected_effect_ != WasapiLiveEffectId::brit_viceroy ||
        ready_.load(std::memory_order_acquire) ||
        !std::isfinite(parameters.gain) ||
        !std::isfinite(parameters.bass_db) ||
        !std::isfinite(parameters.mid_db) ||
        !std::isfinite(parameters.treble_db) ||
        !std::isfinite(parameters.volume) ||
        !std::isfinite(parameters.level_db) ||
        (parameters.diodes != BritViceroyDiodeMode::symmetric &&
         parameters.diodes != BritViceroyDiodeMode::asymmetric) ||
        parameters.gain < 0.0F || parameters.gain > 1.0F ||
        parameters.bass_db < -12.0F || parameters.bass_db > 12.0F ||
        parameters.mid_db < -12.0F || parameters.mid_db > 12.0F ||
        parameters.treble_db < -12.0F || parameters.treble_db > 12.0F ||
        parameters.volume < 0.0F || parameters.volume > 1.0F ||
        parameters.level_db < -24.0F || parameters.level_db > 12.0F) {
        return false;
    }
    brit_viceroy_parameters_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_bass_attack_softener(
    const BassAttackSoftenerParameters& parameters,
    const bool enabled) noexcept {
    if (!supported_ ||
        selected_effect_ != WasapiLiveEffectId::bass_attack_softener ||
        ready_.load(std::memory_order_acquire) ||
        !std::isfinite(parameters.sensitivity) ||
        !std::isfinite(parameters.softening) ||
        !std::isfinite(parameters.tone_hz) ||
        !std::isfinite(parameters.mix) ||
        !std::isfinite(parameters.level_db) ||
        !std::isfinite(parameters.smoothing_ms) ||
        parameters.sensitivity < 0.25F || parameters.sensitivity > 4.0F ||
        parameters.softening < 0.0F || parameters.softening > 1.0F ||
        parameters.tone_hz < 800.0F || parameters.tone_hz > 18000.0F ||
        parameters.mix < 0.0F || parameters.mix > 1.0F ||
        parameters.level_db < -24.0F || parameters.level_db > 12.0F ||
        parameters.smoothing_ms < 0.0F || parameters.smoothing_ms > 100.0F) {
        return false;
    }
    bass_attack_softener_parameters_ = parameters;
    bass_attack_softener_startup_enabled_ = enabled;
    return true;
}

bool WasapiLiveEffectProcessor::configure_pick_burst(
    const PickBurstParameters& parameters,
    const bool enabled) noexcept {
    if (!supported_ ||
        selected_effect_ != WasapiLiveEffectId::pick_burst ||
        ready_.load(std::memory_order_acquire) ||
        !std::isfinite(parameters.threshold_db) ||
        !std::isfinite(parameters.decay_ms) ||
        !std::isfinite(parameters.power) ||
        !std::isfinite(parameters.tone_hz) ||
        !std::isfinite(parameters.mix) ||
        !std::isfinite(parameters.level_db) ||
        parameters.threshold_db < -48.0F || parameters.threshold_db > -6.0F ||
        parameters.decay_ms < 80.0F || parameters.decay_ms > 1200.0F ||
        parameters.power < 0.0F || parameters.power > 1.0F ||
        parameters.tone_hz < 300.0F || parameters.tone_hz > 12000.0F ||
        parameters.mix < 0.0F || parameters.mix > 1.0F ||
        parameters.level_db < -24.0F || parameters.level_db > 12.0F) {
        return false;
    }
    pick_burst_parameters_ = parameters;
    pick_burst_startup_enabled_ = enabled;
    return true;
}

bool WasapiLiveEffectProcessor::configure_shelf_tilt_eq(
    const WasapiShelfTiltEQConfig& config) noexcept {
    if (!supported_ ||
        selected_effect_ != WasapiLiveEffectId::shelf_tilt_eq ||
        ready_.load(std::memory_order_acquire) ||
        !supported_shelf_tilt_config(config)) {
        return false;
    }
    shelf_tilt_eq_config_ = config;
    return true;
}

bool WasapiLiveEffectProcessor::configure_adt_spread(
    const WasapiADTSpreadConfig& config) noexcept {
    if (!supported_ || selected_effect_ != WasapiLiveEffectId::adt_spread ||
        ready_.load(std::memory_order_acquire) ||
        !supported_adt_spread_config(config)) {
        return false;
    }
    adt_spread_config_ = config;
    return true;
}

bool WasapiLiveEffectProcessor::configure_three_band_drive(
    const ThreeBandDriveParameters& parameters) noexcept {
    if (!supported_ ||
        selected_effect_ != WasapiLiveEffectId::three_band_drive ||
        ready_.load(std::memory_order_acquire) ||
        !supported_three_band_drive_parameters(parameters, 192000.0F)) {
        return false;
    }
    three_band_drive_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_nam_model_path(
    const std::string_view path,
    const float input_compensation_db) noexcept {
    if (!supported_ || selected_effect_ != WasapiLiveEffectId::nam_amp ||
        ready_.load(std::memory_order_acquire) || path.empty() ||
        path.find('\0') != std::string_view::npos ||
        !std::isfinite(input_compensation_db) ||
        input_compensation_db < -24.0F || input_compensation_db > 24.0F) {
        return false;
    }
    try {
        nam_model_path_.assign(path);
        nam_input_compensation_db_ = input_compensation_db;
    } catch (...) {
        return false;
    }
    return true;
}

bool WasapiLiveEffectProcessor::set_nam_model_enabled(
    const bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::nam_amp || !nam_model_ ||
        nam_model_chain_stage_ >= chain_.size() ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    nam_model_enabled_requested_.store(enabled, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::configure_poly_pitch_shifter(
    const WasapiPolyPitchShifterConfig& config) noexcept {
    if (!supported_ ||
        selected_effect_ != WasapiLiveEffectId::poly_pitch_shifter ||
        ready_.load(std::memory_order_acquire) ||
        !std::isfinite(config.target_semitones) ||
        !std::isfinite(config.expression_position) ||
        !std::isfinite(config.mix) || !std::isfinite(config.level_db) ||
        config.target_semitones < -24.0F ||
        config.target_semitones > 24.0F ||
        config.expression_position < 0.0F ||
        config.expression_position > 1.0F || config.mix < 0.0F ||
        config.mix > 1.0F || config.level_db < -24.0F ||
        config.level_db > 12.0F) {
        return false;
    }
    poly_pitch_shifter_config_ = config;
    return true;
}

bool WasapiLiveEffectProcessor::configure_pre_pedal_pitch(
    const PrePedalPitchParameters& parameters) noexcept {
    if (!supported_ || ready_.load(std::memory_order_acquire) ||
        !valid_pre_pedal_pitch_parameters(parameters)) {
        return false;
    }
    pre_pedal_pitch_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::set_pre_pedal_pitch_parameters(
    const PrePedalPitchParameters& parameters) noexcept {
    if (!ready_.load(std::memory_order_acquire) || !pre_pedal_pitch_ ||
        !valid_pre_pedal_pitch_parameters(parameters)) {
        return false;
    }
    return pre_pedal_pitch_->set_parameters(parameters);
}

bool WasapiLiveEffectProcessor::set_poly_pitch_shifter_position(
    const float position) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::poly_pitch_shifter ||
        !ready_.load(std::memory_order_acquire) ||
        !std::isfinite(position) || position < 0.0F || position > 1.0F) {
        return false;
    }
    poly_pitch_shifter_position_requested_.store(
        position, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::configure_step_tremolo(
    const StepTremoloParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::step_tremolo ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    step_tremolo_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_flanger(
    const FlangerParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::flanger ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    flanger_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_pitch_sequence(
    const effects::PitchSequenceParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::pitch_sequence ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    pitch_sequence_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_stereo_harmonic_tremolo(
    const StereoHarmonicTremoloParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::stereo_harmonic_tremolo ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    stereo_harmonic_tremolo_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_mice_distortion(
    const MiceDistortionParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::mice_distortion ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    mice_distortion_config_ = MiceDistortion::sanitize(parameters);
    return true;
}

bool WasapiLiveEffectProcessor::configure_tone_master_tube_bias_tremolo(
    const ToneMasterTubeBiasTremoloParameters& parameters) noexcept {
    if (selected_effect_ !=
            WasapiLiveEffectId::tone_master_tube_bias_tremolo ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    tone_master_tube_bias_tremolo_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_rotary_speaker(
    const RotarySpeakerParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::rotary_speaker ||
        ready_.load(std::memory_order_acquire) ||
        !std::isfinite(parameters.tone_db) ||
        parameters.tone_db < RotarySpeaker::kMinimumToneDb ||
        parameters.tone_db > RotarySpeaker::kMaximumToneDb) {
        return false;
    }
    rotary_speaker_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_stadium_feedbacker(
    const effects::FeedbackerParameters& parameters,
    const bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::stadium_feedbacker ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    stadium_feedbacker_config_ = parameters;
    stadium_feedbacker_enabled_ = enabled;
    return true;
}

bool WasapiLiveEffectProcessor::configure_barber_pole_phaser(
    const BarberPolePhaserParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::barber_pole_phaser ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    barber_pole_phaser_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_xr1_wow_flutter(
    const Xr1WowFlutterParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::xr1_wow_flutter ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    xr1_wow_flutter_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_tesselator_delay(
    const TesselatorParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::tesselator_delay ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    tesselator_delay_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_poly_sustain(
    const effects::PolySustainParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::poly_sustain ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    poly_sustain_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_prime_bbd_delay(
    const PrimeBbdDelayParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::prime_bbd_delay ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    prime_bbd_delay_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_studio_pan_delay(
    const StudioPanDelayParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::studio_pan_delay ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    studio_pan_delay_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_phrase_looper(
    const WasapiPhraseLooperConfig& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::phrase_looper ||
        ready_.load(std::memory_order_acquire) ||
        !std::isfinite(parameters.high_pass_hz) ||
        !std::isfinite(parameters.low_pass_hz) ||
        !std::isfinite(parameters.tempo_bpm) ||
        !std::isfinite(parameters.doubler_level_db) ||
        parameters.high_pass_hz < 0.0F || parameters.high_pass_hz > 20000.0F ||
        parameters.low_pass_hz < 0.0F || parameters.low_pass_hz > 20000.0F ||
        parameters.doubler_level_db < Looper::kMinimumDoublerLevelDb ||
        parameters.doubler_level_db > Looper::kMaximumDoublerLevelDb ||
        parameters.tempo_bpm < 40.0F || parameters.tempo_bpm > 300.0F ||
        (parameters.half_speed && parameters.double_speed)) {
        return false;
    }
    phrase_looper_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_glooper(
    const WasapiGlooperConfig& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::glooper ||
        ready_.load(std::memory_order_acquire) ||
        !std::isfinite(parameters.pitch_shift_semitones) ||
        parameters.pitch_shift_semitones <
            effects::Glooper::kMinimumPitchShiftSemitones ||
        parameters.pitch_shift_semitones >
            effects::Glooper::kMaximumPitchShiftSemitones) {
        return false;
    }
    glooper_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::request_glooper_command(
    const std::size_t lane, const WasapiGlooperCommand command) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::glooper ||
        !ready_.load(std::memory_order_acquire) ||
        lane >= effects::Glooper::kLaneCount ||
        command < WasapiGlooperCommand::record ||
        command > WasapiGlooperCommand::clear) {
        return false;
    }
    const std::uint8_t packed = static_cast<std::uint8_t>(
        ((lane + 1U) << 4U) | static_cast<std::uint8_t>(command));
    glooper_command_requested_.store(packed, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::configure_shuffling_looper(
    const effects::ShufflingLooperParameters& parameters) noexcept {
    const auto valid_cut = [](const float hz) noexcept {
        return hz == 0.0F ||
               (hz >= effects::ShufflingLooper::kMinimumCutHz &&
                hz <= effects::ShufflingLooper::kMaximumCutHz);
    };
    if (selected_effect_ != WasapiLiveEffectId::shuffling_looper ||
        ready_.load(std::memory_order_acquire) ||
        parameters.slices < 2U ||
        parameters.slices > effects::ShufflingLooper::kMaximumSlices ||
        parameters.sequence_length == 0U ||
        parameters.sequence_length >
            effects::ShufflingLooper::kMaximumSequenceSteps ||
        !std::isfinite(parameters.shuffle) || parameters.shuffle < 0.0F ||
        parameters.shuffle > 1.0F ||
        !std::isfinite(parameters.pitch_probability) ||
        parameters.pitch_probability < 0.0F ||
        parameters.pitch_probability > 1.0F ||
        !std::isfinite(parameters.reverse_probability) ||
        parameters.reverse_probability < 0.0F ||
        parameters.reverse_probability > 1.0F ||
        !std::isfinite(parameters.repeat_probability) ||
        parameters.repeat_probability < 0.0F ||
        parameters.repeat_probability > 1.0F ||
        !std::isfinite(parameters.smoothing) || parameters.smoothing < 0.0F ||
        parameters.smoothing > 1.0F ||
        !std::isfinite(parameters.sequence_drift) ||
        parameters.sequence_drift < 0.0F || parameters.sequence_drift > 1.0F ||
        !std::isfinite(parameters.playback) || parameters.playback < 0.0F ||
        parameters.playback > 1.0F || !valid_cut(parameters.low_cut_hz) ||
        !valid_cut(parameters.high_cut_hz) ||
        parameters.interval1_semitones < -12 ||
        parameters.interval1_semitones > 12 ||
        parameters.interval2_semitones < -12 ||
        parameters.interval2_semitones > 12 ||
        !std::isfinite(parameters.tempo_bpm) ||
        parameters.tempo_bpm < effects::ShufflingLooper::kMinimumTempoBpm ||
        parameters.tempo_bpm > effects::ShufflingLooper::kMaximumTempoBpm) {
        return false;
    }
    shuffling_looper_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::request_shuffling_looper_command(
    const WasapiShufflingLooperCommand command) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::shuffling_looper ||
        !ready_.load(std::memory_order_acquire) ||
        command < WasapiShufflingLooperCommand::record ||
        command > WasapiShufflingLooperCommand::clear) {
        return false;
    }
    std::uint8_t expected = 0U;
    return shuffling_looper_command_requested_.compare_exchange_strong(
        expected, static_cast<std::uint8_t>(command),
        std::memory_order_release, std::memory_order_relaxed);
}

std::size_t WasapiLiveEffectProcessor::shuffling_looper_memory_bytes()
    const noexcept {
    return shuffling_looper_ ? shuffling_looper_->memory_bytes() : 0U;
}

bool WasapiLiveEffectProcessor::configure_phrase_looper_initial_loop(
    std::vector<float>&& interleaved, const std::uint16_t channels,
    const std::uint32_t sample_rate_hz) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::phrase_looper ||
        ready_.load(std::memory_order_acquire) ||
        !phrase_looper_pending_loop_.empty() || interleaved.empty() ||
        channels == 0U || channels > Looper::kMaximumChannels ||
        sample_rate_hz < kMinimumSampleRate ||
        sample_rate_hz > kMaximumSampleRate ||
        interleaved.size() % channels != 0U ||
        interleaved.size() / channels > Looper::kMaximumFrames) {
        return false;
    }
    phrase_looper_pending_loop_ = std::move(interleaved);
    phrase_looper_pending_channels_ = channels;
    phrase_looper_pending_sample_rate_hz_ = sample_rate_hz;
    return true;
}

bool WasapiLiveEffectProcessor::configure_phrase_looper_initial_layer(
    const std::size_t slot, std::vector<float>&& interleaved,
    const std::uint16_t channels,
    const std::uint32_t sample_rate_hz) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::phrase_looper ||
        ready_.load(std::memory_order_acquire) || slot == 0U || slot > 8U ||
        phrase_looper_pending_layer_count_ >=
            phrase_looper_pending_layers_.size() ||
        interleaved.empty() || channels == 0U ||
        channels > Looper::kMaximumChannels ||
        sample_rate_hz < kMinimumSampleRate ||
        sample_rate_hz > kMaximumSampleRate ||
        interleaved.size() % channels != 0U ||
        interleaved.size() / channels > Looper::kMaximumFrames) {
        return false;
    }
    for (std::size_t index = 0U;
         index < phrase_looper_pending_layer_count_; ++index) {
        if (phrase_looper_pending_layers_[index].slot == slot) return false;
    }
    PendingPhraseLooperLayer& pending =
        phrase_looper_pending_layers_[phrase_looper_pending_layer_count_];
    pending.slot = slot;
    pending.samples = std::move(interleaved);
    pending.channels = channels;
    pending.sample_rate_hz = sample_rate_hz;
    ++phrase_looper_pending_layer_count_;
    return true;
}

std::size_t WasapiLiveEffectProcessor::copy_phrase_looper_samples(
    std::vector<float>& interleaved, std::uint16_t& channels) const noexcept {
    if (selected_effect_ != WasapiLiveEffectId::phrase_looper ||
        !phrase_looper_ || phrase_looper_->state() != LooperState::Stopped ||
        phrase_looper_->loop_frames() == 0U) {
        interleaved.clear();
        return 0U;
    }
    const std::uint16_t loop_channels = phrase_looper_->channels();
    const std::size_t sample_count =
        phrase_looper_->loop_frames() * loop_channels;
    try {
        interleaved.resize(sample_count);
    } catch (...) {
        interleaved.clear();
        return 0U;
    }
    const std::size_t copied = phrase_looper_->copy_loop_samples(interleaved);
    if (copied != sample_count) {
        interleaved.clear();
        return 0U;
    }
    channels = loop_channels;
    return copied;
}

bool WasapiLiveEffectProcessor::stop_phrase_looper_after_backend_stops()
    noexcept {
    if (selected_effect_ != WasapiLiveEffectId::phrase_looper ||
        !phrase_looper_ || !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    phrase_looper_->stop();
    return phrase_looper_->state() == LooperState::Stopped;
}

bool WasapiLiveEffectProcessor::phrase_looper_double_pending() const noexcept {
    return phrase_looper_double_pending_.load(std::memory_order_acquire);
}

bool WasapiLiveEffectProcessor::configure_convolution_reverb_ir(
    std::vector<float>&& interleaved, const std::uint16_t ir_channels,
    const std::uint32_t ir_sample_rate,
    const ConvolutionReverbParameters parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::convolution_reverb ||
        ready_.load(std::memory_order_acquire) ||
        !convolution_reverb_pending_ir_.empty() || interleaved.empty() ||
        ir_channels == 0U || ir_channels > 8U ||
        ir_sample_rate < kMinimumSampleRate ||
        ir_sample_rate > kMaximumSampleRate ||
        interleaved.size() % ir_channels != 0U) {
        return false;
    }
    const auto source_frames = interleaved.size() / ir_channels;
    const auto maximum_source_frames =
        static_cast<std::uint64_t>(ir_sample_rate) *
        kMaximumConvolutionIrDurationSeconds;
    if (source_frames == 0U || source_frames > maximum_source_frames) {
        return false;
    }
    convolution_reverb_pending_ir_ = std::move(interleaved);
    convolution_reverb_pending_channels_ = ir_channels;
    convolution_reverb_pending_sample_rate_ = ir_sample_rate;
    convolution_reverb_parameters_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::request_phrase_looper_command(
    const WasapiPhraseLooperCommand command) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::phrase_looper ||
        !ready_.load(std::memory_order_acquire) ||
        (command != WasapiPhraseLooperCommand::record &&
         command != WasapiPhraseLooperCommand::play &&
         command != WasapiPhraseLooperCommand::stop &&
         command != WasapiPhraseLooperCommand::half_speed_off &&
         command != WasapiPhraseLooperCommand::half_speed_on &&
         command != WasapiPhraseLooperCommand::double_loop &&
         command != WasapiPhraseLooperCommand::cut_at_playhead &&
         command != WasapiPhraseLooperCommand::overdub &&
         command != WasapiPhraseLooperCommand::normal_speed &&
         command != WasapiPhraseLooperCommand::double_speed_off &&
         command != WasapiPhraseLooperCommand::double_speed_on)) {
        return false;
    }
    std::uint8_t expected =
        static_cast<std::uint8_t>(WasapiPhraseLooperCommand::none);
    return phrase_looper_command_requested_.compare_exchange_strong(
        expected, static_cast<std::uint8_t>(command),
        std::memory_order_release, std::memory_order_relaxed);
}

bool WasapiLiveEffectProcessor::configure_formant_filter(
    const FormantFilterParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::formant_filter ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    formant_filter_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_stereo_filter(
    const StereoFilterParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::stereo_filter ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    stereo_filter_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_fractal_diatonic_external_guide(
    const bool enabled) noexcept {
    if (selected_effect_ !=
            WasapiLiveEffectId::fractal_diatonic_harmonizer ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    fractal_diatonic_external_guide_ = enabled;
    return true;
}

bool WasapiLiveEffectProcessor::configure_fractal_diatonic_harmonizer(
    const effects::FractalDiatonicHarmonizerConfig& parameters) noexcept {
    if (selected_effect_ !=
            WasapiLiveEffectId::fractal_diatonic_harmonizer ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    fractal_diatonic_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_diatonic_harmonizer(
    const effects::DiatonicHarmonizerConfig& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::diatonic_harmonizer ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    diatonic_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_fractal_three_voice_synth(
    const effects::FractalThreeVoiceSynthConfig& parameters,
    const bool bypassed) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::fractal_three_voice_synth ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    fractal_three_voice_synth_config_ = parameters;
    fractal_three_voice_synth_bypassed_ = bypassed;
    return true;
}

bool WasapiLiveEffectProcessor::configure_compressor_external_sidechain(
    bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::compressor ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    compressor_external_sidechain_ = enabled;
    return true;
}

bool WasapiLiveEffectProcessor::configure_pedal_compressor_external_sidechain(
    bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::pedal_compressor ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    pedal_compressor_external_sidechain_ = enabled;
    return true;
}

bool WasapiLiveEffectProcessor::configure_optical_compressor_external_sidechain(
    bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::optical_compressor ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    optical_compressor_external_sidechain_ = enabled;
    return true;
}

bool WasapiLiveEffectProcessor::configure_fet_compressor_external_sidechain(
    bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::fet_compressor ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    fet_compressor_external_sidechain_ = enabled;
    return true;
}

bool WasapiLiveEffectProcessor::configure_multiband_compressor(
    const MultibandCompressorParameters& parameters) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::multiband_compressor ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    multiband_compressor_config_ = parameters;
    return true;
}

bool WasapiLiveEffectProcessor::configure_multiband_compressor_external_sidechain(
    bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::multiband_compressor ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    multiband_compressor_external_sidechain_ = enabled;
    return true;
}

bool WasapiLiveEffectProcessor::configure_fast_hard_gate(
    const FastHardGateParameters& parameters,
    bool external_right_detector) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::fast_hard_gate ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    fast_hard_gate_config_ = parameters;
    fast_hard_gate_external_sidechain_ = external_right_detector;
    return true;
}

bool WasapiLiveEffectProcessor::configure_noise_gate(
    const NoiseGateParameters& parameters,
    bool external_right_detector) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::noise_gate ||
        !noise_gate_ || ready_.load(std::memory_order_acquire)) {
        return false;
    }
    noise_gate_->parameters = parameters;
    noise_gate_external_sidechain_ = external_right_detector;
    return true;
}

bool WasapiLiveEffectProcessor::configure_gate_expander_external_sidechain(
    bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::gate_expander ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    gate_expander_external_sidechain_ = enabled;
    return true;
}

bool WasapiLiveEffectProcessor::configure_auto_swell(
    const AutoSwellParameters& parameters,
    const bool external_right_detector) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::auto_swell ||
        ready_.load(std::memory_order_acquire)) {
        return false;
    }
    auto_swell_config_ = parameters;
    auto_swell_external_sidechain_ = external_right_detector;
    return true;
}

bool WasapiLiveEffectProcessor::set_five_band_eq_band_enabled(
    std::size_t band, bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::five_band_parametric_eq ||
        band >= five_band_eq_requested_enabled_.size() ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    five_band_eq_requested_enabled_[band].store(
        enabled, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::set_rhythm_tap_delay_enabled(
    bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::rhythm_tap_delay ||
        rhythm_tap_delay_chain_stage_ >= chain_.size() ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    rhythm_tap_delay_enabled_requested_.store(
        enabled, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::set_tesselator_delay_enabled(
    const bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::tesselator_delay ||
        !tesselator_delay_ ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    tesselator_delay_->set_enabled(enabled);
    return true;
}

bool WasapiLiveEffectProcessor::set_poly_sustain_enabled(
    const bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::poly_sustain ||
        !poly_sustain_ || poly_sustain_chain_stage_ >= chain_.size() ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    poly_sustain_enabled_requested_.store(enabled, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::set_three_band_drive_enabled(
    const bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::three_band_drive ||
        !three_band_drive_ ||
        three_band_drive_chain_stage_ >= chain_.size() ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    three_band_drive_enabled_requested_.store(
        enabled, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::set_bass_attack_softener_enabled(
    const bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::bass_attack_softener ||
        !bass_attack_softener_ ||
        bass_attack_softener_chain_stage_ >= chain_.size() ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    bass_attack_softener_enabled_requested_.store(
        enabled, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::set_pick_burst_enabled(
    const bool enabled) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::pick_burst ||
        !pick_burst_ || pick_burst_chain_stage_ >= chain_.size() ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    pick_burst_enabled_requested_.store(enabled, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::set_delay_tap_tempo_bpm(
    const float bpm) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::delay ||
        !std::isfinite(bpm) || bpm < 20.0F || bpm > 300.0F ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    standard_delay_tempo_request_bpm_.store(bpm, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::set_studio_pan_delay_tap_tempo_bpm(
    const float bpm) noexcept {
    if (selected_effect_ != WasapiLiveEffectId::studio_pan_delay ||
        !std::isfinite(bpm) || bpm < 20.0F || bpm > 300.0F ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    studio_pan_delay_tempo_request_bpm_.store(
        bpm, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::set_project_tap_tempo_bpm(
    const float bpm) noexcept {
    if (selected_effect_ == WasapiLiveEffectId::delay) {
        return set_delay_tap_tempo_bpm(bpm);
    }
    if (selected_effect_ == WasapiLiveEffectId::studio_pan_delay) {
        return set_studio_pan_delay_tap_tempo_bpm(bpm);
    }
    return false;
}

bool WasapiLiveEffectProcessor::supports_modulation_phase_reset()
    const noexcept {
    return has_modulation_phase_reset_hook(selected_effect_) &&
        ready_.load(std::memory_order_acquire);
}

bool WasapiLiveEffectProcessor::request_modulation_phase_reset() noexcept {
    if (!supports_modulation_phase_reset()) {
        return false;
    }
    modulation_phase_reset_requested_.store(true, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::request_chorus_modulation_phase_reset()
    noexcept {
    return selected_effect_ == WasapiLiveEffectId::chorus &&
        request_modulation_phase_reset();
}

bool WasapiLiveEffectProcessor::set_prime_drum_machine_accent_pressed(
    const bool pressed) noexcept {
    if ((selected_effect_ != WasapiLiveEffectId::prime_drum_machine &&
         selected_effect_ != WasapiLiveEffectId::prime_drum_machine_count_in) ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    prime_drum_accent_requested_pressed_.store(pressed,
                                                std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::set_prime_drum_machine_muted(
    const bool muted) noexcept {
    if ((selected_effect_ != WasapiLiveEffectId::prime_drum_machine &&
         selected_effect_ != WasapiLiveEffectId::prime_drum_machine_count_in) ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    prime_drum_muted_requested_.store(muted, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::request_prime_drum_machine_fill() noexcept {
    if ((selected_effect_ != WasapiLiveEffectId::prime_drum_machine &&
         selected_effect_ != WasapiLiveEffectId::prime_drum_machine_count_in) ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    prime_drum_fill_requested_.store(true, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::set_prime_drum_machine_next_pattern_pressed(
    const bool pressed) noexcept {
    if ((selected_effect_ != WasapiLiveEffectId::prime_drum_machine &&
         selected_effect_ != WasapiLiveEffectId::prime_drum_machine_count_in) ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    prime_drum_next_pattern_requested_pressed_.store(
        pressed, std::memory_order_release);
    return true;
}

bool WasapiLiveEffectProcessor::request_prime_drum_machine_outro() noexcept {
    if ((selected_effect_ != WasapiLiveEffectId::prime_drum_machine &&
         selected_effect_ != WasapiLiveEffectId::prime_drum_machine_count_in) ||
        !ready_.load(std::memory_order_acquire)) {
        return false;
    }
    prime_drum_outro_requested_.store(true, std::memory_order_release);
    return true;
}

std::size_t WasapiLiveEffectProcessor::global_output_eq_memory_bytes()
    const noexcept {
    return global_output_eq_ ? global_output_eq_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::shelf_tilt_eq_memory_bytes()
    const noexcept {
    return shelf_tilt_eq_ ? shelf_tilt_eq_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::adt_spread_memory_bytes()
    const noexcept {
    return adt_spread_ ? adt_spread_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::three_band_drive_memory_bytes()
    const noexcept {
    return three_band_drive_ ? three_band_drive_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::three_band_drive_fixed_latency_frames()
    const noexcept {
    return three_band_drive_ ? three_band_drive_->fixed_latency_frames() : 0U;
}

std::size_t WasapiLiveEffectProcessor::bass_attack_softener_memory_bytes()
    const noexcept {
    return bass_attack_softener_
        ? bass_attack_softener_->memory_bytes()
        : 0U;
}

std::size_t WasapiLiveEffectProcessor::pick_burst_memory_bytes() const noexcept {
    return pick_burst_ ? pick_burst_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::nam_model_memory_bytes() const noexcept {
    return nam_model_ ? nam_model_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::pitch_sequence_memory_bytes()
    const noexcept {
    return pitch_sequence_ ? pitch_sequence_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::stereo_harmonic_tremolo_memory_bytes()
    const noexcept {
    return stereo_harmonic_tremolo_
        ? stereo_harmonic_tremolo_->memory_bytes()
        : 0U;
}

std::size_t WasapiLiveEffectProcessor::mice_distortion_memory_bytes()
    const noexcept {
    return mice_distortion_ ? mice_distortion_->memory_bytes() : 0U;
}

std::size_t
WasapiLiveEffectProcessor::tone_master_tube_bias_tremolo_memory_bytes()
    const noexcept {
    return tone_master_tube_bias_tremolo_
        ? tone_master_tube_bias_tremolo_->memory_bytes()
        : 0U;
}

std::size_t WasapiLiveEffectProcessor::stadium_feedbacker_memory_bytes()
    const noexcept {
    return stadium_feedbacker_ ? stadium_feedbacker_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::barber_pole_phaser_memory_bytes()
    const noexcept {
    return barber_pole_phaser_ ? barber_pole_phaser_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::xr1_wow_flutter_memory_bytes()
    const noexcept {
    return xr1_wow_flutter_ ? xr1_wow_flutter_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::tesselator_delay_memory_bytes()
    const noexcept {
    return tesselator_delay_ ? tesselator_delay_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::multi_delay_memory_bytes()
    const noexcept {
    return multi_delay_ ? multi_delay_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::poly_sustain_memory_bytes()
    const noexcept {
    return poly_sustain_ ? poly_sustain_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::prime_bbd_delay_memory_bytes()
    const noexcept {
    return prime_bbd_delay_ ? prime_bbd_delay_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::studio_pan_delay_memory_bytes()
    const noexcept {
    return studio_pan_delay_ ? studio_pan_delay_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::spring_reverb_memory_bytes()
    const noexcept {
    return spring_reverb_ ? spring_reverb_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::hall_reverb_memory_bytes()
    const noexcept {
    return hall_reverb_ ? hall_reverb_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::convolution_reverb_memory_bytes()
    const noexcept {
    return convolution_reverb_ ? convolution_reverb_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::convolution_reverb_impulse_frames()
    const noexcept {
    return convolution_reverb_ ? convolution_reverb_->impulse_frames() : 0U;
}

std::size_t WasapiLiveEffectProcessor::poly_pitch_shifter_memory_bytes()
    const noexcept {
    return poly_pitch_shifter_ ? poly_pitch_shifter_->memory_bytes() : 0U;
}

float WasapiLiveEffectProcessor::poly_pitch_shifter_latency_ms()
    const noexcept {
    return poly_pitch_shifter_ ? poly_pitch_shifter_->algorithmic_latency_ms()
                               : 0.0F;
}

std::size_t WasapiLiveEffectProcessor::pre_pedal_pitch_memory_bytes()
    const noexcept {
    return pre_pedal_pitch_ ? pre_pedal_pitch_->memory_bytes() : 0U;
}

std::uint32_t WasapiLiveEffectProcessor::pre_pedal_pitch_latency_samples()
    const noexcept {
    return pre_pedal_pitch_ ? pre_pedal_pitch_->latency_samples() : 0U;
}

std::size_t WasapiLiveEffectProcessor::standard_delay_memory_bytes()
    const noexcept {
    return standard_delay_ ? standard_delay_->memory_bytes() : 0U;
}

float WasapiLiveEffectProcessor::standard_delay_time_ms() const noexcept {
    return standard_delay_ ? standard_delay_->delay_time_ms() : 0.0F;
}

std::size_t WasapiLiveEffectProcessor::phrase_looper_memory_bytes()
    const noexcept {
    return phrase_looper_ ? phrase_looper_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::glooper_memory_bytes()
    const noexcept {
    return glooper_ ? glooper_->memory_bytes() : 0U;
}

std::uint32_t WasapiLiveEffectProcessor::glooper_algorithmic_latency_frames()
    const noexcept {
    return glooper_ ? glooper_->algorithmic_latency_frames() : 0U;
}

std::size_t WasapiLiveEffectProcessor::formant_filter_memory_bytes()
    const noexcept {
    return formant_filter_ ? formant_filter_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::stereo_filter_memory_bytes()
    const noexcept {
    return stereo_filter_ ? stereo_filter_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::treble_booster_memory_bytes()
    const noexcept {
    return treble_booster_ ? treble_booster_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::reel_distorted_memory_bytes()
    const noexcept {
    return reel_distorted_ ? reel_distorted_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::brit_viceroy_memory_bytes()
    const noexcept {
    return brit_viceroy_ ? brit_viceroy_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::fractal_diatonic_harmonizer_memory_bytes()
    const noexcept {
    return fractal_diatonic_harmonizer_
        ? fractal_diatonic_harmonizer_->memory_bytes()
        : 0U;
}

std::size_t WasapiLiveEffectProcessor::diatonic_harmonizer_memory_bytes()
    const noexcept {
    return diatonic_harmonizer_ ? diatonic_harmonizer_->memory_bytes() : 0U;
}

std::size_t WasapiLiveEffectProcessor::fractal_three_voice_synth_memory_bytes()
    const noexcept {
    return fractal_three_voice_synth_
        ? fractal_three_voice_synth_->memory_bytes()
        : 0U;
}

bool WasapiLiveEffectProcessor::configure_runtime(
    const WasapiRuntimeInfo& runtime) noexcept {
    if (!supported_ || ready_.load(std::memory_order_acquire) ||
        runtime.sample_rate_hz < kMinimumSampleRate ||
        runtime.sample_rate_hz > kMaximumSampleRate ||
        (selected_effect_ == WasapiLiveEffectId::convolution_reverb &&
         runtime.sample_rate_hz > kMaximumConvolutionSampleRateHz) ||
        (selected_effect_ == WasapiLiveEffectId::mono_guitar_synth &&
         runtime.sample_rate_hz > 96000U) ||
        (selected_effect_ == WasapiLiveEffectId::fractal_three_voice_synth &&
         runtime.sample_rate_hz > 96000U) ||
        (selected_effect_ == WasapiLiveEffectId::pitch_sequence &&
         runtime.sample_rate_hz > 96000U) ||
        (selected_effect_ == WasapiLiveEffectId::poly_sustain &&
         runtime.sample_rate_hz > 96000U) ||
        (selected_effect_ == WasapiLiveEffectId::glooper &&
         runtime.sample_rate_hz > 96000U) ||
        (selected_effect_ == WasapiLiveEffectId::shuffling_looper &&
         runtime.sample_rate_hz > 96000U) ||
        (selected_effect_ == WasapiLiveEffectId::adt_spread &&
         runtime.output_channels != 2U) ||
        (selected_effect_ == WasapiLiveEffectId::three_band_drive &&
         !supported_three_band_drive_parameters(
             three_band_drive_config_,
             static_cast<float>(runtime.sample_rate_hz))) ||
        (selected_effect_ == WasapiLiveEffectId::bass_attack_softener &&
         bass_attack_softener_parameters_.tone_hz > std::max(
             800.0F,
             std::min(18000.0F,
                      0.45F * static_cast<float>(runtime.sample_rate_hz)))) ||
        (selected_effect_ == WasapiLiveEffectId::pick_burst &&
         pick_burst_parameters_.tone_hz > std::min(
             12000.0F,
             0.45F * static_cast<float>(runtime.sample_rate_hz))) ||
        (selected_effect_ == WasapiLiveEffectId::nam_amp &&
         nam_model_path_.empty()) ||
        runtime.max_block_frames == 0U ||
        runtime.max_block_frames > kMaxCallbackFrames ||
        (selected_effect_ == WasapiLiveEffectId::convolution_reverb &&
         convolution_reverb_pending_ir_.empty()) ||
        !supported_processor_channels(runtime.input_channels) ||
        !supported_processor_channels(runtime.output_channels) ||
        (pedal_compressor_external_sidechain_ && runtime.input_channels != 2U) ||
        (optical_compressor_external_sidechain_ && runtime.input_channels != 2U) ||
        (fet_compressor_external_sidechain_ && runtime.input_channels != 2U) ||
        (multiband_compressor_external_sidechain_ && runtime.input_channels != 2U) ||
        (compressor_external_sidechain_ && runtime.input_channels != 2U) ||
        (fast_hard_gate_external_sidechain_ && runtime.input_channels != 2U) ||
        (noise_gate_external_sidechain_ && runtime.input_channels != 2U) ||
        (auto_swell_external_sidechain_ && runtime.input_channels != 2U) ||
        (gate_expander_external_sidechain_ && runtime.input_channels != 2U) ||
        (fractal_diatonic_external_guide_ && runtime.input_channels != 2U)) {
        return false;
    }

    const float sample_rate = static_cast<float>(runtime.sample_rate_hz);
    std::unique_ptr<PrePedalPitchEngine> prepared_pre_pedal_pitch;
    try {
        prepared_pre_pedal_pitch = std::make_unique<PrePedalPitchEngine>(
            sample_rate, runtime.max_block_frames);
    } catch (...) {
        return false;
    }
    if (!prepared_pre_pedal_pitch->set_parameters(pre_pedal_pitch_config_)) {
        return false;
    }
    if (!chain_.configure_lfo1(sample_rate, lfo1_rate_hz_)) {
        return false;
    }
    if (selected_effect_ == WasapiLiveEffectId::gate_expander) {
        gate_expander_.configure(sample_rate, gate_expander_config_);
    }
    if (selected_effect_ == WasapiLiveEffectId::fast_hard_gate) {
        fast_hard_gate_.configure(sample_rate, fast_hard_gate_config_);
    }
    if (selected_effect_ == WasapiLiveEffectId::noise_gate) {
        noise_gate_->effect.configure(sample_rate, noise_gate_->parameters);
    }
    if (selected_effect_ == WasapiLiveEffectId::auto_swell) {
        auto_swell_.configure(sample_rate, auto_swell_config_);
    }
    if (selected_effect_ == WasapiLiveEffectId::adaptive_noise_reducer) {
        adaptive_noise_reducer_.configure(sample_rate,
                                          adaptive_noise_reducer_config_);
    }
    const bool drum_machine_selected =
        selected_effect_ == WasapiLiveEffectId::prime_drum_machine ||
        selected_effect_ == WasapiLiveEffectId::prime_drum_machine_count_in;
    const std::uint16_t processing_channels = drum_machine_selected
        ? static_cast<std::uint16_t>(2U)
        : std::max(runtime.input_channels, runtime.output_channels);
    if (selected_effect_ == WasapiLiveEffectId::phrase_looper &&
        !phrase_looper_pending_loop_.empty() &&
        (phrase_looper_pending_sample_rate_hz_ != runtime.sample_rate_hz ||
         phrase_looper_pending_channels_ != processing_channels)) {
        return false;
    }
    if (selected_effect_ == WasapiLiveEffectId::phrase_looper) {
        for (std::size_t index = 0U;
             index < phrase_looper_pending_layer_count_; ++index) {
            const PendingPhraseLooperLayer& pending =
                phrase_looper_pending_layers_[index];
            if (pending.sample_rate_hz != runtime.sample_rate_hz ||
                pending.channels != processing_channels) {
                return false;
            }
        }
    }
    if (drum_machine_selected &&
        (!drum_machine_ || !drum_machine_->set_sample_rate(sample_rate))) {
        return false;
    }

    std::unique_ptr<XR1GlobalEQ> prepared_output_eq;
    std::unique_ptr<nam::NamAmpModel> prepared_nam_model;
    std::unique_ptr<effects::MonoGuitarSynth> prepared_mono_guitar_synth;
    std::unique_ptr<effects::FractalThreeVoiceSynth>
        prepared_fractal_three_voice_synth;
    std::unique_ptr<GuitarGraphicEQ> prepared_guitar_graphic_eq;
    std::unique_ptr<ShelfTiltEQ> prepared_shelf_tilt_eq;
    std::unique_ptr<Enhancer> prepared_adt_spread;
    std::unique_ptr<ThreeBandDrive> prepared_three_band_drive;
    std::unique_ptr<GruntBoost> prepared_grunt_boost;
    std::unique_ptr<TrebleBooster> prepared_treble_booster;
    std::unique_ptr<ReelDistorted> prepared_reel_distorted;
    std::unique_ptr<BritViceroy> prepared_brit_viceroy;
    std::unique_ptr<BassAttackSoftener> prepared_bass_attack_softener;
    std::unique_ptr<PickBurst> prepared_pick_burst;
    std::unique_ptr<GreerLightspeed> prepared_greer_lightspeed;
    std::unique_ptr<FractalChromaticPitch> prepared_fractal_chromatic_pitch;
    std::unique_ptr<PolyPitchShifter> prepared_poly_pitch_shifter;
    std::unique_ptr<FiveBandParametricEQ> prepared_five_band_eq;
    std::unique_ptr<Flanger> prepared_flanger;
    std::unique_ptr<ManualThruZeroFlanger> prepared_manual_thru_zero_flanger;
    std::unique_ptr<PlateReverb> prepared_plate_reverb;
    std::unique_ptr<FourBandResonator> prepared_four_band_resonator;
    std::unique_ptr<MultiDelay> prepared_multi_delay;
    std::unique_ptr<RoomReverb> prepared_room_reverb;
    std::unique_ptr<HallReverb> prepared_hall_reverb;
    std::unique_ptr<SpringReverb> prepared_spring_reverb;
    std::unique_ptr<ConvolutionReverb> prepared_convolution_reverb;
    std::unique_ptr<PlexDelay> prepared_plex_delay;
    std::unique_ptr<RhythmTapDelay> prepared_rhythm_tap_delay;
    std::unique_ptr<Chorus> prepared_chorus;
    std::unique_ptr<Delay> prepared_standard_delay;
    std::unique_ptr<StepTremolo> prepared_step_tremolo;
    std::unique_ptr<effects::PitchSequence> prepared_pitch_sequence;
    std::unique_ptr<StereoHarmonicTremolo> prepared_stereo_harmonic_tremolo;
    std::unique_ptr<MiceDistortion> prepared_mice_distortion;
    std::unique_ptr<ToneMasterTubeBiasTremolo>
        prepared_tone_master_tube_bias_tremolo;
    std::unique_ptr<RotarySpeaker> prepared_rotary_speaker;
    std::unique_ptr<effects::Feedbacker> prepared_stadium_feedbacker;
    std::unique_ptr<BarberPolePhaser> prepared_barber_pole_phaser;
    std::unique_ptr<Xr1WowFlutter> prepared_xr1_wow_flutter;
    std::unique_ptr<TesselatorDelay> prepared_tesselator_delay;
    std::unique_ptr<effects::PolySustain> prepared_poly_sustain;
    std::unique_ptr<PrimeBbdDelay> prepared_prime_bbd_delay;
    std::unique_ptr<StudioPanDelay> prepared_studio_pan_delay;
    std::unique_ptr<Looper> prepared_phrase_looper;
    std::unique_ptr<effects::Glooper> prepared_glooper;
    std::unique_ptr<effects::ShufflingLooper> prepared_shuffling_looper;
    std::unique_ptr<FormantFilter> prepared_formant_filter;
    std::unique_ptr<StereoFilter> prepared_stereo_filter;
    std::unique_ptr<effects::FractalDiatonicHarmonizer>
        prepared_fractal_diatonic_harmonizer;
    std::unique_ptr<effects::DiatonicHarmonizer> prepared_diatonic_harmonizer;
    std::unique_ptr<Effect> prepared_compressor;
    bool guitar_graphic_eq_active = false;
    try {
        prepared_output_eq = std::make_unique<XR1GlobalEQ>(
            sample_rate, processing_channels);
        if (selected_effect_ == WasapiLiveEffectId::nam_amp) {
            nam::ModelRuntimeOptions model_options;
            model_options.sample_rate_hz = runtime.sample_rate_hz;
            model_options.max_block_frames = runtime.max_block_frames;
            model_options.input_compensation_db = nam_input_compensation_db_;
            prepared_nam_model = std::make_unique<nam::NamAmpModel>(
                nam::NamAmpModel::load_file(nam_model_path_, model_options));
        }
        if (selected_effect_ == WasapiLiveEffectId::mono_guitar_synth) {
            prepared_mono_guitar_synth =
                std::make_unique<effects::MonoGuitarSynth>(
                    sample_rate, mono_guitar_synth_config_);
        }
        if (selected_effect_ ==
            WasapiLiveEffectId::fractal_three_voice_synth) {
            prepared_fractal_three_voice_synth =
                std::make_unique<effects::FractalThreeVoiceSynth>(
                    sample_rate, fractal_three_voice_synth_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::guitar_graphic_eq) {
            prepared_guitar_graphic_eq = std::make_unique<GuitarGraphicEQ>(
                sample_rate, processing_channels,
                guitar_graphic_eq_config_.layout);
            prepared_guitar_graphic_eq->set_bandwidth_mode(
                guitar_graphic_eq_config_.bandwidth_mode);
            prepared_guitar_graphic_eq->set_outer_band_mode(
                guitar_graphic_eq_config_.outer_band_mode);
            prepared_guitar_graphic_eq->set_master_q(
                guitar_graphic_eq_config_.master_q);
            for (std::size_t band = 0U;
                 band < prepared_guitar_graphic_eq->band_count(); ++band) {
                if (!prepared_guitar_graphic_eq->set_band_gain_db(
                        band, guitar_graphic_eq_config_.band_gains_db[band])) {
                    return false;
                }
                guitar_graphic_eq_active = guitar_graphic_eq_active ||
                    prepared_guitar_graphic_eq->band_gain_db(band) != 0.0F;
            }
        }
        if (selected_effect_ == WasapiLiveEffectId::shelf_tilt_eq) {
            prepared_shelf_tilt_eq = std::make_unique<ShelfTiltEQ>(
                sample_rate, processing_channels, shelf_tilt_eq_config_.mode,
                shelf_tilt_eq_config_.frequency_hz,
                shelf_tilt_eq_config_.gain_db);
        }
        if (selected_effect_ == WasapiLiveEffectId::adt_spread) {
            EnhancerParameters parameters;
            parameters.mode = EnhancerMode::ADTSpread;
            parameters.adt_spread_offset_ms = adt_spread_config_.offset_ms;
            parameters.adt_spread_wobble_percent =
                adt_spread_config_.wobble_percent;
            parameters.adt_spread_crossover_hz =
                adt_spread_config_.crossover_hz;
            parameters.adt_spread_wobble_enabled =
                adt_spread_config_.wobble_enabled;
            parameters.adt_spread_crossover_enabled =
                adt_spread_config_.crossover_enabled;
            parameters.adt_spread_diffuse_enabled =
                adt_spread_config_.diffuse_enabled;
            parameters.mix = adt_spread_config_.mix;
            prepared_adt_spread = std::make_unique<Enhancer>(
                sample_rate, processing_channels, parameters);
        }
        if (selected_effect_ == WasapiLiveEffectId::three_band_drive) {
            prepared_three_band_drive = std::make_unique<ThreeBandDrive>(
                sample_rate, processing_channels);
            prepared_three_band_drive->set_parameters(
                three_band_drive_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::greer_lightspeed) {
            prepared_greer_lightspeed = std::make_unique<GreerLightspeed>(
                sample_rate, greer_lightspeed_config_);
        }
        if (selected_effect_ ==
            WasapiLiveEffectId::grunt_boost_project_authored) {
            prepared_grunt_boost = std::make_unique<GruntBoost>(
                sample_rate, grunt_boost_parameters_);
        }
        if (selected_effect_ == WasapiLiveEffectId::treble_booster) {
            prepared_treble_booster = std::make_unique<TrebleBooster>(
                sample_rate, treble_booster_parameters_);
        }
        if (selected_effect_ == WasapiLiveEffectId::reel_distorted) {
            prepared_reel_distorted = std::make_unique<ReelDistorted>(
                sample_rate, reel_distorted_parameters_);
        }
        if (selected_effect_ == WasapiLiveEffectId::brit_viceroy) {
            prepared_brit_viceroy = std::make_unique<BritViceroy>(
                sample_rate, brit_viceroy_parameters_);
        }
        if (selected_effect_ == WasapiLiveEffectId::bass_attack_softener) {
            prepared_bass_attack_softener =
                std::make_unique<BassAttackSoftener>(
                    sample_rate, bass_attack_softener_parameters_);
        }
        if (selected_effect_ == WasapiLiveEffectId::pick_burst) {
            prepared_pick_burst =
                std::make_unique<PickBurst>(sample_rate, pick_burst_parameters_);
        }
        if (selected_effect_ == WasapiLiveEffectId::fractal_chromatic_pitch) {
            prepared_fractal_chromatic_pitch =
                std::make_unique<FractalChromaticPitch>(
                    sample_rate, fractal_chromatic_pitch_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::poly_pitch_shifter) {
            prepared_poly_pitch_shifter =
                std::make_unique<PolyPitchShifter>(
                    sample_rate, processing_channels, 24.0F);
            prepared_poly_pitch_shifter->set_expression_position(
                poly_pitch_shifter_config_.target_semitones,
                poly_pitch_shifter_config_.expression_position);
            prepared_poly_pitch_shifter->set_mix(
                poly_pitch_shifter_config_.mix);
            prepared_poly_pitch_shifter->set_level_db(
                poly_pitch_shifter_config_.level_db);
        }
        if (selected_effect_ == WasapiLiveEffectId::five_band_parametric_eq) {
            prepared_five_band_eq = std::make_unique<FiveBandParametricEQ>(
                sample_rate, processing_channels);
            prepared_five_band_eq->configure(five_band_eq_config_.bands);
        }
        if (selected_effect_ == WasapiLiveEffectId::flanger) {
            prepared_flanger = std::make_unique<Flanger>(
                sample_rate, processing_channels, flanger_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::manual_thru_zero_flanger) {
            prepared_manual_thru_zero_flanger =
                std::make_unique<ManualThruZeroFlanger>(
                    sample_rate, processing_channels,
                    manual_thru_zero_flanger_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::plate_reverb) {
            prepared_plate_reverb = std::make_unique<PlateReverb>(
                sample_rate, processing_channels, plate_reverb_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::four_band_resonator) {
            prepared_four_band_resonator = std::make_unique<FourBandResonator>(
                sample_rate, four_band_resonator_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::multi_delay) {
            prepared_multi_delay = std::make_unique<MultiDelay>(
                sample_rate, 2000.0F, multi_delay_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::room_reverb) {
            prepared_room_reverb = std::make_unique<RoomReverb>(
                sample_rate, processing_channels, room_reverb_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::hall_reverb) {
            prepared_hall_reverb = std::make_unique<HallReverb>(
                sample_rate, processing_channels, hall_reverb_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::spring_reverb) {
            prepared_spring_reverb = std::make_unique<SpringReverb>(
                sample_rate, processing_channels, spring_reverb_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::convolution_reverb) {
            prepared_convolution_reverb =
                std::make_unique<ConvolutionReverb>(
                    sample_rate, processing_channels,
                    convolution_reverb_parameters_);
            if (!prepared_convolution_reverb->load_impulse_response(
                    convolution_reverb_pending_ir_,
                    convolution_reverb_pending_channels_,
                    convolution_reverb_pending_sample_rate_)) {
                return false;
            }
        }
        if (selected_effect_ == WasapiLiveEffectId::plex_delay) {
            prepared_plex_delay = std::make_unique<PlexDelay>(
                sample_rate, 2000.0F, plex_delay_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::rhythm_tap_delay) {
            prepared_rhythm_tap_delay = std::make_unique<RhythmTapDelay>(
                sample_rate, processing_channels, rhythm_tap_delay_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::chorus) {
            prepared_chorus = std::make_unique<Chorus>(
                sample_rate, processing_channels, chorus_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::delay) {
            prepared_standard_delay = std::make_unique<Delay>(
                sample_rate, processing_channels,
                standard_delay_maximum_ms,
                standard_delay_config_.delay_time_ms);
            prepared_standard_delay->configure_stereo_wet_width(
                standard_delay_config_.stereo_wet_width_percent * 0.01F);
            if (standard_delay_config_.tempo_sync) {
                prepared_standard_delay->configure_tempo(
                    standard_delay_config_.tempo_bpm,
                    standard_delay_config_.tap_division, 0.25F, 0.25F);
            }
            prepared_standard_delay->configure_repeat_filters(
                standard_delay_config_.repeat_filters_enabled,
                standard_delay_config_.repeat_low_cut_hz,
                standard_delay_config_.repeat_high_cut_hz);
        }
        if (selected_effect_ == WasapiLiveEffectId::step_tremolo) {
            prepared_step_tremolo = std::make_unique<StepTremolo>(
                sample_rate, step_tremolo_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::pitch_sequence &&
            pitch_sequence_config_.run) {
            prepared_pitch_sequence = std::make_unique<effects::PitchSequence>(
                sample_rate, processing_channels, pitch_sequence_config_);
        }
        if (selected_effect_ ==
            WasapiLiveEffectId::stereo_harmonic_tremolo) {
            prepared_stereo_harmonic_tremolo =
                std::make_unique<StereoHarmonicTremolo>(
                    sample_rate, stereo_harmonic_tremolo_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::mice_distortion) {
            prepared_mice_distortion = std::make_unique<MiceDistortion>(
                sample_rate, mice_distortion_config_);
        }
        if (selected_effect_ ==
            WasapiLiveEffectId::tone_master_tube_bias_tremolo) {
            prepared_tone_master_tube_bias_tremolo =
                std::make_unique<ToneMasterTubeBiasTremolo>(
                    sample_rate, tone_master_tube_bias_tremolo_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::rotary_speaker) {
            prepared_rotary_speaker = std::make_unique<RotarySpeaker>(
                sample_rate, processing_channels, rotary_speaker_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::stadium_feedbacker) {
            prepared_stadium_feedbacker = std::make_unique<effects::Feedbacker>(
                sample_rate, processing_channels, stadium_feedbacker_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::barber_pole_phaser) {
            prepared_barber_pole_phaser = std::make_unique<BarberPolePhaser>(
                sample_rate, processing_channels, barber_pole_phaser_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::xr1_wow_flutter) {
            prepared_xr1_wow_flutter = std::make_unique<Xr1WowFlutter>(
                sample_rate, processing_channels, xr1_wow_flutter_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::tesselator_delay) {
            prepared_tesselator_delay = std::make_unique<TesselatorDelay>(
                sample_rate, tesselator_delay_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::poly_sustain) {
            prepared_poly_sustain = std::make_unique<effects::PolySustain>(
                sample_rate, processing_channels, poly_sustain_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::prime_bbd_delay) {
            prepared_prime_bbd_delay = std::make_unique<PrimeBbdDelay>(
                sample_rate, prime_bbd_delay_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::studio_pan_delay) {
            prepared_studio_pan_delay = std::make_unique<StudioPanDelay>(
                sample_rate, studio_pan_delay_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::phrase_looper) {
            prepared_phrase_looper = std::make_unique<Looper>(
                processing_channels);
            prepared_phrase_looper->set_quantization_sample_rate(sample_rate);
            prepared_phrase_looper->set_quantization_bpm(
                phrase_looper_config_.tempo_bpm);
            prepared_phrase_looper->set_low_cut_hz(
                phrase_looper_config_.high_pass_hz);
            prepared_phrase_looper->set_high_cut_hz(
                phrase_looper_config_.low_pass_hz);
            prepared_phrase_looper->set_doubler_level_db(
                phrase_looper_config_.doubler_level_db);
            prepared_phrase_looper->set_speed_change_tempo_sync_enabled(
                phrase_looper_config_.speed_change_tempo_sync);
            prepared_phrase_looper->set_speed_change_quantization_enabled(
                phrase_looper_config_.quantize_speed_changes);
            prepared_phrase_looper->set_playback_speed(
                phrase_looper_config_.double_speed
                    ? LooperSpeed::Double
                    : phrase_looper_config_.half_speed
                          ? LooperSpeed::Half
                          : LooperSpeed::Normal);
            for (std::size_t index = 0U;
                 index < phrase_looper_pending_layer_count_; ++index) {
                PendingPhraseLooperLayer& pending =
                    phrase_looper_pending_layers_[index];
                if (!prepared_phrase_looper->adopt_saved_loop_file_layer(
                        pending.slot, std::move(pending.samples),
                        pending.channels, pending.sample_rate_hz)) {
                    return false;
                }
            }
        }
        if (selected_effect_ == WasapiLiveEffectId::glooper) {
            prepared_glooper = std::make_unique<effects::Glooper>(
                sample_rate, processing_channels);
            prepared_glooper->set_pitch_shift_semitones(
                glooper_config_.pitch_shift_semitones);
        }
        if (selected_effect_ == WasapiLiveEffectId::shuffling_looper) {
            prepared_shuffling_looper =
                std::make_unique<effects::ShufflingLooper>(
                    sample_rate, processing_channels);
            prepared_shuffling_looper->configure(shuffling_looper_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::formant_filter) {
            prepared_formant_filter = std::make_unique<FormantFilter>(
                sample_rate, formant_filter_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::stereo_filter) {
            prepared_stereo_filter = std::make_unique<StereoFilter>(
                sample_rate, stereo_filter_config_);
        }
        if (selected_effect_ ==
            WasapiLiveEffectId::fractal_diatonic_harmonizer) {
            prepared_fractal_diatonic_harmonizer =
                std::make_unique<effects::FractalDiatonicHarmonizer>(
                    sample_rate, processing_channels);
            prepared_fractal_diatonic_harmonizer->configure(
                fractal_diatonic_config_);
        }
        if (selected_effect_ == WasapiLiveEffectId::diatonic_harmonizer) {
            prepared_diatonic_harmonizer =
                std::make_unique<effects::DiatonicHarmonizer>(sample_rate, 14);
            prepared_diatonic_harmonizer->configure(diatonic_config_);
        }
        switch (selected_effect_) {
        case WasapiLiveEffectId::pedal_compressor:
            prepared_compressor = std::make_unique<PedalCompressor>(sample_rate);
            break;
        case WasapiLiveEffectId::compressor:
            prepared_compressor = std::make_unique<Compressor>(sample_rate);
            break;
        case WasapiLiveEffectId::optical_compressor:
            prepared_compressor = std::make_unique<OpticalCompressor>(sample_rate);
            break;
        case WasapiLiveEffectId::fet_compressor:
            prepared_compressor = std::make_unique<FetCompressor>(sample_rate);
            break;
        case WasapiLiveEffectId::multiband_compressor:
            prepared_compressor = std::make_unique<MultibandCompressor>(
                sample_rate, processing_channels,
                multiband_compressor_config_);
            break;
        default:
            break;
        }
    } catch (...) {
        return false;
    }
    prepared_output_eq->configure(global_output_eq_parameters_);

    if (prepared_nam_model) {
        nam_model_chain_stage_ = chain_.size();
        if (!chain_.add(*prepared_nam_model, true)) {
            nam_model_chain_stage_ = RealtimeEffectChain::kMaxStages;
            return false;
        }
    }

    if (prepared_mono_guitar_synth &&
        !chain_.add(*prepared_mono_guitar_synth, true)) {
        return false;
    }
    if (prepared_fractal_three_voice_synth &&
        !chain_.add(*prepared_fractal_three_voice_synth,
                    !fractal_three_voice_synth_bypassed_)) {
        return false;
    }
    if (prepared_guitar_graphic_eq &&
        !chain_.add(*prepared_guitar_graphic_eq, guitar_graphic_eq_active)) {
        return false;
    }
    if (prepared_shelf_tilt_eq &&
        !chain_.add(*prepared_shelf_tilt_eq, true)) {
        return false;
    }
    if (prepared_adt_spread && !chain_.add(*prepared_adt_spread, true)) {
        return false;
    }
    if (prepared_three_band_drive) {
        three_band_drive_chain_stage_ = chain_.size();
        if (!chain_.add(*prepared_three_band_drive, true)) {
            three_band_drive_chain_stage_ = RealtimeEffectChain::kMaxStages;
            return false;
        }
    }
    if (prepared_greer_lightspeed &&
        !chain_.add(*prepared_greer_lightspeed, true)) {
        return false;
    }
    if (prepared_grunt_boost &&
        !chain_.add(*prepared_grunt_boost, true)) {
        return false;
    }
    if (prepared_treble_booster &&
        !chain_.add(*prepared_treble_booster, true)) {
        return false;
    }
    if (prepared_reel_distorted &&
        !chain_.add(*prepared_reel_distorted, true)) {
        return false;
    }
    if (prepared_brit_viceroy &&
        !chain_.add(*prepared_brit_viceroy, true)) {
        return false;
    }
    if (prepared_bass_attack_softener) {
        bass_attack_softener_chain_stage_ = chain_.size();
        if (!chain_.add(*prepared_bass_attack_softener,
                        bass_attack_softener_startup_enabled_)) {
            bass_attack_softener_chain_stage_ = RealtimeEffectChain::kMaxStages;
            return false;
        }
    }
    if (prepared_pick_burst) {
        pick_burst_chain_stage_ = chain_.size();
        if (!chain_.add(*prepared_pick_burst, pick_burst_startup_enabled_)) {
            pick_burst_chain_stage_ = RealtimeEffectChain::kMaxStages;
            return false;
        }
    }
    if (prepared_fractal_chromatic_pitch &&
        !chain_.add(*prepared_fractal_chromatic_pitch,
                    !fractal_chromatic_pitch_bypassed_)) {
        return false;
    }
    if (prepared_poly_pitch_shifter &&
        !chain_.add(*prepared_poly_pitch_shifter, true)) {
        return false;
    }
    if (prepared_five_band_eq && !chain_.add(*prepared_five_band_eq, true)) {
        return false;
    }
    if (prepared_flanger && !chain_.add(*prepared_flanger, true)) {
        return false;
    }
    if (prepared_manual_thru_zero_flanger &&
        !chain_.add(*prepared_manual_thru_zero_flanger, true)) {
        return false;
    }
    if (prepared_plate_reverb && !chain_.add(*prepared_plate_reverb, true)) {
        return false;
    }
    if (prepared_four_band_resonator &&
        !chain_.add(*prepared_four_band_resonator,
                    four_band_resonator_enabled_)) {
        return false;
    }
    if (prepared_multi_delay && !chain_.add(*prepared_multi_delay, true)) {
        return false;
    }
    if (prepared_room_reverb && !chain_.add(*prepared_room_reverb, true)) {
        return false;
    }
    if (prepared_hall_reverb && !chain_.add(*prepared_hall_reverb, true)) {
        return false;
    }
    if (prepared_spring_reverb &&
        !chain_.add(*prepared_spring_reverb, true)) {
        return false;
    }
    if (prepared_convolution_reverb &&
        !chain_.add(*prepared_convolution_reverb, true)) {
        return false;
    }
    if (prepared_plex_delay && !chain_.add(*prepared_plex_delay, true)) {
        return false;
    }
    if (prepared_rhythm_tap_delay) {
        rhythm_tap_delay_chain_stage_ = chain_.size();
        if (!chain_.add(*prepared_rhythm_tap_delay, true)) {
            rhythm_tap_delay_chain_stage_ = RealtimeEffectChain::kMaxStages;
            return false;
        }
    }
    if (prepared_chorus && !chain_.add(*prepared_chorus, true)) {
        return false;
    }
    if (prepared_standard_delay &&
        !chain_.add(*prepared_standard_delay, true)) {
        return false;
    }
    if (prepared_step_tremolo &&
        !chain_.add(*prepared_step_tremolo, true)) {
        return false;
    }
    if (prepared_pitch_sequence &&
        !chain_.add(*prepared_pitch_sequence, pitch_sequence_config_.run)) {
        return false;
    }
    if (prepared_stereo_harmonic_tremolo &&
        !chain_.add(*prepared_stereo_harmonic_tremolo, true)) {
        return false;
    }
    if (prepared_mice_distortion &&
        !chain_.add(*prepared_mice_distortion, true)) {
        return false;
    }
    if (prepared_tone_master_tube_bias_tremolo &&
        !chain_.add(*prepared_tone_master_tube_bias_tremolo, true)) {
        return false;
    }
    if (prepared_rotary_speaker &&
        !chain_.add(*prepared_rotary_speaker, true)) {
        return false;
    }
    if (prepared_stadium_feedbacker &&
        !chain_.add(*prepared_stadium_feedbacker,
                    stadium_feedbacker_enabled_)) {
        return false;
    }
    if (prepared_barber_pole_phaser &&
        !chain_.add(*prepared_barber_pole_phaser, true)) {
        return false;
    }
    if (prepared_xr1_wow_flutter &&
        !chain_.add(*prepared_xr1_wow_flutter, true)) {
        return false;
    }
    if (prepared_tesselator_delay &&
        !chain_.add(*prepared_tesselator_delay, true)) {
        return false;
    }
    if (prepared_poly_sustain) {
        poly_sustain_chain_stage_ = chain_.size();
        if (!chain_.add(*prepared_poly_sustain, false)) {
            poly_sustain_chain_stage_ = RealtimeEffectChain::kMaxStages;
            return false;
        }
    }
    if (prepared_prime_bbd_delay &&
        !chain_.add(*prepared_prime_bbd_delay, true)) {
        return false;
    }
    if (prepared_studio_pan_delay &&
        !chain_.add(*prepared_studio_pan_delay, true)) {
        return false;
    }
    if (prepared_formant_filter &&
        !chain_.add(*prepared_formant_filter, true)) {
        return false;
    }
    if (prepared_stereo_filter &&
        !chain_.add(*prepared_stereo_filter, true)) {
        return false;
    }
    if (prepared_fractal_diatonic_harmonizer &&
        !chain_.add(*prepared_fractal_diatonic_harmonizer, true)) {
        return false;
    }
    if (prepared_diatonic_harmonizer &&
        !chain_.add(*prepared_diatonic_harmonizer, true)) {
        return false;
    }
    if (prepared_phrase_looper &&
        !chain_.add(*prepared_phrase_looper, true)) {
        return false;
    }
    if (prepared_glooper && !chain_.add(*prepared_glooper, true)) {
        return false;
    }
    if (prepared_shuffling_looper &&
        !chain_.add(*prepared_shuffling_looper, true)) {
        return false;
    }
    if (prepared_compressor && !chain_.add(*prepared_compressor, true)) {
        return false;
    }
    if (selected_effect_ == WasapiLiveEffectId::fast_hard_gate &&
        !chain_.add(fast_hard_gate_, true)) {
        return false;
    }
    if (chain_.size() > 0U) {
        if (!chain_.set_block_mix_percent(0U, block_mix_percent_)) {
            return false;
        }
    } else if (block_mix_percent_ != kDefaultBlockMixPercent) {
        return false;
    }
    if (selected_effect_ == WasapiLiveEffectId::audio_driven_synth) {
        audio_driven_synth_.configure(sample_rate,
                                      audio_driven_synth_.parameters());
    }
    clean_boost_.configure_smoothing(sample_rate, 10.0F);
    clean_boost_.set_gain_db_immediate(0.0F);
    peak_limiter_.configure(sample_rate, kLimiterCeilingDb,
                            kLimiterReleaseMs);
    global_output_eq_ = std::move(prepared_output_eq);
    nam_model_ = std::move(prepared_nam_model);
    nam_model_enabled_requested_.store(true, std::memory_order_relaxed);
    nam_model_enabled_applied_ = true;
    three_band_drive_ = std::move(prepared_three_band_drive);
    three_band_drive_enabled_requested_.store(true, std::memory_order_relaxed);
    three_band_drive_enabled_applied_ = true;
    grunt_boost_ = std::move(prepared_grunt_boost);
    treble_booster_ = std::move(prepared_treble_booster);
    reel_distorted_ = std::move(prepared_reel_distorted);
    brit_viceroy_ = std::move(prepared_brit_viceroy);
    bass_attack_softener_ = std::move(prepared_bass_attack_softener);
    bass_attack_softener_enabled_requested_.store(
        bass_attack_softener_startup_enabled_, std::memory_order_relaxed);
    bass_attack_softener_enabled_applied_ =
        bass_attack_softener_startup_enabled_;
    pick_burst_ = std::move(prepared_pick_burst);
    pick_burst_enabled_requested_.store(
        pick_burst_startup_enabled_, std::memory_order_relaxed);
    pick_burst_enabled_applied_ = pick_burst_startup_enabled_;
    mono_guitar_synth_ = std::move(prepared_mono_guitar_synth);
    fractal_three_voice_synth_ =
        std::move(prepared_fractal_three_voice_synth);
    guitar_graphic_eq_ = std::move(prepared_guitar_graphic_eq);
    shelf_tilt_eq_ = std::move(prepared_shelf_tilt_eq);
    adt_spread_ = std::move(prepared_adt_spread);
    greer_lightspeed_ = std::move(prepared_greer_lightspeed);
    fractal_chromatic_pitch_ = std::move(prepared_fractal_chromatic_pitch);
    poly_pitch_shifter_ = std::move(prepared_poly_pitch_shifter);
    poly_pitch_shifter_position_applied_ =
        poly_pitch_shifter_config_.expression_position;
    poly_pitch_shifter_position_requested_.store(
        poly_pitch_shifter_config_.expression_position,
        std::memory_order_relaxed);
    five_band_eq_ = std::move(prepared_five_band_eq);
    flanger_ = std::move(prepared_flanger);
    manual_thru_zero_flanger_ =
        std::move(prepared_manual_thru_zero_flanger);
    plate_reverb_ = std::move(prepared_plate_reverb);
    four_band_resonator_ = std::move(prepared_four_band_resonator);
    multi_delay_ = std::move(prepared_multi_delay);
    room_reverb_ = std::move(prepared_room_reverb);
    hall_reverb_ = std::move(prepared_hall_reverb);
    spring_reverb_ = std::move(prepared_spring_reverb);
    convolution_reverb_ = std::move(prepared_convolution_reverb);
    std::vector<float>().swap(convolution_reverb_pending_ir_);
    plex_delay_ = std::move(prepared_plex_delay);
    rhythm_tap_delay_ = std::move(prepared_rhythm_tap_delay);
    rhythm_tap_delay_enabled_requested_.store(true,
                                               std::memory_order_relaxed);
    rhythm_tap_delay_enabled_applied_ = true;
    chorus_ = std::move(prepared_chorus);
    standard_delay_ = std::move(prepared_standard_delay);
    step_tremolo_ = std::move(prepared_step_tremolo);
    pitch_sequence_ = std::move(prepared_pitch_sequence);
    stereo_harmonic_tremolo_ =
        std::move(prepared_stereo_harmonic_tremolo);
    mice_distortion_ = std::move(prepared_mice_distortion);
    tone_master_tube_bias_tremolo_ =
        std::move(prepared_tone_master_tube_bias_tremolo);
    rotary_speaker_ = std::move(prepared_rotary_speaker);
    stadium_feedbacker_ = std::move(prepared_stadium_feedbacker);
    barber_pole_phaser_ = std::move(prepared_barber_pole_phaser);
    xr1_wow_flutter_ = std::move(prepared_xr1_wow_flutter);
    tesselator_delay_ = std::move(prepared_tesselator_delay);
    poly_sustain_ = std::move(prepared_poly_sustain);
    prime_bbd_delay_ = std::move(prepared_prime_bbd_delay);
    studio_pan_delay_ = std::move(prepared_studio_pan_delay);
    phrase_looper_ = std::move(prepared_phrase_looper);
    glooper_ = std::move(prepared_glooper);
    shuffling_looper_ = std::move(prepared_shuffling_looper);
    formant_filter_ = std::move(prepared_formant_filter);
    stereo_filter_ = std::move(prepared_stereo_filter);
    fractal_diatonic_harmonizer_ =
        std::move(prepared_fractal_diatonic_harmonizer);
    diatonic_harmonizer_ = std::move(prepared_diatonic_harmonizer);
    poly_sustain_enabled_requested_.store(false, std::memory_order_relaxed);
    poly_sustain_enabled_applied_ = false;
    compressor_effect_ = std::move(prepared_compressor);
    for (std::size_t band = 0U; band < five_band_eq_config_.bands.size(); ++band) {
        const bool enabled = five_band_eq_config_.bands[band].enabled;
        five_band_eq_requested_enabled_[band].store(
            enabled, std::memory_order_relaxed);
        five_band_eq_applied_enabled_[band] = enabled;
    }
    chain_.reset();
    if (phrase_looper_ && !phrase_looper_pending_loop_.empty() &&
        !phrase_looper_->load_loop_samples(phrase_looper_pending_loop_)) {
        return false;
    }
    std::vector<float>().swap(phrase_looper_pending_loop_);
    phrase_looper_pending_channels_ = 0U;
    phrase_looper_pending_sample_rate_hz_ = 0U;
    for (PendingPhraseLooperLayer& pending : phrase_looper_pending_layers_) {
        pending = {};
    }
    phrase_looper_pending_layer_count_ = 0U;
    global_output_eq_->reset();
    peak_limiter_.reset();
    if (selected_effect_ == WasapiLiveEffectId::prime_drum_machine_count_in) {
        drum_machine_->start_with_count_in();
    } else if (selected_effect_ == WasapiLiveEffectId::prime_drum_machine) {
        drum_machine_->set_running(true);
    }
    prime_drum_accent_requested_pressed_.store(false,
                                               std::memory_order_relaxed);
    prime_drum_accent_applied_pressed_ = false;
    prime_drum_fill_requested_.store(false, std::memory_order_relaxed);
    prime_drum_next_pattern_requested_pressed_.store(
        false, std::memory_order_relaxed);
    prime_drum_next_pattern_applied_pressed_ = false;
    prime_drum_outro_requested_.store(false, std::memory_order_relaxed);
    compressor_gain_reduction_db_.store(0.0F, std::memory_order_relaxed);
    standard_delay_tempo_request_bpm_.store(0.0F, std::memory_order_relaxed);
    studio_pan_delay_tempo_request_bpm_.store(
        0.0F, std::memory_order_relaxed);
    phrase_looper_command_requested_.store(0U, std::memory_order_relaxed);
    glooper_command_requested_.store(0U, std::memory_order_relaxed);
    shuffling_looper_command_requested_.store(0U, std::memory_order_relaxed);
    modulation_phase_reset_requested_.store(false, std::memory_order_relaxed);
    phrase_looper_double_pending_.store(false, std::memory_order_relaxed);
    max_callback_frames_ = runtime.max_block_frames;
    input_channels_ = runtime.input_channels;
    output_channels_ = runtime.output_channels;
    pre_pedal_pitch_ = std::move(prepared_pre_pedal_pitch);
    callback_failed_.store(false, std::memory_order_relaxed);
    ready_.store(true, std::memory_order_release);
    return true;
}

void WasapiLiveEffectProcessor::process_callback(
    void* context, const float* input_interleaved,
    std::uint16_t input_channels, float* output_interleaved,
    std::uint16_t output_channels, std::uint32_t frames) noexcept {
    if (context == nullptr) {
        if (output_interleaved != nullptr && frames <= kMaxCallbackFrames &&
            output_channels >= 1U && output_channels <= kMaximumBackendChannels) {
            std::fill_n(output_interleaved,
                        static_cast<std::size_t>(frames) * output_channels,
                        0.0F);
        }
        return;
    }
    static_cast<WasapiLiveEffectProcessor*>(context)->process(
        input_interleaved, input_channels, output_interleaved,
        output_channels, frames);
}

void WasapiLiveEffectProcessor::process(
    const float* input_interleaved, std::uint16_t input_channels,
    float* output_interleaved, std::uint16_t output_channels,
    std::uint32_t frames) noexcept {
    if (output_interleaved != nullptr && frames <= kMaxCallbackFrames &&
        output_channels >= 1U && output_channels <= kMaximumBackendChannels) {
        std::fill_n(output_interleaved,
                    static_cast<std::size_t>(frames) * output_channels,
                    0.0F);
    }

    if (!ready_.load(std::memory_order_acquire)) {
        if (input_interleaved == nullptr || output_interleaved == nullptr ||
            frames == 0U || frames > kMaxCallbackFrames ||
            !supported_processor_channels(input_channels) ||
            !supported_processor_channels(output_channels)) {
            callback_failed_.store(true, std::memory_order_release);
            return;
        }
        if (selected_effect_ == WasapiLiveEffectId::nam_amp) {
            const auto processing_channels = std::max(input_channels,
                                                      output_channels);
            const std::size_t input_samples =
                static_cast<std::size_t>(frames) * input_channels;
            const std::size_t processing_samples =
                static_cast<std::size_t>(frames) * processing_channels;
            const std::size_t output_samples =
                static_cast<std::size_t>(frames) * output_channels;
            const auto processing = std::span<float>(
                processing_scratch_.data(), processing_samples);
            const auto input_conversion = convert_channels(
                std::span<const float>(input_interleaved, input_samples),
                input_channels, processing, processing_channels);
            if (!input_conversion.succeeded()) {
                callback_failed_.store(true, std::memory_order_release);
                return;
            }
            startup_transition_.begin_block(processing, processing_channels,
                                            false);
            startup_transition_.end_block(processing, processing_channels);
            const auto output_conversion = convert_channels(
                std::span<const float>(processing.data(), processing.size()),
                processing_channels,
                std::span<float>(output_interleaved, output_samples),
                output_channels);
            if (!output_conversion.succeeded()) {
                std::fill_n(output_interleaved, output_samples, 0.0F);
                callback_failed_.store(true, std::memory_order_release);
            }
        }
        return;
    }
    if (input_interleaved == nullptr || output_interleaved == nullptr ||
        frames == 0U || frames > max_callback_frames_ ||
        input_channels != input_channels_ ||
        output_channels != output_channels_ ||
        !supported_processor_channels(input_channels) ||
        !supported_processor_channels(output_channels)) {
        callback_failed_.store(true, std::memory_order_release);
        return;
    }

    if (has_modulation_phase_reset_hook(selected_effect_) &&
        modulation_phase_reset_requested_.load(std::memory_order_acquire) &&
        modulation_phase_reset_requested_.exchange(
            false, std::memory_order_acq_rel)) {
        chain_.reset_modulation_phase();
    }

    if (selected_effect_ == WasapiLiveEffectId::delay && standard_delay_) {
        const float requested_bpm = standard_delay_tempo_request_bpm_.exchange(
            0.0F, std::memory_order_acq_rel);
        if (requested_bpm >= 20.0F && requested_bpm <= 300.0F) {
            standard_delay_->configure_tempo(
                requested_bpm, standard_delay_config_.tap_division,
                0.25F, 0.25F);
        }
    }
    if (selected_effect_ == WasapiLiveEffectId::studio_pan_delay &&
        studio_pan_delay_) {
        const float requested_bpm = studio_pan_delay_tempo_request_bpm_.exchange(
            0.0F, std::memory_order_acq_rel);
        if (requested_bpm >= 20.0F && requested_bpm <= 300.0F) {
            studio_pan_delay_->set_tempo_sync(true);
            studio_pan_delay_->set_tempo_bpm(requested_bpm);
        }
    }

    const bool drum_machine_selected =
        selected_effect_ == WasapiLiveEffectId::prime_drum_machine ||
        selected_effect_ == WasapiLiveEffectId::prime_drum_machine_count_in;
    const auto processing_channels = drum_machine_selected
        ? static_cast<std::uint16_t>(2U)
        : std::max(input_channels, output_channels);
    const std::size_t input_samples =
        static_cast<std::size_t>(frames) * input_channels;
    const std::size_t processing_samples =
        static_cast<std::size_t>(frames) * processing_channels;
    const std::size_t output_samples =
        static_cast<std::size_t>(frames) * output_channels;
    const auto input = std::span<const float>(input_interleaved,
                                               input_samples);
    const auto processing = std::span<float>(processing_scratch_.data(),
                                              processing_samples);
    const auto converted_input = convert_channels(
        input, input_channels, processing, processing_channels);
    if (converted_input.succeeded()) {
        startup_transition_.begin_block(processing, processing_channels, true);
    }
    const bool selected_effect_is_input_gate =
        selected_effect_ == WasapiLiveEffectId::noise_gate ||
        selected_effect_ == WasapiLiveEffectId::fast_hard_gate ||
        selected_effect_ == WasapiLiveEffectId::gate_expander;
    if (converted_input.succeeded() && pre_pedal_pitch_ &&
        !selected_effect_is_input_gate) {
        pre_pedal_pitch_->process_interleaved(processing, processing_channels);
    }
    if (selected_effect_ == WasapiLiveEffectId::poly_pitch_shifter &&
        poly_pitch_shifter_) {
        const float requested_position =
            poly_pitch_shifter_position_requested_.load(
                std::memory_order_acquire);
        if (requested_position != poly_pitch_shifter_position_applied_) {
            poly_pitch_shifter_->set_expression_position(
                poly_pitch_shifter_config_.target_semitones,
                requested_position);
            poly_pitch_shifter_position_applied_ = requested_position;
        }
    }
    if (selected_effect_ == WasapiLiveEffectId::five_band_parametric_eq &&
        five_band_eq_) {
        for (std::size_t band = 0U;
             band < five_band_eq_requested_enabled_.size(); ++band) {
            const bool requested = five_band_eq_requested_enabled_[band].load(
                std::memory_order_acquire);
            if (requested != five_band_eq_applied_enabled_[band]) {
                five_band_eq_->set_band_enabled(
                    static_cast<std::uint32_t>(band), requested);
                five_band_eq_applied_enabled_[band] = requested;
            }
        }
    }
    if (selected_effect_ == WasapiLiveEffectId::rhythm_tap_delay &&
        rhythm_tap_delay_) {
        const bool requested = rhythm_tap_delay_enabled_requested_.load(
            std::memory_order_acquire);
        if (requested != rhythm_tap_delay_enabled_applied_) {
            if (!chain_.set_enabled(rhythm_tap_delay_chain_stage_, requested)) {
                callback_failed_.store(true, std::memory_order_release);
                return;
            }
            rhythm_tap_delay_enabled_applied_ = requested;
        }
    }
    if (selected_effect_ == WasapiLiveEffectId::poly_sustain && poly_sustain_) {
        const bool requested = poly_sustain_enabled_requested_.load(
            std::memory_order_acquire);
        if (requested != poly_sustain_enabled_applied_) {
            if (!chain_.set_enabled(poly_sustain_chain_stage_, requested)) {
                callback_failed_.store(true, std::memory_order_release);
                return;
            }
            poly_sustain_enabled_applied_ = requested;
        }
    }
    if (selected_effect_ == WasapiLiveEffectId::three_band_drive &&
        three_band_drive_) {
        const bool requested = three_band_drive_enabled_requested_.load(
            std::memory_order_acquire);
        if (requested != three_band_drive_enabled_applied_) {
            if (!chain_.set_enabled(three_band_drive_chain_stage_, requested)) {
                callback_failed_.store(true, std::memory_order_release);
                return;
            }
            three_band_drive_enabled_applied_ = requested;
        }
    }
    if (selected_effect_ == WasapiLiveEffectId::bass_attack_softener &&
        bass_attack_softener_) {
        const bool requested = bass_attack_softener_enabled_requested_.load(
            std::memory_order_acquire);
        if (requested != bass_attack_softener_enabled_applied_) {
            if (!chain_.set_enabled(bass_attack_softener_chain_stage_,
                                    requested)) {
                callback_failed_.store(true, std::memory_order_release);
                return;
            }
            bass_attack_softener_enabled_applied_ = requested;
        }
    }
    if (selected_effect_ == WasapiLiveEffectId::pick_burst && pick_burst_) {
        const bool requested = pick_burst_enabled_requested_.load(
            std::memory_order_acquire);
        if (requested != pick_burst_enabled_applied_) {
            if (!chain_.set_enabled(pick_burst_chain_stage_, requested)) {
                callback_failed_.store(true, std::memory_order_release);
                return;
            }
            pick_burst_enabled_applied_ = requested;
        }
    }
    if (selected_effect_ == WasapiLiveEffectId::nam_amp && nam_model_) {
        const bool requested = nam_model_enabled_requested_.load(
            std::memory_order_acquire);
        if (requested != nam_model_enabled_applied_) {
            if (!chain_.set_enabled(nam_model_chain_stage_, requested)) {
                callback_failed_.store(true, std::memory_order_release);
                return;
            }
            nam_model_enabled_applied_ = requested;
        }
    }
    if (selected_effect_ == WasapiLiveEffectId::phrase_looper &&
        phrase_looper_) {
        const auto command = static_cast<WasapiPhraseLooperCommand>(
            phrase_looper_command_requested_.exchange(
                static_cast<std::uint8_t>(WasapiPhraseLooperCommand::none),
                std::memory_order_acq_rel));
        switch (command) {
        case WasapiPhraseLooperCommand::record:
            (void)phrase_looper_->record();
            break;
        case WasapiPhraseLooperCommand::play:
            (void)phrase_looper_->play();
            break;
        case WasapiPhraseLooperCommand::stop:
            phrase_looper_->stop();
            break;
        case WasapiPhraseLooperCommand::half_speed_off:
            phrase_looper_->set_half_speed(false);
            break;
        case WasapiPhraseLooperCommand::half_speed_on:
            phrase_looper_->set_half_speed(true);
            break;
        case WasapiPhraseLooperCommand::double_loop:
            (void)phrase_looper_->double_loop();
            break;
        case WasapiPhraseLooperCommand::cut_at_playhead:
            (void)phrase_looper_->cut_at_playhead();
            break;
        case WasapiPhraseLooperCommand::overdub:
            (void)phrase_looper_->overdub();
            break;
        case WasapiPhraseLooperCommand::normal_speed:
            phrase_looper_->set_playback_speed(LooperSpeed::Normal);
            break;
        case WasapiPhraseLooperCommand::double_speed_off:
            phrase_looper_->set_double_speed(false);
            break;
        case WasapiPhraseLooperCommand::double_speed_on:
            phrase_looper_->set_double_speed(true);
            break;
        case WasapiPhraseLooperCommand::none:
            break;
        }
    }
    if (selected_effect_ == WasapiLiveEffectId::glooper && glooper_) {
        const std::uint8_t packed = glooper_command_requested_.exchange(
            0U, std::memory_order_acq_rel);
        const std::uint8_t lane_code = packed >> 4U;
        const auto command = static_cast<WasapiGlooperCommand>(packed & 0x0FU);
        if (lane_code >= 1U && lane_code <= effects::Glooper::kLaneCount) {
            const std::size_t lane = static_cast<std::size_t>(lane_code - 1U);
            switch (command) {
            case WasapiGlooperCommand::record:
                (void)glooper_->record(lane);
                break;
            case WasapiGlooperCommand::play:
                (void)glooper_->play(lane);
                break;
            case WasapiGlooperCommand::stop:
                glooper_->stop(lane);
                break;
            case WasapiGlooperCommand::clear:
                (void)glooper_->clear(lane);
                break;
            case WasapiGlooperCommand::none:
                break;
            }
        }
    }
    if (selected_effect_ == WasapiLiveEffectId::shuffling_looper &&
        shuffling_looper_) {
        const auto command = static_cast<WasapiShufflingLooperCommand>(
            shuffling_looper_command_requested_.exchange(
                0U, std::memory_order_acq_rel));
        switch (command) {
        case WasapiShufflingLooperCommand::record:
            (void)shuffling_looper_->record();
            break;
        case WasapiShufflingLooperCommand::stop_recording:
            (void)shuffling_looper_->stop_recording();
            break;
        case WasapiShufflingLooperCommand::play:
            (void)shuffling_looper_->play();
            break;
        case WasapiShufflingLooperCommand::stop:
            shuffling_looper_->stop();
            break;
        case WasapiShufflingLooperCommand::randomize:
            (void)shuffling_looper_->randomize_sequence();
            break;
        case WasapiShufflingLooperCommand::clear:
            (void)shuffling_looper_->clear();
            break;
        case WasapiShufflingLooperCommand::none:
            break;
        }
    }
    if (drum_machine_selected && drum_machine_) {
        drum_machine_->set_muted(prime_drum_muted_requested_.load(
            std::memory_order_acquire));
        if (prime_drum_fill_requested_.exchange(
                false, std::memory_order_acq_rel)) {
            drum_machine_->trigger_fill();
        }
        const bool next_pattern_pressed =
            prime_drum_next_pattern_requested_pressed_.load(
                std::memory_order_acquire);
        if (next_pattern_pressed != prime_drum_next_pattern_applied_pressed_) {
            prime_drum_next_pattern_applied_pressed_ = next_pattern_pressed;
            if (next_pattern_pressed) {
                drum_machine_->next_pattern_press();
            } else {
                drum_machine_->next_pattern_release();
            }
        }
        if (prime_drum_outro_requested_.exchange(
                false, std::memory_order_acq_rel)) {
            drum_machine_->request_outro();
        }
        const bool accent_pressed =
            prime_drum_accent_requested_pressed_.load(
                std::memory_order_acquire);
        if (accent_pressed != prime_drum_accent_applied_pressed_) {
            prime_drum_accent_applied_pressed_ = accent_pressed;
            if (accent_pressed) {
                drum_machine_->trigger_accent();
            } else {
                drum_machine_->release_accent();
            }
        }
    }
    bool chain_processed = false;
    if (converted_input.succeeded() &&
        (pedal_compressor_external_sidechain_ ||
         optical_compressor_external_sidechain_ ||
         fet_compressor_external_sidechain_ ||
         multiband_compressor_external_sidechain_ ||
         compressor_external_sidechain_ ||
         fast_hard_gate_external_sidechain_ ||
         noise_gate_external_sidechain_ ||
         auto_swell_external_sidechain_ ||
         gate_expander_external_sidechain_)) {
        if (processing_channels != 2U || input_channels != 2U) {
            callback_failed_.store(true, std::memory_order_release);
            return;
        }
        for (std::uint32_t frame = 0U; frame < frames; ++frame) {
            const std::size_t offset = static_cast<std::size_t>(frame) * 2U;
            const float program_sample = processing_scratch_[offset];
            compressor_detector_scratch_[frame] = processing_scratch_[offset + 1U];
            processing_scratch_[offset + 1U] = program_sample;
        }
        chain_processed = chain_.process_with_detector(
            processing, processing_channels,
            std::span<const float>(compressor_detector_scratch_.data(), frames),
            1U, std::span<float>(block_mix_scratch_.data(), processing_samples));
    } else if (converted_input.succeeded() &&
               fractal_diatonic_external_guide_) {
        if (processing_channels != 2U || input_channels != 2U) {
            callback_failed_.store(true, std::memory_order_release);
            return;
        }
        for (std::uint32_t frame = 0U; frame < frames; ++frame) {
            const std::size_t offset = static_cast<std::size_t>(frame) * 2U;
            const float program_sample = processing_scratch_[offset];
            compressor_detector_scratch_[frame] =
                processing_scratch_[offset + 1U];
            processing_scratch_[offset + 1U] = program_sample;
        }
        chain_processed = chain_.process_with_guide(
            processing, processing_channels,
            std::span<const float>(compressor_detector_scratch_.data(), frames),
            1U, std::span<float>(block_mix_scratch_.data(), processing_samples));
    } else if (converted_input.succeeded()) {
        chain_processed = chain_.process(
            processing, processing_channels,
            std::span<float>(block_mix_scratch_.data(), processing_samples));
    }
    if (chain_processed && pre_pedal_pitch_ &&
        selected_effect_is_input_gate) {
        pre_pedal_pitch_->process_interleaved(processing, processing_channels);
    }
    if (selected_effect_ == WasapiLiveEffectId::phrase_looper &&
        phrase_looper_) {
        phrase_looper_double_pending_.store(
            phrase_looper_->double_pending(), std::memory_order_release);
    }
    if (!converted_input.succeeded() || !global_output_eq_ || !chain_processed) {
        callback_failed_.store(true, std::memory_order_release);
        return;
    }
    compressor_gain_reduction_db_.store(
        compressor_effect_ ? compressor_effect_->gain_reduction_db() : 0.0F,
        std::memory_order_relaxed);
    global_output_eq_->process(processing, processing_channels);
    prime_rig_width_.process(
        std::span<float>(processing_scratch_.data(), processing_samples),
        processing_channels);
    peak_limiter_.process(processing, processing_channels);
    startup_transition_.end_block(processing, processing_channels);

    const auto converted_output = convert_channels(
        std::span<const float>(processing_scratch_.data(), processing_samples),
        processing_channels,
        std::span<float>(output_interleaved, output_samples), output_channels);
    if (!converted_output.succeeded()) {
        std::fill_n(output_interleaved, output_samples, 0.0F);
        callback_failed_.store(true, std::memory_order_release);
    }
}

} // namespace tabletfx::audio
