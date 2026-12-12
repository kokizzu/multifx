#include "tabletfx/effects/fast_hard_gate.hpp"

#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::atomic<std::size_t> allocation_count{0};

void require(bool condition, const char* message) {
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

void test_defaults_and_clamping() {
    tabletfx::FastHardGate gate;
    const auto defaults = gate.parameters();
    require(gate.id() == "fast-hard-gate", "stable gate ID changed");
    require(gate.memory_bytes() == sizeof(gate),
            "gate must report its directly owned fixed state");
    require(defaults.threshold_db == -55.0F && defaults.floor_db == -96.0F &&
                defaults.hysteresis_db == 4.0F && defaults.attack_ms == 0.2F &&
                defaults.hold_ms == 35.0F && defaults.release_ms == 30.0F,
            "project gate defaults changed unexpectedly");

    auto invalid = defaults;
    invalid.threshold_db = std::numeric_limits<float>::quiet_NaN();
    invalid.floor_db = 6.0F;
    invalid.hysteresis_db = 40.0F;
    invalid.attack_ms = -2.0F;
    invalid.hold_ms = 9000.0F;
    invalid.release_ms = std::numeric_limits<float>::infinity();
    gate.configure(std::numeric_limits<float>::infinity(), invalid);
    const auto bounded = gate.parameters();
    require(bounded.threshold_db == -55.0F && bounded.floor_db == -55.0F &&
                bounded.hysteresis_db == 24.0F && bounded.attack_ms == 0.05F &&
                bounded.hold_ms == 5000.0F && bounded.release_ms == 30.0F,
            "invalid gate parameters did not fall back to bounded values");
    std::array<float, 2U> silence{};
    gate.process(silence, 2U);
    require(std::isfinite(silence[0]) && std::isfinite(silence[1]),
            "bounded gate settings produced non-finite output");
}

void test_threshold_hysteresis_hold_and_reset() {
    tabletfx::FastHardGateParameters parameters;
    parameters.threshold_db = -20.0F;
    parameters.floor_db = -96.0F;
    parameters.hysteresis_db = 3.0F;
    parameters.attack_ms = 0.01F;
    parameters.hold_ms = 2.0F;
    parameters.release_ms = 0.01F;
    tabletfx::FastHardGate gate(1000.0F, parameters);

    std::array<float, 1U> above_threshold{0.2F};
    gate.process(above_threshold, 1U);
    require(std::abs(above_threshold[0] - 0.2F) < 1.0e-5F,
            "above-threshold input did not open the gate");

    std::array<float, 2U> between_thresholds{0.08F, 0.08F};
    gate.process(between_thresholds, 1U);
    require(between_thresholds[0] > 0.079F && between_thresholds[1] > 0.079F,
            "hysteresis did not hold the gate above the close threshold");

    std::array<float, 2U> after_close{0.05F, 0.05F};
    gate.process(after_close, 1U);
    require(after_close[0] > 0.049F && after_close[1] > 0.049F,
            "the gate closed before its hold interval elapsed");

    std::array<float, 8U> closed_probe{};
    closed_probe.fill(0.05F);
    gate.process(closed_probe, 1U);
    require(closed_probe.back() < 1.0e-3F,
            "the gate did not close after hold elapsed");

    gate.reset();
    std::array<float, 1U> reset_probe{0.05F};
    gate.process(reset_probe, 1U);
    require(reset_probe[0] < 0.01F,
            "reset did not return the gate to its closed state");
}

void test_stereo_link_and_smoothed_edges() {
    tabletfx::FastHardGateParameters parameters;
    parameters.threshold_db = -20.0F;
    parameters.floor_db = -96.0F;
    parameters.hysteresis_db = 3.0F;
    parameters.attack_ms = 0.2F;
    parameters.hold_ms = 0.0F;
    parameters.release_ms = 0.05F;
    tabletfx::FastHardGate gate(48000.0F, parameters);

    std::vector<float> attack(2048U, 0.0F);
    for (std::size_t frame = 0; frame < attack.size() / 2U; ++frame) {
        attack[frame * 2U] = 0.4F;
        attack[frame * 2U + 1U] = 0.025F;
    }
    gate.process(attack, 2U);
    require(attack[0] < 0.4F && attack[attack.size() - 2U] > 0.399F,
            "attack was not smoothed toward unity");
    for (std::size_t frame = 0; frame < attack.size() / 2U; ++frame) {
        require(std::abs(attack[frame * 2U + 1U] * 16.0F -
                         attack[frame * 2U]) < 1.0e-5F,
                "stereo-linked detector changed the channel balance");
    }

    // A strong right channel must keep the low-level left channel open too.
    std::array<float, 128U> right_channel_drives_gate{};
    for (std::size_t frame = 0U;
         frame < right_channel_drives_gate.size() / 2U; ++frame) {
        right_channel_drives_gate[frame * 2U] = 0.02F;
        right_channel_drives_gate[frame * 2U + 1U] = 0.12F;
    }
    gate.process(right_channel_drives_gate, 2U);
    require(right_channel_drives_gate[right_channel_drives_gate.size() - 2U] >
                0.019F &&
                right_channel_drives_gate.back() > 0.119F,
            "the strong right channel did not keep both linked channels open");
    require(std::abs(right_channel_drives_gate[
                          right_channel_drives_gate.size() - 2U] * 6.0F -
                     right_channel_drives_gate.back()) < 1.0e-5F,
            "stereo-linked open state changed the channel balance");

    // Both channels are below the close threshold. They should close together,
    // then decay monotonically toward the configured -96 dB floor.
    std::array<float, 1024U> release{};
    for (std::size_t frame = 0U; frame < release.size() / 2U; ++frame) {
        release[frame * 2U] = 0.05F;
        release[frame * 2U + 1U] = 0.0125F;
    }
    gate.process(release, 2U);
    require(release[0] < 0.05F && release[0] > 0.04F,
            "release edge was not smoothed after crossing the close threshold");
    float previous_left = release[0];
    for (std::size_t frame = 0U; frame < release.size() / 2U; ++frame) {
        const float left = release[frame * 2U];
        const float right = release[frame * 2U + 1U];
        require(std::abs(left * 0.25F - right) < 1.0e-7F,
                "stereo-linked release changed the channel balance");
        if (frame > 0U) {
            require(left <= previous_left,
                    "release gain did not decrease monotonically toward the floor");
        }
        previous_left = left;
    }

    const float floor_gain = std::pow(10.0F, -96.0F / 20.0F);
    const float expected_left_floor = 0.05F * floor_gain;
    const float expected_right_floor = 0.0125F * floor_gain;
    require(std::abs(previous_left - expected_left_floor) <
                expected_left_floor * 0.01F &&
                std::abs(release.back() - expected_right_floor) <
                    expected_right_floor * 0.01F,
            "both linked channels did not reach the configured floor");
}

void test_external_detector_and_default_equivalence() {
    tabletfx::FastHardGateParameters parameters;
    parameters.threshold_db = -20.0F;
    parameters.floor_db = -96.0F;
    parameters.hysteresis_db = 0.0F;
    parameters.attack_ms = 0.05F;
    parameters.hold_ms = 0.0F;
    parameters.release_ms = 0.5F;

    tabletfx::FastHardGate external_gate(1000.0F, parameters);
    std::array<float, 16U> program{};
    program.fill(0.01F);
    std::array<float, 8U> detector{};
    detector.fill(0.2F);
    for (std::size_t frame = 4U; frame < detector.size(); ++frame) {
        detector[frame] = 0.0F;
    }
    const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
    external_gate.process_with_detector(program, 2U, detector, 1U);
    const auto allocations_after = allocation_count.load(std::memory_order_relaxed);
    require(allocations_after == allocations_before,
            "external-detector processing allocated memory");
    require(program[0] > 0.009F && program[1] > 0.009F &&
                program[14] < 0.001F && program[15] < 0.001F,
            "external detector did not open and close the stereo-linked gate");

    std::array<float, 4U> unchanged{0.125F, -0.25F, 0.375F, -0.5F};
    const auto original = unchanged;
    const std::array<float, 1U> mismatched_detector{0.8F};
    external_gate.process_with_detector(unchanged, 2U, mismatched_detector, 1U);
    require(unchanged == original,
            "rejected external detector changed program audio");

    std::array<float, 20U> block_input{
        0.0F, 0.0F, 0.18F, -0.02F, 0.08F, 0.03F, 0.05F, -0.01F,
        0.0F, 0.0F, 0.3F, -0.1F, 0.02F, 0.04F, 0.0F, 0.0F,
        0.12F, 0.01F, 0.0F, 0.0F,
    };
    auto detector_input = block_input;
    std::array<float, 10U> linked_peak{};
    for (std::size_t frame = 0U; frame < linked_peak.size(); ++frame) {
        linked_peak[frame] = std::max(std::abs(block_input[frame * 2U]),
                                      std::abs(block_input[frame * 2U + 1U]));
    }
    tabletfx::FastHardGate block_gate(1000.0F, parameters);
    tabletfx::FastHardGate detector_gate(1000.0F, parameters);
    block_gate.process(block_input, 2U);
    detector_gate.process_with_detector(detector_input, 2U, linked_peak, 1U);
    require(block_input == detector_input,
            "block-input default changed when expressed as its linked peak detector");
}

void test_nonfinite_input_recovery_and_no_audio_allocations() {
    tabletfx::FastHardGate gate;
    std::array<float, 516U> input{};
    input[0] = std::numeric_limits<float>::quiet_NaN();
    input[1] = 0.0F;
    input[2] = std::numeric_limits<float>::infinity();
    input[3] = 0.0F;
    for (std::size_t frame = 2U; frame < input.size() / 2U; ++frame) {
        input[frame * 2U] = 0.5F;
        input[frame * 2U + 1U] = 0.125F;
    }
    const auto before = allocation_count.load(std::memory_order_relaxed);
    gate.process(input, 2U);
    const auto after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "audio processing allocated memory");
    require(input[0] == 0.0F && input[1] == 0.0F && input[2] == 0.0F &&
                input[3] == 0.0F,
            "non-finite samples were not safely muted");
    require(std::isfinite(input[input.size() - 2U]) &&
                std::isfinite(input[input.size() - 1U]) &&
                input[input.size() - 2U] > 0.49F &&
                input[input.size() - 1U] > 0.12F,
            "the gate did not recover on finite signal after invalid input");

    std::array<float, 2U> ignored{};
    gate.process(ignored, 0U);
    require(ignored[0] == 0.0F && ignored[1] == 0.0F,
            "zero-channel input should remain untouched");
}

} // namespace

int main() {
    try {
        test_defaults_and_clamping();
        test_threshold_hysteresis_hold_and_reset();
        test_stereo_link_and_smoothed_edges();
        test_external_detector_and_default_equivalence();
        test_nonfinite_input_recovery_and_no_audio_allocations();
        std::cout << "All fast-hard-gate tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Fast-hard-gate test failure: " << error.what() << '\n';
        return 1;
    }
}
