#include "tabletfx/effects/chamber_reverb.hpp"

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
#include <string>
#include <vector>

namespace {

std::atomic<bool> watch_allocations{false};
std::atomic<std::size_t> process_allocations{0U};

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

std::size_t first_nonzero(const std::vector<float>& audio) {
    for (std::size_t i = 0U; i < audio.size(); ++i) {
        if (std::abs(audio[i]) > 1.0e-7F) return i;
    }
    return audio.size();
}

double energy(std::span<const float> audio, std::size_t channels,
              std::size_t first_frame, std::size_t last_frame,
              std::size_t channel = 0U) {
    double total = 0.0;
    for (std::size_t frame = first_frame; frame < last_frame; ++frame) {
        const double sample = audio[frame * channels + channel];
        total += sample * sample;
    }
    return total;
}

void test_defaults_bounds_and_memory() {
    tabletfx::ChamberReverb reverb(48000.0F, 2U);
    const auto defaults = reverb.parameters();
    require(defaults.mix == 0.22F && defaults.decay_seconds == 1.35F &&
                defaults.pre_delay_ms == 8.0F && defaults.size == 0.75F &&
                defaults.diffusion == 0.72F && defaults.early_level == 0.40F &&
                defaults.damping_hz == 8000.0F && defaults.low_cut_hz == 80.0F &&
                defaults.level_db == 0.0F && !defaults.spillover,
            "Chamber Reverb defaults changed unexpectedly");
    require(reverb.id() == "chamber-reverb",
            "Chamber Reverb identifier changed unexpectedly");
    require(reverb.memory_bytes() > sizeof(reverb) &&
                reverb.memory_bytes() < 125000U,
            "48 kHz stereo Chamber Reverb state must stay below 125 kB");

    tabletfx::ChamberReverbParameters extreme;
    extreme.mix = 2.0F;
    extreme.decay_seconds = 100.0F;
    extreme.pre_delay_ms = 1000.0F;
    extreme.size = 9.0F;
    extreme.diffusion = -1.0F;
    extreme.early_level = 5.0F;
    extreme.damping_hz = 100000.0F;
    extreme.low_cut_hz = 100000.0F;
    extreme.level_db = 80.0F;
    reverb.configure(extreme);
    const auto bounded = reverb.parameters();
    require(bounded.mix == 1.0F && bounded.decay_seconds == 6.0F &&
                bounded.pre_delay_ms == 80.0F && bounded.size == 1.5F &&
                bounded.diffusion == 0.0F && bounded.early_level == 1.0F &&
                bounded.damping_hz == 16000.0F && bounded.low_cut_hz == 800.0F &&
                bounded.level_db == 12.0F,
            "Chamber Reverb controls did not clamp to project limits");

    tabletfx::ChamberReverbParameters invalid;
    invalid.mix = std::numeric_limits<float>::quiet_NaN();
    invalid.decay_seconds = std::numeric_limits<float>::infinity();
    invalid.pre_delay_ms = std::numeric_limits<float>::quiet_NaN();
    invalid.size = std::numeric_limits<float>::infinity();
    invalid.diffusion = std::numeric_limits<float>::quiet_NaN();
    invalid.early_level = std::numeric_limits<float>::infinity();
    invalid.damping_hz = std::numeric_limits<float>::quiet_NaN();
    invalid.low_cut_hz = std::numeric_limits<float>::infinity();
    invalid.level_db = std::numeric_limits<float>::quiet_NaN();
    reverb.configure(invalid);
    const auto safe = reverb.parameters();
    require(safe.mix == 0.22F && safe.decay_seconds == 1.35F &&
                safe.pre_delay_ms == 8.0F && safe.size == 0.75F &&
                safe.diffusion == 0.72F && safe.early_level == 0.40F &&
                safe.damping_hz == 8000.0F && safe.low_cut_hz == 80.0F &&
                safe.level_db == 0.0F,
            "non-finite Chamber Reverb controls must fall back to defaults");
}

void test_dry_transparency_and_pre_delay_onset() {
    tabletfx::ChamberReverbParameters dry_parameters;
    dry_parameters.mix = 0.0F;
    tabletfx::ChamberReverb dry(48000.0F, 1U, dry_parameters);
    std::vector<float> input(4096U);
    for (std::size_t i = 0U; i < input.size(); ++i) {
        input[i] = std::sin(static_cast<float>(i) * 0.073F) * 0.4F;
    }
    const auto expected = input;
    dry.process(input, 1U);
    require(input == expected, "zero-mix Chamber Reverb must be sample transparent");

    tabletfx::ChamberReverbParameters wet_parameters;
    wet_parameters.mix = 1.0F;
    wet_parameters.pre_delay_ms = 10.0F;
    wet_parameters.size = 1.0F;
    wet_parameters.early_level = 1.0F;
    tabletfx::ChamberReverb wet(48000.0F, 1U, wet_parameters);
    std::vector<float> impulse(24000U, 0.0F);
    impulse[0] = 0.8F;
    wet.process(impulse, 1U);
    const std::size_t onset = first_nonzero(impulse);
    require(onset >= 690U && onset <= 735U,
            "wet chamber onset should follow 10 ms predelay plus first early tap");
    require(energy(impulse, 1U, 0U, impulse.size()) > 1.0e-5,
            "Chamber Reverb failed to produce a measurable wet response");
}

void test_size_diffusion_and_stereo_shape() {
    tabletfx::ChamberReverbParameters compact_parameters;
    compact_parameters.mix = 1.0F;
    compact_parameters.pre_delay_ms = 0.0F;
    compact_parameters.size = 0.55F;
    compact_parameters.diffusion = 0.1F;
    tabletfx::ChamberReverb compact(48000.0F, 2U, compact_parameters);

    tabletfx::ChamberReverbParameters open_parameters = compact_parameters;
    open_parameters.size = 1.45F;
    open_parameters.diffusion = 0.95F;
    tabletfx::ChamberReverb open(48000.0F, 2U, open_parameters);

    std::vector<float> compact_audio(96000U, 0.0F);
    std::vector<float> open_audio(96000U, 0.0F);
    for (std::size_t i = 0U; i < compact_audio.size(); i += 2U) {
        compact_audio[i] = open_audio[i] = 0.5F;
        compact_audio[i + 1U] = open_audio[i + 1U] = 0.43F;
    }
    compact_audio[2U] += 0.7F;
    compact_audio[3U] += 0.7F;
    open_audio[2U] += 0.7F;
    open_audio[3U] += 0.7F;
    compact.process(compact_audio, 2U);
    open.process(open_audio, 2U);

    double profile_difference = 0.0;
    double stereo_difference = 0.0;
    for (std::size_t frame = 0U; frame < compact_audio.size() / 2U; ++frame) {
        profile_difference += std::abs(
            static_cast<double>(compact_audio[frame * 2U]) -
            static_cast<double>(open_audio[frame * 2U]));
        stereo_difference += std::abs(
            static_cast<double>(compact_audio[frame * 2U]) -
            static_cast<double>(compact_audio[frame * 2U + 1U]));
    }
    require(profile_difference > 1.0,
            "size and diffusion should change the chamber response");
    require(stereo_difference > 1.0,
            "stereo chamber channels should have independent delay geometry");
}

void test_decay_partition_reset_and_bypass() {
    tabletfx::ChamberReverbParameters parameters;
    parameters.mix = 1.0F;
    parameters.pre_delay_ms = 0.0F;
    parameters.decay_seconds = 1.0F;
    parameters.spillover = true;
    tabletfx::ChamberReverb whole(48000.0F, 1U, parameters);
    tabletfx::ChamberReverb partitioned(48000.0F, 1U, parameters);
    std::vector<float> whole_audio(192000U, 0.0F);
    whole_audio[0] = 0.8F;
    auto partitioned_audio = whole_audio;
    whole.process(whole_audio, 1U);
    for (std::size_t offset = 0U; offset < partitioned_audio.size();) {
        const std::size_t count =
            std::min<std::size_t>(384U, partitioned_audio.size() - offset);
        partitioned.process(
            std::span<float>(partitioned_audio.data() + offset, count), 1U);
        offset += count;
    }
    require(whole_audio == partitioned_audio,
            "Chamber Reverb output changed across block partitions");
    require(std::all_of(whole_audio.begin(), whole_audio.end(),
                        [](float value) { return std::isfinite(value); }),
            "Chamber Reverb generated a non-finite sample");
    require(energy(whole_audio, 1U, 0U, 12000U) >
                energy(whole_audio, 1U, 120000U, 190000U),
            "Chamber Reverb tail should decay over time");

    std::array<float, 256U> bypass_audio{};
    bypass_audio.fill(0.125F);
    const auto bypass_expected = bypass_audio;
    partitioned.process_bypassed(bypass_audio, 1U);
    require(bypass_audio == bypass_expected,
            "spillover bypass must pass the dry signal unchanged");

    parameters.spillover = false;
    tabletfx::ChamberReverb no_tails(48000.0F, 1U, parameters);
    std::vector<float> excitation(48000U, 0.0F);
    excitation[0] = 0.8F;
    no_tails.process(excitation, 1U);
    std::array<float, 128U> dry_bypass{};
    dry_bypass.fill(0.12F);
    const auto expected_dry_bypass = dry_bypass;
    no_tails.process_bypassed(dry_bypass, 1U);
    require(dry_bypass == expected_dry_bypass,
            "non-spillover bypass must pass the dry signal unchanged");
    std::array<float, 4096U> cleared_tail{};
    no_tails.process(cleared_tail, 1U);
    require(std::all_of(cleared_tail.begin(), cleared_tail.end(),
                        [](float sample) { return sample == 0.0F; }),
            "non-spillover bypass must clear the reverb tail");

    partitioned.reset();
    tabletfx::ChamberReverb fresh(48000.0F, 1U, parameters);
    std::array<float, 512U> reset_input{};
    reset_input[0] = 0.35F;
    auto fresh_input = reset_input;
    partitioned.process(reset_input, 1U);
    fresh.process(fresh_input, 1U);
    require(reset_input == fresh_input,
            "reset should restore exact Chamber Reverb state");
}

void test_process_does_not_allocate() {
    tabletfx::ChamberReverb effect(48000.0F, 2U);
    std::array<float, 256U> block{};
    for (std::size_t callback = 0U; callback < 32U; ++callback) {
        block[callback % block.size()] = 0.2F;
        process_allocations.store(0U, std::memory_order_relaxed);
        watch_allocations.store(true, std::memory_order_relaxed);
        effect.process(block, 2U);
        watch_allocations.store(false, std::memory_order_relaxed);
        require(process_allocations.exchange(0U, std::memory_order_relaxed) == 0U,
                "Chamber Reverb process() allocated memory");
    }
}

} // namespace

void* operator new(std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (watch_allocations.load(std::memory_order_relaxed)) {
            process_allocations.fetch_add(1U, std::memory_order_relaxed);
        }
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (watch_allocations.load(std::memory_order_relaxed)) {
            process_allocations.fetch_add(1U, std::memory_order_relaxed);
        }
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_bounds_and_memory();
        test_dry_transparency_and_pre_delay_onset();
        test_size_diffusion_and_stereo_shape();
        test_decay_partition_reset_and_bypass();
        test_process_does_not_allocate();
        std::cout << "All Chamber Reverb tests passed.\n";
        return EXIT_SUCCESS;
    } catch (const std::exception& error) {
        watch_allocations.store(false, std::memory_order_relaxed);
        std::cerr << "Chamber Reverb test failure: " << error.what() << '\n';
        return EXIT_FAILURE;
    }
}
