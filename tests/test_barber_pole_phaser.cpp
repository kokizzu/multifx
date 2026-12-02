#include "tabletfx/effects/barber_pole_phaser.hpp"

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

std::atomic<std::size_t> allocation_count{0};

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

std::vector<float> make_signal(std::size_t frames, std::uint16_t channels) {
    std::vector<float> samples(frames * channels);
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const float sample = 0.35F * std::sin(
            2.0F * 3.14159265358979323846F * 233.0F *
            static_cast<float>(frame) / 48000.0F) +
            0.2F * std::sin(2.0F * 3.14159265358979323846F * 1471.0F *
                            static_cast<float>(frame) / 48000.0F);
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            samples[frame * channels + channel] = sample;
        }
    }
    return samples;
}

void test_defaults_bounds_and_memory() {
    tabletfx::BarberPolePhaser phaser;
    const auto defaults = phaser.parameters();
    require(phaser.id() == "barber_pole_phaser",
            "Barber Pole Phaser stable ID changed");
    require(defaults.rate_hz == 0.25F && !defaults.tempo_sync &&
                defaults.tempo_bpm == 120.0F &&
                defaults.tap_division == tabletfx::DelayDivision::quarter &&
                defaults.depth == 0.65F && defaults.feedback == 0.2F &&
                defaults.manual == 0.5F && defaults.filter_q == 0.707F &&
                defaults.sweep_direction ==
                    tabletfx::BarberPoleSweepDirection::Up,
            "project-authored Barber Pole defaults changed");
    require(phaser.effective_rate_hz() == defaults.rate_hz,
            "Sync-off rate did not retain the free-running rate");
    require(phaser.memory_bytes() == sizeof(phaser),
            "fixed-state memory estimate is inaccurate");

    tabletfx::BarberPolePhaserParameters parameters;
    parameters.rate_hz = 100.0F;
    parameters.tempo_bpm = 500.0F;
    parameters.depth = -1.0F;
    parameters.feedback = 2.0F;
    parameters.manual = 3.0F;
    parameters.filter_q = 0.0F;
    parameters.sweep_direction =
        static_cast<tabletfx::BarberPoleSweepDirection>(99);
    phaser.set_parameters(parameters);
    const auto bounds = phaser.parameters();
    require(bounds.rate_hz == 8.0F && bounds.tempo_bpm == 300.0F &&
                bounds.depth == 0.0F && bounds.feedback == 0.7F &&
                bounds.manual == 1.0F && bounds.filter_q == 0.25F &&
                bounds.sweep_direction ==
                    tabletfx::BarberPoleSweepDirection::Up,
            "parameter bounds or invalid direction fallback changed");

    parameters = {};
    parameters.rate_hz = std::numeric_limits<float>::quiet_NaN();
    parameters.tempo_bpm = std::numeric_limits<float>::infinity();
    parameters.depth = std::numeric_limits<float>::quiet_NaN();
    parameters.feedback = std::numeric_limits<float>::infinity();
    parameters.manual = std::numeric_limits<float>::quiet_NaN();
    parameters.filter_q = std::numeric_limits<float>::quiet_NaN();
    phaser.set_parameters(parameters);
    const auto finite = phaser.parameters();
    require(finite.rate_hz == 0.25F && finite.tempo_bpm == 120.0F &&
                finite.depth == 0.65F && finite.feedback == 0.2F &&
                finite.manual == 0.5F && finite.filter_q == 0.707F,
            "non-finite controls did not use safe defaults");
}

void test_tempo_mapping_and_direction() {
    tabletfx::BarberPolePhaserParameters parameters;
    parameters.tempo_sync = true;
    parameters.tempo_bpm = 120.0F;
    parameters.tap_division = tabletfx::DelayDivision::quarter;
    tabletfx::BarberPolePhaser quarter(48000.0F, 1, parameters);
    require(std::abs(quarter.effective_rate_hz() - 2.0F) < 1.0e-6F,
            "quarter-note tempo mapping changed");

    parameters.tap_division = tabletfx::DelayDivision::dotted_eighth;
    tabletfx::BarberPolePhaser dotted(48000.0F, 1, parameters);
    require(std::abs(dotted.effective_rate_hz() - (2.0F / 0.75F)) < 1.0e-5F,
            "dotted-eighth tempo mapping changed");

    auto input = make_signal(12000U, 1U);
    auto up_output = input;
    auto down_output = input;
    parameters.tempo_sync = false;
    parameters.rate_hz = 0.8F;
    parameters.sweep_direction = tabletfx::BarberPoleSweepDirection::Up;
    tabletfx::BarberPolePhaser up(48000.0F, 1, parameters);
    parameters.sweep_direction = tabletfx::BarberPoleSweepDirection::Down;
    tabletfx::BarberPolePhaser down(48000.0F, 1, parameters);
    up.process(up_output, 1U);
    down.process(down_output, 1U);
    double squared_difference = 0.0;
    for (std::size_t i = 0; i < up_output.size(); ++i) {
        const double difference = static_cast<double>(up_output[i]) -
                                  static_cast<double>(down_output[i]);
        squared_difference += difference * difference;
    }
    require(squared_difference > 1.0e-3,
            "up and down sweep directions produced identical output");
}

void test_partition_invariance_reset_and_zero_latency() {
    tabletfx::BarberPolePhaserParameters parameters;
    parameters.rate_hz = 0.73F;
    parameters.depth = 0.9F;
    parameters.feedback = 0.45F;
    parameters.filter_q = 2.1F;
    parameters.manual = 0.24F;
    auto input = make_signal(8192U, 2U);
    auto whole_block = input;
    auto partitioned = input;
    tabletfx::BarberPolePhaser whole(48000.0F, 2U, parameters);
    tabletfx::BarberPolePhaser chunks(48000.0F, 2U, parameters);
    whole.process(whole_block, 2U);

    constexpr std::array<std::size_t, 7> chunk_frames{1U, 31U, 7U, 64U,
                                                       3U, 127U, 19U};
    std::size_t frame_offset = 0U;
    std::size_t chunk_index = 0U;
    while (frame_offset < input.size() / 2U) {
        const std::size_t frames = std::min(
            chunk_frames[chunk_index % chunk_frames.size()],
            input.size() / 2U - frame_offset);
        chunks.process(std::span<float>(partitioned).subspan(frame_offset * 2U,
                                                             frames * 2U),
                       2U);
        frame_offset += frames;
        ++chunk_index;
    }
    require(whole_block == partitioned,
            "processing output depends on block partitioning");

    chunks.reset();
    auto after_reset = input;
    auto fresh_output = input;
    chunks.process(after_reset, 2U);
    tabletfx::BarberPolePhaser fresh(48000.0F, 2U, parameters);
    fresh.process(fresh_output, 2U);
    require(after_reset == fresh_output,
            "reset did not reproduce a fresh Barber Pole state");

    tabletfx::BarberPolePhaser immediate(48000.0F, 1U);
    std::array<float, 1> impulse{1.0F};
    immediate.process(impulse, 1U);
    require(std::isfinite(impulse[0]) && std::abs(impulse[0]) > 0.1F,
            "dry path appears to have fixed sample latency");

    parameters.depth = 0.0F;
    tabletfx::BarberPolePhaser dry_effect(48000.0F, 2U, parameters);
    auto dry_input = make_signal(128U, 2U);
    const auto dry_reference = dry_input;
    dry_effect.process(dry_input, 2U);
    require(dry_input == dry_reference,
            "zero Depth did not preserve the immediate dry path");
}

void test_finite_samples_layout_and_no_allocations() {
    tabletfx::BarberPolePhaser mono(48000.0F, 1U);
    std::array<float, 5> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(), 0.25F, -0.5F};
    mono.process(invalid, 1U);
    require(std::all_of(invalid.begin(), invalid.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "non-finite samples escaped the processor");

    std::array<float, 4> wrong_layout{0.1F, -0.2F, 0.3F, -0.4F};
    const auto before = wrong_layout;
    mono.process(wrong_layout, 2U);
    require(wrong_layout == before,
            "mismatched channel layout modified audio");

    std::array<float, 512> block{};
    block.fill(0.25F);
    tabletfx::BarberPolePhaser stereo;
    const std::size_t before_allocations =
        allocation_count.load(std::memory_order_relaxed);
    for (int iteration = 0; iteration < 100; ++iteration) {
        stereo.process(block, 2U);
    }
    const std::size_t after_allocations =
        allocation_count.load(std::memory_order_relaxed);
    require(before_allocations == after_allocations,
            "process() allocated memory");
    require(std::all_of(block.begin(), block.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "processor emitted a non-finite output");
}

void test_feedback_stability_and_invalid_construction() {
    tabletfx::BarberPolePhaserParameters parameters;
    parameters.feedback = 0.7F;
    parameters.filter_q = 6.0F;
    tabletfx::BarberPolePhaser feedback(48000.0F, 1U, parameters);
    std::vector<float> impulse(48000U, 0.0F);
    impulse[0] = 1.0F;
    feedback.process(impulse, 1U);
    require(std::all_of(impulse.begin(), impulse.end(), [](float sample) {
                return std::isfinite(sample) && std::abs(sample) < 16.0F;
            }),
            "bounded feedback became unstable");

    bool bad_rate = false;
    try { tabletfx::BarberPolePhaser invalid(100.0F, 1U); }
    catch (const std::invalid_argument&) { bad_rate = true; }
    require(bad_rate, "unsupported sample rate was accepted");

    bool bad_channels = false;
    try { tabletfx::BarberPolePhaser invalid(48000.0F, 3U); }
    catch (const std::invalid_argument&) { bad_channels = true; }
    require(bad_channels, "unsupported channel count was accepted");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_bounds_and_memory();
        test_tempo_mapping_and_direction();
        test_partition_invariance_reset_and_zero_latency();
        test_finite_samples_layout_and_no_allocations();
        test_feedback_stability_and_invalid_construction();
        std::cout << "Barber Pole Phaser tests passed\n";
    } catch (const std::exception& error) {
        std::cerr << "Barber Pole Phaser test failure: " << error.what() << '\n';
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
