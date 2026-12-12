#include "tabletfx/effects.hpp"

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

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

namespace {

void test_defaults_and_parameter_limits() {
    tabletfx::NoiseGate gate(48000.0F);
    require(gate.id() == "noise-gate", "stable noise-gate ID changed");
    require(gate.memory_bytes() == sizeof(gate),
            "noise gate must report its directly owned state size");

    tabletfx::NoiseGateParameters parameters;
    require(parameters.threshold_db == -60.0F && parameters.attenuation_db == -72.0F &&
                parameters.hysteresis_db == 3.0F && parameters.attack_ms == 2.0F &&
                parameters.hold_ms == 20.0F && parameters.release_ms == 80.0F &&
                parameters.detector_source ==
                    tabletfx::NoiseGateDetectorSource::BlockInput,
            "sane default gate settings changed unexpectedly");

    parameters.threshold_db = std::numeric_limits<float>::quiet_NaN();
    parameters.attenuation_db = 20.0F;
    parameters.hysteresis_db = 100.0F;
    parameters.attack_ms = -1.0F;
    parameters.hold_ms = 9000.0F;
    parameters.release_ms = std::numeric_limits<float>::infinity();
    gate.configure(48000.0F, parameters);
    std::array<float, 2> silence{0.0F, 0.0F};
    gate.process(silence, 2);
    require(std::isfinite(silence[0]) && std::isfinite(silence[1]),
            "bounded non-finite gate settings produced non-finite output");
}

void test_hysteresis_and_hold() {
    tabletfx::NoiseGateParameters parameters;
    parameters.threshold_db = -20.0F;
    parameters.attenuation_db = -60.0F;
    parameters.hysteresis_db = 3.0F;
    parameters.attack_ms = 0.0F;
    parameters.hold_ms = 3.0F;
    parameters.release_ms = 0.0F;
    tabletfx::NoiseGate gate(1000.0F, parameters);

    std::array<float, 1> above_open_threshold{0.2F};
    gate.process(above_open_threshold, 1);
    require(std::abs(above_open_threshold[0] - 0.2F) < 1.0e-6F,
            "signal above the opening threshold did not open the gate immediately");

    std::array<float, 1> between_thresholds{0.08F};
    gate.process(between_thresholds, 1);
    require(std::abs(between_thresholds[0] - 0.08F) < 1.0e-6F,
            "hysteresis did not keep the gate open between its thresholds");

    std::array<float, 3> hold_samples{0.04F, 0.04F, 0.04F};
    gate.process(hold_samples, 1);
    for (const float sample : hold_samples) {
        require(std::abs(sample - 0.04F) < 1.0e-6F,
                "gate closed before the configured hold period elapsed");
    }

    std::array<float, 1> after_hold{0.04F};
    gate.process(after_hold, 1);
    require(after_hold[0] < 0.001F,
            "gate did not begin closing after hold elapsed below the close threshold");

    gate.reset();
    std::array<float, 2> reset_output{0.04F, 0.2F};
    gate.process(std::span<float>(reset_output).first(1), 1);
    gate.process(std::span<float>(reset_output).subspan(1), 1);
    require(reset_output[0] < 0.001F && std::abs(reset_output[1] - 0.2F) < 1.0e-6F,
            "reset did not close the gate and clear its hold state");
}

void test_stereo_link_and_attack_release() {
    tabletfx::NoiseGateParameters parameters;
    parameters.threshold_db = -30.0F;
    parameters.attenuation_db = -72.0F;
    parameters.hysteresis_db = 4.0F;
    parameters.attack_ms = 4.0F;
    parameters.hold_ms = 0.0F;
    parameters.release_ms = 8.0F;
    tabletfx::NoiseGate gate(48000.0F, parameters);

    std::vector<float> attack(2048, 0.0F);
    for (std::size_t frame = 0; frame < attack.size() / 2; ++frame) {
        attack[frame * 2] = 0.5F;
        attack[frame * 2 + 1] = 0.125F;
    }
    gate.process(attack, 2);
    require(attack[0] < 0.5F && attack[attack.size() - 2] > 0.49F,
            "gate attack did not ramp from closed gain toward unity");
    for (std::size_t frame = 0; frame < attack.size() / 2; ++frame) {
        require(std::abs(attack[frame * 2 + 1] * 4.0F - attack[frame * 2]) < 1.0e-5F,
                "stereo-linked detection changed channel balance");
    }

    std::vector<float> silence(48000, 0.0F);
    gate.process(silence, 2);
    std::array<float, 2> closed_probe{0.01F, 0.005F};
    gate.process(closed_probe, 2);
    require(closed_probe[0] < 1.0e-4F && closed_probe[1] < 1.0e-4F,
            "gate release did not return the linked gate to attenuation");
}

void test_project_detector_source_option_and_invalid_value_fallback() {
    auto parameters = tabletfx::NoiseGateParameters{};
    parameters.threshold_db = -20.0F;
    parameters.attenuation_db = -60.0F;
    parameters.attack_ms = 0.0F;
    parameters.hold_ms = 0.0F;
    parameters.release_ms = 0.0F;

    tabletfx::NoiseGate block_input(1000.0F, parameters);
    std::array<float, 8U> block_program{0.05F, 0.05F, 0.05F, 0.05F,
                                        0.05F, 0.05F, 0.05F, 0.05F};
    const std::array<float, 8U> loud_external_detector{
        0.5F, 0.5F, 0.5F, 0.5F, 0.5F, 0.5F, 0.5F, 0.5F};
    block_input.process_with_detector(block_program, loud_external_detector, 2U);
    require(block_program[0] < 0.0001F,
            "default BlockInput source incorrectly followed an external detector");

    parameters.detector_source = tabletfx::NoiseGateDetectorSource::PreEffectDry;
    tabletfx::NoiseGate external_source(1000.0F, parameters);
    std::array<float, 8U> external_program{0.05F, 0.05F, 0.05F, 0.05F,
                                            0.05F, 0.05F, 0.05F, 0.05F};
    external_source.process_with_detector(external_program,
                                          loud_external_detector, 2U);
    require(external_program[0] == 0.05F && external_program[1] == 0.05F,
            "PreEffectDry detector did not open the gate without replacing program audio");

    parameters.detector_source =
        static_cast<tabletfx::NoiseGateDetectorSource>(255U);
    tabletfx::NoiseGate invalid_source(1000.0F, parameters);
    std::array<float, 2U> invalid_program{0.05F, 0.05F};
    invalid_source.process_with_detector(invalid_program,
                                         loud_external_detector, 2U);
    require(invalid_program[0] < 0.0001F,
            "invalid detector source did not safely fall back to BlockInput");
}

void test_synchronized_external_detector_route() {
    auto parameters = tabletfx::NoiseGateParameters{};
    parameters.threshold_db = -20.0F;
    parameters.attenuation_db = -72.0F;
    parameters.hysteresis_db = 3.0F;
    parameters.attack_ms = 0.0F;
    parameters.hold_ms = 0.0F;
    parameters.release_ms = 0.0F;
    tabletfx::NoiseGate gate(1000.0F, parameters);

    std::array<float, 16U> program{};
    program.fill(0.05F);
    std::array<float, 8U> detector{};
    detector.fill(0.5F);
    for (std::size_t frame = 4U; frame < detector.size(); ++frame) {
        detector[frame] = 0.0F;
    }

    std::array<float, 16U> rejected_program{};
    rejected_program.fill(0.05F);
    const auto unchanged = rejected_program;
    const std::array<float, 1U> mismatched_detector{0.5F};
    gate.process_with_detector(rejected_program, 2U, mismatched_detector, 1U);
    require(rejected_program == unchanged,
            "mismatched external detector changed program audio or gate state");

    const std::size_t allocations_before = allocation_count.load(
        std::memory_order_relaxed);
    gate.process_with_detector(program, 2U, detector, 1U);
    const std::size_t allocations_after = allocation_count.load(
        std::memory_order_relaxed);
    auto expected = unchanged;
    tabletfx::NoiseGate reference(1000.0F, parameters);
    reference.process_with_detector(expected, 2U, detector, 1U);
    require(allocations_after == allocations_before,
            "synchronized external detector processing allocated memory");
    require(program == expected,
            "invalid external detector layout changed later gate state");
    require(program[0] == 0.05F && program[1] == 0.05F &&
                program[14] < 0.0001F && program[15] < 0.0001F,
            "synchronized Right detector did not open and close the stereo-linked gate");
}

void test_external_detector_reset_partition_and_no_latency() {
    auto parameters = tabletfx::NoiseGateParameters{};
    parameters.threshold_db = -20.0F;
    parameters.attenuation_db = -60.0F;
    parameters.hysteresis_db = 3.0F;
    parameters.attack_ms = 4.0F;
    parameters.hold_ms = 3.0F;
    parameters.release_ms = 8.0F;
    parameters.detector_source = tabletfx::NoiseGateDetectorSource::PreEffectDry;

    std::vector<float> program(160U * 2U, 0.05F);
    std::vector<float> detector(160U * 2U, 0.0F);
    for (std::size_t frame = 0U; frame < 32U; ++frame) {
        detector[frame * 2U] = 0.25F;
        detector[frame * 2U + 1U] = 0.25F;
    }
    for (std::size_t frame = 56U; frame < 104U; ++frame) {
        detector[frame * 2U] = 0.18F;
        detector[frame * 2U + 1U] = 0.18F;
    }

    tabletfx::NoiseGate whole(1000.0F, parameters);
    whole.reset();
    auto whole_output = program;
    whole.process_with_detector(whole_output, detector, 2U);

    tabletfx::NoiseGate partitioned(1000.0F, parameters);
    partitioned.reset();
    auto partitioned_output = program;
    constexpr std::array<std::size_t, 7U> partitions{1U, 9U, 4U, 23U,
                                                     2U, 31U, 6U};
    std::size_t frame_offset = 0U;
    std::size_t partition_index = 0U;
    while (frame_offset < program.size() / 2U) {
        const std::size_t frames = std::min(
            partitions[partition_index % partitions.size()],
            program.size() / 2U - frame_offset);
        const std::size_t first_sample = frame_offset * 2U;
        const std::size_t sample_count = frames * 2U;
        partitioned.process_with_detector(
            std::span<float>(partitioned_output).subspan(first_sample,
                                                         sample_count),
            std::span<const float>(detector).subspan(first_sample,
                                                      sample_count),
            2U);
        frame_offset += frames;
        ++partition_index;
    }
    require(partitioned_output == whole_output,
            "external detector behavior depended on block partitioning");

    whole.reset();
    auto replay = program;
    whole.process_with_detector(replay, detector, 2U);
    require(replay == whole_output,
            "external detector output was not deterministic after reset");

    auto immediate_parameters = parameters;
    immediate_parameters.attack_ms = 0.0F;
    immediate_parameters.hold_ms = 0.0F;
    immediate_parameters.release_ms = 0.0F;
    tabletfx::NoiseGate immediate(1000.0F, immediate_parameters);
    std::array<float, 2U> immediate_program{0.05F, 0.05F};
    const std::array<float, 2U> immediate_detector{0.5F, 0.5F};
    immediate.process_with_detector(immediate_program, immediate_detector, 2U);
    require(immediate_program[0] == 0.05F,
            "pre-effect detector added fixed algorithmic latency");

    const std::size_t memory_before = immediate.memory_bytes();
    const std::size_t allocations_before = allocation_count.load(
        std::memory_order_relaxed);
    for (int block = 0; block < 100; ++block) {
        immediate.process_with_detector(immediate_program, immediate_detector, 2U);
    }
    const std::size_t allocations_after = allocation_count.load(
        std::memory_order_relaxed);
    require(allocations_after == allocations_before &&
                immediate.memory_bytes() == memory_before,
            "external detector processing allocated or changed gate memory");
}

void test_nonfinite_input_and_no_processing_allocations() {
    tabletfx::NoiseGate gate(48000.0F);
    std::vector<float> samples(256 * 2, 0.1F);
    samples[0] = std::numeric_limits<float>::quiet_NaN();
    samples[1] = std::numeric_limits<float>::infinity();
    gate.process(std::span<float>(samples).first(2), 2);
    require(samples[0] == 0.0F && samples[1] == 0.0F,
            "non-finite input was not replaced by finite silence");

    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    for (int block = 0; block < 100; ++block) {
        gate.process(samples, 2);
    }
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "noise gate allocated memory while processing audio");
    for (const float sample : samples) {
        require(std::isfinite(sample), "non-finite input contaminated later gate output");
    }
}

} // namespace

int main() {
    try {
        test_defaults_and_parameter_limits();
        test_hysteresis_and_hold();
        test_stereo_link_and_attack_release();
        test_project_detector_source_option_and_invalid_value_fallback();
        test_synchronized_external_detector_route();
        test_external_detector_reset_partition_and_no_latency();
        test_nonfinite_input_and_no_processing_allocations();
        std::cout << "All noise-gate tests passed\n";
    } catch (const std::exception& error) {
        std::cerr << "Noise-gate test failure: " << error.what() << '\n';
        return 1;
    }
    return 0;
}
