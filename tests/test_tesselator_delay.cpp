#include "tabletfx/effects/tesselator_delay.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <new>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>

namespace {

std::atomic<std::size_t> allocation_count{0U};
std::atomic<bool> watch_allocations{false};

void require(bool condition, std::string_view message) {
    if (!condition) {
        throw std::runtime_error(std::string(message));
    }
}

void fill_history(tabletfx::TesselatorDelay& effect,
                  std::size_t frames,
                  bool ramp) {
    std::array<float, 256> audio{};
    std::size_t offset = 0U;
    while (offset < frames) {
        const std::size_t count = std::min(frames - offset, audio.size());
        for (std::size_t index = 0U; index < count; ++index) {
            const auto absolute = offset + index;
            audio[index] = ramp
                ? static_cast<float>(absolute % 1024U) / 1024.0F
                : 0.25F;
        }
        effect.process(std::span<float>(audio.data(), count), 1U);
        offset += count;
    }
}

void test_bypass_and_captures_audio_before_enable() {
    tabletfx::TesselatorParameters parameters{};
    parameters.first_ms = 50.0F;
    parameters.last_ms = 50.0F;
    parameters.steps = 1U;
    parameters.operation = tabletfx::TesselatorOperation::dry_kill;
    parameters.transition_ms = 0.0F;
    tabletfx::TesselatorDelay effect(8000.0F, parameters);

    std::array<float, 256> bypass_audio{};
    bypass_audio.fill(0.25F);
    effect.process(bypass_audio, 1U);
    require(bypass_audio[0] == 0.25F && bypass_audio.back() == 0.25F,
            "disabled Tesselator must pass the input without delay or gain change");

    fill_history(effect, 1024U, false);
    effect.set_enabled(true);
    std::array<float, 64> captured_audio{};
    effect.process(captured_audio, 1U);
    require(captured_audio.front() > 0.20F,
            "activation must play the pre-engage history instead of the new silence");
    require(captured_audio.back() > 0.20F,
            "the captured slice must loop while the input is silent");
}

void test_forward_and_reverse_read_the_captured_slice_in_opposite_directions() {
    const auto first_output = [](tabletfx::TesselatorDirection direction) {
        tabletfx::TesselatorParameters parameters{};
        parameters.first_ms = 100.0F;
        parameters.last_ms = 100.0F;
        parameters.steps = 1U;
        parameters.direction = direction;
        parameters.operation = tabletfx::TesselatorOperation::dry_kill;
        parameters.transition_ms = 0.0F;
        tabletfx::TesselatorDelay effect(8000.0F, parameters);
        fill_history(effect, 1024U, true);
        effect.set_enabled(true);
        std::array<float, 1> output{};
        effect.process(output, 1U);
        return output[0];
    };

    const float forward = first_output(tabletfx::TesselatorDirection::forward);
    const float reverse = first_output(tabletfx::TesselatorDirection::reverse);
    require(forward < 0.35F && reverse > 0.90F && reverse - forward > 0.55F,
            "Reverse direction must traverse the captured slice from its end");
}

void test_boomerang_steps_remain_finite_and_mute_all_mutes_the_path() {
    tabletfx::TesselatorParameters parameters{};
    parameters.first_ms = 20.0F;
    parameters.last_ms = 40.0F;
    parameters.steps = 3U;
    parameters.boomerang = true;
    parameters.direction = tabletfx::TesselatorDirection::forward_reverse;
    parameters.ramp = tabletfx::TesselatorRamp::pitch;
    parameters.pitch_semitones = 12.0F;
    parameters.operation = tabletfx::TesselatorOperation::mute_all;
    parameters.transition_ms = 5.0F;
    tabletfx::TesselatorDelay effect(8000.0F, parameters);
    fill_history(effect, 1024U, true);
    effect.set_enabled(true);

    std::array<float, 1> first_active_sample{0.5F};
    effect.process(first_active_sample, 1U);
    require(first_active_sample[0] == 0.0F,
            "Mute All must silence the first enabled sample without a fade leak");

    std::array<float, 1024> audio{};
    audio.fill(0.5F);
    effect.process(audio, 1U);
    require(std::all_of(audio.begin(), audio.end(), [](float sample) {
                return sample == 0.0F;
            }),
            "Mute All must mute the entire active path");

    effect.set_enabled(false);
    std::array<float, 1> bypass_sample{0.5F};
    effect.process(bypass_sample, 1U);
    require(bypass_sample[0] == 0.5F,
            "bypassing Mute All must restore dry audio immediately");

    effect.set_enabled(true);
    std::array<float, 1> reenabled_sample{0.5F};
    effect.process(reenabled_sample, 1U);
    require(reenabled_sample[0] == 0.0F,
            "reenabling Mute All must mute the path immediately");

    parameters.operation = tabletfx::TesselatorOperation::normal;
    parameters.speed_percent = 200.0F;
    parameters.ramp = tabletfx::TesselatorRamp::speed;
    parameters.fx_level_db = 12.0F;
    parameters.level_db = 12.0F;
    effect.configure(parameters);
    std::array<float, 4096> more_audio{};
    more_audio.fill(-0.5F);
    effect.process(more_audio, 1U);
    require(std::all_of(more_audio.begin(), more_audio.end(), [](float sample) {
                return std::isfinite(sample);
            }),
            "boomerang, reverse playback, speed ramp, and gain must remain finite");
}

void test_parameter_bounds_memory_and_process_allocation() {
    tabletfx::TesselatorParameters parameters{};
    parameters.first_ms = 1.0F;
    parameters.last_ms = 9000.0F;
    parameters.steps = 0U;
    parameters.direction = static_cast<tabletfx::TesselatorDirection>(99U);
    parameters.ramp = static_cast<tabletfx::TesselatorRamp>(99U);
    parameters.operation = static_cast<tabletfx::TesselatorOperation>(99U);
    parameters.speed_percent = 500.0F;
    parameters.pitch_semitones = -100.0F;
    parameters.hp_filter_hz = 0.0F;
    parameters.lp_filter_hz = 30000.0F;
    parameters.fx_level_db = 30.0F;
    parameters.level_db = -100.0F;
    parameters.transition_ms = 100.0F;
    tabletfx::TesselatorDelay effect(48000.0F, parameters);
    const auto bounded = effect.parameters();
    require(bounded.first_ms == 20.0F && bounded.last_ms == 2000.0F &&
                bounded.steps == 1U &&
                bounded.direction == tabletfx::TesselatorDirection::forward &&
                bounded.ramp == tabletfx::TesselatorRamp::speed &&
                bounded.operation == tabletfx::TesselatorOperation::normal &&
                bounded.speed_percent == 200.0F &&
                bounded.pitch_semitones == -12.0F &&
                bounded.hp_filter_hz == 20.0F &&
                bounded.lp_filter_hz == 20000.0F &&
                bounded.fx_level_db == 12.0F &&
                bounded.level_db == -60.0F &&
                bounded.transition_ms == 20.0F,
            "user-controlled parameters must clamp to project-owned bounds");
    require(effect.memory_bytes() <= sizeof(effect) +
                tabletfx::tesselator_storage_limit_bytes,
            "sampler history must stay within its one-MiB cap");
    require(effect.maximum_step_ms() <= 2000.0F,
            "effective step time must not exceed the documented sample window");

    effect.reset();
    std::array<float, 128> audio{};
    audio.fill(0.2F);
    effect.process(audio, 1U);
    effect.set_enabled(true);
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    effect.process(audio, 1U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "process() must not allocate memory");
}

void test_unsupported_channels_are_left_unchanged() {
    tabletfx::TesselatorDelay effect;
    std::array<float, 6> audio{1.0F, 2.0F, 3.0F, 4.0F, 5.0F, 6.0F};
    const auto before = audio;
    effect.process(audio, 3U);
    require(audio == before,
            "unsupported channel layouts must leave the input unchanged");
}

} // namespace

void* operator new(std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* allocation = std::malloc(size == 0U ? 1U : size)) {
        return allocation;
    }
    throw std::bad_alloc{};
}

void* operator new[](std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* allocation = std::malloc(size == 0U ? 1U : size)) {
        return allocation;
    }
    throw std::bad_alloc{};
}

void operator delete(void* allocation) noexcept {
    std::free(allocation);
}

void operator delete[](void* allocation) noexcept {
    std::free(allocation);
}

void operator delete(void* allocation, std::size_t) noexcept {
    std::free(allocation);
}

void operator delete[](void* allocation, std::size_t) noexcept {
    std::free(allocation);
}

int main() {
    try {
        test_bypass_and_captures_audio_before_enable();
        test_forward_and_reverse_read_the_captured_slice_in_opposite_directions();
        test_boomerang_steps_remain_finite_and_mute_all_mutes_the_path();
        test_parameter_bounds_memory_and_process_allocation();
        test_unsupported_channels_are_left_unchanged();
        std::cout << "Tesselator delay tests passed\n";
    } catch (const std::exception& exception) {
        watch_allocations.store(false, std::memory_order_relaxed);
        std::cerr << "Tesselator delay tests failed: " << exception.what()
                  << '\n';
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
