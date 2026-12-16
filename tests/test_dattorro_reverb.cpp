#include "tabletfx/effects/dattorro_reverb.hpp"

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
#include <utility>
#include <vector>

namespace {

std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

double energy(std::span<const float> audio, std::size_t channels,
              std::size_t first_frame, std::size_t last_frame) {
    double total = 0.0;
    for (std::size_t frame = first_frame; frame < last_frame; ++frame) {
        for (std::size_t channel = 0U; channel < channels; ++channel) {
            const double sample = audio[frame * channels + channel];
            total += sample * sample;
        }
    }
    return total;
}

double maximum_step(std::span<const float> audio, std::size_t channels) {
    double maximum = 0.0;
    for (std::size_t index = channels; index < audio.size(); ++index) {
        maximum = std::max(maximum,
                           std::abs(static_cast<double>(audio[index] - audio[index - channels])));
    }
    return maximum;
}

std::vector<float> render_impulse(tabletfx::DattorroReverbParameters parameters,
                                  float predelay_ms, std::size_t frames = 48000U) {
    parameters.mix_percent = 100.0F;
    parameters.predelay_ms = predelay_ms;
    tabletfx::DattorroReverb reverb(48000.0F, 1U, parameters);
    std::vector<float> audio(frames, 0.0F);
    audio[0] = 0.8F;
    reverb.process(audio, 1U);
    return audio;
}

void test_defaults_bounds_and_memory() {
    tabletfx::DattorroReverb reverb(48000.0F, 2U);
    const auto defaults = reverb.parameters();
    require(reverb.id() == "dattorro-reverb",
            "Dattorro reverb id changed unexpectedly");
    require(defaults.mode == tabletfx::DattorroReverbMode::Room &&
                defaults.time_seconds == 1.5F && defaults.predelay_ms == 12.0F &&
                defaults.color_percent == 40.0F && defaults.mix_percent == 15.0F,
            "Dattorro reverb defaults changed unexpectedly");
    require(reverb.memory_bytes() > sizeof(reverb) &&
                reverb.memory_bytes() < 500000U,
            "48 kHz stereo Dattorro reverb should have fixed, bounded memory");

    tabletfx::DattorroReverbParameters extreme;
    extreme.mode = static_cast<tabletfx::DattorroReverbMode>(255U);
    extreme.time_seconds = 100.0F;
    extreme.predelay_ms = -100.0F;
    extreme.color_percent = 200.0F;
    extreme.mix_percent = -2.0F;
    reverb.configure(extreme);
    const auto bounded = reverb.parameters();
    require(bounded.mode == tabletfx::DattorroReverbMode::Room &&
                bounded.time_seconds == 10.0F && bounded.predelay_ms == 0.0F &&
                bounded.color_percent == 100.0F && bounded.mix_percent == 0.0F,
            "Dattorro reverb controls were not clamped to their documented ranges");

    tabletfx::DattorroReverbParameters invalid;
    invalid.mode = tabletfx::DattorroReverbMode::Plate;
    invalid.time_seconds = std::numeric_limits<float>::quiet_NaN();
    invalid.predelay_ms = std::numeric_limits<float>::infinity();
    invalid.color_percent = -std::numeric_limits<float>::infinity();
    invalid.mix_percent = std::numeric_limits<float>::quiet_NaN();
    reverb.configure(invalid);
    const auto safe = reverb.parameters();
    require(safe.mode == tabletfx::DattorroReverbMode::Plate &&
                safe.time_seconds == 1.5F && safe.predelay_ms == 12.0F &&
                safe.color_percent == 40.0F && safe.mix_percent == 15.0F,
            "non-finite controls must use their safe defaults");
}

void test_dry_latency_predelay_and_wet_tail() {
    tabletfx::DattorroReverbParameters parameters;
    parameters.mix_percent = 0.0F;
    parameters.predelay_ms = 100.0F;
    tabletfx::DattorroReverb dry(48000.0F, 1U, parameters);
    std::array<float, 64U> dry_audio{};
    for (std::size_t index = 0U; index < dry_audio.size(); ++index) {
        dry_audio[index] = static_cast<float>(static_cast<int>(index % 23U) - 11) / 13.0F;
    }
    const auto original = dry_audio;
    dry.process(dry_audio, 1U);
    require(dry_audio == original,
            "Mix=0 must preserve dry samples exactly with no latency");

    parameters.time_seconds = 2.0F;
    const auto immediate = render_impulse(parameters, 0.0F);
    const auto delayed = render_impulse(parameters, 12.0F);
    const auto onset = [](const std::vector<float>& audio) {
        for (std::size_t index = 0U; index < audio.size(); ++index) {
            if (std::abs(audio[index]) > 1.0e-8F) return index;
        }
        return audio.size();
    };
    const std::size_t onset_immediate = onset(immediate);
    const std::size_t onset_delayed = onset(delayed);
    require(onset_immediate >= 420U && onset_immediate <= 440U,
            "wet response omitted the published early tank taps at about 429 frames");
    require(onset_delayed < delayed.size() &&
                onset_delayed == onset_immediate + 576U,
            "wet-only 12 ms predelay should shift the onset by exactly 576 frames");
    require(energy(immediate, 1U, 12000U, 48000U) > 1.0e-6,
            "impulse did not produce a measurable late reverb tail");
}

void test_modes_are_distinct_and_large_has_a_longer_tail() {
    tabletfx::DattorroReverbParameters room;
    room.time_seconds = 2.0F;
    room.mix_percent = 100.0F;
    const auto room_audio = render_impulse(room, 12.0F, 96000U);
    auto plate = room;
    plate.mode = tabletfx::DattorroReverbMode::Plate;
    const auto plate_audio = render_impulse(plate, 12.0F, 96000U);
    auto large = room;
    large.mode = tabletfx::DattorroReverbMode::Large;
    const auto large_audio = render_impulse(large, 12.0F, 96000U);
    double room_plate_difference = 0.0;
    double plate_large_difference = 0.0;
    for (std::size_t index = 0U; index < room_audio.size(); ++index) {
        room_plate_difference += std::abs(room_audio[index] - plate_audio[index]);
        plate_large_difference += std::abs(plate_audio[index] - large_audio[index]);
    }
    require(room_plate_difference > 1.0 && plate_large_difference > 1.0,
            "Room, Plate and Large must apply distinct diffusion/tone settings");
    require(energy(large_audio, 1U, 48000U, 96000U) >
                energy(plate_audio, 1U, 48000U, 96000U) * 1.01,
            "Large mode should retain more late-tail energy through its 1.2x decay scaling");
}

void test_mode_change_preserves_active_tail_and_smooths_transition() {
    tabletfx::DattorroReverbParameters parameters;
    parameters.mode = tabletfx::DattorroReverbMode::Plate;
    parameters.time_seconds = 5.0F;
    parameters.predelay_ms = 0.0F;
    parameters.mix_percent = 100.0F;
    tabletfx::DattorroReverb reverb(48000.0F, 2U, parameters);
    std::vector<float> warm(24000U * 2U, 0.0F);
    warm[0] = 0.8F;
    warm[1] = 0.4F;
    reverb.process(warm, 2U);

    std::array<float, 256U * 2U> before{};
    reverb.process(before, 2U);
    const double before_energy = energy(before, 2U, 0U, 256U);
    require(before_energy > 1.0e-7,
            "test setup did not reach an active tail before switching modes");

    parameters.mode = tabletfx::DattorroReverbMode::Large;
    parameters.time_seconds = 8.0F;
    parameters.color_percent = 75.0F;
    reverb.configure(parameters);
    std::array<float, 256U * 2U> after{};
    reverb.process(after, 2U);
    const double after_energy = energy(after, 2U, 0U, 256U);
    require(after_energy > 1.0e-8,
            "mode change discarded delay-line state or created a tail gap");
    require(maximum_step(after, 2U) < 1.0,
            "smoothed mode/parameter transition exceeded the adjacent-sample bound");
    require(std::all_of(after.begin(), after.end(),
                        [](float value) { return std::isfinite(value); }),
            "mode change produced a non-finite sample");
}

void test_bypass_tail_stereo_rates_reset_and_channel_guard() {
    tabletfx::DattorroReverbParameters parameters;
    parameters.time_seconds = 3.0F;
    parameters.predelay_ms = 0.0F;
    parameters.mix_percent = 70.0F;
    tabletfx::DattorroReverb stereo(48000.0F, 2U, parameters);
    std::vector<float> drive(24000U * 2U, 0.0F);
    drive[0] = 0.8F;
    drive[1] = 0.8F;
    stereo.process(drive, 2U);
    std::array<float, 64U> wrong_layout{};
    const auto wrong_copy = wrong_layout;
    stereo.process(wrong_layout, 1U);
    require(wrong_layout == wrong_copy,
            "channel mismatch must leave the caller buffer unchanged");

    std::array<float, 512U> dry_bypass{};
    for (std::size_t frame = 0U; frame < dry_bypass.size() / 2U; ++frame) {
        dry_bypass[frame * 2U] = 0.125F;
        dry_bypass[frame * 2U + 1U] = -0.25F;
    }
    const auto dry = dry_bypass;
    tabletfx::DattorroReverb clean_bypass(48000.0F, 2U, parameters);
    clean_bypass.process_bypassed(dry_bypass, 2U);
    require(dry_bypass == dry,
            "bypass must keep the dry path immediate and unattenuated");

    std::array<float, 512U> bypass_tail{};
    stereo.process_bypassed(bypass_tail, 2U);
    require(energy(bypass_tail, 2U, 1U, 256U) > 1.0e-9,
            "bypass must emit the stored reverb tail");

    for (const float rate : {8000.0F, 44100.0F, 48000.0F, 96000.0F,
                             192000.0F, 384000.0F}) {
        tabletfx::DattorroReverb candidate(rate, 1U);
        std::array<float, 1024U> audio{};
        audio[0] = 4.0F;
        candidate.process(audio, 1U);
        require(candidate.memory_bytes() < 2U * 1024U * 1024U,
                "reverb storage exceeded the fixed memory budget");
        require(std::all_of(audio.begin(), audio.end(),
                            [](float value) { return std::isfinite(value); }),
                "sample-rate-specific processing produced non-finite output");
    }

    tabletfx::DattorroReverb resettable(48000.0F, 1U, parameters);
    std::array<float, 32U> impulse{};
    impulse[0] = 1.0F;
    resettable.process(impulse, 1U);
    resettable.reset();
    std::array<float, 512U> silence{};
    resettable.process(silence, 1U);
    require(std::all_of(silence.begin(), silence.end(),
                        [](float value) { return value == 0.0F; }),
            "reset must clear the stored tail");
}

void test_partition_invariance_invalid_samples_and_no_allocations() {
    tabletfx::DattorroReverbParameters parameters;
    parameters.mode = tabletfx::DattorroReverbMode::Large;
    parameters.time_seconds = 4.0F;
    parameters.mix_percent = 60.0F;
    tabletfx::DattorroReverb whole(48000.0F, 2U, parameters);
    tabletfx::DattorroReverb partitioned(48000.0F, 2U, parameters);
    std::vector<float> reference(24000U * 2U);
    for (std::size_t frame = 0U; frame < reference.size() / 2U; ++frame) {
        const float sample = static_cast<float>(static_cast<int>(frame % 53U) - 26) / 95.0F;
        reference[frame * 2U] = sample;
        reference[frame * 2U + 1U] = sample * 0.73F;
    }
    auto split = reference;
    whole.process(reference, 2U);
    constexpr std::array<std::size_t, 7U> block_frames{1U, 31U, 127U, 64U,
                                                        256U, 17U, 128U};
    std::size_t cursor = 0U;
    std::size_t block_index = 0U;
    while (cursor < split.size()) {
        const std::size_t sample_count = std::min(
            split.size() - cursor, block_frames[block_index++ % block_frames.size()] * 2U);
        partitioned.process(std::span<float>(split).subspan(cursor, sample_count), 2U);
        cursor += sample_count;
    }
    require(reference == split,
            "block partitioning must not change per-sample reverb output");

    std::array<float, 128U> invalid{};
    invalid[0] = std::numeric_limits<float>::quiet_NaN();
    invalid[1] = std::numeric_limits<float>::infinity();
    tabletfx::DattorroReverb safe(48000.0F, 1U, parameters);
    safe.process(invalid, 1U);
    require(std::all_of(invalid.begin(), invalid.end(),
                        [](float value) { return std::isfinite(value); }),
            "non-finite input must recover to finite output");

    std::array<float, 1024U> callback{};
    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    safe.process(callback, 1U);
    safe.process_bypassed(callback, 1U);
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(after == before,
            "Dattorro reverb processing allocated memory in an audio callback");

    for (const auto [rate, channels] : std::array{
             std::pair{std::numeric_limits<float>::quiet_NaN(), std::uint16_t{1U}},
             std::pair{7999.0F, std::uint16_t{1U}},
             std::pair{384001.0F, std::uint16_t{1U}},
             std::pair{48000.0F, std::uint16_t{0U}},
             std::pair{48000.0F, std::uint16_t{3U}}}) {
        bool rejected = false;
        try {
            tabletfx::DattorroReverb invalid_effect(rate, channels);
        } catch (const std::invalid_argument&) {
            rejected = true;
        }
        require(rejected,
                "reverb accepted an unsupported sample rate or channel count");
    }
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
        test_dry_latency_predelay_and_wet_tail();
        test_modes_are_distinct_and_large_has_a_longer_tail();
        test_mode_change_preserves_active_tail_and_smooths_transition();
        test_bypass_tail_stereo_rates_reset_and_channel_guard();
        test_partition_invariance_invalid_samples_and_no_allocations();
        std::cout << "All Dattorro reverb tests passed.\n";
        return EXIT_SUCCESS;
    } catch (const std::exception& error) {
        std::cerr << "Dattorro reverb test failure: " << error.what() << '\n';
        return EXIT_FAILURE;
    }
}
