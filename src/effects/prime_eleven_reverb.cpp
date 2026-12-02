#include "tabletfx/effects/prime_eleven_reverb.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

constexpr float kDefaultDecaySeconds = 3.0F;
constexpr float kDefaultTone = 0.55F;
constexpr float kDefaultPredelayMs = 20.0F;
constexpr float kDefaultMix = 0.25F;
constexpr float kMinimumDecaySeconds = 0.5F;
constexpr float kMaximumDecaySeconds = 12.0F;
constexpr float kMinimumPredelayMs = 0.0F;
constexpr float kMaximumPredelayMs = 120.0F;
constexpr float kMinimumToneCutoffHz = 500.0F;
constexpr float kMaximumToneCutoffHz = 18000.0F;

float finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

float tone_to_damping(float tone, float sample_rate) noexcept {
    const float maximum = std::max(
        kMinimumToneCutoffHz,
        std::min(kMaximumToneCutoffHz, sample_rate * 0.45F));
    return kMinimumToneCutoffHz *
           std::pow(maximum / kMinimumToneCutoffHz, std::clamp(tone, 0.0F, 1.0F));
}

HallReverbParameters to_hall_parameters(
    const PrimeElevenReverbParameters& parameters, float sample_rate) noexcept {
    HallReverbParameters hall;
    hall.decay_seconds = parameters.decay_seconds;
    hall.pre_delay_ms = parameters.pre_delay_ms;
    hall.damping_hz = tone_to_damping(parameters.tone, sample_rate);
    hall.low_cut_hz = 20.0F;
    hall.mix = parameters.mix;
    hall.level_db = 0.0F;
    hall.spillover = parameters.tails;
    return hall;
}

} // namespace

PrimeElevenReverb::PrimeElevenReverb(float sample_rate, std::uint16_t channels,
                                     PrimeElevenReverbParameters parameters)
    : sample_rate_(sample_rate),
      engine_(sample_rate, channels, to_hall_parameters(parameters, sample_rate)) {
    configure(parameters);
}

std::size_t PrimeElevenReverb::memory_bytes() const noexcept {
    return engine_.memory_bytes() + sizeof(*this) - sizeof(engine_);
}

void PrimeElevenReverb::configure(PrimeElevenReverbParameters parameters) noexcept {
    parameters.decay_seconds = std::clamp(
        finite_or(parameters.decay_seconds, kDefaultDecaySeconds),
        kMinimumDecaySeconds, kMaximumDecaySeconds);
    parameters.tone = std::clamp(finite_or(parameters.tone, kDefaultTone), 0.0F, 1.0F);
    parameters.pre_delay_ms = std::clamp(
        finite_or(parameters.pre_delay_ms, kDefaultPredelayMs),
        kMinimumPredelayMs, kMaximumPredelayMs);
    parameters.mix = std::clamp(finite_or(parameters.mix, kDefaultMix), 0.0F, 1.0F);
    parameters_ = parameters;
    engine_.configure(to_hall_parameters(parameters_, sample_rate_));
}

void PrimeElevenReverb::process(std::span<float> interleaved,
                                std::uint16_t channels) noexcept {
    engine_.process(interleaved, channels);
}

void PrimeElevenReverb::process_bypassed(std::span<float> interleaved,
                                         std::uint16_t channels) noexcept {
    engine_.process_bypassed(interleaved, channels);
}

void PrimeElevenReverb::reset() noexcept {
    engine_.reset();
}

} // namespace tabletfx
