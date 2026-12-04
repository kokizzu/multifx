#include "goose_host_bridge.h"

#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>

int main(int argc, char** argv) {
    constexpr std::int64_t frames = 128;
    constexpr std::int64_t channels = 2;
    constexpr std::int64_t samples_count = frames * channels;
    constexpr std::int64_t callbacks = 1000;

    goose_init(argc, argv);
    bridge_reset();
    std::array<float, samples_count> samples{};
    std::array<float, channels> state{};

    for (std::int64_t callback = 0; callback < callbacks; ++callback) {
        for (std::int64_t i = 0; i < samples_count; ++i) {
            const auto value = ((i * 7919 + callback * 104729) % 65536) - 32768;
            samples[static_cast<std::size_t>(i)] = static_cast<float>(value) / 32768.0F;
        }
        std::array<float, samples_count> expected{};
        for (std::int64_t frame = 0; frame < frames; ++frame) {
            for (std::int64_t channel = 0; channel < channels; ++channel) {
                const auto index = static_cast<std::size_t>(frame * channels + channel);
                state[static_cast<std::size_t>(channel)] =
                    samples[index] * 0.25F + state[static_cast<std::size_t>(channel)] * 0.75F;
                expected[index] = state[static_cast<std::size_t>(channel)];
            }
        }
        bridge_process(sl_f32{samples.data(), samples_count}, static_cast<std::int32_t>(channels));
        for (std::int64_t i = 0; i < samples_count; ++i) {
            if (std::fabs(samples[static_cast<std::size_t>(i)] - expected[static_cast<std::size_t>(i)]) > 2e-6F) {
                goose_exit();
                std::fprintf(stderr, "GOOSE_WINDOWS_BRIDGE_FAIL callback=%lld\n",
                             static_cast<long long>(callback));
                return 1;
            }
        }
    }

    const auto processed_blocks = bridge_processed_blocks();
    const auto state_bytes = bridge_state_bytes();
    const bool ok = processed_blocks == callbacks && state_bytes == 8;
    goose_exit();
    if (!ok) {
        std::fprintf(stderr, "GOOSE_WINDOWS_BRIDGE_FAIL callbacks=%lld state=%lld\n",
                     static_cast<long long>(processed_blocks),
                     static_cast<long long>(state_bytes));
        return 1;
    }
    std::printf("GOOSE_WINDOWS_BRIDGE_PASS callbacks=%lld state=%lld\n",
                static_cast<long long>(processed_blocks),
                static_cast<long long>(state_bytes));
    return 0;
}
