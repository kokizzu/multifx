#include "tabletfx/effects/dynamic_bloom.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>
#include <stdexcept>

namespace tabletfx::effects {
namespace {

constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMaximumSampleRate = 192000.0F;
constexpr float kTwoPi = 2.0F * std::numbers::pi_v<float>;
constexpr float kBloomMinimumFeedbackScale = 0.18F;
constexpr float kMotionFeedbackDepth = 0.10F;
constexpr float kOnsetThreshold = 0.005F;
constexpr float kSilenceThreshold = 0.001F;
constexpr float kSilenceRearmSeconds = 0.05F;

bool valid_rise_time(DynamicBloomRiseTime rise_time) noexcept {
    return rise_time == DynamicBloomRiseTime::Short ||
           rise_time == DynamicBloomRiseTime::Medium ||
           rise_time == DynamicBloomRiseTime::Long;
}

bool valid_sample_rate(float sample_rate) noexcept {
    return std::isfinite(sample_rate) &&
           sample_rate >= kMinimumSampleRate &&
           sample_rate <= kMaximumSampleRate;
}

float smoothing_coefficient(float sample_rate, float milliseconds) noexcept {
    const float seconds = std::max(milliseconds * 0.001F, 0.0001F);
    return std::exp(-1.0F / (sample_rate * seconds));
}

} // namespace

DynamicBloomReverb::DynamicBloomReverb(
    float sample_rate, std::uint16_t channels,
    DynamicBloomParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!valid_sample_rate(sample_rate_)) {
        throw std::invalid_argument(
            "Dynamic Bloom sample rate must be between 8 and 192 kHz");
    }
    if (channels_ != 1U && channels_ != 2U) {
        throw std::invalid_argument(
            "Dynamic Bloom supports mono or stereo processing");
    }

    predelay_capacity_frames_ =
        static_cast<std::size_t>(std::ceil(
            sample_rate_ * kMaximumPredelayMs / 1000.0F)) + 1U;
    predelay_buffer_.assign(predelay_capacity_frames_ * channels_, 0.0F);

    const std::size_t active_lines =
        static_cast<std::size_t>(channels_) * kLinesPerChannel;
    for (std::size_t line = 0U; line < active_lines; ++line) {
        const std::size_t channel = line / kLinesPerChannel;
        const float stereo_offset = channel == 0U ? 0.0F : 0.0017F;
        const float seconds =
            kLineSeconds[line % kLinesPerChannel] + stereo_offset;
        const auto length = std::max<std::size_t>(
            2U, static_cast<std::size_t>(
                    std::lround(sample_rate_ * seconds)));
        line_lengths_[line] = length;
        delay_lines_[line].assign(length, 0.0F);
    }

    configure(parameters);
}

std::string_view DynamicBloomReverb::id() const noexcept {
    return "dynamic-bloom-reverb";
}

std::size_t DynamicBloomReverb::memory_bytes() const noexcept {
    std::size_t samples = predelay_buffer_.capacity();
    for (const auto& line : delay_lines_) {
        samples += line.capacity();
    }
    return sizeof(*this) + samples * sizeof(float);
}

std::uint32_t DynamicBloomReverb::fixed_latency_samples() const noexcept {
    return 0U;
}

const DynamicBloomParameters& DynamicBloomReverb::parameters() const noexcept {
    return parameters_;
}

float DynamicBloomReverb::sample_rate() const noexcept {
    return sample_rate_;
}

std::uint16_t DynamicBloomReverb::channels() const noexcept {
    return channels_;
}

float DynamicBloomReverb::bounded(float value, float fallback, float minimum,
                                  float maximum) noexcept {
    if (!std::isfinite(value)) return fallback;
    return std::clamp(value, minimum, maximum);
}

float DynamicBloomReverb::finite_sample(float sample) const noexcept {
    if (!std::isfinite(sample)) return 0.0F;
    return std::clamp(sample, -kMaximumInputMagnitude,
                      kMaximumInputMagnitude);
}

std::size_t DynamicBloomReverb::predelay_samples() const noexcept {
    return static_cast<std::size_t>(
        std::lround(sample_rate_ * parameters_.predelay_ms / 1000.0F));
}

float DynamicBloomReverb::filter_wet(const float sample,
                                     const std::size_t channel) noexcept {
    if (channel >= wet_highpass_input_.size()) return 0.0F;

    const float input = std::clamp(
        std::isfinite(sample) ? sample : 0.0F,
        -kMaximumFeedbackState, kMaximumFeedbackState);
    const float highpassed = parameters_.low_cut_hz > 0.0F
        ? low_cut_alpha_ *
              (wet_highpass_output_[channel] + input -
               wet_highpass_input_[channel])
        : input;
    wet_highpass_input_[channel] = input;
    wet_highpass_output_[channel] = std::clamp(
        std::isfinite(highpassed) ? highpassed : 0.0F,
        -kMaximumFeedbackState, kMaximumFeedbackState);

    const float lowpassed = parameters_.high_cut_hz > 0.0F
        ? wet_lowpass_state_[channel] +
              high_cut_alpha_ *
                  (wet_highpass_output_[channel] -
                   wet_lowpass_state_[channel])
        : wet_highpass_output_[channel];
    wet_lowpass_state_[channel] = std::clamp(
        std::isfinite(lowpassed) ? lowpassed : 0.0F,
        -kMaximumFeedbackState, kMaximumFeedbackState);
    return wet_lowpass_state_[channel];
}

void DynamicBloomReverb::update_coefficients() noexcept {
    const float damping = std::min(
        parameters_.damping_hz, sample_rate_ * 0.49F);
    damping_alpha_ = 1.0F - std::exp(-kTwoPi * damping / sample_rate_);

    const float low_frequency = std::min(
        parameters_.low_freq_hz, sample_rate_ * 0.49F);
    low_gain_filter_alpha_ =
        1.0F - std::exp(-kTwoPi * low_frequency / sample_rate_);
    const float low_cut = std::min(
        parameters_.low_cut_hz, sample_rate_ * 0.49F);
    low_cut_alpha_ = std::exp(-kTwoPi * low_cut / sample_rate_);
    const float high_cut = std::min(
        parameters_.high_cut_hz, sample_rate_ * 0.49F);
    high_cut_alpha_ =
        1.0F - std::exp(-kTwoPi * high_cut / sample_rate_);

    motion_phase_step_ =
        kTwoPi * parameters_.mot_rate_hz / sample_rate_;
    if (!std::isfinite(motion_phase_) || motion_phase_ >= kTwoPi) {
        motion_phase_ = 0.0F;
    }

    duck_threshold_linear_ =
        std::pow(10.0F, parameters_.duck_threshold_db / 20.0F);
    duck_attack_coefficient_ =
        smoothing_coefficient(sample_rate_, parameters_.duck_attack_ms);
    duck_release_coefficient_ =
        smoothing_coefficient(sample_rate_, parameters_.duck_release_ms);

    const std::size_t active_lines =
        static_cast<std::size_t>(channels_) * kLinesPerChannel;
    for (std::size_t line = 0U; line < active_lines; ++line) {
        const float seconds =
            static_cast<float>(line_lengths_[line]) / sample_rate_;
        if (parameters_.infinite_decay) {
            feedback_gains_[line] = 1.0F;
            low_feedback_gains_[line] = 1.0F;
        } else {
            feedback_gains_[line] = std::pow(
                0.001F, seconds / parameters_.decay_seconds);
            // Project-authored interpretation: +/-6 dB doubles/halves the
            // low-band decay time. This remains a decay-time change, not a
            // direct feedback gain that could exceed unity.
            const float low_decay_seconds = parameters_.decay_seconds *
                std::exp2(parameters_.low_gain_db / 6.0F);
            low_feedback_gains_[line] = std::pow(
                0.001F, seconds / low_decay_seconds);
        }
    }
}

void DynamicBloomReverb::configure(
    DynamicBloomParameters requested) noexcept {
    const auto previous = parameters_;
    parameters_.decay_seconds = bounded(
        requested.decay_seconds, previous.decay_seconds,
        kMinimumDecaySeconds, kMaximumDecaySeconds);
    parameters_.infinite_decay = requested.infinite_decay;
    parameters_.rise_time = valid_rise_time(requested.rise_time)
                                ? requested.rise_time
                                : previous.rise_time;
    parameters_.duck_amount = bounded(
        requested.duck_amount, previous.duck_amount, 0.0F, 1.0F);
    parameters_.duck_threshold_db = bounded(
        requested.duck_threshold_db, previous.duck_threshold_db,
        -60.0F, -6.0F);
    parameters_.duck_attack_ms = bounded(
        requested.duck_attack_ms, previous.duck_attack_ms, 0.1F, 100.0F);
    parameters_.duck_release_ms = bounded(
        requested.duck_release_ms, previous.duck_release_ms, 5.0F, 2000.0F);
    parameters_.predelay_ms = bounded(
        requested.predelay_ms, previous.predelay_ms,
        0.0F, kMaximumPredelayMs);
    parameters_.damping_hz = bounded(
        requested.damping_hz, previous.damping_hz,
        kMinimumDampingHz, kMaximumDampingHz);
    parameters_.mot_rate_hz = bounded(
        requested.mot_rate_hz, previous.mot_rate_hz,
        0.0F, kMaximumMotionRateHz);
    parameters_.low_freq_hz = bounded(
        requested.low_freq_hz, previous.low_freq_hz,
        kMinimumLowFrequencyHz, kMaximumLowFrequencyHz);
    parameters_.low_gain_db = bounded(
        requested.low_gain_db, previous.low_gain_db,
        kMinimumLowGainDb, kMaximumLowGainDb);
    parameters_.low_cut_hz = bounded(
        requested.low_cut_hz, previous.low_cut_hz,
        0.0F, kMaximumCutHz);
    parameters_.high_cut_hz = bounded(
        requested.high_cut_hz, previous.high_cut_hz,
        0.0F, kMaximumCutHz);
    if (parameters_.low_cut_hz > 0.0F) {
        parameters_.low_cut_hz = std::max(
            parameters_.low_cut_hz, kMinimumCutHz);
    }
    if (parameters_.high_cut_hz > 0.0F) {
        parameters_.high_cut_hz = std::max(
            parameters_.high_cut_hz, kMinimumCutHz);
    }
    // Avoid an inverted wet passband. Keep the prior valid pair and let the
    // caller choose a non-overlapping pair explicitly.
    if (parameters_.low_cut_hz > 0.0F && parameters_.high_cut_hz > 0.0F &&
        parameters_.low_cut_hz >= parameters_.high_cut_hz) {
        parameters_.low_cut_hz = previous.low_cut_hz;
        parameters_.high_cut_hz = previous.high_cut_hz;
    }
    parameters_.diffusion = bounded(
        requested.diffusion, previous.diffusion, 0.0F, 1.0F);
    parameters_.mix = bounded(
        requested.mix, previous.mix, 0.0F, 1.0F);
    parameters_.level_db = bounded(
        requested.level_db, previous.level_db, -24.0F, 12.0F);
    parameters_.trails = requested.trails;
    if (parameters_.low_cut_hz != previous.low_cut_hz ||
        parameters_.high_cut_hz != previous.high_cut_hz) {
        wet_highpass_input_.fill(0.0F);
        wet_highpass_output_.fill(0.0F);
        wet_lowpass_state_.fill(0.0F);
    }
    update_coefficients();
}

float DynamicBloomReverb::rise_seconds() const noexcept {
    switch (parameters_.rise_time) {
    case DynamicBloomRiseTime::Short:
        return 0.15F;
    case DynamicBloomRiseTime::Medium:
        return 0.45F;
    case DynamicBloomRiseTime::Long:
        return 1.2F;
    }
    return 0.45F;
}

float DynamicBloomReverb::bloom_scale() const noexcept {
    if (!bloom_active_) return 1.0F;
    const float total_frames = sample_rate_ * rise_seconds();
    const float phase = std::clamp(
        static_cast<float>(bloom_age_frames_) /
            std::max(1.0F, total_frames),
        0.0F, 1.0F);
    const float smooth = phase * phase * (3.0F - 2.0F * phase);
    return kBloomMinimumFeedbackScale +
           (1.0F - kBloomMinimumFeedbackScale) * smooth;
}

float DynamicBloomReverb::duck_scale() const noexcept {
    const float pressure = std::clamp(
        (duck_envelope_ - duck_threshold_linear_) /
            std::max(1.0e-6F, 1.0F - duck_threshold_linear_),
        0.0F, 1.0F);
    return 1.0F - parameters_.duck_amount * pressure;
}

float DynamicBloomReverb::motion_scale() const noexcept {
    if (parameters_.mot_rate_hz <= 0.0F) return 1.0F;
    // The manual names a motion rate but gives no depth control. A fixed,
    // project-authored attenuation range (0.90–1.00) keeps feedback bounded.
    const float phase = 0.5F * (1.0F + std::sin(motion_phase_));
    return 1.0F - kMotionFeedbackDepth * (1.0F - phase);
}

void DynamicBloomReverb::clear_state() noexcept {
    for (auto& line : delay_lines_) {
        std::fill(line.begin(), line.end(), 0.0F);
    }
    std::fill(predelay_buffer_.begin(), predelay_buffer_.end(), 0.0F);
    line_positions_.fill(0U);
    damping_state_.fill(0.0F);
    low_gain_filter_state_.fill(0.0F);
    predelay_position_ = 0U;
    bloom_age_frames_ = 0U;
    silence_frames_ = 0U;
    duck_envelope_ = 0.0F;
    motion_phase_ = 0.0F;
    wet_highpass_input_.fill(0.0F);
    wet_highpass_output_.fill(0.0F);
    wet_lowpass_state_.fill(0.0F);
    bloom_active_ = false;
    onset_armed_ = true;
}

void DynamicBloomReverb::reset() noexcept {
    clear_state();
}

void DynamicBloomReverb::process_frame(
    float input_left, float input_right, float& wet_left, float& wet_right,
    bool accept_input) noexcept {
    const float peak = std::max(std::abs(input_left), std::abs(input_right));
    if (accept_input) {
        if (onset_armed_ && peak >= kOnsetThreshold) {
            bloom_active_ = true;
            bloom_age_frames_ = 0U;
            onset_armed_ = false;
        }
        if (peak < kSilenceThreshold) {
            ++silence_frames_;
            if (silence_frames_ >= static_cast<std::size_t>(
                                      sample_rate_ * kSilenceRearmSeconds)) {
                onset_armed_ = true;
            }
        } else {
            silence_frames_ = 0U;
        }
    }

    const float attack_or_release =
        peak > duck_envelope_ ? duck_attack_coefficient_
                              : duck_release_coefficient_;
    duck_envelope_ += (1.0F - attack_or_release) *
                      (peak - duck_envelope_);

    float source[2] = {input_left, input_right};
    const std::size_t delay = predelay_samples();
    if (delay > 0U) {
        const std::size_t read_frame =
            (predelay_position_ + predelay_capacity_frames_ - delay) %
            predelay_capacity_frames_;
        source[0] =
            predelay_buffer_[read_frame * channels_];
        if (channels_ == 2U) {
            source[1] =
                predelay_buffer_[read_frame * channels_ + 1U];
        }
    }
    predelay_buffer_[predelay_position_ * channels_] =
        std::clamp(input_left, -kMaximumFeedbackState, kMaximumFeedbackState);
    if (channels_ == 2U) {
        predelay_buffer_[predelay_position_ * channels_ + 1U] =
            std::clamp(input_right, -kMaximumFeedbackState,
                       kMaximumFeedbackState);
    }
    predelay_position_ =
        (predelay_position_ + 1U) % predelay_capacity_frames_;

    float filtered_taps[kLineCount]{};
    float sums[2] = {0.0F, 0.0F};
    const std::size_t active_lines =
        static_cast<std::size_t>(channels_) * kLinesPerChannel;
    for (std::size_t line = 0U; line < active_lines; ++line) {
        const float tap = delay_lines_[line][line_positions_[line]];
        damping_state_[line] += damping_alpha_ *
                                (tap - damping_state_[line]);
        filtered_taps[line] = damping_state_[line];
        const std::size_t channel = line / kLinesPerChannel;
        sums[channel] += tap;
    }

    const float bloom = bloom_scale();
    const float duck = duck_scale();
    const float motion = motion_scale();
    for (std::size_t line = 0U; line < active_lines; ++line) {
        const std::size_t channel = line / kLinesPerChannel;
        float sum = 0.0F;
        const std::size_t first_line = channel * kLinesPerChannel;
        for (std::size_t index = 0U; index < kLinesPerChannel; ++index) {
            sum += filtered_taps[first_line + index];
        }
        const float average = sum * 0.25F;
        const float tap = filtered_taps[line];
        const float householder = 2.0F * average - tap;
        const float scattered =
            tap + parameters_.diffusion * (householder - tap);
        low_gain_filter_state_[line] = std::clamp(
            low_gain_filter_state_[line] + low_gain_filter_alpha_ *
                (scattered - low_gain_filter_state_[line]),
            -kMaximumFeedbackState, kMaximumFeedbackState);
        const float low_band = low_gain_filter_state_[line];
        const float high_band = scattered - low_band;
        const float input = channel == 0U ? source[0] : source[1];
        const float input_feed = input * 0.5F;
        const float band_feedback = feedback_gains_[line] * high_band +
                                    low_feedback_gains_[line] * low_band;
        const float dynamic_feedback = bloom * duck * motion;
        const float next = input_feed + dynamic_feedback * band_feedback;
        const std::size_t position = line_positions_[line];
        delay_lines_[line][position] =
            std::isfinite(next)
                ? std::clamp(next, -kMaximumFeedbackState,
                             kMaximumFeedbackState)
                : 0.0F;
        line_positions_[line] =
            (position + 1U) % line_lengths_[line];
    }

    wet_left = sums[0] * 0.25F;
    wet_right = channels_ == 2U ? sums[1] * 0.25F : wet_left;
    wet_left = filter_wet(wet_left, 0U);
    wet_right = channels_ == 2U ? filter_wet(wet_right, 1U) : wet_left;

    motion_phase_ += motion_phase_step_;
    if (motion_phase_ >= kTwoPi) motion_phase_ -= kTwoPi;

    if (bloom_active_) {
        ++bloom_age_frames_;
        if (static_cast<float>(bloom_age_frames_) >=
            sample_rate_ * rise_seconds()) {
            bloom_active_ = false;
        }
    }
}

void DynamicBloomReverb::process(std::span<float> interleaved,
                                 std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U ||
        interleaved.size() % channels != 0U) {
        return;
    }

    const float level = std::pow(10.0F, parameters_.level_db / 20.0F);
    for (std::size_t frame = 0U; frame < interleaved.size() / channels_;
         ++frame) {
        const std::size_t offset = frame * channels_;
        const float dry_left = finite_sample(interleaved[offset]);
        const float dry_right = channels_ == 2U
                                    ? finite_sample(interleaved[offset + 1U])
                                    : dry_left;
        float wet_left = 0.0F;
        float wet_right = 0.0F;
        process_frame(dry_left, dry_right, wet_left, wet_right, true);
        const float output_left =
            ((1.0F - parameters_.mix) * dry_left +
             parameters_.mix * wet_left) * level;
        interleaved[offset] =
            std::isfinite(output_left) ? output_left : 0.0F;
        if (channels_ == 2U) {
            const float output_right =
                ((1.0F - parameters_.mix) * dry_right +
                 parameters_.mix * wet_right) * level;
            interleaved[offset + 1U] =
                std::isfinite(output_right) ? output_right : 0.0F;
        }
    }
}

void DynamicBloomReverb::process_bypassed(
    std::span<float> interleaved, std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U ||
        interleaved.size() % channels != 0U) {
        return;
    }
    if (!parameters_.trails) {
        clear_state();
        return;
    }

    const float level = std::pow(10.0F, parameters_.level_db / 20.0F);
    for (std::size_t frame = 0U; frame < interleaved.size() / channels_;
         ++frame) {
        const std::size_t offset = frame * channels_;
        const float dry_left = finite_sample(interleaved[offset]);
        const float dry_right = channels_ == 2U
                                    ? finite_sample(interleaved[offset + 1U])
                                    : dry_left;
        float wet_left = 0.0F;
        float wet_right = 0.0F;
        process_frame(0.0F, 0.0F, wet_left, wet_right, false);
        const float output_left = dry_left + wet_left * level;
        interleaved[offset] =
            std::isfinite(output_left) ? output_left : 0.0F;
        if (channels_ == 2U) {
            const float output_right = dry_right + wet_right * level;
            interleaved[offset + 1U] =
                std::isfinite(output_right) ? output_right : 0.0F;
        }
    }
}

} // namespace tabletfx::effects
