#include "tabletfx/effects/gate_expander.hpp"

#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <numbers>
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

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

namespace {

void test_defaults_and_clamped_controls() {
    tabletfx::GateExpander gate(48000.0F);
    require(gate.id() == "gate-expander", "stable Gate/Expander id changed");
    require(gate.memory_bytes() == sizeof(gate),
            "Gate/Expander state accounting must equal owned object storage");
    const auto defaults = gate.parameters();
    require(defaults.mode == tabletfx::GateExpanderMode::ModernExpander &&
                defaults.threshold_db == -45.0F && defaults.ratio == 2.0F &&
                defaults.attenuation_db == -72.0F && defaults.attack_ms == 2.0F &&
                defaults.release_ms == 100.0F && defaults.hold_ms == 20.0F &&
                defaults.knee_db == 6.0F &&
                defaults.detector == tabletfx::GateExpanderDetector::Rms &&
                defaults.sidechain == tabletfx::GateExpanderSidechain::BlockLPlusR &&
                defaults.low_cut_hz == 20.0F && defaults.high_cut_hz == 20000.0F,
            "sane project Gate/Expander defaults changed unexpectedly");

    auto invalid = defaults;
    invalid.threshold_db = std::numeric_limits<float>::quiet_NaN();
    invalid.ratio = 100.0F;
    invalid.attenuation_db = 10.0F;
    invalid.attack_ms = -1.0F;
    invalid.release_ms = std::numeric_limits<float>::infinity();
    invalid.hold_ms = 9000.0F;
    invalid.knee_db = -2.0F;
    invalid.low_cut_hz = -500.0F;
    invalid.high_cut_hz = 100000.0F;
    invalid.mode = static_cast<tabletfx::GateExpanderMode>(255);
    invalid.detector = static_cast<tabletfx::GateExpanderDetector>(255);
    invalid.sidechain = static_cast<tabletfx::GateExpanderSidechain>(255);
    gate.configure(48000.0F, invalid);
    const auto bounded = gate.parameters();
    const bool bounded_ok = bounded.threshold_db == -45.0F && bounded.ratio == 10.0F &&
                bounded.attenuation_db == 0.0F && bounded.attack_ms == 0.05F &&
                bounded.release_ms == 100.0F && bounded.hold_ms == 500.0F &&
                bounded.knee_db == 0.0F && bounded.low_cut_hz == 20.0F &&
                bounded.high_cut_hz == 20000.0F &&
                bounded.mode == tabletfx::GateExpanderMode::ModernExpander &&
                bounded.detector == tabletfx::GateExpanderDetector::Rms &&
                bounded.sidechain == tabletfx::GateExpanderSidechain::BlockLPlusR;
    require(bounded_ok,
            "non-finite or out-of-range parameters were not sanitized: threshold=" +
                std::to_string(bounded.threshold_db) + " ratio=" +
                std::to_string(bounded.ratio) + " attenuation=" +
                std::to_string(bounded.attenuation_db) + " attack=" +
                std::to_string(bounded.attack_ms) + " release=" +
                std::to_string(bounded.release_ms) + " hold=" +
                std::to_string(bounded.hold_ms) + " knee=" +
                std::to_string(bounded.knee_db) + " low=" +
                std::to_string(bounded.low_cut_hz) + " high=" +
                std::to_string(bounded.high_cut_hz));
}

void test_expander_ratio_and_identity() {
    tabletfx::GateExpanderParameters parameters;
    parameters.mode = tabletfx::GateExpanderMode::ClassicExpander;
    parameters.threshold_db = -30.0F;
    parameters.ratio = 2.0F;
    parameters.attack_ms = 0.05F;
    parameters.release_ms = 1.0F;
    parameters.detector = tabletfx::GateExpanderDetector::Peak;
    tabletfx::GateExpander expander(48000.0F, parameters);

    std::array<float, 512> below{}; // -40 dBFS: 10 dB below threshold.
    for (std::size_t i = 0; i < below.size(); ++i) {
        below[i] = (i / 24U) % 2U == 0U ? 0.01F : -0.01F;
    }
    expander.process(below, 1);
    require(std::abs(std::abs(below.back()) - 0.0031622777F) < 1.0e-4F,
            "2:1 downward expansion did not attenuate by the expected 10 dB: input=" +
                std::to_string(below.back()) + " expected=0.003162");

    parameters.ratio = 1.0F;
    expander.configure(48000.0F, parameters);
    expander.reset();
    std::array<float, 3> identity{0.01F, -0.02F, 0.005F};
    const auto original = identity;
    expander.process(identity, 1);
    require(identity == original,
            "a 1:1 expander must be an exact identity at every level");
}

void test_modern_soft_knee_is_smooth_near_threshold() {
    tabletfx::GateExpanderParameters classic_parameters;
    classic_parameters.mode = tabletfx::GateExpanderMode::ClassicExpander;
    classic_parameters.threshold_db = -20.0F;
    classic_parameters.ratio = 3.0F;
    classic_parameters.attack_ms = 0.5F;
    classic_parameters.release_ms = 10.0F;
    classic_parameters.detector = tabletfx::GateExpanderDetector::Peak;
    auto modern_parameters = classic_parameters;
    modern_parameters.mode = tabletfx::GateExpanderMode::ModernExpander;
    modern_parameters.knee_db = 6.0F;

    tabletfx::GateExpander classic(48000.0F, classic_parameters);
    tabletfx::GateExpander modern(48000.0F, modern_parameters);
    std::vector<float> classic_audio(4096);
    std::vector<float> modern_audio(4096);
    for (std::size_t i = 0; i < classic_audio.size(); ++i) {
        const float sample = 0.08F * std::sin(
            2.0F * std::numbers::pi_v<float> * 440.0F *
            static_cast<float>(i) / 48000.0F);
        classic_audio[i] = sample;
        modern_audio[i] = sample;
    }
    classic.process(classic_audio, 1);
    modern.process(modern_audio, 1);
    float classic_rms = 0.0F;
    float modern_rms = 0.0F;
    for (std::size_t i = 3072; i < classic_audio.size(); ++i) {
        classic_rms += classic_audio[i] * classic_audio[i];
        modern_rms += modern_audio[i] * modern_audio[i];
    }
    require(modern_rms > classic_rms * 1.02F,
            "Modern Expander knee should ease attenuation near the threshold");
}

void test_gate_attenuation_and_hold() {
    tabletfx::GateExpanderParameters parameters;
    parameters.mode = tabletfx::GateExpanderMode::ClassicGate;
    parameters.threshold_db = -30.0F;
    parameters.attenuation_db = -60.0F;
    parameters.attack_ms = 0.05F;
    parameters.release_ms = 1.0F;
    parameters.hold_ms = 2.0F;
    parameters.detector = tabletfx::GateExpanderDetector::Peak;
    tabletfx::GateExpander gate(1000.0F, parameters);

    std::array<float, 4> loud{0.2F, 0.0F, 0.0F, 0.0F};
    gate.process(loud, 1);
    require(std::abs(loud[0] - 0.2F) < 1.0e-6F &&
                std::abs(loud[1]) < 1.0e-6F && std::abs(loud[2]) < 1.0e-6F &&
                std::abs(loud[3]) < 1.0e-6F,
            "gate opening or its configured hold interval changed");

    gate.reset();
    std::array<float, 1> quiet{0.001F};
    gate.process(quiet, 1);
    require(std::abs(quiet[0] - 0.000001F) < 1.0e-8F,
            "closed gate did not apply the requested attenuation");
}

void test_detector_source_and_filter_are_detector_only() {
    tabletfx::GateExpanderParameters parameters;
    parameters.mode = tabletfx::GateExpanderMode::ClassicGate;
    parameters.threshold_db = -20.0F;
    parameters.attenuation_db = -40.0F;
    parameters.attack_ms = 0.0F;
    parameters.release_ms = 0.0F;
    parameters.hold_ms = 0.0F;
    parameters.detector = tabletfx::GateExpanderDetector::Peak;
    parameters.sidechain = tabletfx::GateExpanderSidechain::Left;
    tabletfx::GateExpander left_keyed(48000.0F, parameters);
    std::vector<float> stereo(4096, 0.0F);
    for (std::size_t i = 0; i < stereo.size(); i += 2) {
        const float sign = ((i / 2U) / 24U) % 2U == 0U ? 1.0F : -1.0F;
        stereo[i] = 0.5F * sign;
        stereo[i + 1U] = 0.001F * sign;
    }
    left_keyed.process(stereo, 2);
    require(std::abs(std::abs(stereo.back()) - 0.001F) < 1.0e-6F,
            "left sidechain did not open the linked stereo output");

    parameters.sidechain = tabletfx::GateExpanderSidechain::Right;
    tabletfx::GateExpander right_keyed(48000.0F, parameters);
    std::array<float, 2> right_silent{0.5F, 0.001F};
    right_keyed.process(right_silent, 2);
    require(std::abs(right_silent[0] - 0.005F) < 1.0e-6F,
            "right sidechain selection did not hold the output gate closed");

    parameters.sidechain = tabletfx::GateExpanderSidechain::BlockLPlusR;
    parameters.threshold_db = -80.0F;
    parameters.high_cut_hz = 500.0F;
    tabletfx::GateExpander filtered_key(48000.0F, parameters);
    std::vector<float> audio(2048, 0.5F);
    filtered_key.process(audio, 2);
    require(std::abs(audio.back() - 0.5F) < 1.0e-5F,
            "sidechain filters must not filter the audio output itself");
}

void test_external_detector_controls_linked_program_and_rejects_bad_layouts() {
    tabletfx::GateExpanderParameters parameters;
    parameters.mode = tabletfx::GateExpanderMode::ClassicGate;
    parameters.threshold_db = -20.0F;
    parameters.attenuation_db = -40.0F;
    parameters.attack_ms = 0.05F;
    parameters.release_ms = 1.0F;
    parameters.hold_ms = 0.0F;
    parameters.detector = tabletfx::GateExpanderDetector::Peak;
    // The ordinary in-block selector must not replace the explicit bus.
    parameters.sidechain = tabletfx::GateExpanderSidechain::Right;

    std::array<float, 512> program{};
    std::array<float, 256> loud_detector{};
    std::array<float, 256> silent_detector{};
    for (std::size_t frame = 0U; frame < loud_detector.size(); ++frame) {
        const float sample = frame % 2U == 0U ? 0.5F : -0.5F;
        loud_detector[frame] = sample;
        program[frame * 2U] = 0.02F;
        program[frame * 2U + 1U] = 0.02F;
    }

    auto external_program = program;
    tabletfx::GateExpander external_gate(48000.0F, parameters);
    external_gate.process_with_detector(external_program, 2U, loud_detector, 1U);
    require(std::abs(external_program[external_program.size() - 2U] - 0.02F) <
                    1.0e-6F &&
                std::abs(external_program.back() - 0.02F) < 1.0e-6F,
            "external detector must control gain while leaving the linked stereo program as output");

    auto closed_program = program;
    tabletfx::GateExpander closed_gate(48000.0F, parameters);
    closed_gate.process_with_detector(closed_program, 2U, silent_detector, 1U);
    require(closed_program.back() < 0.001F,
            "a silent external detector must keep the gate closed even when program audio is present");

    auto invalid_then_valid = program;
    const auto invalid_original = invalid_then_valid;
    const std::array<float, 2U> short_detector{0.5F, -0.5F};
    tabletfx::GateExpander invalid_gate(48000.0F, parameters);
    invalid_gate.process_with_detector(invalid_then_valid, 2U,
                                       short_detector, 1U);
    require(invalid_then_valid == invalid_original,
            "a mismatched detector frame count must leave program audio untouched");
    invalid_gate.process_with_detector(invalid_then_valid, 2U,
                                       loud_detector, 1U);
    auto valid_reference = program;
    tabletfx::GateExpander reference_gate(48000.0F, parameters);
    reference_gate.process_with_detector(valid_reference, 2U,
                                         loud_detector, 1U);
    require(invalid_then_valid == valid_reference,
            "rejecting a mismatched detector must not advance filter or gate state");
}

void test_partition_reset_nonfinite_and_channel_safety() {
    tabletfx::GateExpanderParameters parameters;
    parameters.mode = tabletfx::GateExpanderMode::ModernExpander;
    parameters.detector = tabletfx::GateExpanderDetector::Rms;
    parameters.threshold_db = -55.0F;
    parameters.knee_db = 8.0F;
    tabletfx::GateExpander whole(48000.0F, parameters);
    tabletfx::GateExpander split(48000.0F, parameters);
    std::vector<float> input(2048);
    for (std::size_t i = 0; i < input.size(); ++i) {
        input[i] = 0.12F * std::sin(static_cast<float>(i) * 0.071F);
    }
    auto expected = input;
    auto actual = input;
    whole.process(expected, 2);
    split.process(std::span<float>(actual.data(), 514), 2);
    split.process(std::span<float>(actual.data() + 514, actual.size() - 514), 2);
    for (std::size_t i = 0; i < actual.size(); ++i) {
        require(std::abs(expected[i] - actual[i]) < 1.0e-6F,
                "processing changed when callbacks were partitioned");
        require(std::isfinite(actual[i]), "processor produced non-finite audio");
    }

    split.reset();
    auto replay = input;
    split.process(replay, 2);
    require(replay == expected, "reset did not restore deterministic detector state");

    std::array<float, 3> unsupported_channels{0.2F, 0.4F, 0.8F};
    const auto unchanged = unsupported_channels;
    split.process(unsupported_channels, 3);
    require(unsupported_channels == unchanged,
            "unsupported multichannel input should pass through unchanged");

    std::array<float, 2> bad{std::numeric_limits<float>::quiet_NaN(),
                             std::numeric_limits<float>::infinity()};
    split.process(bad, 2);
    require(bad[0] == 0.0F && bad[1] == 0.0F,
            "non-finite input must be silenced instead of poisoning detector state");
}

void test_processing_allocates_nothing_and_latency_is_zero() {
    tabletfx::GateExpanderParameters parameters;
    parameters.mode = tabletfx::GateExpanderMode::ModernGate;
    tabletfx::GateExpander effect(48000.0F, parameters);
    std::array<float, 256> audio{};
    for (std::size_t i = 0; i < audio.size(); ++i) {
        audio[i] = 0.2F * std::sin(static_cast<float>(i) * 0.1F);
    }
    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    for (unsigned block = 0; block < 100; ++block) effect.process(audio, 2);
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(before == after, "process() allocated memory");

    std::array<float, 512> stereo{};
    std::array<float, 256> detector{};
    detector.fill(0.2F);
    const std::size_t detector_before =
        allocation_count.load(std::memory_order_relaxed);
    for (unsigned block = 0; block < 100; ++block) {
        effect.process_with_detector(stereo, 2U, detector, 1U);
    }
    const std::size_t detector_after =
        allocation_count.load(std::memory_order_relaxed);
    require(detector_before == detector_after,
            "external-detector processing allocated memory");
    require(tabletfx::kGateExpanderDescriptor.fixed_latency_frames == 0U &&
                !tabletfx::kGateExpanderDescriptor.process_allocates &&
                !tabletfx::kGateExpanderDescriptor.process_uses_locks,
            "Gate/Expander real-time descriptor must promise zero fixed latency and allocations");
}

} // namespace

int main() {
    try {
        test_defaults_and_clamped_controls();
        test_expander_ratio_and_identity();
        test_modern_soft_knee_is_smooth_near_threshold();
        test_gate_attenuation_and_hold();
        test_detector_source_and_filter_are_detector_only();
        test_external_detector_controls_linked_program_and_rejects_bad_layouts();
        test_partition_reset_nonfinite_and_channel_safety();
        test_processing_allocates_nothing_and_latency_is_zero();
        std::cout << "Gate/Expander tests passed\n";
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
    return 0;
}
