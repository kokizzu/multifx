#include "tabletfx/audio/linux_jack_bridge.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <exception>
#include <new>
#include <string>
#include <vector>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocations{0U};

void note_allocation() noexcept {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocations.fetch_add(1U, std::memory_order_relaxed);
    }
}

bool expect(const bool condition, const char* label) {
    if (!condition) std::fprintf(stderr, "LINUX_JACK_TEST_FAIL %s\n", label);
    return condition;
}

std::size_t percentile_index(const std::size_t count,
                             const unsigned percentile) noexcept {
    if (count == 0U) return 0U;
    return std::min(count - 1U, (count * percentile) / 100U);
}

bool test_prerecorded_guitar_bridge() {
#ifndef TABLETFX_SOURCE_DIR
    return expect(false, "test build defines the source directory");
#else
    const auto path = std::string(TABLETFX_SOURCE_DIR) +
        "/testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    tabletfx::AudioBuffer guitar;
    try {
        guitar = tabletfx::read_wav(path);
    } catch (const std::exception& error) {
        std::fprintf(stderr, "Could not read prerecorded guitar fixture: %s\n",
                     error.what());
        return false;
    }
    if (!expect(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                    guitar.frames() > 4096U,
                "load verified stereo, 48 kHz Guitar-TECHS DI audio")) {
        return false;
    }

    std::array<std::vector<float>, 2U> input_planes{
        std::vector<float>(guitar.frames()),
        std::vector<float>(guitar.frames())};
    std::array<std::vector<float>, 2U> output_planes{
        std::vector<float>(guitar.frames(), 0.0F),
        std::vector<float>(guitar.frames(), 0.0F)};
    for (std::size_t frame = 0U; frame < guitar.frames(); ++frame) {
        input_planes[0][frame] = guitar.interleaved[frame * 2U];
        input_planes[1][frame] = guitar.interleaved[frame * 2U + 1U];
    }

    tabletfx::audio::LinuxJackAudioBridge bridge;
    if (!expect(bridge.prepare(tabletfx::audio::WasapiLiveEffectId::mice_distortion,
                               guitar.sample_rate, guitar.channels, 512U),
                "prepare project Mice Distortion at the JACK float32 boundary")) {
        return false;
    }

    constexpr std::array<std::uint32_t, 6U> variable_blocks{
        1U, 37U, 128U, 129U, 257U, 511U};
    std::vector<std::uint64_t> durations_ns;
    constexpr std::size_t kMeasuredCallbacks = 2000U;
    durations_ns.reserve(kMeasuredCallbacks);
    allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    std::size_t frame_offset = 0U;
    std::size_t block_index = 0U;
    for (unsigned iteration = 0U; iteration < 64U; ++iteration) {
        const auto requested = variable_blocks[block_index % variable_blocks.size()];
        const auto frames = static_cast<std::uint32_t>(std::min<std::size_t>(
            requested, guitar.frames() - frame_offset));
        const std::array<const float*, 2U> inputs{
            input_planes[0].data() + frame_offset,
            input_planes[1].data() + frame_offset};
        const std::array<float*, 2U> outputs{
            output_planes[0].data() + frame_offset,
            output_planes[1].data() + frame_offset};
        bridge.process(inputs, outputs, frames);
        frame_offset += frames;
        if (frame_offset + 512U >= guitar.frames()) frame_offset = 0U;
        ++block_index;
    }

    frame_offset = 0U;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        if (frame_offset + 128U > guitar.frames()) frame_offset = 0U;
        const std::array<const float*, 2U> inputs{
            input_planes[0].data() + frame_offset,
            input_planes[1].data() + frame_offset};
        const std::array<float*, 2U> outputs{
            output_planes[0].data() + frame_offset,
            output_planes[1].data() + frame_offset};
        const auto start = std::chrono::steady_clock::now();
        bridge.process(inputs, outputs, 128U);
        const auto stop = std::chrono::steady_clock::now();
        durations_ns.push_back(static_cast<std::uint64_t>(
            std::chrono::duration_cast<std::chrono::nanoseconds>(stop - start)
                .count()));
        frame_offset += 128U;
    }
    count_allocations.store(false, std::memory_order_release);

    if (!expect(allocations.load(std::memory_order_relaxed) == 0U,
                "JACK bridge and selected DSP allocate nothing in process calls") ||
        !expect(bridge.oversized_callback_count() == 0U &&
                    !bridge.callback_failed(),
                "recorded guitar processing remains within prepared block bounds")) {
        return false;
    }

    bool output_nonzero = false;
    bool output_finite = true;
    for (const auto& channel : output_planes) {
        for (const float sample : channel) {
            output_nonzero = output_nonzero || std::abs(sample) > 1.0e-7F;
            output_finite = output_finite && std::isfinite(sample);
        }
    }
    if (!expect(output_nonzero && output_finite,
                "recorded guitar produces finite, audible processed output")) {
        return false;
    }

    std::sort(durations_ns.begin(), durations_ns.end());
    const auto deadline_ns =
        128.0 * 1.0e9 / static_cast<double>(guitar.sample_rate);
    const auto p50 = static_cast<double>(durations_ns[
        percentile_index(durations_ns.size(), 50U)]);
    const auto p95 = static_cast<double>(durations_ns[
        percentile_index(durations_ns.size(), 95U)]);
    std::printf(
        "LINUX_JACK_BRIDGE effect=mice-distortion rate_hz=%u block_frames=128 "
        "channels=2 warmup_callbacks=64 measured_callbacks=%zu deadline_ns=%.1f "
        "p50_ns=%.1f p95_ns=%.1f p50_percent=%.5f p95_percent=%.5f "
        "workspace_bytes=%zu processor_object_bytes=%zu "
        "allocations=%zu ",
        guitar.sample_rate, kMeasuredCallbacks, deadline_ns, p50, p95,
        100.0 * p50 / deadline_ns, 100.0 * p95 / deadline_ns,
        bridge.workspace_bytes(), bridge.processor_object_bytes(),
        allocations.load(std::memory_order_relaxed));
    std::size_t selected_effect_state_bytes = 0U;
    const bool has_selected_effect_state =
        bridge.selected_effect_state_bytes(selected_effect_state_bytes);
    if (has_selected_effect_state) {
        std::printf("selected_effect_state_bytes=%zu\n",
                    selected_effect_state_bytes);
    } else {
        std::puts("selected_effect_state_bytes=not-reported");
    }

    return expect(bridge.workspace_bytes() == 512U * 2U * 2U * sizeof(float) &&
                      bridge.processor_object_bytes() > 0U &&
                      has_selected_effect_state &&
                      selected_effect_state_bytes > 0U,
                  "report bounded workspace and selected effect memory separately");
#endif
}

bool test_mono_bridge() {
    constexpr std::size_t kCapacity = 512U;
    std::array<float, kCapacity> input{};
    std::array<float, kCapacity> output{};
    for (std::size_t frame = 0U; frame < kCapacity; ++frame) {
        input[frame] = 0.1F * std::sin(static_cast<float>(frame) * 0.05F);
    }
    tabletfx::audio::LinuxJackAudioBridge bridge;
    if (!expect(bridge.prepare(tabletfx::audio::WasapiLiveEffectId::clean_boost,
                               48000U, 1U, kCapacity),
                "prepare mono JACK input and output")) {
        return false;
    }
    constexpr std::array<std::uint32_t, 4U> blocks{17U, 128U, 129U, 238U};
    std::size_t offset = 0U;
    allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (const auto frames : blocks) {
        const std::array<const float*, 2U> inputs{input.data() + offset, nullptr};
        const std::array<float*, 2U> outputs{output.data() + offset, nullptr};
        bridge.process(inputs, outputs, frames);
        offset += frames;
    }
    count_allocations.store(false, std::memory_order_release);
    const bool finite = std::all_of(output.begin(), output.end(),
                                    [](const float value) {
                                        return std::isfinite(value);
                                    });
    return expect(finite && offset == kCapacity &&
                      allocations.load(std::memory_order_relaxed) == 0U &&
                      bridge.oversized_callback_count() == 0U &&
                      !bridge.callback_failed(),
                  "mono and variable-size blocks remain bounded and finite");
}

bool test_oversized_callback_request() {
    constexpr std::uint32_t kCapacity = 256U;
    constexpr std::uint32_t kOversizedFrames = kCapacity + 1U;
    std::array<float, kOversizedFrames> input{};
    std::array<float, kOversizedFrames> output{};
    output.fill(1.0F);
    tabletfx::audio::LinuxJackAudioBridge bridge;
    if (!expect(bridge.prepare(tabletfx::audio::WasapiLiveEffectId::clean_boost,
                               48000U, 1U, kCapacity),
                "prepare bounded bridge before oversized callback")) {
        return false;
    }
    const std::array<const float*, 2U> inputs{input.data(), nullptr};
    const std::array<float*, 2U> outputs{output.data(), nullptr};
    allocations.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bridge.process(inputs, outputs, kOversizedFrames);
    count_allocations.store(false, std::memory_order_release);
    const bool silent = std::all_of(output.begin(), output.end(),
                                    [](const float sample) {
                                        return sample == 0.0F;
                                    });
    return expect(silent && bridge.oversized_callback_count() == 1U &&
                      bridge.requested_capacity_frames() == kOversizedFrames &&
                      allocations.load(std::memory_order_relaxed) == 0U,
                  "oversized block silences allocation-free and requests control-thread reprepare");
}

} // namespace

void* operator new(const std::size_t size) {
    note_allocation();
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    note_allocation();
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new(const std::size_t size, const std::align_val_t alignment) {
    note_allocation();
    void* memory = nullptr;
    const auto requested_size = size == 0U ? 1U : size;
    if (posix_memalign(&memory, static_cast<std::size_t>(alignment),
                       requested_size) == 0) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size,
                     const std::align_val_t alignment) {
    return ::operator new(size, alignment);
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::align_val_t) noexcept {
    std::free(memory);
}
void operator delete[](void* memory, std::align_val_t) noexcept {
    std::free(memory);
}
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t,
                     std::align_val_t) noexcept {
    std::free(memory);
}
void operator delete[](void* memory, std::size_t,
                       std::align_val_t) noexcept {
    std::free(memory);
}

int main() {
    if (!test_mono_bridge() || !test_prerecorded_guitar_bridge() ||
        !test_oversized_callback_request()) {
        return 1;
    }
    std::puts("Linux JACK audio bridge tests passed");
    return 0;
}
