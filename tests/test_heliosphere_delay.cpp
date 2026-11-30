#include "tabletfx/effects/heliosphere_delay.hpp"

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <atomic>
#include <iostream>
#include <limits>
#include <new>
#include <span>
#include <vector>

namespace {

std::atomic<bool> track_allocations{false};
std::atomic<std::size_t> allocations_during_processing{0U};

} // namespace

void* operator new(std::size_t size) {
    if (track_allocations.load(std::memory_order_relaxed)) {
        allocations_during_processing.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    return ::operator new(size);
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

namespace {

void require(bool condition, const char* message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        std::abort();
    }
}

using tabletfx::effects::HeliosphereDelay;
using tabletfx::effects::HeliosphereDelayParameters;

void test_defaults_and_bounded_storage() {
    HeliosphereDelay stereo;
    const auto defaults = stereo.parameters();
    require(stereo.id() == "heliosphere-delay", "stable effect ID");
    require(defaults.time_ms == 380.0F, "project-authored time default");
    require(defaults.feedback == 0.35F, "project-authored feedback default");
    require(defaults.scale == 0.70F, "project-authored stereo scale default");
    require(defaults.trails, "project-authored trails default");
    require(stereo.fixed_latency_frames() == 0U, "zero fixed latency");
    require(stereo.maximum_delay_frames() >= 96000U,
            "two-second delay capacity at 48 kHz");
    require(stereo.memory_bytes() >= sizeof(stereo), "memory includes object");
    require(stereo.memory_bytes() < 1100000U,
            "48 kHz stereo storage remains bounded below 1.1 MB");

    HeliosphereDelay mono(48000.0F, 1U);
    require(mono.configured_channels() == 1U, "mono configuration");
    require(mono.memory_bytes() < stereo.memory_bytes(),
            "mono configuration uses less storage than stereo");
}

void test_zero_latency_dry_and_exact_delay_time() {
    HeliosphereDelayParameters parameters;
    parameters.time_ms = 10.0F;
    parameters.feedback = 0.0F;
    parameters.depth_ms = 0.0F;
    parameters.mix = 1.0F;
    parameters.reverb_mix = 0.0F;
    HeliosphereDelay effect(48000.0F, 1U, parameters);
    std::vector<float> audio(600U, 0.0F);
    audio[0] = 0.5F;
    effect.process(audio, 1U);
    require(std::abs(audio[0]) < 1.0e-7F,
            "fully wet output has no zero-time echo");
    for (std::size_t frame = 1U; frame < 480U; ++frame) {
        require(std::abs(audio[frame]) < 1.0e-7F,
                "no echo occurs before the configured delay");
    }
    require(std::abs(audio[480U] - 0.5F) < 1.0e-5F,
            "first delay tap occurs at 10 ms");
}

float window_energy(const std::vector<float>& signal,
                    std::size_t first,
                    std::size_t last) {
    double energy = 0.0;
    for (std::size_t i = first; i < last; ++i) {
        const double sample = static_cast<double>(signal[i]);
        energy += sample * sample;
    }
    return static_cast<float>(energy);
}

void test_reverb_is_inside_the_feedback_loop() {
    HeliosphereDelayParameters dry_loop;
    dry_loop.time_ms = 20.0F;
    dry_loop.feedback = 0.72F;
    dry_loop.depth_ms = 0.0F;
    dry_loop.mix = 1.0F;
    dry_loop.reverb_mix = 0.0F;
    HeliosphereDelayParameters reverberant_loop = dry_loop;
    reverberant_loop.reverb_mix = 1.0F;

    HeliosphereDelay dry(48000.0F, 1U, dry_loop);
    HeliosphereDelay reverberant(48000.0F, 1U, reverberant_loop);
    std::vector<float> dry_audio(8000U, 0.0F);
    std::vector<float> reverb_audio(8000U, 0.0F);
    dry_audio[0] = 0.35F;
    reverb_audio[0] = 0.35F;
    dry.process(dry_audio, 1U);
    reverberant.process(reverb_audio, 1U);

    require(std::abs(dry_audio[960U] - reverb_audio[960U]) < 1.0e-5F,
            "the initial repeat remains a direct delay tap");
    require(window_energy(dry_audio, 1800U, 7200U) > 0.0F,
            "plain feedback loop produces later repeats");
    require(std::abs(window_energy(dry_audio, 1800U, 7200U) -
                     window_energy(reverb_audio, 1800U, 7200U)) > 1.0e-4F,
            "reverb changes later repeats through the feedback path");
}

void test_stereo_scale_modulation_and_finite_output() {
    HeliosphereDelayParameters parameters;
    parameters.time_ms = 100.0F;
    parameters.feedback = 0.0F;
    parameters.depth_ms = 0.0F;
    parameters.mix = 1.0F;
    parameters.reverb_mix = 0.0F;
    parameters.scale = 0.70F;
    HeliosphereDelay effect(48000.0F, 2U, parameters);
    std::vector<float> stereo(6000U * 2U, 0.0F);
    stereo[0] = 0.25F;
    stereo[1] = 0.25F;
    effect.process(stereo, 2U);
    require(std::abs(stereo[3360U * 2U + 1U] - 0.25F) < 1.0e-5F,
            "right delay uses the configured percentage of left time");
    require(std::abs(stereo[4800U * 2U] - 0.25F) < 1.0e-5F,
            "left delay uses the configured base time");

    parameters.depth_ms = 4.0F;
    parameters.rate_hz = 2.0F;
    effect.configure(parameters);
    std::vector<float> invalid_samples(64U, 0.0F);
    invalid_samples[0] = std::numeric_limits<float>::quiet_NaN();
    invalid_samples[1] = std::numeric_limits<float>::infinity();
    effect.process(invalid_samples, 2U);
    for (const float sample : invalid_samples) {
        require(std::isfinite(sample), "non-finite input cannot poison output");
    }

    std::vector<float> unsupported(32U, 0.25F);
    effect.process(unsupported, 3U);
    require(unsupported.front() == 0.25F,
            "unsupported channel layouts return without modifying audio");
}

void test_bypass_trails_and_reset() {
    HeliosphereDelayParameters trails_on;
    trails_on.time_ms = 10.0F;
    trails_on.feedback = 0.65F;
    trails_on.depth_ms = 0.0F;
    trails_on.mix = 0.8F;
    trails_on.reverb_mix = 0.5F;
    trails_on.trails = true;
    HeliosphereDelay on(48000.0F, 1U, trails_on);
    std::vector<float> input(1200U, 0.0F);
    input[0] = 0.4F;
    on.process(input, 1U);
    std::vector<float> tail_on(2400U, 0.0F);
    on.process_bypassed(tail_on, 1U);
    require(window_energy(tail_on, 0U, tail_on.size()) > 1.0e-4F,
            "Trails On continues the delay/reverb tail while bypassed");

    trails_on.trails = false;
    HeliosphereDelay off(48000.0F, 1U, trails_on);
    std::vector<float> off_input(1200U, 0.0F);
    off_input[0] = 0.4F;
    off.process(off_input, 1U);
    std::vector<float> tail_off(2400U, 0.0F);
    off.process_bypassed(tail_off, 1U);
    require(window_energy(tail_off, 0U, tail_off.size()) == 0.0F,
            "Trails Off immediately clears stored repeats");

    on.reset();
    std::vector<float> reset_tail(1200U, 0.0F);
    on.process_bypassed(reset_tail, 1U);
    require(window_energy(reset_tail, 0U, reset_tail.size()) == 0.0F,
            "reset clears the full feedback/reverb state");
}

void test_processing_does_not_allocate() {
    HeliosphereDelay effect;
    std::vector<float> block(128U * 2U, 0.1F);
    allocations_during_processing.store(0U, std::memory_order_relaxed);
    track_allocations.store(true, std::memory_order_relaxed);
    for (unsigned iteration = 0U; iteration < 100U; ++iteration) {
        effect.process(block, 2U);
        effect.process_bypassed(block, 2U);
    }
    track_allocations.store(false, std::memory_order_relaxed);
    require(allocations_during_processing.load(std::memory_order_relaxed) == 0U,
            "audio processing and bypass processing do not allocate");
}

} // namespace

int main() {
    test_defaults_and_bounded_storage();
    test_zero_latency_dry_and_exact_delay_time();
    test_reverb_is_inside_the_feedback_loop();
    test_stereo_scale_modulation_and_finite_output();
    test_bypass_trails_and_reset();
    test_processing_does_not_allocate();
    return 0;
}
