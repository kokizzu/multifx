#include "tabletfx/effects/glooper.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <span>
#include <stdexcept>
#include <string_view>
#include <vector>

namespace {

using tabletfx::effects::Glooper;
using tabletfx::effects::GlooperLaneState;

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFramesPerCallback = 128U;
constexpr std::size_t kWarmupCallbacks = 3000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kPi = 3.14159265358979323846;
constexpr double kCallbackDeadlineNs =
    static_cast<double>(kFramesPerCallback) /
    static_cast<double>(kSampleRate) * 1.0e9;

enum class Profile {
    EmptyBypassed,
    Recording,
    Playback,
    PitchShift,
    PitchShiftDown,
    Overdub,
    Reverse,
    Frozen,
};

constexpr std::array<Profile, 8> kProfiles{
    Profile::EmptyBypassed,
    Profile::Recording,
    Profile::Playback,
    Profile::PitchShift,
    Profile::PitchShiftDown,
    Profile::Overdub,
    Profile::Reverse,
    Profile::Frozen,
};

[[nodiscard]] constexpr std::string_view profile_name(
    const Profile profile) noexcept {
    switch (profile) {
        case Profile::EmptyBypassed: return "empty-bypassed-equivalent";
        case Profile::Recording: return "recording-two-lanes";
        case Profile::Playback: return "playback-two-lanes-different-rates";
        case Profile::PitchShift: return "playback-two-lanes-plus-12-semitones";
        case Profile::PitchShiftDown: return "playback-two-lanes-minus-12-semitones";
        case Profile::Overdub: return "overdub-two-lanes";
        case Profile::Reverse: return "reverse-and-forward-playback";
        case Profile::Frozen: return "frozen-playback";
    }
    return "unknown";
}

[[nodiscard]] double percentile(const std::vector<double>& sorted,
                                const double fraction) {
    if (sorted.empty()) return 0.0;
    const std::size_t index = std::min(
        sorted.size() - 1U,
        static_cast<std::size_t>(
            std::ceil(fraction * static_cast<double>(sorted.size())) - 1.0));
    return sorted[index];
}

void fill_input(
    std::array<float, kFramesPerCallback * kChannels>& block,
    double& phase) {
    const double increment = 2.0 * kPi * 110.0 /
        static_cast<double>(kSampleRate);
    for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
        const float sample = static_cast<float>(
            0.18 * std::sin(phase) + 0.035 * std::sin(2.0 * phase));
        phase += increment;
        if (phase >= 2.0 * kPi) phase -= 2.0 * kPi;
        block[frame * kChannels] = sample;
        block[frame * kChannels + 1U] = -0.8F * sample;
    }
}

void capture_short_loop(
    Glooper& effect, const std::size_t lane,
    std::array<float, kFramesPerCallback * kChannels>& block,
    double& phase) {
    if (!effect.record(lane)) {
        throw std::runtime_error("could not start benchmark lane capture");
    }
    fill_input(block, phase);
    effect.process(block, kChannels);
    if (effect.state(lane) == GlooperLaneState::Recording &&
        !effect.stop_recording(lane)) {
        throw std::runtime_error("could not finalize benchmark lane capture");
    }
    if (effect.state(lane) != GlooperLaneState::Playing) {
        throw std::runtime_error("benchmark lane did not enter playback");
    }
}

void prepare_profile(
    Glooper& effect, const Profile profile,
    std::array<float, kFramesPerCallback * kChannels>& block,
    double& phase) {
    if (profile == Profile::EmptyBypassed ||
        profile == Profile::Recording) {
        return;
    }

    effect.set_level(0U, 0.6F);
    effect.set_level(1U, 0.6F);
    const bool playback_rates = profile == Profile::Playback ||
                                profile == Profile::PitchShift ||
                                profile == Profile::PitchShiftDown;
    effect.set_playback_rate(0U, playback_rates ? 1.0F : 1.25F);
    effect.set_playback_rate(1U, playback_rates ? 1.75F : 0.8F);
    effect.set_reverse(0U, profile == Profile::Reverse ||
                               profile == Profile::Frozen);
    effect.set_reverse(1U, false);

    capture_short_loop(effect, 0U, block, phase);
    capture_short_loop(effect, 1U, block, phase);
    if (profile == Profile::PitchShift || profile == Profile::PitchShiftDown) {
        effect.set_pitch_shift_semitones(
            profile == Profile::PitchShift ? 12.0F : -12.0F);
    }

    if (profile == Profile::Overdub) {
        effect.set_overdub(0U, true);
        effect.set_overdub(1U, true);
    } else if (profile == Profile::Frozen) {
        effect.set_frozen(0U, true);
        effect.set_frozen(1U, true);
        effect.set_overdub(0U, true);
        effect.set_overdub(1U, true);
    }
    if (!effect.play(0U) || !effect.play(1U)) {
        throw std::runtime_error("could not start prepared benchmark loops");
    }
}

void rearm_recording(Glooper& effect) {
    for (std::size_t lane = 0U; lane < Glooper::kLaneCount; ++lane) {
        if (effect.state(lane) == GlooperLaneState::Recording &&
            !effect.stop_recording(lane)) {
            throw std::runtime_error("could not finish the preceding capture");
        }
        if (!effect.record(lane)) {
            throw std::runtime_error("could not re-arm benchmark recording");
        }
    }
}

void run_profile(const Profile profile) {
    Glooper effect(kSampleRate, kChannels);
    std::array<float, kFramesPerCallback * kChannels> block{};
    double phase = 0.0;
    prepare_profile(effect, profile, block, phase);

    const auto render_callback = [&] {
        fill_input(block, phase);
        if (profile == Profile::Recording) {
            // Re-arm outside the timed interval because transport/control
            // calls are not part of process() callback cost.
            rearm_recording(effect);
        }
        const auto begin = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto end = std::chrono::steady_clock::now();
        return std::chrono::duration<double, std::nano>(end - begin).count();
    };

    for (std::size_t index = 0U; index < kWarmupCallbacks; ++index) {
        (void)render_callback();
    }
    if (profile != Profile::Recording &&
        profile != Profile::EmptyBypassed &&
        (!effect.play(0U) || !effect.play(1U))) {
        throw std::runtime_error("could not restart loops after warmup");
    }

    std::vector<double> durations_ns;
    durations_ns.reserve(kMeasuredCallbacks);
    double output_checksum = 0.0;
    for (std::size_t index = 0U; index < kMeasuredCallbacks; ++index) {
        durations_ns.push_back(render_callback());
        for (const float sample : block) output_checksum += sample;
    }
    std::sort(durations_ns.begin(), durations_ns.end());

    const auto percent_of_deadline = [](const double duration_ns) {
        return 100.0 * duration_ns / kCallbackDeadlineNs;
    };
    const std::size_t deadline_misses = static_cast<std::size_t>(
        std::count_if(durations_ns.begin(), durations_ns.end(),
                      [](const double duration_ns) {
                          return duration_ns > kCallbackDeadlineNs;
                      }));

    std::cout << profile_name(profile)
              << " sample_rate_hz=" << static_cast<unsigned>(kSampleRate)
              << " channels=" << kChannels
              << " callback_frames=" << kFramesPerCallback
              << " callback_deadline_ms=" << std::fixed << std::setprecision(4)
              << kCallbackDeadlineNs / 1.0e6
              << " effect_memory_bytes=" << effect.memory_bytes()
              << " p50=" << std::setprecision(4)
              << percent_of_deadline(percentile(durations_ns, 0.50)) << "%"
              << " p95=" << percent_of_deadline(percentile(durations_ns, 0.95)) << "%"
              << " p99=" << percent_of_deadline(percentile(durations_ns, 0.99)) << "%"
              << " p99.9=" << percent_of_deadline(percentile(durations_ns, 0.999))
              << "%"
              << " max=" << percent_of_deadline(durations_ns.back()) << "%"
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks
              << " output_checksum=" << output_checksum << '\n';
}

}  // namespace

int main() {
    try {
        std::cout << "Glooper-inspired two-lane project benchmark; desktop "
                     "process() timing only; 48 kHz stereo; "
                  << "warmup=" << kWarmupCallbacks
                  << " measured=" << kMeasuredCallbacks
                  << " callbacks per profile\n";
        for (const Profile profile : kProfiles) run_profile(profile);
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Glooper benchmark failed: " << error.what() << '\n';
        return 1;
    }
}
