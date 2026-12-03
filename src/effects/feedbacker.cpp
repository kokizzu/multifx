#include "tabletfx/effects/feedbacker.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace tabletfx::effects {
namespace {

constexpr float kMinimumAmplitude = 1.0e-9F;
constexpr std::uint32_t kRandomIntervalCount = 8U;

[[nodiscard]] float finite_sample(const float sample) noexcept {
    return std::isfinite(sample) ? sample : 0.0F;
}

} // namespace

Feedbacker::Feedbacker(const float sample_rate, const std::uint16_t channels,
                       FeedbackerParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRate ||
        sample_rate_ > kMaximumSampleRate) {
        throw std::invalid_argument("Feedbacker sample rate must be 8–192 kHz");
    }
    if (channels_ == 0U || channels_ > 2U) {
        throw std::invalid_argument("Feedbacker supports mono or stereo audio");
    }
    configure(parameters);
}

float Feedbacker::bounded(const float value, const float fallback,
                          const float minimum, const float maximum) noexcept {
    if (!std::isfinite(value)) return fallback;
    return std::clamp(value, minimum, maximum);
}

FeedbackerType Feedbacker::sanitize_type(const FeedbackerType type) noexcept {
    switch (type) {
    case FeedbackerType::OctaveDown:
    case FeedbackerType::Unison:
    case FeedbackerType::OctaveUp:
    case FeedbackerType::OctaveAndFifth:
    case FeedbackerType::TwoOctaves:
    case FeedbackerType::TwoOctavesAndThird:
    case FeedbackerType::TwoOctavesAndFifth:
    case FeedbackerType::TwoOctavesAndSeventh:
    case FeedbackerType::MidToLow:
    case FeedbackerType::HighToLow:
    case FeedbackerType::RandomOnset:
    case FeedbackerType::RandomTrigger:
        return type;
    }
    return FeedbackerType::Unison;
}

FeedbackerDryKill Feedbacker::sanitize_dry_kill(
    const FeedbackerDryKill mode) noexcept {
    switch (mode) {
    case FeedbackerDryKill::Off:
    case FeedbackerDryKill::On:
    case FeedbackerDryKill::Always:
        return mode;
    }
    return FeedbackerDryKill::Off;
}

float Feedbacker::db_to_linear(const float db) noexcept {
    return std::pow(10.0F, db / 20.0F);
}

float Feedbacker::envelope_alpha(const float milliseconds,
                                 const float sample_rate) noexcept {
    if (milliseconds <= 0.0F) return 1.0F;
    const float time_constant_samples = milliseconds * sample_rate / 1000.0F;
    return 1.0F - std::exp(-1.0F / std::max(1.0F, time_constant_samples));
}

int Feedbacker::interval_semitones(const FeedbackerType type) noexcept {
    switch (type) {
    case FeedbackerType::OctaveDown: return -12;
    case FeedbackerType::Unison: return 0;
    case FeedbackerType::OctaveUp: return 12;
    case FeedbackerType::OctaveAndFifth: return 19;
    case FeedbackerType::TwoOctaves: return 24;
    case FeedbackerType::TwoOctavesAndThird: return 28;
    case FeedbackerType::TwoOctavesAndFifth: return 31;
    case FeedbackerType::TwoOctavesAndSeventh: return 35;
    case FeedbackerType::MidToLow:
    case FeedbackerType::HighToLow:
    case FeedbackerType::RandomOnset:
    case FeedbackerType::RandomTrigger:
        return 0;
    }
    return 0;
}

bool Feedbacker::is_descending_type(const FeedbackerType type) noexcept {
    return type == FeedbackerType::MidToLow ||
           type == FeedbackerType::HighToLow;
}

void Feedbacker::configure(FeedbackerParameters parameters) noexcept {
    const FeedbackerType previous_type = parameters_.type;
    parameters.type = sanitize_type(parameters.type);
    parameters.feedback_gain = bounded(parameters.feedback_gain, 0.18F,
                                        0.0F, 1.0F);
    parameters.attack_ms = bounded(parameters.attack_ms, 35.0F,
                                    0.0F, 2000.0F);
    parameters.release_ms = bounded(parameters.release_ms, 750.0F,
                                     0.0F, 5000.0F);
    parameters.dry_kill = sanitize_dry_kill(parameters.dry_kill);
    parameters.dry_level = bounded(parameters.dry_level, 0.85F, 0.0F, 1.0F);
    parameters.silence_threshold_db = bounded(
        parameters.silence_threshold_db, -54.0F, -90.0F, 0.0F);
    parameters.onset_threshold_db = bounded(
        parameters.onset_threshold_db, -32.0F, -72.0F, -6.0F);
    parameters.offset_threshold_db = bounded(
        parameters.offset_threshold_db, 12.0F, 0.0F, 36.0F);
    parameters_ = parameters;

    silence_threshold_linear_ = db_to_linear(parameters_.silence_threshold_db);
    onset_threshold_linear_ = db_to_linear(parameters_.onset_threshold_db);
    offset_drop_ratio_ = db_to_linear(-parameters_.offset_threshold_db);
    fast_envelope_alpha_ = envelope_alpha(3.0F, sample_rate_);
    slow_envelope_alpha_ = envelope_alpha(45.0F, sample_rate_);
    attack_alpha_ = envelope_alpha(parameters_.attack_ms, sample_rate_);
    release_alpha_ = envelope_alpha(parameters_.release_ms, sample_rate_);

    if (parameters_.type != previous_type) {
        selected_interval_semitones_ = interval_semitones(parameters_.type);
        harmonic_multiplier_ = 1U;
        if (is_descending_type(parameters_.type) && have_tracked_pitch_) {
            const float ceiling = parameters_.type == FeedbackerType::MidToLow
                ? 500.0F : 1200.0F;
            harmonic_multiplier_ = std::max(
                1U, static_cast<std::uint32_t>(
                        std::floor(ceiling / tracked_frequency_hz_)));
            harmonic_descent_threshold_ = fast_envelope_ * 0.85F;
        }
        set_oscillator_frequency();
    }
}

void Feedbacker::retrigger() noexcept {
    retrigger_pending_ = true;
}

void Feedbacker::choose_random_interval(const bool require_change) noexcept {
    constexpr int intervals[kRandomIntervalCount] = {
        -12, 0, 12, 19, 24, 28, 31, 35,
    };
    const int previous = selected_interval_semitones_;
    random_state_ ^= random_state_ << 13U;
    random_state_ ^= random_state_ >> 17U;
    random_state_ ^= random_state_ << 5U;
    std::uint32_t choice = random_state_ % kRandomIntervalCount;
    if (require_change && intervals[choice] == previous) {
        choice = (choice + 1U +
                  ((random_state_ >> 8U) % (kRandomIntervalCount - 1U))) %
                 kRandomIntervalCount;
    }
    selected_interval_semitones_ = intervals[choice];
}

void Feedbacker::handle_onset() noexcept {
    onset_sample_index_ = sample_index_;
    last_pitch_response_samples_ = 0U;
    response_pending_ = !have_tracked_pitch_;
    offset_killed_ = false;
    if (parameters_.type == FeedbackerType::RandomOnset) {
        choose_random_interval(false);
    } else if (is_descending_type(parameters_.type) && have_tracked_pitch_) {
        const float ceiling = parameters_.type == FeedbackerType::MidToLow
            ? 500.0F : 1200.0F;
        harmonic_multiplier_ = std::max(
            1U, static_cast<std::uint32_t>(
                    std::floor(ceiling / tracked_frequency_hz_)));
        harmonic_descent_threshold_ = fast_envelope_ * 0.85F;
    }
    set_oscillator_frequency();
}

void Feedbacker::handle_retrigger() noexcept {
    if (parameters_.type == FeedbackerType::RandomTrigger) {
        choose_random_interval(true);
    } else if (parameters_.type == FeedbackerType::RandomOnset) {
        choose_random_interval(true);
    } else if (is_descending_type(parameters_.type) &&
               harmonic_multiplier_ > 1U) {
        --harmonic_multiplier_;
    }
    voice_envelope_ = 0.0F;
    offset_killed_ = false;
    set_oscillator_frequency();
}

void Feedbacker::set_oscillator_frequency() noexcept {
    if (!have_tracked_pitch_ || !std::isfinite(tracked_frequency_hz_) ||
        tracked_frequency_hz_ <= 0.0F) {
        oscillator_frequency_hz_ = 0.0F;
        oscillator_step_sine_ = 0.0F;
        oscillator_step_cosine_ = 1.0F;
        return;
    }

    float frequency = tracked_frequency_hz_;
    if (is_descending_type(parameters_.type)) {
        frequency *= static_cast<float>(std::max(1U, harmonic_multiplier_));
    } else {
        frequency *= std::exp2(
            static_cast<float>(selected_interval_semitones_) / 12.0F);
    }
    frequency = std::clamp(frequency, 0.0F, sample_rate_ * 0.45F);
    oscillator_frequency_hz_ = frequency;
    const float phase_step = kTwoPi * frequency / sample_rate_;
    oscillator_step_sine_ = std::sin(phase_step);
    oscillator_step_cosine_ = std::cos(phase_step);
}

void Feedbacker::update_pitch(const float analysis_sample) noexcept {
    const float crossing_threshold = std::max(
        kCrossingFloor, silence_threshold_linear_ * 0.2F);
    const bool rising_crossing = analysis_sample >= crossing_threshold &&
                                 previous_analysis_sample_ < crossing_threshold;
    if (!rising_crossing || fast_envelope_ < silence_threshold_linear_) {
        previous_analysis_sample_ = analysis_sample;
        return;
    }

    if (have_crossing_) {
        const std::size_t raw_period = sample_index_ - last_crossing_sample_;
        const std::size_t minimum_period = static_cast<std::size_t>(
            std::floor(sample_rate_ / kMaximumTrackedHz));
        const std::size_t maximum_period = static_cast<std::size_t>(
            std::ceil(sample_rate_ / kMinimumTrackedHz));
        if (raw_period >= minimum_period && raw_period <= maximum_period) {
            std::size_t candidate_period = raw_period;
            if (smoothed_period_samples_ > 0U &&
                candidate_period * 10U < smoothed_period_samples_ * 7U) {
                const std::size_t multiple = static_cast<std::size_t>(
                    std::lround(static_cast<double>(smoothed_period_samples_) /
                                static_cast<double>(candidate_period)));
                if (multiple >= 2U && multiple <= 4U &&
                    candidate_period * multiple <= maximum_period &&
                    std::abs(static_cast<double>(candidate_period * multiple) -
                             static_cast<double>(smoothed_period_samples_)) <=
                        static_cast<double>(smoothed_period_samples_) * 0.20) {
                    candidate_period *= multiple;
                }
            }

            if (smoothed_period_samples_ == 0U) {
                smoothed_period_samples_ = candidate_period;
            } else {
                const float smoothed =
                    static_cast<float>(smoothed_period_samples_) * 0.70F +
                    static_cast<float>(candidate_period) * 0.30F;
                smoothed_period_samples_ = static_cast<std::size_t>(
                    std::lround(smoothed));
            }

            const bool first_pitch = !have_tracked_pitch_;
            tracked_frequency_hz_ = std::clamp(
                sample_rate_ / static_cast<float>(smoothed_period_samples_),
                kMinimumTrackedHz, kMaximumTrackedHz);
            have_tracked_pitch_ = true;
            if (response_pending_) {
                last_pitch_response_samples_ = sample_index_ - onset_sample_index_;
                response_pending_ = false;
            }
            if (first_pitch && is_descending_type(parameters_.type)) {
                const float ceiling = parameters_.type == FeedbackerType::MidToLow
                    ? 500.0F : 1200.0F;
                harmonic_multiplier_ = std::max(
                    1U, static_cast<std::uint32_t>(
                            std::floor(ceiling / tracked_frequency_hz_)));
                harmonic_descent_threshold_ = fast_envelope_ * 0.85F;
            }
            set_oscillator_frequency();
        }
    }

    have_crossing_ = true;
    last_crossing_sample_ = sample_index_;
    previous_analysis_sample_ = analysis_sample;
}

void Feedbacker::update_input_state(const float analysis_sample) noexcept {
    const float magnitude = std::abs(finite_sample(analysis_sample));
    fast_envelope_ += fast_envelope_alpha_ * (magnitude - fast_envelope_);
    slow_envelope_ += slow_envelope_alpha_ * (magnitude - slow_envelope_);

    const float onset_metric = std::max(0.0F, fast_envelope_ - slow_envelope_);
    const float onset_threshold = std::max(
        onset_threshold_linear_, slow_envelope_ * 0.45F);
    if (onset_metric < onset_threshold * 0.30F) {
        onset_armed_ = true;
    }
    if (onset_armed_ && fast_envelope_ >= silence_threshold_linear_ &&
        onset_metric >= onset_threshold) {
        handle_onset();
        onset_armed_ = false;
    }

    if (fast_envelope_ < silence_threshold_linear_) {
        offset_killed_ = false;
    } else if (slow_envelope_ >= silence_threshold_linear_ &&
               fast_envelope_ <= slow_envelope_ * offset_drop_ratio_) {
        offset_killed_ = true;
    }

    if (is_descending_type(parameters_.type) && have_tracked_pitch_ &&
        fast_envelope_ >= silence_threshold_linear_ &&
        harmonic_multiplier_ > 1U && harmonic_descent_threshold_ > 0.0F &&
        fast_envelope_ < harmonic_descent_threshold_) {
        --harmonic_multiplier_;
        harmonic_descent_threshold_ = std::max(
            silence_threshold_linear_, harmonic_descent_threshold_ * 0.70F);
        set_oscillator_frequency();
    }
}

float Feedbacker::next_oscillator_sample() noexcept {
    if (oscillator_frequency_hz_ <= 0.0F) return 0.0F;

    const float sample = oscillator_phase_sine_;
    const float next_sine = oscillator_phase_sine_ * oscillator_step_cosine_ +
                            oscillator_phase_cosine_ * oscillator_step_sine_;
    const float next_cosine = oscillator_phase_cosine_ * oscillator_step_cosine_ -
                              oscillator_phase_sine_ * oscillator_step_sine_;
    oscillator_phase_sine_ = next_sine;
    oscillator_phase_cosine_ = next_cosine;

    if (++normalization_counter_ >= kNormalizePeriod) {
        const float magnitude = std::sqrt(
            oscillator_phase_sine_ * oscillator_phase_sine_ +
            oscillator_phase_cosine_ * oscillator_phase_cosine_);
        if (magnitude > kMinimumAmplitude) {
            oscillator_phase_sine_ /= magnitude;
            oscillator_phase_cosine_ /= magnitude;
        }
        normalization_counter_ = 0U;
    }
    return sample;
}

void Feedbacker::process(std::span<float> interleaved,
                         const std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U || channels > 2U) return;
    if (retrigger_pending_) {
        handle_retrigger();
        retrigger_pending_ = false;
    }

    const std::size_t frames = interleaved.size() / channels;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const std::size_t offset = frame * channels;
        const float left = finite_sample(interleaved[offset]);
        const float right = channels == 2U
            ? finite_sample(interleaved[offset + 1U]) : left;
        const float analysis = channels == 2U
            ? (left + right) * 0.5F : left;

        update_input_state(analysis);
        update_pitch(analysis);

        const float target_envelope =
            fast_envelope_ >= silence_threshold_linear_ &&
                    have_tracked_pitch_ && !offset_killed_
                ? 1.0F : 0.0F;
        const float alpha = target_envelope > voice_envelope_
            ? attack_alpha_ : release_alpha_;
        voice_envelope_ += alpha * (target_envelope - voice_envelope_);
        voice_envelope_ = std::clamp(voice_envelope_, 0.0F, 1.0F);

        const float generated = next_oscillator_sample() * voice_envelope_ *
                                parameters_.feedback_gain;
        const float dry_gain = parameters_.dry_kill == FeedbackerDryKill::Off
            ? parameters_.dry_level : 0.0F;
        interleaved[offset] = std::clamp(
            finite_sample(left * dry_gain + generated), -1.0F, 1.0F);
        if (channels == 2U) {
            interleaved[offset + 1U] = std::clamp(
                finite_sample(right * dry_gain + generated), -1.0F, 1.0F);
        }
        ++sample_index_;
    }
}

void Feedbacker::process_bypassed_frame(
    const float dry_left, const float dry_right, float* output_left,
    float* output_right) noexcept {
    if (!parameters_.trails_on_bypass) {
        voice_envelope_ = 0.0F;
    } else {
        voice_envelope_ += release_alpha_ * (0.0F - voice_envelope_);
    }
    const float generated = parameters_.trails_on_bypass
        ? next_oscillator_sample() * voice_envelope_ * parameters_.feedback_gain
        : 0.0F;
    const bool kill_dry = parameters_.dry_kill == FeedbackerDryKill::Always;
    const float dry_gain = kill_dry ? 0.0F : 1.0F;
    *output_left = finite_sample(dry_left * dry_gain + generated);
    *output_right = finite_sample(dry_right * dry_gain + generated);
    ++sample_index_;
}

void Feedbacker::process_bypassed(std::span<float> interleaved,
                                  const std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U || channels > 2U) return;
    const std::size_t frames = interleaved.size() / channels;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const std::size_t offset = frame * channels;
        const float left = finite_sample(interleaved[offset]);
        const float right = channels == 2U
            ? finite_sample(interleaved[offset + 1U]) : left;
        float output_left = 0.0F;
        float output_right = 0.0F;
        process_bypassed_frame(left, right, &output_left, &output_right);
        interleaved[offset] = output_left;
        if (channels == 2U) interleaved[offset + 1U] = output_right;
    }
}

void Feedbacker::reset() noexcept {
    sample_index_ = 0U;
    onset_sample_index_ = 0U;
    last_crossing_sample_ = 0U;
    smoothed_period_samples_ = 0U;
    last_pitch_response_samples_ = 0U;
    normalization_counter_ = 0U;
    previous_analysis_sample_ = 0.0F;
    fast_envelope_ = 0.0F;
    slow_envelope_ = 0.0F;
    voice_envelope_ = 0.0F;
    tracked_frequency_hz_ = 0.0F;
    oscillator_frequency_hz_ = 0.0F;
    oscillator_phase_sine_ = 0.0F;
    oscillator_phase_cosine_ = 1.0F;
    oscillator_step_sine_ = 0.0F;
    oscillator_step_cosine_ = 1.0F;
    harmonic_descent_threshold_ = 0.0F;
    selected_interval_semitones_ = interval_semitones(parameters_.type);
    harmonic_multiplier_ = 1U;
    have_crossing_ = false;
    have_tracked_pitch_ = false;
    response_pending_ = false;
    onset_armed_ = true;
    offset_killed_ = false;
    retrigger_pending_ = false;
    random_state_ = 0x4D595DF4U;
}

} // namespace tabletfx::effects
