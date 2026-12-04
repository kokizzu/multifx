#include "goose_host_bridge.h"

#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <thread>

namespace {

constexpr std::int64_t kFrames = 128;
constexpr std::int64_t kChannels = 2;
constexpr std::int64_t kSamples = kFrames * kChannels;
constexpr std::int64_t kCallbacks = 1000;

std::atomic<bool> g_in_callback{false};
std::atomic<std::uint64_t> g_callback_allocations{0};
std::atomic<std::int64_t> g_processed_blocks{0};
std::atomic<std::int64_t> g_state_bytes{0};

bool run_audio_thread_test() {
    char executable_name[] = "goose_host_bridge_test";
    char* argv[] = {executable_name, nullptr};
    goose_init(1, argv);
    bridge_reset();

    std::array<float, kSamples> samples{};
    std::array<float, kChannels> state{};
    for (std::int64_t callback = 0; callback < kCallbacks; ++callback) {
        for (std::int64_t i = 0; i < kSamples; ++i) {
            const auto value = ((i * 7919 + callback * 104729) % 65536) - 32768;
            samples[static_cast<std::size_t>(i)] = static_cast<float>(value) / 32768.0F;
        }
        std::array<float, kSamples> expected{};
        for (std::int64_t frame = 0; frame < kFrames; ++frame) {
            for (std::int64_t channel = 0; channel < kChannels; ++channel) {
                const auto index = static_cast<std::size_t>(frame * kChannels + channel);
                state[static_cast<std::size_t>(channel)] =
                    samples[index] * 0.25F + state[static_cast<std::size_t>(channel)] * 0.75F;
                expected[index] = state[static_cast<std::size_t>(channel)];
            }
        }

        g_in_callback.store(true, std::memory_order_relaxed);
        bridge_process(sl_f32{samples.data(), kSamples}, static_cast<std::int32_t>(kChannels));
        g_in_callback.store(false, std::memory_order_relaxed);
        for (std::int64_t i = 0; i < kSamples; ++i) {
            if (std::fabs(samples[static_cast<std::size_t>(i)] - expected[static_cast<std::size_t>(i)]) > 2e-6F) {
                goose_exit();
                return false;
            }
        }
    }
    const bool ok = bridge_processed_blocks() == kCallbacks
        && bridge_state_bytes() == 8
        && g_callback_allocations.load(std::memory_order_relaxed) == 0;
    g_processed_blocks.store(bridge_processed_blocks(), std::memory_order_relaxed);
    g_state_bytes.store(bridge_state_bytes(), std::memory_order_relaxed);
    goose_exit();
    return ok;
}

}  // namespace

extern "C" void* __real_malloc(std::size_t size);
extern "C" void* __real_calloc(std::size_t count, std::size_t size);
extern "C" void* __real_realloc(void* pointer, std::size_t size);

extern "C" void* __wrap_malloc(std::size_t size) {
    if (g_in_callback.load(std::memory_order_relaxed)) {
        g_callback_allocations.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_malloc(size);
}

extern "C" void* __wrap_calloc(std::size_t count, std::size_t size) {
    if (g_in_callback.load(std::memory_order_relaxed)) {
        g_callback_allocations.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_calloc(count, size);
}

extern "C" void* __wrap_realloc(void* pointer, std::size_t size) {
    if (g_in_callback.load(std::memory_order_relaxed)) {
        g_callback_allocations.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_realloc(pointer, size);
}

int main() {
    std::atomic<bool> ok{false};
    std::thread audio_thread([&] {
        ok.store(run_audio_thread_test(), std::memory_order_release);
    });
    audio_thread.join();

    if (!ok.load(std::memory_order_acquire)) {
        std::fprintf(stderr, "GOOSE_HOST_BRIDGE_FAIL callbacks=%lld allocations=%llu\n",
                     static_cast<long long>(g_processed_blocks.load(std::memory_order_relaxed)),
                     static_cast<unsigned long long>(g_callback_allocations.load()));
        return 1;
    }
    std::printf("GOOSE_HOST_BRIDGE_PASS callbacks=%lld allocations=%llu state=%lld\n",
                static_cast<long long>(kCallbacks),
                static_cast<unsigned long long>(g_callback_allocations.load()),
                static_cast<long long>(g_state_bytes.load(std::memory_order_relaxed)));
    return 0;
}
