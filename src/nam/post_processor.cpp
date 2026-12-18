#include "tabletfx/nam/post_processor.hpp"

#include <algorithm>
#include <array>
#include <cmath>

namespace tabletfx::nam {
namespace {

constexpr double kPi = 3.141592653589793238462643383279502884;
constexpr double kShelfSlope = 0.707106781186547524400844362104849039;
constexpr double kCutQ = 0.707106781186547524400844362104849039;

[[nodiscard]] bool in_range(float value, float minimum, float maximum) noexcept {
    return std::isfinite(value) && value >= minimum && value <= maximum;
}

[[nodiscard]] double bounded_frequency(double frequency,
                                       double sample_rate) noexcept {
    return std::clamp(frequency, 1.0, sample_rate * 0.45);
}

} // namespace

float amp_normalization_adjustment_db(
    std::optional<double> loudness_db, float trim_db) noexcept {
    float correction = 0.0F;
    if (loudness_db.has_value() && std::isfinite(*loudness_db) &&
        *loudness_db >= -100.0 && *loudness_db <= 0.0) {
        correction = static_cast<float>(std::clamp(
            PostProcessor::kTargetLoudnessDb - *loudness_db, -12.0, 12.0));
    }
    if (std::isfinite(trim_db) && trim_db >= -24.0F && trim_db <= 24.0F) {
        correction += trim_db;
    }
    return correction;
}

bool valid_post_processing_options(
    const PostProcessingOptions& options) noexcept {
    const AmpEqSettings& eq = options.amp_eq;
    if (!in_range(options.normalization_trim_db, -24.0F, 24.0F)) return false;
    for (float gain : {eq.bass_db, eq.mid_db, eq.treble_db,
                       eq.low_mid_db, eq.presence_db}) {
        if (!in_range(gain, -12.0F, 12.0F)) return false;
    }
    if (!in_range(options.tone_tilt_gain_db, -6.0F, 6.0F)) return false;
    return in_range(eq.low_cut_hz, 20.0F, 500.0F) &&
        in_range(eq.high_cut_hz, 2000.0F, 20000.0F) &&
        in_range(eq.low_mid_hz, 80.0F, 2000.0F) &&
        in_range(eq.low_mid_q, 0.3F, 4.0F) &&
        in_range(eq.presence_hz, 400.0F, 12000.0F) &&
        in_range(eq.presence_q, 0.3F, 4.0F) &&
        in_range(eq.depth_db, -6.0F, 6.0F) &&
        in_range(eq.depth_hz, 40.0F, 250.0F);
}

bool PostProcessor::prepare(
    double sample_rate_hz, std::optional<double> loudness_db,
    const PostProcessingOptions& options) noexcept {
    if (!std::isfinite(sample_rate_hz) || sample_rate_hz < 8000.0 ||
        sample_rate_hz > 384000.0 || !valid_post_processing_options(options)) {
        return false;
    }

    sample_rate_hz_ = sample_rate_hz;
    normalization_adjustment_db_ = options.normalization_enabled
        ? amp_normalization_adjustment_db(loudness_db,
                                          options.normalization_trim_db)
        : 0.0F;
    normalization_gain_ = 1.0F;
    normalization_target_ = std::pow(
        10.0F, normalization_adjustment_db_ / 20.0F);
    normalization_remaining_ = 0U;
    normalization_step_ = 0.0F;
    normalization_active_ = options.normalization_enabled &&
        normalization_adjustment_db_ != 0.0F;
    if (normalization_active_) {
        normalization_remaining_ = static_cast<std::size_t>(
            std::ceil(sample_rate_hz_ * kSmoothingSeconds));
        normalization_step_ = (normalization_target_ - 1.0F) /
            static_cast<float>(normalization_remaining_);
    } else {
        normalization_target_ = 1.0F;
    }

    tone_tilt_ = ShelfTiltEQ(
        static_cast<float>(sample_rate_hz_), 1U, ShelfTiltMode::ToneTilt,
        ShelfTiltEQ::kToneTiltPivotHz, options.tone_tilt_gain_db);
    tone_tilt_active_ = options.tone_tilt_gain_db != 0.0F;

    filter_count_ = 0U;
    eq_mix_ = 0.0F;
    eq_mix_step_ = 0.0F;
    eq_mix_remaining_ = 0U;
    eq_active_ = false;
    for (Biquad& filter : filters_) filter = {};

    const AmpEqSettings& eq = options.amp_eq;
    if (!eq.enabled) return true;

    bool valid = true;
    if (eq.bass_db != 0.0F) {
        Biquad filter;
        valid = make_low_shelf(sample_rate_hz_, 150.0, eq.bass_db, filter);
        if (valid) append_filter(filter);
    }
    if (valid && eq.mid_db != 0.0F) {
        Biquad filter;
        valid = make_peak(sample_rate_hz_, 425.0, eq.mid_db, 1.0, filter);
        if (valid) append_filter(filter);
    }
    if (valid && eq.treble_db != 0.0F) {
        Biquad filter;
        valid = make_high_shelf(sample_rate_hz_, 1800.0, eq.treble_db, filter);
        if (valid) append_filter(filter);
    }
    if (valid && eq.low_cut_enabled) {
        Biquad filter;
        valid = make_high_pass(sample_rate_hz_, eq.low_cut_hz, filter);
        if (valid) append_filter(filter);
    }
    if (valid && eq.high_cut_enabled) {
        Biquad filter;
        valid = make_low_pass(sample_rate_hz_, eq.high_cut_hz, filter);
        if (valid) append_filter(filter);
    }
    if (valid && eq.low_mid_db != 0.0F) {
        Biquad filter;
        valid = make_peak(sample_rate_hz_, eq.low_mid_hz, eq.low_mid_db,
                          eq.low_mid_q, filter);
        if (valid) append_filter(filter);
    }
    if (valid && eq.presence_db != 0.0F) {
        Biquad filter;
        valid = make_peak(sample_rate_hz_, eq.presence_hz, eq.presence_db,
                          eq.presence_q, filter);
        if (valid) append_filter(filter);
    }
    if (valid && eq.depth_db != 0.0F) {
        Biquad filter;
        valid = make_low_shelf(sample_rate_hz_, eq.depth_hz, eq.depth_db, filter);
        if (valid) append_filter(filter);
    }
    if (!valid) {
        filter_count_ = 0U;
        normalization_active_ = false;
        return false;
    }

    eq_active_ = filter_count_ > 0U;
    if (eq_active_) {
        eq_mix_remaining_ = static_cast<std::size_t>(
            std::ceil(sample_rate_hz_ * kSmoothingSeconds));
        eq_mix_step_ = 1.0F / static_cast<float>(eq_mix_remaining_);
    }
    return true;
}

void PostProcessor::process(std::span<float> mono_samples) noexcept {
    for (float& sample : mono_samples) {
        float value = sample;
        if (eq_active_) {
            float filtered = value;
            for (std::size_t index = 0U; index < filter_count_; ++index) {
                filtered = filters_[index].process(filtered);
            }
            if (eq_mix_remaining_ > 0U) {
                eq_mix_ = std::min(1.0F, eq_mix_ + eq_mix_step_);
                --eq_mix_remaining_;
                if (eq_mix_remaining_ == 0U) eq_mix_ = 1.0F;
            }
            value += (filtered - value) * eq_mix_;
        }
        if (normalization_active_) {
            if (normalization_remaining_ > 0U) {
                normalization_gain_ += normalization_step_;
                --normalization_remaining_;
                if (normalization_remaining_ == 0U) {
                    normalization_gain_ = normalization_target_;
                }
            }
            value *= normalization_gain_;
        }
        // Advance the 1 kHz TPT state even at neutral gain. This keeps the
        // filter warm so an off-callback parameter update can ramp smoothly
        // without an activation transient.
        (void)tone_tilt_.next_tone_tilt_gain();
        value = tone_tilt_.process_tone_tilt(
            value, tone_tilt_.states_[0]);
        sample = value;
    }
}

void PostProcessor::set_tone_tilt_target_gain(float linear_gain) noexcept {
    tone_tilt_active_ = true;
    tone_tilt_.set_tone_tilt_target_gain(linear_gain);
}

void PostProcessor::reset() noexcept {
    for (Biquad& filter : filters_) filter.clear();
    eq_mix_ = eq_active_ ? 0.0F : 1.0F;
    eq_mix_remaining_ = eq_active_
        ? static_cast<std::size_t>(std::ceil(sample_rate_hz_ * kSmoothingSeconds))
        : 0U;
    eq_mix_step_ = eq_mix_remaining_ > 0U
        ? 1.0F / static_cast<float>(eq_mix_remaining_) : 0.0F;
    normalization_gain_ = 1.0F;
    normalization_remaining_ = normalization_active_
        ? static_cast<std::size_t>(std::ceil(sample_rate_hz_ * kSmoothingSeconds))
        : 0U;
    normalization_step_ = normalization_remaining_ > 0U
        ? (normalization_target_ - 1.0F) /
            static_cast<float>(normalization_remaining_)
        : 0.0F;
    tone_tilt_.reset();
}

float PostProcessor::Biquad::process(float input) noexcept {
    const double value = static_cast<double>(input);
    const double output = b0 * value + z1;
    z1 = b1 * value - a1 * output + z2;
    z2 = b2 * value - a2 * output;
    return static_cast<float>(output);
}

void PostProcessor::append_filter(const Biquad& filter) noexcept {
    if (filter_count_ < std::size(filters_)) {
        filters_[filter_count_] = filter;
        ++filter_count_;
    }
}

bool PostProcessor::make_low_shelf(
    double rate, double frequency, double gain_db, Biquad& output) noexcept {
    const double w = 2.0 * kPi * bounded_frequency(frequency, rate) / rate;
    const double c = std::cos(w);
    const double s = std::sin(w);
    const double a = std::pow(10.0, gain_db / 40.0);
    const double alpha = s * 0.5 * std::sqrt(
        (a + 1.0 / a) * (1.0 / kShelfSlope - 1.0) + 2.0);
    const double beta = 2.0 * std::sqrt(a) * alpha;
    const double b0 = a * ((a + 1.0) - (a - 1.0) * c + beta);
    const double b1 = 2.0 * a * ((a - 1.0) - (a + 1.0) * c);
    const double b2 = a * ((a + 1.0) - (a - 1.0) * c - beta);
    const double a0 = (a + 1.0) + (a - 1.0) * c + beta;
    const double a1 = -2.0 * ((a - 1.0) + (a + 1.0) * c);
    const double a2 = (a + 1.0) + (a - 1.0) * c - beta;
    if (!(a0 > 0.0) || !std::isfinite(a0)) return false;
    output = {b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0, 0.0, 0.0};
    return true;
}

bool PostProcessor::make_high_shelf(
    double rate, double frequency, double gain_db, Biquad& output) noexcept {
    const double w = 2.0 * kPi * bounded_frequency(frequency, rate) / rate;
    const double c = std::cos(w);
    const double s = std::sin(w);
    const double a = std::pow(10.0, gain_db / 40.0);
    const double alpha = s * 0.5 * std::sqrt(
        (a + 1.0 / a) * (1.0 / kShelfSlope - 1.0) + 2.0);
    const double beta = 2.0 * std::sqrt(a) * alpha;
    const double b0 = a * ((a + 1.0) + (a - 1.0) * c + beta);
    const double b1 = -2.0 * a * ((a - 1.0) + (a + 1.0) * c);
    const double b2 = a * ((a + 1.0) + (a - 1.0) * c - beta);
    const double a0 = (a + 1.0) - (a - 1.0) * c + beta;
    const double a1 = 2.0 * ((a - 1.0) - (a + 1.0) * c);
    const double a2 = (a + 1.0) - (a - 1.0) * c - beta;
    if (!(a0 > 0.0) || !std::isfinite(a0)) return false;
    output = {b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0, 0.0, 0.0};
    return true;
}

bool PostProcessor::make_peak(
    double rate, double frequency, double gain_db, double q,
    Biquad& output) noexcept {
    const double w = 2.0 * kPi * bounded_frequency(frequency, rate) / rate;
    const double c = std::cos(w);
    const double a = std::pow(10.0, gain_db / 40.0);
    const double alpha = std::sin(w) / (2.0 * q);
    const double a0 = 1.0 + alpha / a;
    if (!(a0 > 0.0) || !std::isfinite(a0)) return false;
    output = {(1.0 + alpha * a) / a0, (-2.0 * c) / a0,
              (1.0 - alpha * a) / a0, (-2.0 * c) / a0,
              (1.0 - alpha / a) / a0, 0.0, 0.0};
    return true;
}

bool PostProcessor::make_low_pass(
    double rate, double frequency, Biquad& output) noexcept {
    const double w = 2.0 * kPi * bounded_frequency(frequency, rate) / rate;
    const double c = std::cos(w);
    const double alpha = std::sin(w) / (2.0 * kCutQ);
    const double a0 = 1.0 + alpha;
    if (!(a0 > 0.0) || !std::isfinite(a0)) return false;
    output = {(1.0 - c) * 0.5 / a0, (1.0 - c) / a0,
              (1.0 - c) * 0.5 / a0, (-2.0 * c) / a0,
              (1.0 - alpha) / a0, 0.0, 0.0};
    return true;
}

bool PostProcessor::make_high_pass(
    double rate, double frequency, Biquad& output) noexcept {
    const double w = 2.0 * kPi * bounded_frequency(frequency, rate) / rate;
    const double c = std::cos(w);
    const double alpha = std::sin(w) / (2.0 * kCutQ);
    const double a0 = 1.0 + alpha;
    if (!(a0 > 0.0) || !std::isfinite(a0)) return false;
    output = {(1.0 + c) * 0.5 / a0, -(1.0 + c) / a0,
              (1.0 + c) * 0.5 / a0, (-2.0 * c) / a0,
              (1.0 - alpha) / a0, 0.0, 0.0};
    return true;
}

} // namespace tabletfx::nam
