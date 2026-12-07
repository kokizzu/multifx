#include "tabletfx/effects/prime_bbd_delay.hpp"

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

std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

float maximum_difference(std::span<const float> left,
                         std::span<const float> right) {
    require(left.size() == right.size(), "buffers have different sizes");
    float result = 0.0F;
    for (std::size_t index = 0; index < left.size(); ++index) {
        result = std::max(result, std::abs(left[index] - right[index]));
    }
    return result;
}

void test_defaults_bounds_and_memory() {
    tabletfx::PrimeBbdDelay effect;
    const auto defaults = effect.parameters();
    const std::size_t initial_memory = effect.memory_bytes();
    require(effect.id() == "prime-bbd-delay", "effect ID changed");
    require(defaults.mode == tabletfx::PrimeBbdDelayMode::classic &&
                defaults.delay_ms == 350.0F &&
                defaults.feedback == 0.35F && defaults.mix == 0.25F,
            "project-authored defaults changed unexpectedly");
    require(initial_memory > sizeof(effect) && initial_memory < 1000000U,
            "48 kHz stereo storage must be bounded below 1 MB");

    auto extreme = defaults;
    extreme.mode = tabletfx::PrimeBbdDelayMode::mod;
    extreme.delay_ms = 100000.0F;
    extreme.feedback = 3.0F;
    extreme.mix = -2.0F;
    effect.configure(extreme);
    const auto bounded = effect.parameters();
    require(bounded.mode == tabletfx::PrimeBbdDelayMode::mod &&
                bounded.delay_ms == tabletfx::PrimeBbdDelay::maximum_delay_ms &&
                bounded.feedback == 1.0F && bounded.mix == 0.0F,
            "controls were not clamped to project-authored bounds");
    require(effect.memory_bytes() == initial_memory,
            "control updates must not resize delay storage");

    tabletfx::PrimeBbdDelayParameters invalid;
    invalid.mode = static_cast<tabletfx::PrimeBbdDelayMode>(255U);
    invalid.delay_ms = std::numeric_limits<float>::quiet_NaN();
    invalid.feedback = std::numeric_limits<float>::infinity();
    invalid.mix = std::numeric_limits<float>::quiet_NaN();
    effect.configure(invalid);
    const auto safe = effect.parameters();
    require(safe.mode == tabletfx::PrimeBbdDelayMode::classic &&
                safe.delay_ms == defaults.delay_ms &&
                safe.feedback == defaults.feedback && safe.mix == defaults.mix,
            "invalid mode and non-finite controls must use safe defaults");
}

void test_immediate_dry_and_stereo_delay() {
    tabletfx::PrimeBbdDelayParameters parameters;
    parameters.delay_ms = 10.0F;
    parameters.feedback = 0.0F;
    parameters.mix = 0.0F;
    tabletfx::PrimeBbdDelay dry_effect(48000.0F, parameters);
    std::array<float, 32> dry{};
    dry[0] = 0.75F;
    dry[1] = -0.25F;
    dry_effect.process(dry, 2U);
    require(dry[0] == 0.75F && dry[1] == -0.25F,
            "zero mix must preserve the immediate dry path exactly");

    parameters.mix = 1.0F;
    tabletfx::PrimeBbdDelay wet_effect(48000.0F, parameters);
    std::vector<float> stereo(1024U * 2U, 0.0F);
    stereo[0] = 0.75F;
    stereo[5U * 2U + 1U] = -0.25F;
    wet_effect.process(stereo, 2U);
    require(stereo[0] == 0.0F && stereo[1] == 0.0F,
            "100% wet mode must not add fixed delay-path output");
    require(std::abs(stereo[480U * 2U] - 0.75F) < 1.0e-7F,
            "left wet impulse was not delayed by the configured 10 ms");
    require(std::abs(stereo[485U * 2U + 1U] + 0.25F) < 1.0e-7F,
            "right wet impulse was not delayed independently by 10 ms");
}

void test_zero_mix_preserves_finite_samples_bit_exactly() {
    for (const auto mode : {tabletfx::PrimeBbdDelayMode::classic,
                            tabletfx::PrimeBbdDelayMode::mod}) {
        tabletfx::PrimeBbdDelayParameters parameters;
        parameters.mode = mode;
        parameters.delay_ms = 1.0F;
        parameters.feedback = 0.75F;
        parameters.mix = 0.0F;
        tabletfx::PrimeBbdDelay effect(48000.0F, parameters);
        std::array<float, 1024> audio{};
        for (std::size_t index = 0; index < audio.size(); ++index) {
            const int numerator = static_cast<int>((index * 37U) % 2001U) - 1000;
            audio[index] = static_cast<float>(numerator) / 997.0F;
        }
        const auto original = audio;
        effect.process(audio, 2U);
        require(audio == original,
                "zero mix must return every finite input sample bit-exactly in both modes");
    }
}

void test_mode_feedback_and_mix_profiles() {
    tabletfx::PrimeBbdDelayParameters classic;
    classic.mode = tabletfx::PrimeBbdDelayMode::classic;
    classic.delay_ms = 10.0F;
    classic.feedback = 0.5F;
    classic.mix = 1.0F;
    tabletfx::PrimeBbdDelay classic_effect(48000.0F, classic);

    auto mod = classic;
    mod.mode = tabletfx::PrimeBbdDelayMode::mod;
    tabletfx::PrimeBbdDelay mod_effect(48000.0F, mod);

    std::vector<float> classic_audio(1920U, 0.0F);
    std::vector<float> mod_audio(1920U, 0.0F);
    classic_audio[0] = 0.5F;
    mod_audio[0] = 0.5F;
    classic_effect.process(classic_audio, 1U);
    mod_effect.process(mod_audio, 1U);
    require(std::abs(classic_audio[480U] - 0.5F) < 1.0e-7F &&
                std::abs(mod_audio[480U] - 0.5F) < 1.0e-7F,
            "both modes must produce the first wet repeat at the same time");
    require(std::abs(classic_audio[960U] - 0.1025F) < 1.0e-6F,
            "Classic project feedback curve changed unexpectedly");
    require(std::abs(mod_audio[960U] - 0.2375F) < 1.0e-6F,
            "Mod project feedback curve changed unexpectedly");
    require(std::abs(mod_audio[1440U] - 0.1128125F) < 1.0e-6F,
            "Mod third-repeat level changed unexpectedly");

    classic.mode = tabletfx::PrimeBbdDelayMode::classic;
    classic.mix = 0.5F;
    mod.mode = tabletfx::PrimeBbdDelayMode::mod;
    mod.mix = 0.5F;
    classic_effect.configure(classic);
    mod_effect.configure(mod);
    classic_effect.reset();
    mod_effect.reset();
    std::vector<float> classic_transition(240U, 0.4F);
    std::vector<float> mod_transition(240U, 0.4F);
    classic_effect.process(classic_transition, 1U);
    mod_effect.process(mod_transition, 1U);
    require(std::abs(classic_transition.back() - 0.2F) < 1.0e-7F &&
                std::abs(mod_transition.back() - 0.4F * std::sqrt(0.75F)) < 1.0e-6F,
            "Mod must preserve more direct level than Classic at the same mix");
}

void test_bypass_level_transition_is_smooth_and_ends_exactly_dry() {
    tabletfx::PrimeBbdDelayParameters parameters;
    parameters.mode = tabletfx::PrimeBbdDelayMode::mod;
    parameters.delay_ms = tabletfx::PrimeBbdDelay::maximum_delay_ms;
    parameters.feedback = 0.35F;
    parameters.mix = 0.25F;
    tabletfx::PrimeBbdDelay effect(48000.0F, parameters);

    std::array<float, 1> initial{0.4F};
    effect.process(initial, 1U);
    const float engaged_level = initial[0];
    require(std::abs(engaged_level - 0.4F * std::sqrt(1.0F - 0.25F * 0.25F)) <
                1.0e-6F,
            "Mod's initial direct level changed unexpectedly");

    parameters.mix = 0.0F;
    effect.configure(parameters);
    std::array<float, 240> bypass_transition{};
    bypass_transition.fill(0.4F);
    effect.process(bypass_transition, 1U);
    float maximum_step = 0.0F;
    for (std::size_t index = 1U; index < bypass_transition.size(); ++index) {
        require(bypass_transition[index] >= bypass_transition[index - 1U],
                "transition to bypass must not dip away from unity dry level");
        maximum_step = std::max(maximum_step,
            std::abs(bypass_transition[index] - bypass_transition[index - 1U]));
    }
    require(bypass_transition.back() == 0.4F && maximum_step < 0.001F,
            "5 ms transition to bypass must be smooth and finish bit-exactly dry");

    parameters.mix = 0.25F;
    effect.configure(parameters);
    std::array<float, 240> engaged_transition{};
    engaged_transition.fill(0.4F);
    effect.process(engaged_transition, 1U);
    maximum_step = 0.0F;
    for (std::size_t index = 1U; index < engaged_transition.size(); ++index) {
        require(engaged_transition[index] <= engaged_transition[index - 1U],
                "transition from bypass must move smoothly toward the Mod level");
        maximum_step = std::max(maximum_step,
            std::abs(engaged_transition[index] - engaged_transition[index - 1U]));
    }
    require(std::abs(engaged_transition.back() - engaged_level) < 1.0e-6F &&
                maximum_step < 0.001F,
            "5 ms transition from bypass must finish at the configured Mod level");
}

void test_feedback_control_transition_is_ramped_between_repeats() {
    tabletfx::PrimeBbdDelayParameters parameters;
    parameters.mode = tabletfx::PrimeBbdDelayMode::mod;
    parameters.delay_ms = 10.0F;
    parameters.feedback = 0.0F;
    parameters.mix = 1.0F;
    tabletfx::PrimeBbdDelay effect(48000.0F, parameters);

    std::array<float, 431> before_change{};
    before_change[0] = 0.5F;
    effect.process(before_change, 1U);

    parameters.feedback = 1.0F;
    effect.configure(parameters);
    std::array<float, 50> first_repeat{};
    effect.process(first_repeat, 1U);
    require(std::abs(first_repeat.back() - 0.5F) < 1.0e-7F,
            "changing Feedback must not alter the timing or level of the first repeat");

    std::array<float, 480> second_repeat{};
    effect.process(second_repeat, 1U);
    const float expected_second = 0.5F * 0.95F * 50.0F / 240.0F;
    require(std::abs(second_repeat.back() - expected_second) < 1.0e-6F,
            "the second repeat must use the 5 ms in-flight Feedback ramp");

    std::array<float, 480> third_repeat{};
    effect.process(third_repeat, 1U);
    require(std::abs(third_repeat.back() - expected_second * 0.95F) < 1.0e-6F,
            "later repeats must use the settled linear Mod Feedback target");
}

void test_control_transition_is_callback_partition_independent() {
    tabletfx::PrimeBbdDelayParameters parameters;
    parameters.mode = tabletfx::PrimeBbdDelayMode::mod;
    parameters.delay_ms = tabletfx::PrimeBbdDelay::maximum_delay_ms;
    parameters.feedback = 0.35F;
    parameters.mix = 0.25F;
    tabletfx::PrimeBbdDelay whole_effect(48000.0F, parameters);
    tabletfx::PrimeBbdDelay partitioned_effect(48000.0F, parameters);

    constexpr std::size_t total_frames = 700U;
    constexpr std::size_t prefix_frames = 113U;
    std::vector<float> whole(total_frames * 2U, 0.0F);
    for (std::size_t frame = 0; frame < total_frames; ++frame) {
        const float sample = static_cast<float>(
            static_cast<int>((frame * 37U) % 101U) - 50) / 100.0F;
        whole[frame * 2U] = sample;
        whole[frame * 2U + 1U] = -sample * 0.75F;
    }
    auto partitioned = whole;
    const auto prefix_samples = prefix_frames * 2U;
    whole_effect.process(std::span<float>(whole).first(prefix_samples), 2U);
    partitioned_effect.process(
        std::span<float>(partitioned).first(prefix_samples), 2U);

    parameters.mode = tabletfx::PrimeBbdDelayMode::classic;
    parameters.feedback = 0.8F;
    parameters.mix = 0.0F;
    whole_effect.configure(parameters);
    partitioned_effect.configure(parameters);

    whole_effect.process(std::span<float>(whole).subspan(prefix_samples), 2U);
    const std::array<std::size_t, 5> partitions{1U, 7U, 31U, 64U, 3U};
    std::size_t frame_offset = prefix_frames;
    std::size_t partition_index = 0U;
    while (frame_offset < total_frames) {
        const std::size_t frames = std::min(
            partitions[partition_index % partitions.size()],
            total_frames - frame_offset);
        const std::size_t sample_offset = frame_offset * 2U;
        partitioned_effect.process(
            std::span<float>(partitioned).subspan(sample_offset, frames * 2U),
            2U);
        frame_offset += frames;
        ++partition_index;
    }
    require(maximum_difference(whole, partitioned) == 0.0F,
            "5 ms Mix/Feedback transitions must be independent of callback partitioning");
}

void test_mod_feedback_endpoints_and_default_mix_level() {
    tabletfx::PrimeBbdDelayParameters parameters;
    parameters.mode = tabletfx::PrimeBbdDelayMode::mod;
    parameters.delay_ms = 10.0F;
    parameters.feedback = 0.0F;
    parameters.mix = 1.0F;
    tabletfx::PrimeBbdDelay no_feedback(48000.0F, parameters);
    std::vector<float> no_feedback_audio(961U, 0.0F);
    no_feedback_audio[0] = 0.5F;
    no_feedback.process(no_feedback_audio, 1U);
    require(std::abs(no_feedback_audio[480U] - 0.5F) < 1.0e-7F &&
                no_feedback_audio[960U] == 0.0F,
            "zero feedback must not add a second repeat");

    parameters.feedback = 1.0F;
    tabletfx::PrimeBbdDelay maximum_feedback(48000.0F, parameters);
    constexpr std::size_t delay_frames = 480U;
    constexpr std::size_t repeat_count = 64U;
    std::vector<float> repeat_train(delay_frames * repeat_count + 1U, 0.0F);
    repeat_train[0] = 0.5F;
    maximum_feedback.process(repeat_train, 1U);
    float previous_repeat = 0.5F;
    for (std::size_t repeat = 1U; repeat <= repeat_count; ++repeat) {
        const float current = repeat_train[delay_frames * repeat];
        const float expected = 0.5F * std::pow(0.95F, static_cast<float>(repeat - 1U));
        require(std::isfinite(current) && current <= previous_repeat &&
                    std::abs(current - expected) < 1.0e-5F,
                "maximum Mod feedback must decay finitely at the project 0.95 ratio");
        previous_repeat = current;
    }

    parameters.feedback = 0.0F;
    parameters.mix = 0.25F;
    tabletfx::PrimeBbdDelay classic(48000.0F, parameters);
    tabletfx::PrimeBbdDelay mod(48000.0F, parameters);
    auto classic_parameters = parameters;
    classic_parameters.mode = tabletfx::PrimeBbdDelayMode::classic;
    classic.configure(classic_parameters);
    std::vector<float> classic_output(240U, 0.4F);
    std::vector<float> mod_output(240U, 0.4F);
    classic.process(classic_output, 1U);
    mod.process(mod_output, 1U);
    const float classic_gain = classic_output.back() / 0.4F;
    const float mod_gain = mod_output.back() / 0.4F;
    const float expected_mod_gain = std::sqrt(1.0F - 0.25F * 0.25F);
    require(std::abs(classic_gain - 0.75F) < 1.0e-7F &&
                std::abs(mod_gain - expected_mod_gain) < 1.0e-6F &&
                std::abs(20.0F * std::log10(mod_gain)) < 0.3F &&
                std::abs(1.0F - mod_gain) < std::abs(1.0F - classic_gain),
            "Mod at the default mix must closely preserve bypass direct level and exceed Classic");
    require(classic.memory_bytes() == mod.memory_bytes(),
            "switching feedback/mix profiles must not add delay memory");
}

void test_partition_continuity_and_reset() {
    tabletfx::PrimeBbdDelayParameters parameters;
    parameters.mode = tabletfx::PrimeBbdDelayMode::mod;
    parameters.delay_ms = 7.25F;
    parameters.feedback = 0.67F;
    parameters.mix = 0.4F;
    tabletfx::PrimeBbdDelay whole_effect(48000.0F, parameters);
    tabletfx::PrimeBbdDelay partitioned_effect(48000.0F, parameters);
    std::vector<float> whole(4096U * 2U, 0.0F);
    whole[0] = 0.7F;
    whole[13U * 2U + 1U] = -0.31F;
    for (std::size_t frame = 0; frame < 4096U; ++frame) {
        if (frame % 113U == 0U) {
            whole[frame * 2U] += 0.03F;
        }
    }
    const auto source = whole;
    auto partitioned = source;
    whole_effect.process(whole, 2U);

    const std::array<std::size_t, 7> partitions{1U, 37U, 64U, 3U, 128U, 11U, 91U};
    std::size_t frame_offset = 0U;
    std::size_t partition_index = 0U;
    while (frame_offset < partitioned.size() / 2U) {
        const std::size_t frames = std::min(
            partitions[partition_index % partitions.size()],
            partitioned.size() / 2U - frame_offset);
        const std::size_t sample_offset = frame_offset * 2U;
        partitioned_effect.process(
            std::span<float>(partitioned).subspan(sample_offset, frames * 2U),
            2U);
        frame_offset += frames;
        ++partition_index;
    }
    require(maximum_difference(whole, partitioned) == 0.0F,
            "processing must be independent of callback partition sizes");

    auto replay = source;
    whole_effect.reset();
    whole_effect.process(replay, 2U);
    require(maximum_difference(whole, replay) == 0.0F,
            "reset must reproduce the same output exactly");
}

void test_invalid_samples_and_channel_layout() {
    tabletfx::PrimeBbdDelayParameters parameters;
    parameters.delay_ms = 1.0F;
    parameters.feedback = 0.0F;
    parameters.mix = 1.0F;
    tabletfx::PrimeBbdDelay effect(48000.0F, parameters);
    std::array<float, 5> unsupported{1.0F, 2.0F, 3.0F, 4.0F, 5.0F};
    const auto original = unsupported;
    effect.process(unsupported, 3U);
    require(unsupported == original,
            "unsupported channel layouts must remain untouched");

    std::array<float, 2> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity()};
    effect.process(invalid, 2U);
    require(invalid[0] == 0.0F && invalid[1] == 0.0F,
            "non-finite input samples must not enter the delay ring");

    std::array<float, 96> delayed_check{};
    effect.process(delayed_check, 2U);
    require(std::all_of(delayed_check.begin(), delayed_check.end(),
                        [](float value) { return std::isfinite(value); }) &&
                std::all_of(delayed_check.begin(), delayed_check.end(),
                            [](float value) { return value == 0.0F; }),
            "sanitized non-finite samples must not appear in later repeats");
}

void test_channel_layout_is_fixed_per_instance() {
    tabletfx::PrimeBbdDelayParameters parameters;
    parameters.delay_ms = 1.0F;
    parameters.mix = 1.0F;
    tabletfx::PrimeBbdDelay effect(48000.0F, parameters);
    std::array<float, 64> mono{};
    mono[0] = 0.5F;
    effect.process(mono, 1U);

    std::array<float, 8> stereo{0.25F, -0.25F, 0.5F, -0.5F,
                                0.75F, -0.75F, 1.0F, -1.0F};
    const auto before = stereo;
    effect.process(stereo, 2U);
    require(stereo == before,
            "an instance must ignore later channel-layout changes");
}

void test_processing_does_not_allocate() {
    tabletfx::PrimeBbdDelay effect;
    auto parameters = effect.parameters();
    parameters.mode = tabletfx::PrimeBbdDelayMode::mod;
    parameters.mix = 0.0F;
    parameters.feedback = 1.0F;
    effect.configure(parameters);
    std::array<float, 512> audio{};
    audio[0] = 0.4F;
    allocation_count.store(0U, std::memory_order_relaxed);
    for (std::size_t pass = 0; pass < 8U; ++pass) {
        effect.process(audio, 2U);
    }
    const std::size_t allocations =
        allocation_count.load(std::memory_order_relaxed);
    require(allocations == 0U,
            "Prime BBD delay process() must not allocate");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) {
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
        test_immediate_dry_and_stereo_delay();
        test_zero_mix_preserves_finite_samples_bit_exactly();
        test_mode_feedback_and_mix_profiles();
        test_mod_feedback_endpoints_and_default_mix_level();
        test_bypass_level_transition_is_smooth_and_ends_exactly_dry();
        test_feedback_control_transition_is_ramped_between_repeats();
        test_control_transition_is_callback_partition_independent();
        test_partition_continuity_and_reset();
        test_invalid_samples_and_channel_layout();
        test_channel_layout_is_fixed_per_instance();
        test_processing_does_not_allocate();
        std::cout << "Prime BBD Delay tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
