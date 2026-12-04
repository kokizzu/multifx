#include "tabletfx/audio/wasapi_backend.hpp"

#include <cstdint>
#include <cstdio>

namespace {

bool expect(std::uint32_t actual, std::uint32_t expected,
            const char* description) {
    if (actual == expected) return true;
    std::fprintf(stderr, "WASAPI_PERIOD_TEST_FAIL %s: expected %u, got %u\n",
                 description, expected, actual);
    return false;
}

} // namespace

int main() {
    using tabletfx::audio::detail::choose_shared_mode_period_frames;
    using tabletfx::audio::detail::legacy_fallback_requires_new_audio_client;
    using tabletfx::audio::detail::SharedModePeriodInitStatus;

    if (!expect(choose_shared_mode_period_frames(128, 4, 48, 448), 128,
                "exact preferred period")) return 1;
    if (!expect(choose_shared_mode_period_frames(129, 100, 100, 400), 100,
                "nearest lower multiple")) return 1;
    if (!expect(choose_shared_mode_period_frames(199, 100, 100, 400), 200,
                "nearest upper multiple")) return 1;
    if (!expect(choose_shared_mode_period_frames(150, 100, 100, 400), 100,
                "tie prefers lower latency")) return 1;
    if (!expect(choose_shared_mode_period_frames(128, 64, 130, 300), 192,
                "minimum rounds to first valid multiple")) return 1;
    if (!expect(choose_shared_mode_period_frames(1000, 64, 64, 256), 256,
                "maximum rounds to last valid multiple")) return 1;
    if (!expect(choose_shared_mode_period_frames(128, 8, 50, 54), 0,
                "no multiple in the range")) return 1;
    if (!expect(choose_shared_mode_period_frames(128, 0, 48, 448), 0,
                "zero fundamental period")) return 1;
    if (!expect(choose_shared_mode_period_frames(128, 4, 448, 48), 0,
                "invalid min and max")) return 1;

    if (legacy_fallback_requires_new_audio_client(
            SharedModePeriodInitStatus::not_attempted)) {
        std::fprintf(stderr,
                     "WASAPI_PERIOD_TEST_FAIL query/period fallback should reuse client\n");
        return 1;
    }
    if (!legacy_fallback_requires_new_audio_client(
            SharedModePeriodInitStatus::attempted_but_failed)) {
        std::fprintf(stderr,
                     "WASAPI_PERIOD_TEST_FAIL failed period init must reactivate client\n");
        return 1;
    }

    std::puts("WASAPI period selection and fallback tests passed");
    return 0;
}
