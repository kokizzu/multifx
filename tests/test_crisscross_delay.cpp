#include "tabletfx/effects/crisscross_delay.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <vector>

namespace {

std::atomic<bool> track_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const char* message) {
    if (!condition) {
        std::cerr << "Crisscross Delay test failed: " << message << '\n';
        std::abort();
    }
}

tabletfx::CrisscrossDelayParameters clean_parameters() {
    tabletfx::CrisscrossDelayParameters parameters{};
    parameters.time_a_ms = 10.0F;
    parameters.time_b_ms = 20.0F;
    parameters.feedback_a = 0.0F;
    parameters.feedback_b = 0.0F;
    parameters.pan_a = -1.0F;
    parameters.pan_b = 1.0F;
    parameters.crossfeed = 0.0F;
    parameters.mod_rate_hz = 0.25F;
    parameters.mod_depth_ms = 0.0F;
    parameters.bit_depth = 24U;
    parameters.sample_rate_hz = 48000.0F;
    parameters.low_cut_hz = 20.0F;
    parameters.high_cut_hz = 20000.0F;
    parameters.level_db = 0.0F;
    parameters.mix_percent = 100.0F;
    parameters.trails = false;
    return parameters;
}

float rms_difference(const std::vector<float>& left,
                     const std::vector<float>& right) {
    require(left.size() == right.size(), "comparison buffers match");
    double sum = 0.0;
    for (std::size_t index = 0U; index < left.size(); ++index) {
        const double difference = static_cast<double>(left[index]) -
                                  static_cast<double>(right[index]);
        sum += difference * difference;
    }
    return static_cast<float>(std::sqrt(sum / static_cast<double>(left.size())));
}

std::vector<float> sine_input(std::size_t frames, std::uint16_t channels,
                              float frequency_hz, float sample_rate) {
    std::vector<float> input(frames * channels, 0.0F);
    constexpr float two_pi = 6.2831853071795864769F;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float value = 0.35F * std::sin(
            two_pi * frequency_hz * static_cast<float>(frame) / sample_rate);
        for (std::uint16_t channel = 0U; channel < channels; ++channel) {
            input[frame * channels + channel] = value;
        }
    }
    return input;
}

} // namespace

void* operator new(std::size_t size) {
    if (track_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* allocation = std::malloc(size == 0U ? 1U : size)) {
        return allocation;
    }
    throw std::bad_alloc{};
}

void* operator new[](std::size_t size) {
    if (track_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* allocation = std::malloc(size == 0U ? 1U : size)) {
        return allocation;
    }
    throw std::bad_alloc{};
}

void operator delete(void* allocation) noexcept { std::free(allocation); }
void operator delete[](void* allocation) noexcept { std::free(allocation); }
void operator delete(void* allocation, std::size_t) noexcept {
    std::free(allocation);
}
void operator delete[](void* allocation, std::size_t) noexcept {
    std::free(allocation);
}

int main() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t delay_a_frames = 480U;
    constexpr std::size_t delay_b_frames = 960U;

    {
        const auto parameters = clean_parameters();
        tabletfx::CrisscrossDelay effect(sample_rate, parameters);
        require(effect.id() == "crisscross-delay", "stable effect id");
        require(effect.capacity_frames() == 96002U,
                "48 kHz ring capacity is limited to two seconds plus guards");
        const std::size_t storage_bytes =
            4U * effect.capacity_frames() * sizeof(float);
        require(effect.memory_bytes() >= sizeof(effect) + storage_bytes,
                "memory accounting includes both stereo delay lines");
        require(effect.memory_bytes() <= sizeof(effect) + storage_bytes + 4096U,
                "48 kHz memory remains bounded near the two-second allocation");
    }

    {
        auto parameters = clean_parameters();
        parameters.low_cut_hz = 1000.0F;
        tabletfx::CrisscrossDelay effect(sample_rate, parameters);
        std::vector<float> impulse(2200U, 0.0F);
        impulse[0] = 0.5F;
        effect.process(impulse, 1U);
        require(std::abs(impulse[delay_a_frames]) > 0.1F,
                "line A repeats at its independent time");
        require(std::abs(impulse[delay_b_frames]) > 0.1F,
                "line B repeats at its independent time");
        require(std::abs(impulse[delay_a_frames + delay_b_frames]) < 1e-7F,
                "zero crossfeed and zero feedback isolate the first repeats");
    }

    {
        auto parameters = clean_parameters();
        parameters.time_a_ms = tabletfx::CrisscrossDelay::maximum_delay_ms;
        parameters.time_b_ms = tabletfx::CrisscrossDelay::maximum_delay_ms;
        parameters.pan_a = 0.0F;
        parameters.pan_b = 0.0F;
        tabletfx::CrisscrossDelay effect(8000.0F, parameters);
        std::vector<float> maximum_delay(16002U, 0.0F);
        maximum_delay[0] = 0.5F;
        effect.process(maximum_delay, 1U);
        require(std::abs(maximum_delay[16000U]) > 0.1F,
                "the configured two-second maximum delay remains readable");
    }

    {
        auto parameters = clean_parameters();
        parameters.crossfeed = 0.5F;
        tabletfx::CrisscrossDelay effect(sample_rate, parameters);
        std::vector<float> impulse(3000U * 2U, 0.0F);
        impulse[0] = 0.5F;
        impulse[1] = 0.5F;
        effect.process(impulse, 2U);
        const std::size_t return_frame = delay_a_frames + delay_b_frames;
        require(std::abs(impulse[return_frame * 2U]) > 0.05F,
                "B-to-A crossfeed returns to the left-panned A line");
        require(std::abs(impulse[return_frame * 2U + 1U]) > 0.05F,
                "A-to-B crossfeed returns to the right-panned B line");
    }

    {
        auto parameters = clean_parameters();
        parameters.mix_percent = 50.0F;
        tabletfx::CrisscrossDelay effect(sample_rate, parameters);
        std::array<float, 4> audio{0.4F, -0.2F, 0.1F, 0.3F};
        effect.process(audio, 2U);
        require(std::abs(audio[0] - 0.2F) < 1e-5F &&
                    std::abs(audio[1] + 0.1F) < 1e-5F,
                "stereo dry component is immediate at 50 percent mix");

        parameters.mix_percent = 100.0F;
        parameters.time_a_ms = 1.0F;
        parameters.time_b_ms = 2.0F;
        parameters.crossfeed = 0.0F;
        parameters.feedback_a = 0.0F;
        parameters.feedback_b = 0.0F;
        parameters.pan_a = -1.0F;
        parameters.pan_b = 1.0F;
        effect.set_parameters(parameters);
        std::vector<float> impulse(160U * 2U, 0.0F);
        impulse[0] = 0.5F;
        impulse[1] = 0.5F;
        effect.reset();
        effect.process(impulse, 2U);
        require(std::abs(impulse[48U * 2U]) >
                    std::abs(impulse[48U * 2U + 1U]),
                "Pan A places the first stereo return to the left");
        require(std::abs(impulse[96U * 2U + 1U]) >
                    std::abs(impulse[96U * 2U]),
                "Pan B places the second stereo return to the right");
    }

    {
        auto parameters = clean_parameters();
        parameters.time_a_ms = 1.0F;
        parameters.time_b_ms = 1.0F;
        parameters.feedback_a = 0.98F;
        parameters.feedback_b = 0.98F;
        parameters.crossfeed = 0.98F;
        tabletfx::CrisscrossDelay effect(sample_rate, parameters);
        std::vector<float> stress(24000U, 0.0F);
        stress[0] = std::numeric_limits<float>::max();
        effect.process(stress, 1U);
        for (const float value : stress) {
            require(std::isfinite(value),
                    "bounded mutual feedback remains finite under extreme input");
            require(std::abs(value) <= 8.0F,
                    "signal guard bounds output during feedback stress");
        }

        parameters.time_a_ms = std::numeric_limits<float>::quiet_NaN();
        parameters.feedback_a = std::numeric_limits<float>::infinity();
        parameters.crossfeed = -1.0F;
        effect.set_parameters(parameters);
        const auto sanitized = effect.parameters();
        require(sanitized.time_a_ms == 320.0F &&
                    sanitized.feedback_a <= 0.98F &&
                    sanitized.crossfeed == 0.0F,
                "non-finite and out-of-range controls use bounded project values");
    }

    {
        auto parameters = clean_parameters();
        parameters.time_a_ms = 1.0F;
        parameters.time_b_ms = 1.0F;
        parameters.pan_a = 0.0F;
        parameters.pan_b = 0.0F;
        tabletfx::CrisscrossDelay dry(sample_rate, parameters);
        auto modulated_parameters = parameters;
        modulated_parameters.mod_rate_hz = 3.0F;
        modulated_parameters.mod_depth_ms = 4.0F;
        modulated_parameters.shape = tabletfx::CrisscrossWaveform::Triangle;
        modulated_parameters.phase_degrees = 180.0F;
        tabletfx::CrisscrossDelay modulated(sample_rate, modulated_parameters);
        auto dry_audio = sine_input(24000U, 1U, 440.0F, sample_rate);
        auto modulated_audio = dry_audio;
        dry.process(dry_audio, 1U);
        modulated.process(modulated_audio, 1U);
        require(rms_difference(dry_audio, modulated_audio) > 0.01F,
                "modulation depth, waveform, and phase alter repeat output");

        auto sine_parameters = modulated_parameters;
        sine_parameters.shape = tabletfx::CrisscrossWaveform::Sine;
        tabletfx::CrisscrossDelay sine_modulated(sample_rate, sine_parameters);
        auto sine_modulated_audio = sine_input(24000U, 1U, 440.0F, sample_rate);
        sine_modulated.process(sine_modulated_audio, 1U);
        require(rms_difference(sine_modulated_audio, modulated_audio) > 0.001F,
                "Sine and Triangle shapes produce different repeat modulation");

        auto quantized_parameters = parameters;
        quantized_parameters.bit_depth = 8U;
        tabletfx::CrisscrossDelay quantized(sample_rate, quantized_parameters);
        auto clean_impulse = std::vector<float>(200U, 0.0F);
        clean_impulse[0] = 0.123456F;
        auto coarse_impulse = clean_impulse;
        dry.reset();
        quantized.process(coarse_impulse, 1U);
        dry.process(clean_impulse, 1U);
        require(std::abs(clean_impulse[48U] - coarse_impulse[48U]) > 0.002F,
                "project bit-depth reduction affects repeats");

        auto reduced_rate_parameters = parameters;
        reduced_rate_parameters.sample_rate_hz = 4000.0F;
        tabletfx::CrisscrossDelay reduced_rate(sample_rate,
                                               reduced_rate_parameters);
        auto full_rate_audio = sine_input(24000U, 1U, 3000.0F, sample_rate);
        auto reduced_rate_audio = full_rate_audio;
        dry.reset();
        reduced_rate.process(reduced_rate_audio, 1U);
        dry.process(full_rate_audio, 1U);
        require(rms_difference(full_rate_audio, reduced_rate_audio) > 0.01F,
                "project sample-rate reduction affects repeats");
    }

    {
        auto parameters = clean_parameters();
        parameters.time_a_ms = 1.0F;
        parameters.time_b_ms = 2.0F;
        parameters.pan_a = 0.0F;
        parameters.pan_b = 0.0F;
        tabletfx::CrisscrossDelay unfiltered(sample_rate, parameters);
        auto low_cut_parameters = parameters;
        low_cut_parameters.low_cut_hz = 900.0F;
        tabletfx::CrisscrossDelay low_cut(sample_rate, low_cut_parameters);
        auto low_tone = sine_input(12000U, 1U, 100.0F, sample_rate);
        auto low_tone_filtered = low_tone;
        unfiltered.process(low_tone, 1U);
        low_cut.process(low_tone_filtered, 1U);
        require(rms_difference(low_tone, low_tone_filtered) > 0.01F,
                "Low Cut changes repeat spectrum");

        auto high_cut_parameters = parameters;
        high_cut_parameters.high_cut_hz = 600.0F;
        tabletfx::CrisscrossDelay high_cut(sample_rate, high_cut_parameters);
        auto high_tone = sine_input(12000U, 1U, 5000.0F, sample_rate);
        auto high_tone_filtered = high_tone;
        unfiltered.reset();
        high_cut.process(high_tone_filtered, 1U);
        unfiltered.process(high_tone, 1U);
        require(rms_difference(high_tone, high_tone_filtered) > 0.01F,
                "High Cut changes repeat spectrum");

        auto grit_parameters = parameters;
        grit_parameters.headroom_db = -18.0F;
        tabletfx::CrisscrossDelay gritty(sample_rate, grit_parameters);
        auto transparent_audio = sine_input(12000U, 1U, 440.0F, sample_rate);
        auto gritty_audio = transparent_audio;
        unfiltered.reset();
        gritty.process(gritty_audio, 1U);
        unfiltered.process(transparent_audio, 1U);
        require(rms_difference(transparent_audio, gritty_audio) > 0.001F,
                "negative project Headroom setting adds repeat grit");
    }

    {
        auto parameters = clean_parameters();
        parameters.time_a_ms = 1.0F;
        parameters.time_b_ms = 1.0F;
        parameters.pan_a = 0.0F;
        parameters.pan_b = 0.0F;
        parameters.mix_percent = 100.0F;
        parameters.feedback_a = 0.0F;
        parameters.feedback_b = 0.0F;
        parameters.trails = true;
        tabletfx::CrisscrossDelay with_trails(sample_rate, parameters);
        std::array<float, 1> impulse{0.5F};
        with_trails.process(impulse, 1U);
        std::vector<float> tail(64U, 0.0F);
        with_trails.process_bypassed(tail, 1U);
        require(std::abs(tail[47U]) > 0.05F,
                "Trails On emits a stored repeat through bypass");

        parameters.trails = false;
        tabletfx::CrisscrossDelay without_trails(sample_rate, parameters);
        impulse[0] = 0.5F;
        without_trails.process(impulse, 1U);
        std::vector<float> silent_bypass(64U, 0.0F);
        without_trails.process_bypassed(silent_bypass, 1U);
        require(std::all_of(silent_bypass.begin(), silent_bypass.end(),
                            [](float value) { return value == 0.0F; }),
                "Trails Off clears stored repeats and passes dry bypass");
        std::vector<float> after_reenable(64U, 0.0F);
        without_trails.process(after_reenable, 1U);
        require(std::all_of(after_reenable.begin(), after_reenable.end(),
                            [](float value) { return value == 0.0F; }),
                "Trails Off does not leak an old tail after re-enable");

        with_trails.reset();
        std::vector<float> after_reset(64U, 0.0F);
        with_trails.process(after_reset, 1U);
        require(std::all_of(after_reset.begin(), after_reset.end(),
                            [](float value) { return value == 0.0F; }),
                "reset clears both delay lines and their tails");
    }

    {
        auto parameters = clean_parameters();
        parameters.time_a_ms = 1.3F;
        parameters.time_b_ms = 7.2F;
        parameters.feedback_a = 0.72F;
        parameters.feedback_b = 0.56F;
        parameters.crossfeed = 0.22F;
        parameters.mod_depth_ms = 0.8F;
        parameters.mod_rate_hz = 1.7F;
        parameters.shape = tabletfx::CrisscrossWaveform::Triangle;
        parameters.sample_rate_hz = 12000.0F;
        tabletfx::CrisscrossDelay contiguous(sample_rate, parameters);
        tabletfx::CrisscrossDelay chunked(sample_rate, parameters);
        auto whole = sine_input(8192U, 2U, 437.0F, sample_rate);
        auto pieces = whole;
        contiguous.process(whole, 2U);
        for (std::size_t offset = 0U; offset < pieces.size(); offset += 256U) {
            chunked.process(std::span<float>(pieces).subspan(offset, 256U), 2U);
        }
        require(rms_difference(whole, pieces) < 1e-7F,
                "processing is invariant to callback chunk boundaries");
    }

    {
        auto parameters = clean_parameters();
        tabletfx::CrisscrossDelay maximum_rate(192000.0F, parameters);
        const std::size_t maximum_frames = 384002U;
        const std::size_t maximum_storage_bytes =
            4U * maximum_frames * sizeof(float);
        require(maximum_rate.capacity_frames() == maximum_frames,
                "maximum supported sample rate remains capped at two seconds");
        require(maximum_rate.memory_bytes() <=
                    sizeof(maximum_rate) + maximum_storage_bytes + 4096U,
                "maximum-rate rings stay within the documented memory bound");

        std::array<float, 128U * 2U> audio{};
        allocation_count.store(0U, std::memory_order_relaxed);
        track_allocations.store(true, std::memory_order_relaxed);
        maximum_rate.set_parameters(parameters);
        maximum_rate.process(audio, 2U);
        maximum_rate.process_bypassed(audio, 2U);
        track_allocations.store(false, std::memory_order_relaxed);
        require(allocation_count.load(std::memory_order_relaxed) == 0U,
                "parameter updates and processing allocate nothing in callback path");
    }

    std::cout << "Crisscross Delay focused regression tests passed\n";
    return 0;
}
