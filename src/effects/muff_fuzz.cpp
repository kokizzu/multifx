#include "tabletfx/effects/muff_fuzz.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

constexpr float kPi = 3.14159265358979323846F;
constexpr float kMidLowCutoffHz = 250.0F;
constexpr float kMidHighCutoffHz = 1500.0F;
constexpr float kMinimumToneCutoffHz = 350.0F;
constexpr float kMaximumToneCutoffHz = 12000.0F;

} // namespace

MuffFuzz::MuffFuzz(float sample_rate, MuffFuzzParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) && sample_rate >= 8000.0F &&
                           sample_rate <= 384000.0F
                       ? sample_rate
                       : 48000.0F;
    const double requested_ramp = std::ceil(
        static_cast<double>(sample_rate_) *
        static_cast<double>(kControlSmoothingMs) / 1000.0);
    ramp_total_ = std::max<std::size_t>(
        1U, static_cast<std::size_t>(requested_ramp));
    low_mid_alpha_ = low_pass_alpha(kMidLowCutoffHz, sample_rate_);
    high_mid_alpha_ = low_pass_alpha(kMidHighCutoffHz, sample_rate_);
    configure(parameters);
    reset();
}

void MuffFuzz::configure(MuffFuzzParameters parameters) noexcept {
    const MuffFuzzParameters defaults{};
    parameters.sustain = bounded(parameters.sustain, defaults.sustain, 0.0F, 1.0F);
    parameters.level_db = bounded(parameters.level_db, defaults.level_db,
                                   -24.0F, 12.0F);
    parameters.tone = bounded(parameters.tone, defaults.tone, 0.0F, 1.0F);
    parameters.clean_blend = bounded(parameters.clean_blend,
                                      defaults.clean_blend, 0.0F, 1.0F);
    parameters.mids = bounded(parameters.mids, defaults.mids, 0.0F, 1.0F);
    parameters_ = parameters;

    target_drive_ = 1.0F + 24.0F * parameters_.sustain;
    target_second_stage_gain_ = 0.7F + 0.8F * parameters_.sustain;
    target_tone_alpha_ = tone_alpha(parameters_.tone, sample_rate_);
    target_level_gain_ = db_to_gain(parameters_.level_db);
    target_clean_blend_ = parameters_.clean_blend;
    const float mids_db = (parameters_.mids - 0.5F) * 18.0F;
    target_mids_gain_ = db_to_gain(mids_db);
    retarget();
}

void MuffFuzz::process(std::span<float> interleaved,
                       std::uint16_t channels) noexcept {
    if (channels == 0U || channels > kMaximumChannels) return;

    const std::size_t channel_count = static_cast<std::size_t>(channels);
    const std::size_t frames = interleaved.size() / channel_count;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        advance_controls();
        for (std::size_t channel = 0U; channel < channel_count; ++channel) {
            float& sample = interleaved[frame * channel_count + channel];
            if (!std::isfinite(sample)) {
                sample = 0.0F;
                continue;
            }
            const float clean = std::clamp(sample, -kMaximumInputMagnitude,
                                           kMaximumInputMagnitude);

            const float first_stage = soft_clip(clean * drive_);
            const float fuzz = soft_clip(first_stage * second_stage_gain_);

            low_mid_state_[channel] +=
                low_mid_alpha_ * (fuzz - low_mid_state_[channel]);
            high_mid_state_[channel] +=
                high_mid_alpha_ * (fuzz - high_mid_state_[channel]);
            const float low_band = low_mid_state_[channel];
            const float mid_band = high_mid_state_[channel] - low_band;
            const float high_band = fuzz - high_mid_state_[channel];
            const float mid_shaped = low_band + mids_gain_ * mid_band + high_band;

            tone_state_[channel] +=
                tone_alpha_ * (mid_shaped - tone_state_[channel]);
            const float wet = tone_state_[channel];
            const float blended = clean * clean_blend_ +
                                  wet * (1.0F - clean_blend_);
            sample = blended * level_gain_;
            if (!std::isfinite(sample)) sample = 0.0F;
        }
    }
}

void MuffFuzz::reset() noexcept {
    tone_state_.fill(0.0F);
    low_mid_state_.fill(0.0F);
    high_mid_state_.fill(0.0F);
    drive_ = target_drive_;
    second_stage_gain_ = target_second_stage_gain_;
    tone_alpha_ = target_tone_alpha_;
    level_gain_ = target_level_gain_;
    clean_blend_ = target_clean_blend_;
    mids_gain_ = target_mids_gain_;
    drive_step_ = 0.0F;
    second_stage_gain_step_ = 0.0F;
    tone_alpha_step_ = 0.0F;
    level_gain_step_ = 0.0F;
    clean_blend_step_ = 0.0F;
    mids_gain_step_ = 0.0F;
    ramp_remaining_ = 0U;
}

float MuffFuzz::bounded(float value, float fallback,
                        float minimum, float maximum) noexcept {
    return std::isfinite(value) ? std::clamp(value, minimum, maximum) : fallback;
}

float MuffFuzz::low_pass_alpha(float cutoff_hz, float sample_rate) noexcept {
    const float bounded_cutoff = std::clamp(cutoff_hz, 1.0F,
                                            sample_rate * 0.45F);
    return 1.0F - std::exp(-2.0F * kPi * bounded_cutoff / sample_rate);
}

float MuffFuzz::tone_alpha(float tone, float sample_rate) noexcept {
    const float bounded_tone = bounded(tone, 0.5F, 0.0F, 1.0F);
    const float log_min = std::log(kMinimumToneCutoffHz);
    const float log_max = std::log(kMaximumToneCutoffHz);
    const float cutoff = std::exp(log_min + bounded_tone * (log_max - log_min));
    return low_pass_alpha(cutoff, sample_rate);
}

float MuffFuzz::db_to_gain(float level_db) noexcept {
    return std::pow(10.0F, level_db / 20.0F);
}

float MuffFuzz::soft_clip(float sample) noexcept {
    if (sample >= 1.0F) return 1.0F;
    if (sample <= -1.0F) return -1.0F;
    const float squared = sample * sample;
    return sample * (1.5F - 0.5F * squared);
}

void MuffFuzz::retarget() noexcept {
    ramp_remaining_ = ramp_total_;
    const float count = static_cast<float>(ramp_total_);
    drive_step_ = (target_drive_ - drive_) / count;
    second_stage_gain_step_ = (target_second_stage_gain_ - second_stage_gain_) / count;
    tone_alpha_step_ = (target_tone_alpha_ - tone_alpha_) / count;
    level_gain_step_ = (target_level_gain_ - level_gain_) / count;
    clean_blend_step_ = (target_clean_blend_ - clean_blend_) / count;
    mids_gain_step_ = (target_mids_gain_ - mids_gain_) / count;
}

void MuffFuzz::advance_controls() noexcept {
    if (ramp_remaining_ == 0U) return;

    drive_ += drive_step_;
    second_stage_gain_ += second_stage_gain_step_;
    tone_alpha_ += tone_alpha_step_;
    level_gain_ += level_gain_step_;
    clean_blend_ += clean_blend_step_;
    mids_gain_ += mids_gain_step_;
    --ramp_remaining_;
    if (ramp_remaining_ == 0U) {
        drive_ = target_drive_;
        second_stage_gain_ = target_second_stage_gain_;
        tone_alpha_ = target_tone_alpha_;
        level_gain_ = target_level_gain_;
        clean_blend_ = target_clean_blend_;
        mids_gain_ = target_mids_gain_;
        drive_step_ = 0.0F;
        second_stage_gain_step_ = 0.0F;
        tone_alpha_step_ = 0.0F;
        level_gain_step_ = 0.0F;
        clean_blend_step_ = 0.0F;
        mids_gain_step_ = 0.0F;
    }
}

} // namespace tabletfx
