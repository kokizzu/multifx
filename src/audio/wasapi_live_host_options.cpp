#include "tabletfx/audio/wasapi_live_host_options.hpp"

#include "tabletfx/audio/lfo1_controller.hpp"

#include <algorithm>
#include <array>
#include <cerrno>
#include <charconv>
#include <cmath>
#include <cstddef>
#include <cstdlib>

namespace tabletfx::audio {
namespace {

bool parse_boolean(std::string_view text, bool& value) noexcept {
    if (text == "on" || text == "active") {
        value = true;
        return true;
    }
    if (text == "off" || text == "bypassed") {
        value = false;
        return true;
    }
    return false;
}

bool parse_stereo_filter_lfo_shape(
    const std::string_view text,
    StereoFilterLfoShape& shape) noexcept {
    if (text == "sine") shape = StereoFilterLfoShape::Sine;
    else if (text == "triangle") shape = StereoFilterLfoShape::Triangle;
    else if (text == "square") shape = StereoFilterLfoShape::Square;
    else if (text == "saw-up") shape = StereoFilterLfoShape::SawUp;
    else if (text == "saw-down") shape = StereoFilterLfoShape::SawDown;
    else if (text == "random") shape = StereoFilterLfoShape::Random;
    else if (text == "log") shape = StereoFilterLfoShape::Log;
    else if (text == "exponential") shape = StereoFilterLfoShape::Exponential;
    else if (text == "trapezoid") shape = StereoFilterLfoShape::Trapezoid;
    else if (text == "astable") shape = StereoFilterLfoShape::Astable;
    else return false;
    return true;
}

bool parse_bypass(std::string_view text, bool& bypassed) noexcept {
    if (text == "bypassed") {
        bypassed = true;
        return true;
    }
    if (text == "active") {
        bypassed = false;
        return true;
    }
    return false;
}

bool parse_three_band_drive_character(
    const std::string_view text, const bool high_band,
    ThreeBandDriveCharacter& character) noexcept {
    if (text == "soft") character = ThreeBandDriveCharacter::Soft;
    else if (text == "tube") character = ThreeBandDriveCharacter::Tube;
    else if (text == "grind") character = ThreeBandDriveCharacter::Grind;
    else if (text == "fuzz") character = ThreeBandDriveCharacter::Fuzz;
    else if (text == "fizz") character = ThreeBandDriveCharacter::Fizz;
    else return false;

    return high_band
               ? character == ThreeBandDriveCharacter::Soft ||
                     character == ThreeBandDriveCharacter::Tube ||
                     character == ThreeBandDriveCharacter::Fizz
               : character != ThreeBandDriveCharacter::Fizz;
}

bool parse_delay_division(std::string_view text,
                          DelayDivision& division) noexcept {
    if (text == "whole") division = DelayDivision::whole;
    else if (text == "dotted-half") division = DelayDivision::dotted_half;
    else if (text == "half") division = DelayDivision::half;
    else if (text == "dotted-quarter") division = DelayDivision::dotted_quarter;
    else if (text == "quarter") division = DelayDivision::quarter;
    else if (text == "quarter-triplet") division = DelayDivision::quarter_triplet;
    else if (text == "dotted-eighth") division = DelayDivision::dotted_eighth;
    else if (text == "eighth") division = DelayDivision::eighth;
    else if (text == "eighth-triplet") division = DelayDivision::eighth_triplet;
    else if (text == "dotted-sixteenth") division = DelayDivision::dotted_sixteenth;
    else if (text == "sixteenth") division = DelayDivision::sixteenth;
    else if (text == "sixteenth-triplet") division = DelayDivision::sixteenth_triplet;
    else if (text == "thirty-second") division = DelayDivision::thirty_second;
    else if (text == "sixty-fourth") division = DelayDivision::sixty_fourth;
    else return false;
    return true;
}

bool parse_rhythm_tap_division(std::string_view text,
                               TenTapDivision& division) noexcept {
    if (text == "free" || text == "none") division = TenTapDivision::free;
    else if (text == "whole") division = TenTapDivision::whole;
    else if (text == "dotted-half") division = TenTapDivision::dotted_half;
    else if (text == "half") division = TenTapDivision::half;
    else if (text == "half-triplet") division = TenTapDivision::half_triplet;
    else if (text == "dotted-quarter") division = TenTapDivision::dotted_quarter;
    else if (text == "quarter") division = TenTapDivision::quarter;
    else if (text == "quarter-triplet") division = TenTapDivision::quarter_triplet;
    else if (text == "dotted-eighth") division = TenTapDivision::dotted_eighth;
    else if (text == "eighth") division = TenTapDivision::eighth;
    else if (text == "eighth-triplet") division = TenTapDivision::eighth_triplet;
    else if (text == "dotted-sixteenth") division = TenTapDivision::dotted_sixteenth;
    else if (text == "sixteenth") division = TenTapDivision::sixteenth;
    else if (text == "sixteenth-triplet") division = TenTapDivision::sixteenth_triplet;
    else if (text == "thirty-second") division = TenTapDivision::thirty_second;
    else if (text == "thirty-second-triplet") division = TenTapDivision::thirty_second_triplet;
    else return false;
    return true;
}

bool parse_studio_delay_tap_division(
    std::string_view text, StudioDelayTapDivision& division) noexcept {
    if (text == "whole") division = StudioDelayTapDivision::Whole;
    else if (text == "dotted-half") division = StudioDelayTapDivision::DottedHalf;
    else if (text == "half") division = StudioDelayTapDivision::Half;
    else if (text == "dotted-quarter") division = StudioDelayTapDivision::DottedQuarter;
    else if (text == "quarter") division = StudioDelayTapDivision::Quarter;
    else if (text == "quarter-triplet") division = StudioDelayTapDivision::QuarterTriplet;
    else if (text == "dotted-eighth") division = StudioDelayTapDivision::DottedEighth;
    else if (text == "eighth") division = StudioDelayTapDivision::Eighth;
    else if (text == "eighth-triplet") division = StudioDelayTapDivision::EighthTriplet;
    else if (text == "dotted-sixteenth") division = StudioDelayTapDivision::DottedSixteenth;
    else if (text == "sixteenth") division = StudioDelayTapDivision::Sixteenth;
    else if (text == "sixteenth-triplet") division = StudioDelayTapDivision::SixteenthTriplet;
    else if (text == "dotted-thirty-second") division = StudioDelayTapDivision::DottedThirtySecond;
    else if (text == "thirty-second") division = StudioDelayTapDivision::ThirtySecond;
    else if (text == "dotted-sixty-fourth") division = StudioDelayTapDivision::DottedSixtyFourth;
    else if (text == "sixty-fourth") division = StudioDelayTapDivision::SixtyFourth;
    else return false;
    return true;
}

bool parse_studio_delay_mod_mode(
    std::string_view text, StudioDelayModMode& mode) noexcept {
    if (text == "sine") mode = StudioDelayModMode::Sine;
    else if (text == "triangle") mode = StudioDelayModMode::Triangle;
    else if (text == "random") mode = StudioDelayModMode::Random;
    else if (text == "triggered") mode = StudioDelayModMode::Triggered;
    else return false;
    return true;
}

bool parse_studio_delay_pan_mode(
    std::string_view text, StudioDelayPanMode& mode) noexcept {
    if (text == "sine") mode = StudioDelayPanMode::Sine;
    else if (text == "triangle") mode = StudioDelayPanMode::Triangle;
    else if (text == "envelope") mode = StudioDelayPanMode::Envelope;
    else return false;
    return true;
}

bool parse_float(std::string_view text, float& value) {
    if (text.empty()) return false;
    const std::string terminated(text);
    char* end = nullptr;
    errno = 0;
    const float parsed = std::strtof(terminated.c_str(), &end);
    if (errno == ERANGE || end == terminated.c_str() || *end != '\0' ||
        static_cast<std::size_t>(end - terminated.c_str()) != terminated.size() ||
        !std::isfinite(parsed)) {
        return false;
    }
    value = parsed;
    return true;
}

bool parse_band_index(std::string_view text, std::size_t& index) noexcept {
    if (text.size() != 1U || text[0] < '1' || text[0] > '5') return false;
    index = static_cast<std::size_t>(text[0] - '1');
    return true;
}

bool parse_guitar_eq_band_index(std::string_view text,
                                std::size_t& index) noexcept {
    if (text.empty()) return false;
    unsigned parsed = 0U;
    const auto result = std::from_chars(text.data(), text.data() + text.size(),
                                        parsed);
    if (result.ec != std::errc{} ||
        result.ptr != text.data() + text.size() || parsed < 1U || parsed > 10U) {
        return false;
    }
    index = static_cast<std::size_t>(parsed - 1U);
    return true;
}

bool parse_unsigned(std::string_view text, unsigned& value) noexcept {
    if (text.empty()) return false;
    unsigned parsed = 0U;
    const auto result = std::from_chars(text.data(), text.data() + text.size(),
                                        parsed);
    if (result.ec != std::errc{} || result.ptr != text.data() + text.size()) {
        return false;
    }
    value = parsed;
    return true;
}

bool parse_signed(std::string_view text, int& value) noexcept {
    if (text.empty()) return false;
    int parsed = 0;
    const auto result = std::from_chars(text.data(), text.data() + text.size(),
                                        parsed);
    if (result.ec != std::errc{} || result.ptr != text.data() + text.size()) {
        return false;
    }
    value = parsed;
    return true;
}

bool parse_feedbacker_type(std::string_view text,
                           effects::FeedbackerType& type) noexcept {
    using Type = effects::FeedbackerType;
    if (text == "octave-down") type = Type::OctaveDown;
    else if (text == "unison") type = Type::Unison;
    else if (text == "octave-up") type = Type::OctaveUp;
    else if (text == "octave-fifth") type = Type::OctaveAndFifth;
    else if (text == "two-octaves") type = Type::TwoOctaves;
    else if (text == "two-octaves-third") type = Type::TwoOctavesAndThird;
    else if (text == "two-octaves-fifth") type = Type::TwoOctavesAndFifth;
    else if (text == "two-octaves-seventh") type = Type::TwoOctavesAndSeventh;
    else if (text == "mid-to-low") type = Type::MidToLow;
    else if (text == "high-to-low") type = Type::HighToLow;
    else if (text == "random-onset") type = Type::RandomOnset;
    else return false;
    return true;
}

bool parse_feedbacker_dry_kill(std::string_view text,
                               effects::FeedbackerDryKill& mode) noexcept {
    if (text == "off") mode = effects::FeedbackerDryKill::Off;
    else if (text == "on") mode = effects::FeedbackerDryKill::On;
    else if (text == "always") mode = effects::FeedbackerDryKill::Always;
    else return false;
    return true;
}

bool parse_barber_pole_sweep_direction(
    std::string_view text, BarberPoleSweepDirection& direction) noexcept {
    if (text == "up") direction = BarberPoleSweepDirection::Up;
    else if (text == "down") direction = BarberPoleSweepDirection::Down;
    else return false;
    return true;
}

bool parse_tesselator_direction(std::string_view text,
                                TesselatorDirection& direction) noexcept {
    if (text == "forward") direction = TesselatorDirection::forward;
    else if (text == "reverse") direction = TesselatorDirection::reverse;
    else if (text == "forward-reverse") {
        direction = TesselatorDirection::forward_reverse;
    } else {
        return false;
    }
    return true;
}

bool parse_tesselator_ramp(std::string_view text,
                           TesselatorRamp& ramp) noexcept {
    if (text == "speed") ramp = TesselatorRamp::speed;
    else if (text == "pitch") ramp = TesselatorRamp::pitch;
    else return false;
    return true;
}

bool parse_tesselator_operation(std::string_view text,
                                TesselatorOperation& operation) noexcept {
    if (text == "normal") operation = TesselatorOperation::normal;
    else if (text == "dry-kill") operation = TesselatorOperation::dry_kill;
    else if (text == "mute-all") operation = TesselatorOperation::mute_all;
    else return false;
    return true;
}

bool parse_poly_sustain_operation(
    std::string_view text, effects::PolySustainOperation& operation) noexcept {
    if (text == "normal") operation = effects::PolySustainOperation::Normal;
    else if (text == "dry-kill") operation = effects::PolySustainOperation::DryKill;
    else if (text == "mute-all") operation = effects::PolySustainOperation::MuteAll;
    else return false;
    return true;
}

bool parse_prime_bbd_mode(std::string_view text,
                          PrimeBbdDelayMode& mode) noexcept {
    if (text == "classic") mode = PrimeBbdDelayMode::classic;
    else if (text == "mod") mode = PrimeBbdDelayMode::mod;
    else return false;
    return true;
}

bool parse_guitar_eq_layout(std::string_view text,
                            GuitarGraphicEQLayout& layout) noexcept {
    if (text == "5") layout = GuitarGraphicEQLayout::FiveBand;
    else if (text == "7") layout = GuitarGraphicEQLayout::SevenBand;
    else if (text == "10") layout = GuitarGraphicEQLayout::TenBand;
    else return false;
    return true;
}

bool parse_guitar_eq_q_mode(
    std::string_view text,
    GuitarGraphicEQBandwidthMode& mode) noexcept {
    if (text == "constant") mode = GuitarGraphicEQBandwidthMode::ConstantQ;
    else if (text == "variable") mode = GuitarGraphicEQBandwidthMode::VariableQ;
    else return false;
    return true;
}

bool parse_guitar_eq_outer_band_mode(
    std::string_view text,
    GuitarGraphicEQOuterBandMode& mode) noexcept {
    if (text == "peak" || text == "peaking") {
        mode = GuitarGraphicEQOuterBandMode::Peaking;
    } else if (text == "shelf" || text == "shelving") {
        mode = GuitarGraphicEQOuterBandMode::Shelving;
    } else {
        return false;
    }
    return true;
}

bool parse_shelf_tilt_mode(std::string_view text,
                           ShelfTiltMode& mode) noexcept {
    if (text == "low-shelf") mode = ShelfTiltMode::LowShelf;
    else if (text == "high-shelf") mode = ShelfTiltMode::HighShelf;
    else if (text == "tilt") mode = ShelfTiltMode::Tilt;
    else if (text == "tone-tilt") mode = ShelfTiltMode::ToneTilt;
    else return false;
    return true;
}

bool parse_type(std::string_view text, XR1GlobalEQType& type) noexcept {
    if (text == "peak") type = XR1GlobalEQType::Peak;
    else if (text == "high-pass") type = XR1GlobalEQType::HighPass;
    else if (text == "low-pass") type = XR1GlobalEQType::LowPass;
    else if (text == "high-shelf") type = XR1GlobalEQType::HighShelf;
    else if (text == "low-shelf") type = XR1GlobalEQType::LowShelf;
    else return false;
    return true;
}

bool parse_assignment(std::string_view text,
                      XR1GlobalEQAssign& assignment) noexcept {
    if (text == "stereo") assignment = XR1GlobalEQAssign::Stereo;
    else if (text == "left") assignment = XR1GlobalEQAssign::Left;
    else if (text == "right") assignment = XR1GlobalEQAssign::Right;
    else return false;
    return true;
}

bool parse_fractal_three_voice_synth_setting(
    const std::string_view option,
    const std::string_view value,
    effects::FractalThreeVoiceSynthConfig& config,
    bool& bypassed,
    std::string& error) {
    constexpr std::string_view prefix = "--fractal-three-voice-synth-";
    const std::string_view setting = option.substr(prefix.size());
    if (setting == "tracking-mode") {
        if (value == "guitar") {
            config.tracking_mode = effects::FractalSynthTrackingMode::Guitar;
        } else if (value == "bass") {
            config.tracking_mode = effects::FractalSynthTrackingMode::Bass;
        } else {
            error = "Fractal Synth tracking mode must be guitar or bass";
            return false;
        }
        return true;
    }
    if (setting == "global-mix") {
        if (!parse_boolean(value, config.global_mix_enabled)) {
            error = "Fractal Synth Global Mix must be on or off";
            return false;
        }
        return true;
    }
    if (setting == "bypassed") {
        if (!parse_boolean(value, bypassed)) {
            error = "Fractal Synth bypass must be on or off";
            return false;
        }
        return true;
    }
    if (setting == "bypass-mode") {
        if (value == "thru") {
            config.bypass_mode = effects::FractalSynthBypassMode::Thru;
        } else if (value == "mute") {
            config.bypass_mode = effects::FractalSynthBypassMode::Mute;
        } else {
            error = "Fractal Synth bypass mode must be thru or mute";
            return false;
        }
        return true;
    }

    float number = 0.0F;
    if (setting == "output-level-db" || setting == "mix" ||
        setting == "balance" ||
        setting == "global-mix-offset-percentage-points") {
        if (!parse_float(value, number)) {
            error = "Fractal Synth numeric option requires a finite number";
            return false;
        }
        if (setting == "output-level-db") {
            if (number < -24.0F || number > 12.0F) {
                error = "Fractal Synth output level must be within -24..12 dB";
                return false;
            }
            config.output_level_db = number;
        } else if (setting == "mix") {
            if (number < 0.0F || number > 1.0F) {
                error = "Fractal Synth Mix must be within 0..1";
                return false;
            }
            config.mix = number;
        } else if (setting == "balance") {
            if (number < -100.0F || number > 100.0F) {
                error = "Fractal Synth Balance must be within -100..100";
                return false;
            }
            config.balance = number;
        } else {
            if (number < -50.0F || number > 50.0F) {
                error = "Fractal Synth Global Mix offset must be within -50..50 pp";
                return false;
            }
            config.global_mix_offset_percentage_points = number;
        }
        return true;
    }

    if (!setting.starts_with("voice-") || setting.size() < 9U ||
        setting[6] < '1' || setting[6] > '3' || setting[7] != '-') {
        error = "Fractal Synth voice options must use voice-1 through voice-3";
        return false;
    }
    auto& voice = config.voices[static_cast<std::size_t>(setting[6] - '1')];
    const std::string_view field = setting.substr(8U);
    if (field == "waveform") {
        using Waveform = effects::FractalSynthWaveform;
        if (value == "sine") voice.waveform = Waveform::Sine;
        else if (value == "triangle") voice.waveform = Waveform::Triangle;
        else if (value == "square") voice.waveform = Waveform::Square;
        else if (value == "sawtooth") voice.waveform = Waveform::Sawtooth;
        else if (value == "random") voice.waveform = Waveform::Random;
        else if (value == "white-noise") voice.waveform = Waveform::WhiteNoise;
        else if (value == "pink-noise") voice.waveform = Waveform::PinkNoise;
        else if (value == "off") voice.waveform = Waveform::Off;
        else {
            error = "Fractal Synth waveform must be sine, triangle, square, "
                    "sawtooth, random, white-noise, pink-noise, or off";
            return false;
        }
        return true;
    }
    if (field == "tracking") {
        using Tracking = effects::FractalSynthTracking;
        if (value == "off") voice.tracking = Tracking::Off;
        else if (value == "envelope-only") voice.tracking = Tracking::EnvelopeOnly;
        else if (value == "pitch-envelope") {
            voice.tracking = Tracking::PitchAndEnvelope;
        } else if (value == "quantize") {
            voice.tracking = Tracking::Quantize;
        } else {
            error = "Fractal Synth tracking must be off, envelope-only, "
                    "pitch-envelope, or quantize";
            return false;
        }
        return true;
    }
    if (!parse_float(value, number)) {
        error = "Fractal Synth voice numeric option requires a finite number";
        return false;
    }
    if (field == "frequency-hz") {
        if (number < 20.0F || number > 2000.0F) {
            error = "Fractal Synth voice frequency must be within 20..2000 Hz";
            return false;
        }
        voice.frequency_hz = number;
    } else if (field == "shift-semitones") {
        voice.shift_semitones = static_cast<int>(std::lround(
            std::clamp(number, -24.0F, 24.0F)));
    } else if (field == "tune-cents") {
        if (number < -50.0F || number > 50.0F) {
            error = "Fractal Synth voice Tune must be within -50..50 cents";
            return false;
        }
        voice.tune_cents = number;
    } else if (field == "duty-cycle") {
        if (number < 0.05F || number > 0.95F) {
            error = "Fractal Synth voice Duty Cycle must be within 0.05..0.95";
            return false;
        }
        voice.duty_cycle = number;
    } else if (field == "pan") {
        if (number < -1.0F || number > 1.0F) {
            error = "Fractal Synth voice Pan must be within -1..1";
            return false;
        }
        voice.pan = number;
    } else if (field == "filter-frequency-hz") {
        if (number < 20.0F || number > 20000.0F) {
            error = "Fractal Synth voice Filter Frequency must be within 20..20000 Hz";
            return false;
        }
        voice.filter_frequency_hz = number;
    } else if (field == "filter-q") {
        if (number < 0.25F || number > 12.0F) {
            error = "Fractal Synth voice Filter Q must be within 0.25..12";
            return false;
        }
        voice.filter_q = number;
    } else if (field == "attack-ms") {
        if (number < 0.0F || number > 2000.0F) {
            error = "Fractal Synth voice Attack must be within 0..2000 ms";
            return false;
        }
        voice.attack_ms = number;
    } else if (field == "level") {
        if (number < 0.0F || number > 1.0F) {
            error = "Fractal Synth voice Level must be within 0..1";
            return false;
        }
        voice.level = number;
    } else {
        error = "Unknown Fractal Three-Voice Synth option";
        return false;
    }
    return true;
}

} // namespace

bool parse_wasapi_live_host_options(
    std::span<const std::string_view> arguments,
    WasapiLiveHostOptions& options,
    std::string& error) {
    WasapiLiveHostOptions parsed;
    bool master_bypass_explicit = false;
    bool has_active_band = false;
    bool arpeggiator_option_seen = false;
    bool synth_waveform_option_seen = false;
    bool synth_fm_option_seen = false;
    bool guitar_eq_option_seen = false;
    bool shelf_tilt_option_seen = false;
    bool shelf_tilt_frequency_seen = false;
    bool adt_spread_option_seen = false;
    bool three_band_drive_option_seen = false;
    bool greer_lightspeed_option_seen = false;
    bool adaptive_noise_reducer_option_seen = false;
    bool fractal_chromatic_pitch_option_seen = false;
    bool poly_pitch_shifter_option_seen = false;
    bool flanger_lfo_quantize_option_seen = false;
    bool flanger_lfo_high_cut_option_seen = false;
    bool flanger_lfo_waveform_option_seen = false;
    bool manual_thru_zero_flanger_option_seen = false;
    bool five_band_eq_option_seen = false;
    bool prime_drum_machine_option_seen = false;
    bool plate_reverb_option_seen = false;
    bool four_band_resonator_option_seen = false;
    bool multi_delay_option_seen = false;
    bool plex_delay_option_seen = false;
    bool room_reverb_option_seen = false;
    bool hall_reverb_option_seen = false;
    bool spring_reverb_option_seen = false;
    bool rhythm_tap_option_seen = false;
    bool chorus_option_seen = false;
    bool standard_delay_option_seen = false;
    bool step_tremolo_option_seen = false;
    bool stereo_harmonic_tremolo_option_seen = false;
    bool mice_distortion_option_seen = false;
    bool tone_master_tube_bias_tremolo_option_seen = false;
    bool rotary_speaker_option_seen = false;
    bool stadium_feedbacker_option_seen = false;
    bool barber_pole_phaser_option_seen = false;
    bool xr1_wow_flutter_option_seen = false;
    bool tesselator_delay_option_seen = false;
    bool poly_sustain_option_seen = false;
    bool prime_bbd_delay_option_seen = false;
    bool studio_pan_delay_option_seen = false;
    bool phrase_looper_option_seen = false;
    bool glooper_option_seen = false;
    bool shuffling_looper_option_seen = false;
    bool phrase_looper_load_slot_seen = false;
    bool phrase_looper_save_slot_seen = false;
    bool phrase_looper_layer_slot_seen = false;
    bool phrase_looper_slot_directory_seen = false;
    bool pitch_sequence_option_seen = false;
    bool formant_filter_option_seen = false;
    bool stereo_filter_option_seen = false;
    bool auto_swell_sidechain_option_seen = false;
    bool pedal_compressor_sidechain_option_seen = false;
    bool optical_compressor_sidechain_option_seen = false;
    bool fet_compressor_sidechain_option_seen = false;
    bool multiband_compressor_sidechain_option_seen = false;
    bool multiband_compressor_option_seen = false;
    bool compressor_sidechain_option_seen = false;
    bool gate_expander_sidechain_option_seen = false;
    bool noise_gate_option_seen = false;
    bool fast_hard_gate_option_seen = false;
    bool fast_hard_gate_sidechain_option_seen = false;
    bool fast_hard_gate_floor_option_seen = false;
    bool fractal_diatonic_guide_option_seen = false;
    bool fractal_diatonic_learn_option_seen = false;
    bool fractal_diatonic_quantize_option_seen = false;
    bool diatonic_harmonizer_option_seen = false;
    bool lfo1_rate_option_seen = false;
    bool convolution_ir_option_seen = false;
    bool nam_model_option_seen = false;
    bool nam_input_compensation_option_seen = false;
    bool grunt_boost_option_seen = false;
    bool treble_booster_option_seen = false;
    bool reel_distorted_option_seen = false;
    bool brit_viceroy_option_seen = false;
    bool bass_attack_softener_option_seen = false;
    bool pick_burst_option_seen = false;
    bool fractal_three_voice_synth_option_seen = false;
    std::array<bool, GuitarGraphicEQ::kMaximumBands> guitar_eq_band_seen{};

    for (std::size_t argument = 0U; argument < arguments.size();) {
        const std::string_view option = arguments[argument++];
        if (option == "--effect") {
            if (argument >= arguments.size() ||
                !parse_wasapi_live_effect_id(arguments[argument++],
                                             parsed.selected_effect)) {
                error = "--effect requires a supported effect ID";
                return false;
            }
            continue;
        }
        if (option == "--pre-pedal-pitch-mode") {
            if (argument >= arguments.size()) {
                error = "--pre-pedal-pitch-mode requires off, transpose, or octaver";
                return false;
            }
            const std::string_view mode = arguments[argument++];
            if (mode == "off") {
                parsed.pre_pedal_pitch.mode = tabletfx::PrePedalPitchMode::Off;
            } else if (mode == "transpose") {
                parsed.pre_pedal_pitch.mode =
                    tabletfx::PrePedalPitchMode::Transpose;
            } else if (mode == "octaver") {
                parsed.pre_pedal_pitch.mode =
                    tabletfx::PrePedalPitchMode::Octaver;
            } else {
                error = "--pre-pedal-pitch-mode requires off, transpose, or octaver";
                return false;
            }
            continue;
        }
        if (option == "--pre-pedal-pitch-semitones") {
            int semitones = 0;
            if (argument >= arguments.size() ||
                !parse_signed(arguments[argument++], semitones) ||
                semitones < -24 || semitones > 24) {
                error = "--pre-pedal-pitch-semitones must be within -24..24";
                return false;
            }
            parsed.pre_pedal_pitch.semitones = semitones;
            continue;
        }
        if (option == "--pre-pedal-pitch-dry-percent" ||
            option == "--pre-pedal-pitch-down-percent" ||
            option == "--pre-pedal-pitch-up-percent") {
            float percent = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], percent) ||
                percent < 0.0F || percent > 100.0F) {
                error = std::string(option) + " must be within 0..100 percent";
                return false;
            }
            if (option == "--pre-pedal-pitch-dry-percent") {
                parsed.pre_pedal_pitch.dry_percent = percent;
            } else if (option == "--pre-pedal-pitch-down-percent") {
                parsed.pre_pedal_pitch.down_percent = percent;
            } else {
                parsed.pre_pedal_pitch.up_percent = percent;
            }
            continue;
        }
        if (option == "--diatonic-harmonizer-interval") {
            if (argument >= arguments.size()) {
                error = "--diatonic-harmonizer-interval requires an integer from -7 to 14";
                return false;
            }
            const std::string_view text = arguments[argument++];
            int interval = 0;
            const auto parsed_interval = std::from_chars(
                text.data(), text.data() + text.size(), interval);
            if (text.empty() || parsed_interval.ec != std::errc{} ||
                parsed_interval.ptr != text.data() + text.size() ||
                interval < -7 || interval > 14) {
                error = "--diatonic-harmonizer-interval must be an integer from -7 to 14";
                return false;
            }
            parsed.diatonic_harmonizer.pitch_interval = interval;
            diatonic_harmonizer_option_seen = true;
            continue;
        }
        if (option.starts_with("--fractal-three-voice-synth-")) {
            if (argument >= arguments.size()) {
                error = "Fractal Three-Voice Synth option requires a value";
                return false;
            }
            if (!parse_fractal_three_voice_synth_setting(
                    option, arguments[argument++],
                    parsed.fractal_three_voice_synth,
                    parsed.fractal_three_voice_synth_bypassed, error)) {
                return false;
            }
            fractal_three_voice_synth_option_seen = true;
            continue;
        }
        if (option == "--grunt-boost-db") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < 0.0F || value > 20.0F) {
                error = "--grunt-boost-db must be within 0..20 dB";
                return false;
            }
            parsed.grunt_boost.gain_db = value;
            grunt_boost_option_seen = true;
            continue;
        }
        if (option == "--treble-booster-cutoff-hz" ||
            option == "--treble-booster-boost-db" ||
            option == "--treble-booster-level-db" ||
            option == "--treble-booster-mix" ||
            option == "--treble-booster-smoothing-ms") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--treble-booster-cutoff-hz") {
                if (value < 200.0F || value > 1800.0F) {
                    error = "--treble-booster-cutoff-hz must be within 200..1800 Hz";
                    return false;
                }
                parsed.treble_booster.cutoff_hz = value;
            } else if (option == "--treble-booster-boost-db") {
                if (value < 0.0F || value > 18.0F) {
                    error = "--treble-booster-boost-db must be within 0..18 dB";
                    return false;
                }
                parsed.treble_booster.boost_db = value;
            } else if (option == "--treble-booster-level-db") {
                if (value < -24.0F || value > 12.0F) {
                    error = "--treble-booster-level-db must be within -24..12 dB";
                    return false;
                }
                parsed.treble_booster.level_db = value;
            } else if (option == "--treble-booster-mix") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--treble-booster-mix must be within 0..1";
                    return false;
                }
                parsed.treble_booster.mix = value;
            } else {
                if (value < 0.0F || value > 100.0F) {
                    error = "--treble-booster-smoothing-ms must be within 0..100 ms";
                    return false;
                }
                parsed.treble_booster.smoothing_ms = value;
            }
            treble_booster_option_seen = true;
            continue;
        }
        if (option == "--reel-distorted-saturation" ||
            option == "--reel-distorted-tape-speed" ||
            option == "--reel-distorted-texture" ||
            option == "--reel-distorted-low-cut-hz" ||
            option == "--reel-distorted-high-cut" ||
            option == "--reel-distorted-level-db") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--reel-distorted-saturation") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--reel-distorted-saturation must be within 0..1";
                    return false;
                }
                parsed.reel_distorted.saturation = value;
            } else if (option == "--reel-distorted-tape-speed") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--reel-distorted-tape-speed must be within 0..1";
                    return false;
                }
                parsed.reel_distorted.tape_speed = value;
            } else if (option == "--reel-distorted-texture") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--reel-distorted-texture must be within 0..1";
                    return false;
                }
                parsed.reel_distorted.texture = value;
            } else if (option == "--reel-distorted-low-cut-hz") {
                if (value < 0.0F || value > 300.0F) {
                    error = "--reel-distorted-low-cut-hz must be within 0..300 Hz";
                    return false;
                }
                parsed.reel_distorted.low_cut_hz = value;
            } else if (option == "--reel-distorted-high-cut") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--reel-distorted-high-cut must be within 0..1";
                    return false;
                }
                parsed.reel_distorted.high_cut = value;
            } else {
                if (value < -24.0F || value > 12.0F) {
                    error = "--reel-distorted-level-db must be within -24..12 dB";
                    return false;
                }
                parsed.reel_distorted.level_db = value;
            }
            reel_distorted_option_seen = true;
            continue;
        }
        if (option == "--bass-attack-softener-enabled") {
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++],
                               parsed.bass_attack_softener_enabled)) {
                error = "--bass-attack-softener-enabled requires on or off";
                return false;
            }
            bass_attack_softener_option_seen = true;
            continue;
        }
        if (option == "--pick-burst-enabled") {
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++],
                               parsed.pick_burst_enabled)) {
                error = "--pick-burst-enabled requires on or off";
                return false;
            }
            pick_burst_option_seen = true;
            continue;
        }
        if (option == "--pick-burst-threshold-db" ||
            option == "--pick-burst-decay-ms" ||
            option == "--pick-burst-power" ||
            option == "--pick-burst-tone-hz" ||
            option == "--pick-burst-mix" ||
            option == "--pick-burst-level-db") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--pick-burst-threshold-db") {
                if (value < -48.0F || value > -6.0F) {
                    error = "--pick-burst-threshold-db must be within -48..-6 dBFS";
                    return false;
                }
                parsed.pick_burst.threshold_db = value;
            } else if (option == "--pick-burst-decay-ms") {
                if (value < 80.0F || value > 1200.0F) {
                    error = "--pick-burst-decay-ms must be within 80..1200 ms";
                    return false;
                }
                parsed.pick_burst.decay_ms = value;
            } else if (option == "--pick-burst-power") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--pick-burst-power must be within 0..1";
                    return false;
                }
                parsed.pick_burst.power = value;
            } else if (option == "--pick-burst-tone-hz") {
                if (value < 300.0F || value > 12000.0F) {
                    error = "--pick-burst-tone-hz must be within 300..12000 Hz";
                    return false;
                }
                parsed.pick_burst.tone_hz = value;
            } else if (option == "--pick-burst-mix") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--pick-burst-mix must be within 0..1";
                    return false;
                }
                parsed.pick_burst.mix = value;
            } else {
                if (value < -24.0F || value > 12.0F) {
                    error = "--pick-burst-level-db must be within -24..12 dB";
                    return false;
                }
                parsed.pick_burst.level_db = value;
            }
            pick_burst_option_seen = true;
            continue;
        }
        if (option == "--bass-attack-softener-sensitivity" ||
            option == "--bass-attack-softener-softening" ||
            option == "--bass-attack-softener-tone-hz" ||
            option == "--bass-attack-softener-mix" ||
            option == "--bass-attack-softener-level-db" ||
            option == "--bass-attack-softener-smoothing-ms") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--bass-attack-softener-sensitivity") {
                if (value < 0.25F || value > 4.0F) {
                    error = "--bass-attack-softener-sensitivity must be within 0.25..4";
                    return false;
                }
                parsed.bass_attack_softener.sensitivity = value;
            } else if (option == "--bass-attack-softener-softening") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--bass-attack-softener-softening must be within 0..1";
                    return false;
                }
                parsed.bass_attack_softener.softening = value;
            } else if (option == "--bass-attack-softener-tone-hz") {
                if (value < 800.0F || value > 18000.0F) {
                    error = "--bass-attack-softener-tone-hz must be within 800..18000 Hz";
                    return false;
                }
                parsed.bass_attack_softener.tone_hz = value;
            } else if (option == "--bass-attack-softener-mix") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--bass-attack-softener-mix must be within 0..1";
                    return false;
                }
                parsed.bass_attack_softener.mix = value;
            } else if (option == "--bass-attack-softener-level-db") {
                if (value < -24.0F || value > 12.0F) {
                    error = "--bass-attack-softener-level-db must be within -24..12 dB";
                    return false;
                }
                parsed.bass_attack_softener.level_db = value;
            } else {
                if (value < 0.0F || value > 100.0F) {
                    error = "--bass-attack-softener-smoothing-ms must be within 0..100 ms";
                    return false;
                }
                parsed.bass_attack_softener.smoothing_ms = value;
            }
            bass_attack_softener_option_seen = true;
            continue;
        }
        if (option == "--brit-viceroy-diodes") {
            if (argument >= arguments.size()) {
                error = "--brit-viceroy-diodes requires symmetric or asymmetric";
                return false;
            }
            const std::string_view mode = arguments[argument++];
            if (mode == "symmetric") {
                parsed.brit_viceroy.diodes = BritViceroyDiodeMode::symmetric;
            } else if (mode == "asymmetric") {
                parsed.brit_viceroy.diodes = BritViceroyDiodeMode::asymmetric;
            } else {
                error = "--brit-viceroy-diodes requires symmetric or asymmetric";
                return false;
            }
            brit_viceroy_option_seen = true;
            continue;
        }
        if (option == "--brit-viceroy-gain" ||
            option == "--brit-viceroy-bass-db" ||
            option == "--brit-viceroy-mid-db" ||
            option == "--brit-viceroy-treble-db" ||
            option == "--brit-viceroy-volume" ||
            option == "--brit-viceroy-level-db") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--brit-viceroy-gain") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--brit-viceroy-gain must be within 0..1";
                    return false;
                }
                parsed.brit_viceroy.gain = value;
            } else if (option == "--brit-viceroy-bass-db") {
                if (value < -12.0F || value > 12.0F) {
                    error = "--brit-viceroy-bass-db must be within -12..12 dB";
                    return false;
                }
                parsed.brit_viceroy.bass_db = value;
            } else if (option == "--brit-viceroy-mid-db") {
                if (value < -12.0F || value > 12.0F) {
                    error = "--brit-viceroy-mid-db must be within -12..12 dB";
                    return false;
                }
                parsed.brit_viceroy.mid_db = value;
            } else if (option == "--brit-viceroy-treble-db") {
                if (value < -12.0F || value > 12.0F) {
                    error = "--brit-viceroy-treble-db must be within -12..12 dB";
                    return false;
                }
                parsed.brit_viceroy.treble_db = value;
            } else if (option == "--brit-viceroy-volume") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--brit-viceroy-volume must be within 0..1";
                    return false;
                }
                parsed.brit_viceroy.volume = value;
            } else {
                if (value < -24.0F || value > 12.0F) {
                    error = "--brit-viceroy-level-db must be within -24..12 dB";
                    return false;
                }
                parsed.brit_viceroy.level_db = value;
            }
            brit_viceroy_option_seen = true;
            continue;
        }
        if (option == "--shelf-tilt-mode") {
            if (argument >= arguments.size() ||
                !parse_shelf_tilt_mode(arguments[argument++],
                                       parsed.shelf_tilt_eq.mode)) {
                error = "--shelf-tilt-mode requires low-shelf, high-shelf, tilt, or tone-tilt";
                return false;
            }
            shelf_tilt_option_seen = true;
            continue;
        }
        if (option == "--shelf-tilt-frequency-hz" ||
            option == "--shelf-tilt-gain-db") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--shelf-tilt-frequency-hz") {
                if (value < ShelfTiltEQ::kMinimumFrequencyHz ||
                    value > 20000.0F) {
                    error = "--shelf-tilt-frequency-hz must be within 20..20000 Hz";
                    return false;
                }
                parsed.shelf_tilt_eq.frequency_hz = value;
                shelf_tilt_frequency_seen = true;
            } else {
                parsed.shelf_tilt_eq.gain_db = value;
            }
            shelf_tilt_option_seen = true;
            continue;
        }
        if (option == "--rotary-tone-db") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < RotarySpeaker::kMinimumToneDb ||
                value > RotarySpeaker::kMaximumToneDb) {
                error = "--rotary-tone-db must be within -12..12 dB";
                return false;
            }
            parsed.rotary_speaker.tone_db = value;
            rotary_speaker_option_seen = true;
            continue;
        }
        if (option == "--adt-spread-offset-ms" ||
            option == "--adt-spread-wobble-percent" ||
            option == "--adt-spread-crossover-hz") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--adt-spread-offset-ms") {
                if (value < WasapiADTSpreadConfig::kMinimumOffsetMs ||
                    value > WasapiADTSpreadConfig::kMaximumOffsetMs) {
                    error = "--adt-spread-offset-ms must be within -24..24 ms";
                    return false;
                }
                parsed.adt_spread.offset_ms = value;
            } else if (option == "--adt-spread-wobble-percent") {
                if (value < 0.0F ||
                    value > WasapiADTSpreadConfig::kMaximumWobblePercent) {
                    error = "--adt-spread-wobble-percent must be within 0..100";
                    return false;
                }
                parsed.adt_spread.wobble_percent = value;
            } else {
                if (value < WasapiADTSpreadConfig::kMinimumCrossoverHz ||
                    value > WasapiADTSpreadConfig::kMaximumCrossoverHz) {
                    error = "--adt-spread-crossover-hz must be within 32.5..520 Hz";
                    return false;
                }
                parsed.adt_spread.crossover_hz = value;
            }
            adt_spread_option_seen = true;
            continue;
        }
        if (option == "--adt-spread-mix-percent") {
            unsigned value = 0U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], value) ||
                value > 100U) {
                error = "--adt-spread-mix-percent must be within 0..100";
                return false;
            }
            parsed.adt_spread.mix = static_cast<float>(value) * 0.01F;
            adt_spread_option_seen = true;
            continue;
        }
        if (option == "--adt-spread-wobble" ||
            option == "--adt-spread-crossover" ||
            option == "--adt-spread-diffuse") {
            if (argument >= arguments.size()) {
                error = std::string(option) + " requires on or off";
                return false;
            }
            bool enabled = false;
            if (!parse_boolean(arguments[argument++], enabled)) {
                error = std::string(option) + " requires on or off";
                return false;
            }
            if (option == "--adt-spread-wobble") {
                parsed.adt_spread.wobble_enabled = enabled;
            } else if (option == "--adt-spread-crossover") {
                parsed.adt_spread.crossover_enabled = enabled;
            } else {
                parsed.adt_spread.diffuse_enabled = enabled;
            }
            adt_spread_option_seen = true;
            continue;
        }
        if (option == "--three-band-drive-mid-character" ||
            option == "--three-band-drive-high-character") {
            if (argument >= arguments.size()) {
                error = std::string(option) + " requires soft, tube, grind, fuzz, or fizz where supported";
                return false;
            }
            const bool high_band = option == "--three-band-drive-high-character";
            ThreeBandDriveCharacter character = ThreeBandDriveCharacter::Soft;
            if (!parse_three_band_drive_character(arguments[argument++],
                                                  high_band, character)) {
                error = std::string(option) +
                        (high_band ? " requires soft, tube, or fizz"
                                   : " requires soft, tube, grind, or fuzz");
                return false;
            }
            if (high_band) {
                parsed.three_band_drive.high_character = character;
            } else {
                parsed.three_band_drive.mid_character = character;
            }
            three_band_drive_option_seen = true;
            continue;
        }
        if (option == "--three-band-drive-oversampling") {
            if (argument >= arguments.size()) {
                error = "--three-band-drive-oversampling requires 1x or 4x";
                return false;
            }
            const std::string_view mode = arguments[argument++];
            if (mode == "1x") {
                parsed.three_band_drive.oversampling_4x = false;
            } else if (mode == "4x") {
                parsed.three_band_drive.oversampling_4x = true;
            } else {
                error = "--three-band-drive-oversampling requires 1x or 4x";
                return false;
            }
            three_band_drive_option_seen = true;
            continue;
        }
        if (option == "--three-band-drive-post-eq-db") {
            constexpr std::size_t kPostEqBands = 7U;
            if (arguments.size() - argument < kPostEqBands) {
                error = "--three-band-drive-post-eq-db requires seven gains from -12..12 dB";
                return false;
            }
            for (float& gain_db : parsed.three_band_drive.post_eq_gain_db) {
                if (!parse_float(arguments[argument++], gain_db) ||
                    gain_db < -12.0F || gain_db > 12.0F) {
                    error = "--three-band-drive-post-eq-db gains must each be within -12..12 dB";
                    return false;
                }
            }
            three_band_drive_option_seen = true;
            continue;
        }
        if (option == "--three-band-drive-low-mid-crossover-hz" ||
            option == "--three-band-drive-mid-high-crossover-hz" ||
            option == "--three-band-drive-mid-drive" ||
            option == "--three-band-drive-high-drive" ||
            option == "--three-band-drive-low-level-db" ||
            option == "--three-band-drive-mid-level-db" ||
            option == "--three-band-drive-high-level-db") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--three-band-drive-low-mid-crossover-hz") {
                if (value < 40.0F || value > 1000.0F) {
                    error = "--three-band-drive-low-mid-crossover-hz must be within 40..1000 Hz";
                    return false;
                }
                parsed.three_band_drive.low_mid_crossover_hz = value;
            } else if (option == "--three-band-drive-mid-high-crossover-hz") {
                if (value < 140.0F || value > 76800.0F) {
                    error = "--three-band-drive-mid-high-crossover-hz must be within 140..76800 Hz";
                    return false;
                }
                parsed.three_band_drive.mid_high_crossover_hz = value;
            } else if (option == "--three-band-drive-mid-drive") {
                if (value < 0.0F || value > 4.0F) {
                    error = "--three-band-drive-mid-drive must be within 0..4";
                    return false;
                }
                parsed.three_band_drive.mid_drive = value;
            } else if (option == "--three-band-drive-high-drive") {
                if (value < 0.0F || value > 4.0F) {
                    error = "--three-band-drive-high-drive must be within 0..4";
                    return false;
                }
                parsed.three_band_drive.high_drive = value;
            } else if (option == "--three-band-drive-low-level-db") {
                if (value < -24.0F || value > 12.0F) {
                    error = "--three-band-drive-low-level-db must be within -24..12 dB";
                    return false;
                }
                parsed.three_band_drive.low_level_db = value;
            } else if (option == "--three-band-drive-mid-level-db") {
                if (value < -24.0F || value > 12.0F) {
                    error = "--three-band-drive-mid-level-db must be within -24..12 dB";
                    return false;
                }
                parsed.three_band_drive.mid_level_db = value;
            } else {
                if (value < -24.0F || value > 12.0F) {
                    error = "--three-band-drive-high-level-db must be within -24..12 dB";
                    return false;
                }
                parsed.three_band_drive.high_level_db = value;
            }
            three_band_drive_option_seen = true;
            continue;
        }
        if (option == "--three-band-drive-low-mute" ||
            option == "--three-band-drive-mid-mute" ||
            option == "--three-band-drive-high-mute" ||
            option == "--three-band-drive-low-solo" ||
            option == "--three-band-drive-mid-solo" ||
            option == "--three-band-drive-high-solo") {
            if (argument >= arguments.size()) {
                error = std::string(option) + " requires on or off";
                return false;
            }
            bool enabled = false;
            if (!parse_boolean(arguments[argument++], enabled)) {
                error = std::string(option) + " requires on or off";
                return false;
            }
            if (option == "--three-band-drive-low-mute") {
                parsed.three_band_drive.low_mute = enabled;
            } else if (option == "--three-band-drive-mid-mute") {
                parsed.three_band_drive.mid_mute = enabled;
            } else if (option == "--three-band-drive-high-mute") {
                parsed.three_band_drive.high_mute = enabled;
            } else if (option == "--three-band-drive-low-solo") {
                parsed.three_band_drive.low_solo = enabled;
            } else if (option == "--three-band-drive-mid-solo") {
                parsed.three_band_drive.mid_solo = enabled;
            } else {
                parsed.three_band_drive.high_solo = enabled;
            }
            three_band_drive_option_seen = true;
            continue;
        }
        if (option == "--convolution-ir") {
            if (argument >= arguments.size() ||
                arguments[argument].empty() || convolution_ir_option_seen) {
                error = "--convolution-ir requires one non-empty path";
                return false;
            }
            parsed.convolution_ir_path = arguments[argument++];
            convolution_ir_option_seen = true;
            continue;
        }
        if (option == "--nam-model") {
            if (argument >= arguments.size() ||
                arguments[argument].empty() || nam_model_option_seen) {
                error = "--nam-model requires one non-empty model path";
                return false;
            }
            parsed.nam_model_path = arguments[argument++];
            nam_model_option_seen = true;
            continue;
        }
        if (option == "--nam-input-compensation-db") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                nam_input_compensation_option_seen ||
                !parse_float(arguments[argument++], value) ||
                value < -24.0F || value > 24.0F) {
                error = "--nam-input-compensation-db may be specified once within -24..24 dB";
                return false;
            }
            parsed.nam_input_compensation_db = value;
            nam_input_compensation_option_seen = true;
            continue;
        }
        if (option == "--lfo1-rate-hz") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < Lfo1Controller::kMinimumRateHz ||
                value > Lfo1Controller::kMaximumRateHz) {
                error = "--lfo1-rate-hz must be within 0.05..8 Hz";
                return false;
            }
            parsed.lfo1_rate_hz = value;
            lfo1_rate_option_seen = true;
            continue;
        }
        if (option == "--block-mix-percent") {
            unsigned value = 0U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], value) ||
                value > 100U) {
                error = "--block-mix-percent must be within 0..100";
                return false;
            }
            parsed.block_mix_percent = value;
            continue;
        }
        if (option == "--phrase-looper-tempo-sync") {
            parsed.phrase_looper.speed_change_tempo_sync = true;
            phrase_looper_option_seen = true;
            continue;
        }
        if (option == "--phrase-looper-quantize-changes") {
            parsed.phrase_looper.quantize_speed_changes = true;
            phrase_looper_option_seen = true;
            continue;
        }
        if (option == "--phrase-looper-half-speed") {
            parsed.phrase_looper.half_speed = true;
            phrase_looper_option_seen = true;
            continue;
        }
        if (option == "--phrase-looper-double-speed") {
            parsed.phrase_looper.double_speed = true;
            phrase_looper_option_seen = true;
            continue;
        }
        if (option == "--phrase-looper-tempo-bpm") {
            if (argument >= arguments.size()) {
                error = "--phrase-looper-tempo-bpm requires a value in 40..300 BPM";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < 40.0F || value > 300.0F) {
                error = "--phrase-looper-tempo-bpm must be in 40..300 BPM";
                return false;
            }
            parsed.phrase_looper.tempo_bpm = value;
            phrase_looper_option_seen = true;
            continue;
        }
        if (option == "--phrase-looper-doubler-level-db") {
            if (argument >= arguments.size()) {
                error = "--phrase-looper-doubler-level-db requires a value in -50..0 dB";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < tabletfx::Looper::kMinimumDoublerLevelDb ||
                value > tabletfx::Looper::kMaximumDoublerLevelDb) {
                error = "--phrase-looper-doubler-level-db must be in -50..0 dB";
                return false;
            }
            parsed.phrase_looper.doubler_level_db = value;
            phrase_looper_option_seen = true;
            continue;
        }
        if (option == "--glooper-pitch-shift-semitones") {
            if (argument >= arguments.size()) {
                error = "--glooper-pitch-shift-semitones requires a value in -12..12";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < tabletfx::effects::Glooper::kMinimumPitchShiftSemitones ||
                value > tabletfx::effects::Glooper::kMaximumPitchShiftSemitones) {
                error = "--glooper-pitch-shift-semitones must be in -12..12";
                return false;
            }
            parsed.glooper.pitch_shift_semitones = value;
            glooper_option_seen = true;
            continue;
        }
        if (option == "--shuffling-looper-slices" ||
            option == "--shuffling-looper-sequence-length") {
            unsigned value = 0U;
            const unsigned minimum =
                option == "--shuffling-looper-slices" ? 2U : 1U;
            const unsigned maximum =
                option == "--shuffling-looper-slices" ? 16U : 32U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], value) ||
                value < minimum || value > maximum) {
                error = std::string(option) + " must be in " +
                    std::to_string(minimum) + ".." +
                    std::to_string(maximum);
                return false;
            }
            if (option == "--shuffling-looper-slices") {
                parsed.shuffling_looper.slices =
                    static_cast<std::uint8_t>(value);
            } else {
                parsed.shuffling_looper.sequence_length =
                    static_cast<std::uint8_t>(value);
            }
            shuffling_looper_option_seen = true;
            continue;
        }
        if (option == "--shuffling-looper-interval1-semitones" ||
            option == "--shuffling-looper-interval2-semitones") {
            int value = 0;
            if (argument >= arguments.size() ||
                !parse_signed(arguments[argument++], value) ||
                value < -12 || value > 12) {
                error = std::string(option) + " must be in -12..12 semitones";
                return false;
            }
            if (option == "--shuffling-looper-interval1-semitones") {
                parsed.shuffling_looper.interval1_semitones =
                    static_cast<std::int8_t>(value);
            } else {
                parsed.shuffling_looper.interval2_semitones =
                    static_cast<std::int8_t>(value);
            }
            shuffling_looper_option_seen = true;
            continue;
        }
        if (option == "--shuffling-looper-quantize") {
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++],
                               parsed.shuffling_looper.quantize_recording)) {
                error = "--shuffling-looper-quantize requires on or off";
                return false;
            }
            shuffling_looper_option_seen = true;
            continue;
        }
        if (option == "--shuffling-looper-shuffle" ||
            option == "--shuffling-looper-pitch-probability" ||
            option == "--shuffling-looper-reverse-probability" ||
            option == "--shuffling-looper-repeat-probability" ||
            option == "--shuffling-looper-smoothing" ||
            option == "--shuffling-looper-sequence-drift" ||
            option == "--shuffling-looper-playback" ||
            option == "--shuffling-looper-low-cut-hz" ||
            option == "--shuffling-looper-high-cut-hz" ||
            option == "--shuffling-looper-tempo-bpm") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a numeric value";
                return false;
            }
            if (option == "--shuffling-looper-tempo-bpm") {
                if (value < effects::ShufflingLooper::kMinimumTempoBpm ||
                    value > effects::ShufflingLooper::kMaximumTempoBpm) {
                    error = "--shuffling-looper-tempo-bpm must be in 40..300 BPM";
                    return false;
                }
                parsed.shuffling_looper.tempo_bpm = value;
            } else if (option == "--shuffling-looper-low-cut-hz" ||
                       option == "--shuffling-looper-high-cut-hz") {
                if (value != 0.0F &&
                    (value < effects::ShufflingLooper::kMinimumCutHz ||
                     value > effects::ShufflingLooper::kMaximumCutHz)) {
                    error = std::string(option) +
                        " must be Off (0) or in 20..20000 Hz";
                    return false;
                }
                if (option == "--shuffling-looper-low-cut-hz") {
                    parsed.shuffling_looper.low_cut_hz = value;
                } else {
                    parsed.shuffling_looper.high_cut_hz = value;
                }
            } else {
                if (value < 0.0F || value > 1.0F) {
                    error = std::string(option) + " must be in 0..1";
                    return false;
                }
                if (option == "--shuffling-looper-shuffle") {
                    parsed.shuffling_looper.shuffle = value;
                } else if (option == "--shuffling-looper-pitch-probability") {
                    parsed.shuffling_looper.pitch_probability = value;
                } else if (option == "--shuffling-looper-reverse-probability") {
                    parsed.shuffling_looper.reverse_probability = value;
                } else if (option == "--shuffling-looper-repeat-probability") {
                    parsed.shuffling_looper.repeat_probability = value;
                } else if (option == "--shuffling-looper-smoothing") {
                    parsed.shuffling_looper.smoothing = value;
                } else if (option == "--shuffling-looper-sequence-drift") {
                    parsed.shuffling_looper.sequence_drift = value;
                } else {
                    parsed.shuffling_looper.playback = value;
                }
            }
            shuffling_looper_option_seen = true;
            continue;
        }
        if (option == "--phrase-looper-high-pass-hz" ||
            option == "--phrase-looper-low-pass-hz") {
            if (argument >= arguments.size()) {
                error = std::string(option) + " requires a value in 0..20000 Hz";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < 0.0F || value > 20000.0F) {
                error = std::string(option) + " must be in 0..20000 Hz";
                return false;
            }
            if (option == "--phrase-looper-high-pass-hz") {
                parsed.phrase_looper.high_pass_hz = value;
            } else {
                parsed.phrase_looper.low_pass_hz = value;
            }
            phrase_looper_option_seen = true;
            continue;
        }
        if (option == "--phrase-looper-load-slot" ||
            option == "--phrase-looper-save-slot" ||
            option == "--phrase-looper-layer-slot") {
            if (argument >= arguments.size()) {
                error = std::string(option) + " requires a slot number from 1 to 8";
                return false;
            }
            unsigned slot = 0U;
            if (!parse_unsigned(arguments[argument++], slot) ||
                slot < 1U || slot > 8U) {
                error = std::string(option) + " must be between 1 and 8";
                return false;
            }
            if (option == "--phrase-looper-load-slot") {
                if (phrase_looper_load_slot_seen) {
                    error = "--phrase-looper-load-slot may be specified once";
                    return false;
                }
                parsed.phrase_looper_load_slot = slot;
                phrase_looper_load_slot_seen = true;
            } else if (option == "--phrase-looper-save-slot") {
                if (phrase_looper_save_slot_seen) {
                    error = "--phrase-looper-save-slot may be specified once";
                    return false;
                }
                parsed.phrase_looper_save_slot = slot;
                phrase_looper_save_slot_seen = true;
            } else {
                if (parsed.phrase_looper_layer_slot_count >=
                    parsed.phrase_looper_layer_slots.size()) {
                    error = "--phrase-looper-layer-slot may be repeated at most four times";
                    return false;
                }
                for (std::size_t index = 0U;
                     index < parsed.phrase_looper_layer_slot_count; ++index) {
                    if (parsed.phrase_looper_layer_slots[index] == slot) {
                        error = "--phrase-looper-layer-slot values must be distinct";
                        return false;
                    }
                }
                parsed.phrase_looper_layer_slots[
                    parsed.phrase_looper_layer_slot_count++] = slot;
                phrase_looper_layer_slot_seen = true;
            }
            continue;
        }
        if (option == "--phrase-looper-slot-directory") {
            if (argument >= arguments.size() ||
                arguments[argument].empty() ||
                phrase_looper_slot_directory_seen) {
                error = "--phrase-looper-slot-directory requires one non-empty path";
                return false;
            }
            parsed.phrase_looper_slot_directory = arguments[argument++];
            phrase_looper_slot_directory_seen = true;
            continue;
        }
        if (option == "--compressor-sidechain-source") {
            if (argument >= arguments.size()) {
                error = "--compressor-sidechain-source requires block-input or external-right";
                return false;
            }
            const std::string_view source = arguments[argument++];
            if (source == "block-input") {
                parsed.compressor_external_sidechain = false;
            } else if (source == "external-right") {
                parsed.compressor_external_sidechain = true;
            } else {
                error = "--compressor-sidechain-source must be block-input or external-right";
                return false;
            }
            compressor_sidechain_option_seen = true;
            continue;
        }
        if (option == "--pedal-compressor-sidechain-source") {
            if (argument >= arguments.size()) {
                error = "--pedal-compressor-sidechain-source requires block-input or external-right";
                return false;
            }
            const std::string_view source = arguments[argument++];
            if (source == "block-input") {
                parsed.pedal_compressor_external_sidechain = false;
            } else if (source == "external-right") {
                parsed.pedal_compressor_external_sidechain = true;
            } else {
                error = "--pedal-compressor-sidechain-source must be block-input or external-right";
                return false;
            }
            pedal_compressor_sidechain_option_seen = true;
            continue;
        }
        if (option == "--optical-compressor-sidechain-source") {
            if (argument >= arguments.size()) {
                error = "--optical-compressor-sidechain-source requires block-input or external-right";
                return false;
            }
            const std::string_view source = arguments[argument++];
            if (source == "block-input") {
                parsed.optical_compressor_external_sidechain = false;
            } else if (source == "external-right") {
                parsed.optical_compressor_external_sidechain = true;
            } else {
                error = "--optical-compressor-sidechain-source must be block-input or external-right";
                return false;
            }
            optical_compressor_sidechain_option_seen = true;
            continue;
        }
        if (option == "--fet-compressor-sidechain-source") {
            if (argument >= arguments.size()) {
                error = "--fet-compressor-sidechain-source requires block-input or external-right";
                return false;
            }
            const std::string_view source = arguments[argument++];
            if (source == "block-input") {
                parsed.fet_compressor_external_sidechain = false;
            } else if (source == "external-right") {
                parsed.fet_compressor_external_sidechain = true;
            } else {
                error = "--fet-compressor-sidechain-source must be block-input or external-right";
                return false;
            }
            fet_compressor_sidechain_option_seen = true;
            continue;
        }
        if (option == "--multiband-compressor-sidechain-source") {
            if (argument >= arguments.size()) {
                error = "--multiband-compressor-sidechain-source requires block-input or external-right";
                return false;
            }
            const std::string_view source = arguments[argument++];
            if (source == "block-input") {
                parsed.multiband_compressor_external_sidechain = false;
            } else if (source == "external-right") {
                parsed.multiband_compressor_external_sidechain = true;
            } else {
                error = "--multiband-compressor-sidechain-source must be block-input or external-right";
                return false;
            }
            multiband_compressor_sidechain_option_seen = true;
            continue;
        }
        if (option == "--multiband-low-band-audio-high-pass") {
            parsed.multiband_compressor.low_band_audio_high_pass = true;
            multiband_compressor_option_seen = true;
            continue;
        }
        if (option == "--multiband-peak-maximize") {
            parsed.multiband_compressor.peak_maximize = true;
            multiband_compressor_option_seen = true;
            continue;
        }
        if (option == "--multiband-low-harmonic-mode" ||
            option == "--multiband-mid-harmonic-mode" ||
            option == "--multiband-high-harmonic-mode") {
            if (argument >= arguments.size()) {
                error = std::string(option) +
                        " requires clean, dist2, or dist3";
                return false;
            }
            const std::string_view mode = arguments[argument++];
            MultibandHarmonicMode parsed_mode = MultibandHarmonicMode::Clean;
            if (mode == "clean") {
                parsed_mode = MultibandHarmonicMode::Clean;
            } else if (mode == "dist2") {
                parsed_mode = MultibandHarmonicMode::Dist2;
            } else if (mode == "dist3") {
                parsed_mode = MultibandHarmonicMode::Dist3;
            } else {
                error = std::string(option) +
                        " must be clean, dist2, or dist3";
                return false;
            }
            const std::size_t band =
                option.starts_with("--multiband-low-") ? 0U :
                option.starts_with("--multiband-mid-") ? 1U : 2U;
            parsed.multiband_compressor.bands[band].harmonic_mode =
                parsed_mode;
            multiband_compressor_option_seen = true;
            continue;
        }
        if (option == "--multiband-cross-band-link-percent") {
            if (argument >= arguments.size()) {
                error = "--multiband-cross-band-link-percent requires a numeric value";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < 0.0F || value > 100.0F) {
                error = "--multiband-cross-band-link-percent must be within 0..100";
                return false;
            }
            parsed.multiband_compressor.cross_band_link = value / 100.0F;
            multiband_compressor_option_seen = true;
            continue;
        }
        if (option == "--multiband-low-threshold-db" ||
            option == "--multiband-mid-threshold-db" ||
            option == "--multiband-high-threshold-db" ||
            option == "--multiband-low-ratio" ||
            option == "--multiband-mid-ratio" ||
            option == "--multiband-high-ratio") {
            if (argument >= arguments.size()) {
                error = std::string(option) + " requires a numeric value";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            const std::size_t band =
                option.starts_with("--multiband-low-") ? 0U :
                option.starts_with("--multiband-mid-") ? 1U : 2U;
            if (option.ends_with("-threshold-db")) {
                if (value < -60.0F || value > 0.0F) {
                    error = std::string(option) + " must be within -60..0 dB";
                    return false;
                }
                parsed.multiband_compressor.bands[band].threshold_db = value;
            } else {
                if (value < 1.0F || value > 20.0F) {
                    error = std::string(option) + " must be within 1..20";
                    return false;
                }
                parsed.multiband_compressor.bands[band].ratio = value;
            }
            multiband_compressor_option_seen = true;
            continue;
        }
        if (option == "--gate-expander-sidechain-source") {
            if (argument >= arguments.size()) {
                error = "--gate-expander-sidechain-source requires block-input or external-right";
                return false;
            }
            const std::string_view source = arguments[argument++];
            if (source == "block-input") {
                parsed.gate_expander_external_sidechain = false;
            } else if (source == "external-right") {
                parsed.gate_expander_external_sidechain = true;
            } else {
                error = "--gate-expander-sidechain-source must be block-input or external-right";
                return false;
            }
            gate_expander_sidechain_option_seen = true;
            continue;
        }
        if (option == "--auto-swell-sidechain-source") {
            if (argument >= arguments.size()) {
                error = "--auto-swell-sidechain-source requires block-input or external-right";
                return false;
            }
            const std::string_view source = arguments[argument++];
            if (source == "block-input") {
                parsed.auto_swell_external_sidechain = false;
            } else if (source == "external-right") {
                parsed.auto_swell_external_sidechain = true;
            } else {
                error = "--auto-swell-sidechain-source must be block-input or external-right";
                return false;
            }
            auto_swell_sidechain_option_seen = true;
            continue;
        }
        if (option == "--fast-hard-gate-sidechain-source") {
            if (argument >= arguments.size()) {
                error = "--fast-hard-gate-sidechain-source requires block-input or external-right";
                return false;
            }
            const std::string_view source = arguments[argument++];
            if (source == "block-input") {
                parsed.fast_hard_gate_external_sidechain = false;
            } else if (source == "external-right") {
                parsed.fast_hard_gate_external_sidechain = true;
            } else {
                error = "--fast-hard-gate-sidechain-source must be block-input or external-right";
                return false;
            }
            fast_hard_gate_sidechain_option_seen = true;
            continue;
        }
        if (option == "--noise-gate-sidechain-source") {
            if (argument >= arguments.size()) {
                error = "--noise-gate-sidechain-source requires block-input or external-right";
                return false;
            }
            const std::string_view source = arguments[argument++];
            if (source == "block-input") {
                parsed.noise_gate_external_sidechain = false;
            } else if (source == "external-right") {
                parsed.noise_gate_external_sidechain = true;
            } else {
                error = "--noise-gate-sidechain-source must be block-input or external-right";
                return false;
            }
            noise_gate_option_seen = true;
            continue;
        }
        if (option == "--noise-gate-threshold-db" ||
            option == "--noise-gate-attenuation-db" ||
            option == "--noise-gate-hysteresis-db" ||
            option == "--noise-gate-attack-ms" ||
            option == "--noise-gate-hold-ms" ||
            option == "--noise-gate-release-ms") {
            if (argument >= arguments.size()) {
                error = std::string(option) + " requires a numeric value";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--noise-gate-threshold-db") {
                if (value < -120.0F || value > 0.0F) {
                    error = "--noise-gate-threshold-db must be in -120..0 dB";
                    return false;
                }
                parsed.noise_gate.threshold_db = value;
            } else if (option == "--noise-gate-attenuation-db") {
                if (value < -96.0F || value > 0.0F) {
                    error = "--noise-gate-attenuation-db must be in -96..0 dB";
                    return false;
                }
                parsed.noise_gate.attenuation_db = value;
            } else if (option == "--noise-gate-hysteresis-db") {
                if (value < 0.0F || value > 24.0F) {
                    error = "--noise-gate-hysteresis-db must be in 0..24 dB";
                    return false;
                }
                parsed.noise_gate.hysteresis_db = value;
            } else if (option == "--noise-gate-attack-ms") {
                if (value < 0.0F || value > 2000.0F) {
                    error = "--noise-gate-attack-ms must be in 0..2000 ms";
                    return false;
                }
                parsed.noise_gate.attack_ms = value;
            } else if (option == "--noise-gate-hold-ms") {
                if (value < 0.0F || value > 5000.0F) {
                    error = "--noise-gate-hold-ms must be in 0..5000 ms";
                    return false;
                }
                parsed.noise_gate.hold_ms = value;
            } else {
                if (value < 0.0F || value > 5000.0F) {
                    error = "--noise-gate-release-ms must be in 0..5000 ms";
                    return false;
                }
                parsed.noise_gate.release_ms = value;
            }
            noise_gate_option_seen = true;
            continue;
        }
        if (option == "--fast-hard-gate-threshold-db" ||
            option == "--fast-hard-gate-floor-db" ||
            option == "--fast-hard-gate-hysteresis-db" ||
            option == "--fast-hard-gate-attack-ms" ||
            option == "--fast-hard-gate-hold-ms" ||
            option == "--fast-hard-gate-release-ms") {
            if (argument >= arguments.size()) {
                error = std::string(option) + " requires a numeric value";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--fast-hard-gate-threshold-db") {
                if (value < -120.0F || value > 0.0F) {
                    error = "--fast-hard-gate-threshold-db must be in -120..0 dB";
                    return false;
                }
                parsed.fast_hard_gate.threshold_db = value;
            } else if (option == "--fast-hard-gate-floor-db") {
                if (value < -120.0F || value > 0.0F) {
                    error = "--fast-hard-gate-floor-db must be in -120..0 dB";
                    return false;
                }
                parsed.fast_hard_gate.floor_db = value;
                fast_hard_gate_floor_option_seen = true;
            } else if (option == "--fast-hard-gate-hysteresis-db") {
                if (value < 0.0F || value > 24.0F) {
                    error = "--fast-hard-gate-hysteresis-db must be in 0..24 dB";
                    return false;
                }
                parsed.fast_hard_gate.hysteresis_db = value;
            } else if (option == "--fast-hard-gate-attack-ms") {
                if (value < 0.05F || value > 100.0F) {
                    error = "--fast-hard-gate-attack-ms must be in 0.05..100 ms";
                    return false;
                }
                parsed.fast_hard_gate.attack_ms = value;
            } else if (option == "--fast-hard-gate-hold-ms") {
                if (value < 0.0F || value > 5000.0F) {
                    error = "--fast-hard-gate-hold-ms must be in 0..5000 ms";
                    return false;
                }
                parsed.fast_hard_gate.hold_ms = value;
            } else {
                if (value < 0.5F || value > 1000.0F) {
                    error = "--fast-hard-gate-release-ms must be in 0.5..1000 ms";
                    return false;
                }
                parsed.fast_hard_gate.release_ms = value;
            }
            fast_hard_gate_option_seen = true;
            continue;
        }
        if (option == "--fractal-diatonic-guide-source") {
            if (argument >= arguments.size()) {
                error = "--fractal-diatonic-guide-source requires internal or external-right";
                return false;
            }
            const std::string_view source = arguments[argument++];
            if (source == "internal") {
                parsed.fractal_diatonic_external_guide = false;
            } else if (source == "external-right") {
                parsed.fractal_diatonic_external_guide = true;
            } else {
                error = "--fractal-diatonic-guide-source must be internal or external-right";
                return false;
            }
            fractal_diatonic_guide_option_seen = true;
            continue;
        }
        if (option == "--fractal-diatonic-learn") {
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++],
                               parsed.fractal_diatonic_harmonizer.learn)) {
                error = "--fractal-diatonic-learn requires on or off";
                return false;
            }
            fractal_diatonic_learn_option_seen = true;
            continue;
        }
        if (option == "--fractal-diatonic-quantize") {
            if (argument >= arguments.size()) {
                error = "--fractal-diatonic-quantize requires smooth or stepped";
                return false;
            }
            const std::string_view mode = arguments[argument++];
            if (mode == "smooth") {
                parsed.fractal_diatonic_harmonizer.pitch_quantize_mode =
                    tabletfx::effects::FractalDiatonicPitchQuantizeMode::Smooth;
            } else if (mode == "stepped") {
                parsed.fractal_diatonic_harmonizer.pitch_quantize_mode =
                    tabletfx::effects::FractalDiatonicPitchQuantizeMode::Stepped;
            } else {
                error = "--fractal-diatonic-quantize must be smooth or stepped";
                return false;
            }
            fractal_diatonic_quantize_option_seen = true;
            continue;
        }
        if (option == "--formant-filter-control-expression") {
            parsed.formant_filter.control_expression_enabled = true;
            parsed.formant_filter.three_vowel_morph = true;
            formant_filter_option_seen = true;
            continue;
        }
        if (option == "--formant-filter-expression-position") {
            if (argument >= arguments.size()) {
                error = "--formant-filter-expression-position requires a value in 0..1";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < 0.0F || value > 1.0F) {
                error = "--formant-filter-expression-position must be in 0..1";
                return false;
            }
            parsed.formant_filter.control_expression_enabled = true;
            parsed.formant_filter.control_expression_position = value;
            parsed.formant_filter.three_vowel_morph = true;
            formant_filter_option_seen = true;
            continue;
        }
        if (option == "--stereo-filter-allpass-stages") {
            if (argument >= arguments.size()) {
                error = "--stereo-filter-allpass-stages requires a value in 1..12";
                return false;
            }
            unsigned value = 0U;
            if (!parse_unsigned(arguments[argument++], value) ||
                value < 1U || value > 12U) {
                error = "--stereo-filter-allpass-stages must be in 1..12";
                return false;
            }
            parsed.stereo_filter.type = StereoFilterType::AllpassCascade;
            parsed.stereo_filter.allpass_stages =
                static_cast<std::uint8_t>(value);
            stereo_filter_option_seen = true;
            continue;
        }
        if (option == "--stereo-filter-allpass-feedback") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < -0.95F || value > 0.95F) {
                error = "--stereo-filter-allpass-feedback must be in -0.95..0.95";
                return false;
            }
            parsed.stereo_filter.type = StereoFilterType::AllpassCascade;
            parsed.stereo_filter.allpass_feedback = value;
            stereo_filter_option_seen = true;
            continue;
        }
        if (option == "--stereo-filter-allpass-lfo") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--stereo-filter-allpass-lfo requires on or off";
                return false;
            }
            parsed.stereo_filter.type = StereoFilterType::AllpassCascade;
            parsed.stereo_filter.lfo_enabled = enabled;
            stereo_filter_option_seen = true;
            continue;
        }
        if (option == "--stereo-filter-allpass-lfo-quantize-steps") {
            unsigned value = 0U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], value) ||
                value > 32U || value == 1U) {
                error = "--stereo-filter-allpass-lfo-quantize-steps must be 0 or 2..32";
                return false;
            }
            parsed.stereo_filter.type = StereoFilterType::AllpassCascade;
            parsed.stereo_filter.lfo_quantize_steps =
                static_cast<std::uint8_t>(value);
            stereo_filter_option_seen = true;
            continue;
        }
        if (option == "--stereo-filter-allpass-lfo-rate-hz") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < 0.05F || value > 20.0F) {
                error = "--stereo-filter-allpass-lfo-rate-hz must be in 0.05..20 Hz";
                return false;
            }
            parsed.stereo_filter.type = StereoFilterType::AllpassCascade;
            parsed.stereo_filter.lfo_rate_hz = value;
            stereo_filter_option_seen = true;
            continue;
        }
        if (option == "--stereo-filter-allpass-frequency-hz" ||
            option == "--stereo-filter-allpass-mod-frequency-hz") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < 20.0F || value > 20000.0F) {
                error = std::string(option) + " must be in 20..20000 Hz";
                return false;
            }
            parsed.stereo_filter.type = StereoFilterType::AllpassCascade;
            if (option == "--stereo-filter-allpass-frequency-hz") {
                parsed.stereo_filter.frequency_hz = value;
            } else {
                parsed.stereo_filter.mod_frequency_hz = value;
            }
            stereo_filter_option_seen = true;
            continue;
        }
        if (option == "--stereo-filter-lfo") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--stereo-filter-lfo requires on or off";
                return false;
            }
            parsed.stereo_filter.lfo_enabled = enabled;
            stereo_filter_option_seen = true;
            continue;
        }
        if (option == "--stereo-filter-lfo-shape") {
            if (argument >= arguments.size() ||
                !parse_stereo_filter_lfo_shape(
                    arguments[argument++], parsed.stereo_filter.lfo_shape)) {
                error = "--stereo-filter-lfo-shape must be sine, triangle, square, saw-up, saw-down, random, log, exponential, trapezoid, or astable";
                return false;
            }
            stereo_filter_option_seen = true;
            continue;
        }
        if (option == "--stereo-filter-lfo-beta") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < 0.0F || value > 1.0F) {
                error = "--stereo-filter-lfo-beta must be finite and in 0..1";
                return false;
            }
            parsed.stereo_filter.lfo_astable_beta = value;
            stereo_filter_option_seen = true;
            continue;
        }
        if (option == "--stereo-filter-lfo-rate-hz") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < 0.05F || value > 20.0F) {
                error = "--stereo-filter-lfo-rate-hz must be in 0.05..20 Hz";
                return false;
            }
            parsed.stereo_filter.lfo_rate_hz = value;
            stereo_filter_option_seen = true;
            continue;
        }
        if (option == "--stereo-filter-frequency-hz" ||
            option == "--stereo-filter-mod-frequency-hz") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < 20.0F || value > 20000.0F) {
                error = std::string(option) + " must be in 20..20000 Hz";
                return false;
            }
            if (option == "--stereo-filter-frequency-hz") {
                parsed.stereo_filter.frequency_hz = value;
            } else {
                parsed.stereo_filter.mod_frequency_hz = value;
            }
            stereo_filter_option_seen = true;
            continue;
        }
        if (option == "--stereo-filter-lfo-quantize-steps") {
            unsigned value = 0U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], value) ||
                value > 32U || value == 1U) {
                error = "--stereo-filter-lfo-quantize-steps must be 0 or 2..32";
                return false;
            }
            parsed.stereo_filter.lfo_quantize_steps =
                static_cast<std::uint8_t>(value);
            stereo_filter_option_seen = true;
            continue;
        }
        if (option == "--plate-low-tone-db" ||
            option == "--plate-high-tone-db" ||
            option == "--plate-low-damp-db") {
            if (argument >= arguments.size()) {
                error = std::string(option) +
                        (option == "--plate-low-damp-db"
                             ? " requires a value in -12..0 dB"
                             : " requires a value in -12..12 dB");
                return false;
            }
            float value = 0.0F;
            const float maximum = option == "--plate-low-damp-db" ? 0.0F : 12.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < -12.0F || value > maximum) {
                error = std::string(option) +
                        (option == "--plate-low-damp-db"
                             ? " must be in -12..0 dB"
                             : " must be in -12..12 dB");
                return false;
            }
            if (option == "--plate-low-tone-db") {
                parsed.plate_reverb.low_tone_db = value;
            } else if (option == "--plate-high-tone-db") {
                parsed.plate_reverb.high_tone_db = value;
            } else {
                parsed.plate_reverb.low_damp_db = value;
            }
            plate_reverb_option_seen = true;
            continue;
        }
        if (option == "--room-reverb-diffuse-percent") {
            if (argument >= arguments.size()) {
                error = "--room-reverb-diffuse-percent requires a value in 0..90";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < 0.0F || value > 90.0F) {
                error = "--room-reverb-diffuse-percent must be in 0..90";
                return false;
            }
            parsed.room_reverb.diffuse_percent = value;
            room_reverb_option_seen = true;
            continue;
        }
        if (option == "--room-reverb-size-percent") {
            if (argument >= arguments.size()) {
                error = "--room-reverb-size-percent requires a value in 50..100";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < 50.0F || value > 100.0F) {
                error = "--room-reverb-size-percent must be in 50..100";
                return false;
            }
            parsed.room_reverb.room_size_percent = value;
            room_reverb_option_seen = true;
            continue;
        }
        if (option == "--room-reverb-dispersion") {
            if (argument >= arguments.size()) {
                error = "--room-reverb-dispersion requires on or off";
                return false;
            }
            if (!parse_boolean(arguments[argument++],
                               parsed.room_reverb.dispersion_enabled)) {
                error = "--room-reverb-dispersion must be on or off";
                return false;
            }
            room_reverb_option_seen = true;
            continue;
        }
        if (option == "--hall-reverb-diffuse-percent") {
            if (argument >= arguments.size()) {
                error = "--hall-reverb-diffuse-percent requires a value in 0..90";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < 0.0F || value > 90.0F) {
                error = "--hall-reverb-diffuse-percent must be in 0..90";
                return false;
            }
            parsed.hall_reverb.diffuse_percent = value;
            hall_reverb_option_seen = true;
            continue;
        }
        if (option == "--hall-reverb-size-percent") {
            if (argument >= arguments.size()) {
                error = "--hall-reverb-size-percent requires a value in 50..150";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < 50.0F || value > 150.0F) {
                error = "--hall-reverb-size-percent must be in 50..150";
                return false;
            }
            parsed.hall_reverb.hall_size_percent = value;
            hall_reverb_option_seen = true;
            continue;
        }
        if (option == "--hall-reverb-low-eq-db" ||
            option == "--hall-reverb-high-eq-db") {
            if (argument >= arguments.size()) {
                error = std::string(option) + " requires a value in -12..12 dB";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < -12.0F || value > 12.0F) {
                error = std::string(option) + " must be in -12..12 dB";
                return false;
            }
            if (option == "--hall-reverb-low-eq-db") {
                parsed.hall_reverb.low_eq_db = value;
            } else {
                parsed.hall_reverb.high_eq_db = value;
            }
            hall_reverb_option_seen = true;
            continue;
        }
        if (option == "--hall-reverb-dispersion") {
            if (argument >= arguments.size()) {
                error = "--hall-reverb-dispersion requires on or off";
                return false;
            }
            if (!parse_boolean(arguments[argument++],
                               parsed.hall_reverb.dispersion_enabled)) {
                error = "--hall-reverb-dispersion must be on or off";
                return false;
            }
            hall_reverb_option_seen = true;
            continue;
        }
        if (option == "--hall-reverb-mod-depth-percent") {
            if (argument >= arguments.size()) {
                error = "--hall-reverb-mod-depth-percent requires a value in 0..100";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < 0.0F || value > 100.0F) {
                error = "--hall-reverb-mod-depth-percent must be in 0..100";
                return false;
            }
            parsed.hall_reverb.modulation_depth_percent = value;
            hall_reverb_option_seen = true;
            continue;
        }
        if (option == "--spring-reverb-wet-tone-db") {
            if (argument >= arguments.size()) {
                error = "--spring-reverb-wet-tone-db requires a value in -12..12 dB";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < -12.0F || value > 12.0F) {
                error = "--spring-reverb-wet-tone-db must be in -12..12 dB";
                return false;
            }
            parsed.spring_reverb.wet_tone_db = value;
            spring_reverb_option_seen = true;
            continue;
        }
        if (option == "--room-reverb-low-eq-db" ||
            option == "--room-reverb-high-eq-db") {
            if (argument >= arguments.size()) {
                error = std::string(option) + " requires a value in -12..12 dB";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value) ||
                value < -12.0F || value > 12.0F) {
                error = std::string(option) + " must be in -12..12 dB";
                return false;
            }
            if (option == "--room-reverb-low-eq-db") {
                parsed.room_reverb.low_eq_db = value;
            } else {
                parsed.room_reverb.high_eq_db = value;
            }
            room_reverb_option_seen = true;
            continue;
        }
        if (option == "--room-reverb-frequency-decay") {
            if (argument >= arguments.size()) {
                error = "--room-reverb-frequency-decay requires a boolean value";
                return false;
            }
            if (!parse_boolean(arguments[argument++],
                               parsed.room_reverb.frequency_dependent_decay)) {
                error = "--room-reverb-frequency-decay must be on or off";
                return false;
            }
            room_reverb_option_seen = true;
            continue;
        }
        if (option == "--room-reverb-crossover-hz" ||
            option == "--room-reverb-low-freq-time-seconds" ||
            option == "--room-reverb-high-freq-time-seconds") {
            if (argument >= arguments.size()) {
                error = std::string(option) + " requires a value";
                return false;
            }
            float value = 0.0F;
            if (!parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--room-reverb-crossover-hz") {
                if (value < 80.0F || value > 8000.0F) {
                    error = "--room-reverb-crossover-hz must be in 80..8000 Hz";
                    return false;
                }
                parsed.room_reverb.crossover_hz = value;
            } else {
                if (value < 0.15F || value > 8.0F) {
                    error = std::string(option) + " must be in 0.15..8 seconds";
                    return false;
                }
                if (option == "--room-reverb-low-freq-time-seconds") {
                    parsed.room_reverb.low_freq_time_seconds = value;
                } else {
                    parsed.room_reverb.high_freq_time_seconds = value;
                }
            }
            room_reverb_option_seen = true;
            continue;
        }
        if (option == "--four-band-resonator-output-level-db" ||
            option == "--four-band-resonator-balance-percent" ||
            option == "--four-band-resonator-global-mix" ||
            option == "--four-band-resonator-global-mix-offset-pp") {
            if (argument >= arguments.size()) {
                error = std::string(option) + " requires a value";
                return false;
            }
            const std::string_view value = arguments[argument++];
            auto& parameters = parsed.four_band_resonator;
            if (option == "--four-band-resonator-global-mix") {
                if (!parse_boolean(value, parameters.global_mix_enabled)) {
                    error = "--four-band-resonator-global-mix must be on or off";
                    return false;
                }
            } else {
                float numeric = 0.0F;
                if (!parse_float(value, numeric)) {
                    error = std::string(option) + " requires a finite numeric value";
                    return false;
                }
                if (option == "--four-band-resonator-output-level-db") {
                    if (numeric < -24.0F || numeric > 12.0F) {
                        error = "Four-band resonator output Level must be within -24..12 dB";
                        return false;
                    }
                    parameters.output_level_db = numeric;
                } else if (option == "--four-band-resonator-balance-percent") {
                    if (numeric < -100.0F || numeric > 100.0F) {
                        error = "Four-band resonator Balance must be within -100..100%";
                        return false;
                    }
                    parameters.balance_percent = numeric;
                } else {
                    if (numeric < -50.0F || numeric > 50.0F) {
                        error = "Four-band resonator Global Mix offset must be within -50..50 pp";
                        return false;
                    }
                    parameters.global_mix_offset_percentage_points = numeric;
                }
            }
            four_band_resonator_option_seen = true;
            continue;
        }
        if (option == "--four-band-resonator-enabled") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--four-band-resonator-enabled requires on or off";
                return false;
            }
            parsed.four_band_resonator_enabled = enabled;
            four_band_resonator_option_seen = true;
            continue;
        }
        if (option == "--four-band-resonator-bypass-mode") {
            if (argument >= arguments.size()) {
                error = "--four-band-resonator-bypass-mode requires thru or mute";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "thru") {
                parsed.four_band_resonator.bypass_mode =
                    FourBandResonatorBypassMode::Thru;
            } else if (value == "mute") {
                parsed.four_band_resonator.bypass_mode =
                    FourBandResonatorBypassMode::Mute;
            } else {
                error = "--four-band-resonator-bypass-mode requires thru or mute";
                return false;
            }
            four_band_resonator_option_seen = true;
            continue;
        }
        if (option == "--multi-delay-echo-drive") {
            if (argument >= arguments.size()) {
                error = "--multi-delay-echo-drive requires on or off";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "on") {
                parsed.multi_delay.echo_drive_enabled = true;
            } else if (value == "off") {
                parsed.multi_delay.echo_drive_enabled = false;
            } else {
                error = "--multi-delay-echo-drive requires on or off";
                return false;
            }
            multi_delay_option_seen = true;
            continue;
        }
        if (option == "--multi-delay-kill-dry") {
            if (argument >= arguments.size()) {
                error = "--multi-delay-kill-dry requires on or off";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "on") {
                parsed.multi_delay.kill_dry = true;
            } else if (value == "off") {
                parsed.multi_delay.kill_dry = false;
            } else {
                error = "--multi-delay-kill-dry requires on or off";
                return false;
            }
            multi_delay_option_seen = true;
            continue;
        }
        if (option == "--multi-delay-echo-drive-db") {
            float drive_db = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], drive_db) ||
                drive_db < 0.0F || drive_db > 24.0F) {
                error = "--multi-delay-echo-drive-db must be within 0..24 dB";
                return false;
            }
            parsed.multi_delay.echo_drive_db = drive_db;
            multi_delay_option_seen = true;
            continue;
        }
        if (option == "--multi-delay-topology") {
            if (argument >= arguments.size()) {
                error = "--multi-delay-topology requires parallel, series, diffusor, tap, tap-band, or tape";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "parallel") {
                parsed.multi_delay.topology = MultiDelayTopology::quad_parallel;
            } else if (value == "series") {
                parsed.multi_delay.topology = MultiDelayTopology::quad_series;
            } else if (value == "diffusor") {
                parsed.multi_delay.topology = MultiDelayTopology::quad_diffusor;
            } else if (value == "tap") {
                parsed.multi_delay.topology = MultiDelayTopology::quad_tap;
            } else if (value == "tap-band") {
                parsed.multi_delay.topology = MultiDelayTopology::quad_tap_band;
            } else if (value == "tape") {
                parsed.multi_delay.topology = MultiDelayTopology::quad_tape;
            } else {
                error = "--multi-delay-topology requires parallel, series, diffusor, tap, tap-band, or tape";
                return false;
            }
            multi_delay_option_seen = true;
            continue;
        }
        std::size_t multi_delay_time_line = 4U;
        if (option == "--multi-delay-time-1-ms") multi_delay_time_line = 0U;
        else if (option == "--multi-delay-time-2-ms") multi_delay_time_line = 1U;
        else if (option == "--multi-delay-time-3-ms") multi_delay_time_line = 2U;
        else if (option == "--multi-delay-time-4-ms") multi_delay_time_line = 3U;
        if (multi_delay_time_line < 4U) {
            float time_ms = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], time_ms) ||
                time_ms < 1.0F || time_ms > 2000.0F) {
                error = std::string(option) + " must be between 1 and 2,000 ms";
                return false;
            }
            parsed.multi_delay.time_ms[multi_delay_time_line] = time_ms;
            multi_delay_option_seen = true;
            continue;
        }
        if (option == "--multi-delay-low-cut-slope-db-oct" ||
            option == "--multi-delay-high-cut-slope-db-oct") {
            if (argument >= arguments.size()) {
                error = std::string(option) + " requires one of 6, 12, 18, 24, 30, or 36";
                return false;
            }
            unsigned slope = 0U;
            if (!parse_unsigned(arguments[argument++], slope) ||
                slope < 6U || slope > 36U || slope % 6U != 0U) {
                error = std::string(option) +
                        " must be 6, 12, 18, 24, 30, or 36 dB/oct";
                return false;
            }
            if (option == "--multi-delay-low-cut-slope-db-oct") {
                parsed.multi_delay.low_cut_slope_db_per_octave = slope;
            } else {
                parsed.multi_delay.high_cut_slope_db_per_octave = slope;
            }
            multi_delay_option_seen = true;
            continue;
        }
        if (option == "--delay-time-ms") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < 1.0F || value > standard_delay_maximum_ms) {
                error = "--delay-time-ms must be within 1..16000 ms";
                return false;
            }
            parsed.standard_delay.delay_time_ms = value;
            standard_delay_option_seen = true;
            continue;
        }
        if (option == "--delay-stereo-wet-width-percent") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < 0.0F || value > 200.0F) {
                error = "--delay-stereo-wet-width-percent must be within 0..200%";
                return false;
            }
            parsed.standard_delay.stereo_wet_width_percent = value;
            standard_delay_option_seen = true;
            continue;
        }
        if (option == "--delay-tempo-sync") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--delay-tempo-sync requires on or off";
                return false;
            }
            parsed.standard_delay.tempo_sync = enabled;
            standard_delay_option_seen = true;
            continue;
        }
        if (option == "--delay-tempo-bpm") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < 20.0F || value > 300.0F) {
                error = "--delay-tempo-bpm must be within 20..300 BPM";
                return false;
            }
            parsed.standard_delay.tempo_bpm = value;
            standard_delay_option_seen = true;
            continue;
        }
        if (option == "--delay-tap-division") {
            if (argument >= arguments.size() ||
                !parse_delay_division(arguments[argument++],
                                      parsed.standard_delay.tap_division)) {
                error = "--delay-tap-division requires a supported note division";
                return false;
            }
            standard_delay_option_seen = true;
            continue;
        }
        if (option == "--delay-repeat-filters") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--delay-repeat-filters requires on or off";
                return false;
            }
            parsed.standard_delay.repeat_filters_enabled = enabled;
            standard_delay_option_seen = true;
            continue;
        }
        if (option == "--delay-low-cut-hz" || option == "--delay-high-cut-hz") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite frequency";
                return false;
            }
            if (option == "--delay-low-cut-hz") {
                if (value < 20.0F || value > 1000.0F) {
                    error = "--delay-low-cut-hz must be within 20..1000 Hz";
                    return false;
                }
                parsed.standard_delay.repeat_low_cut_hz = value;
            } else {
                if (value < 2000.0F || value > 20000.0F) {
                    error = "--delay-high-cut-hz must be within 2000..20000 Hz";
                    return false;
                }
                parsed.standard_delay.repeat_high_cut_hz = value;
            }
            standard_delay_option_seen = true;
            continue;
        }
        if (option == "--pitch-sequence-run") {
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++],
                               parsed.pitch_sequence.run)) {
                error = "--pitch-sequence-run requires on or off";
                return false;
            }
            pitch_sequence_option_seen = true;
            continue;
        }
        if (option == "--pitch-sequence-steps") {
            unsigned steps = 0U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], steps) ||
                steps < 1U || steps > 16U) {
                error = "--pitch-sequence-steps must be within 1..16";
                return false;
            }
            parsed.pitch_sequence.steps = static_cast<std::uint8_t>(steps);
            pitch_sequence_option_seen = true;
            continue;
        }
        if (option == "--pitch-sequence-step") {
            unsigned step = 0U;
            int semitones = 0;
            if (arguments.size() - argument < 3U ||
                !parse_unsigned(arguments[argument++], step) ||
                step < 1U || step > 16U ||
                !parse_signed(arguments[argument++], semitones) ||
                semitones < -12 || semitones > 12) {
                error = "--pitch-sequence-step requires index 1..16, shift -12..12, and pitch|glitch|freeze";
                return false;
            }
            const std::string_view mode = arguments[argument++];
            effects::PitchSequenceStepMode parsed_mode;
            if (mode == "pitch") {
                parsed_mode = effects::PitchSequenceStepMode::Pitch;
            } else if (mode == "glitch") {
                parsed_mode = effects::PitchSequenceStepMode::Glitch;
            } else if (mode == "freeze") {
                parsed_mode = effects::PitchSequenceStepMode::Freeze;
            } else {
                error = "--pitch-sequence-step mode must be pitch, glitch, or freeze";
                return false;
            }
            parsed.pitch_sequence.semitones[step - 1U] = semitones;
            parsed.pitch_sequence.mode[step - 1U] = parsed_mode;
            pitch_sequence_option_seen = true;
            continue;
        }
        if (option == "--pitch-sequence-time-mode") {
            if (argument >= arguments.size()) {
                error = "--pitch-sequence-time-mode requires free or sync";
                return false;
            }
            const std::string_view mode = arguments[argument++];
            if (mode == "free") {
                parsed.pitch_sequence.time_mode = DelayTimeMode::milliseconds;
            } else if (mode == "sync") {
                parsed.pitch_sequence.time_mode = DelayTimeMode::tempo_sync;
            } else {
                error = "--pitch-sequence-time-mode requires free or sync";
                return false;
            }
            pitch_sequence_option_seen = true;
            continue;
        }
        if (option == "--pitch-sequence-division") {
            if (argument >= arguments.size() ||
                !parse_delay_division(arguments[argument++],
                                      parsed.pitch_sequence.division)) {
                error = "--pitch-sequence-division requires a supported note division";
                return false;
            }
            pitch_sequence_option_seen = true;
            continue;
        }
        if (option == "--pitch-sequence-free-step-ms" ||
            option == "--pitch-sequence-tempo-bpm" ||
            option == "--pitch-sequence-glide-ms" ||
            option == "--pitch-sequence-glitch-interval-ms" ||
            option == "--pitch-sequence-freeze-window-ms" ||
            option == "--pitch-sequence-mix-percent" ||
            option == "--pitch-sequence-level-percent") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--pitch-sequence-free-step-ms") {
                if (value < 20.0F || value > 2000.0F) {
                    error = "--pitch-sequence-free-step-ms must be within 20..2000 ms";
                    return false;
                }
                parsed.pitch_sequence.free_step_ms = value;
            } else if (option == "--pitch-sequence-tempo-bpm") {
                if (value < 30.0F || value > 300.0F) {
                    error = "--pitch-sequence-tempo-bpm must be within 30..300 BPM";
                    return false;
                }
                parsed.pitch_sequence.tempo_bpm = value;
            } else if (option == "--pitch-sequence-glide-ms") {
                if (value < 0.0F || value > 250.0F) {
                    error = "--pitch-sequence-glide-ms must be within 0..250 ms";
                    return false;
                }
                parsed.pitch_sequence.glide_ms = value;
            } else if (option == "--pitch-sequence-glitch-interval-ms") {
                if (value < 10.0F || value > 250.0F) {
                    error = "--pitch-sequence-glitch-interval-ms must be within 10..250 ms";
                    return false;
                }
                parsed.pitch_sequence.glitch_interval_ms = value;
            } else if (option == "--pitch-sequence-freeze-window-ms") {
                if (value < 10.0F || value > 120.0F) {
                    error = "--pitch-sequence-freeze-window-ms must be within 10..120 ms";
                    return false;
                }
                parsed.pitch_sequence.freeze_window_ms = value;
            } else if (option == "--pitch-sequence-mix-percent") {
                if (value < 0.0F || value > 100.0F) {
                    error = "--pitch-sequence-mix-percent must be within 0..100";
                    return false;
                }
                parsed.pitch_sequence.mix = value / 100.0F;
            } else {
                if (value < 0.0F || value > 200.0F) {
                    error = "--pitch-sequence-level-percent must be within 0..200";
                    return false;
                }
                parsed.pitch_sequence.level = value / 100.0F;
            }
            pitch_sequence_option_seen = true;
            continue;
        }
        if (option == "--pitch-sequence-glitch-depth-semitones") {
            unsigned value = 0U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], value) || value > 12U) {
                error = "--pitch-sequence-glitch-depth-semitones must be within 0..12";
                return false;
            }
            parsed.pitch_sequence.glitch_depth_semitones =
                static_cast<std::uint8_t>(value);
            pitch_sequence_option_seen = true;
            continue;
        }
        if (option == "--plex-delay-lfo-enabled" ||
            option == "--plex-delay-lfo-tempo-sync") {
            bool value = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], value)) {
                error = std::string(option) + " requires on or off";
                return false;
            }
            if (option == "--plex-delay-lfo-enabled") {
                parsed.plex_delay.delay_lfo_enabled = value;
            } else {
                parsed.plex_delay.delay_lfo_tempo_sync = value;
            }
            plex_delay_option_seen = true;
            continue;
        }
        if (option == "--plex-delay-bypass-mode") {
            if (argument >= arguments.size()) {
                error = "--plex-delay-bypass-mode requires thru or mute-fx-in";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "thru") {
                parsed.plex_delay.bypass_mode =
                    PlexDelayBypassMode::thru;
            } else if (value == "mute-fx-in") {
                parsed.plex_delay.bypass_mode =
                    PlexDelayBypassMode::mute_fx_in;
            } else {
                error = "--plex-delay-bypass-mode requires thru or mute-fx-in";
                return false;
            }
            plex_delay_option_seen = true;
            continue;
        }
        if (option == "--plex-delay-lfo-rate-hz" ||
            option == "--plex-delay-lfo-depth-ms" ||
            option == "--plex-delay-tempo-bpm") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--plex-delay-lfo-rate-hz") {
                if (value < plex_delay_lfo_min_rate_hz ||
                    value > plex_delay_lfo_max_rate_hz) {
                    error = "--plex-delay-lfo-rate-hz must be within 0.05..10 Hz";
                    return false;
                }
                parsed.plex_delay.delay_lfo_rate_hz = value;
            } else if (option == "--plex-delay-lfo-depth-ms") {
                if (value < 0.0F || value > plex_delay_lfo_max_depth_ms) {
                    error = "--plex-delay-lfo-depth-ms must be within 0..8 ms";
                    return false;
                }
                parsed.plex_delay.delay_lfo_depth_ms = value;
            } else {
                if (value < 20.0F || value > 300.0F) {
                    error = "--plex-delay-tempo-bpm must be within 20..300 BPM";
                    return false;
                }
                parsed.plex_delay.tempo_bpm = value;
            }
            plex_delay_option_seen = true;
            continue;
        }
        if (option == "--plex-delay-lfo-division") {
            if (argument >= arguments.size() ||
                !parse_delay_division(arguments[argument++],
                                      parsed.plex_delay.delay_lfo_division)) {
                error = "--plex-delay-lfo-division requires a supported note division";
                return false;
            }
            plex_delay_option_seen = true;
            continue;
        }
        if (option == "--rhythm-tap-repeat-count") {
            unsigned count = 0U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], count) ||
                count < 1U || count > ten_tap_delay_max_taps) {
                error = "--rhythm-tap-repeat-count must be within 1..10";
                return false;
            }
            parsed.rhythm_tap_delay.common.tap_count =
                static_cast<std::uint8_t>(count);
            rhythm_tap_option_seen = true;
            continue;
        }
        if (option == "--rhythm-tap-bypass-mode") {
            if (argument >= arguments.size()) {
                error = "--rhythm-tap-bypass-mode requires thru or mute-fx-in";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "thru") {
                parsed.rhythm_tap_delay.bypass_mode =
                    RhythmTapBypassMode::thru;
            } else if (value == "mute-fx-in") {
                parsed.rhythm_tap_delay.bypass_mode =
                    RhythmTapBypassMode::mute_fx_in;
            } else {
                error = "--rhythm-tap-bypass-mode requires thru or mute-fx-in";
                return false;
            }
            rhythm_tap_option_seen = true;
            continue;
        }
        if (option == "--rhythm-tap-time") {
            unsigned tap = 0U;
            float interval = 0.0F;
            if (argument + 1U >= arguments.size() ||
                !parse_unsigned(arguments[argument++], tap) ||
                tap < 1U || tap > ten_tap_delay_max_taps ||
                !parse_float(arguments[argument++], interval) ||
                interval < 1.0F || interval > 2000.0F) {
                error = "--rhythm-tap-time requires tap 1..10 and interval 1..2000";
                return false;
            }
            parsed.rhythm_tap_delay.tap_time_values[tap - 1U] = interval;
            rhythm_tap_option_seen = true;
            continue;
        }
        if (option == "--rhythm-tap-quantize") {
            if (argument >= arguments.size() ||
                !parse_rhythm_tap_division(
                    arguments[argument++], parsed.rhythm_tap_delay.quantize)) {
                error = "--rhythm-tap-quantize requires a supported division";
                return false;
            }
            rhythm_tap_option_seen = true;
            continue;
        }
        if (option == "--rhythm-tap-feedback-percent" ||
            option == "--rhythm-tap-mix" ||
            option == "--rhythm-tap-tempo-bpm" ||
            option == "--rhythm-tap-input-gain-db" ||
            option == "--rhythm-tap-balance-percent") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--rhythm-tap-feedback-percent") {
                if (value < 0.0F || value > 95.0F) {
                    error = "--rhythm-tap-feedback-percent must be within 0..95";
                    return false;
                }
                parsed.rhythm_tap_delay.feedback_percent = value;
            } else if (option == "--rhythm-tap-input-gain-db") {
                if (value < -24.0F || value > 12.0F) {
                    error = "--rhythm-tap-input-gain-db must be within -24..12";
                    return false;
                }
                parsed.rhythm_tap_delay.input_gain_db = value;
            } else if (option == "--rhythm-tap-balance-percent") {
                if (value < -100.0F || value > 100.0F) {
                    error = "--rhythm-tap-balance-percent must be within -100..100";
                    return false;
                }
                parsed.rhythm_tap_delay.balance_percent = value;
            } else if (option == "--rhythm-tap-mix") {
                if (value < 0.0F || value > 100.0F) {
                    error = "--rhythm-tap-mix must be within 0..100";
                    return false;
                }
                parsed.rhythm_tap_delay.common.mix = value / 100.0F;
            } else {
                if (value < 20.0F || value > 300.0F) {
                    error = "--rhythm-tap-tempo-bpm must be within 20..300";
                    return false;
                }
                parsed.rhythm_tap_delay.common.tempo_bpm = value;
            }
            rhythm_tap_option_seen = true;
            continue;
        }
        if (option == "--rhythm-tap-mono") {
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++],
                               parsed.rhythm_tap_delay.common.mono)) {
                error = "--rhythm-tap-mono requires on or off";
                return false;
            }
            rhythm_tap_option_seen = true;
            continue;
        }
        if (option == "--rhythm-tap-global-mix") {
            if (argument >= arguments.size() ||
                !parse_boolean(
                    arguments[argument++],
                    parsed.rhythm_tap_delay.common.global_mix_enabled)) {
                error = "--rhythm-tap-global-mix requires on or off";
                return false;
            }
            rhythm_tap_option_seen = true;
            continue;
        }
        if (option == "--rhythm-tap-global-mix-offset-pp") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < -50.0F || value > 50.0F) {
                error = "--rhythm-tap-global-mix-offset-pp must be within -50..50";
                return false;
            }
            parsed.rhythm_tap_delay.common.global_mix_offset = value;
            rhythm_tap_option_seen = true;
            continue;
        }
        if (option == "--chorus-phase-reverse") {
            if (argument >= arguments.size()) {
                error = "--chorus-phase-reverse requires none, left, right, or both";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "none") {
                parsed.chorus.phase_reverse = ChorusPhaseReverse::None;
            } else if (value == "left") {
                parsed.chorus.phase_reverse = ChorusPhaseReverse::Left;
            } else if (value == "right") {
                parsed.chorus.phase_reverse = ChorusPhaseReverse::Right;
            } else if (value == "both") {
                parsed.chorus.phase_reverse = ChorusPhaseReverse::Both;
            } else {
                error = "--chorus-phase-reverse requires none, left, right, or both";
                return false;
            }
            chorus_option_seen = true;
            continue;
        }
        if (option == "--chorus-lfo1-sync") {
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++],
                               parsed.chorus.lfo1_sync)) {
                error = "--chorus-lfo1-sync requires on or off";
                return false;
            }
            chorus_option_seen = true;
            continue;
        }
        if (option == "--chorus-lfo-phase-degrees") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < 0.0F || value > 180.0F) {
                error = "--chorus-lfo-phase-degrees must be within 0..180";
                return false;
            }
            parsed.chorus.lfo_phase_degrees = value;
            chorus_option_seen = true;
            continue;
        }
        if (option == "--chorus-right-delay-width-percent") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < 0.0F || value > 100.0F) {
                error = "--chorus-right-delay-width-percent must be within 0..100";
                return false;
            }
            parsed.chorus.right_delay_width_percent = value;
            chorus_option_seen = true;
            continue;
        }
        if (option == "--step-tremolo-rate-hz" ||
            option == "--step-tremolo-depth" ||
            option == "--step-tremolo-transition-ms") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--step-tremolo-rate-hz") {
                if (value < 0.05F || value > 20.0F) {
                    error = "--step-tremolo-rate-hz must be within 0.05..20 Hz";
                    return false;
                }
                parsed.step_tremolo.rate_hz = value;
            } else if (option == "--step-tremolo-depth") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--step-tremolo-depth must be within 0..1";
                    return false;
                }
                parsed.step_tremolo.depth = value;
            } else {
                if (value < 0.0F || value > 100.0F) {
                    error = "--step-tremolo-transition-ms must be within 0..100 ms";
                    return false;
                }
                parsed.step_tremolo.transition_ms = value;
            }
            step_tremolo_option_seen = true;
            continue;
        }
        if (option == "--step-tremolo-count") {
            unsigned count = 0U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], count) ||
                count < 1U || count > kStepTremoloMaximumSteps) {
                error = "--step-tremolo-count must be within 1..16";
                return false;
            }
            parsed.step_tremolo.step_count =
                static_cast<std::uint8_t>(count);
            step_tremolo_option_seen = true;
            continue;
        }
        if (option == "--step-tremolo-level") {
            unsigned step = 0U;
            float level = 0.0F;
            if (arguments.size() - argument < 2U ||
                !parse_unsigned(arguments[argument++], step) ||
                step < 1U || step > kStepTremoloMaximumSteps ||
                !parse_float(arguments[argument++], level) ||
                level < 0.0F || level > 1.0F) {
                error = "--step-tremolo-level requires step 1..16 and level 0..1";
                return false;
            }
            parsed.step_tremolo.levels[step - 1U] = level;
            step_tremolo_option_seen = true;
            continue;
        }
        if (option == "--stereo-harmonic-tremolo-rate-hz" ||
            option == "--stereo-harmonic-tremolo-depth" ||
            option == "--stereo-harmonic-tremolo-crossover-hz" ||
            option == "--stereo-harmonic-tremolo-width" ||
            option == "--stereo-harmonic-tremolo-mix" ||
            option == "--stereo-harmonic-tremolo-smoothing-ms") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--stereo-harmonic-tremolo-rate-hz") {
                if (value < 0.05F || value > 15.0F) {
                    error = "--stereo-harmonic-tremolo-rate-hz must be within 0.05..15 Hz";
                    return false;
                }
                parsed.stereo_harmonic_tremolo.rate_hz = value;
            } else if (option == "--stereo-harmonic-tremolo-depth") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--stereo-harmonic-tremolo-depth must be within 0..1";
                    return false;
                }
                parsed.stereo_harmonic_tremolo.depth = value;
            } else if (option == "--stereo-harmonic-tremolo-crossover-hz") {
                if (value < 80.0F || value > 6000.0F) {
                    error = "--stereo-harmonic-tremolo-crossover-hz must be within 80..6000 Hz";
                    return false;
                }
                parsed.stereo_harmonic_tremolo.crossover_hz = value;
            } else if (option == "--stereo-harmonic-tremolo-width") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--stereo-harmonic-tremolo-width must be within 0..1";
                    return false;
                }
                parsed.stereo_harmonic_tremolo.stereo_width = value;
            } else if (option == "--stereo-harmonic-tremolo-mix") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--stereo-harmonic-tremolo-mix must be within 0..1";
                    return false;
                }
                parsed.stereo_harmonic_tremolo.mix = value;
            } else {
                if (value < 0.0F || value > 100.0F) {
                    error = "--stereo-harmonic-tremolo-smoothing-ms must be within 0..100 ms";
                    return false;
                }
                parsed.stereo_harmonic_tremolo.smoothing_ms = value;
            }
            stereo_harmonic_tremolo_option_seen = true;
            continue;
        }
        if (option == "--mice-distortion-distortion" ||
            option == "--mice-distortion-filter" ||
            option == "--mice-distortion-volume-db" ||
            option == "--mice-distortion-mix" ||
            option == "--mice-distortion-smoothing-ms") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--mice-distortion-distortion") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--mice-distortion-distortion must be within 0..1";
                    return false;
                }
                parsed.mice_distortion.distortion = value;
            } else if (option == "--mice-distortion-filter") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--mice-distortion-filter must be within 0..1";
                    return false;
                }
                parsed.mice_distortion.filter = value;
            } else if (option == "--mice-distortion-volume-db") {
                if (value < -24.0F || value > 12.0F) {
                    error = "--mice-distortion-volume-db must be within -24..12 dB";
                    return false;
                }
                parsed.mice_distortion.volume_db = value;
            } else if (option == "--mice-distortion-mix") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--mice-distortion-mix must be within 0..1";
                    return false;
                }
                parsed.mice_distortion.mix = value;
            } else {
                if (value < 0.0F || value > 100.0F) {
                    error = "--mice-distortion-smoothing-ms must be within 0..100 ms";
                    return false;
                }
                parsed.mice_distortion.smoothing_ms = value;
            }
            mice_distortion_option_seen = true;
            continue;
        }
        if (option == "--tube-bias-tempo-sync") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--tube-bias-tempo-sync requires on or off";
                return false;
            }
            parsed.tone_master_tube_bias_tremolo.tempo_sync = enabled;
            tone_master_tube_bias_tremolo_option_seen = true;
            continue;
        }
        if (option == "--tube-bias-tap-division") {
            if (argument >= arguments.size() ||
                !parse_delay_division(
                    arguments[argument++],
                    parsed.tone_master_tube_bias_tremolo.tap_division)) {
                error = "--tube-bias-tap-division requires a supported note division";
                return false;
            }
            tone_master_tube_bias_tremolo_option_seen = true;
            continue;
        }
        if (option == "--tube-bias-speed-hz" ||
            option == "--tube-bias-tempo-bpm" ||
            option == "--tube-bias-intensity" ||
            option == "--tube-bias-level-db") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--tube-bias-speed-hz") {
                if (value < 0.05F || value > 20.0F) {
                    error = "--tube-bias-speed-hz must be within 0.05..20 Hz";
                    return false;
                }
                parsed.tone_master_tube_bias_tremolo.speed_hz = value;
            } else if (option == "--tube-bias-tempo-bpm") {
                if (value < 30.0F || value > 300.0F) {
                    error = "--tube-bias-tempo-bpm must be within 30..300 BPM";
                    return false;
                }
                parsed.tone_master_tube_bias_tremolo.tempo_bpm = value;
            } else if (option == "--tube-bias-intensity") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--tube-bias-intensity must be within 0..1";
                    return false;
                }
                parsed.tone_master_tube_bias_tremolo.intensity = value;
            } else {
                if (value < -24.0F || value > 12.0F) {
                    error = "--tube-bias-level-db must be within -24..12 dB";
                    return false;
                }
                parsed.tone_master_tube_bias_tremolo.level_db = value;
            }
            tone_master_tube_bias_tremolo_option_seen = true;
            continue;
        }
        if (option == "--feedbacker-enabled") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--feedbacker-enabled requires on or off";
                return false;
            }
            parsed.stadium_feedbacker_enabled = enabled;
            stadium_feedbacker_option_seen = true;
            continue;
        }
        if (option == "--feedbacker-type") {
            if (argument >= arguments.size() ||
                !parse_feedbacker_type(arguments[argument++],
                                       parsed.stadium_feedbacker.type)) {
                error = "--feedbacker-type requires octave-down, unison, octave-up, octave-fifth, two-octaves, two-octaves-third, two-octaves-fifth, two-octaves-seventh, mid-to-low, high-to-low, or random-onset";
                return false;
            }
            stadium_feedbacker_option_seen = true;
            continue;
        }
        if (option == "--feedbacker-dry-kill") {
            if (argument >= arguments.size() ||
                !parse_feedbacker_dry_kill(
                    arguments[argument++], parsed.stadium_feedbacker.dry_kill)) {
                error = "--feedbacker-dry-kill requires off, on, or always";
                return false;
            }
            stadium_feedbacker_option_seen = true;
            continue;
        }
        if (option == "--feedbacker-feedback-gain" ||
            option == "--feedbacker-attack-ms" ||
            option == "--feedbacker-release-ms" ||
            option == "--feedbacker-dry-level" ||
            option == "--feedbacker-silence-threshold-db" ||
            option == "--feedbacker-onset-threshold-db" ||
            option == "--feedbacker-offset-threshold-db") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--feedbacker-feedback-gain") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--feedbacker-feedback-gain must be within 0..1";
                    return false;
                }
                parsed.stadium_feedbacker.feedback_gain = value;
            } else if (option == "--feedbacker-attack-ms") {
                if (value < 0.0F || value > 2000.0F) {
                    error = "--feedbacker-attack-ms must be within 0..2000 ms";
                    return false;
                }
                parsed.stadium_feedbacker.attack_ms = value;
            } else if (option == "--feedbacker-release-ms") {
                if (value < 0.0F || value > 5000.0F) {
                    error = "--feedbacker-release-ms must be within 0..5000 ms";
                    return false;
                }
                parsed.stadium_feedbacker.release_ms = value;
            } else if (option == "--feedbacker-dry-level") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--feedbacker-dry-level must be within 0..1";
                    return false;
                }
                parsed.stadium_feedbacker.dry_level = value;
            } else if (option == "--feedbacker-silence-threshold-db") {
                if (value < -90.0F || value > 0.0F) {
                    error = "--feedbacker-silence-threshold-db must be within -90..0 dBFS";
                    return false;
                }
                parsed.stadium_feedbacker.silence_threshold_db = value;
            } else if (option == "--feedbacker-onset-threshold-db") {
                if (value < -72.0F || value > -6.0F) {
                    error = "--feedbacker-onset-threshold-db must be within -72..-6 dBFS";
                    return false;
                }
                parsed.stadium_feedbacker.onset_threshold_db = value;
            } else {
                if (value < 0.0F || value > 36.0F) {
                    error = "--feedbacker-offset-threshold-db must be within 0..36 dB";
                    return false;
                }
                parsed.stadium_feedbacker.offset_threshold_db = value;
            }
            stadium_feedbacker_option_seen = true;
            continue;
        }
        if (option == "--barber-pole-phaser-tempo-sync") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--barber-pole-phaser-tempo-sync requires on or off";
                return false;
            }
            parsed.barber_pole_phaser.tempo_sync = enabled;
            barber_pole_phaser_option_seen = true;
            continue;
        }
        if (option == "--barber-pole-phaser-tap-division") {
            if (argument >= arguments.size() ||
                !parse_delay_division(
                    arguments[argument++],
                    parsed.barber_pole_phaser.tap_division)) {
                error = "--barber-pole-phaser-tap-division requires a supported note division";
                return false;
            }
            barber_pole_phaser_option_seen = true;
            continue;
        }
        if (option == "--barber-pole-phaser-direction") {
            if (argument >= arguments.size() ||
                !parse_barber_pole_sweep_direction(
                    arguments[argument++],
                    parsed.barber_pole_phaser.sweep_direction)) {
                error = "--barber-pole-phaser-direction requires up or down";
                return false;
            }
            barber_pole_phaser_option_seen = true;
            continue;
        }
        if (option == "--barber-pole-phaser-rate-hz" ||
            option == "--barber-pole-phaser-tempo-bpm" ||
            option == "--barber-pole-phaser-depth" ||
            option == "--barber-pole-phaser-feedback" ||
            option == "--barber-pole-phaser-manual" ||
            option == "--barber-pole-phaser-filter-q") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--barber-pole-phaser-rate-hz") {
                if (value < 0.05F || value > 8.0F) {
                    error = "--barber-pole-phaser-rate-hz must be within 0.05..8 Hz";
                    return false;
                }
                parsed.barber_pole_phaser.rate_hz = value;
            } else if (option == "--barber-pole-phaser-tempo-bpm") {
                if (value < 20.0F || value > 300.0F) {
                    error = "--barber-pole-phaser-tempo-bpm must be within 20..300 BPM";
                    return false;
                }
                parsed.barber_pole_phaser.tempo_bpm = value;
            } else if (option == "--barber-pole-phaser-depth") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--barber-pole-phaser-depth must be within 0..1";
                    return false;
                }
                parsed.barber_pole_phaser.depth = value;
            } else if (option == "--barber-pole-phaser-feedback") {
                if (value < 0.0F || value > 0.7F) {
                    error = "--barber-pole-phaser-feedback must be within 0..0.7";
                    return false;
                }
                parsed.barber_pole_phaser.feedback = value;
            } else if (option == "--barber-pole-phaser-manual") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--barber-pole-phaser-manual must be within 0..1";
                    return false;
                }
                parsed.barber_pole_phaser.manual = value;
            } else {
                if (value < 0.25F || value > 6.0F) {
                    error = "--barber-pole-phaser-filter-q must be within 0.25..6";
                    return false;
                }
                parsed.barber_pole_phaser.filter_q = value;
            }
            barber_pole_phaser_option_seen = true;
            continue;
        }
        if (option == "--wow-flutter-wow-rate-hz" ||
            option == "--wow-flutter-wow-depth-ms" ||
            option == "--wow-flutter-flutter-rate-hz" ||
            option == "--wow-flutter-flutter-depth-ms" ||
            option == "--wow-flutter-mix" ||
            option == "--wow-flutter-smoothing-ms") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--wow-flutter-wow-rate-hz") {
                if (value < 0.1F || value > 2.0F) {
                    error = "--wow-flutter-wow-rate-hz must be within 0.1..2 Hz";
                    return false;
                }
                parsed.xr1_wow_flutter.wow_rate_hz = value;
            } else if (option == "--wow-flutter-wow-depth-ms") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--wow-flutter-wow-depth-ms must be within 0..1 ms";
                    return false;
                }
                parsed.xr1_wow_flutter.wow_depth_ms = value;
            } else if (option == "--wow-flutter-flutter-rate-hz") {
                if (value < 2.0F || value > 12.0F) {
                    error = "--wow-flutter-flutter-rate-hz must be within 2..12 Hz";
                    return false;
                }
                parsed.xr1_wow_flutter.flutter_rate_hz = value;
            } else if (option == "--wow-flutter-flutter-depth-ms") {
                if (value < 0.0F || value > 0.5F) {
                    error = "--wow-flutter-flutter-depth-ms must be within 0..0.5 ms";
                    return false;
                }
                parsed.xr1_wow_flutter.flutter_depth_ms = value;
            } else if (option == "--wow-flutter-mix") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--wow-flutter-mix must be within 0..1";
                    return false;
                }
                parsed.xr1_wow_flutter.mix = value;
            } else {
                if (value < 0.0F || value > 1000.0F) {
                    error = "--wow-flutter-smoothing-ms must be within 0..1000 ms";
                    return false;
                }
                parsed.xr1_wow_flutter.smoothing_ms = value;
            }
            xr1_wow_flutter_option_seen = true;
            continue;
        }
        if (option == "--poly-sustain-operation") {
            if (argument >= arguments.size() ||
                !parse_poly_sustain_operation(
                    arguments[argument++], parsed.poly_sustain.operation)) {
                error = "--poly-sustain-operation requires normal, dry-kill, or mute-all";
                return false;
            }
            poly_sustain_option_seen = true;
            continue;
        }
        if (option == "--poly-sustain-interval-semitones" ||
            option == "--poly-sustain-attack-ms" ||
            option == "--poly-sustain-decay-ms" ||
            option == "--poly-sustain-fx-level" ||
            option == "--poly-sustain-level-db") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--poly-sustain-interval-semitones") {
                if (value < -12.0F || value > 12.0F) {
                    error = "--poly-sustain-interval-semitones must be within -12..12";
                    return false;
                }
                parsed.poly_sustain.interval_semitones = value;
            } else if (option == "--poly-sustain-attack-ms") {
                if (value < 0.0F || value > 2000.0F) {
                    error = "--poly-sustain-attack-ms must be within 0..2000 ms";
                    return false;
                }
                parsed.poly_sustain.attack_ms = value;
            } else if (option == "--poly-sustain-decay-ms") {
                if (value < 0.0F || value > 10000.0F) {
                    error = "--poly-sustain-decay-ms must be within 0..10000 ms";
                    return false;
                }
                parsed.poly_sustain.decay_ms = value;
            } else if (option == "--poly-sustain-fx-level") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--poly-sustain-fx-level must be within 0..1";
                    return false;
                }
                parsed.poly_sustain.fx_level = value;
            } else {
                if (value < -24.0F || value > 12.0F) {
                    error = "--poly-sustain-level-db must be within -24..12 dB";
                    return false;
                }
                parsed.poly_sustain.level_db = value;
            }
            poly_sustain_option_seen = true;
            continue;
        }
        if (option == "--prime-bbd-mode") {
            if (argument >= arguments.size() ||
                !parse_prime_bbd_mode(arguments[argument++],
                                      parsed.prime_bbd_delay.mode)) {
                error = "--prime-bbd-mode requires classic or mod";
                return false;
            }
            prime_bbd_delay_option_seen = true;
            continue;
        }
        if (option == "--studio-pan-delay-tempo-sync" ||
            option == "--studio-pan-delay-spillover") {
            bool value = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], value)) {
                error = std::string(option) + " requires on or off";
                return false;
            }
            if (option == "--studio-pan-delay-tempo-sync") {
                parsed.studio_pan_delay.tempo_sync = value;
            } else {
                parsed.studio_pan_delay.spillover = value;
            }
            studio_pan_delay_option_seen = true;
            continue;
        }
        if (option == "--studio-pan-delay-bypass") {
            bool bypassed = false;
            if (argument >= arguments.size() ||
                !parse_bypass(arguments[argument++], bypassed)) {
                error = "--studio-pan-delay-bypass requires active or bypassed";
                return false;
            }
            parsed.studio_pan_delay.bypass = bypassed;
            studio_pan_delay_option_seen = true;
            continue;
        }
        if (option == "--studio-pan-delay-tap-division") {
            if (argument >= arguments.size() ||
                !parse_studio_delay_tap_division(
                    arguments[argument++],
                    parsed.studio_pan_delay.tap_division)) {
                error = "--studio-pan-delay-tap-division requires a supported division";
                return false;
            }
            studio_pan_delay_option_seen = true;
            continue;
        }
        if (option == "--studio-pan-delay-mod-mode") {
            if (argument >= arguments.size() ||
                !parse_studio_delay_mod_mode(
                    arguments[argument++], parsed.studio_pan_delay.mod_mode)) {
                error = "--studio-pan-delay-mod-mode requires sine, triangle, random, or triggered";
                return false;
            }
            studio_pan_delay_option_seen = true;
            continue;
        }
        if (option == "--studio-pan-delay-pan-mode") {
            if (argument >= arguments.size() ||
                !parse_studio_delay_pan_mode(
                    arguments[argument++], parsed.studio_pan_delay.pan_mode)) {
                error = "--studio-pan-delay-pan-mode requires sine, triangle, or envelope";
                return false;
            }
            studio_pan_delay_option_seen = true;
            continue;
        }
        if (option == "--studio-pan-delay-time-ms" ||
            option == "--studio-pan-delay-tempo-bpm" ||
            option == "--studio-pan-delay-feedback" ||
            option == "--studio-pan-delay-mix" ||
            option == "--studio-pan-delay-low-cut-hz" ||
            option == "--studio-pan-delay-high-cut-hz" ||
            option == "--studio-pan-delay-mod-rate-hz" ||
            option == "--studio-pan-delay-mod-depth-ms" ||
            option == "--studio-pan-delay-pan-rate-hz" ||
            option == "--studio-pan-delay-pan-depth") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--studio-pan-delay-time-ms") {
                if (value < 30.0F || value > 2000.0F) {
                    error = "--studio-pan-delay-time-ms must be within 30..2000 ms";
                    return false;
                }
                parsed.studio_pan_delay.delay_time_ms = value;
            } else if (option == "--studio-pan-delay-tempo-bpm") {
                if (value < 20.0F || value > 300.0F) {
                    error = "--studio-pan-delay-tempo-bpm must be within 20..300 BPM";
                    return false;
                }
                parsed.studio_pan_delay.tempo_bpm = value;
            } else if (option == "--studio-pan-delay-feedback") {
                if (value < 0.0F || value > 0.9F) {
                    error = "--studio-pan-delay-feedback must be within 0..0.9";
                    return false;
                }
                parsed.studio_pan_delay.feedback = value;
            } else if (option == "--studio-pan-delay-mix") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--studio-pan-delay-mix must be within 0..1";
                    return false;
                }
                parsed.studio_pan_delay.mix = value;
            } else if (option == "--studio-pan-delay-low-cut-hz") {
                if (value < 0.0F || value > 20000.0F) {
                    error = "--studio-pan-delay-low-cut-hz must be within 0..20000 Hz";
                    return false;
                }
                parsed.studio_pan_delay.low_cut_hz = value;
            } else if (option == "--studio-pan-delay-high-cut-hz") {
                if (value < 0.0F || value > 20000.0F) {
                    error = "--studio-pan-delay-high-cut-hz must be within 0..20000 Hz";
                    return false;
                }
                parsed.studio_pan_delay.high_cut_hz = value;
            } else if (option == "--studio-pan-delay-mod-rate-hz") {
                if (value < 0.05F || value > 10.0F) {
                    error = "--studio-pan-delay-mod-rate-hz must be within 0.05..10 Hz";
                    return false;
                }
                parsed.studio_pan_delay.mod_rate_hz = value;
            } else if (option == "--studio-pan-delay-mod-depth-ms") {
                if (value < 0.0F || value > 10.0F) {
                    error = "--studio-pan-delay-mod-depth-ms must be within 0..10 ms";
                    return false;
                }
                parsed.studio_pan_delay.mod_depth_ms = value;
            } else if (option == "--studio-pan-delay-pan-rate-hz") {
                if (value < 0.05F || value > 20.0F) {
                    error = "--studio-pan-delay-pan-rate-hz must be within 0.05..20 Hz";
                    return false;
                }
                parsed.studio_pan_delay.pan_rate_hz = value;
            } else {
                if (value < 0.0F || value > 1.0F) {
                    error = "--studio-pan-delay-pan-depth must be within 0..1";
                    return false;
                }
                parsed.studio_pan_delay.pan_depth = value;
            }
            studio_pan_delay_option_seen = true;
            continue;
        }
        if (option == "--prime-bbd-delay-ms" ||
            option == "--prime-bbd-feedback" ||
            option == "--prime-bbd-mix") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--prime-bbd-delay-ms") {
                if (value < 1.0F || value > 2000.0F) {
                    error = "--prime-bbd-delay-ms must be within 1..2000 ms";
                    return false;
                }
                parsed.prime_bbd_delay.delay_ms = value;
            } else if (option == "--prime-bbd-feedback") {
                if (value < 0.0F || value > 1.0F) {
                    error = "--prime-bbd-feedback must be within 0..1";
                    return false;
                }
                parsed.prime_bbd_delay.feedback = value;
            } else {
                if (value < 0.0F || value > 1.0F) {
                    error = "--prime-bbd-mix must be within 0..1";
                    return false;
                }
                parsed.prime_bbd_delay.mix = value;
            }
            prime_bbd_delay_option_seen = true;
            continue;
        }
        if (option == "--tesselator-direction") {
            if (argument >= arguments.size() ||
                !parse_tesselator_direction(
                    arguments[argument++], parsed.tesselator_delay.direction)) {
                error = "--tesselator-direction requires forward, reverse, or forward-reverse";
                return false;
            }
            tesselator_delay_option_seen = true;
            continue;
        }
        if (option == "--tesselator-boomerang") {
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++],
                               parsed.tesselator_delay.boomerang)) {
                error = "--tesselator-boomerang requires on or off";
                return false;
            }
            tesselator_delay_option_seen = true;
            continue;
        }
        if (option == "--tesselator-ramp") {
            if (argument >= arguments.size() ||
                !parse_tesselator_ramp(arguments[argument++],
                                       parsed.tesselator_delay.ramp)) {
                error = "--tesselator-ramp requires speed or pitch";
                return false;
            }
            tesselator_delay_option_seen = true;
            continue;
        }
        if (option == "--tesselator-operation") {
            if (argument >= arguments.size() ||
                !parse_tesselator_operation(arguments[argument++],
                                            parsed.tesselator_delay.operation)) {
                error = "--tesselator-operation requires normal, dry-kill, or mute-all";
                return false;
            }
            tesselator_delay_option_seen = true;
            continue;
        }
        if (option == "--tesselator-steps") {
            unsigned value = 0U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], value) ||
                value < 1U || value > 50U) {
                error = "--tesselator-steps must be within 1..50";
                return false;
            }
            parsed.tesselator_delay.steps = value;
            tesselator_delay_option_seen = true;
            continue;
        }
        if (option == "--tesselator-first-ms" ||
            option == "--tesselator-last-ms" ||
            option == "--tesselator-speed-percent" ||
            option == "--tesselator-pitch-semitones" ||
            option == "--tesselator-hp-filter-hz" ||
            option == "--tesselator-lp-filter-hz" ||
            option == "--tesselator-fx-level-db" ||
            option == "--tesselator-level-db" ||
            option == "--tesselator-transition-ms") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--tesselator-first-ms" ||
                option == "--tesselator-last-ms") {
                if (value < 20.0F || value > 2000.0F) {
                    error = std::string(option) + " must be within 20..2000 ms";
                    return false;
                }
                if (option == "--tesselator-first-ms") {
                    parsed.tesselator_delay.first_ms = value;
                } else {
                    parsed.tesselator_delay.last_ms = value;
                }
            } else if (option == "--tesselator-speed-percent") {
                if (value < 0.0F || value > 200.0F) {
                    error = "--tesselator-speed-percent must be within 0..200";
                    return false;
                }
                parsed.tesselator_delay.speed_percent = value;
            } else if (option == "--tesselator-pitch-semitones") {
                if (value < -12.0F || value > 12.0F) {
                    error = "--tesselator-pitch-semitones must be within -12..12";
                    return false;
                }
                parsed.tesselator_delay.pitch_semitones = value;
            } else if (option == "--tesselator-hp-filter-hz" ||
                       option == "--tesselator-lp-filter-hz") {
                if (value < 20.0F || value > 20000.0F) {
                    error = std::string(option) + " must be within 20..20000 Hz";
                    return false;
                }
                if (option == "--tesselator-hp-filter-hz") {
                    parsed.tesselator_delay.hp_filter_hz = value;
                } else {
                    parsed.tesselator_delay.lp_filter_hz = value;
                }
            } else if (option == "--tesselator-fx-level-db" ||
                       option == "--tesselator-level-db") {
                if (value < -60.0F || value > 12.0F) {
                    error = std::string(option) + " must be within -60..12 dB";
                    return false;
                }
                if (option == "--tesselator-fx-level-db") {
                    parsed.tesselator_delay.fx_level_db = value;
                } else {
                    parsed.tesselator_delay.level_db = value;
                }
            } else {
                if (value < 0.0F || value > 20.0F) {
                    error = "--tesselator-transition-ms must be within 0..20 ms";
                    return false;
                }
                parsed.tesselator_delay.transition_ms = value;
            }
            tesselator_delay_option_seen = true;
            continue;
        }
        if (option == "--prime-drum-accent-select") {
            if (argument >= arguments.size()) {
                error = "--prime-drum-accent-select requires kick, snare, hi-hat, tom, or crash";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "kick") {
                parsed.prime_drum_machine.accent_select =
                    effects::DrumMachineAccent::kick;
            } else if (value == "snare") {
                parsed.prime_drum_machine.accent_select =
                    effects::DrumMachineAccent::snare;
            } else if (value == "hi-hat") {
                parsed.prime_drum_machine.accent_select =
                    effects::DrumMachineAccent::hi_hat;
            } else if (value == "tom") {
                parsed.prime_drum_machine.accent_select =
                    effects::DrumMachineAccent::tom;
            } else if (value == "crash") {
                parsed.prime_drum_machine.accent_select =
                    effects::DrumMachineAccent::crash;
            } else {
                error = "--prime-drum-accent-select requires kick, snare, hi-hat, tom, or crash";
                return false;
            }
            prime_drum_machine_option_seen = true;
            continue;
        }
        if (option == "--prime-drum-one-shot" ||
            option == "--prime-drum-quantize") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = std::string(option) + " requires on or off";
                return false;
            }
            if (option == "--prime-drum-one-shot") {
                parsed.prime_drum_machine.accent_one_shot = enabled;
            } else {
                parsed.prime_drum_machine.accent_quantize = enabled;
            }
            prime_drum_machine_option_seen = true;
            continue;
        }
        if (option == "--prime-drum-accent-volume") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < 0.0F || value > 1.0F) {
                error = "--prime-drum-accent-volume must be within 0..1";
                return false;
            }
            parsed.prime_drum_machine.accent_volume = value;
            prime_drum_machine_option_seen = true;
            continue;
        }
        if (option == "--prime-drum-fill-mode") {
            if (argument >= arguments.size()) {
                error = "--prime-drum-fill-mode requires fixed, random, or round-robin";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "fixed") {
                parsed.prime_drum_machine.fill_select =
                    effects::DrumMachineFillSelect::fixed;
            } else if (value == "random") {
                parsed.prime_drum_machine.fill_select =
                    effects::DrumMachineFillSelect::random;
            } else if (value == "round-robin") {
                parsed.prime_drum_machine.fill_select =
                    effects::DrumMachineFillSelect::round_robin;
            } else {
                error = "--prime-drum-fill-mode requires fixed, random, or round-robin";
                return false;
            }
            prime_drum_machine_option_seen = true;
            continue;
        }
        if (option == "--prime-drum-next-pattern-mode") {
            if (argument >= arguments.size()) {
                error = "--prime-drum-next-pattern-mode requires bridge, fill, or fill-hold";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "bridge") {
                parsed.prime_drum_machine.next_pattern_mode =
                    effects::DrumMachineNextPatternMode::bridge;
            } else if (value == "fill") {
                parsed.prime_drum_machine.next_pattern_mode =
                    effects::DrumMachineNextPatternMode::fill;
            } else if (value == "fill-hold") {
                parsed.prime_drum_machine.next_pattern_mode =
                    effects::DrumMachineNextPatternMode::fill_hold;
            } else {
                error = "--prime-drum-next-pattern-mode requires bridge, fill, or fill-hold";
                return false;
            }
            prime_drum_machine_option_seen = true;
            continue;
        }
        if (option == "--prime-drum-fill-mask") {
            unsigned value = 0U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], value) || value > 0x0fU) {
                error = "--prime-drum-fill-mask must be within 0..15";
                return false;
            }
            parsed.prime_drum_machine.fill_enabled_mask =
                static_cast<std::uint8_t>(value);
            prime_drum_machine_option_seen = true;
            continue;
        }
        if (option == "--prime-drum-fixed-fill") {
            unsigned value = 0U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], value) ||
                value < 1U || value > 4U) {
                error = "--prime-drum-fixed-fill must be within 1..4";
                return false;
            }
            parsed.prime_drum_machine.fixed_fill_index =
                static_cast<std::uint8_t>(value - 1U);
            prime_drum_machine_option_seen = true;
            continue;
        }
        if (option == "--mono-guitar-synth-waveform") {
            if (argument >= arguments.size()) {
                error = "--mono-guitar-synth-waveform requires a waveform";
                return false;
            }
            const std::string_view waveform = arguments[argument++];
            using Waveform = tabletfx::effects::MonoGuitarSynthWaveform;
            if (waveform == "sine") {
                parsed.mono_guitar_synth.waveform = Waveform::Sine;
            } else if (waveform == "triangle") {
                parsed.mono_guitar_synth.waveform = Waveform::Triangle;
            } else if (waveform == "saw" || waveform == "sawtooth") {
                parsed.mono_guitar_synth.waveform = Waveform::Sawtooth;
            } else if (waveform == "square" || waveform == "pulse") {
                parsed.mono_guitar_synth.waveform = Waveform::Square;
            } else if (waveform == "pwm") {
                parsed.mono_guitar_synth.waveform =
                    Waveform::PulseWidthModulated;
            } else if (waveform == "organ") {
                parsed.mono_guitar_synth.waveform = Waveform::AdditiveOrgan;
            } else if (waveform == "fm-keys") {
                parsed.mono_guitar_synth.waveform = Waveform::FmKeys;
            } else if (waveform == "fm-bass") {
                parsed.mono_guitar_synth.waveform = Waveform::FmBass;
            } else if (waveform == "fm-bell") {
                parsed.mono_guitar_synth.waveform = Waveform::FmBell;
            } else if (waveform == "fm-four-operator") {
                parsed.mono_guitar_synth.waveform = Waveform::FmFourOperator;
            } else {
                error = "--mono-guitar-synth-waveform must be sine, triangle, "
                        "saw, pulse, square, pwm, organ, fm-keys, fm-bass, fm-bell, or fm-four-operator";
                return false;
            }
            synth_waveform_option_seen = true;
            continue;
        }
        if (option == "--mono-guitar-synth-fm-algorithm") {
            unsigned algorithm = 0U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], algorithm) ||
                algorithm < 1U || algorithm > 12U) {
                error = "--mono-guitar-synth-fm-algorithm must be within 1..12";
                return false;
            }
            parsed.mono_guitar_synth.fm_algorithm =
                static_cast<std::uint8_t>(algorithm - 1U);
            synth_fm_option_seen = true;
            continue;
        }
        if (option == "--mono-guitar-synth-fm-index" ||
            option == "--mono-guitar-synth-fm-op1-ratio" ||
            option == "--mono-guitar-synth-fm-op2-ratio" ||
            option == "--mono-guitar-synth-fm-op3-ratio" ||
            option == "--mono-guitar-synth-fm-op4-ratio" ||
            option == "--mono-guitar-synth-fm-op1-level" ||
            option == "--mono-guitar-synth-fm-op2-level" ||
            option == "--mono-guitar-synth-fm-op3-level" ||
            option == "--mono-guitar-synth-fm-op4-level" ||
            option == "--mono-guitar-synth-fm-op1-feedback" ||
            option == "--mono-guitar-synth-fm-op2-feedback" ||
            option == "--mono-guitar-synth-fm-op3-feedback" ||
            option == "--mono-guitar-synth-fm-op4-feedback") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--mono-guitar-synth-fm-index") {
                if (value < 0.0F || value > 4.0F) {
                    error = "--mono-guitar-synth-fm-index must be within 0..4";
                    return false;
                }
                parsed.mono_guitar_synth.fm_index = value;
            } else {
                std::size_t operator_index = 0U;
                const std::array<std::string_view, 4U> suffixes{
                    "op1-", "op2-", "op3-", "op4-"};
                for (std::size_t index = 0U; index < suffixes.size(); ++index) {
                    if (option.find(suffixes[index]) != std::string_view::npos) {
                        operator_index = index;
                        break;
                    }
                }
                if (option.ends_with("-ratio")) {
                    if (value < 0.25F || value > 8.0F) {
                        error = std::string(option) + " must be within 0.25..8";
                        return false;
                    }
                    parsed.mono_guitar_synth.fm_operator_ratios[operator_index] = value;
                } else if (option.ends_with("-level")) {
                    if (value < 0.0F || value > 1.0F) {
                        error = std::string(option) + " must be within 0..1";
                        return false;
                    }
                    parsed.mono_guitar_synth.fm_operator_levels[operator_index] = value;
                } else {
                    if (value < 0.0F || value > 0.75F) {
                        error = std::string(option) + " must be within 0..0.75";
                        return false;
                    }
                    parsed.mono_guitar_synth.fm_operator_feedback[operator_index] = value;
                }
            }
            synth_fm_option_seen = true;
            continue;
        }
        if (option == "--mono-guitar-synth-arpeggiator") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--mono-guitar-synth-arpeggiator requires on or off";
                return false;
            }
            parsed.mono_guitar_synth.arpeggiator_enabled = enabled;
            arpeggiator_option_seen = true;
            continue;
        }
        if (option == "--lightspeed-drive" ||
            option == "--lightspeed-freq" ||
            option == "--lightspeed-loudness-db" ||
            option == "--lightspeed-smoothing-ms") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            const EffectParameterDescriptor* descriptor = nullptr;
            float* target = nullptr;
            if (option == "--lightspeed-drive") {
                descriptor = &kGreerLightspeedParameterDescriptors[0U];
                target = &parsed.greer_lightspeed.drive;
            } else if (option == "--lightspeed-freq") {
                descriptor = &kGreerLightspeedParameterDescriptors[1U];
                target = &parsed.greer_lightspeed.freq;
            } else if (option == "--lightspeed-loudness-db") {
                descriptor = &kGreerLightspeedParameterDescriptors[2U];
                target = &parsed.greer_lightspeed.loudness_db;
            } else {
                descriptor = &kGreerLightspeedParameterDescriptors[3U];
                target = &parsed.greer_lightspeed.smoothing_ms;
            }
            if (value < descriptor->minimum || value > descriptor->maximum) {
                error = std::string(option) + " is outside its project-authored range";
                return false;
            }
            *target = value;
            greer_lightspeed_option_seen = true;
            continue;
        }
        if (option == "--noise-reducer-frequency") {
            if (argument >= arguments.size()) {
                error = "--noise-reducer-frequency requires 50 or 60";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "50") {
                parsed.adaptive_noise_reducer.line_frequency =
                    ACLineFrequency::Hz50;
            } else if (value == "60") {
                parsed.adaptive_noise_reducer.line_frequency =
                    ACLineFrequency::Hz60;
            } else {
                error = "--noise-reducer-frequency requires 50 or 60";
                return false;
            }
            adaptive_noise_reducer_option_seen = true;
            continue;
        }
        if (option == "--noise-reducer-strength" ||
            option == "--noise-reducer-learn-below-dbfs" ||
            option == "--noise-reducer-quiet-hold-ms") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            std::size_t descriptor_index = 0U;
            float* target = nullptr;
            if (option == "--noise-reducer-strength") {
                descriptor_index = 1U;
                target = &parsed.adaptive_noise_reducer.strength_percent;
            } else if (option == "--noise-reducer-learn-below-dbfs") {
                descriptor_index = 2U;
                target = &parsed.adaptive_noise_reducer.learn_below_dbfs;
            } else {
                descriptor_index = 3U;
                target = &parsed.adaptive_noise_reducer.quiet_hold_ms;
            }
            const auto& descriptor =
                kAdaptiveNoiseReducerParameterDescriptors[descriptor_index];
            if (value < descriptor.minimum || value > descriptor.maximum) {
                error = std::string(option) +
                        " is outside its project-authored range";
                return false;
            }
            *target = value;
            adaptive_noise_reducer_option_seen = true;
            continue;
        }
        if (option == "--fractal-chromatic-formant-correction") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--fractal-chromatic-formant-correction requires on or off";
                return false;
            }
            parsed.fractal_chromatic_pitch.formant_correction_enabled = enabled;
            fractal_chromatic_pitch_option_seen = true;
            continue;
        }
        if (option == "--fractal-chromatic-profile") {
            if (argument >= arguments.size()) {
                error = "--fractal-chromatic-profile requires eco, balanced, or high-quality";
                return false;
            }
            const std::string_view profile = arguments[argument++];
            if (profile == "eco") {
                parsed.fractal_chromatic_pitch.profile =
                    PolyPitchShifterProfile::EcoV1;
            } else if (profile == "balanced") {
                parsed.fractal_chromatic_pitch.profile =
                    PolyPitchShifterProfile::BalancedV1;
            } else if (profile == "high-quality") {
                parsed.fractal_chromatic_pitch.profile =
                    PolyPitchShifterProfile::HighQualityV1;
            } else {
                error = "--fractal-chromatic-profile requires eco, balanced, or high-quality";
                return false;
            }
            fractal_chromatic_pitch_option_seen = true;
            continue;
        }
        if (option == "--fractal-chromatic-bypass-mode") {
            if (argument >= arguments.size()) {
                error = "--fractal-chromatic-bypass-mode requires thru or mute-fx-in";
                return false;
            }
            const std::string_view mode = arguments[argument++];
            if (mode == "thru") {
                parsed.fractal_chromatic_pitch.bypass_mode =
                    FractalChromaticPitchBypassMode::Thru;
            } else if (mode == "mute-fx-in") {
                parsed.fractal_chromatic_pitch.bypass_mode =
                    FractalChromaticPitchBypassMode::MuteFxIn;
            } else {
                error = "--fractal-chromatic-bypass-mode requires thru or mute-fx-in";
                return false;
            }
            fractal_chromatic_pitch_option_seen = true;
            continue;
        }
        if (option == "--fractal-chromatic-pitch-bypassed") {
            bool bypassed = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], bypassed)) {
                error = "--fractal-chromatic-pitch-bypassed requires on or off";
                return false;
            }
            parsed.fractal_chromatic_pitch_bypassed = bypassed;
            fractal_chromatic_pitch_option_seen = true;
            continue;
        }
        if (option == "--fractal-chromatic-kill-dry") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--fractal-chromatic-kill-dry requires on or off";
                return false;
            }
            parsed.fractal_chromatic_pitch.kill_dry = enabled;
            fractal_chromatic_pitch_option_seen = true;
            continue;
        }
        if (option == "--fractal-chromatic-global-mix") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--fractal-chromatic-global-mix requires on or off";
                return false;
            }
            parsed.fractal_chromatic_pitch.global_mix_enabled = enabled;
            fractal_chromatic_pitch_option_seen = true;
            continue;
        }
        if (option == "--fractal-chromatic-voice-mix") {
            unsigned voice = 0U;
            float value = 0.0F;
            if (argument + 1U >= arguments.size() ||
                !parse_unsigned(arguments[argument++], voice) ||
                !parse_float(arguments[argument++], value)) {
                error = "--fractal-chromatic-voice-mix requires a voice 1..4 and mix 0..1";
                return false;
            }
            if (voice < 1U || voice > 4U) {
                error = "--fractal-chromatic-voice-mix voice must be within 1..4";
                return false;
            }
            if (value < 0.0F || value > 1.0F) {
                error = "--fractal-chromatic-voice-mix must be within 0..1";
                return false;
            }
            parsed.fractal_chromatic_pitch.voices[voice - 1U].mix = value;
            fractal_chromatic_pitch_option_seen = true;
            continue;
        }
        if (option == "--fractal-chromatic-low-cut-hz" ||
            option == "--fractal-chromatic-high-cut-hz" ||
            option == "--fractal-chromatic-formant-shift-semitones" ||
            option == "--fractal-chromatic-input-gain-db" ||
            option == "--fractal-chromatic-balance-percent" ||
            option == "--fractal-chromatic-block-level-db" ||
            option == "--fractal-chromatic-global-mix-offset-pp") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            if (option == "--fractal-chromatic-formant-shift-semitones") {
                if (value < -12.0F || value > 12.0F) {
                    error = std::string(option) +
                            " must be within -12..12 semitones";
                    return false;
                }
                parsed.fractal_chromatic_pitch.formant_shift_semitones = value;
                fractal_chromatic_pitch_option_seen = true;
                continue;
            }
            if (option == "--fractal-chromatic-input-gain-db") {
                if (value < -24.0F || value > 12.0F) {
                    error = std::string(option) +
                            " must be within the project-authored -24..12 dB range";
                    return false;
                }
                parsed.fractal_chromatic_pitch.input_gain_db = value;
                fractal_chromatic_pitch_option_seen = true;
                continue;
            }
            if (option == "--fractal-chromatic-balance-percent") {
                if (value < -100.0F || value > 100.0F) {
                    error = std::string(option) +
                            " must be within the project-authored -100..100% range";
                    return false;
                }
                parsed.fractal_chromatic_pitch.balance_percent = value;
                fractal_chromatic_pitch_option_seen = true;
                continue;
            }
            if (option == "--fractal-chromatic-block-level-db") {
                if (value < -24.0F || value > 12.0F) {
                    error = std::string(option) +
                            " must be within the project-authored -24..12 dB range";
                    return false;
                }
                parsed.fractal_chromatic_pitch.block_level_db = value;
                fractal_chromatic_pitch_option_seen = true;
                continue;
            }
            if (option == "--fractal-chromatic-global-mix-offset-pp") {
                if (value < -50.0F || value > 50.0F) {
                    error = std::string(option) +
                            " must be within the project-authored -50..50 pp range";
                    return false;
                }
                parsed.fractal_chromatic_pitch
                    .global_mix_offset_percentage_points = value;
                fractal_chromatic_pitch_option_seen = true;
                continue;
            }
            if (value < 0.0F || value > 20000.0F) {
                error = std::string(option) +
                    " must be within 0..20000 Hz (0 bypasses the filter)";
                return false;
            }
            if (option == "--fractal-chromatic-low-cut-hz") {
                parsed.fractal_chromatic_pitch.low_cut_hz = value;
            } else {
                parsed.fractal_chromatic_pitch.high_cut_hz = value;
            }
            fractal_chromatic_pitch_option_seen = true;
            continue;
        }
        if (option == "--poly-pitch-target-semitones" ||
            option == "--poly-pitch-position" ||
            option == "--poly-pitch-mix" ||
            option == "--poly-pitch-level-db") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            float* target = nullptr;
            float minimum = 0.0F;
            float maximum = 1.0F;
            if (option == "--poly-pitch-target-semitones") {
                target = &parsed.poly_pitch_shifter.target_semitones;
                minimum = -24.0F;
                maximum = 24.0F;
            } else if (option == "--poly-pitch-position") {
                target = &parsed.poly_pitch_shifter.expression_position;
            } else if (option == "--poly-pitch-mix") {
                target = &parsed.poly_pitch_shifter.mix;
            } else {
                target = &parsed.poly_pitch_shifter.level_db;
                minimum = -24.0F;
                maximum = 12.0F;
            }
            if (value < minimum || value > maximum) {
                error = std::string(option) + " must be within " +
                        std::to_string(minimum) + ".." +
                        std::to_string(maximum);
                return false;
            }
            *target = value;
            poly_pitch_shifter_option_seen = true;
            continue;
        }
        if (option == "--flanger-lfo-quantize-steps") {
            unsigned steps = 0U;
            if (argument >= arguments.size() ||
                !parse_unsigned(arguments[argument++], steps) ||
                (steps != 0U && (steps < 2U || steps > 16U))) {
                error = "--flanger-lfo-quantize-steps requires 0 or 2..16";
                return false;
            }
            parsed.flanger.lfo_quantize_steps =
                static_cast<std::uint8_t>(steps);
            flanger_lfo_quantize_option_seen = true;
            continue;
        }
        if (option == "--flanger-lfo-high-cut-hz") {
            float frequency_hz = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], frequency_hz) ||
                !std::isfinite(frequency_hz) || frequency_hz < 1.0F ||
                frequency_hz > 50.0F) {
                error = "--flanger-lfo-high-cut-hz must be within 1..50";
                return false;
            }
            parsed.flanger.lfo_high_cut_hz = frequency_hz;
            flanger_lfo_high_cut_option_seen = true;
            continue;
        }
        if (option == "--flanger-lfo-waveform") {
            if (argument >= arguments.size()) {
                error = "--flanger-lfo-waveform requires sine, square, triangle, saw-up, saw-down, or random";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "sine") {
                parsed.flanger.lfo_waveform = FlangerLfoWaveform::Sine;
            } else if (value == "square") {
                parsed.flanger.lfo_waveform = FlangerLfoWaveform::Square;
            } else if (value == "triangle") {
                parsed.flanger.lfo_waveform = FlangerLfoWaveform::Triangle;
            } else if (value == "saw-up") {
                parsed.flanger.lfo_waveform = FlangerLfoWaveform::SawUp;
            } else if (value == "saw-down") {
                parsed.flanger.lfo_waveform = FlangerLfoWaveform::SawDown;
            } else if (value == "random") {
                parsed.flanger.lfo_waveform = FlangerLfoWaveform::Random;
            } else {
                error = "--flanger-lfo-waveform requires sine, square, triangle, saw-up, saw-down, or random";
                return false;
            }
            flanger_lfo_waveform_option_seen = true;
            continue;
        }
        if (option == "--manual-thru-zero-flanger-mode") {
            if (argument >= arguments.size()) {
                error = "--manual-thru-zero-flanger-mode requires off, auto, or manual";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "off") {
                parsed.manual_thru_zero_flanger.mode = ThruZeroMode::Off;
            } else if (value == "auto") {
                parsed.manual_thru_zero_flanger.mode = ThruZeroMode::Auto;
            } else if (value == "manual") {
                parsed.manual_thru_zero_flanger.mode = ThruZeroMode::Manual;
            } else {
                error = "--manual-thru-zero-flanger-mode requires off, auto, or manual";
                return false;
            }
            manual_thru_zero_flanger_option_seen = true;
            continue;
        }
        if (option == "--manual-thru-zero-flanger-lfo-waveform") {
            if (argument >= arguments.size()) {
                error = "--manual-thru-zero-flanger-lfo-waveform requires sine, triangle, or square";
                return false;
            }
            const std::string_view value = arguments[argument++];
            if (value == "sine") {
                parsed.manual_thru_zero_flanger.lfo_waveform =
                    ThruZeroLfoWaveform::Sine;
            } else if (value == "triangle") {
                parsed.manual_thru_zero_flanger.lfo_waveform =
                    ThruZeroLfoWaveform::Triangle;
            } else if (value == "square") {
                parsed.manual_thru_zero_flanger.lfo_waveform =
                    ThruZeroLfoWaveform::Square;
            } else {
                error = "--manual-thru-zero-flanger-lfo-waveform requires sine, triangle, or square";
                return false;
            }
            manual_thru_zero_flanger_option_seen = true;
            continue;
        }
        if (option == "--manual-thru-zero-flanger-lfo-high-cut-hz") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value) ||
                value < 1.0F || value > 50.0F) {
                error = "--manual-thru-zero-flanger-lfo-high-cut-hz must be within 1..50 Hz";
                return false;
            }
            parsed.manual_thru_zero_flanger.lfo_high_cut_hz = value;
            manual_thru_zero_flanger_option_seen = true;
            continue;
        }
        if (option == "--manual-thru-zero-flanger-tempo-sync") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--manual-thru-zero-flanger-tempo-sync requires on or off";
                return false;
            }
            parsed.manual_thru_zero_flanger.tempo_sync = enabled;
            manual_thru_zero_flanger_option_seen = true;
            continue;
        }
        if (option == "--manual-thru-zero-flanger-lfo1-sync") {
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++],
                    parsed.manual_thru_zero_flanger.lfo1_sync)) {
                error = "--manual-thru-zero-flanger-lfo1-sync requires on or off";
                return false;
            }
            manual_thru_zero_flanger_option_seen = true;
            continue;
        }
        if (option == "--manual-thru-zero-flanger-tempo-bpm" ||
            option == "--manual-thru-zero-flanger-lfo-rate-hz") {
            float value = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], value)) {
                error = std::string(option) + " requires a finite numeric value";
                return false;
            }
            const bool tempo =
                option == "--manual-thru-zero-flanger-tempo-bpm";
            if (tempo && (value < 20.0F || value > 300.0F)) {
                error = "--manual-thru-zero-flanger-tempo-bpm must be within 20..300 BPM";
                return false;
            }
            if (!tempo && (value < 0.05F || value > 8.0F)) {
                error = "--manual-thru-zero-flanger-lfo-rate-hz must be within 0.05..8 Hz";
                return false;
            }
            if (tempo) {
                parsed.manual_thru_zero_flanger.tempo_bpm = value;
            } else {
                parsed.manual_thru_zero_flanger.lfo_rate_hz = value;
            }
            manual_thru_zero_flanger_option_seen = true;
            continue;
        }
        if (option == "--manual-thru-zero-flanger-tap-division") {
            if (argument >= arguments.size() ||
                !parse_delay_division(arguments[argument++],
                                      parsed.manual_thru_zero_flanger.tap_division)) {
                error = "--manual-thru-zero-flanger-tap-division requires a supported note division";
                return false;
            }
            manual_thru_zero_flanger_option_seen = true;
            continue;
        }
        if (option == "--guitar-eq-layout") {
            if (argument >= arguments.size() ||
                !parse_guitar_eq_layout(arguments[argument++],
                                        parsed.guitar_graphic_eq.layout)) {
                error = "--guitar-eq-layout requires 5, 7, or 10";
                return false;
            }
            guitar_eq_option_seen = true;
            continue;
        }
        if (option == "--guitar-eq-q-mode") {
            if (argument >= arguments.size() ||
                !parse_guitar_eq_q_mode(arguments[argument++],
                                        parsed.guitar_graphic_eq.bandwidth_mode)) {
                error = "--guitar-eq-q-mode requires constant or variable";
                return false;
            }
            guitar_eq_option_seen = true;
            continue;
        }
        if (option == "--guitar-eq-outer-bands") {
            if (argument >= arguments.size() ||
                !parse_guitar_eq_outer_band_mode(
                    arguments[argument++],
                    parsed.guitar_graphic_eq.outer_band_mode)) {
                error = "--guitar-eq-outer-bands requires peak or shelf";
                return false;
            }
            guitar_eq_option_seen = true;
            continue;
        }
        if (option == "--guitar-eq-master-q") {
            float master_q = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], master_q) ||
                master_q < GuitarGraphicEQ::kMinimumMasterQ ||
                master_q > GuitarGraphicEQ::kMaximumMasterQ) {
                error = "--guitar-eq-master-q requires a value from 0.25 to 4";
                return false;
            }
            parsed.guitar_graphic_eq.master_q = master_q;
            guitar_eq_option_seen = true;
            continue;
        }
        if (option == "--guitar-eq-band") {
            if (arguments.size() - argument < 2U) {
                error = "--guitar-eq-band requires band number and gain in dB";
                return false;
            }
            std::size_t band = 0U;
            float gain_db = 0.0F;
            const bool valid_band =
                parse_guitar_eq_band_index(arguments[argument++], band);
            const bool valid_gain = parse_float(arguments[argument++], gain_db) &&
                gain_db >= GuitarGraphicEQ::kMinimumGainDb &&
                gain_db <= GuitarGraphicEQ::kMaximumGainDb;
            if (!valid_band || !valid_gain) {
                error = "invalid guitar EQ band; use index 1–10 and gain -12..12 dB";
                return false;
            }
            parsed.guitar_graphic_eq.band_gains_db[band] = gain_db;
            guitar_eq_band_seen[band] = true;
            guitar_eq_option_seen = true;
            continue;
        }
        if (option == "--five-band-eq-band-enabled") {
            if (arguments.size() - argument < 2U) {
                error = "--five-band-eq-band-enabled requires band 1–5 and on or off";
                return false;
            }
            std::size_t band = 0U;
            bool enabled = false;
            if (!parse_band_index(arguments[argument++], band) ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--five-band-eq-band-enabled requires band 1–5 and on or off";
                return false;
            }
            parsed.five_band_parametric_eq.bands[band].enabled = enabled;
            five_band_eq_option_seen = true;
            continue;
        }
        if (option == "--output-eq-bypass") {
            bool bypassed = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], bypassed)) {
                error = "--output-eq-bypass requires on or off";
                return false;
            }
            parsed.output_eq.bypass = bypassed;
            master_bypass_explicit = true;
            continue;
        }
        if (option == "--prime-rig-width") {
            float width_percent = 0.0F;
            if (argument >= arguments.size() ||
                !parse_float(arguments[argument++], width_percent) ||
                width_percent < PrimeRigWidth::kMinimumPercent ||
                width_percent > PrimeRigWidth::kMaximumPercent) {
                error = "--prime-rig-width requires a percentage from 0 to 100";
                return false;
            }
            parsed.prime_rig_width_percent = width_percent;
            continue;
        }
        if (option == "--output-eq-band") {
            if (arguments.size() - argument < 7U) {
                error = "--output-eq-band requires index, type, assignment, gain, frequency, Q, and bypass";
                return false;
            }

            std::size_t band_index = 0U;
            XR1GlobalEQBand band;
            const bool valid_index =
                parse_band_index(arguments[argument++], band_index);
            const bool valid_filter =
                parse_type(arguments[argument++], band.type);
            const bool valid_assignment_value =
                parse_assignment(arguments[argument++], band.assign);
            const bool valid_gain = parse_float(arguments[argument++], band.gain_db) &&
                band.gain_db >= XR1GlobalEQ::kMinimumGainDb &&
                band.gain_db <= XR1GlobalEQ::kMaximumGainDb;
            const bool valid_frequency =
                parse_float(arguments[argument++], band.frequency_hz) &&
                band.frequency_hz >= XR1GlobalEQ::kMinimumFrequencyHz &&
                band.frequency_hz <= XR1GlobalEQ::kMaximumFrequencyHz;
            const bool valid_q = parse_float(arguments[argument++], band.q) &&
                band.q >= XR1GlobalEQ::kMinimumQ &&
                band.q <= XR1GlobalEQ::kMaximumQ;
            const bool valid_bypass =
                parse_bypass(arguments[argument++], band.bypass);
            if (!valid_index || !valid_filter || !valid_assignment_value ||
                !valid_gain || !valid_frequency || !valid_q || !valid_bypass) {
                error = "invalid output EQ band; check index 1–5, type, assignment, and ranges";
                return false;
            }

            parsed.output_eq.bands[band_index] = band;
            has_active_band = has_active_band || !band.bypass;
            continue;
        }

        error = "unsupported option: " + std::string(option);
        return false;
    }

    if (has_active_band && !master_bypass_explicit) {
        parsed.output_eq.bypass = false;
    }
    if (parsed.fractal_diatonic_external_guide &&
        !fractal_diatonic_learn_option_seen) {
        parsed.fractal_diatonic_harmonizer.learn = true;
    }
    if (arpeggiator_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::mono_guitar_synth) {
        error = "--mono-guitar-synth-arpeggiator requires --effect mono-guitar-synth";
        return false;
    }
    if (synth_waveform_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::mono_guitar_synth) {
        error = "--mono-guitar-synth-waveform requires "
                "--effect mono-guitar-synth";
        return false;
    }
    if (synth_fm_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::mono_guitar_synth) {
        error = "Mono Guitar Synth FM options require --effect mono-guitar-synth";
        return false;
    }
    if (grunt_boost_option_seen &&
        parsed.selected_effect !=
            WasapiLiveEffectId::grunt_boost_project_authored) {
        error = "Grunt Boost gain requires "
                "--effect grunt-boost-project-authored";
        return false;
    }
    if (treble_booster_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::treble_booster) {
        error = "Treble Booster options require --effect treble-booster";
        return false;
    }
    if (reel_distorted_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::reel_distorted) {
        error = "Reel Distorted options require --effect reel-distorted";
        return false;
    }
    if (brit_viceroy_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::brit_viceroy) {
        error = "Brit Viceroy options require --effect brit-viceroy";
        return false;
    }
    if (bass_attack_softener_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::bass_attack_softener) {
        error = "Bass Attack Softener options require --effect bass-attack-softener";
        return false;
    }
    if (pick_burst_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::pick_burst) {
        error = "Pick Burst options require --effect pick-burst";
        return false;
    }
    if (guitar_eq_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::guitar_graphic_eq) {
        error = "guitar EQ options require --effect guitar-graphic-eq";
        return false;
    }
    if (shelf_tilt_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::shelf_tilt_eq) {
        error = "Shelf/Tilt EQ options require --effect shelf-tilt-eq";
        return false;
    }
    if (rotary_speaker_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::rotary_speaker) {
        error = "Rotary Speaker Tone requires --effect rotary-speaker";
        return false;
    }
    if (parsed.selected_effect == WasapiLiveEffectId::shelf_tilt_eq) {
        if (parsed.shelf_tilt_eq.mode == ShelfTiltMode::ToneTilt) {
            if (shelf_tilt_frequency_seen &&
                parsed.shelf_tilt_eq.frequency_hz !=
                    ShelfTiltEQ::kToneTiltPivotHz) {
                error = "Tone Tilt has a fixed 1000 Hz pivot";
                return false;
            }
            parsed.shelf_tilt_eq.frequency_hz =
                ShelfTiltEQ::kToneTiltPivotHz;
            if (parsed.shelf_tilt_eq.gain_db <
                    ShelfTiltEQ::kToneTiltMinimumGainDb ||
                parsed.shelf_tilt_eq.gain_db >
                    ShelfTiltEQ::kToneTiltMaximumGainDb) {
                error = "Tone Tilt gain must be within -6..6 dB";
                return false;
            }
        } else if (parsed.shelf_tilt_eq.gain_db <
                       ShelfTiltEQ::kMinimumGainDb ||
                   parsed.shelf_tilt_eq.gain_db >
                       ShelfTiltEQ::kMaximumGainDb) {
            error = "Shelf/Tilt EQ gain must be within -12..12 dB";
            return false;
        }
    }
    if (adt_spread_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::adt_spread) {
        error = "ADT Spread options require --effect adt-spread";
        return false;
    }
    if (three_band_drive_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::three_band_drive) {
        error = "Three-Band Drive controls require --effect three-band-drive";
        return false;
    }
    if (parsed.selected_effect == WasapiLiveEffectId::three_band_drive &&
        parsed.three_band_drive.mid_high_crossover_hz <
            parsed.three_band_drive.low_mid_crossover_hz + 100.0F) {
        error = "Three-Band Drive mid/high crossover must be at least 100 Hz above low/mid";
        return false;
    }
    if (greer_lightspeed_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::greer_lightspeed) {
        error = "Lightspeed options require --effect greer-lightspeed";
        return false;
    }
    if (adaptive_noise_reducer_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::adaptive_noise_reducer) {
        error = "noise reducer options require --effect adaptive-noise-reducer";
        return false;
    }
    if (fractal_chromatic_pitch_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::fractal_chromatic_pitch) {
        error = "Fractal Chromatic Pitch controls require "
                "--effect fractal-chromatic-pitch";
        return false;
    }
    if (poly_pitch_shifter_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::poly_pitch_shifter) {
        error = "Poly Pitch Shifter controls require --effect poly-pitch-shifter";
        return false;
    }
    if (parsed.selected_effect == WasapiLiveEffectId::convolution_reverb) {
        if (!convolution_ir_option_seen) {
            error = "Convolution Reverb requires --convolution-ir PATH";
            return false;
        }
    } else if (convolution_ir_option_seen) {
        error = "--convolution-ir requires --effect convolution-reverb";
        return false;
    }
    if (parsed.selected_effect == WasapiLiveEffectId::nam_amp &&
        !nam_model_option_seen) {
        error = "NAM Amp requires --nam-model PATH";
        return false;
    }
    if (nam_model_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::nam_amp) {
        error = "--nam-model requires --effect nam-amp";
        return false;
    }
    if (nam_input_compensation_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::nam_amp) {
        error = "--nam-input-compensation-db requires --effect nam-amp";
        return false;
    }
    if (manual_thru_zero_flanger_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::manual_thru_zero_flanger) {
        error = "Manual Through-Zero Flanger controls require "
                "--effect manual-thru-zero-flanger";
        return false;
    }
    if (flanger_lfo_quantize_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::flanger) {
        error = "Flanger LFO Quantize requires --effect flanger";
        return false;
    }
    if (flanger_lfo_high_cut_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::flanger) {
        error = "Flanger LFO High Cut requires --effect flanger";
        return false;
    }
    if (flanger_lfo_waveform_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::flanger) {
        error = "Flanger LFO waveform requires --effect flanger";
        return false;
    }
    if (five_band_eq_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::five_band_parametric_eq) {
        error = "Five-band EQ band controls require "
                "--effect five-band-parametric-eq";
        return false;
    }
    if (prime_drum_machine_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::prime_drum_machine &&
        parsed.selected_effect !=
            WasapiLiveEffectId::prime_drum_machine_count_in) {
        error = "Prime Drum Machine controls require "
                "--effect prime-drum-machine or prime-drum-machine-count-in";
        return false;
    }
    if (plate_reverb_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::plate_reverb) {
        error = "Plate Reverb controls require --effect plate-reverb";
        return false;
    }
    if (room_reverb_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::room_reverb) {
        error = "Room Reverb controls require --effect room-reverb";
        return false;
    }
    if (hall_reverb_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::hall_reverb) {
        error = "Hall Reverb controls require --effect hall-reverb";
        return false;
    }
    if (spring_reverb_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::spring_reverb) {
        error = "Spring Reverb controls require --effect spring-reverb";
        return false;
    }
    if (four_band_resonator_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::four_band_resonator) {
        error = "Four-band Resonator controls require "
                "--effect four-band-resonator";
        return false;
    }
    if (multi_delay_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::multi_delay) {
        error = "Multi-Delay controls require --effect multi-delay";
        return false;
    }
    if (standard_delay_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::delay) {
        error = "Standard Delay controls require --effect delay";
        return false;
    }
    if (plex_delay_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::plex_delay) {
        error = "Plex Delay controls require --effect plex-delay";
        return false;
    }
    if (rhythm_tap_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::rhythm_tap_delay) {
        error = "Rhythm Tap controls require --effect rhythm-tap-delay";
        return false;
    }
    if (chorus_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::chorus) {
        error = "Chorus controls require --effect chorus";
        return false;
    }
    if (lfo1_rate_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::chorus &&
        parsed.selected_effect !=
            WasapiLiveEffectId::manual_thru_zero_flanger) {
        error = "LFO1 rate requires --effect chorus or "
                "--effect manual-thru-zero-flanger";
        return false;
    }
    if (step_tremolo_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::step_tremolo) {
        error = "Step Tremolo controls require --effect step-tremolo";
        return false;
    }
    if (pitch_sequence_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::pitch_sequence) {
        error = "Pitch Sequence controls require --effect pitch-sequence";
        return false;
    }
    if (stereo_harmonic_tremolo_option_seen &&
        parsed.selected_effect !=
            WasapiLiveEffectId::stereo_harmonic_tremolo) {
        error = "Stereo Harmonic Tremolo controls require --effect stereo-harmonic-tremolo";
        return false;
    }
    if (mice_distortion_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::mice_distortion) {
        error = "Mice Distortion controls require --effect mice-distortion";
        return false;
    }
    if (tone_master_tube_bias_tremolo_option_seen &&
        parsed.selected_effect !=
            WasapiLiveEffectId::tone_master_tube_bias_tremolo) {
        error = "Tube Bias Tremolo controls require --effect tone-master-tube-bias-tremolo";
        return false;
    }
    if (stadium_feedbacker_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::stadium_feedbacker) {
        error = "Feedbacker controls require --effect stadium-feedbacker";
        return false;
    }
    if (barber_pole_phaser_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::barber_pole_phaser) {
        error = "Barber Pole Phaser controls require --effect barber-pole-phaser";
        return false;
    }
    if (xr1_wow_flutter_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::xr1_wow_flutter) {
        error = "Wow Flutter controls require --effect xr1-wow-flutter";
        return false;
    }
    if (tesselator_delay_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::tesselator_delay) {
        error = "Tesselator controls require --effect tesselator-delay";
        return false;
    }
    if (poly_sustain_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::poly_sustain) {
        error = "Poly Sustain controls require --effect poly-sustain";
        return false;
    }
    if (prime_bbd_delay_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::prime_bbd_delay) {
        error = "Prime BBD Delay controls require --effect prime-bbd-delay";
        return false;
    }
    if (studio_pan_delay_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::studio_pan_delay) {
        error = "Studio Pan Delay controls require --effect studio-pan-delay";
        return false;
    }
    if (phrase_looper_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::phrase_looper) {
        error = "Phrase Looper cutoff options require --effect phrase-looper";
        return false;
    }
    if (glooper_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::glooper) {
        error = "Glooper pitch options require --effect glooper";
        return false;
    }
    if (shuffling_looper_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::shuffling_looper) {
        error = "Shuffling Looper controls require --effect shuffling-looper";
        return false;
    }
    if (parsed.phrase_looper.half_speed &&
        parsed.phrase_looper.double_speed) {
        error = "Phrase Looper half-speed and double-speed options are mutually exclusive";
        return false;
    }
    if ((phrase_looper_load_slot_seen || phrase_looper_save_slot_seen ||
         phrase_looper_layer_slot_seen ||
         phrase_looper_slot_directory_seen) &&
        parsed.selected_effect != WasapiLiveEffectId::phrase_looper) {
        error = "Phrase Looper slot options require --effect phrase-looper";
        return false;
    }
    if (phrase_looper_slot_directory_seen &&
        !phrase_looper_load_slot_seen && !phrase_looper_save_slot_seen &&
        !phrase_looper_layer_slot_seen) {
        error = "--phrase-looper-slot-directory requires a load, layer, or save slot";
        return false;
    }
    if (formant_filter_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::formant_filter) {
        error = "Formant Filter expression controls require --effect formant-filter";
        return false;
    }
    if (stereo_filter_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::stereo_filter) {
        error = "Stereo Filter options require --effect stereo-filter";
        return false;
    }
    if (compressor_sidechain_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::compressor) {
        error = "Compressor sidechain controls require --effect compressor";
        return false;
    }
    if (pedal_compressor_sidechain_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::pedal_compressor) {
        error = "Pedal Compressor sidechain routing requires --effect pedal-compressor";
        return false;
    }
    if (optical_compressor_sidechain_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::optical_compressor) {
        error = "Optical Compressor sidechain routing requires --effect optical-compressor";
        return false;
    }
    if (fet_compressor_sidechain_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::fet_compressor) {
        error = "FET Compressor sidechain routing requires --effect fet-compressor";
        return false;
    }
    if (multiband_compressor_sidechain_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::multiband_compressor) {
        error = "Multiband Compressor sidechain routing requires --effect multiband-compressor";
        return false;
    }
    if (multiband_compressor_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::multiband_compressor) {
        error = "Multiband Compressor band controls require --effect multiband-compressor";
        return false;
    }
    if (gate_expander_sidechain_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::gate_expander) {
        error = "Gate/Expander sidechain routing requires --effect gate-expander";
        return false;
    }
    if (auto_swell_sidechain_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::auto_swell) {
        error = "Auto Swell sidechain routing requires --effect auto-swell";
        return false;
    }
    if (noise_gate_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::noise_gate) {
        error = "Noise Gate controls require --effect noise-gate";
        return false;
    }
    if ((fast_hard_gate_option_seen || fast_hard_gate_sidechain_option_seen) &&
        parsed.selected_effect != WasapiLiveEffectId::fast_hard_gate) {
        error = "Fast Hard Gate controls require --effect fast-hard-gate";
        return false;
    }
    if (!fast_hard_gate_floor_option_seen &&
        parsed.fast_hard_gate.floor_db > parsed.fast_hard_gate.threshold_db) {
        parsed.fast_hard_gate.floor_db =
            parsed.fast_hard_gate.threshold_db;
    }
    if (parsed.fast_hard_gate.floor_db >
        parsed.fast_hard_gate.threshold_db) {
        error = "Fast Hard Gate Closed Floor must not exceed Threshold";
        return false;
    }
    if (fractal_three_voice_synth_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::fractal_three_voice_synth) {
        error = "Fractal Three-Voice Synth controls require "
                "--effect fractal-three-voice-synth";
        return false;
    }
    if (fractal_diatonic_guide_option_seen &&
        parsed.selected_effect !=
            WasapiLiveEffectId::fractal_diatonic_harmonizer) {
        error = "Fractal Diatonic guide routing requires "
                "--effect fractal-diatonic-harmonizer";
        return false;
    }
    if (fractal_diatonic_learn_option_seen &&
        parsed.selected_effect !=
            WasapiLiveEffectId::fractal_diatonic_harmonizer) {
        error = "Fractal Diatonic Learn requires "
                "--effect fractal-diatonic-harmonizer";
        return false;
    }
    if (fractal_diatonic_quantize_option_seen &&
        parsed.selected_effect !=
            WasapiLiveEffectId::fractal_diatonic_harmonizer) {
        error = "Fractal Diatonic Pitch Quantize requires "
                "--effect fractal-diatonic-harmonizer";
        return false;
    }
    if (diatonic_harmonizer_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::diatonic_harmonizer) {
        error = "Diatonic Harmonizer interval requires --effect diatonic-harmonizer";
        return false;
    }
    if (fractal_chromatic_pitch_option_seen &&
        parsed.fractal_chromatic_pitch.low_cut_hz > 0.0F &&
        parsed.fractal_chromatic_pitch.high_cut_hz > 0.0F &&
        parsed.fractal_chromatic_pitch.low_cut_hz >=
            parsed.fractal_chromatic_pitch.high_cut_hz) {
        error = "Fractal Chromatic Pitch Low Cut must be below High Cut";
        return false;
    }
    const std::size_t guitar_eq_band_count =
        parsed.guitar_graphic_eq.layout == GuitarGraphicEQLayout::FiveBand
            ? 5U
            : parsed.guitar_graphic_eq.layout == GuitarGraphicEQLayout::TenBand
                ? 10U
                : 7U;
    for (std::size_t band = guitar_eq_band_count;
         band < guitar_eq_band_seen.size(); ++band) {
        if (guitar_eq_band_seen[band]) {
            error = "guitar EQ band index exceeds the selected layout";
            return false;
        }
    }
    options = parsed;
    error.clear();
    return true;
}

} // namespace tabletfx::audio
