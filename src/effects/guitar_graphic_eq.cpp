#include "tabletfx/effects/guitar_graphic_eq.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace tabletfx {
namespace {

constexpr float kDefaultSampleRate = 48000.0F;
constexpr float kMinimumSampleRate = 16000.0F;
constexpr float kMaximumSampleRate = 384000.0F;
constexpr float kFiveBandQ = 1.0F;
constexpr float kSevenBandQ = 1.41421356F;
constexpr float kTenBandQ = 1.0F;
constexpr float kVariableQMinimumScale = 0.5F;
constexpr float kMaximumShelfSlope = 1.0F;
constexpr float kDenormalThreshold = 1.0e-20F;
constexpr double kPi = 3.141592653589793238462643383279502884;

float valid_sample_rate(float sample_rate) noexcept {
    if (!std::isfinite(sample_rate) || sample_rate < kMinimumSampleRate ||
        sample_rate > kMaximumSampleRate) {
        return kDefaultSampleRate;
    }
    return sample_rate;
}

std::uint16_t valid_channels(std::uint16_t channels) noexcept {
    return channels == 1 ? 1 : 2;
}

float bounded_gain(float gain_db) noexcept {
    if (!std::isfinite(gain_db)) {
        return 0.0F;
    }
    return std::clamp(gain_db, GuitarGraphicEQ::kMinimumGainDb,
                      GuitarGraphicEQ::kMaximumGainDb);
}

} // namespace

GuitarGraphicEQ::GuitarGraphicEQ(float sample_rate, std::uint16_t channels,
                                 GuitarGraphicEQLayout layout) noexcept
    : sample_rate_(valid_sample_rate(sample_rate)),
      channels_(valid_channels(channels)),
      layout_(valid_layout(layout)),
      band_count_(band_count_for_layout(layout_)) {
    rebuild_coefficients();
}

std::string_view GuitarGraphicEQ::id() const noexcept {
    return "guitar-graphic-eq";
}

std::size_t GuitarGraphicEQ::memory_bytes() const noexcept {
    return sizeof(*this);
}

float GuitarGraphicEQ::sample_rate() const noexcept {
    return sample_rate_;
}

std::uint16_t GuitarGraphicEQ::channels() const noexcept {
    return channels_;
}

GuitarGraphicEQLayout GuitarGraphicEQ::layout() const noexcept {
    return layout_;
}

GuitarGraphicEQBandwidthMode GuitarGraphicEQ::bandwidth_mode() const noexcept {
    return bandwidth_mode_;
}

GuitarGraphicEQOuterBandMode GuitarGraphicEQ::outer_band_mode() const noexcept {
    return outer_band_mode_;
}

float GuitarGraphicEQ::master_q() const noexcept {
    return master_q_;
}

std::size_t GuitarGraphicEQ::band_count() const noexcept {
    return band_count_;
}

float GuitarGraphicEQ::band_frequency_hz(std::size_t band) const noexcept {
    if (band >= band_count_) {
        return 0.0F;
    }
    return std::min(center_frequency_hz(layout_, band), sample_rate_ * 0.45F);
}

float GuitarGraphicEQ::band_gain_db(std::size_t band) const noexcept {
    if (band >= band_count_) {
        return 0.0F;
    }
    return gains_db_[band];
}

bool GuitarGraphicEQ::set_band_gain_db(std::size_t band, float gain_db) noexcept {
    if (band >= band_count_) {
        return false;
    }
    gains_db_[band] = bounded_gain(gain_db);
    rebuild_coefficients();
    return true;
}

void GuitarGraphicEQ::set_layout(GuitarGraphicEQLayout layout) noexcept {
    layout = valid_layout(layout);
    if (layout == layout_) {
        return;
    }
    layout_ = layout;
    band_count_ = band_count_for_layout(layout_);
    gains_db_.fill(0.0F);
    rebuild_coefficients();
}

void GuitarGraphicEQ::set_bandwidth_mode(
    GuitarGraphicEQBandwidthMode mode) noexcept {
    if (mode != GuitarGraphicEQBandwidthMode::ConstantQ &&
        mode != GuitarGraphicEQBandwidthMode::VariableQ) {
        mode = GuitarGraphicEQBandwidthMode::ConstantQ;
    }
    if (mode == bandwidth_mode_) {
        return;
    }
    bandwidth_mode_ = mode;
    rebuild_coefficients();
}

void GuitarGraphicEQ::set_outer_band_mode(
    GuitarGraphicEQOuterBandMode mode) noexcept {
    if (mode != GuitarGraphicEQOuterBandMode::Peaking &&
        mode != GuitarGraphicEQOuterBandMode::Shelving) {
        mode = GuitarGraphicEQOuterBandMode::Peaking;
    }
    if (mode == outer_band_mode_) {
        return;
    }
    outer_band_mode_ = mode;
    rebuild_coefficients();
}

void GuitarGraphicEQ::set_master_q(float q) noexcept {
    if (!std::isfinite(q)) {
        return;
    }
    const float bounded_q = std::clamp(q, kMinimumMasterQ, kMaximumMasterQ);
    if (bounded_q == master_q_) {
        return;
    }
    master_q_ = bounded_q;
    rebuild_coefficients();
}

void GuitarGraphicEQ::set_parameters(
    const GuitarGraphicEQParameters& parameters, bool smooth) noexcept {
    const GuitarGraphicEQLayout next_layout = valid_layout(parameters.layout);
    const GuitarGraphicEQBandwidthMode next_bandwidth_mode =
        parameters.bandwidth_mode == GuitarGraphicEQBandwidthMode::VariableQ
            ? GuitarGraphicEQBandwidthMode::VariableQ
            : GuitarGraphicEQBandwidthMode::ConstantQ;
    const GuitarGraphicEQOuterBandMode next_outer_band_mode =
        parameters.outer_band_mode == GuitarGraphicEQOuterBandMode::Shelving
            ? GuitarGraphicEQOuterBandMode::Shelving
            : GuitarGraphicEQOuterBandMode::Peaking;
    const float next_master_q = std::isfinite(parameters.master_q)
        ? std::clamp(parameters.master_q, kMinimumMasterQ, kMaximumMasterQ)
        : master_q_;
    std::array<float, kMaximumBands> next_gains{};
    bool changed = next_layout != layout_ ||
        next_bandwidth_mode != bandwidth_mode_ ||
        next_outer_band_mode != outer_band_mode_ ||
        next_master_q != master_q_;
    for (std::size_t band = 0; band < kMaximumBands; ++band) {
        next_gains[band] = bounded_gain(parameters.gains_db[band]);
        changed = changed || next_gains[band] != gains_db_[band];
    }
    if (!changed) {
        if (!smooth) reset();
        return;
    }

    const bool already_transitioning =
        parameter_transition_remaining_frames_ > 0U;
    if (smooth && !already_transitioning) {
        previous_band_count_ = band_count_;
        previous_gains_db_ = gains_db_;
        previous_coefficients_ = coefficients_;
        previous_states_ = states_;
    }

    layout_ = next_layout;
    bandwidth_mode_ = next_bandwidth_mode;
    outer_band_mode_ = next_outer_band_mode;
    master_q_ = next_master_q;
    band_count_ = band_count_for_layout(layout_);
    gains_db_ = next_gains;
    if (smooth) states_ = {};
    calculate_coefficients();

    if (smooth) {
        if (!already_transitioning) {
            parameter_transition_remaining_frames_ = kParameterTransitionFrames;
        }
    } else {
        reset();
    }
}

std::size_t GuitarGraphicEQ::parameter_transition_remaining_frames() const noexcept {
    return parameter_transition_remaining_frames_;
}

void GuitarGraphicEQ::process(std::span<float> interleaved,
                              std::uint16_t channels) noexcept {
    if (channels == 0 || channels != channels_) {
        return;
    }

    const std::size_t frames = interleaved.size() / channels_;
    const auto run_path = [](float& value,
                                 const std::array<Coefficients, kMaximumBands>& coefficients,
                                 const std::array<float, kMaximumBands>& gains,
                                 ChannelState& state,
                                 std::size_t active_bands) noexcept {
        for (std::size_t band = 0; band < active_bands; ++band) {
            if (gains[band] == 0.0F) continue;
            if (!process_section(value, coefficients[band], state.bands[band])) {
                return false;
            }
        }
        return std::isfinite(value);
    };
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const bool transitioning = parameter_transition_remaining_frames_ > 0U;
        const float transition_mix = transitioning
            ? static_cast<float>(kParameterTransitionFrames -
                                 parameter_transition_remaining_frames_ + 1U) /
                  static_cast<float>(kParameterTransitionFrames)
            : 1.0F;
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const std::size_t index = frame * channels_ + channel;
            float& sample = interleaved[index];
            if (!std::isfinite(sample)) {
                sample = 0.0F;
                reset_channel(channel);
                continue;
            }
            const float input = sample;
            float current = input;
            bool valid = run_path(current, coefficients_, gains_db_,
                                  states_[channel], band_count_);
            if (transitioning) {
                float previous = input;
                valid = run_path(previous, previous_coefficients_,
                                 previous_gains_db_, previous_states_[channel],
                                 previous_band_count_) && valid;
                if (valid) {
                    sample = previous * (1.0F - transition_mix) +
                             current * transition_mix;
                }
            } else if (valid) {
                sample = current;
            }
            if (!valid || !std::isfinite(sample)) {
                sample = 0.0F;
                reset_channel(channel);
            }
        }
        if (transitioning) --parameter_transition_remaining_frames_;
    }
}

void GuitarGraphicEQ::reset() noexcept {
    for (ChannelState& state : states_) {
        state = {};
    }
    for (ChannelState& state : previous_states_) {
        state = {};
    }
    parameter_transition_remaining_frames_ = 0U;
}

float GuitarGraphicEQ::center_frequency_hz(GuitarGraphicEQLayout layout,
                                           std::size_t band) noexcept {
    constexpr std::array<float, 5> kFiveBandCenters{
        100.0F, 250.0F, 630.0F, 1600.0F, 4000.0F,
    };
    constexpr std::array<float, 7> kSevenBandCenters{
        100.0F, 200.0F, 400.0F, 800.0F, 1600.0F, 3200.0F, 6400.0F,
    };
    constexpr std::array<float, 10> kTenBandCenters{
        31.5F, 63.0F, 125.0F, 250.0F, 500.0F,
        1000.0F, 2000.0F, 4000.0F, 8000.0F, 16000.0F,
    };
    if (layout == GuitarGraphicEQLayout::FiveBand) {
        return band < kFiveBandCenters.size() ? kFiveBandCenters[band] : 0.0F;
    }
    if (layout == GuitarGraphicEQLayout::TenBand) {
        return band < kTenBandCenters.size() ? kTenBandCenters[band] : 0.0F;
    }
    return band < kSevenBandCenters.size() ? kSevenBandCenters[band] : 0.0F;
}

std::size_t GuitarGraphicEQ::band_count_for_layout(
    GuitarGraphicEQLayout layout) noexcept {
    if (layout == GuitarGraphicEQLayout::FiveBand) return 5;
    if (layout == GuitarGraphicEQLayout::TenBand) return 10;
    return 7;
}

GuitarGraphicEQLayout GuitarGraphicEQ::valid_layout(
    GuitarGraphicEQLayout layout) noexcept {
    switch (layout) {
    case GuitarGraphicEQLayout::FiveBand:
    case GuitarGraphicEQLayout::SevenBand:
    case GuitarGraphicEQLayout::TenBand:
        return layout;
    }
    return GuitarGraphicEQLayout::SevenBand;
}

float GuitarGraphicEQ::q_for_band(std::size_t band) const noexcept {
    float base_q = kSevenBandQ;
    if (layout_ == GuitarGraphicEQLayout::FiveBand) {
        base_q = kFiveBandQ;
    } else if (layout_ == GuitarGraphicEQLayout::TenBand) {
        base_q = kTenBandQ;
    }

    float gain_scale = 1.0F;
    if (bandwidth_mode_ == GuitarGraphicEQBandwidthMode::VariableQ) {
        const float normalized_gain = std::abs(gains_db_[band]) /
                                      kMaximumGainDb;
        gain_scale = kVariableQMinimumScale +
                     (1.0F - kVariableQMinimumScale) * normalized_gain;
    }
    return std::clamp(base_q * master_q_ * gain_scale, 0.125F, 16.0F);
}

float GuitarGraphicEQ::shelf_slope_for_band(std::size_t band) const noexcept {
    float gain_scale = 1.0F;
    if (bandwidth_mode_ == GuitarGraphicEQBandwidthMode::VariableQ) {
        const float normalized_gain = std::abs(gains_db_[band]) /
                                      kMaximumGainDb;
        gain_scale = kVariableQMinimumScale +
                     (1.0F - kVariableQMinimumScale) * normalized_gain;
    }
    const float master_slope = master_q_ / (1.0F + master_q_);
    return std::clamp(master_slope * gain_scale,
                      0.1F, kMaximumShelfSlope);
}

GuitarGraphicEQ::Coefficients GuitarGraphicEQ::make_peak(float frequency_hz,
                                                          float gain_db,
                                                          float q,
                                                          float sample_rate) noexcept {
    if (gain_db == 0.0F) {
        return {};
    }

    const double frequency = static_cast<double>(frequency_hz);
    const double rate = static_cast<double>(sample_rate);
    const double omega = 2.0 * kPi * frequency / rate;
    const double cosine = std::cos(omega);
    const double alpha = std::sin(omega) / (2.0 * static_cast<double>(q));
    const double amplitude = std::pow(10.0, static_cast<double>(gain_db) / 40.0);
    const double a0 = 1.0 + alpha / amplitude;
    if (!std::isfinite(a0) || std::abs(a0) < std::numeric_limits<double>::min()) {
        return {};
    }
    const double inverse_a0 = 1.0 / a0;
    const Coefficients result{
        static_cast<float>((1.0 + alpha * amplitude) * inverse_a0),
        static_cast<float>((-2.0 * cosine) * inverse_a0),
        static_cast<float>((1.0 - alpha * amplitude) * inverse_a0),
        static_cast<float>((-2.0 * cosine) * inverse_a0),
        static_cast<float>((1.0 - alpha / amplitude) * inverse_a0),
    };
    if (!std::isfinite(result.b0) || !std::isfinite(result.b1) ||
        !std::isfinite(result.b2) || !std::isfinite(result.a1) ||
        !std::isfinite(result.a2)) {
        return {};
    }
    return result;
}

GuitarGraphicEQ::Coefficients GuitarGraphicEQ::make_shelf(
    float frequency_hz, float gain_db, float slope, float sample_rate,
    bool low_shelf) noexcept {
    if (gain_db == 0.0F) {
        return {};
    }

    const double frequency = static_cast<double>(frequency_hz);
    const double rate = static_cast<double>(sample_rate);
    const double omega = 2.0 * kPi * frequency / rate;
    const double sine = std::sin(omega);
    const double cosine = std::cos(omega);
    const double amplitude = std::pow(10.0, static_cast<double>(gain_db) / 40.0);
    const double shelf_slope = static_cast<double>(slope);
    const double radicand =
        (amplitude + 1.0 / amplitude) * (1.0 / shelf_slope - 1.0) + 2.0;
    if (!std::isfinite(radicand) || radicand <= 0.0) {
        return {};
    }
    const double alpha = 0.5 * sine * std::sqrt(radicand);
    const double beta = 2.0 * std::sqrt(amplitude) * alpha;
    double b0 = 0.0;
    double b1 = 0.0;
    double b2 = 0.0;
    double a0 = 0.0;
    double a1 = 0.0;
    double a2 = 0.0;
    if (low_shelf) {
        b0 = amplitude * ((amplitude + 1.0) - (amplitude - 1.0) * cosine + beta);
        b1 = 2.0 * amplitude * ((amplitude - 1.0) - (amplitude + 1.0) * cosine);
        b2 = amplitude * ((amplitude + 1.0) - (amplitude - 1.0) * cosine - beta);
        a0 = (amplitude + 1.0) + (amplitude - 1.0) * cosine + beta;
        a1 = -2.0 * ((amplitude - 1.0) + (amplitude + 1.0) * cosine);
        a2 = (amplitude + 1.0) + (amplitude - 1.0) * cosine - beta;
    } else {
        b0 = amplitude * ((amplitude + 1.0) + (amplitude - 1.0) * cosine + beta);
        b1 = -2.0 * amplitude * ((amplitude - 1.0) + (amplitude + 1.0) * cosine);
        b2 = amplitude * ((amplitude + 1.0) + (amplitude - 1.0) * cosine - beta);
        a0 = (amplitude + 1.0) - (amplitude - 1.0) * cosine + beta;
        a1 = 2.0 * ((amplitude - 1.0) - (amplitude + 1.0) * cosine);
        a2 = (amplitude + 1.0) - (amplitude - 1.0) * cosine - beta;
    }
    if (!std::isfinite(a0) || std::abs(a0) < std::numeric_limits<double>::min()) {
        return {};
    }
    const double inverse_a0 = 1.0 / a0;
    const Coefficients result{
        static_cast<float>(b0 * inverse_a0),
        static_cast<float>(b1 * inverse_a0),
        static_cast<float>(b2 * inverse_a0),
        static_cast<float>(a1 * inverse_a0),
        static_cast<float>(a2 * inverse_a0),
    };
    if (!std::isfinite(result.b0) || !std::isfinite(result.b1) ||
        !std::isfinite(result.b2) || !std::isfinite(result.a1) ||
        !std::isfinite(result.a2)) {
        return {};
    }
    return result;
}

bool GuitarGraphicEQ::process_section(float& sample,
                                      const Coefficients& coefficients,
                                      SectionState& state) noexcept {
    const float output = coefficients.b0 * sample + state.z1;
    const float next_z1 = coefficients.b1 * sample - coefficients.a1 * output + state.z2;
    const float next_z2 = coefficients.b2 * sample - coefficients.a2 * output;
    if (!std::isfinite(output) || !std::isfinite(next_z1) ||
        !std::isfinite(next_z2)) {
        state = {};
        sample = 0.0F;
        return false;
    }
    state.z1 = std::abs(next_z1) < kDenormalThreshold ? 0.0F : next_z1;
    state.z2 = std::abs(next_z2) < kDenormalThreshold ? 0.0F : next_z2;
    sample = output;
    return true;
}

void GuitarGraphicEQ::rebuild_coefficients() noexcept {
    calculate_coefficients();
    reset();
}

void GuitarGraphicEQ::calculate_coefficients() noexcept {
    for (std::size_t band = 0; band < kMaximumBands; ++band) {
        if (band < band_count_) {
            const float frequency = std::min(
                center_frequency_hz(layout_, band), sample_rate_ * 0.45F);
            const bool is_outer_band = band == 0U || band + 1U == band_count_;
            if (outer_band_mode_ == GuitarGraphicEQOuterBandMode::Shelving &&
                is_outer_band) {
                coefficients_[band] = make_shelf(
                    frequency, gains_db_[band], shelf_slope_for_band(band),
                    sample_rate_, band == 0U);
            } else {
                coefficients_[band] = make_peak(frequency, gains_db_[band],
                                                q_for_band(band), sample_rate_);
            }
        } else {
            coefficients_[band] = {};
        }
    }
}

void GuitarGraphicEQ::reset_channel(std::uint16_t channel) noexcept {
    states_[channel] = {};
    previous_states_[channel] = {};
}

} // namespace tabletfx
