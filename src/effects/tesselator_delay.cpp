#include "tabletfx/effects/tesselator_delay.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

[[nodiscard]] float clamp_finite(float value, float fallback,
                                 float minimum, float maximum) noexcept {
    if (!std::isfinite(value)) {
        value = fallback;
    }
    return std::clamp(value, minimum, maximum);
}

[[nodiscard]] bool valid(TesselatorDirection value) noexcept {
    return value == TesselatorDirection::forward ||
           value == TesselatorDirection::reverse ||
           value == TesselatorDirection::forward_reverse;
}

[[nodiscard]] bool valid(TesselatorRamp value) noexcept {
    return value == TesselatorRamp::speed || value == TesselatorRamp::pitch;
}

[[nodiscard]] bool valid(TesselatorOperation value) noexcept {
    return value == TesselatorOperation::normal ||
           value == TesselatorOperation::dry_kill ||
           value == TesselatorOperation::mute_all;
}

[[nodiscard]] float decibels_to_gain(float decibels) noexcept {
    return std::pow(10.0F, decibels * 0.05F);
}

} // namespace

TesselatorDelay::TesselatorDelay(float sample_rate,
                                 TesselatorParameters parameters) {
    sample_rate_ = clamp_finite(sample_rate, 48000.0F,
                                kMinimumSampleRate, kMaximumSampleRate);

    const std::size_t storage_frames =
        tesselator_storage_limit_bytes / (2U * sizeof(float));
    const float published_frames =
        sample_rate_ * (kPublishedMaximumStepMs / 1000.0F);
    const std::size_t published_capacity = static_cast<std::size_t>(
        std::max(1.0F, std::floor(published_frames)));
    capacity_frames_ = std::max<std::size_t>(
        1U, std::min(storage_frames, published_capacity));
    storage_.assign(capacity_frames_ * 2U, 0.0F);
    configure(parameters);
}

float TesselatorDelay::maximum_step_ms() const noexcept {
    const float ring_limit_ms =
        static_cast<float>(capacity_frames_) * 1000.0F / sample_rate_;
    return std::min(kPublishedMaximumStepMs, ring_limit_ms);
}

void TesselatorDelay::configure(TesselatorParameters parameters) noexcept {
    const float maximum_ms = std::max(kMinimumStepMs, maximum_step_ms());
    parameters.first_ms = clamp_finite(parameters.first_ms,
                                       parameters_.first_ms,
                                       kMinimumStepMs, maximum_ms);
    parameters.last_ms = clamp_finite(parameters.last_ms,
                                      parameters_.last_ms,
                                      kMinimumStepMs, maximum_ms);
    parameters.steps = std::clamp(parameters.steps, 1U, 50U);
    if (!valid(parameters.direction)) {
        parameters.direction = parameters_.direction;
    }
    if (!valid(parameters.ramp)) {
        parameters.ramp = parameters_.ramp;
    }
    if (!valid(parameters.operation)) {
        parameters.operation = parameters_.operation;
    }
    parameters.speed_percent = clamp_finite(parameters.speed_percent,
                                              parameters_.speed_percent,
                                              0.0F, 200.0F);
    parameters.pitch_semitones = clamp_finite(parameters.pitch_semitones,
                                               parameters_.pitch_semitones,
                                               -12.0F, 12.0F);
    const float maximum_filter = std::min(
        kMaximumFilterHz, sample_rate_ * 0.45F);
    parameters.hp_filter_hz = clamp_finite(parameters.hp_filter_hz,
                                           parameters_.hp_filter_hz,
                                           kMinimumFilterHz, maximum_filter);
    parameters.lp_filter_hz = clamp_finite(parameters.lp_filter_hz,
                                           parameters_.lp_filter_hz,
                                           kMinimumFilterHz, maximum_filter);
    parameters.fx_level_db = clamp_finite(parameters.fx_level_db,
                                          parameters_.fx_level_db,
                                          kMinimumLevelDb, kMaximumLevelDb);
    parameters.level_db = clamp_finite(parameters.level_db,
                                       parameters_.level_db,
                                       kMinimumLevelDb, kMaximumLevelDb);
    parameters.transition_ms = clamp_finite(parameters.transition_ms,
                                             parameters_.transition_ms,
                                             0.0F, 20.0F);
    parameters_ = parameters;
}

float TesselatorDelay::parameter_step_ms(std::uint32_t step) const noexcept {
    const float position = parameters_.steps <= 1U
        ? 0.0F
        : static_cast<float>(step) /
              static_cast<float>(parameters_.steps - 1U);
    return parameters_.first_ms +
           (parameters_.last_ms - parameters_.first_ms) * position;
}

float TesselatorDelay::step_position() const noexcept {
    if (parameters_.steps <= 1U) {
        return 0.0F;
    }
    return static_cast<float>(current_step_) /
           static_cast<float>(parameters_.steps - 1U);
}

float TesselatorDelay::step_speed() const noexcept {
    const float position = step_position();
    if (parameters_.ramp == TesselatorRamp::pitch) {
        const float semitones = parameters_.pitch_semitones * position;
        return std::exp2(semitones / 12.0F);
    }
    const float target_speed = parameters_.speed_percent * 0.01F;
    return 1.0F + (target_speed - 1.0F) * position;
}

void TesselatorDelay::begin_capture() noexcept {
    capture_frozen_ = true;
    capture_end_frame_ = write_frame_;
    current_step_ = 0U;
    step_serial_ = 0U;
    sequence_descending_ = false;
    segment_elapsed_ = 0.0F;
    wet_mix_ = 0.0F;
    const float fade_frames = parameters_.transition_ms *
                              sample_rate_ * 0.001F;
    wet_mix_step_ = fade_frames <= 1.0F
        ? 1.0F
        : 1.0F / fade_frames;
    begin_step();
}

void TesselatorDelay::begin_step() noexcept {
    const float frames = parameter_step_ms(current_step_) *
                         sample_rate_ * 0.001F;
    segment_frames_ = std::clamp<std::size_t>(
        static_cast<std::size_t>(std::max(1.0F, std::round(frames))),
        1U, capacity_frames_);
    segment_elapsed_ = 0.0F;
    playback_speed_ = step_speed();
    if (parameters_.direction == TesselatorDirection::reverse) {
        segment_reverse_ = true;
    } else if (parameters_.direction ==
               TesselatorDirection::forward_reverse) {
        segment_reverse_ = (step_serial_ & 1U) != 0U;
    } else {
        segment_reverse_ = false;
    }

    const float position = step_position();
    const float high_pass_hz = kMinimumFilterHz +
        (parameters_.hp_filter_hz - kMinimumFilterHz) * position;
    const float low_pass_hz = kMaximumFilterHz +
        (parameters_.lp_filter_hz - kMaximumFilterHz) * position;
    const float safe_hp = std::clamp(
        high_pass_hz, kMinimumFilterHz, sample_rate_ * 0.45F);
    const float safe_lp = std::clamp(
        low_pass_hz, kMinimumFilterHz, sample_rate_ * 0.45F);
    hp_enabled_ = safe_hp > kMinimumFilterHz + 0.01F;
    lp_enabled_ = safe_lp < sample_rate_ * 0.45F - 0.01F;
    hp_alpha_ = std::exp(-2.0F * 3.14159265358979323846F * safe_hp /
                         sample_rate_);
    lp_alpha_ = 1.0F - std::exp(
        -2.0F * 3.14159265358979323846F * safe_lp / sample_rate_);
}

void TesselatorDelay::advance_step() noexcept {
    if (parameters_.steps <= 1U) {
        current_step_ = 0U;
    } else if (parameters_.boomerang) {
        if (!sequence_descending_) {
            if (current_step_ + 1U < parameters_.steps) {
                ++current_step_;
            } else {
                sequence_descending_ = true;
                --current_step_;
            }
        } else if (current_step_ > 0U) {
            --current_step_;
        } else {
            sequence_descending_ = false;
            ++current_step_;
        }
    } else if (current_step_ + 1U < parameters_.steps) {
        ++current_step_;
    } else {
        current_step_ = parameters_.steps - 1U;
    }
    ++step_serial_;
    begin_step();
}

std::size_t TesselatorDelay::wrapped_index(std::int64_t index) const noexcept {
    const auto capacity = static_cast<std::int64_t>(capacity_frames_);
    auto wrapped = index % capacity;
    if (wrapped < 0) {
        wrapped += capacity;
    }
    return static_cast<std::size_t>(wrapped);
}

float TesselatorDelay::read_capture(std::size_t step_frames,
                                    float position,
                                    std::uint16_t channel) const noexcept {
    const float safe_frames = static_cast<float>(step_frames);
    float phase = std::fmod(position, safe_frames);
    if (!std::isfinite(phase)) {
        phase = 0.0F;
    }
    if (phase < 0.0F) {
        phase += safe_frames;
    }
    float sample_position = segment_reverse_
        ? static_cast<float>(step_frames - 1U) - phase
        : phase;
    if (sample_position < 0.0F) {
        sample_position += safe_frames;
    }
    const auto first = static_cast<std::size_t>(std::floor(sample_position));
    const float fraction = sample_position - static_cast<float>(first);
    const std::size_t next = first + 1U >= step_frames ? 0U : first + 1U;
    const auto start = static_cast<std::int64_t>(capture_end_frame_) -
                       static_cast<std::int64_t>(step_frames);
    const std::size_t channel_index = channel == 0U ? 0U : 1U;
    const auto first_frame = wrapped_index(
        start + static_cast<std::int64_t>(first));
    const auto next_frame = wrapped_index(
        start + static_cast<std::int64_t>(next));
    const float first_sample = storage_[first_frame * 2U + channel_index];
    const float next_sample = storage_[next_frame * 2U + channel_index];
    return first_sample + (next_sample - first_sample) * fraction;
}

void TesselatorDelay::write_history(float left, float right) noexcept {
    storage_[write_frame_ * 2U] = left;
    storage_[write_frame_ * 2U + 1U] = right;
    ++write_frame_;
    if (write_frame_ >= capacity_frames_) {
        write_frame_ = 0U;
    }
}

void TesselatorDelay::process(std::span<float> interleaved,
                              std::uint16_t channels) noexcept {
    if ((channels != 1U && channels != 2U) ||
        interleaved.size() % channels != 0U) {
        return;
    }

    const float fx_gain = decibels_to_gain(parameters_.fx_level_db);
    const float output_gain = decibels_to_gain(parameters_.level_db);
    const bool stereo = channels == 2U;
    for (std::size_t frame = 0U; frame < interleaved.size() / channels;
         ++frame) {
        const std::size_t offset = frame * channels;
        const float raw_left = interleaved[offset];
        const float raw_right = stereo ? interleaved[offset + 1U] : raw_left;
        const float dry_left = std::isfinite(raw_left) ? raw_left : 0.0F;
        const float dry_right = std::isfinite(raw_right) ? raw_right : 0.0F;
        const bool requested = enabled_.load(std::memory_order_relaxed);

        if (requested && !capture_frozen_) {
            begin_capture();
        }
        if (capture_frozen_ && !requested &&
            parameters_.operation == TesselatorOperation::mute_all) {
            // Mute All mutes the whole active path, so bypass must restore the
            // dry path immediately instead of waiting on the normal wet fade.
            capture_frozen_ = false;
            wet_mix_ = 0.0F;
            write_history(dry_left, dry_right);
            interleaved[offset] = dry_left;
            if (stereo) {
                interleaved[offset + 1U] = dry_right;
            }
            continue;
        }
        if (capture_frozen_) {
            if (requested) {
                wet_mix_ = parameters_.operation ==
                                   TesselatorOperation::mute_all
                    ? 1.0F
                    : std::min(1.0F, wet_mix_ + wet_mix_step_);
            } else {
                wet_mix_ = std::max(0.0F, wet_mix_ - wet_mix_step_);
            }

            if (!requested && wet_mix_ <= 0.0F) {
                capture_frozen_ = false;
                wet_mix_ = 0.0F;
                write_history(dry_left, dry_right);
                interleaved[offset] = dry_left;
                if (stereo) {
                    interleaved[offset + 1U] = dry_right;
                }
                continue;
            }

            if (requested && parameters_.operation ==
                                 TesselatorOperation::mute_all) {
                interleaved[offset] = 0.0F;
                if (stereo) {
                    interleaved[offset + 1U] = 0.0F;
                }
                segment_elapsed_ += 1.0F;
                if (segment_elapsed_ >= static_cast<float>(segment_frames_)) {
                    advance_step();
                }
                continue;
            }

            float wet_left = read_capture(
                segment_frames_, segment_elapsed_ * playback_speed_, 0U);
            float wet_right = read_capture(
                segment_frames_, segment_elapsed_ * playback_speed_, 1U);
            for (std::uint16_t channel = 0U; channel < 2U; ++channel) {
                const float wet = channel == 0U ? wet_left : wet_right;
                float high_pass = wet;
                if (hp_enabled_) {
                    high_pass = hp_alpha_ *
                        (hp_previous_output_[channel] + wet -
                         hp_previous_input_[channel]);
                }
                hp_previous_input_[channel] = wet;
                hp_previous_output_[channel] = high_pass;
                float low_pass = high_pass;
                if (lp_enabled_) {
                    low_pass = lp_previous_output_[channel] +
                        lp_alpha_ *
                            (high_pass - lp_previous_output_[channel]);
                }
                lp_previous_output_[channel] = low_pass;
                if (channel == 0U) {
                    wet_left = low_pass;
                } else {
                    wet_right = low_pass;
                }
            }
            if (!std::isfinite(wet_left)) {
                wet_left = 0.0F;
            }
            if (!std::isfinite(wet_right)) {
                wet_right = 0.0F;
            }

            float dry_weight = 1.0F;
            float wet_weight = wet_mix_ * fx_gain;
            if (parameters_.operation == TesselatorOperation::dry_kill) {
                dry_weight = 1.0F - wet_mix_;
            }
            interleaved[offset] =
                (dry_left * dry_weight + wet_left * wet_weight) * output_gain;
            if (stereo) {
                interleaved[offset + 1U] =
                    (dry_right * dry_weight + wet_right * wet_weight) *
                    output_gain;
            }

            segment_elapsed_ += 1.0F;
            if (segment_elapsed_ >= static_cast<float>(segment_frames_)) {
                advance_step();
            }
            continue;
        }

        write_history(dry_left, dry_right);
        interleaved[offset] = dry_left;
        if (stereo) {
            interleaved[offset + 1U] = dry_right;
        }
    }
}

void TesselatorDelay::reset() noexcept {
    std::fill(storage_.begin(), storage_.end(), 0.0F);
    enabled_.store(false, std::memory_order_relaxed);
    capture_frozen_ = false;
    sequence_descending_ = false;
    segment_reverse_ = false;
    current_step_ = 0U;
    step_serial_ = 0U;
    write_frame_ = 0U;
    capture_end_frame_ = 0U;
    segment_frames_ = 1U;
    segment_elapsed_ = 0.0F;
    wet_mix_ = 0.0F;
    wet_mix_step_ = 1.0F;
    playback_speed_ = 1.0F;
    hp_alpha_ = 1.0F;
    lp_alpha_ = 0.0F;
    hp_enabled_ = false;
    lp_enabled_ = false;
    std::fill_n(hp_previous_input_, 2U, 0.0F);
    std::fill_n(hp_previous_output_, 2U, 0.0F);
    std::fill_n(lp_previous_output_, 2U, 0.0F);
}

} // namespace tabletfx
