#include "tabletfx/effects/feedbacker.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string_view>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kCallbackFrames = 128U;
constexpr std::size_t kWarmupCallbacks = 1000U;
constexpr std::size_t kMeasuredCallbacks = 20000U;
constexpr double kCallbackDeadlineNs =
    1.0e9 * static_cast<double>(kCallbackFrames) / kSampleRate;
constexpr double kPi = 3.14159265358979323846;

struct Profile {
    std::string_view name;
    tabletfx::effects::FeedbackerType type;
    double input_hz;
};

[[nodiscard]] double percentile(const std::vector<double>& sorted,
                                const double p) {
    const std::size_t index = static_cast<std::size_t>(
        p * static_cast<double>(sorted.size() - 1U));
    return sorted[index];
}

void run_profile(const Profile profile) {
    using namespace tabletfx::effects;
    FeedbackerParameters parameters;
    parameters.type = profile.type;
    parameters.feedback_gain = 0.25F;
    parameters.attack_ms = 20.0F;
    parameters.release_ms = 600.0F;
    parameters.dry_kill = FeedbackerDryKill::On;
    parameters.silence_threshold_db = -60.0F;
    parameters.onset_threshold_db = -36.0F;
    parameters.offset_threshold_db = 24.0F;
    Feedbacker effect(kSampleRate, kChannels, parameters);

    std::array<float, kCallbackFrames * kChannels> block{};
    std::vector<double> durations_ns;
    durations_ns.reserve(kMeasuredCallbacks);
    std::size_t input_frame = 0U;
    std::size_t processed_frames = 0U;
    std::size_t onset_to_tone_samples =
        std::numeric_limits<std::size_t>::max();
    double peak_output = 0.0;
    std::size_t deadline_misses = 0U;
    bool measure_deadline_misses = false;

    const auto render_callback = [&]() {
        for (std::size_t frame = 0U; frame < kCallbackFrames; ++frame) {
            const double phase = 2.0 * kPi * profile.input_hz *
                static_cast<double>(input_frame++) /
                static_cast<double>(kSampleRate);
            const float sample = static_cast<float>(0.22 * std::sin(phase));
            block[frame * kChannels] = sample;
            block[frame * kChannels + 1U] = sample;
        }

        const auto begin = std::chrono::steady_clock::now();
        effect.process(block, kChannels);
        const auto end = std::chrono::steady_clock::now();
        for (std::size_t frame = 0U; frame < kCallbackFrames; ++frame) {
            const float sample = block[frame * kChannels];
            peak_output = std::max(peak_output,
                                   std::abs(static_cast<double>(sample)));
            if (onset_to_tone_samples ==
                    std::numeric_limits<std::size_t>::max() &&
                std::abs(sample) >= 0.05F) {
                onset_to_tone_samples = processed_frames + frame;
            }
        }
        processed_frames += kCallbackFrames;
        const double elapsed_ns =
            std::chrono::duration<double, std::nano>(end - begin).count();
        if (measure_deadline_misses && elapsed_ns > kCallbackDeadlineNs) {
            ++deadline_misses;
        }
        return elapsed_ns;
    };

    for (std::size_t index = 0U; index < kWarmupCallbacks; ++index) {
        (void)render_callback();
    }
    measure_deadline_misses = true;
    for (std::size_t index = 0U; index < kMeasuredCallbacks; ++index) {
        durations_ns.push_back(render_callback());
    }
    std::sort(durations_ns.begin(), durations_ns.end());

    const auto percent = [](const double ns) {
        return 100.0 * ns / kCallbackDeadlineNs;
    };
    const double detector_response_ms = static_cast<double>(
        effect.last_pitch_response_samples()) * 1000.0 / kSampleRate;
    const double tone_onset_ms = onset_to_tone_samples ==
            std::numeric_limits<std::size_t>::max()
        ? -1.0
        : static_cast<double>(onset_to_tone_samples) * 1000.0 / kSampleRate;

    std::cout << profile.name
              << " memory_bytes=" << effect.memory_bytes()
              << " dry_path_fixed_latency_samples="
              << effect.fixed_dry_path_latency_samples()
              << " detected_onset_to_pitch_samples="
              << effect.last_pitch_response_samples()
              << " detected_onset_to_pitch_ms=" << detector_response_ms
              << " input_start_to_feedback_tone_samples="
              << onset_to_tone_samples
              << " input_start_to_feedback_tone_ms=" << tone_onset_ms
              << " peak_output=" << peak_output
              << " callback_budget_percent[p50/p95/p99/p99.9/max]="
              << std::fixed << std::setprecision(4)
              << percent(percentile(durations_ns, 0.50)) << '/'
              << percent(percentile(durations_ns, 0.95)) << '/'
              << percent(percentile(durations_ns, 0.99)) << '/'
              << percent(percentile(durations_ns, 0.999)) << '/'
              << percent(durations_ns.back())
              << " deadline_misses=" << deadline_misses << '/'
              << kMeasuredCallbacks << '\n';
}

} // namespace

int main() {
    std::cout << "Feedbacker project DSP benchmark; desktop timing only; "
              << "48 kHz stereo, " << kCallbackFrames << " frames/callback, "
              << "deadline=" << std::fixed << std::setprecision(4)
              << kCallbackDeadlineNs / 1.0e6 << " ms, warmup="
              << kWarmupCallbacks << ", measured=" << kMeasuredCallbacks
              << " callbacks/profile\n";
    for (const Profile profile : {
             Profile{"unison-220-Hz", tabletfx::effects::FeedbackerType::Unison,
                     220.0},
             Profile{"mid-to-low-220-Hz",
                     tabletfx::effects::FeedbackerType::MidToLow, 220.0},
             Profile{"high-to-low-low-E",
                     tabletfx::effects::FeedbackerType::HighToLow, 82.4069},
             Profile{"random-onset-440-Hz",
                     tabletfx::effects::FeedbackerType::RandomOnset, 440.0},
         }) {
        run_profile(profile);
    }
}
