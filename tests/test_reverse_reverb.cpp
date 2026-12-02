#include "tabletfx/effects/reverse_reverb.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <vector>

namespace {

using tabletfx::effects::ReverseReverb;
using tabletfx::effects::ReverseReverbParameters;

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};
constexpr float kSampleRate = 48000.0F;
constexpr double kPi = 3.14159265358979323846;

void require(bool condition, const char* message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

double energy(std::span<const float> samples) {
    double result = 0.0;
    for (const float sample : samples) {
        result += static_cast<double>(sample) * static_cast<double>(sample);
    }
    return result;
}

void fill_stereo_tone(std::span<float> samples, std::size_t first_frame = 0U) {
    const std::size_t frames = samples.size() / 2U;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const double absolute_frame = static_cast<double>(first_frame + frame);
        samples[frame * 2U] = static_cast<float>(
            0.3 * std::sin(2.0 * kPi * 196.0 * absolute_frame / kSampleRate));
        samples[frame * 2U + 1U] = static_cast<float>(
            0.2 * std::sin(2.0 * kPi * 293.66 * absolute_frame / kSampleRate));
    }
}

void test_project_defaults_bounds_and_construction() {
    ReverseReverb effect;
    const auto& defaults = effect.parameters();
    require(effect.id() == "reverse-reverb", "effect ID changed");
    require(defaults.mix == 0.28F && defaults.size_seconds == 0.55F &&
                defaults.diffuse == 0.62F && defaults.pitch_cents == 0.0F &&
                defaults.pitch_decay == 0.38F && defaults.response == 4U &&
                defaults.mod_rate_hz == 0.35F && defaults.mod_depth == 0.18F &&
                defaults.high_cut_hz == 11500.0F &&
                defaults.low_cut_hz == 80.0F && !defaults.spillover,
            "project-authored defaults changed");
    require(effect.memory_bytes() > sizeof(effect),
            "memory report omits preallocated delay memory");
    require(effect.fixed_latency_samples() == 0U,
            "the dry path must have no fixed latency");

    auto bounded = defaults;
    bounded.mix = -1.0F;
    bounded.size_seconds = 4.0F;
    bounded.diffuse = 2.0F;
    bounded.pitch_cents = 2400.0F;
    bounded.pitch_decay = 1.5F;
    bounded.response = 255U;
    bounded.mod_rate_hz = -1.0F;
    bounded.mod_depth = 2.0F;
    bounded.high_cut_hz = 40000.0F;
    bounded.low_cut_hz = 5000.0F;
    effect.configure(bounded);
    const auto& actual = effect.parameters();
    require(actual.mix == 0.0F && actual.size_seconds == 1.5F &&
                actual.diffuse == 1.0F && actual.pitch_cents == 1200.0F &&
                actual.pitch_decay == 0.95F && actual.response == 8U &&
                actual.mod_rate_hz == 0.05F && actual.mod_depth == 1.0F &&
                actual.high_cut_hz == 18000.0F && actual.low_cut_hz == 2000.0F,
            "project-authored ranges were not enforced");

    ReverseReverbParameters malformed = defaults;
    malformed.mix = std::numeric_limits<float>::quiet_NaN();
    malformed.size_seconds = std::numeric_limits<float>::infinity();
    malformed.diffuse = std::numeric_limits<float>::quiet_NaN();
    malformed.pitch_cents = -std::numeric_limits<float>::infinity();
    malformed.pitch_decay = std::numeric_limits<float>::quiet_NaN();
    malformed.response = 0U;
    malformed.mod_rate_hz = std::numeric_limits<float>::infinity();
    malformed.mod_depth = std::numeric_limits<float>::quiet_NaN();
    malformed.high_cut_hz = std::numeric_limits<float>::quiet_NaN();
    malformed.low_cut_hz = std::numeric_limits<float>::infinity();
    effect.configure(malformed);
    const auto& finite = effect.parameters();
    require(finite.mix == defaults.mix &&
                finite.size_seconds == defaults.size_seconds &&
                finite.diffuse == defaults.diffuse &&
                finite.pitch_cents == defaults.pitch_cents &&
                finite.pitch_decay == defaults.pitch_decay &&
                finite.response == 2U &&
                finite.mod_rate_hz == defaults.mod_rate_hz &&
                finite.mod_depth == defaults.mod_depth &&
                finite.high_cut_hz == defaults.high_cut_hz &&
                finite.low_cut_hz == defaults.low_cut_hz,
            "non-finite controls did not return to safe project defaults");

    bool rejected_rate = false;
    try {
        ReverseReverb unsupported(7999.0F, 1U);
    } catch (const std::invalid_argument&) {
        rejected_rate = true;
    }
    require(rejected_rate, "unsupported sample rate was accepted");

    bool rejected_channels = false;
    try {
        ReverseReverb unsupported(kSampleRate, 3U);
    } catch (const std::invalid_argument&) {
        rejected_channels = true;
    }
    require(rejected_channels, "more than two channels were accepted");
}

void test_mix_zero_is_immediate_dry_passthrough() {
    ReverseReverbParameters parameters;
    parameters.mix = 0.0F;
    parameters.size_seconds = 0.12F;
    parameters.pitch_decay = 0.0F;
    ReverseReverb effect(kSampleRate, 1U, parameters);
    std::array<float, 96U> audio{};
    audio[0U] = 0.375F;
    audio[17U] = -0.125F;
    audio[31U] = std::numeric_limits<float>::max();
    const auto original = audio;
    effect.process(audio, 1U);
    require(audio == original,
            "Mix=0 must preserve every finite dry sample at the current frame");
}

void test_mono_stereo_finite_output_and_channel_mismatch() {
    ReverseReverbParameters parameters;
    parameters.mix = 0.7F;
    parameters.size_seconds = 0.12F;
    parameters.response = 8U;
    parameters.pitch_cents = -370.0F;
    parameters.mod_depth = 0.6F;

    ReverseReverb mono(kSampleRate, 1U, parameters);
    std::array<float, 512U> mono_audio{};
    for (std::size_t frame = 0U; frame < mono_audio.size(); ++frame) {
        mono_audio[frame] = 0.35F * std::sin(
            static_cast<float>(2.0 * kPi * 220.0 *
                              static_cast<double>(frame) / kSampleRate));
    }
    mono_audio[7U] = std::numeric_limits<float>::quiet_NaN();
    mono_audio[23U] = std::numeric_limits<float>::infinity();
    mono_audio[41U] = -std::numeric_limits<float>::max();
    mono.process(mono_audio, 1U);
    require(std::all_of(mono_audio.begin(), mono_audio.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "mono processing produced a non-finite output");

    ReverseReverb stereo(kSampleRate, 2U, parameters);
    std::array<float, 1024U> stereo_audio{};
    fill_stereo_tone(stereo_audio);
    stereo_audio[6U] = std::numeric_limits<float>::quiet_NaN();
    stereo_audio[31U] = -std::numeric_limits<float>::infinity();
    stereo_audio[57U] = std::numeric_limits<float>::max();
    stereo.process(stereo_audio, 2U);
    require(std::all_of(stereo_audio.begin(), stereo_audio.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "stereo processing produced a non-finite output");

    std::array<float, 7U> mismatched{0.1F, -0.2F, 0.3F, -0.4F,
                                     0.5F, -0.6F, 0.7F};
    const auto before = mismatched;
    stereo.process(mismatched, 1U);
    require(mismatched == before,
            "channel mismatch should leave caller samples unchanged");
}

void test_spillover_tail_and_bypass_clear() {
    ReverseReverbParameters parameters;
    parameters.mix = 1.0F;
    parameters.size_seconds = 0.12F;
    parameters.diffuse = 1.0F;
    parameters.pitch_decay = 0.38F;
    parameters.response = 8U;
    parameters.mod_depth = 0.0F;
    parameters.spillover = true;
    ReverseReverb with_spillover(kSampleRate, 1U, parameters);

    parameters.spillover = false;
    ReverseReverb without_spillover(kSampleRate, 1U, parameters);

    std::vector<float> input(8000U, 0.0F);
    input[4000U] = 0.9F;
    input[4001U] = -0.35F;
    auto tail_input = input;
    with_spillover.process(tail_input, 1U);
    without_spillover.process(input, 1U);

    std::vector<float> tail(12000U, 0.0F);
    auto cleared = tail;
    with_spillover.process_bypassed(tail, 1U);
    without_spillover.process_bypassed(cleared, 1U);
    require(energy(tail) > 1.0e-8,
            "enabled spillover should emit the stored reverse tail on bypass");
    require(energy(cleared) == 0.0,
            "disabled spillover should clear its stored tail on bypass");
}

void test_reset_and_block_partition_invariance() {
    ReverseReverbParameters parameters;
    parameters.mix = 0.65F;
    parameters.size_seconds = 0.12F;
    parameters.diffuse = 0.83F;
    parameters.pitch_cents = 420.0F;
    parameters.pitch_decay = 0.3F;
    parameters.response = 5U;
    parameters.mod_rate_hz = 1.4F;
    parameters.mod_depth = 0.45F;
    parameters.spillover = true;

    constexpr std::size_t frames = 18000U;
    std::vector<float> source(frames * 2U, 0.0F);
    fill_stereo_tone(source);
    source[101U * 2U] += 0.8F;
    auto whole = source;
    auto partitioned = source;
    ReverseReverb whole_effect(kSampleRate, 2U, parameters);
    ReverseReverb split_effect(kSampleRate, 2U, parameters);
    whole_effect.process(whole, 2U);

    constexpr std::array<std::size_t, 7U> chunk_frames{
        1U, 13U, 64U, 257U, 19U, 511U, 1024U};
    std::size_t frame_offset = 0U;
    std::size_t chunk_index = 0U;
    while (frame_offset < frames) {
        const std::size_t count = std::min(
            chunk_frames[chunk_index % chunk_frames.size()],
            frames - frame_offset);
        split_effect.process(std::span<float>(partitioned).subspan(
                                 frame_offset * 2U, count * 2U),
                             2U);
        frame_offset += count;
        ++chunk_index;
    }
    require(whole == partitioned,
            "audio output depends on callback block partitioning");

    whole_effect.reset();
    ReverseReverb fresh_effect(kSampleRate, 2U, parameters);
    auto reset_output = source;
    auto fresh_output = source;
    whole_effect.process(reset_output, 2U);
    fresh_effect.process(fresh_output, 2U);
    require(reset_output == fresh_output,
            "reset did not restore deterministic delay and modulation state");
}

void test_processing_does_not_allocate() {
    ReverseReverbParameters parameters;
    parameters.size_seconds = 0.12F;
    parameters.response = 8U;
    parameters.spillover = true;
    ReverseReverb effect(kSampleRate, 2U, parameters);
    std::array<float, 256U> block{};
    fill_stereo_tone(block);

    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t iteration = 0U; iteration < 1000U; ++iteration) {
        effect.process(block, 2U);
    }
    effect.process_bypassed(block, 2U);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "audio processing allocated after construction");
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_project_defaults_bounds_and_construction();
        test_mix_zero_is_immediate_dry_passthrough();
        test_mono_stereo_finite_output_and_channel_mismatch();
        test_spillover_tail_and_bypass_clear();
        test_reset_and_block_partition_invariance();
        test_processing_does_not_allocate();
        std::cout << "All Reverse Reverb tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::cerr << "Reverse Reverb test failure: " << error.what() << '\n';
        return 1;
    }
}
