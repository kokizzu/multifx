#include "tabletfx/effects/glooper.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <exception>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <vector>

namespace {

using tabletfx::effects::Glooper;
using tabletfx::effects::GlooperLaneState;

std::atomic<std::size_t> allocation_count{0U};
std::atomic<bool> count_allocations{false};

void require(const bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

void capture(Glooper& looper, const std::size_t lane,
             std::span<const float> source, const std::uint16_t channels) {
    require(looper.record(lane), "empty lane should begin capture");
    std::array<float, 32> block{};
    std::size_t offset = 0U;
    while (offset < source.size()) {
        const std::size_t count = std::min(block.size(), source.size() - offset);
        std::copy_n(source.data() + offset, count, block.data());
        looper.process(std::span<float>(block.data(), count), channels);
        offset += count;
    }
    require(looper.stop_recording(lane), "recorded lane should finalize");
}

void test_defaults_bounds_and_fixed_memory() {
    Glooper looper;
    require(looper.id() == "glooper-inspired", "id should identify project-authored implementation");
    require(looper.channels() == 2U && looper.sample_rate() == 48000.0F,
            "defaults should use 48 kHz stereo");
    require(looper.capacity_frames() == 96000U &&
                looper.capacity_seconds() == 2.0F,
            "each lane should have two seconds of capture capacity");
    require(looper.storage_bytes() == 1536000U,
            "two stereo lanes should use 1,536,000 bytes at 48 kHz");
    require(looper.memory_bytes() >
                sizeof(Glooper) + looper.storage_bytes(),
            "reported memory should include loop and pitch-shifter storage");
    require(Glooper::fixed_latency_frames() == 0U,
            "looper should add no fixed latency");
    require(looper.state(0U) == GlooperLaneState::Empty &&
                looper.state(1U) == GlooperLaneState::Empty,
            "both lanes should start empty and silent");
    require(looper.parameters(0U).time_seconds == 2.0F &&
                looper.parameters(1U).time_seconds == 2.0F,
            "both per-lane capture times should preserve the two-second default");
    require(looper.parameters(0U).playback_rate == 1.0F &&
                looper.parameters(1U).playback_rate == 1.0F,
            "both project-authored playback rates should default to unity");

    looper.set_time_seconds(0U, 0.1F);
    looper.set_time_seconds(1U, 5.0F);
    looper.set_playback_rate(0U, -3.0F);
    looper.set_playback_rate(1U, 5.0F);
    looper.set_level(0U, -1.0F);
    looper.set_level(1U, 2.0F);
    require(looper.parameters(0U).playback_rate == Glooper::kMinimumPlaybackRate &&
                looper.parameters(1U).playback_rate == Glooper::kMaximumPlaybackRate,
            "playback rate should clamp to project limits");
    require(looper.parameters(0U).level == 0.0F &&
                looper.parameters(1U).level == 1.0F,
            "lane level should clamp to project limits");
    // Glooper Time limits clamp invalid and out-of-range requests.
    require(looper.parameters(0U).time_seconds == Glooper::kMinimumTimeSeconds &&
                looper.parameters(1U).time_seconds == Glooper::kMaximumTimeSeconds,
            "per-lane capture time should clamp to project limits");
    looper.set_time_seconds(0U, std::numeric_limits<float>::quiet_NaN());
    looper.set_playback_rate(0U, std::numeric_limits<float>::quiet_NaN());
    looper.set_level(1U, std::numeric_limits<float>::infinity());
    require(looper.parameters(0U).time_seconds == Glooper::kMinimumTimeSeconds &&
                looper.parameters(0U).playback_rate == Glooper::kMinimumPlaybackRate &&
                looper.parameters(1U).level == 1.0F,
            "nonfinite control updates should preserve the prior value");
}

void test_time_control_shortens_capture_without_resizing_storage() {
    Glooper looper(8000.0F, 1U);
    looper.set_time_seconds(0U, 0.25F);
    require(looper.capacity_frames() == 16000U &&
                looper.storage_bytes() == 128000U,
            "Time must retain the fixed two-second backing buffer");
    require(looper.record(0U), "short-time lane should begin capture");

    std::array<float, 128> block{};
    block.fill(0.125F);
    std::size_t remaining = 2000U;
    while (remaining > 0U) {
        const std::size_t count = std::min(remaining, block.size());
        looper.process(std::span<float>(block.data(), count), 1U);
        remaining -= count;
    }
    require(looper.state(0U) == GlooperLaneState::Playing &&
                looper.loop_frames(0U) == 2000U,
            "0.25 seconds should finalize at 2,000 frames at 8 kHz");
    require(looper.capacity_frames() == 16000U &&
                looper.storage_bytes() == 128000U,
            "short recording time must not shrink the allocated capacity");

    looper.set_level(0U, 1.0F);
    std::array<float, 2> playback{};
    looper.process(playback, 1U);
    require(std::abs(playback[0] - 0.125F) < 1.0e-6F &&
                std::abs(playback[1] - 0.125F) < 1.0e-6F,
            "the shortened capture should loop immediately after finalization");
}

void test_time_change_shortens_an_active_capture() {
    Glooper looper(8000.0F, 1U);
    require(looper.record(0U), "lane should begin with the default two-second cap");
    std::array<float, 128> block{};
    block.fill(0.25F);
    std::size_t remaining = 2400U;
    while (remaining > 0U) {
        const std::size_t count = std::min(remaining, block.size());
        looper.process(std::span<float>(block.data(), count), 1U);
        remaining -= count;
    }
    require(looper.state(0U) == GlooperLaneState::Recording,
            "default time should still permit a two-second capture");
    looper.set_time_seconds(0U, 0.25F);
    require(looper.state(0U) == GlooperLaneState::Playing &&
                looper.loop_frames(0U) == 2400U,
            "shortening Time below captured audio should finalize without copying");
}

void test_simultaneous_independent_lanes_with_different_rates() {
    Glooper looper(48000.0F, 1U);
    const std::array<float, 4> first{0.1F, 0.2F, 0.3F, 0.4F};
    const std::array<float, 4> second{-0.2F, -0.4F, -0.6F, -0.8F};
    capture(looper, 0U, first, 1U);
    capture(looper, 1U, second, 1U);
    looper.set_level(0U, 1.0F);
    looper.set_level(1U, 1.0F);
    looper.set_playback_rate(0U, 1.0F);
    looper.set_playback_rate(1U, 2.0F);
    require(looper.play(0U) && looper.play(1U),
            "both captured lanes should play simultaneously");

    std::array<float, 4> output{};
    looper.process(output, 1U);
    require(std::abs(output[0] - (first[0] + second[0])) < 1.0e-6F,
            "simultaneous playback should mix both lanes with dry input");
    require(std::abs(output[1] - (first[1] + second[2])) < 1.0e-6F,
            "lane rates should advance independently");
    require(std::abs(output[2] - (first[2] + second[0])) < 1.0e-6F,
            "the faster lane should wrap independently at its loop boundary");
    require(looper.loop_frames(0U) == first.size() &&
                looper.loop_frames(1U) == second.size(),
            "playing one lane must not change the other lane's length");

    looper.stop(1U);
    require(looper.state(0U) == GlooperLaneState::Playing &&
                looper.state(1U) == GlooperLaneState::Stopped,
            "transport changes should affect only the selected lane");
}

void test_reverse_plays_from_end_and_wraps() {
    Glooper looper(48000.0F, 1U);
    const std::array<float, 4> source{0.1F, 0.2F, 0.3F, 0.4F};
    capture(looper, 0U, source, 1U);
    looper.set_level(0U, 1.0F);
    looper.set_reverse(0U, true);
    require(looper.play(0U), "reverse lane should start");
    std::array<float, 5> output{};
    looper.process(output, 1U);
    const std::array<float, 5> expected{
        source[3], source[2], source[1], source[0], source[3]};
    for (std::size_t i = 0U; i < output.size(); ++i) {
        require(std::abs(output[i] - expected[i]) < 1.0e-6F,
                "reverse playback should traverse and wrap from the last frame");
    }
}

void test_freeze_finalizes_capture_and_prevents_overdub_mutation() {
    Glooper looper(48000.0F, 1U);
    require(looper.record(0U), "first lane should record");
    std::array<float, 4> initial{0.1F, 0.2F, 0.3F, 0.4F};
    looper.process(initial, 1U);
    looper.set_frozen(0U, true);
    require(looper.state(0U) == GlooperLaneState::Playing &&
                looper.loop_frames(0U) == initial.size(),
            "freezing during capture should finalize only the captured part");
    require(!looper.record(0U),
            "a frozen lane should reject replacement capture");

    looper.set_level(0U, 1.0F);
    looper.set_overdub(0U, true);
    require(looper.play(0U), "frozen lane should remain playable");
    std::array<float, 4> different{0.9F, 0.8F, 0.7F, 0.6F};
    looper.process(different, 1U);
    looper.stop(0U);
    require(looper.play(0U), "frozen loop should be replayable");
    std::array<float, 4> verify{};
    looper.process(verify, 1U);
    for (std::size_t i = 0U; i < verify.size(); ++i) {
        require(std::abs(verify[i] - initial[i]) < 1.0e-6F,
                "frozen lane must reject overdub writes while continuing playback");
    }
}

void test_stereo_isolation_and_immediate_dry_path() {
    Glooper looper(48000.0F, 2U);
    const std::array<float, 8> stereo{
        0.2F, -0.4F, 0.3F, -0.6F, 0.4F, -0.8F, 0.5F, -1.0F};
    capture(looper, 0U, stereo, 2U);
    looper.set_level(0U, 1.0F);
    require(looper.play(0U), "captured stereo lane should play");
    std::array<float, 8> output{0.01F, -0.02F, 0.03F, -0.04F,
                                0.05F, -0.06F, 0.07F, -0.08F};
    const auto dry = output;
    looper.process(output, 2U);
    for (std::size_t i = 0U; i < output.size(); ++i) {
        require(std::abs(output[i] - (dry[i] + stereo[i])) < 1.0e-6F,
                "stereo loop channels should remain isolated and dry is immediate");
    }
}

void test_maximum_duration_auto_finalizes() {
    Glooper looper(8000.0F, 1U);
    require(looper.capacity_frames() == 16000U,
            "capacity should represent two seconds at configured rate");
    require(looper.record(0U), "lane should begin maximum-length capture");
    std::array<float, 128> block{};
    block.fill(0.125F);
    std::size_t remaining = looper.capacity_frames();
    while (remaining > 0U) {
        const std::size_t count = std::min(remaining, block.size());
        looper.process(std::span<float>(block.data(), count), 1U);
        remaining -= count;
    }
    require(looper.loop_frames(0U) == looper.capacity_frames() &&
                looper.state(0U) == GlooperLaneState::Playing,
            "capture should stop at the fixed two-second capacity and play");
    require(looper.loop_frames(0U) <= looper.capacity_frames(),
            "the loop must never exceed allocated storage");
}

void test_clear_cancels_recording_without_exposing_stale_frames() {
    Glooper looper(48000.0F, 1U);
    require(looper.record(0U), "lane should begin capture before clear");
    std::array<float, 2> discarded{0.7F, 0.8F};
    looper.process(discarded, 1U);
    require(looper.state(0U) == GlooperLaneState::Recording &&
                looper.loop_frames(0U) == discarded.size(),
            "capture should have written frames before clear");
    require(looper.clear(0U), "clear should cancel an active recording");
    require(looper.state(0U) == GlooperLaneState::Empty &&
                looper.loop_frames(0U) == 0U && !looper.has_loop(0U),
            "clear should reset transport and logical loop length");
    require(!looper.play(0U), "cleared capture must not be playable");

    require(looper.record(0U), "cleared lane should be recordable again");
    std::array<float, 1> replacement{0.25F};
    looper.process(replacement, 1U);
    require(looper.stop_recording(0U), "replacement capture should finalize");
    looper.set_level(0U, 1.0F);
    require(looper.play(0U), "replacement capture should play");
    std::array<float, 1> output{};
    looper.process(output, 1U);
    require(std::abs(output[0] - 0.25F) < 1.0e-6F,
            "playback must use only the newly captured frame");
}

void test_one_frame_loop_wraps_for_fractional_and_maximum_rates() {
    Glooper looper(48000.0F, 1U);
    const std::array<float, 1> source{0.375F};
    capture(looper, 0U, source, 1U);
    looper.set_level(0U, 1.0F);
    looper.set_playback_rate(0U, Glooper::kMinimumPlaybackRate);
    require(looper.play(0U), "single-frame loop should play");
    std::array<float, 8> output{};
    looper.process(output, 1U);
    for (const float sample : output) {
        require(std::abs(sample - 0.375F) < 1.0e-6F,
                "fractional-rate single-frame loop should wrap to its only frame");
    }

    looper.set_playback_rate(0U, Glooper::kMaximumPlaybackRate);
    require(looper.play(0U), "single-frame loop should restart at maximum rate");
    output.fill(0.0F);
    looper.process(output, 1U);
    for (const float sample : output) {
        require(std::abs(sample - 0.375F) < 1.0e-6F,
                "maximum-rate single-frame loop should remain in bounds");
    }

    looper.set_reverse(0U, true);
    require(looper.play(0U), "reverse single-frame loop should play");
    output.fill(0.0F);
    looper.process(output, 1U);
    for (const float sample : output) {
        require(std::abs(sample - 0.375F) < 1.0e-6F,
                "reverse maximum-rate single-frame loop should wrap in bounds");
    }
}

void test_reset_is_deterministic_and_clears_loops() {
    Glooper looper(48000.0F, 1U);
    const std::array<float, 4> source{0.1F, 0.2F, 0.3F, 0.4F};
    capture(looper, 0U, source, 1U);
    looper.set_playback_rate(0U, 1.5F);
    looper.set_reverse(0U, true);
    looper.reset();
    require(!looper.has_loop(0U) && !looper.has_loop(1U) &&
                looper.state(0U) == GlooperLaneState::Empty,
            "reset should clear logical loops and transport");
    require(looper.parameters(0U).playback_rate == 1.5F &&
                looper.parameters(0U).reverse,
            "reset should retain user parameter values");
    capture(looper, 0U, source, 1U);
    looper.set_level(0U, 1.0F);
    require(looper.play(0U), "captured lane should play after reset");
    std::array<float, 4> output{};
    looper.process(output, 1U);
    const std::array<float, 4> expected{source[3], 0.15F, source[0], 0.25F};
    for (std::size_t i = 0U; i < output.size(); ++i) {
        require(std::isfinite(output[i]) &&
                    std::abs(output[i] - expected[i]) < 1.0e-6F,
                "reset and recapture should produce deterministic finite playback");
    }
}

void test_finite_recovery_invalid_layout_and_zero_fixed_latency() {
    Glooper looper(48000.0F, 2U);
    std::array<float, 4> malformed{0.1F, 0.2F, 0.3F, 0.4F};
    const auto original = malformed;
    looper.process(malformed, 1U);
    require(malformed == original,
            "mismatched channel layouts should leave audio untouched");
    std::array<float, 3> partial{0.1F, 0.2F, 0.3F};
    const auto partial_original = partial;
    looper.process(partial, 2U);
    require(partial == partial_original,
            "partial interleaved frames should be ignored");

    Glooper mono(48000.0F, 1U);
    require(mono.record(0U), "mono lane should begin capture");
    std::array<float, 4> damaged{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(), 0.25F, -0.5F};
    mono.process(damaged, 1U);
    require(std::all_of(damaged.begin(), damaged.end(), [](const float value) {
                return std::isfinite(value);
            }),
            "nonfinite input should be sanitized to finite dry output");
    require(mono.stop_recording(0U), "finite recovered capture should finalize");
    require(Glooper::fixed_latency_frames() == 0U,
            "capturing and playing must not add fixed audio-path latency");
}

void test_pitch_shift_controls_and_reported_latency() {
    Glooper looper(48000.0F, 2U);
    require(looper.pitch_shift_semitones() == 0.0F,
            "shared loop pitch should default to neutral");
    require(looper.algorithmic_latency_frames() == 0U,
            "neutral loop pitch should preserve the zero-latency path");

    looper.set_pitch_shift_semitones(24.0F);
    require(looper.pitch_shift_semitones() == 12.0F,
            "positive loop pitch should clamp to the project range");
    require(looper.algorithmic_latency_frames() ==
                Glooper::pitch_shift_algorithmic_latency_frames(),
            "active loop pitch should report the selected profile latency");
    looper.set_pitch_shift_semitones(-24.0F);
    require(looper.pitch_shift_semitones() == -12.0F,
            "negative loop pitch should clamp to the project range");
    looper.set_pitch_shift_semitones(std::numeric_limits<float>::quiet_NaN());
    require(looper.pitch_shift_semitones() == -12.0F,
            "a non-finite loop pitch should retain its previous value");
    looper.set_pitch_shift_semitones(0.0F);
    require(looper.algorithmic_latency_frames() == 0U,
            "returning to neutral should restore the zero-latency path");
    require(looper.memory_bytes() > sizeof(Glooper) + looper.storage_bytes(),
            "memory reporting should include the prepared pitch shifter");
}

void test_pitch_shift_changes_pitch_without_changing_loop_transport() {
    constexpr double kPi = 3.14159265358979323846;
    constexpr std::size_t kCapturedFrames = 48000U;
    constexpr std::size_t kAnalysisStart = 4096U;
    constexpr std::size_t kAnalysisFrames = 8192U;
    Glooper looper(48000.0F, 1U);
    std::vector<float> source(kCapturedFrames);
    double phase = 0.0;
    const double increment = 2.0 * kPi * 220.0 / 48000.0;
    for (float& sample : source) {
        sample = static_cast<float>(0.2 * std::sin(phase));
        phase += increment;
        if (phase >= 2.0 * kPi) phase -= 2.0 * kPi;
    }
    capture(looper, 0U, source, 1U);
    looper.set_level(0U, 1.0F);
    looper.set_pitch_shift_semitones(12.0F);
    require(looper.play(0U), "captured lane should play with active pitch shift");
    require(looper.loop_frames(0U) == kCapturedFrames &&
                looper.parameters(0U).playback_rate == 1.0F,
            "pitch adjustment must not alter captured duration or playback rate");

    std::vector<float> output(kAnalysisStart + kAnalysisFrames);
    std::array<float, 128> block{};
    std::size_t rendered = 0U;
    while (rendered < output.size()) {
        const std::size_t frames = std::min(
            block.size(), output.size() - rendered);
        std::fill_n(block.begin(), frames, 0.0F);
        looper.process(std::span<float>(block.data(), frames), 1U);
        std::copy_n(block.data(), frames, output.data() + rendered);
        rendered += frames;
    }

    std::size_t upward_zero_crossings = 0U;
    const std::size_t analysis_end = kAnalysisStart + kAnalysisFrames;
    for (std::size_t index = kAnalysisStart + 1U;
         index < analysis_end; ++index) {
        if (output[index - 1U] <= 0.0F && output[index] > 0.0F) {
            ++upward_zero_crossings;
        }
    }
    const float measured_hz = static_cast<float>(upward_zero_crossings) *
        48000.0F / static_cast<float>(kAnalysisFrames);
    require(measured_hz > 400.0F && measured_hz < 480.0F,
            "+12 semitones should raise the loop tone from 220 Hz to about 440 Hz");
    require(looper.loop_frames(0U) == kCapturedFrames,
            "pitch shifting must preserve loop frame count after playback");

    looper.set_pitch_shift_semitones(-12.0F);
    require(looper.play(0U), "captured lane should restart at negative pitch");
    rendered = 0U;
    while (rendered < output.size()) {
        const std::size_t frames = std::min(
            block.size(), output.size() - rendered);
        std::fill_n(block.begin(), frames, 0.0F);
        looper.process(std::span<float>(block.data(), frames), 1U);
        std::copy_n(block.data(), frames, output.data() + rendered);
        rendered += frames;
    }
    upward_zero_crossings = 0U;
    for (std::size_t index = kAnalysisStart + 1U;
         index < analysis_end; ++index) {
        if (output[index - 1U] <= 0.0F && output[index] > 0.0F) {
            ++upward_zero_crossings;
        }
    }
    const float lowered_hz = static_cast<float>(upward_zero_crossings) *
        48000.0F / static_cast<float>(kAnalysisFrames);
    require(lowered_hz > 90.0F && lowered_hz < 130.0F,
            "-12 semitones should lower the loop tone from 220 Hz to about 110 Hz");
    require(looper.loop_frames(0U) == kCapturedFrames &&
                looper.parameters(0U).playback_rate == 1.0F,
            "negative pitch shift must also preserve loop duration and playback rate");
}

void test_process_does_not_allocate() {
    Glooper looper(48000.0F, 2U);
    const std::array<float, 8> source{
        0.1F, -0.1F, 0.2F, -0.2F, 0.3F, -0.3F, 0.4F, -0.4F};
    capture(looper, 0U, source, 2U);
    require(looper.play(0U), "loop should play for no-allocation check");
    std::array<float, 64> output{};
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    looper.process(output, 2U);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "process() must not allocate");

    looper.set_pitch_shift_semitones(-7.0F);
    require(looper.play(0U), "loop should restart for active pitch allocation check");
    std::array<float, 256> shifted_output{};
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    looper.process(shifted_output, 2U);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "active pitch process() must not allocate");
}

}  // namespace

void* operator new(const std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_bounds_and_fixed_memory();
        test_time_control_shortens_capture_without_resizing_storage();
        test_time_change_shortens_an_active_capture();
        test_simultaneous_independent_lanes_with_different_rates();
        test_reverse_plays_from_end_and_wraps();
        test_freeze_finalizes_capture_and_prevents_overdub_mutation();
        test_stereo_isolation_and_immediate_dry_path();
        test_maximum_duration_auto_finalizes();
        test_clear_cancels_recording_without_exposing_stale_frames();
        test_one_frame_loop_wraps_for_fractional_and_maximum_rates();
        test_reset_is_deterministic_and_clears_loops();
        test_finite_recovery_invalid_layout_and_zero_fixed_latency();
        test_pitch_shift_controls_and_reported_latency();
        test_pitch_shift_changes_pitch_without_changing_loop_transport();
        test_process_does_not_allocate();
        std::fprintf(stdout, "All TabletFX Glooper-inspired tests passed.\n");
        return 0;
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::fprintf(stderr, "Glooper test failure: %s\n", error.what());
        return 1;
    }
}
