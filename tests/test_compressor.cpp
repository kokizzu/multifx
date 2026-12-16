#include "tabletfx/effects/compressor.hpp"
#include "tabletfx/effects/studio_compressor_presets.hpp"
#include "tabletfx/audio/realtime_effect_chain.hpp"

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
    if (!condition) {
        throw std::runtime_error(message);
    }
}

tabletfx::CompressorParameters hard_knee_settings() {
    tabletfx::CompressorParameters parameters;
    parameters.threshold_db = -24.0F;
    parameters.ratio = 4.0F;
    parameters.knee_db = 0.0F;
    parameters.attack_ms = 0.1F;
    parameters.release_ms = 50.0F;
    parameters.makeup_db = 0.0F;
    return parameters;
}

void test_steady_state_transfer_curve() {
    tabletfx::Compressor compressor(48000.0F, hard_knee_settings());
    std::vector<float> samples(48000, 0.5F);
    compressor.process(samples, 1);

    const float input_db = 20.0F * std::log10(0.5F);
    const float expected_db = -24.0F + (input_db + 24.0F) / 4.0F;
    const float expected = std::pow(10.0F, expected_db / 20.0F);
    require(std::abs(samples.back() - expected) < 2.0e-3F,
            "steady-state output does not follow the configured compression ratio");
}

void test_stereo_link_preserves_relative_image() {
    tabletfx::Compressor compressor(48000.0F, hard_knee_settings());
    std::vector<float> samples(48000 * 2, 0.0F);
    for (std::size_t frame = 0; frame < samples.size() / 2; ++frame) {
        samples[frame * 2] = 0.25F;
        samples[frame * 2 + 1] = 0.5F;
    }
    compressor.process(samples, 2);

    const float left_gain = samples[samples.size() - 2] / 0.25F;
    const float right_gain = samples.back() / 0.5F;
    require(left_gain < 0.3F, "the louder channel did not trigger linked compression");
    require(std::abs(left_gain - right_gain) < 1.0e-5F,
            "stereo channels did not receive the same gain reduction");
}

void test_external_detector_compresses_audio_without_changing_its_level() {
    tabletfx::Compressor compressor(48000.0F, hard_knee_settings());
    std::vector<float> audio(48000, 0.25F);
    std::vector<float> detector(48000, 0.5F);
    compressor.process_with_detector(audio, detector, 1);

    require(audio.back() < 0.08F,
            "an above-threshold detector did not compress below-threshold program audio");

    tabletfx::Compressor quiet_detector(48000.0F, hard_knee_settings());
    std::fill(audio.begin(), audio.end(), 0.25F);
    std::fill(detector.begin(), detector.end(), 0.05F);
    quiet_detector.process_with_detector(audio, detector, 1);
    require(std::abs(audio.back() - 0.25F) < 1.0e-3F,
            "a below-threshold external detector changed program audio");
}

void test_separate_mono_sidechain_controls_stereo_program_in_chain() {
    tabletfx::Compressor compressor(48000.0F, hard_knee_settings());
    tabletfx::audio::RealtimeEffectChain chain;
    require(chain.add(compressor, true),
            "could not add the studio compressor to the real-time chain");
    std::vector<float> program(48000U * 2U, 0.25F);
    std::vector<float> detector(48000U, 0.5F);

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    const bool processed =
        chain.process_with_detector(program, 2U, detector, 1U);
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    require(processed,
            "real-time chain rejected a synchronized mono detector for stereo program audio");
    require(program[program.size() - 2U] < 0.08F &&
                program.back() < 0.08F &&
                std::abs(program[program.size() - 2U] - program.back()) < 1.0e-6F,
            "mono external sidechain did not apply linked gain to both stereo program channels");
    require(allocations_before == allocations_after,
            "real-time chain external sidechain allocated memory");

    std::array<float, 2U> invalid_program{0.25F, 0.25F};
    const std::array<float, 2U> invalid_detector{0.5F, 0.5F};
    require(!chain.process_with_detector(invalid_program, 2U,
                                         invalid_detector, 1U),
            "real-time chain accepted external buses with different frame counts");
    require(invalid_program[0] == 0.25F && invalid_program[1] == 0.25F,
            "rejected external detector frame count changed the program audio");
}

void test_block_input_detector_matches_legacy_processing() {
    tabletfx::Compressor legacy(48000.0F, hard_knee_settings());
    tabletfx::Compressor explicit_input(48000.0F, hard_knee_settings());
    std::array<float, 1024> legacy_audio{};
    std::array<float, 1024> explicit_audio{};
    for (std::size_t i = 0; i < legacy_audio.size(); ++i) {
        legacy_audio[i] = explicit_audio[i] =
            0.55F * std::sin(static_cast<float>(i) * 0.031F);
    }

    legacy.process(legacy_audio, 2);
    explicit_input.process_with_detector(
        explicit_audio, std::span<const float>(explicit_audio.data(), explicit_audio.size()), 2);
    for (std::size_t i = 0; i < legacy_audio.size(); ++i) {
        require(legacy_audio[i] == explicit_audio[i],
                "the explicit block-input detector changed legacy compressor output");
    }
}

void test_defaults_bounds_reset_and_nonfinite_input() {
    tabletfx::Compressor compressor;
    const auto defaults = compressor.parameters();
    require(defaults.threshold_db == -18.0F && defaults.ratio == 3.0F &&
            defaults.knee_db == 6.0F && defaults.attack_ms == 8.0F &&
            defaults.release_ms == 100.0F && defaults.makeup_db == 0.0F,
            "default guitar compressor settings changed unexpectedly");
    require(defaults.mix == 1.0F,
            "adding parallel mix must preserve the existing fully-wet default");

    tabletfx::CompressorParameters extreme;
    extreme.threshold_db = -100.0F;
    extreme.ratio = 100.0F;
    extreme.knee_db = -1.0F;
    extreme.attack_ms = 0.0F;
    extreme.release_ms = 1.0F;
    extreme.makeup_db = 30.0F;
    compressor.configure(-1.0F, extreme);
    const auto bounded = compressor.parameters();
    require(bounded.threshold_db == -60.0F && bounded.ratio == 20.0F &&
            bounded.knee_db == 0.0F && bounded.attack_ms == 0.1F &&
            bounded.release_ms == 5.0F && bounded.makeup_db == 18.0F,
            "out-of-range compressor parameters were not bounded");

    tabletfx::CompressorParameters invalid;
    invalid.threshold_db = std::numeric_limits<float>::quiet_NaN();
    invalid.ratio = std::numeric_limits<float>::infinity();
    invalid.knee_db = 0.0F;
    invalid.attack_ms = 2.0F;
    invalid.release_ms = 50.0F;
    invalid.makeup_db = 0.0F;
    compressor.set_parameters(invalid);
    require(compressor.parameters().threshold_db == -18.0F &&
            compressor.parameters().ratio == 3.0F,
            "non-finite compressor parameters did not fall back to sane defaults");

    std::array<float, 2048> loud{};
    loud.fill(0.8F);
    compressor.process(loud, 1);
    compressor.reset();
    std::array<float, 2> quiet{0.05F, 0.05F};
    compressor.process(quiet, 1);
    require(std::abs(quiet.back() - 0.05F) < 1.0e-4F,
            "reset did not clear the compressor detector and gain state");

    std::array<float, 3> invalid_audio{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity()};
    compressor.process(invalid_audio, 1);
    for (float sample : invalid_audio) {
        require(std::isfinite(sample), "non-finite input escaped the compressor");
    }
}

void test_tonegrid_comparison_bank_values_and_parallel_mix() {
    using tabletfx::effects::StudioCompressorPreset;
    using tabletfx::effects::studio_compressor_presets;
    constexpr std::array<StudioCompressorPreset, 8> expected{{
        {"Gentle", -18.0F, 2.0F, 25.0F, 150.0F, 1.0F, 2.0F},
        {"Picking", -24.0F, 3.0F, 15.0F, 120.0F, 0.7F, 3.0F},
        {"Funk", -28.0F, 4.0F, 8.0F, 80.0F, 0.8F, 4.0F},
        {"Country", -30.0F, 6.0F, 3.0F, 100.0F, 1.0F, 5.0F},
        {"Sustain", -32.0F, 5.0F, 10.0F, 240.0F, 0.9F, 6.0F},
        {"Parallel", -32.0F, 8.0F, 5.0F, 160.0F, 0.4F, 3.0F},
        {"Humbuckers", -14.0F, 3.0F, 20.0F, 120.0F, 0.75F, 2.0F},
        {"Fast control", -20.0F, 8.0F, 1.0F, 70.0F, 1.0F, 2.0F},
    }};
    const auto presets = studio_compressor_presets();
    require(presets.size() == expected.size(),
            "Studio Compressor bank must contain exactly eight named comparison voices");
    for (std::size_t index = 0; index < expected.size(); ++index) {
        const auto& actual = presets[index];
        const auto& reference = expected[index];
        require(actual.name == reference.name &&
                    actual.threshold_db == reference.threshold_db &&
                    actual.ratio == reference.ratio &&
                    actual.attack_ms == reference.attack_ms &&
                    actual.release_ms == reference.release_ms &&
                    actual.mix == reference.mix &&
                    actual.makeup_db == reference.makeup_db,
                "Studio Compressor comparison voice differs from its recorded tuple");
        require(actual.knee_db == 6.0F,
                "the bank must retain the project's documented knee choice");
    }

    auto full_wet_parameters = hard_knee_settings();
    full_wet_parameters.knee_db = 0.0F;
    full_wet_parameters.mix = 1.0F;
    auto half_mix_parameters = full_wet_parameters;
    half_mix_parameters.mix = 0.5F;
    auto dry_parameters = full_wet_parameters;
    dry_parameters.mix = 0.0F;
    tabletfx::Compressor full_wet(48000.0F, full_wet_parameters);
    tabletfx::Compressor half_mix(48000.0F, half_mix_parameters);
    tabletfx::Compressor dry_mix(48000.0F, dry_parameters);
    std::array<float, 48000> wet_audio{};
    std::array<float, 48000> half_audio{};
    std::array<float, 48000> dry_audio{};
    wet_audio.fill(0.5F);
    half_audio = wet_audio;
    dry_audio = wet_audio;
    full_wet.process(wet_audio, 1U);
    half_mix.process(half_audio, 1U);
    dry_mix.process(dry_audio, 1U);
    const float expected_half = 0.5F * (0.5F + wet_audio.back());
    require(std::abs(half_audio.back() - expected_half) < 1.0e-5F,
            "parallel mix did not blend the original and compressed signals linearly");
    require(std::abs(dry_audio.back() - 0.5F) < 1.0e-6F,
            "zero parallel mix changed the program signal");
}

void test_variable_block_sizes_and_no_process_allocations() {
    tabletfx::Compressor compressor(44100.0F, hard_knee_settings());
    require(compressor.memory_bytes() == sizeof(compressor),
            "compressor should use fixed in-object state only");
    std::array<float, 1> one_frame{0.2F};
    std::array<float, 7> irregular_block{0.1F, -0.1F, 0.2F, -0.2F,
                                          0.3F, -0.3F, 0.4F};
    std::array<float, 256 * 2> stereo_block{};
    std::array<float, 256 * 2> external_detector{};
    stereo_block.fill(0.2F);
    external_detector.fill(0.4F);

    compressor.process(one_frame, 1);
    compressor.process(irregular_block, 1);
    compressor.process(stereo_block, 2);

    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    for (int iteration = 0; iteration < 100; ++iteration) {
        compressor.process(one_frame, 1);
        compressor.process(irregular_block, 1);
        compressor.process(stereo_block, 2);
        compressor.process_with_detector(stereo_block, external_detector, 2);
    }
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "compressor allocated memory during process()");
    for (float sample : stereo_block) {
        require(std::isfinite(sample), "compressor emitted a non-finite sample");
    }
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) {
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
        test_steady_state_transfer_curve();
        test_stereo_link_preserves_relative_image();
        test_external_detector_compresses_audio_without_changing_its_level();
        test_separate_mono_sidechain_controls_stereo_program_in_chain();
        test_block_input_detector_matches_legacy_processing();
        test_defaults_bounds_reset_and_nonfinite_input();
        test_tonegrid_comparison_bank_values_and_parallel_mix();
        test_variable_block_sizes_and_no_process_allocations();
        std::cout << "All TabletFX compressor tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "TEST FAILURE: " << error.what() << '\n';
        return 1;
    }
}
