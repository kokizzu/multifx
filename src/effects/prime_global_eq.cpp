#include "tabletfx/effects/prime_global_eq.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx::effects {
namespace {

constexpr double kPi = 3.14159265358979323846264338327950288;
constexpr float kDefaultSampleRate = 48000.0F;
constexpr std::array<float, 4> kDefaultFrequencies{
    90.0F, 350.0F, 2500.0F, 8000.0F};

}  // namespace

PrimeGlobalEq::PrimeGlobalEq(const float sample_rate,
                             const PrimeGlobalEqConfig config) noexcept
    : sample_rate_(bounded(sample_rate, kDefaultSampleRate,
                           kMinimumSampleRate, kMaximumSampleRate)) {
    configure(config);
}

float PrimeGlobalEq::bounded(const float value, const float fallback,
                             const float minimum,
                             const float maximum) noexcept {
    if (!std::isfinite(value)) {
        return fallback;
    }
    return std::clamp(value, minimum, maximum);
}

PrimeGlobalEqEdgeMode PrimeGlobalEq::sanitize_mode(
    const PrimeGlobalEqEdgeMode mode) noexcept {
    return mode == PrimeGlobalEqEdgeMode::Shelf ||
                   mode == PrimeGlobalEqEdgeMode::Cut
        ? mode
        : PrimeGlobalEqEdgeMode::Shelf;
}

void PrimeGlobalEq::configure(
    const PrimeGlobalEqConfig& requested) noexcept {
    const bool xlr_was_on = config_.xlr.eq_on;
    const bool quarter_was_on = config_.quarter_inch.eq_on;
    config_ = requested;
    if (xlr_was_on && !config_.xlr.eq_on) {
        reset_bus(0U);
    }
    if (quarter_was_on && !config_.quarter_inch.eq_on) {
        reset_bus(1U);
    }
    configure_bus(config_.xlr, state_[0]);
    configure_bus(config_.quarter_inch, state_[1]);
}

void PrimeGlobalEq::configure_bus(PrimeGlobalEqBusParameters& parameters,
                                  BusState& state) noexcept {
    parameters.level_db = bounded(parameters.level_db, 0.0F,
                                  kMinimumLevelDb, kMaximumLevelDb);
    parameters.low_band_mode = sanitize_mode(parameters.low_band_mode);
    parameters.high_band_mode = sanitize_mode(parameters.high_band_mode);
    const float maximum_frequency =
        std::min(20000.0F, sample_rate_ * 0.45F);
    for (std::size_t band = 0U; band < kBandCount; ++band) {
        auto& values = parameters.bands[band];
        values.frequency_hz = bounded(values.frequency_hz,
                                      kDefaultFrequencies[band],
                                      kMinimumFrequencyHz, maximum_frequency);
        values.gain_db = bounded(values.gain_db, 0.0F,
                                 kMinimumGainDb, kMaximumGainDb);
        values.quality = bounded(values.quality, 1.0F,
                                 kMinimumQuality, kMaximumQuality);
        PrimeGlobalEqEdgeMode mode = PrimeGlobalEqEdgeMode::Shelf;
        if (band == 0U) {
            mode = parameters.low_band_mode;
        } else if (band == kBandCount - 1U) {
            mode = parameters.high_band_mode;
        }
        configure_filter(values, band, mode, state.filters[band]);
    }
    state.level_gain = std::pow(10.0F, parameters.level_db / 20.0F);
}

void PrimeGlobalEq::configure_filter(
    const PrimeGlobalEqBandParameters& parameters, const std::size_t band,
    const PrimeGlobalEqEdgeMode mode, Biquad& filter) noexcept {
    const double frequency = static_cast<double>(parameters.frequency_hz);
    const double omega = 2.0 * kPi * frequency /
                         static_cast<double>(sample_rate_);
    const double cosine = std::cos(omega);
    const double sine = std::sin(omega);
    const double quality = static_cast<double>(parameters.quality);
    // The Prime guide says larger Quality values make bands wider. This
    // conversion is a project-authored response, not a claimed vendor law.
    const double q = std::clamp(0.707 / quality, 0.15, 3.0);
    const double gain = std::pow(
        10.0, static_cast<double>(parameters.gain_db) / 40.0);
    double b0 = 1.0;
    double b1 = 0.0;
    double b2 = 0.0;
    double a0 = 1.0;
    double a1 = 0.0;
    double a2 = 0.0;

    if (mode == PrimeGlobalEqEdgeMode::Cut && band == 0U) {
        // Project-authored Low Cut is a second-order high-pass section.
        const double alpha = sine / (2.0 * q);
        b0 = (1.0 + cosine) * 0.5;
        b1 = -(1.0 + cosine);
        b2 = b0;
        a0 = 1.0 + alpha;
        a1 = -2.0 * cosine;
        a2 = 1.0 - alpha;
    } else if (mode == PrimeGlobalEqEdgeMode::Cut &&
               band == kBandCount - 1U) {
        // Project-authored High Cut is a second-order low-pass section.
        const double alpha = sine / (2.0 * q);
        b0 = (1.0 - cosine) * 0.5;
        b1 = 1.0 - cosine;
        b2 = b0;
        a0 = 1.0 + alpha;
        a1 = -2.0 * cosine;
        a2 = 1.0 - alpha;
    } else if (band == 0U && mode == PrimeGlobalEqEdgeMode::Shelf) {
        const double slope = 1.0 / quality;
        const double radicand = std::max(
            0.01, (gain + 1.0 / gain) * (1.0 / slope - 1.0) + 2.0);
        const double alpha = sine * 0.5 * std::sqrt(radicand);
        const double beta = 2.0 * std::sqrt(gain) * alpha;
        b0 = gain * ((gain + 1.0) - (gain - 1.0) * cosine + beta);
        b1 = 2.0 * gain * ((gain - 1.0) - (gain + 1.0) * cosine);
        b2 = gain * ((gain + 1.0) - (gain - 1.0) * cosine - beta);
        a0 = (gain + 1.0) + (gain - 1.0) * cosine + beta;
        a1 = -2.0 * ((gain - 1.0) + (gain + 1.0) * cosine);
        a2 = (gain + 1.0) + (gain - 1.0) * cosine - beta;
    } else if (band == kBandCount - 1U &&
               mode == PrimeGlobalEqEdgeMode::Shelf) {
        const double slope = 1.0 / quality;
        const double radicand = std::max(
            0.01, (gain + 1.0 / gain) * (1.0 / slope - 1.0) + 2.0);
        const double alpha = sine * 0.5 * std::sqrt(radicand);
        const double beta = 2.0 * std::sqrt(gain) * alpha;
        b0 = gain * ((gain + 1.0) + (gain - 1.0) * cosine + beta);
        b1 = -2.0 * gain * ((gain - 1.0) + (gain + 1.0) * cosine);
        b2 = gain * ((gain + 1.0) + (gain - 1.0) * cosine - beta);
        a0 = (gain + 1.0) - (gain - 1.0) * cosine + beta;
        a1 = 2.0 * ((gain - 1.0) - (gain + 1.0) * cosine);
        a2 = (gain + 1.0) - (gain - 1.0) * cosine - beta;
    } else {
        // Both middle bands, plus non-edge Shelf/Cut selections sanitized to
        // Shelf, use project-authored peaking EQ sections.
        const double alpha = sine / (2.0 * q);
        b0 = 1.0 + alpha * gain;
        b1 = -2.0 * cosine;
        b2 = 1.0 - alpha * gain;
        a0 = 1.0 + alpha / gain;
        a1 = -2.0 * cosine;
        a2 = 1.0 - alpha / gain;
    }

    if (!(a0 > 0.0) || !std::isfinite(a0)) {
        filter.b0 = 1.0F;
        filter.b1 = 0.0F;
        filter.b2 = 0.0F;
        filter.a1 = 0.0F;
        filter.a2 = 0.0F;
        return;
    }
    filter.b0 = static_cast<float>(b0 / a0);
    filter.b1 = static_cast<float>(b1 / a0);
    filter.b2 = static_cast<float>(b2 / a0);
    filter.a1 = static_cast<float>(a1 / a0);
    filter.a2 = static_cast<float>(a2 / a0);
}

void PrimeGlobalEq::process_xlr(std::span<float> interleaved,
                                const std::uint16_t channels) noexcept {
    process_bus(interleaved, channels, 0U);
}

void PrimeGlobalEq::process_quarter_inch(
    std::span<float> interleaved, const std::uint16_t channels) noexcept {
    process_bus(interleaved, channels, 1U);
}

void PrimeGlobalEq::process_bus(std::span<float> interleaved,
                                const std::uint16_t channels,
                                const std::size_t bus) noexcept {
    if (bus >= kBusCount || (channels != 1U && channels != 2U)) {
        return;
    }
    const auto& parameters = bus == 0U ? config_.xlr : config_.quarter_inch;
    auto& state = state_[bus];
    const std::size_t frames = interleaved.size() / channels;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        for (std::size_t channel = 0U; channel < channels; ++channel) {
            const std::size_t index = frame * channels + channel;
            float sample = std::isfinite(interleaved[index])
                ? std::clamp(interleaved[index], -kMaximumSignalMagnitude,
                             kMaximumSignalMagnitude)
                : 0.0F;
            if (parameters.eq_on) {
                for (auto& filter : state.filters) {
                    const float output = filter.b0 * sample +
                                         filter.z1[channel];
                    const float next_z1 = filter.b1 * sample -
                                          filter.a1 * output +
                                          filter.z2[channel];
                    const float next_z2 = filter.b2 * sample -
                                          filter.a2 * output;
                    if (!std::isfinite(output) || !std::isfinite(next_z1) ||
                        !std::isfinite(next_z2)) {
                        filter.z1[channel] = 0.0F;
                        filter.z2[channel] = 0.0F;
                        sample = 0.0F;
                        break;
                    }
                    filter.z1[channel] = std::clamp(
                        next_z1, -kMaximumSignalMagnitude,
                        kMaximumSignalMagnitude);
                    filter.z2[channel] = std::clamp(
                        next_z2, -kMaximumSignalMagnitude,
                        kMaximumSignalMagnitude);
                    sample = std::clamp(output, -kMaximumSignalMagnitude,
                                        kMaximumSignalMagnitude);
                }
            }
            const float output = sample * state.level_gain;
            interleaved[index] = std::isfinite(output)
                ? std::clamp(output, -kMaximumSignalMagnitude,
                             kMaximumSignalMagnitude)
                : 0.0F;
        }
    }
}

void PrimeGlobalEq::reset_bus(const std::size_t bus) noexcept {
    if (bus >= kBusCount) {
        return;
    }
    for (auto& filter : state_[bus].filters) {
        filter.z1.fill(0.0F);
        filter.z2.fill(0.0F);
    }
}

void PrimeGlobalEq::reset() noexcept {
    reset_bus(0U);
    reset_bus(1U);
}

}  // namespace tabletfx::effects
