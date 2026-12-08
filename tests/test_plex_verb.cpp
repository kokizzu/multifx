#include "tabletfx/effects/plex_verb.hpp"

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

std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

double energy(std::span<const float> audio, std::size_t channels,
              std::size_t first_frame, std::size_t last_frame) {
    double total = 0.0;
    for (std::size_t frame = first_frame; frame < last_frame; ++frame) {
        for (std::size_t channel = 0U; channel < channels; ++channel) {
            const double sample =
                static_cast<double>(audio[frame * channels + channel]);
            total += sample * sample;
        }
    }
    return total;
}

std::size_t first_nonzero(std::span<const float> audio) {
    for (std::size_t index = 0U; index < audio.size(); ++index) {
        if (std::abs(audio[index]) > 1.0e-7F) return index;
    }
    return audio.size();
}

void test_defaults_bounds_and_memory() {
    tabletfx::PlexVerb effect(48000.0F, 2U);
    const auto parameters = effect.parameters();
    require(effect.id() == "plex-verb", "Plex Verb id changed");
    require(parameters.reverb_size == 0.5F &&
                parameters.decay_seconds == 3.0F && parameters.mix == 0.25F &&
                !parameters.spillover,
            "project-authored Plex Verb defaults changed");
    require(effect.memory_bytes() >= sizeof(effect) &&
                effect.memory_bytes() < 110000U,
            "48 kHz stereo Plex Verb memory exceeded its bounded budget");

    tabletfx::PlexVerbParameters extremes;
    extremes.reverb_size = 100.0F;
    extremes.decay_seconds = 120.0F;
    extremes.mix = 4.0F;
    effect.configure(extremes);
    const auto bounded = effect.parameters();
    require(bounded.reverb_size == 1.0F &&
                bounded.decay_seconds == 12.0F && bounded.mix == 1.0F,
            "project controls were not clamped to their authored ranges");

    tabletfx::PlexVerb safe(48000.0F, 2U);
    tabletfx::PlexVerbParameters invalid;
    invalid.reverb_size = std::numeric_limits<float>::quiet_NaN();
    invalid.decay_seconds = std::numeric_limits<float>::infinity();
    invalid.mix = -std::numeric_limits<float>::infinity();
    safe.configure(invalid);
    const auto recovered = safe.parameters();
    require(recovered.reverb_size == 0.5F &&
                recovered.decay_seconds == 3.0F && recovered.mix == 0.25F,
            "non-finite controls must fall back to the current safe values");

    tabletfx::PlexVerb maximum_rate(384000.0F, 2U);
    require(maximum_rate.memory_bytes() < 800000U,
            "maximum-rate stereo delay storage exceeded its fixed bound");

    bool rejected_rate = false;
    try {
        tabletfx::PlexVerb invalid_rate(7000.0F, 1U);
    } catch (const std::invalid_argument&) {
        rejected_rate = true;
    }
    require(rejected_rate, "unsupported sample rate was accepted");

    bool rejected_channels = false;
    try {
        tabletfx::PlexVerb invalid_channels(48000.0F, 3U);
    } catch (const std::invalid_argument&) {
        rejected_channels = true;
    }
    require(rejected_channels, "unsupported channel count was accepted");
}

void test_wet_mix_and_immediate_dry_path() {
    constexpr std::size_t frames = 48000U;
    std::vector<float> source(frames, 0.0F);
    source[0U] = 0.75F;
    source[73U] = -0.25F;
    for (std::size_t frame = 200U; frame < 500U; ++frame) {
        source[frame] = 0.15F * std::sin(0.031F * static_cast<float>(frame));
    }

    tabletfx::PlexVerbParameters dry_parameters;
    dry_parameters.mix = 0.0F;
    tabletfx::PlexVerb dry(48000.0F, 1U, dry_parameters);
    auto dry_audio = source;
    dry.process(dry_audio, 1U);
    require(dry_audio == source,
            "Mix 0 must preserve the finite dry signal sample-for-sample");

    const std::array<float, 8U> extreme_finite{
        std::numeric_limits<float>::max(),
        std::numeric_limits<float>::lowest(),
        128.0F, -128.0F, 64.0F, -64.0F, 8.01F, -8.01F};
    auto extreme_dry_audio = extreme_finite;
    dry.process(extreme_dry_audio, 1U);
    require(extreme_dry_audio == extreme_finite,
            "settled Mix 0 must preserve every finite float exactly");

    tabletfx::PlexVerbParameters wet_parameters;
    wet_parameters.mix = 1.0F;
    wet_parameters.decay_seconds = 0.8F;
    tabletfx::PlexVerb wet(48000.0F, 1U, wet_parameters);
    auto wet_audio = source;
    wet.process(wet_audio, 1U);
    require(std::abs(wet_audio[0U]) < 1.0e-7F,
            "fully wet mode must not leak the immediate dry sample");
    require(first_nonzero(wet_audio) > 1U &&
                energy(wet_audio, 1U, 0U, frames) > 1.0e-4,
            "fully wet mode should produce a delayed reverberant signal");

    tabletfx::PlexVerbParameters half_parameters;
    half_parameters.mix = 0.5F;
    half_parameters.decay_seconds = 0.8F;
    tabletfx::PlexVerb half(48000.0F, 1U, half_parameters);
    auto half_audio = source;
    half.process(half_audio, 1U);
    for (std::size_t index = 0U; index < half_audio.size(); ++index) {
        const float expected = 0.5F * source[index] + 0.5F * wet_audio[index];
        require(std::abs(half_audio[index] - expected) < 2.0e-6F,
                "Mix must use the project linear dry/wet crossfade");
    }
}

void test_wet_mix_has_zero_algorithmic_dry_latency() {
    constexpr float mix = 0.375F;
    tabletfx::PlexVerbParameters parameters;
    parameters.mix = mix;
    tabletfx::PlexVerb effect(48000.0F, 1U, parameters);

    std::array<float, 64U> impulse{};
    impulse[0U] = 0.75F;
    effect.process(impulse, 1U);

    require(first_nonzero(impulse) == 0U,
            "the dry component must appear in the current sample");
    require(std::abs(impulse[0U] - 0.75F * (1.0F - mix)) < 1.0e-7F,
            "the first sample must contain the immediate dry component only");
}

void test_wet_onset_tracks_project_size_mapping() {
    constexpr float sample_rate = 48000.0F;
    for (const float size : {0.0F, 0.5F, 1.0F}) {
        tabletfx::PlexVerbParameters parameters;
        parameters.reverb_size = size;
        parameters.mix = 1.0F;
        tabletfx::PlexVerb effect(sample_rate, 1U, parameters);
        std::array<float, 4096U> impulse{};
        impulse[0U] = 1.0F;
        effect.process(impulse, 1U);

        const std::size_t expected = static_cast<std::size_t>(std::floor(
            sample_rate * 0.0193F * (0.65F + size)));
        const std::size_t actual = first_nonzero(impulse);
        const std::size_t difference = actual > expected
                                           ? actual - expected
                                           : expected - actual;
        require(difference <= 1U,
                "wet onset should follow the project-authored size delay");
    }
}

void test_finite_signal_and_partition_continuity() {
    tabletfx::PlexVerbParameters parameters;
    parameters.reverb_size = 0.83F;
    parameters.decay_seconds = 1.7F;
    parameters.mix = 0.62F;
    tabletfx::PlexVerb contiguous(44100.0F, 2U, parameters);
    tabletfx::PlexVerb partitioned(44100.0F, 2U, parameters);

    constexpr std::size_t frames = 1501U;
    std::vector<float> source(frames * 2U);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float guitar =
            0.55F * std::sin(0.017F * static_cast<float>(frame)) +
            0.08F * std::sin(0.117F * static_cast<float>(frame));
        source[frame * 2U] = guitar;
        source[frame * 2U + 1U] = guitar * -0.61F;
    }

    auto whole = source;
    auto split = source;
    constexpr std::size_t change_frame = 337U;
    contiguous.process(
        std::span<float>(whole.data(), change_frame * 2U), 2U);
    partitioned.process(
        std::span<float>(split.data(), change_frame * 2U), 2U);

    tabletfx::PlexVerbParameters changed = parameters;
    changed.reverb_size = 0.16F;
    changed.decay_seconds = 6.0F;
    changed.mix = 0.4F;
    contiguous.configure(changed);
    partitioned.configure(changed);

    contiguous.process(
        std::span<float>(whole.data() + change_frame * 2U,
                         (frames - change_frame) * 2U),
        2U);

    constexpr std::array<std::size_t, 7U> block_sizes{1U, 11U, 3U, 71U,
                                                       8U, 127U, 29U};
    std::size_t frame_offset = change_frame;
    std::size_t block_index = 0U;
    while (frame_offset < frames) {
        const std::size_t count =
            std::min(block_sizes[block_index % block_sizes.size()],
                     frames - frame_offset);
        partitioned.process(
            std::span<float>(split.data() + frame_offset * 2U, count * 2U),
            2U);
        frame_offset += count;
        ++block_index;
    }

    for (std::size_t index = 0U; index < whole.size(); ++index) {
        require(std::abs(whole[index] - split[index]) < 1.0e-6F,
                "callback partitioning changed the output samples");
    }

    std::array<float, 12U> extreme{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(),
        std::numeric_limits<float>::max(),
        -std::numeric_limits<float>::max(),
        8.0F, 1.0F, -1.0F, 0.5F, -0.5F, 0.0F, 0.0F};
    contiguous.process(extreme, 2U);
    require(std::all_of(extreme.begin(), extreme.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "non-finite or extreme input must not produce non-finite output");
}

void test_reset_reproduces_initial_state() {
    tabletfx::PlexVerbParameters parameters;
    parameters.mix = 0.8F;
    tabletfx::PlexVerb effect(48000.0F, 1U, parameters);
    std::array<float, 4096U> noise{};
    for (std::size_t index = 0U; index < noise.size(); ++index) {
        noise[index] = 0.2F * std::sin(0.023F * static_cast<float>(index));
    }
    auto first = noise;
    effect.process(first, 1U);
    effect.reset();
    auto second = noise;
    effect.process(second, 1U);
    for (std::size_t index = 0U; index < first.size(); ++index) {
        require(std::abs(first[index] - second[index]) < 1.0e-7F,
                "reset must clear delay and damping history deterministically");
    }
}

void test_process_does_not_allocate() {
    tabletfx::PlexVerbParameters parameters;
    parameters.reverb_size = 0.92F;
    parameters.decay_seconds = 8.0F;
    parameters.mix = 0.7F;
    tabletfx::PlexVerb effect(48000.0F, 2U, parameters);
    std::array<float, 512U> audio{};
    for (std::size_t index = 0U; index < audio.size(); ++index) {
        audio[index] = 0.12F * std::sin(0.011F * static_cast<float>(index));
    }

    const std::size_t before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t iteration = 0U; iteration < 128U; ++iteration) {
        effect.process(audio, 2U);
    }
    const std::size_t after =
        allocation_count.load(std::memory_order_relaxed);
    require(after == before, "Plex Verb processing allocated memory");
}

void test_bypass_tail_switch_is_opt_in() {
    constexpr std::size_t frames = 48000U;
    std::vector<float> input(frames, 0.0F);
    input[0U] = 0.75F;

    tabletfx::PlexVerbParameters dry_parameters;
    dry_parameters.mix = 1.0F;
    tabletfx::PlexVerb dry_effect(48000.0F, 1U, dry_parameters);
    auto dry_input = input;
    dry_effect.process(dry_input, 1U);
    std::vector<float> dry_tail(frames, 0.0F);
    dry_effect.process_bypassed(dry_tail, 1U);
    require(std::all_of(dry_tail.begin(), dry_tail.end(), [](float sample) {
                return sample == 0.0F;
            }), "default-off bypass must clear the Plex Verb tail");

    tabletfx::PlexVerbParameters tails_parameters = dry_parameters;
    tails_parameters.spillover = true;
    tabletfx::PlexVerb tails_effect(48000.0F, 1U, tails_parameters);
    auto tails_input = input;
    tails_effect.process(tails_input, 1U);
    std::vector<float> wet_tail(frames, 0.0F);
    tails_effect.process_bypassed(wet_tail, 1U);
    require(energy(wet_tail, 1U, 0U, frames) > 1.0e-8,
            "enabled bypass tails must emit stored Plex Verb audio");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_bounds_and_memory();
        test_wet_mix_and_immediate_dry_path();
        test_wet_mix_has_zero_algorithmic_dry_latency();
    test_wet_onset_tracks_project_size_mapping();
        test_finite_signal_and_partition_continuity();
        test_reset_reproduces_initial_state();
        test_bypass_tail_switch_is_opt_in();
        test_process_does_not_allocate();
    } catch (const std::exception& error) {
        std::cerr << "Plex Verb test failed: " << error.what() << '\n';
        return 1;
    }
    std::cout << "Plex Verb tests passed\n";
    return 0;
}
