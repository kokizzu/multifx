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

bool expect(bool condition, const char* label) {
    if (!condition) {
        std::fprintf(stderr, "WASAPI_LIVE_HOST_TEST_FAIL %s\n", label);
        return false;
    }
    return true;
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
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
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId selected = WasapiLiveEffectId::clean_boost;
    if (!expect(parse_wasapi_live_effect_id("peak-limiter", selected) &&
                    selected == WasapiLiveEffectId::peak_limiter,
                "stable peak-limiter ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("clean-boost", selected) &&
                    wasapi_live_effect_id(selected) == "clean-boost",
                "stable clean-boost ID")) return 1;
    if (!expect(!parse_wasapi_live_effect_id("unknown-effect", selected),
                "reject unknown effect ID")) return 1;

    {
        WasapiLiveEffectProcessor processor;
        std::array<float, 2U> input{0.25F, -0.25F};
        std::array<float, 2U> output{9.0F, 9.0F};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 1U);
        if (!expect(output == std::array<float, 2U>{0.0F, 0.0F} &&
                        !processor.callback_failed(),
                    "startup remains silent until runtime is configured")) return 1;

        const WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
        if (!expect(processor.configure_runtime(stereo_runtime),
                    "configure default stereo runtime")) return 1;
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 1U);
        if (!expect(output == input, "default limiter leaves safe signal unchanged")) return 1;

        input = {1.0F, -1.0F};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 1U);
        if (!expect(std::abs(output[0]) <= 0.891251F &&
                        std::abs(output[1]) <= 0.891251F,
                    "default limiter clamps to its -1 dBFS ceiling")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor(WasapiLiveEffectId::clean_boost);
        const WasapiRuntimeInfo mono_to_stereo{44100U, 64U, 1U, 2U};
        if (!expect(processor.configure_runtime(mono_to_stereo),
                    "configure mono-in stereo-out runtime")) return 1;
        const std::array<float, 2U> input{0.2F, -0.4F};
        std::array<float, 4U> output{};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 1U, output.data(), 2U, 2U);
        if (!expect(output == std::array<float, 4U>{0.2F, 0.2F, -0.4F, -0.4F},
                    "mono capture duplicates to stereo without allocation")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor;
        const WasapiRuntimeInfo stereo_to_mono{48000U, 128U, 2U, 1U};
        if (!expect(processor.configure_runtime(stereo_to_mono),
                    "configure stereo-in mono-out runtime")) return 1;
        const std::array<float, 2U> input{0.2F, 0.4F};
        std::array<float, 1U> output{};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 1U, 1U);
        if (!expect(std::abs(output[0] - 0.3F) < 1.0e-6F,
                    "stereo capture averages to mono")) return 1;

        std::array<float, 2U> invalid_output{7.0F, 7.0F};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, invalid_output.data(), 2U, 1U);
        if (!expect(processor.callback_failed() &&
                        invalid_output == std::array<float, 2U>{0.0F, 0.0F},
                    "runtime layout change silences output and raises status")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor;
        const WasapiRuntimeInfo unsupported_runtime{48000U, 128U, 6U, 2U};
        if (!expect(!processor.configure_runtime(unsupported_runtime),
                    "reject multichannel core layout")) return 1;
        if (!expect(!processor.configure_runtime(
                        WasapiRuntimeInfo{192001U, 128U, 2U, 2U}),
                    "reject unsupported sample rate")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor;
        if (!expect(processor.configure_runtime(
                        WasapiRuntimeInfo{48000U, 128U, 2U, 2U}),
                    "configure callback allocation test")) return 1;
        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        input.fill(0.1F);
        const auto before = allocation_count.load(std::memory_order_relaxed);
        for (std::size_t call = 0U; call < 500U; ++call) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        const auto after = allocation_count.load(std::memory_order_relaxed);
        if (!expect(before == after && !processor.callback_failed(),
                    "500 prepared callbacks allocate nothing")) return 1;
    }

    std::puts("WASAPI live host processor tests passed");
    return 0;
}
