#include "tabletfx/effects/ratchet.hpp"

#include <array>
#include <atomic>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>

namespace {

std::atomic<bool> track_allocations{false};
std::atomic<std::size_t> allocation_count{0};

void require(bool condition, const char* message) {
    if (!condition) {
        std::cerr << "Ratchet test failed: " << message << '\n';
        std::abort();
    }
}

bool near(float actual, float expected, float tolerance = 1.0e-6F) {
    return std::abs(actual - expected) <= tolerance;
}

void test_defaults_and_project_bounds() {
    tabletfx::effects::Ratchet ratchet(48000.0F, 2);
    require(ratchet.id() == "ratchet", "stable effect id");
    require(ratchet.parameters().operation ==
                tabletfx::effects::RatchetOperation::Normal,
            "Normal is the project default operation");
    require(near(ratchet.parameters().time_seconds, 0.125F),
            "1/16 at 120 BPM is the project default time");
    require(near(ratchet.parameters().fx_level, 0.5F),
            "FX Level has a unity-safe project default");
    require(near(ratchet.parameters().level, 1.0F),
            "overall Level defaults to unity");
    require(ratchet.target_frames() == 6000U,
            "default time produces the expected sample count");
    require(ratchet.memory_bytes() >= sizeof(ratchet),
            "memory reports object plus capture storage");
    require(ratchet.memory_bytes() < 100000U,
            "default stereo capture storage remains compact");

    require(ratchet.set_time_seconds(-1.0F), "minimum time can be set");
    require(near(ratchet.parameters().time_seconds, 0.001F),
            "time clamps to project minimum");
    require(ratchet.set_time_seconds(8.0F), "maximum time can be set");
    require(near(ratchet.parameters().time_seconds, 2.0F),
            "time clamps to project maximum");
    require(ratchet.target_frames() == 96000U,
            "maximum is two seconds at 48 kHz");
    require(ratchet.memory_bytes() < 900000U,
            "maximum stereo storage is bounded");
    const std::size_t maximum_memory_bytes = ratchet.memory_bytes();
    constexpr std::size_t maximum_stereo_samples = 2U * 96000U;
    require(maximum_memory_bytes ==
                sizeof(ratchet) + maximum_stereo_samples * sizeof(float),
            "maximum stereo storage stays at the exact configured capture bound");
    require(ratchet.set_time_seconds(1.0F),
            "configuration can be shortened after maximum allocation");
    require(ratchet.memory_bytes() == maximum_memory_bytes,
            "shorter configuration reuses the maximum capture allocation");
    require(ratchet.set_time_seconds(2.0F),
            "maximum configuration can be restored without resizing");
    require(ratchet.set_time_seconds(std::numeric_limits<float>::quiet_NaN()),
            "non-finite time reuses the current value");
    require(near(ratchet.parameters().time_seconds, 2.0F),
            "non-finite time does not corrupt configuration");

    ratchet.set_fx_level(2.0F);
    ratchet.set_level(-1.0F);
    require(near(ratchet.parameters().fx_level, 1.0F),
            "FX Level clamps to project maximum");
    require(near(ratchet.parameters().level, 0.0F),
            "overall Level clamps to project minimum");
    ratchet.set_operation(static_cast<tabletfx::effects::RatchetOperation>(99));
    require(ratchet.parameters().operation ==
                tabletfx::effects::RatchetOperation::Normal,
            "invalid operation falls back to Normal");
}

void test_capture_boundary_and_repeating_loop() {
    tabletfx::effects::Ratchet ratchet(1000.0F, 1);
    require(ratchet.set_time_seconds(0.003F), "three-frame time is accepted");
    ratchet.set_fx_level(0.5F);
    ratchet.engage();

    std::array<float, 5> first_block{1.0F, 2.0F, 3.0F, 4.0F, 5.0F};
    ratchet.process(first_block, 1);
    require(near(first_block[0], 1.0F) && near(first_block[1], 2.0F) &&
                near(first_block[2], 3.0F),
            "dry path remains immediate during the post-engage capture");
    require(near(first_block[3], 4.5F) && near(first_block[4], 6.0F),
            "same callback switches to the captured loop at its exact boundary");
    require(ratchet.captured_frames() == 3U && !ratchet.capturing(),
            "capture stops at the configured frame count");

    std::array<float, 4> next_block{6.0F, 7.0F, 8.0F, 9.0F};
    ratchet.process(next_block, 1);
    require(near(next_block[0], 7.5F) && near(next_block[1], 7.5F) &&
                near(next_block[2], 9.0F) && near(next_block[3], 10.5F),
            "captured snippet repeats from its first frame at loop boundaries");
}

void test_operation_modes() {
    using tabletfx::effects::RatchetOperation;

    tabletfx::effects::Ratchet dry_kill(1000.0F, 1);
    require(dry_kill.set_time_seconds(0.002F), "Dry Kill time accepted");
    dry_kill.set_fx_level(1.0F);
    dry_kill.set_operation(RatchetOperation::DryKill);
    dry_kill.engage();
    std::array<float, 2> capture{1.0F, 2.0F};
    dry_kill.process(capture, 1);
    require(capture[0] == 0.0F && capture[1] == 0.0F,
            "Dry Kill mutes input until a snippet is ready");
    std::array<float, 2> wet_only{10.0F, 20.0F};
    dry_kill.process(wet_only, 1);
    require(near(wet_only[0], 1.0F) && near(wet_only[1], 2.0F),
            "Dry Kill outputs only the captured loop");

    tabletfx::effects::Ratchet mute_all(1000.0F, 1);
    require(mute_all.set_time_seconds(0.002F), "Mute All time accepted");
    mute_all.set_operation(RatchetOperation::MuteAll);
    mute_all.engage();
    std::array<float, 2> mute_capture{3.0F, 4.0F};
    mute_all.process(mute_capture, 1);
    std::array<float, 4> muted_loop{5.0F, 6.0F, 7.0F, 8.0F};
    mute_all.process(muted_loop, 1);
    for (float sample : mute_capture) {
        require(sample == 0.0F, "Mute All silences the capture period");
    }
    for (float sample : muted_loop) {
        require(sample == 0.0F, "Mute All silences playback");
    }
}

void test_bypass_and_reengage_restart_capture() {
    tabletfx::effects::Ratchet ratchet(1000.0F, 1);
    require(ratchet.set_time_seconds(0.004F), "four-frame time accepted");
    ratchet.engage();
    std::array<float, 2> partial{1.0F, 2.0F};
    ratchet.process(partial, 1);
    require(ratchet.captured_frames() == 2U, "partial capture is tracked");

    ratchet.set_enabled(false);
    require(!ratchet.enabled() && ratchet.captured_frames() == 0U,
            "disable resets the active capture state");
    std::array<float, 2> bypassed{7.0F, 8.0F};
    ratchet.process(bypassed, 1);
    require(bypassed[0] == 7.0F && bypassed[1] == 8.0F,
            "bypassed processing is transparent");

    ratchet.set_enabled(true);
    std::array<float, 4> new_capture{10.0F, 20.0F, 30.0F, 40.0F};
    ratchet.process(new_capture, 1);
    require(!ratchet.capturing() && ratchet.captured_frames() == 4U,
            "re-engage starts a complete fresh capture");
    std::array<float, 2> new_loop{90.0F, 100.0F};
    ratchet.process(new_loop, 1);
    require(near(new_loop[0], 95.0F) && near(new_loop[1], 110.0F),
            "re-engage playback uses only the new captured snippet");

    ratchet.reset();
    require(!ratchet.enabled() && ratchet.captured_frames() == 0U,
            "reset clears enabled and capture state");
}

void test_mono_stereo_and_finite_audio() {
    tabletfx::effects::Ratchet mono(1000.0F, 1);
    require(mono.set_time_seconds(0.002F), "mono time accepted");
    mono.set_fx_level(0.5F);
    mono.engage();
    std::array<float, 2> mono_capture{1.0F, 2.0F};
    mono.process(mono_capture, 1);
    std::array<float, 2> mono_loop{10.0F, 20.0F};
    mono.process(mono_loop, 1);
    require(near(mono_loop[0], 10.5F) && near(mono_loop[1], 21.0F),
            "mono loop capture and playback work");

    tabletfx::effects::Ratchet stereo(1000.0F, 2);
    require(stereo.set_time_seconds(0.002F), "stereo time accepted");
    stereo.set_fx_level(0.5F);
    stereo.engage();
    std::array<float, 4> stereo_capture{1.0F, 10.0F, 2.0F, 20.0F};
    stereo.process(stereo_capture, 2);
    std::array<float, 4> stereo_loop{100.0F, 1000.0F, 200.0F, 2000.0F};
    stereo.process(stereo_loop, 2);
    require(near(stereo_loop[0], 100.5F) && near(stereo_loop[1], 1005.0F) &&
                near(stereo_loop[2], 201.0F) && near(stereo_loop[3], 2010.0F),
            "stereo channels are captured and repeated independently");
    require(stereo.memory_bytes() > mono.memory_bytes(),
            "stereo reports larger buffer memory than mono");

    tabletfx::effects::Ratchet finite(1000.0F, 1);
    require(finite.set_time_seconds(0.002F), "finite test time accepted");
    finite.engage();
    std::array<float, 2> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity()};
    finite.process(invalid, 1);
    require(invalid[0] == 0.0F && invalid[1] == 0.0F,
            "non-finite samples are replaced with zero while active");
    std::array<float, 2> invalid_wet{1.0F, 1.0F};
    finite.process(invalid_wet, 1);
    require(invalid_wet[0] == 1.0F && invalid_wet[1] == 1.0F,
            "non-finite values do not contaminate captured playback");
}

void test_unsupported_layout_and_no_process_allocations() {
    tabletfx::effects::Ratchet ratchet(1000.0F, 2);
    require(ratchet.set_time_seconds(0.004F), "allocation test time accepted");
    ratchet.engage();
    std::array<float, 5> unsupported{1.0F, 2.0F, 3.0F, 4.0F, 5.0F};
    ratchet.process(unsupported, 1);
    require(unsupported[0] == 1.0F && unsupported[4] == 5.0F &&
                ratchet.captured_frames() == 0U,
            "unsupported channel layout leaves audio and state unchanged");

    std::array<float, 256> samples{};
    for (std::size_t index = 0; index < samples.size(); ++index) {
        samples[index] = static_cast<float>(index % 31U) / 31.0F;
    }
    allocation_count.store(0U, std::memory_order_relaxed);
    track_allocations.store(true, std::memory_order_relaxed);
    for (int callback = 0; callback < 32; ++callback) {
        ratchet.process(samples, 2);
    }
    track_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "audio processing performs no allocations");
}

} // namespace

void* operator new(std::size_t size) {
    if (track_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) { return ::operator new(size); }
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    test_defaults_and_project_bounds();
    test_capture_boundary_and_repeating_loop();
    test_operation_modes();
    test_bypass_and_reengage_restart_capture();
    test_mono_stereo_and_finite_audio();
    test_unsupported_layout_and_no_process_allocations();
    std::cout << "Ratchet native tests passed\n";
    return 0;
}
