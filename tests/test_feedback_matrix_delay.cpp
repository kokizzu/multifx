#include "tabletfx/effects/feedback_matrix_delay.hpp"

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
std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

bool near(float left, float right, float tolerance = 1.0e-4F) {
    return std::abs(left - right) <= tolerance;
}

tabletfx::FeedbackMatrixDelayParameters impulse_parameters() {
    tabletfx::FeedbackMatrixDelayParameters parameters;
    parameters.line_count = 4U;
    parameters.time_ms = {1.0F, 2.0F, 3.0F, 4.0F,
                          5.0F, 6.0F, 7.0F, 8.0F};
    parameters.level_percent.fill(0.0F);
    parameters.pan_percent.fill(0.0F);
    parameters.feedback_matrix = {};
    parameters.master_feedback_percent = 100.0F;
    parameters.matrix_diffusion_percent = 0.0F;
    parameters.mix_percent = 100.0F;
    parameters.level_db = 0.0F;
    return parameters;
}

} // namespace

void* operator new(std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

namespace {

void test_default_is_bounded_and_four_line() {
    tabletfx::FeedbackMatrixDelay effect;
    require(effect.id() == "feedback-matrix-delay",
            "Feedback Matrix Delay ID changed");
    require(effect.parameters().line_count == 4U,
            "the lower-cost four-line default changed");
    require(near(effect.maximum_delay_ms(), 1000.0F, 0.05F),
            "default storage should provide the project one-second range");
    const std::size_t storage_bytes = effect.memory_bytes() - sizeof(effect);
    require(storage_bytes >= 48000U * 8U * sizeof(float) &&
                storage_bytes < 2U * 1024U * 1024U,
            "the one-second default should use about 1.54 MB, not the full cap");
    require(effect.memory_bytes() >= sizeof(effect) &&
                effect.memory_bytes() <=
                    sizeof(effect) +
                        tabletfx::feedback_matrix_delay_storage_limit_bytes,
            "memory reporting must include and respect the fixed ring cap");
    for (std::size_t row = 0U;
         row < tabletfx::feedback_matrix_delay_max_lines; ++row) {
        require(effect.effective_feedback_row_abs_sum(row) <= 0.9501F,
                "default feedback rows must be stable");
    }
}

void test_high_sample_rate_shortens_delay_within_memory_cap() {
    tabletfx::FeedbackMatrixDelay effect(192000.0F, 2000.0F);
    require(effect.maximum_delay_ms() > 510.0F &&
                effect.maximum_delay_ms() < 513.0F,
            "the fixed memory cap should shorten the range at 192 kHz");
    require(effect.memory_bytes() <=
                sizeof(effect) +
                    tabletfx::feedback_matrix_delay_storage_limit_bytes,
            "high-rate storage must not exceed its fixed cap");
}

void test_per_line_times_and_stereo_pans() {
    auto parameters = impulse_parameters();
    parameters.line_count = 2U;
    parameters.level_percent = {100.0F, 100.0F, 0.0F, 0.0F,
                                0.0F, 0.0F, 0.0F, 0.0F};
    parameters.pan_percent = {-100.0F, 100.0F, 0.0F, 0.0F,
                              0.0F, 0.0F, 0.0F, 0.0F};
    tabletfx::FeedbackMatrixDelay effect(8000.0F, 100.0F, parameters);
    require(effect.delay_frames(0U) == 8U &&
                effect.delay_frames(1U) == 16U,
            "line times must remain independent");

    std::array<float, 52> audio{};
    audio[0] = 1.0F;
    audio[1] = 1.0F;
    effect.process(audio, 2U);
    require(audio[16] > 0.99F && std::abs(audio[17]) < 1.0e-5F,
            "the first tap should be hard-left at its selected time");
    require(audio[32] > 0.99F && std::abs(audio[33]) < 1.0e-5F,
            "the second tap should be hard-right at its selected time");
}

void test_mono_line_level_changes_are_smoothed() {
    auto parameters = impulse_parameters();
    parameters.line_count = 1U;
    parameters.level_percent[0U] = 100.0F;
    tabletfx::FeedbackMatrixDelay effect(8000.0F, 100.0F, parameters);

    std::array<float, 16> warm{};
    warm.fill(1.0F);
    effect.process(warm, 1U);
    require(near(warm.back(), 1.0F),
            "the mono delayed line should be audible before its level change");

    parameters.level_percent[0U] = 0.0F;
    effect.set_parameters(parameters);
    std::array<float, 80> faded{};
    faded.fill(1.0F);
    effect.process(faded, 1U);
    require(faded.front() < 1.0F && faded.front() > 0.9F &&
                near(faded.back(), 0.0F),
            "mono line level should ramp smoothly to silence over 10 ms");
    for (std::size_t frame = 1U; frame < faded.size(); ++frame) {
        require(faded[frame] <= faded[frame - 1U] + 1.0e-5F,
                "mono line-level ramp should not jump or rise mid-fade");
    }
}

void test_line_count_fades_then_reactivation_has_no_stale_history() {
    auto parameters = impulse_parameters();
    parameters.line_count = 2U;
    parameters.level_percent[1U] = 100.0F;
    tabletfx::FeedbackMatrixDelay effect(8000.0F, 100.0F, parameters);

    std::array<float, 96> warm{};
    warm.fill(1.0F);
    effect.process(warm, 1U);
    require(near(warm.back(), 1.0F),
            "the second line should be audible before deactivation");

    parameters.line_count = 1U;
    effect.set_parameters(parameters);
    std::array<float, 80> fade{};
    fade.fill(1.0F);
    effect.process(fade, 1U);
    require(fade.front() < 1.0F && fade.front() > 0.9F &&
                near(fade.back(), 0.0F),
            "a removed line should fade out over 10 ms");

    parameters.line_count = 2U;
    effect.set_parameters(parameters);
    std::array<float, 128> silence{};
    effect.process(silence, 1U);
    require(std::all_of(silence.begin(), silence.end(), [](float sample) {
                return near(sample, 0.0F);
            }),
            "reactivating a line must not expose samples from its old history");
}

void test_reactivation_during_line_count_fade_starts_fresh() {
    auto parameters = impulse_parameters();
    parameters.line_count = 2U;
    parameters.level_percent[1U] = 100.0F;
    tabletfx::FeedbackMatrixDelay effect(8000.0F, 100.0F, parameters);

    std::array<float, 96> warm{};
    warm.fill(1.0F);
    effect.process(warm, 1U);
    parameters.line_count = 1U;
    effect.set_parameters(parameters);
    std::array<float, 40> partial_fade{};
    partial_fade.fill(1.0F);
    effect.process(partial_fade, 1U);
    require(partial_fade.front() < 1.0F && partial_fade.front() > 0.9F &&
                partial_fade.back() > 0.4F && partial_fade.back() < 0.6F,
            "line-count changes should continue fading across partial blocks");

    parameters.line_count = 2U;
    effect.set_parameters(parameters);
    std::array<float, 128> silence{};
    effect.process(silence, 1U);
    require(std::all_of(silence.begin(), silence.end(), [](float sample) {
                return near(sample, 0.0F);
            }),
            "reactivating during a fade must clear that line's logical history");
}

void test_feedback_matrix_routes_between_distinct_lines() {
    auto parameters = impulse_parameters();
    parameters.line_count = 2U;
    parameters.level_percent = {0.0F, 100.0F, 0.0F, 0.0F,
                                0.0F, 0.0F, 0.0F, 0.0F};
    parameters.feedback_matrix[1U][0U] = 0.5F;
    tabletfx::FeedbackMatrixDelay effect(8000.0F, 100.0F, parameters);
    std::array<float, 40> audio{};
    audio[0] = 1.0F;
    effect.process(audio, 1U);
    require(near(audio[16], 1.0F),
            "line two should emit its direct impulse at its own time");
    require(near(audio[24], 0.5F),
            "line one feedback should route to line two's later echo");
}

void test_diffusion_blends_returns_before_feedback() {
    auto parameters = impulse_parameters();
    parameters.line_count = 2U;
    parameters.level_percent = {0.0F, 100.0F, 0.0F, 0.0F,
                                0.0F, 0.0F, 0.0F, 0.0F};
    parameters.feedback_matrix[1U][1U] = 0.5F;
    parameters.matrix_diffusion_percent = 100.0F;
    tabletfx::FeedbackMatrixDelay effect(8000.0F, 100.0F, parameters);
    std::array<float, 40> audio{};
    audio[0] = 1.0F;
    effect.process(audio, 1U);
    require(near(audio[24], 0.25F),
            "matrix diffusion should blend the other active return into feedback");
}

void test_hold_recirculates_a_bounded_loop_and_ignores_input() {
    auto parameters = impulse_parameters();
    parameters.line_count = 1U;
    parameters.level_percent[0U] = 100.0F;
    tabletfx::FeedbackMatrixDelay effect(8000.0F, 100.0F, parameters);
    std::array<float, 8> seed{};
    seed[0U] = 1.0F;
    effect.process(seed, 1U);

    parameters.mode = tabletfx::FeedbackMatrixDelayMode::Hold;
    effect.set_parameters(parameters);
    std::array<float, 32> held{};
    effect.process(held, 1U);
    require(near(held[0U], 1.0F) && near(held[8U], 1.0F) &&
                near(held[16U], 1.0F) && near(held[24U], 1.0F),
            "Hold should recirculate a stored line without adding input");
}

void test_stack_overdubs_with_a_bounded_soft_limiter() {
    auto parameters = impulse_parameters();
    parameters.line_count = 1U;
    parameters.level_percent[0U] = 100.0F;
    tabletfx::FeedbackMatrixDelay effect(8000.0F, 100.0F, parameters);
    std::array<float, 8> seed{};
    seed[0U] = 1.0F;
    effect.process(seed, 1U);

    parameters.mode = tabletfx::FeedbackMatrixDelayMode::Stack;
    effect.set_parameters(parameters);
    std::array<float, 64> overdub{};
    overdub.fill(0.5F);
    effect.process(overdub, 1U);
    require(std::all_of(overdub.begin(), overdub.end(), [](float sample) {
                return std::isfinite(sample) && std::abs(sample) <= 8.0F;
            }),
            "Stack must remain bounded while layering incoming signal");
    require(overdub[8U] > overdub[0U],
            "Stack should combine later input with the retained loop");
}

void test_feedback_rows_are_normalized_and_output_remains_finite() {
    auto parameters = impulse_parameters();
    parameters.line_count = 8U;
    for (auto& row : parameters.feedback_matrix) row.fill(1.0F);
    parameters.master_feedback_percent = 200.0F;
    parameters.time_ms.fill(1.0F);
    parameters.level_percent.fill(100.0F);
    tabletfx::FeedbackMatrixDelay effect(8000.0F, 100.0F, parameters);
    for (std::size_t row = 0U;
         row < tabletfx::feedback_matrix_delay_max_lines; ++row) {
        require(effect.effective_feedback_row_abs_sum(row) <= 0.9501F,
                "large user matrix rows must be normalized to the stability limit");
    }

    std::vector<float> audio(8000U, 0.25F);
    effect.process(audio, 1U);
    require(std::all_of(audio.begin(), audio.end(), [](float sample) {
                return std::isfinite(sample) && std::abs(sample) <= 8.0F;
            }),
            "the bounded feedback loop must produce finite limited output");
}

void test_non_finite_parameters_and_input_are_sanitized() {
    auto parameters = impulse_parameters();
    parameters.time_ms[0] = std::numeric_limits<float>::quiet_NaN();
    parameters.level_percent[0] =
        std::numeric_limits<float>::infinity();
    parameters.feedback_matrix[0][0] =
        std::numeric_limits<float>::quiet_NaN();
    parameters.line_count = 255U;
    tabletfx::FeedbackMatrixDelay effect(8000.0F, 100.0F, parameters);
    require(effect.parameters().line_count == 8U &&
                near(effect.parameters().time_ms[0], 100.0F) &&
                std::isfinite(effect.parameters().level_percent[0]) &&
                std::isfinite(effect.parameters().feedback_matrix[0][0]),
            "invalid controls must fall back and clamp to safe project values");

    std::array<float, 8> audio{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        0.1F, -0.1F, 0.0F, 0.0F, 0.0F, 0.0F};
    effect.process(audio, 2U);
    require(std::all_of(audio.begin(), audio.end(), [](float sample) {
                return std::isfinite(sample);
            }),
            "non-finite input must not propagate to output");
}

void test_parameter_changes_are_partition_invariant() {
    auto parameters = impulse_parameters();
    parameters.line_count = 3U;
    parameters.level_percent = {45.0F, 30.0F, 25.0F, 0.0F,
                                0.0F, 0.0F, 0.0F, 0.0F};
    parameters.feedback_matrix[0U][0U] = 0.25F;
    parameters.feedback_matrix[1U][0U] = 0.1F;
    parameters.feedback_matrix[1U][1U] = 0.2F;
    parameters.feedback_matrix[2U][1U] = 0.1F;
    parameters.matrix_diffusion_percent = 30.0F;
    tabletfx::FeedbackMatrixDelay contiguous(48000.0F, 100.0F, parameters);
    tabletfx::FeedbackMatrixDelay partitioned(48000.0F, 100.0F, parameters);

    std::vector<float> input(4096U * 2U);
    for (std::size_t frame = 0U; frame < input.size() / 2U; ++frame) {
        const float sample =
            frame == 0U ? 0.75F
                        : 0.12F * std::sin(static_cast<float>(frame) * 0.031F);
        input[frame * 2U] = sample;
        input[frame * 2U + 1U] = sample * 0.8F;
    }
    auto whole = input;
    auto chunks = input;
    contiguous.process(whole, 2U);
    constexpr std::array<std::size_t, 7> chunk_frames{
        1U, 7U, 31U, 128U, 13U, 257U, 509U};
    std::size_t frame = 0U;
    std::size_t chunk_index = 0U;
    while (frame < chunks.size() / 2U) {
        const std::size_t count = std::min(
            chunk_frames[chunk_index % chunk_frames.size()],
            chunks.size() / 2U - frame);
        partitioned.process(
            std::span<float>(chunks.data() + frame * 2U, count * 2U), 2U);
        frame += count;
        ++chunk_index;
    }
    for (std::size_t sample = 0U; sample < whole.size(); ++sample) {
        require(near(whole[sample], chunks[sample], 2.0e-5F),
                "audio must not depend on process block partitioning");
    }
}

void test_process_allocates_nothing_and_reset_clears_rings() {
    auto parameters = impulse_parameters();
    parameters.line_count = 4U;
    parameters.feedback_matrix = tabletfx::feedback_matrix_delay_default_matrix();
    tabletfx::FeedbackMatrixDelay effect(48000.0F, 100.0F, parameters);
    std::array<float, 512> audio{};
    audio[0] = 0.5F;
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    effect.process(audio, 2U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "process() must not allocate");

    effect.reset();
    std::array<float, 256> silence{};
    effect.process(silence, 2U);
    require(std::all_of(silence.begin(), silence.end(), [](float sample) {
                return sample == 0.0F;
            }),
            "reset must clear every delay line and feedback state");

    std::array<float, 6> unsupported{1.0F, 2.0F, 3.0F,
                                    4.0F, 5.0F, 6.0F};
    effect.process(unsupported, 3U);
    require(unsupported == std::array<float, 6>{1.0F, 2.0F, 3.0F,
                                                 4.0F, 5.0F, 6.0F},
            "unsupported channel layouts must remain unchanged");
}

} // namespace

int main() {
    try {
        test_default_is_bounded_and_four_line();
        test_high_sample_rate_shortens_delay_within_memory_cap();
        test_per_line_times_and_stereo_pans();
        test_mono_line_level_changes_are_smoothed();
        test_line_count_fades_then_reactivation_has_no_stale_history();
        test_reactivation_during_line_count_fade_starts_fresh();
        test_feedback_matrix_routes_between_distinct_lines();
        test_diffusion_blends_returns_before_feedback();
        test_hold_recirculates_a_bounded_loop_and_ignores_input();
        test_stack_overdubs_with_a_bounded_soft_limiter();
        test_feedback_rows_are_normalized_and_output_remains_finite();
        test_non_finite_parameters_and_input_are_sanitized();
        test_parameter_changes_are_partition_invariant();
        test_process_allocates_nothing_and_reset_clears_rings();
        std::cout << "Feedback Matrix Delay tests passed\n";
    } catch (const std::exception& exception) {
        std::cerr << "Feedback Matrix Delay tests failed: "
                  << exception.what() << '\n';
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
