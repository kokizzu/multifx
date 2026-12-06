#include "tabletfx/effects/tone_master_tube_bias_tremolo.hpp"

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
bool track_allocations = false;

void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

void test_defaults_bounds_and_memory() {
    tabletfx::ToneMasterTubeBiasTremolo effect;
    const auto parameters = effect.parameters();
    require(effect.id() == "tone-master-tube-bias-tremolo",
            "stable effect ID changed");
    require(parameters.speed_hz == 4.0F && parameters.intensity == 0.55F &&
                parameters.level_db == 0.0F && !parameters.tempo_sync &&
                parameters.tempo_bpm == 120.0F &&
                parameters.tap_division == tabletfx::DelayDivision::quarter,
            "project-authored defaults changed");
    require(effect.memory_bytes() == sizeof(effect),
            "effect state memory report is inaccurate");
    require(tabletfx::ToneMasterTubeBiasTremolo::kFixedLatencyFrames == 0U,
            "amplitude tremolo must not add dry-path latency");

    effect.set_speed_hz(-1.0F);
    require(effect.parameters().speed_hz == 0.05F,
            "minimum speed bound was not enforced");
    effect.set_speed_hz(100.0F);
    require(effect.parameters().speed_hz == 20.0F,
            "maximum speed bound was not enforced");
    effect.set_speed_hz(std::numeric_limits<float>::quiet_NaN());
    require(effect.parameters().speed_hz == 20.0F,
            "non-finite speed changed the last valid value");

    effect.set_intensity(-1.0F);
    require(effect.parameters().intensity == 0.0F,
            "negative intensity was not clamped");
    effect.set_intensity(2.0F);
    require(effect.parameters().intensity == 1.0F,
            "intensity above 100 percent was not clamped");
    effect.set_intensity(std::numeric_limits<float>::infinity());
    require(effect.parameters().intensity == 1.0F,
            "non-finite intensity changed the last valid value");

    effect.set_level_db(-100.0F);
    require(effect.parameters().level_db == -24.0F,
            "project minimum Level bound was not enforced");
    effect.set_level_db(100.0F);
    require(effect.parameters().level_db == 12.0F,
            "project maximum Level bound was not enforced");
    effect.set_level_db(std::numeric_limits<float>::quiet_NaN());
    require(effect.parameters().level_db == 12.0F,
            "non-finite Level changed the last valid value");

    effect.set_tap_division(static_cast<tabletfx::DelayDivision>(255U));
    require(effect.parameters().tap_division ==
                tabletfx::DelayDivision::quarter,
            "invalid Tap Division did not fall back to quarter notes");
}

void test_sine_tremolo_and_stereo_link() {
    tabletfx::ToneMasterTubeBiasTremoloParameters parameters;
    parameters.speed_hz = 1.0F;
    parameters.intensity = 1.0F;
    tabletfx::ToneMasterTubeBiasTremolo mono(8000.0F, parameters);
    std::vector<float> signal(8000U, 1.0F);
    mono.process(signal, 1U);
    const auto [minimum, maximum] =
        std::minmax_element(signal.begin(), signal.end());
    require(*minimum > -1.0e-4F && *minimum < 0.001F,
            "full intensity did not reach the muted end of the sine cycle: " +
                std::to_string(*minimum));
    require(*maximum > 0.999F && *maximum < 1.0001F,
            "sine cycle did not return to full level");

    tabletfx::ToneMasterTubeBiasTremolo stereo(8000.0F, parameters);
    std::vector<float> linked(16000U, 1.0F);
    stereo.process(linked, 2U);
    for (std::size_t frame = 0U; frame < linked.size() / 2U; ++frame) {
        require(linked[frame * 2U] == linked[frame * 2U + 1U],
                "stereo channels do not share one modulation phase");
    }
}

void test_tempo_tap_divisions() {
    tabletfx::ToneMasterTubeBiasTremolo effect;
    effect.set_tempo_sync(true, 120.0F, tabletfx::DelayDivision::quarter);
    require(std::abs(effect.effective_speed_hz() - 2.0F) < 1.0e-6F,
            "quarter-note Tap Division did not follow 120 BPM");
    effect.set_tap_division(tabletfx::DelayDivision::eighth);
    require(std::abs(effect.effective_speed_hz() - 4.0F) < 1.0e-6F,
            "eighth-note Tap Division did not double the quarter rate");
    effect.set_tap_division(tabletfx::DelayDivision::dotted_quarter);
    require(std::abs(effect.effective_speed_hz() - (4.0F / 3.0F)) < 1.0e-5F,
            "dotted-quarter Tap Division has an incorrect tempo mapping");
    effect.set_tempo_sync(false, 120.0F,
                          tabletfx::DelayDivision::dotted_quarter);
    require(std::abs(effect.effective_speed_hz() - 4.0F) < 1.0e-6F,
            "free-running Speed did not return after disabling tempo sync");
}

void test_smoothing_reset_and_variable_blocks() {
    tabletfx::ToneMasterTubeBiasTremoloParameters parameters;
    parameters.speed_hz = 3.7F;
    parameters.intensity = 0.1F;
    tabletfx::ToneMasterTubeBiasTremolo whole(44100.0F, parameters);
    tabletfx::ToneMasterTubeBiasTremolo chunked(44100.0F, parameters);
    std::vector<float> source(8194U);
    for (std::size_t i = 0U; i < source.size(); i += 2U) {
        const float phase = static_cast<float>(i) * 0.013F;
        source[i] = 0.6F * std::sin(phase);
        source[i + 1U] = source[i] * 0.5F;
    }
    auto expected = source;
    auto actual = source;
    whole.process(expected, 2U);
    const std::array<std::size_t, 5> block_frames{1U, 127U, 53U, 300U, 17U};
    std::size_t frame = 0U;
    std::size_t block = 0U;
    while (frame < actual.size() / 2U) {
        const std::size_t frames = std::min(
            block_frames[block % block_frames.size()],
            actual.size() / 2U - frame);
        chunked.process(std::span<float>(actual).subspan(frame * 2U,
                                                         frames * 2U), 2U);
        frame += frames;
        ++block;
    }
    for (std::size_t i = 0U; i < expected.size(); ++i) {
        require(std::abs(expected[i] - actual[i]) < 1.0e-7F,
                "variable blocks changed output or modulation phase");
    }

    tabletfx::ToneMasterTubeBiasTremoloParameters depth_parameters;
    depth_parameters.intensity = 0.0F;
    tabletfx::ToneMasterTubeBiasTremolo depth_smoothed(8000.0F,
                                                       depth_parameters);
    std::vector<float> depth_transition(80U, 1.0F);
    depth_smoothed.set_intensity(1.0F);
    depth_smoothed.process(depth_transition, 1U);
    float largest_depth_step = 0.0F;
    for (std::size_t i = 1U; i < depth_transition.size(); ++i) {
        largest_depth_step = std::max(
            largest_depth_step,
            std::abs(depth_transition[i] - depth_transition[i - 1U]));
    }
    require(largest_depth_step < 0.02F,
            "Intensity did not ramp smoothly over its 10 ms control interval");

    tabletfx::ToneMasterTubeBiasTremoloParameters flat_parameters;
    flat_parameters.intensity = 0.0F;
    tabletfx::ToneMasterTubeBiasTremolo smoothed(8000.0F, flat_parameters);
    std::array<float, 8> transition{};
    transition.fill(1.0F);
    smoothed.set_level_db(6.0F);
    smoothed.process(transition, 1U);
    require(transition.front() > 0.99F && transition.back() < 1.15F,
            "Level smoothing did not ramp from the current gain");
    std::vector<float> settled(160U, 1.0F);
    smoothed.process(settled, 1U);
    require(std::abs(settled.back() - 1.9952623F) < 0.01F,
            "Level did not reach its +6 dB target after the 10 ms ramp");

    tabletfx::ToneMasterTubeBiasTremolo fresh(44100.0F, parameters);
    whole.reset();
    std::vector<float> replay = source;
    std::vector<float> baseline = source;
    whole.process(replay, 2U);
    fresh.process(baseline, 2U);
    for (std::size_t i = 0U; i < replay.size(); ++i) {
        require(std::abs(replay[i] - baseline[i]) < 1.0e-7F,
                "reset did not restore deterministic modulation output");
    }
}

void test_no_process_allocations_and_finite_recovery() {
    tabletfx::ToneMasterTubeBiasTremolo effect;
    std::array<float, 256> samples{};
    samples.fill(0.5F);
    samples[3U] = std::numeric_limits<float>::quiet_NaN();
    samples[17U] = std::numeric_limits<float>::infinity();
    const std::size_t before = allocation_count.load();
    track_allocations = true;
    for (std::size_t iteration = 0U; iteration < 64U; ++iteration) {
        effect.process(samples, 2U);
    }
    track_allocations = false;
    const std::size_t after = allocation_count.load();
    require(before == after, "process allocated memory");
    require(std::all_of(samples.begin(), samples.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "non-finite input did not recover to finite output");

    std::array<float, 3> zero_channels{0.2F, 0.4F, 0.6F};
    effect.process(zero_channels, 0U);
    require(zero_channels == std::array<float, 3>{0.2F, 0.4F, 0.6F},
            "zero-channel input was unexpectedly modified");
}

} // namespace

void* operator new(std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (track_allocations) {
            allocation_count.fetch_add(1U, std::memory_order_relaxed);
        }
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (track_allocations) {
            allocation_count.fetch_add(1U, std::memory_order_relaxed);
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
        test_sine_tremolo_and_stereo_link();
        test_tempo_tap_divisions();
        test_smoothing_reset_and_variable_blocks();
        test_no_process_allocations_and_finite_recovery();
        std::cout << "PASS: Tone Master Tube Bias Tremolo DSP tests\n";
        return 0;
    } catch (const std::exception& error) {
        track_allocations = false;
        std::cerr << "FAIL: " << error.what() << '\n';
        return 1;
    }
}
