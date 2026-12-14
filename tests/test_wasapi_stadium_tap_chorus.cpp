#include "tabletfx/audio/wasapi_live_effect_processor.hpp"

#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <new>

namespace {
std::atomic<std::size_t> allocation_count{0U};

bool expect(bool condition, const char* message) {
    if (!condition) {
        std::fprintf(stderr, "WASAPI_STADIUM_TAP_CHORUS_FAIL %s\n", message);
        return false;
    }
    return true;
}
} // namespace

void* operator new(const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    WasapiLiveEffectProcessor baseline(WasapiLiveEffectId::chorus);
    WasapiLiveEffectProcessor tapped(WasapiLiveEffectId::chorus);
    WasapiLiveEffectProcessor not_ready(WasapiLiveEffectId::chorus);
    WasapiLiveEffectProcessor other_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(!not_ready.request_chorus_modulation_phase_reset(),
                "reject Chorus reset before the audio runtime is ready") ||
        !expect(baseline.supported() && tapped.supported() &&
                    other_effect.supported(),
                "construct supported Chorus and non-Chorus paths") ||
        !expect(baseline.configure_runtime(runtime) &&
                    tapped.configure_runtime(runtime) &&
                    other_effect.configure_runtime(runtime),
                "prepare portable Chorus callback routes") ||
        !expect(!other_effect.request_chorus_modulation_phase_reset(),
                "reject a Chorus reset request on a different effect")) {
        return 1;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> baseline_output{};
    std::array<float, 256U> tapped_output{};
    constexpr std::uint32_t kHistoryBlocks = 375U;
    constexpr double kPi = 3.14159265358979323846;
    std::uint64_t frame_index = 0U;
    for (std::uint32_t block = 0U; block < kHistoryBlocks; ++block) {
        for (std::uint32_t frame = 0U; frame < runtime.max_block_frames; ++frame) {
            const float sample = static_cast<float>(0.4 * std::sin(
                2.0 * kPi * 277.0 * static_cast<double>(frame_index) /
                static_cast<double>(runtime.sample_rate_hz)));
            input[static_cast<std::size_t>(frame) * 2U] = sample;
            input[static_cast<std::size_t>(frame) * 2U + 1U] = sample * 0.8F;
            ++frame_index;
        }
        WasapiLiveEffectProcessor::process_callback(
            &baseline, input.data(), 2U, baseline_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &tapped, input.data(), 2U, tapped_output.data(), 2U, 128U);
        if (!expect(baseline_output == tapped_output,
                    "identical Chorus histories produce identical output before reset")) {
            return 1;
        }
    }

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(tapped.request_chorus_modulation_phase_reset(),
                "queue Chorus phase reset from the host control thread")) {
        return 1;
    }
    for (std::uint32_t frame = 0U; frame < runtime.max_block_frames; ++frame) {
        const float sample = static_cast<float>(0.4 * std::sin(
            2.0 * kPi * 431.0 * static_cast<double>(frame_index) /
            static_cast<double>(runtime.sample_rate_hz)));
        input[static_cast<std::size_t>(frame) * 2U] = sample;
        input[static_cast<std::size_t>(frame) * 2U + 1U] = sample * 0.8F;
        ++frame_index;
    }
    WasapiLiveEffectProcessor::process_callback(
        &baseline, input.data(), 2U, baseline_output.data(), 2U, 128U);
    WasapiLiveEffectProcessor::process_callback(
        &tapped, input.data(), 2U, tapped_output.data(), 2U, 128U);
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);

    double difference_energy = 0.0;
    for (std::size_t sample = 0U; sample < tapped_output.size(); ++sample) {
        if (!std::isfinite(tapped_output[sample]) ||
            !std::isfinite(baseline_output[sample])) {
            return expect(false, "Windows Chorus output remains finite") ? 0 : 1;
        }
        const double difference = static_cast<double>(tapped_output[sample]) -
                                  baseline_output[sample];
        difference_energy += difference * difference;
    }
    if (!expect(difference_energy > 1.0e-5,
                "queued Windows reset changes the next Chorus callback") ||
        !expect(allocations_before == allocations_after,
                "request and callback phase reset allocate no memory") ||
        !expect(!baseline.callback_failed() && !tapped.callback_failed(),
                "Chorus callbacks remain healthy")) {
        return 1;
    }
    std::puts("WASAPI Stadium TAP-to-Chorus callback reset passed.");
    return 0;
}
