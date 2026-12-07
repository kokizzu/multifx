#include "tabletfx/effects.hpp"

#include "generated/fractal_sweep_delay_goose.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <mutex>
#include <stdexcept>
#include <vector>

namespace tabletfx {
namespace {

void initialize_goose_runtime() {
    static std::once_flag initialized;
    std::call_once(initialized, [] { goose_init(0, nullptr); });
}

float checked_sample_rate(float sample_rate) {
    if (!std::isfinite(sample_rate) || sample_rate <= 0.0F ||
        sample_rate > 384000.0F) {
        throw std::invalid_argument(
            "SweepDelay requires a finite supported sample rate");
    }
    return sample_rate;
}

std::uint16_t checked_channels(std::uint16_t channels) {
    if (channels == 0 || channels > 2) {
        throw std::invalid_argument("SweepDelay supports mono or stereo audio");
    }
    return channels;
}

float checked_max_delay(float max_delay_ms) {
    if (!std::isfinite(max_delay_ms) || max_delay_ms <= 0.0F) {
        throw std::invalid_argument(
            "SweepDelay requires a finite positive maximum delay");
    }
    return max_delay_ms;
}

std::vector<float> make_delay_ring(float sample_rate, std::uint16_t channels,
                                   float max_delay_ms) {
    const double requested_frames = std::ceil(
        static_cast<double>(sample_rate) * static_cast<double>(max_delay_ms) /
        1000.0);
    if (!std::isfinite(requested_frames) || requested_frames < 1.0 ||
        requested_frames >= static_cast<double>(
                                std::numeric_limits<std::size_t>::max() - 1U)) {
        throw std::length_error("SweepDelay buffer size is too large");
    }
    const std::size_t capacity_frames =
        static_cast<std::size_t>(requested_frames) + 1U;
    std::vector<float> ring;
    if (capacity_frames > ring.max_size() / channels) {
        throw std::length_error("SweepDelay buffer size is too large");
    }
    ring.assign(capacity_frames * channels, 0.0F);
    return ring;
}

template <typename Range>
sl_f32 goose_slice(Range& range) noexcept {
    return {range.data(), static_cast<std::int64_t>(range.size())};
}

float bounded(float value, float fallback, float minimum,
              float maximum) noexcept {
    if (!std::isfinite(value)) return fallback;
    return std::clamp(value, minimum, maximum);
}

bool valid_division(DelayDivision division) noexcept {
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
        return true;
    }
    return false;
}

} // namespace

SweepDelay::SweepDelay(float sample_rate, std::uint16_t channels,
                       float max_delay_ms, SweepDelayParameters parameters)
    : sample_rate_(checked_sample_rate(sample_rate)),
      channels_(checked_channels(channels)),
      max_delay_ms_(checked_max_delay(max_delay_ms)),
      delay_ring_(make_delay_ring(sample_rate_, channels_, max_delay_ms_)) {
    initialize_goose_runtime();
    const gs_i32 initialized = tfx_sweep_delay_init(
        goose_slice(delay_ring_), goose_slice(goose_state_), sample_rate_,
        static_cast<gs_i32>(channels_), max_delay_ms_,
        parameters_.time_ms, parameters_.feedback, parameters_.mix,
        parameters_.start_hz, parameters_.stop_hz, parameters_.resonance_q,
        parameters_.rate_hz, static_cast<gs_i32>(parameters_.waveform),
        parameters_.phase_degrees,
        static_cast<gs_i32>(parameters_.filter_type),
        static_cast<gs_i32>(parameters_.sweep_rate_mode),
        parameters_.sweep_tempo_bpm,
        static_cast<gs_i32>(parameters_.sweep_tempo_division));
    if (initialized != 0) {
        throw std::runtime_error("Goose SweepDelay initialization failed");
    }
    initialized_ = true;
    configure(parameters);
    reset();
}

std::size_t SweepDelay::memory_bytes() const noexcept {
    return sizeof(*this) + delay_ring_.capacity() * sizeof(float);
}

void SweepDelay::configure(SweepDelayParameters parameters) noexcept {
    const float maximum_time = std::min(2000.0F, max_delay_ms_);
    const float maximum_cutoff = std::min(18000.0F, sample_rate_ * 0.45F);
    parameters.time_ms = bounded(parameters.time_ms, 350.0F,
                                 1.0F, maximum_time);
    parameters.feedback = bounded(parameters.feedback, 0.25F,
                                  0.0F, 0.95F);
    parameters.mix = bounded(parameters.mix, 0.25F, 0.0F, 1.0F);
    parameters.start_hz = bounded(parameters.start_hz, 250.0F,
                                  20.0F, maximum_cutoff);
    parameters.stop_hz = bounded(parameters.stop_hz, 6000.0F,
                                 20.0F, maximum_cutoff);
    parameters.resonance_q = bounded(parameters.resonance_q, 1.2F,
                                      0.5F, 12.0F);
    parameters.rate_hz = bounded(parameters.rate_hz, 0.5F,
                                 0.05F, 10.0F);
    parameters.sweep_tempo_bpm = bounded(parameters.sweep_tempo_bpm,
                                         120.0F, 20.0F, 300.0F);
    parameters.phase_degrees = bounded(parameters.phase_degrees, 90.0F,
                                        0.0F, 360.0F);
    switch (parameters.waveform) {
    case SweepDelayWaveform::sine:
    case SweepDelayWaveform::triangle:
    case SweepDelayWaveform::square:
        break;
    default:
        parameters.waveform = SweepDelayWaveform::sine;
        break;
    }
    switch (parameters.filter_type) {
    case SweepDelayFilterType::lowpass:
    case SweepDelayFilterType::bandpass:
    case SweepDelayFilterType::highpass:
        break;
    default:
        parameters.filter_type = SweepDelayFilterType::bandpass;
        break;
    }
    switch (parameters.sweep_rate_mode) {
    case DelayTimeMode::milliseconds:
    case DelayTimeMode::tempo_sync:
        break;
    default:
        parameters.sweep_rate_mode = DelayTimeMode::milliseconds;
        break;
    }
    if (!valid_division(parameters.sweep_tempo_division)) {
        parameters.sweep_tempo_division = DelayDivision::quarter;
    }

    parameters_ = parameters;
    if (!initialized_) return;
    const gs_i32 result = tfx_sweep_delay_configure(
        goose_slice(goose_state_), parameters_.time_ms,
        parameters_.feedback, parameters_.mix,
        parameters_.start_hz, parameters_.stop_hz,
        parameters_.resonance_q, parameters_.rate_hz,
        static_cast<gs_i32>(parameters_.waveform),
        parameters_.phase_degrees,
        static_cast<gs_i32>(parameters_.filter_type),
        static_cast<gs_i32>(parameters_.sweep_rate_mode),
        parameters_.sweep_tempo_bpm,
        static_cast<gs_i32>(parameters_.sweep_tempo_division));
    if (result != 0) initialized_ = false;
}

void SweepDelay::process(std::span<float> interleaved,
                         std::uint16_t channels) noexcept {
    if (!initialized_ || channels != channels_ || channels == 0 ||
        interleaved.empty() ||
        interleaved.size() > static_cast<std::size_t>(
                                 std::numeric_limits<std::int64_t>::max())) {
        return;
    }
    sl_f32 audio{interleaved.data(),
                 static_cast<std::int64_t>(interleaved.size())};
    if (tfx_sweep_delay_process(audio, goose_slice(delay_ring_),
                                goose_slice(goose_state_)) != 0) {
        initialized_ = false;
    }
}

void SweepDelay::reset() noexcept {
    if (!initialized_) return;
    if (tfx_sweep_delay_reset(goose_slice(delay_ring_),
                              goose_slice(goose_state_)) != 0) {
        initialized_ = false;
    }
}

} // namespace tabletfx
