#include "tabletfx/effects/envelope_wah.hpp"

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

void test_sensitivity_direction_and_sweep() {
    tabletfx::EnvelopeWahParameters parameters;
    parameters.sensitivity = 1.0F;
    parameters.attack_ms = 0.0F;
    parameters.release_ms = 0.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::EnvelopeWah up(48000.0F, 1, parameters);
    require(up.id() == "envelope-wah" && up.memory_bytes() == sizeof(up),
            "envelope wah stable ID or memory reporting changed");
    require(std::abs(up.current_frequency_hz() - 350.0F) < 0.1F,
            "up-sweep reset did not start at the heel frequency");

    std::array<float, 1> loud{0.5F};
    up.process(loud, 1);
    require(std::abs(up.current_frequency_hz() - 2200.0F) < 0.2F &&
                std::abs(up.target_frequency_hz() - 2200.0F) < 0.2F,
            "up-sweep did not follow a strong guitar envelope to the toe");

    parameters.direction = tabletfx::EnvelopeWahDirection::Down;
    tabletfx::EnvelopeWah down(48000.0F, 1, parameters);
    require(std::abs(down.current_frequency_hz() - 2200.0F) < 0.2F,
            "down-sweep reset did not start at the high-frequency end");
    std::array<float, 1> down_loud{0.5F};
    down.process(down_loud, 1);
    require(std::abs(down.current_frequency_hz() - 350.0F) < 0.1F,
            "down-sweep did not move toward the heel on a strong envelope");

    parameters.direction = tabletfx::EnvelopeWahDirection::Up;
    parameters.sensitivity = 0.0F;
    tabletfx::EnvelopeWah less_sensitive(48000.0F, 1, parameters);
    std::array<float, 1> quiet{0.1F};
    less_sensitive.process(quiet, 1);
    require(std::abs(less_sensitive.current_frequency_hz() - 350.0F) < 0.1F,
            "low sensitivity opened below its envelope threshold");
}

void test_parameter_bounds_and_finite_recovery() {
    tabletfx::EnvelopeWahParameters parameters;
    parameters.sensitivity = 2.0F;
    parameters.minimum_hz = 9000.0F;
    parameters.maximum_hz = 100.0F;
    parameters.resonance_q = 100.0F;
    parameters.level_db = 100.0F;
    parameters.attack_ms = -1.0F;
    parameters.release_ms = 6000.0F;
    parameters.smoothing_ms = std::numeric_limits<float>::quiet_NaN();
    tabletfx::EnvelopeWah wah(48000.0F, 1, parameters);
    const auto bounded = wah.parameters();
    require(bounded.sensitivity == 1.0F && bounded.minimum_hz == 100.0F &&
                bounded.maximum_hz == 9000.0F && bounded.resonance_q == 10.0F &&
                bounded.level_db == 12.0F && bounded.attack_ms == 0.0F &&
                bounded.release_ms == 5000.0F && bounded.smoothing_ms == 5.0F,
            "envelope-wah parameter bounds or non-finite fallback failed");

    std::array<float, 4> invalid{std::numeric_limits<float>::quiet_NaN(),
                                 std::numeric_limits<float>::infinity(), 0.0F, 0.25F};
    wah.process(invalid, 1);
    require(invalid[0] == 0.0F && invalid[1] == 0.0F,
            "non-finite input did not recover as silence");
    for (float sample : invalid) {
        require(std::isfinite(sample), "invalid input contaminated envelope-wah output");
    }
}

void test_block_invariance_stereo_and_no_allocations() {
    tabletfx::EnvelopeWahParameters parameters;
    parameters.sensitivity = 0.8F;
    tabletfx::EnvelopeWah whole_wah(48000.0F, 2, parameters);
    tabletfx::EnvelopeWah chunked_wah(48000.0F, 2, parameters);
    std::vector<float> whole(4096, 0.0F);
    for (std::size_t frame = 0; frame < whole.size() / 2; ++frame) {
        const float envelope = frame < 1000 ? 0.02F : 0.4F;
        whole[frame * 2] = envelope * std::sin(static_cast<float>(frame) * 0.13F);
        whole[frame * 2 + 1] = envelope * std::sin(static_cast<float>(frame) * 0.13F);
    }
    std::vector<float> chunked = whole;
    whole_wah.process(whole, 2);
    constexpr std::array<std::size_t, 5> blocks{1, 127, 53, 300, 17};
    std::size_t offset = 0;
    std::size_t block = 0;
    while (offset < chunked.size()) {
        const std::size_t count_frames = std::min(blocks[block % blocks.size()],
                                                  chunked.size() / 2 - offset / 2);
        const std::size_t count = count_frames * 2;
        chunked_wah.process(std::span<float>(chunked).subspan(offset, count), 2);
        offset += count;
        ++block;
    }
    for (std::size_t i = 0; i < whole.size(); ++i) {
        require(std::abs(whole[i] - chunked[i]) < 1.0e-6F,
                "variable block sizes changed the envelope-wah response");
    }
    for (std::size_t frame = 0; frame < whole.size() / 2; ++frame) {
        require(std::abs(whole[frame * 2] - whole[frame * 2 + 1]) < 1.0e-7F,
                "stereo-linked envelope or filter state diverged between channels");
    }

    std::vector<float> rt_buffer(256 * 2, 0.1F);
    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    for (int i = 0; i < 100; ++i) chunked_wah.process(rt_buffer, 2);
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "envelope wah allocated during audio processing");
}

void test_named_voicing_table_and_parameter_mapping() {
    struct Expected {
        tabletfx::EnvelopeWahVoicing voicing;
        std::string_view name;
        float sensitivity;
        float range;
        float decay_ms;
        float q;
        float blend;
        float bottom_hz;
        float attack_ms;
        bool reverse;
    };
    constexpr std::array<Expected, 8> expected{{
        {tabletfx::EnvelopeWahVoicing::ClassicFunk, "Classic funk", 55.0F, 75.0F,
         160.0F, 3.8F, 1.25F, 260.0F, 1.5F, false},
        {tabletfx::EnvelopeWahVoicing::SoftSoul, "Soft soul", 48.0F, 55.0F,
         300.0F, 2.2F, 0.65F, 320.0F, 4.0F, false},
        {tabletfx::EnvelopeWahVoicing::FastQuack, "Fast quack", 65.0F, 65.0F,
         70.0F, 4.8F, 1.5F, 350.0F, 0.8F, false},
        {tabletfx::EnvelopeWahVoicing::WideSweep, "Wide sweep", 65.0F, 100.0F,
         220.0F, 3.6F, 1.15F, 180.0F, 2.0F, false},
        {tabletfx::EnvelopeWahVoicing::DarkVowel, "Dark vowel", 60.0F, 30.0F,
         280.0F, 4.2F, 1.3F, 180.0F, 3.0F, false},
        {tabletfx::EnvelopeWahVoicing::ReverseFunk, "Reverse funk", 55.0F, 80.0F,
         240.0F, 3.8F, 1.25F, 260.0F, 1.5F, true},
        {tabletfx::EnvelopeWahVoicing::SingleCoils, "Single coils", 75.0F, 70.0F,
         180.0F, 3.4F, 1.1F, 280.0F, 1.5F, false},
        {tabletfx::EnvelopeWahVoicing::Humbuckers, "Humbuckers", 35.0F, 65.0F,
         180.0F, 3.2F, 1.0F, 240.0F, 2.0F, false},
    }};
    const auto presets = tabletfx::envelope_wah_voicing_presets();
    require(presets.size() == expected.size(), "named voicing count changed");

    tabletfx::EnvelopeWah custom;
    require(custom.parameters().voicing == tabletfx::EnvelopeWahVoicing::Custom &&
                custom.parameters().minimum_hz == 350.0F &&
                custom.parameters().maximum_hz == 2200.0F,
            "the existing Custom default changed");

    for (std::size_t i = 0; i < expected.size(); ++i) {
        const auto& source = expected[i];
        const auto& preset = presets[i];
        require(preset.voicing == source.voicing && preset.name == source.name &&
                    preset.sensitivity_percent == source.sensitivity &&
                    preset.range_percent == source.range &&
                    preset.decay_ms == source.decay_ms &&
                    preset.resonance_q == source.q &&
                    preset.bandpass_blend == source.blend &&
                    preset.bottom_frequency_hz == source.bottom_hz &&
                    preset.attack_ms == source.attack_ms &&
                    preset.reverse_sweep == source.reverse,
                "named voicing table differs from its audited parameter data");

        tabletfx::EnvelopeWahParameters parameters;
        parameters.voicing = source.voicing;
        tabletfx::EnvelopeWah wah(48000.0F, 1, parameters);
        const auto resolved = wah.parameters();
        const float expected_top = 700.0F + source.range * 33.0F;
        require(resolved.voicing == source.voicing &&
                    std::abs(resolved.sensitivity - source.sensitivity / 100.0F) < 1.0e-6F &&
                    resolved.minimum_hz == source.bottom_hz &&
                    std::abs(resolved.maximum_hz - expected_top) < 1.0e-4F &&
                    resolved.resonance_q == source.q &&
                    resolved.attack_ms == source.attack_ms &&
                    resolved.release_ms == source.decay_ms &&
                    resolved.smoothing_ms == 2.0F &&
                    resolved.direction == (source.reverse
                                               ? tabletfx::EnvelopeWahDirection::Down
                                               : tabletfx::EnvelopeWahDirection::Up),
                "named voicing did not map to the expected wah parameters");
        const float reset_frequency = wah.current_frequency_hz();
        require(std::abs(reset_frequency - (source.reverse ? expected_top : source.bottom_hz)) <
                    0.2F,
                "named voicing reset frequency did not honor sweep direction");
    }

    tabletfx::EnvelopeWahParameters wide_sweep;
    wide_sweep.voicing = tabletfx::EnvelopeWahVoicing::WideSweep;
    tabletfx::EnvelopeWah low_rate(8000.0F, 1, wide_sweep);
    tabletfx::EnvelopeWah high_rate(384000.0F, 1, wide_sweep);
    require(std::abs(low_rate.parameters().maximum_hz - 2800.0F) < 1.0e-4F &&
                std::abs(high_rate.parameters().maximum_hz - 4000.0F) < 1.0e-4F,
            "named range mapping failed at supported sample-rate boundaries");
}

void test_named_voicing_response_and_live_update() {
    const auto presets = tabletfx::envelope_wah_voicing_presets();
    std::array<float, 4096> constant_input{};
    constant_input.fill(0.7F);
    for (const auto& preset : presets) {
        tabletfx::EnvelopeWahParameters parameters;
        parameters.voicing = preset.voicing;
        tabletfx::EnvelopeWah wah(48000.0F, 1, parameters);
        auto block = constant_input;
        wah.process(block, 1);
        for (float sample : block) {
            require(std::isfinite(sample), "named voicing produced non-finite output");
        }
        const auto resolved = wah.parameters();
        const float expected_edge = preset.reverse_sweep
                                        ? resolved.minimum_hz
                                        : resolved.maximum_hz;
        require(std::abs(wah.target_frequency_hz() - expected_edge) < 0.5F,
                "named voicing did not reach the expected end of its sweep");
        require(std::abs(wah.current_frequency_hz() - expected_edge) < 1.0F,
                "named voicing frequency smoothing did not settle to its sweep edge");
    }

    tabletfx::EnvelopeWahParameters parameters;
    parameters.attack_ms = 0.0F;
    parameters.release_ms = 0.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::EnvelopeWah active(48000.0F, 1, parameters);
    std::array<float, 64> active_block{};
    active_block.fill(0.25F);
    active.process(active_block, 1);
    const float before_update = active.current_frequency_hz();

    auto changed = active.parameters();
    changed.voicing = tabletfx::EnvelopeWahVoicing::ReverseFunk;
    active.set_parameters(changed);
    require(active.parameters().voicing == tabletfx::EnvelopeWahVoicing::ReverseFunk &&
                std::abs(active.current_frequency_hz() - before_update) < 1.0e-5F,
            "live voicing change reset the active filter frequency");

    std::array<float, 1> after_update{0.25F};
    active.process(after_update, 1);
    for (float sample : after_update) {
        require(std::isfinite(sample), "live voicing change produced non-finite output");
    }
    require(std::abs(after_update[0]) > 0.01F,
            "live voicing change preserves an audible output instead of muting the filter");
    require(std::abs(active.current_frequency_hz() - before_update) < 100.0F,
            "live voicing change jumped instead of moving through its smoothing");
}

void test_named_voicing_processing_has_no_allocations() {
    std::array<float, 512> block{};
    block.fill(0.2F);
    for (const auto& preset : tabletfx::envelope_wah_voicing_presets()) {
        tabletfx::EnvelopeWahParameters parameters;
        parameters.voicing = preset.voicing;
        tabletfx::EnvelopeWah wah(48000.0F, 1, parameters);
        const std::size_t before = allocation_count.load(std::memory_order_relaxed);
        for (int i = 0; i < 100; ++i) wah.process(block, 1);
        const std::size_t after = allocation_count.load(std::memory_order_relaxed);
        require(after == before, "named voicing allocated during audio processing");
        require(wah.memory_bytes() == sizeof(wah), "named voicing memory report changed");
    }
}

} // namespace

int main() {
    try {
        test_sensitivity_direction_and_sweep();
        test_parameter_bounds_and_finite_recovery();
        test_block_invariance_stereo_and_no_allocations();
        test_named_voicing_table_and_parameter_mapping();
        test_named_voicing_response_and_live_update();
        test_named_voicing_processing_has_no_allocations();
        std::cout << "All envelope-wah tests passed\n";
    } catch (const std::exception& error) {
        std::cerr << "Envelope-wah test failure: " << error.what() << '\n';
        return 1;
    }
    return 0;
}
