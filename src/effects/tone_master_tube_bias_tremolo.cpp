#include "tabletfx/effects/tone_master_tube_bias_tremolo.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

float decibels_to_linear(float decibels) noexcept {
    return std::pow(10.0F, decibels / 20.0F);
}

} // namespace

ToneMasterTubeBiasTremolo::ToneMasterTubeBiasTremolo(
    float sample_rate, ToneMasterTubeBiasTremoloParameters parameters) noexcept {
    configure(sample_rate, parameters);
}

void ToneMasterTubeBiasTremolo::configure(
    float sample_rate,
    ToneMasterTubeBiasTremoloParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) &&
                           sample_rate >= kMinimumSampleRate &&
                           sample_rate <= kMaximumSampleRate
                       ? sample_rate
                       : 48000.0F;

    parameters.speed_hz = bounded(parameters.speed_hz, 4.0F,
                                  kMinimumSpeedHz, kMaximumSpeedHz);
    parameters.tap_division = sanitize_division(parameters.tap_division);
    parameters.tempo_bpm = bounded(parameters.tempo_bpm, 120.0F,
                                   kMinimumBpm, kMaximumBpm);
    parameters.intensity = bounded(parameters.intensity, 0.55F, 0.0F, 1.0F);
    parameters.level_db = bounded(parameters.level_db, 0.0F,
                                  kMinimumLevelDb, kMaximumLevelDb);
    parameters_ = parameters;

    TremoloParameters modulation;
    modulation.rate_hz = parameters_.speed_hz;
    modulation.depth = parameters_.intensity;
    modulation.waveform = TremoloWaveform::Sine;
    modulation.tempo_sync = parameters_.tempo_sync;
    modulation.tempo_bpm = parameters_.tempo_bpm;
    modulation.beats_per_cycle = beats_for_division(parameters_.tap_division);
    modulation.depth_smoothing_ms = kControlSmoothingMs;
    modulator_.configure(sample_rate_, modulation);

    current_level_gain_ = decibels_to_linear(parameters_.level_db);
    target_level_gain_ = current_level_gain_;
    level_ramp_step_ = 0.0F;
    level_ramp_remaining_ = 0U;
}

void ToneMasterTubeBiasTremolo::set_parameters(
    ToneMasterTubeBiasTremoloParameters parameters) noexcept {
    set_speed_hz(parameters.speed_hz);
    set_tap_division(parameters.tap_division);
    set_intensity(parameters.intensity);
    set_level_db(parameters.level_db);
    set_tempo_sync(parameters.tempo_sync, parameters.tempo_bpm,
                   parameters.tap_division);
}

void ToneMasterTubeBiasTremolo::set_speed_hz(float speed_hz) noexcept {
    parameters_.speed_hz = bounded(speed_hz, parameters_.speed_hz,
                                   kMinimumSpeedHz, kMaximumSpeedHz);
    modulator_.set_rate_hz(parameters_.speed_hz);
}

void ToneMasterTubeBiasTremolo::set_tap_division(
    DelayDivision division) noexcept {
    parameters_.tap_division = sanitize_division(division);
    modulator_.set_tempo_sync(parameters_.tempo_sync, parameters_.tempo_bpm,
                              beats_for_division(parameters_.tap_division));
}

void ToneMasterTubeBiasTremolo::set_tempo_sync(
    bool enabled, float bpm, DelayDivision division) noexcept {
    parameters_.tempo_sync = enabled;
    parameters_.tempo_bpm = bounded(bpm, parameters_.tempo_bpm,
                                    kMinimumBpm, kMaximumBpm);
    parameters_.tap_division = sanitize_division(division);
    modulator_.set_tempo_sync(
        parameters_.tempo_sync, parameters_.tempo_bpm,
        beats_for_division(parameters_.tap_division));
}

void ToneMasterTubeBiasTremolo::set_intensity(float intensity) noexcept {
    parameters_.intensity = bounded(intensity, parameters_.intensity,
                                    0.0F, 1.0F);
    modulator_.set_depth(parameters_.intensity);
}

void ToneMasterTubeBiasTremolo::set_level_db(float level_db) noexcept {
    parameters_.level_db = bounded(level_db, parameters_.level_db,
                                   kMinimumLevelDb, kMaximumLevelDb);
    retarget_level();
}

void ToneMasterTubeBiasTremolo::process(
    std::span<float> interleaved, std::uint16_t channels) noexcept {
    if (channels == 0U) {
        return;
    }

    modulator_.process(interleaved, channels);
    const std::size_t frames = interleaved.size() / channels;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        if (level_ramp_remaining_ > 0U) {
            current_level_gain_ += level_ramp_step_;
            --level_ramp_remaining_;
            if (level_ramp_remaining_ == 0U) {
                current_level_gain_ = target_level_gain_;
                level_ramp_step_ = 0.0F;
            }
        }

        const std::size_t offset = frame * channels;
        for (std::uint16_t channel = 0U; channel < channels; ++channel) {
            float& sample = interleaved[offset + channel];
            const float output = sample * current_level_gain_;
            sample = std::isfinite(output) ? output : 0.0F;
        }
    }
}

void ToneMasterTubeBiasTremolo::reset_modulation_phase() noexcept {
    modulator_.reset_modulation_phase();
}

void ToneMasterTubeBiasTremolo::reset() noexcept {
    modulator_.reset();
    current_level_gain_ = target_level_gain_;
    level_ramp_step_ = 0.0F;
    level_ramp_remaining_ = 0U;
}

float ToneMasterTubeBiasTremolo::bounded(float value, float fallback,
                                         float minimum,
                                         float maximum) noexcept {
    return std::isfinite(value) ? std::clamp(value, minimum, maximum) : fallback;
}

DelayDivision ToneMasterTubeBiasTremolo::sanitize_division(
    DelayDivision division) noexcept {
    switch (division) {
    case DelayDivision::whole:
    case DelayDivision::dotted_half:
    case DelayDivision::half:
    case DelayDivision::dotted_quarter:
    case DelayDivision::quarter:
    case DelayDivision::quarter_triplet:
    case DelayDivision::dotted_eighth:
    case DelayDivision::eighth:
    case DelayDivision::eighth_triplet:
    case DelayDivision::dotted_sixteenth:
    case DelayDivision::sixteenth:
    case DelayDivision::sixteenth_triplet:
    case DelayDivision::thirty_second:
    case DelayDivision::sixty_fourth:
        return division;
    }
    return DelayDivision::quarter;
}

float ToneMasterTubeBiasTremolo::beats_for_division(
    DelayDivision division) noexcept {
    switch (sanitize_division(division)) {
    case DelayDivision::whole: return 4.0F;
    case DelayDivision::dotted_half: return 3.0F;
    case DelayDivision::half: return 2.0F;
    case DelayDivision::dotted_quarter: return 1.5F;
    case DelayDivision::quarter: return 1.0F;
    case DelayDivision::quarter_triplet: return 2.0F / 3.0F;
    case DelayDivision::dotted_eighth: return 0.75F;
    case DelayDivision::eighth: return 0.5F;
    case DelayDivision::eighth_triplet: return 1.0F / 3.0F;
    case DelayDivision::dotted_sixteenth: return 0.375F;
    case DelayDivision::sixteenth: return 0.25F;
    case DelayDivision::sixteenth_triplet: return 1.0F / 6.0F;
    case DelayDivision::thirty_second: return 0.125F;
    case DelayDivision::sixty_fourth: return 0.0625F;
    }
    return 1.0F;
}

void ToneMasterTubeBiasTremolo::retarget_level() noexcept {
    target_level_gain_ = decibels_to_linear(parameters_.level_db);
    const auto requested_frames = static_cast<std::size_t>(
        std::llround(static_cast<double>(sample_rate_) *
                     static_cast<double>(kControlSmoothingMs) / 1000.0));
    if (requested_frames == 0U) {
        current_level_gain_ = target_level_gain_;
        level_ramp_step_ = 0.0F;
        level_ramp_remaining_ = 0U;
        return;
    }

    level_ramp_step_ = (target_level_gain_ - current_level_gain_) /
                       static_cast<float>(requested_frames);
    level_ramp_remaining_ = requested_frames;
}

} // namespace tabletfx
