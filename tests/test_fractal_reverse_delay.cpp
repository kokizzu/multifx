#include "tabletfx/effects/fractal_reverse_delay.hpp"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <span>
#include <vector>

namespace {
bool count_allocations = false;
std::size_t allocation_count = 0U;

void require(bool condition, const char* message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        std::exit(1);
    }
}

bool near(float left, float right, float tolerance = 1.0e-5F) {
    return std::abs(left - right) <= tolerance;
}
} // namespace

void* operator new(std::size_t size) {
    if (count_allocations) {
        ++allocation_count;
    }
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    using tabletfx::FractalReverseDelay;
    using tabletfx::FractalReverseDelayParameters;

    FractalReverseDelayParameters parameters;
    parameters.time_ms = 80.0F;
    parameters.crossfade_ms = 0.0F;
    parameters.feedback = 0.0F;
    parameters.mix = 1.0F;
    FractalReverseDelay effect(8000.0F, parameters);
    const std::size_t window = effect.wet_latency_frames();
    require(window == 640U, "80 ms at 8 kHz gives a 640-frame window");
    require(effect.memory_bytes() >= sizeof(effect), "memory includes object");
    const std::size_t compact_memory = effect.memory_bytes();
    require(compact_memory < 64U * 1024U,
            "default capture allocates only a compact bounded ring");

    std::vector<float> input(window * 2U + 4U, 0.0F);
    for (std::size_t index = 0U; index < window; ++index) {
        input[index] = static_cast<float>(index + 1U);
    }
    effect.process(std::span<float>(input.data(), window), 1U);
    require(near(input[0], 0.0F), "wet-only output stays silent while recording");

    std::vector<float> output(window + 2U, 0.0F);
    effect.process(std::span<float>(output.data(), output.size()), 1U);
    require(near(output[0], static_cast<float>(window)),
            "first wet sample is the last recorded input sample");
    require(near(output[window - 1U], 1.0F),
            "reverse clip ends at the first recorded input sample");

    parameters.time_ms = 80.0F;
    parameters.crossfade_ms = 20.0F;
    effect.configure(parameters);
    effect.reset();
    std::vector<float> overlapped(window * 2U + 4U, 0.0F);
    std::fill(overlapped.begin(), overlapped.begin() +
                  static_cast<std::ptrdiff_t>(window), 0.1F);
    std::fill(overlapped.begin() + static_cast<std::ptrdiff_t>(window),
              overlapped.begin() + static_cast<std::ptrdiff_t>(window * 2U),
              0.9F);
    effect.process(overlapped, 1U);
    const std::size_t overlap = static_cast<std::size_t>(
        effect.parameters().crossfade_ms * 8.0F);
    const std::size_t hop = window - overlap;
    const float crossfade_start = overlapped[window + hop];
    const float crossfade_end = overlapped[window + hop + overlap - 1U];
    require(crossfade_start > 0.1F && crossfade_start < 0.2F,
            "overlap begins with a gradual transition to the new snippet");
    require(crossfade_end > 0.8F && crossfade_end < 0.9F,
            "overlap ends with the new snippet dominant");

    parameters.mix = 0.0F;
    parameters.run = true;
    effect.configure(parameters);
    effect.reset();
    std::vector<float> dry{0.25F, -0.5F, 0.75F};
    const std::vector<float> dry_expected = dry;
    effect.process(dry, 1U);
    for (std::size_t index = 0U; index < dry.size(); ++index) {
        require(near(dry[index], dry_expected[index]),
                "zero mix is exact dry passthrough");
    }

    parameters.time_ms = -20.0F;
    parameters.crossfade_ms = 900.0F;
    parameters.feedback = 3.0F;
    parameters.mix = std::numeric_limits<float>::quiet_NaN();
    effect.configure(parameters);
    const auto bounded = effect.parameters();
    require(near(bounded.time_ms, 80.0F), "time is clamped");
    require(near(bounded.crossfade_ms, 40.0F),
            "crossfade is capped to half the selected window");
    require(near(bounded.feedback, 0.85F), "feedback is clamped below unity");
    require(near(bounded.mix, 0.25F), "non-finite mix falls back to default");

    parameters = {};
    parameters.time_ms = 80.0F;
    parameters.crossfade_ms = 10.0F;
    parameters.feedback = 0.85F;
    parameters.mix = 1.0F;
    effect.configure(parameters);
    effect.reset();
    std::vector<float> noise(window * 8U, 0.0F);
    for (std::size_t index = 0U; index < window; ++index) {
        noise[index] = (index % 2U == 0U) ? 1.0F : -1.0F;
    }
    effect.process(noise, 1U);
    for (float sample : noise) {
        require(std::isfinite(sample), "feedback remains finite");
    }

    parameters = {};
    parameters.time_ms = 80.0F;
    parameters.feedback = 0.85F;
    parameters.mix = 1.0F;
    effect.configure(parameters);
    effect.reset();
    std::vector<float> invalid_input(window * 3U, 0.25F);
    invalid_input[0] = std::numeric_limits<float>::quiet_NaN();
    invalid_input[window / 2U] = std::numeric_limits<float>::infinity();
    effect.process(invalid_input, 1U);
    for (float sample : invalid_input) {
        require(std::isfinite(sample),
                "non-finite input cannot poison reverse-delay output");
    }

    parameters = {};
    parameters.time_ms = 80.0F;
    parameters.mix = 1.0F;
    parameters.trigger_restart = false;
    effect.configure(parameters);
    effect.reset();
    std::vector<float> mono(window + 16U, 0.0F);
    mono[0] = 0.5F;
    effect.process(std::span<float>(mono.data(), window / 2U), 1U);
    parameters.run = false;
    effect.configure(parameters);
    std::vector<float> muted(window / 2U, 0.25F);
    effect.process(muted, 1U);
    for (float sample : muted) {
        require(near(sample, 0.0F), "Run off mutes wet playback");
    }
    parameters.run = true;
    effect.configure(parameters);
    std::vector<float> resumed(window, 0.0F);
    effect.process(resumed, 1U);
    require(std::any_of(resumed.begin(), resumed.end(),
                        [](float sample) { return std::abs(sample) > 1.0e-6F; }),
            "Run resumes from continuous background recording");

    // With Trigger Restart enabled, switching Run back on starts a fresh
    // capture boundary, rather than reusing the previous rolling phase.
    parameters = {};
    parameters.time_ms = 80.0F;
    parameters.crossfade_ms = 0.0F;
    parameters.feedback = 0.0F;
    parameters.mix = 1.0F;
    parameters.trigger_restart = true;
    effect.configure(parameters);
    effect.reset();
    std::vector<float> before_restart(window / 2U, 0.2F);
    effect.process(before_restart, 1U);
    parameters.run = false;
    effect.configure(parameters);
    std::vector<float> while_stopped(window / 2U, 0.3F);
    effect.process(while_stopped, 1U);
    parameters.run = true;
    effect.configure(parameters);
    std::vector<float> restarted_capture(window, 0.7F);
    effect.process(restarted_capture, 1U);
    require(std::all_of(restarted_capture.begin(), restarted_capture.end(),
                        [](float sample) { return std::abs(sample) < 1.0e-6F; }),
            "Run with Trigger Restart records a fresh window before playback");
    std::vector<float> restarted_playback(window, 0.0F);
    effect.process(restarted_playback, 1U);
    require(near(restarted_playback.front(), 0.7F) &&
                near(restarted_playback.back(), 0.7F),
            "restarted reverse playback contains only the new capture");

    // Chunk boundaries must not affect the reversed stream.
    parameters = {};
    parameters.time_ms = 80.0F;
    parameters.crossfade_ms = 12.0F;
    parameters.feedback = 0.2F;
    parameters.mix = 0.7F;
    FractalReverseDelay whole(8000.0F, parameters);
    FractalReverseDelay partitioned(8000.0F, parameters);
    std::vector<float> whole_audio(window * 4U, 0.0F);
    for (std::size_t index = 0U; index < whole_audio.size(); ++index) {
        whole_audio[index] = std::sin(static_cast<float>(index) * 0.017F) * 0.4F;
    }
    auto partitioned_audio = whole_audio;
    whole.process(whole_audio, 1U);
    std::size_t offset = 0U;
    for (const std::size_t block : {1U, 7U, 64U, 13U, 257U, 31U}) {
        if (offset >= partitioned_audio.size()) break;
        const std::size_t count = std::min(
            block, partitioned_audio.size() - offset);
        partitioned.process(
            std::span<float>(partitioned_audio.data() + offset, count), 1U);
        offset += count;
    }
    if (offset < partitioned_audio.size()) {
        partitioned.process(
            std::span<float>(partitioned_audio.data() + offset,
                             partitioned_audio.size() - offset),
            1U);
    }
    for (std::size_t index = 0U; index < whole_audio.size(); ++index) {
        require(near(whole_audio[index], partitioned_audio[index], 1.0e-6F),
                "processing is independent of callback partitioning");
    }

    // The control path can grow the history, while the audio path remains
    // allocation-free and storage never exceeds the two-second cap.
    const std::size_t before_growth = effect.memory_bytes();
    parameters.time_ms = 2000.0F;
    parameters.crossfade_ms = 1000.0F;
    effect.configure(parameters);
    const std::size_t maximum_memory = effect.memory_bytes();
    require(maximum_memory > before_growth,
            "longer configured Time grows the history outside processing");
    require(maximum_memory <= sizeof(effect) +
                                  2U * 384001U * 2U * sizeof(float),
            "history storage remains within its 2-second stereo cap");

    effect.reset();
    std::vector<float> callback(256U * 2U, 0.1F);
    allocation_count = 0U;
    count_allocations = true;
    for (unsigned int block = 0U; block < 32U; ++block) {
        effect.process(callback, 2U);
    }
    count_allocations = false;
    require(allocation_count == 0U, "process performs no allocations");

    std::vector<float> unsupported_channels{0.25F, -0.5F, 0.75F};
    const auto unsupported_expected = unsupported_channels;
    effect.process(unsupported_channels, 3U);
    require(unsupported_channels == unsupported_expected,
            "unsupported channel count leaves input untouched");

    std::cout << "PASS: reverse capture/playback, dry path, bounds, run control, "
                 "finite feedback, memory, and allocation-free processing\n";
    return 0;
}
