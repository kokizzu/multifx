#include "tabletfx/effects/prime_bbd_delay.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

constexpr float project_default_sample_rate = 48000.0F;
constexpr float project_default_delay_ms = 350.0F;
constexpr float project_default_feedback = 0.35F;
constexpr float project_default_mix = 0.25F;
constexpr float classic_max_feedback = 0.82F;
constexpr float mod_max_feedback = 0.95F;
constexpr float maximum_ring_sample = 8.0F;

[[nodiscard]] PrimeBbdDelayMode sanitize_mode(PrimeBbdDelayMode mode) noexcept {
    switch (mode) {
    case PrimeBbdDelayMode::classic:
    case PrimeBbdDelayMode::mod:
        return mode;
    }
    return PrimeBbdDelayMode::classic;
}

[[nodiscard]] float safe_input(float sample) noexcept {
    return std::isfinite(sample) ? std::clamp(sample, -4.0F, 4.0F) : 0.0F;
}

[[nodiscard]] float safe_ring_sample(float sample) noexcept {
    return std::isfinite(sample)
               ? std::clamp(sample, -maximum_ring_sample, maximum_ring_sample)
               : 0.0F;
}

} // namespace

PrimeBbdDelay::PrimeBbdDelay(float sample_rate,
                             PrimeBbdDelayParameters parameters)
    : sample_rate_(std::isfinite(sample_rate) &&
                           sample_rate >= minimum_sample_rate &&
                           sample_rate <= maximum_sample_rate
                       ? sample_rate
                       : project_default_sample_rate) {
    const double maximum_frames = std::ceil(
        static_cast<double>(sample_rate_) *
        static_cast<double>(maximum_delay_ms) / 1000.0);
    capacity_frames_ = static_cast<std::size_t>(maximum_frames) + 1U;
    storage_.assign(capacity_frames_ * 2U, 0.0F);
    configure(parameters);
}

std::size_t PrimeBbdDelay::memory_bytes() const noexcept {
    return sizeof(*this) + storage_.capacity() * sizeof(float);
}

float PrimeBbdDelay::bounded(float value, float fallback,
                             float minimum, float maximum) noexcept {
    return std::isfinite(value) ? std::clamp(value, minimum, maximum)
                                : fallback;
}

void PrimeBbdDelay::configure(PrimeBbdDelayParameters parameters) noexcept {
    const float previous_dry_gain = dry_gain_;
    const float previous_wet_gain = wet_gain_;
    const float previous_feedback_gain = feedback_gain_;
    parameters.mode = sanitize_mode(parameters.mode);
    parameters.delay_ms = bounded(parameters.delay_ms,
                                  project_default_delay_ms,
                                  1.0F, maximum_delay_ms);
    parameters.feedback = bounded(parameters.feedback,
                                  project_default_feedback, 0.0F, 1.0F);
    parameters.mix = bounded(parameters.mix,
                              project_default_mix, 0.0F, 1.0F);
    parameters_ = parameters;

    const double requested_frames = std::round(
        static_cast<double>(sample_rate_) *
        static_cast<double>(parameters_.delay_ms) / 1000.0);
    delay_frames_ = std::clamp<std::size_t>(
        static_cast<std::size_t>(std::max(1.0, requested_frames)),
        1U, capacity_frames_ - 1U);
    prepare_controls();

    if (!controls_initialized_) {
        current_dry_gain_ = dry_gain_;
        current_wet_gain_ = wet_gain_;
        current_feedback_gain_ = feedback_gain_;
        controls_initialized_ = true;
        return;
    }

    if (dry_gain_ == previous_dry_gain &&
        wet_gain_ == previous_wet_gain &&
        feedback_gain_ == previous_feedback_gain) {
        return;
    }

    const auto transition_frames = static_cast<std::uint16_t>(std::max(
        1.0, std::ceil(static_cast<double>(sample_rate_) *
                       static_cast<double>(control_transition_ms) / 1000.0)));
    transition_frames_remaining_ = transition_frames;
    const float frame_count = static_cast<float>(transition_frames);
    dry_gain_step_ = (dry_gain_ - current_dry_gain_) / frame_count;
    wet_gain_step_ = (wet_gain_ - current_wet_gain_) / frame_count;
    feedback_gain_step_ =
        (feedback_gain_ - current_feedback_gain_) / frame_count;
}

void PrimeBbdDelay::prepare_controls() noexcept {
    if (parameters_.mode == PrimeBbdDelayMode::classic) {
        // Project-authored nonlinear/shorter-range feedback response. It is
        // not the Prime firmware-v5.0 mapping or a BBD circuit model.
        const float control = parameters_.feedback;
        feedback_gain_ = classic_max_feedback * control * control;
        dry_gain_ = 1.0F - parameters_.mix;
        wet_gain_ = parameters_.mix;
    } else {
        // Project-authored Mod profile: linear, wider feedback response and a
        // wet-amplitude blend with a complementary dry gain. This keeps the
        // direct path near bypass at modest Mix while normalizing dry/wet
        // power for decorrelated signals. It is not the Prime firmware-v5.1
        // level-matching or Feedback mapping. Near-limit feedback remains
        // clamped below unity so the bounded ring cannot run away.
        feedback_gain_ = mod_max_feedback * parameters_.feedback;
        wet_gain_ = parameters_.mix;
        dry_gain_ = std::sqrt(1.0F - wet_gain_ * wet_gain_);
    }
}

void PrimeBbdDelay::process(std::span<float> interleaved,
                            std::uint16_t channels) noexcept {
    if (channels == 0U || channels > 2U) {
        return;
    }
    if (channels_ == 0U) {
        channels_ = channels;
    } else if (channels_ != channels) {
        return;
    }

    const std::size_t frame_channels = static_cast<std::size_t>(channels);
    const std::size_t frames = interleaved.size() / frame_channels;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        if (transition_frames_remaining_ != 0U) {
            current_dry_gain_ += dry_gain_step_;
            current_wet_gain_ += wet_gain_step_;
            current_feedback_gain_ += feedback_gain_step_;
            --transition_frames_remaining_;
            if (transition_frames_remaining_ == 0U) {
                current_dry_gain_ = dry_gain_;
                current_wet_gain_ = wet_gain_;
                current_feedback_gain_ = feedback_gain_;
                dry_gain_step_ = 0.0F;
                wet_gain_step_ = 0.0F;
                feedback_gain_step_ = 0.0F;
            }
        }

        const std::size_t input_offset = frame * frame_channels;
        const std::size_t read_frame = write_frame_ >= delay_frames_
            ? write_frame_ - delay_frames_
            : write_frame_ + capacity_frames_ - delay_frames_;

        const float input_left = interleaved[input_offset];
        const float dry_left = safe_input(input_left);
        const float delayed_left = frames_since_reset_ < delay_frames_
            ? 0.0F
            : storage_[read_frame];
        storage_[write_frame_] = safe_ring_sample(
            dry_left + current_feedback_gain_ * delayed_left);
        const bool exact_left_bypass = parameters_.mix == 0.0F &&
            current_dry_gain_ == 1.0F && current_wet_gain_ == 0.0F;
        interleaved[input_offset] = exact_left_bypass
            ? (std::isfinite(input_left) ? input_left : 0.0F)
            : safe_ring_sample(current_dry_gain_ * dry_left +
                               current_wet_gain_ * delayed_left);

        if (channels == 2U) {
            const float input_right = interleaved[input_offset + 1U];
            const float dry_right = safe_input(input_right);
            const float delayed_right = frames_since_reset_ < delay_frames_
                ? 0.0F
                : storage_[capacity_frames_ + read_frame];
            storage_[capacity_frames_ + write_frame_] = safe_ring_sample(
                dry_right + current_feedback_gain_ * delayed_right);
            const bool exact_right_bypass = parameters_.mix == 0.0F &&
                current_dry_gain_ == 1.0F && current_wet_gain_ == 0.0F;
            interleaved[input_offset + 1U] = exact_right_bypass
                ? (std::isfinite(input_right) ? input_right : 0.0F)
                : safe_ring_sample(current_dry_gain_ * dry_right +
                                   current_wet_gain_ * delayed_right);
        }

        ++write_frame_;
        if (write_frame_ == capacity_frames_) {
            write_frame_ = 0U;
        }
        if (frames_since_reset_ < capacity_frames_) {
            ++frames_since_reset_;
        }
    }
}

void PrimeBbdDelay::reset() noexcept {
    write_frame_ = 0U;
    frames_since_reset_ = 0U;
}

} // namespace tabletfx
