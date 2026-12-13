#include "tabletfx/effects/looper.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <utility>
#include <vector>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

void record(tabletfx::Looper& looper, std::span<const float> samples,
            std::uint16_t channels) {
    require(looper.record(), "record command should start recording");
    std::array<float, 64> block{};
    std::size_t offset = 0U;
    while (offset < samples.size()) {
        const std::size_t count = std::min(block.size(), samples.size() - offset);
        std::copy_n(samples.data() + offset, count, block.data());
        looper.process(std::span<float>(block.data(), count), channels);
        offset += count;
    }
    looper.stop();
}

float loop_pattern(std::size_t frame, std::size_t channel) {
    const float value = static_cast<float>((frame % 13U) + 1U) * 0.01F;
    return channel == 0U ? value : -value;
}

void configure_short_quantization(tabletfx::Looper& looper);

void record_pattern(tabletfx::Looper& looper, std::size_t frames,
                    std::uint16_t channels) {
    require(looper.record(), "pattern recording should start");
    std::array<float, 128> block{};
    const std::size_t frames_per_block = block.size() / channels;
    for (std::size_t offset = 0U; offset < frames;) {
        const std::size_t count =
            std::min(frames_per_block, frames - offset);
        for (std::size_t frame = 0U; frame < count; ++frame) {
            for (std::size_t channel = 0U; channel < channels; ++channel) {
                block[frame * channels + channel] =
                    loop_pattern(offset + frame, channel);
            }
        }
        looper.process(std::span<float>(block.data(), count * channels),
                       channels);
        offset += count;
    }
    looper.stop();
}

std::size_t finish_pending_double(tabletfx::Looper& looper,
                                  std::uint16_t channels) {
    std::array<float, 256U> block{};
    const std::size_t samples_per_block = 128U * channels;
    std::size_t callbacks = 0U;
    while (looper.double_pending() && callbacks < 64U) {
        block.fill(0.0F);
        looper.process(std::span<float>(block.data(), samples_per_block),
                       channels);
        ++callbacks;
    }
    require(!looper.double_pending(),
            "stopped Double should complete within the fixed callback bound");
    return callbacks;
}

void test_identity_bounds_and_constructor_validation() {
    tabletfx::Looper stereo;
    require(stereo.id() == "phrase-looper", "looper ID must be stable");
    require(stereo.channels() == 2U, "default looper must be stereo");
    require(stereo.loop_frames() == 0U, "new looper must be empty");
    require(stereo.memory_bytes() <= 3'100'000U,
            "48 kHz stereo looper must remain near the 3.1 MB storage budget");
    require(tabletfx::Looper::maximum_frames() == 192'000U,
            "fixed capacity must equal four seconds at 48 kHz");

    bool rejected = false;
    try {
        tabletfx::Looper invalid(3U);
    } catch (const std::invalid_argument&) {
        rejected = true;
    }
    require(rejected, "unsupported channel count must be rejected");
}

void test_saved_loop_load_snapshot_and_state_guards() {
    tabletfx::Looper looper(2U);
    constexpr std::array<float, 8U> original{
        0.125F, -0.25F, 0.5F, -0.75F,
        1.0F, -1.25F, 1.5F, -1.75F};
    constexpr std::array<float, 4U> replacement{
        0.25F, -0.5F, 0.75F, -1.0F};

    require(looper.load_loop_samples(original),
            "a valid saved stereo loop should load while stopped");
    require(looper.loop_frames() == 4U,
            "loaded loop should retain its exact frame count");

    std::array<float, 8U> snapshot{};
    require(looper.copy_loop_samples(snapshot) == original.size(),
            "a stopped loaded loop should copy to a host snapshot");
    require(snapshot == original,
            "saved loop snapshot should preserve interleaved samples");

    require(!looper.load_loop_samples(std::span<const float>(replacement.data(), 3U)),
            "partial channel frames should be rejected");
    require(looper.loop_frames() == 4U,
            "invalid load must leave the existing loop untouched");

    require(looper.play(), "loaded loop should be playable");
    require(looper.copy_loop_samples(snapshot) == 0U,
            "snapshot must be rejected while the loop is playing");
    require(!looper.load_loop_samples(replacement),
            "replacement must be rejected while the loop is playing");
    looper.stop();

    require(looper.load_loop_samples(replacement),
            "valid replacement should load after stop");
    require(looper.loop_frames() == 2U && looper.can_undo(),
            "loading should keep the previous nonempty loop undoable");
    require(looper.undo() && looper.loop_frames() == 4U,
            "undo should restore the prior loop after loading a slot");

    std::vector<float> too_long(tabletfx::Looper::kMaximumFrames * 2U + 2U);
    require(!looper.load_loop_samples(too_long),
            "loop files larger than fixed DSP capacity must be rejected");
    require(looper.loop_frames() == 4U,
            "over-capacity load must leave the current loop untouched");
}

void test_saved_loop_file_layers_playback_limits_and_allocation_safety() {
    tabletfx::Looper looper(2U);
    constexpr std::array<float, 8U> first_layer{
        0.25F, -0.25F, 0.5F, -0.5F, 0.75F, -0.75F, 1.0F, -1.0F};
    constexpr std::array<float, 8U> second_layer{
        0.5F, -0.5F, 0.25F, -0.25F, 1.0F, -1.0F, 0.75F, -0.75F};
    constexpr float two_layer_gain = 0.7071067811865475F;
    const std::size_t empty_memory = looper.memory_bytes();

    require(looper.load_saved_loop_file_layer(1U, first_layer, 2U, 48000U),
            "a valid saved loop file should stage while stopped");
    require(looper.saved_loop_file_layer_count() == 1U &&
                looper.saved_loop_file_layer_loaded(1U) &&
                !looper.saved_loop_files_playing(),
            "staged layers should remain stopped until Play");
    require(looper.saved_loop_file_layer_frames(1U) == 4U &&
                looper.memory_bytes() >= empty_memory +
                    first_layer.size() * sizeof(float),
            "staged layer duration and sample memory should be accounted");
    require(!looper.load_saved_loop_file_layer(1U, second_layer, 2U, 48000U),
            "a slot already staged must not be silently replaced");
    require(!looper.load_saved_loop_file_layer(2U, first_layer, 1U, 48000U),
            "saved layer channel layout must match the looper");
    require(!looper.load_saved_loop_file_layer(2U, first_layer, 2U, 44100U),
            "saved layer sample rate must match the looper");

    require(looper.play(), "Play should start saved-file playback without a base loop");
    require(looper.state() == tabletfx::LooperState::Playing &&
                looper.saved_loop_files_playing(),
            "layer-only playback should have an observable Playing state");
    std::array<float, 8U> output{};
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    looper.process(output, 2U);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "mixing a saved file layer must not allocate in process()");
    require(output == first_layer,
            "one saved layer should use unity gain and repeat through the output");
    require(!looper.remove_saved_loop_file_layer(1U),
            "a loaded file cannot be removed during playback");

    looper.stop();
    require(looper.state() == tabletfx::LooperState::Stopped &&
                !looper.saved_loop_files_playing(),
            "Stop should stop layer-only playback");

    constexpr std::array<float, 8U> recorded_base{
        -0.05F, 0.06F, 0.07F, -0.08F,
        0.09F, -0.10F, -0.11F, 0.12F};
    record(looper, recorded_base, 2U);
    require(looper.play(), "Play should start the base loop with staged files");
    output.fill(0.0F);
    looper.process(output, 2U);
    for (std::size_t sample = 0U; sample < output.size(); ++sample) {
        require(std::abs(output[sample] -
                         (recorded_base[sample] + first_layer[sample])) < 1.0e-6F,
                "saved accompaniment should mix additively with the base loop");
    }
    looper.stop();
    require(looper.clear(), "base loop should clear independently of staged files");

    require(looper.load_saved_loop_file_layer(2U, second_layer, 2U, 48000U),
            "a second saved layer should stage after transport stops");
    require(looper.saved_loop_file_layer_count() == 2U,
            "two file layers should be available for simultaneous playback");
    require(looper.play(), "Play should start both saved-file layers together");
    output.fill(0.0F);
    looper.process(output, 2U);
    const std::array<float, 8U> expected{
        0.75F * two_layer_gain, -0.75F * two_layer_gain,
        0.75F * two_layer_gain, -0.75F * two_layer_gain,
        1.75F * two_layer_gain, -1.75F * two_layer_gain,
        1.75F * two_layer_gain, -1.75F * two_layer_gain};
    for (std::size_t sample = 0U; sample < output.size(); ++sample) {
        require(std::abs(output[sample] - expected[sample]) < 1.0e-6F,
                "simultaneous layers should use equal-power normalized mixing");
    }
    looper.stop();

    require(looper.remove_saved_loop_file_layer(1U) &&
                looper.remove_saved_loop_file_layer(2U),
            "stopped layers should be removable");
    constexpr std::array<float, 2U> short_layer{0.125F, -0.125F};
    for (std::size_t slot = 1U;
         slot <= tabletfx::Looper::kMaximumSavedLoopFileLayers; ++slot) {
        require(looper.load_saved_loop_file_layer(slot, short_layer, 2U, 48000U),
                "each of the four bounded layer positions should accept a file");
    }
    require(looper.saved_loop_file_layer_count() == 4U &&
                !looper.load_saved_loop_file_layer(5U, short_layer, 2U, 48000U),
            "a fifth simultaneous file layer must be rejected");
    for (std::size_t slot = 1U;
         slot <= tabletfx::Looper::kMaximumSavedLoopFileLayers; ++slot) {
        require(looper.remove_saved_loop_file_layer(slot),
                "all staged layers should be removable after stopping");
    }

    require(looper.begin_saved_loop_file_layer(8U, 2U, 2U, 48000U),
            "incremental transfer should reserve one bounded layer buffer");
    float* destination = looper.saved_loop_file_layer_write_buffer(8U);
    require(destination != nullptr, "incremental layer buffer should be exposed");
    destination[0] = 0.25F;
    destination[1] = -0.25F;
    require(looper.advance_saved_loop_file_layer(8U, 2U),
            "partial layer writes should advance safely");
    require(!looper.finish_saved_loop_file_layer(8U),
            "an incomplete file transfer must not become playable");
    destination[2] = 0.5F;
    destination[3] = -0.5F;
    require(looper.advance_saved_loop_file_layer(8U, 2U) &&
                looper.finish_saved_loop_file_layer(8U) &&
                looper.saved_loop_file_layer_loaded(8U),
            "a complete incremental transfer should become a playable layer");
    require(looper.remove_saved_loop_file_layer(8U),
            "completed incremental layer should be removable");

    std::vector<float> rejected_owned_samples{0.5F, -0.5F};
    require(!looper.adopt_saved_loop_file_layer(
                0U, std::move(rejected_owned_samples), 2U, 48000U) &&
                rejected_owned_samples.size() == 2U,
            "an invalid slot must reject adoption without consuming the source buffer");
    std::vector<float> adopted_samples{
        std::numeric_limits<float>::quiet_NaN(), 0.25F, 20.0F, -20.0F};
    require(looper.adopt_saved_loop_file_layer(
                8U, std::move(adopted_samples), 2U, 48000U),
            "a valid decoded host buffer should transfer into a layer");
    require(looper.play(), "the adopted host layer should play after staging");
    std::array<float, 4U> adopted_output{};
    looper.process(adopted_output, 2U);
    const std::array<float, 4U> bounded_adopted_output{
        0.0F, 0.25F, tabletfx::Looper::kSafetyCeiling,
        -tabletfx::Looper::kSafetyCeiling};
    require(adopted_output == bounded_adopted_output,
            "adopted samples should be sanitized in place before playback");
    looper.stop();
    require(looper.remove_saved_loop_file_layer(8U),
            "the adopted host layer should be removable while stopped");
}

void test_mono_stereo_record_play_and_layout_guard() {
    tabletfx::Looper mono(1U);
    constexpr std::array<float, 4> source{0.125F, -0.25F, 0.5F, -0.75F};
    record(mono, source, 1U);
    require(mono.loop_frames() == source.size(), "recorded frame count is wrong");

    std::array<float, 4> output{};
    require(mono.play(), "nonempty loop should start playback");
    mono.process(output, 1U);
    for (std::size_t i = 0U; i < output.size(); ++i) {
        require(std::abs(output[i] - source[i]) < 1.0e-7F,
                "playback must reproduce the recorded mono samples");
    }

    std::array<float, 4> wrong_layout{0.1F, 0.2F, 0.3F, 0.4F};
    const auto before = wrong_layout;
    mono.process(wrong_layout, 2U);
    require(wrong_layout == before, "mismatched layout must not modify audio");

    std::array<float, 3> partial_frame{0.1F, 0.2F, 0.3F};
    const auto partial_before = partial_frame;
    tabletfx::Looper stereo(2U);
    stereo.process(partial_frame, 2U);
    require(partial_frame == partial_before,
            "partial interleaved frame must be ignored");
}

void test_stereo_isolation_and_dry_passthrough() {
    tabletfx::Looper stereo(2U);
    constexpr std::array<float, 8> source{
        0.1F, -0.1F, 0.2F, -0.2F, 0.3F, -0.3F, 0.4F, -0.4F};
    record(stereo, source, 2U);

    std::array<float, 8> output{};
    require(stereo.play(), "stereo loop should start");
    stereo.process(output, 2U);
    for (std::size_t i = 0U; i < output.size(); ++i) {
        require(std::abs(output[i] - source[i]) < 1.0e-7F,
                "stereo playback must preserve channel samples");
    }

    stereo.stop();
    std::array<float, 4> dry{0.11F, -0.22F, 0.33F, -0.44F};
    const auto expected = dry;
    stereo.process(dry, 2U);
    require(dry == expected, "stopped looper must pass audio through unchanged");
}

void test_reverse_and_half_speed_interpolation() {
    tabletfx::Looper reverse(1U);
    constexpr std::array<float, 4> source{0.1F, 0.2F, 0.3F, 0.4F};
    record(reverse, source, 1U);
    reverse.set_reverse(true);
    require(reverse.play(), "reverse loop should start");
    std::array<float, 4> reversed{};
    reverse.process(reversed, 1U);
    constexpr std::array<float, 4> expected_reverse{0.4F, 0.3F, 0.2F, 0.1F};
    for (std::size_t i = 0U; i < reversed.size(); ++i) {
        require(std::abs(reversed[i] - expected_reverse[i]) < 1.0e-6F,
                "reverse playback must start at the end and walk backward");
    }

    tabletfx::Looper half(1U);
    record(half, source, 1U);
    half.set_half_speed(true);
    require(half.play(), "half-speed loop should start");
    std::array<float, 4> slowed{};
    half.process(slowed, 1U);
    constexpr std::array<float, 4> expected_half{0.1F, 0.15F, 0.2F, 0.25F};
    for (std::size_t i = 0U; i < slowed.size(); ++i) {
        require(std::abs(slowed[i] - expected_half[i]) < 1.0e-6F,
                "half-speed playback must interpolate between source frames");
    }
}

void test_double_speed_playback_and_capture_defaults() {
    using tabletfx::Looper;

    constexpr std::array<float, 4U> source{0.1F, 0.2F, 0.3F, 0.4F};
    Looper normal(1U);
    require(!normal.half_speed() && !normal.double_speed(),
            "Phrase Looper playback speed must default to normal");

    Looper forward(1U);
    record(forward, source, 1U);
    forward.set_double_speed(true);
    require(forward.double_speed() && !forward.half_speed(),
            "2x speed must be distinct from Half Time");
    require(forward.play(), "2x forward loop should start playback");
    const std::size_t forward_memory_bytes = forward.memory_bytes();
    std::array<float, 4U> forward_output{};
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    forward.process(forward_output, 1U);
    count_allocations.store(false, std::memory_order_release);
    constexpr std::array<float, 4U> expected_forward{0.1F, 0.3F, 0.1F, 0.3F};
    for (std::size_t frame = 0U; frame < expected_forward.size(); ++frame) {
        require(std::abs(forward_output[frame] - expected_forward[frame]) <
                    1.0e-6F,
                "2x playback should advance by two source frames and wrap");
    }
    require(allocation_count.load(std::memory_order_relaxed) == 0U &&
                forward.memory_bytes() == forward_memory_bytes,
            "2x playback must not allocate or add loop storage");

    Looper reverse(1U);
    record(reverse, source, 1U);
    reverse.set_reverse(true);
    reverse.set_double_speed(true);
    require(reverse.play(), "2x reverse loop should start playback");
    std::array<float, 4U> reverse_output{};
    reverse.process(reverse_output, 1U);
    constexpr std::array<float, 4U> expected_reverse{0.4F, 0.2F, 0.4F, 0.2F};
    for (std::size_t frame = 0U; frame < expected_reverse.size(); ++frame) {
        require(std::abs(reverse_output[frame] - expected_reverse[frame]) <
                    1.0e-6F,
                "2x reverse playback should advance by two source frames and wrap");
    }

    Looper one_shot(1U);
    record(one_shot, source, 1U);
    one_shot.set_double_speed(true);
    require(one_shot.play_once(), "2x loop should start one-shot playback");
    std::array<float, 5U> one_shot_output{};
    one_shot.process(one_shot_output, 1U);
    constexpr std::array<float, 5U> expected_one_shot{0.1F, 0.3F, 0.0F, 0.0F, 0.0F};
    require(one_shot_output == expected_one_shot &&
                one_shot.state() == tabletfx::LooperState::Stopped,
            "2x one-shot should visit alternate frames and stop at one loop boundary");

    Looper double_capture(1U);
    double_capture.set_double_speed(true);
    record(double_capture, source, 1U);
    require(double_capture.loop_frames() == source.size() &&
                double_capture.double_speed(),
            "2x playback mode must record every input frame at normal capture rate");

    double_capture.set_half_speed(true);
    require(double_capture.half_speed() && !double_capture.double_speed(),
            "selecting Half Time must clear the mutually exclusive 2x mode");
    double_capture.set_double_speed(true);
    require(double_capture.double_speed() && !double_capture.half_speed(),
            "selecting 2x must clear the mutually exclusive Half Time mode");
}

void test_playback_level_range_and_loop_return_only() {
    tabletfx::Looper mono(1U);
    require(mono.playback_level_db() == 0.0F,
            "Phrase Looper playback level must default to unity");

    constexpr std::array<float, 4> source{0.4F, -0.2F, 0.1F, -0.3F};
    record(mono, source, 1U);
    mono.set_playback_level_db(-6.0206F);
    require(std::abs(mono.playback_level_db() + 6.0206F) < 1.0e-5F,
            "playback level must retain a valid dB setting");
    require(mono.play(), "nonempty loop should play at the selected level");
    std::array<float, 4> output{0.05F, -0.04F, 0.03F, -0.02F};
    constexpr std::array<float, 4> dry{0.05F, -0.04F, 0.03F, -0.02F};
    mono.process(output, 1U);
    for (std::size_t frame = 0U; frame < output.size(); ++frame) {
        const float expected = dry[frame] + source[frame] * 0.5F;
        require(std::abs(output[frame] - expected) < 2.0e-5F,
                "playback level must scale only the loop return");
    }

    mono.set_playback_level_db(-100.0F);
    require(mono.playback_level_db() == -50.0F,
            "playback level must clamp to the documented lower bound");
    mono.set_playback_level_db(1.0F);
    require(mono.playback_level_db() == 0.0F,
            "playback level must clamp to the unity upper bound");
    mono.set_playback_level_db(std::numeric_limits<float>::quiet_NaN());
    require(mono.playback_level_db() == 0.0F,
            "non-finite playback level must return to the project default");

    tabletfx::Looper overdub(1U);
    constexpr std::array<float, 1> overdub_source{0.4F};
    record(overdub, overdub_source, 1U);
    overdub.set_playback_level_db(-6.0206F);
    require(overdub.overdub(), "stopped nonempty loop should enter overdub");
    std::array<float, 1> incoming{0.1F};
    overdub.process(incoming, 1U);
    require(std::abs(incoming[0] - 0.3F) < 2.0e-5F,
            "overdub monitoring must attenuate only the existing loop return");
    overdub.stop();
    require(overdub.play(), "overdubbed loop should remain playable");
    std::array<float, 1> played{};
    overdub.process(played, 1U);
    require(std::abs(played[0] - 0.25F) < 2.0e-5F,
            "playback level must not alter the samples stored by overdub");

    tabletfx::Looper allocation_free(1U);
    record(allocation_free, source, 1U);
    allocation_free.set_playback_level_db(-50.0F);
    require(allocation_free.play(), "minimum-level loop should start");
    std::array<float, 4> allocation_block{};
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    allocation_free.process(allocation_block, 1U);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "playback level processing must not allocate");
}

void test_project_phrase_looper_cut_filters() {
    tabletfx::Looper defaults(1U);
    require(defaults.low_cut_hz() == 0.0F &&
                defaults.high_cut_hz() == 0.0F,
            "Phrase Looper HP/LP must default Off");
    const std::size_t memory_before = defaults.memory_bytes();
    defaults.set_low_cut_hz(900.0F);
    defaults.set_high_cut_hz(8000.0F);
    require(defaults.low_cut_hz() == 900.0F &&
                defaults.high_cut_hz() == 8000.0F,
            "project-authored loop-return cutoffs must retain valid values");
    require(defaults.memory_bytes() == memory_before,
            "HP/LP controls must not add audio storage");

    defaults.set_quantization_sample_rate(8000.0);
    defaults.set_low_cut_hz(20000.0F);
    defaults.set_high_cut_hz(20000.0F);
    require(defaults.maximum_cutoff_hz() == 3600.0F &&
                defaults.low_cut_hz() == 3600.0F &&
                defaults.high_cut_hz() == 3600.0F,
            "cutoffs must clamp below Nyquist at the active sample rate");
    defaults.set_low_cut_hz(std::numeric_limits<float>::quiet_NaN());
    defaults.set_high_cut_hz(-10.0F);
    require(defaults.low_cut_hz() == 0.0F &&
                defaults.high_cut_hz() == 0.0F,
            "non-finite and below-Off cutoff values must select Off");

    const auto playback_rms = [](const float frequency_hz,
                                 const bool high_pass,
                                 const bool low_pass) {
        constexpr std::size_t kFrames = 8192U;
        constexpr float kSampleRate = 48000.0F;
        tabletfx::Looper looper(1U);
        looper.set_quantization_sample_rate(kSampleRate);
        std::vector<float> source(kFrames);
        constexpr float kTwoPi = 6.2831853071795864769F;
        for (std::size_t frame = 0U; frame < kFrames; ++frame) {
            source[frame] = 0.5F * std::sin(
                kTwoPi * frequency_hz * static_cast<float>(frame) /
                kSampleRate);
        }
        record(looper, source, 1U);
        if (high_pass) looper.set_low_cut_hz(1000.0F);
        if (low_pass) looper.set_high_cut_hz(1000.0F);
        require(looper.play(), "filtered test loop should start playback");
        std::vector<float> output(kFrames, 0.0F);
        looper.process(output, 1U);
        double sum_squares = 0.0;
        constexpr std::size_t kSettlingFrames = 2048U;
        for (std::size_t frame = kSettlingFrames; frame < kFrames; ++frame) {
            const double sample = output[frame];
            sum_squares += sample * sample;
        }
        const std::size_t measured_frames = kFrames - kSettlingFrames;
        return static_cast<float>(std::sqrt(
            sum_squares / static_cast<double>(measured_frames)));
    };

    const float high_pass_low_frequency = playback_rms(80.0F, true, false);
    const float high_pass_high_frequency = playback_rms(5000.0F, true, false);
    require(high_pass_low_frequency < 0.12F &&
                high_pass_high_frequency > 0.30F,
            "High Pass must reduce low frequencies in the loop return");

    const float low_pass_low_frequency = playback_rms(100.0F, false, true);
    const float low_pass_high_frequency = playback_rms(6000.0F, false, true);
    require(low_pass_low_frequency > 0.30F &&
                low_pass_high_frequency < 0.20F,
            "Low Pass must reduce high frequencies in the loop return");

    tabletfx::Looper allocation_free(2U);
    constexpr std::array<float, 8> stereo_source{
        0.2F, -0.2F, 0.4F, -0.4F, 0.3F, -0.3F, 0.1F, -0.1F};
    record(allocation_free, stereo_source, 2U);
    allocation_free.set_low_cut_hz(120.0F);
    allocation_free.set_high_cut_hz(8000.0F);
    require(allocation_free.play(), "stereo filtered loop should start");
    std::array<float, 128> block{};
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    allocation_free.process(block, 2U);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "Phrase Looper HP/LP processing must not allocate");
}

void test_play_once_forward_reverse_and_dry_passthrough() {
    constexpr std::array<float, 4> source{0.1F, 0.2F, 0.3F, 0.4F};
    constexpr std::array<float, 7> input{
        0.01F, -0.02F, 0.03F, -0.04F, 0.05F, -0.06F, 0.07F};

    tabletfx::Looper forward(1U);
    record(forward, source, 1U);
    require(forward.play_once(), "nonempty loop should start one-shot playback");
    require(forward.state() == tabletfx::LooperState::Playing &&
                forward.one_shot(),
            "Play Once should enter playback with one-shot mode enabled");
    std::array<float, input.size()> forward_output = input;
    forward.process(forward_output, 1U);
    for (std::size_t frame = 0U; frame < source.size(); ++frame) {
        require(std::abs(forward_output[frame] - (input[frame] + source[frame])) <
                    1.0e-7F,
                "forward Play Once should add each loop sample exactly once");
    }
    for (std::size_t frame = source.size(); frame < input.size(); ++frame) {
        require(forward_output[frame] == input[frame],
                "input after the forward one-shot boundary must pass through dry");
    }
    require(forward.state() == tabletfx::LooperState::Stopped &&
                !forward.one_shot(),
            "forward Play Once should stop and clear its one-shot mode at wrap");

    std::array<float, 6> cyclic_input{0.01F, 0.02F, 0.03F,
                                     0.04F, 0.05F, 0.06F};
    const auto cyclic_dry = cyclic_input;
    require(forward.play(), "ordinary Play should restart the retained loop");
    require(!forward.one_shot(), "ordinary Play must clear one-shot mode");
    forward.process(cyclic_input, 1U);
    for (std::size_t frame = 0U; frame < cyclic_input.size(); ++frame) {
        require(std::abs(cyclic_input[frame] -
                         (cyclic_dry[frame] + source[frame % source.size()])) <
                    1.0e-7F,
                "ordinary Play must continue wrapping cyclically");
    }
    require(forward.state() == tabletfx::LooperState::Playing,
            "ordinary cyclic Play should remain playing after a wrap");

    tabletfx::Looper reverse(1U);
    record(reverse, source, 1U);
    reverse.set_reverse(true);
    require(reverse.play_once(), "reverse loop should start one-shot playback");
    std::array<float, input.size()> reverse_output = input;
    reverse.process(reverse_output, 1U);
    for (std::size_t frame = 0U; frame < source.size(); ++frame) {
        require(std::abs(reverse_output[frame] -
                         (input[frame] + source[source.size() - 1U - frame])) <
                    1.0e-7F,
                "reverse Play Once should start at the end and reach the start");
    }
    for (std::size_t frame = source.size(); frame < input.size(); ++frame) {
        require(reverse_output[frame] == input[frame],
                "input after the reverse one-shot boundary must pass through dry");
    }
    require(reverse.state() == tabletfx::LooperState::Stopped &&
                !reverse.one_shot(),
            "reverse Play Once should stop and clear its one-shot mode at wrap");
}

void test_play_once_half_speed_and_callback_splits() {
    constexpr std::array<float, 4> source{0.1F, 0.2F, 0.3F, 0.4F};

    tabletfx::Looper forward_half(1U);
    record(forward_half, source, 1U);
    forward_half.set_half_speed(true);
    require(forward_half.play_once(),
            "half-speed loop should start one-shot playback");
    std::array<float, 10> forward_output{};
    forward_half.process(forward_output, 1U);
    constexpr std::array<float, 8> expected_forward_half{
        0.1F, 0.15F, 0.2F, 0.25F, 0.3F, 0.35F, 0.4F, 0.25F};
    for (std::size_t frame = 0U; frame < expected_forward_half.size(); ++frame) {
        require(std::abs(forward_output[frame] - expected_forward_half[frame]) <
                    1.0e-6F,
                "forward half-speed Play Once should retain interpolation");
    }
    require(forward_output[8] == 0.0F && forward_output[9] == 0.0F &&
                forward_half.state() == tabletfx::LooperState::Stopped,
            "forward half-speed Play Once should pass input dry after wrap");

    tabletfx::Looper reverse_half(1U);
    record(reverse_half, source, 1U);
    reverse_half.set_reverse(true);
    reverse_half.set_half_speed(true);
    require(reverse_half.play_once(),
            "reverse half-speed loop should start one-shot playback");
    std::array<float, 10> reverse_output{};
    reverse_half.process(reverse_output, 1U);
    constexpr std::array<float, 7> expected_reverse_half{
        0.4F, 0.35F, 0.3F, 0.25F, 0.2F, 0.15F, 0.1F};
    for (std::size_t frame = 0U; frame < expected_reverse_half.size(); ++frame) {
        require(std::abs(reverse_output[frame] - expected_reverse_half[frame]) <
                    1.0e-6F,
                "reverse half-speed Play Once should use current interpolation and wrap");
    }
    require(reverse_output[7] == 0.0F && reverse_output[8] == 0.0F &&
                reverse_output[9] == 0.0F &&
                reverse_half.state() == tabletfx::LooperState::Stopped,
            "reverse half-speed Play Once should pass input dry after wrap");

    const auto check_split_equivalence = [&](bool reverse, bool half_speed) {
        tabletfx::Looper whole(1U);
        tabletfx::Looper split(1U);
        record(whole, source, 1U);
        record(split, source, 1U);
        whole.set_reverse(reverse);
        split.set_reverse(reverse);
        whole.set_half_speed(half_speed);
        split.set_half_speed(half_speed);
        require(whole.play_once() && split.play_once(),
                "split and whole-buffer fixtures should start one-shot playback");

        std::array<float, 12> whole_output{};
        std::array<float, 12> split_output{};
        whole.process(whole_output, 1U);
        split.process(std::span<float>(split_output.data(), 3U), 1U);
        split.process(std::span<float>(split_output.data() + 3U, 3U), 1U);
        split.process(std::span<float>(split_output.data() + 6U, 3U), 1U);
        split.process(std::span<float>(split_output.data() + 9U, 3U), 1U);
        require(split_output == whole_output,
                "one-shot audio and wrap point must not depend on callback splits");
        require(split.state() == whole.state() &&
                    split.one_shot() == whole.one_shot(),
                "one-shot transport state must not depend on callback splits");
    };
    check_split_equivalence(false, false);
    check_split_equivalence(true, true);
}

void test_play_once_process_does_not_allocate() {
    tabletfx::Looper looper(1U);
    constexpr std::array<float, 4> source{0.1F, 0.2F, 0.3F, 0.4F};
    record(looper, source, 1U);
    require(looper.play_once(), "allocation fixture should start one-shot playback");

    std::array<float, 16> block{};
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    looper.process(block, 1U);
    count_allocations.store(false, std::memory_order_release);

    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "one-shot process and wrap must not allocate");
    require(looper.state() == tabletfx::LooperState::Stopped,
            "allocation fixture should finish one-shot playback");
}

void test_single_play_finishes_each_supported_transport_state() {
    using tabletfx::Looper;
    using tabletfx::LooperState;

    constexpr std::array<float, 4U> source{0.1F, 0.2F, 0.3F, 0.4F};

    Looper stopped(1U);
    record(stopped, source, 1U);
    const std::size_t stopped_memory = stopped.memory_bytes();
    require(stopped.single_play(),
            "Single Play from stopped should start one-shot playback");
    require(stopped.state() == LooperState::Playing && stopped.one_shot(),
            "Single Play from stopped should enter one-shot playback");

    Looper playing(1U);
    record(playing, source, 1U);
    require(playing.play(), "current-pass fixture should start cyclic playback");
    std::array<float, 1U> first_play_frame{};
    playing.process(first_play_frame, 1U);
    require(playing.single_play(),
            "Single Play during playback should arm the current pass to stop");
    std::array<float, 4U> remaining_pass{0.01F, 0.02F, 0.03F, 0.04F};
    playing.process(remaining_pass, 1U);
    require(std::abs(remaining_pass[0] - 0.21F) < 1.0e-7F &&
                std::abs(remaining_pass[1] - 0.32F) < 1.0e-7F &&
                std::abs(remaining_pass[2] - 0.43F) < 1.0e-7F &&
                remaining_pass[3] == 0.04F,
            "Single Play during playback must finish the current pass, not restart it");
    require(playing.state() == LooperState::Stopped && !playing.one_shot(),
            "current-pass Single Play must stop at the wrap");

    Looper play_once_restart(1U);
    record(play_once_restart, source, 1U);
    require(play_once_restart.play(),
            "Play Once distinction fixture should start cyclic playback");
    std::array<float, 2U> prior_pass{};
    play_once_restart.process(prior_pass, 1U);
    require(play_once_restart.play_once(),
            "Play Once during playback should restart its own one-shot pass");
    std::array<float, 5U> restarted_pass{0.01F, 0.02F, 0.03F, 0.04F, 0.05F};
    play_once_restart.process(restarted_pass, 1U);
    require(std::abs(restarted_pass[0] - 0.11F) < 1.0e-7F &&
                std::abs(restarted_pass[1] - 0.22F) < 1.0e-7F &&
                std::abs(restarted_pass[2] - 0.33F) < 1.0e-7F &&
                std::abs(restarted_pass[3] - 0.44F) < 1.0e-7F &&
                restarted_pass[4] == 0.05F &&
                play_once_restart.state() == LooperState::Stopped,
            "Play Once must restart from the beginning; Single Play finishes the current pass");

    Looper recording(1U);
    require(recording.record(), "recording fixture should start first-pass capture");
    std::array<float, 2U> first_pass{0.15F, 0.25F};
    recording.process(first_pass, 1U);
    const std::size_t recording_memory = recording.memory_bytes();
    require(recording.single_play(),
            "Single Play during first-pass recording should finalize the take");
    require(recording.state() == LooperState::Playing && recording.one_shot() &&
                recording.loop_frames() == first_pass.size(),
            "recording Single Play should save the captured loop and play once");
    std::array<float, 3U> recorded_playback{0.3F, 0.4F, 0.5F};
    recording.process(recorded_playback, 1U);
    require(std::abs(recorded_playback[0] - 0.45F) < 1.0e-7F &&
                std::abs(recorded_playback[1] - 0.65F) < 1.0e-7F &&
                recorded_playback[2] == 0.5F,
            "recording Single Play must play the saved pass then return to dry");
    require(recording.state() == LooperState::Stopped &&
                recording.loop_frames() == first_pass.size(),
            "recording Single Play must retain the saved loop after stopping");

    Looper overdubbing(1U);
    record(overdubbing, std::span<const float>(source.data(), 2U), 1U);
    require(overdubbing.overdub(), "overdub fixture should start an edit pass");
    std::array<float, 1U> first_overdub{0.05F};
    overdubbing.process(first_overdub, 1U);
    require(overdubbing.single_play(),
            "Single Play during overdub should finish the current edit pass");
    std::array<float, 2U> final_overdub_frames{0.09F, 0.07F};
    overdubbing.process(final_overdub_frames, 1U);
    require(std::abs(final_overdub_frames[0] - 0.29F) < 1.0e-7F &&
                final_overdub_frames[1] == 0.07F,
            "overdub Single Play must save through the wrap then return to dry");
    require(overdubbing.state() == LooperState::Stopped &&
                !overdubbing.one_shot() && overdubbing.can_undo(),
            "overdub Single Play must stop at the pass boundary and retain undo");
    require(overdubbing.play(), "completed overdub should remain playable");
    std::array<float, 2U> edited_loop{};
    overdubbing.process(edited_loop, 1U);
    require(std::abs(edited_loop[0] - 0.15F) < 1.0e-7F &&
                std::abs(edited_loop[1] - 0.29F) < 1.0e-7F,
            "overdub Single Play should retain both edited loop frames");
    require(overdubbing.undo(), "completed Single Play overdub should be undoable");
    std::array<float, 2U> restored_loop{};
    require(overdubbing.play(), "undo should restore the original loop");
    overdubbing.process(restored_loop, 1U);
    require(std::abs(restored_loop[0] - source[0]) < 1.0e-7F &&
                std::abs(restored_loop[1] - source[1]) < 1.0e-7F,
            "undo should restore the loop from before the Single Play overdub");

    require(stopped.memory_bytes() == stopped_memory &&
                recording.memory_bytes() == recording_memory &&
                overdubbing.memory_bytes() == stopped_memory,
            "Single Play transport transitions must reuse fixed loop buffers");
}

void test_single_play_process_does_not_allocate() {
    tabletfx::Looper looper(1U);
    constexpr std::array<float, 4U> source{0.1F, 0.2F, 0.3F, 0.4F};
    record(looper, source, 1U);
    require(looper.play(), "allocation fixture should start cyclic playback");
    std::array<float, 1U> pre_roll{};
    looper.process(pre_roll, 1U);
    require(looper.single_play(), "allocation fixture should arm Single Play");

    std::array<float, 8U> block{};
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    looper.process(block, 1U);
    count_allocations.store(false, std::memory_order_release);

    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "Single Play process and wrap must not allocate");
    require(looper.state() == tabletfx::LooperState::Stopped,
            "Single Play allocation fixture should finish the current pass");
}

void test_half_speed_recording_captures_every_other_input_frame() {
    tabletfx::Looper half(1U);
    half.set_half_speed(true);
    constexpr std::array<float, 5> source{0.1F, 0.2F, 0.3F, 0.4F, 0.5F};
    record(half, source, 1U);

    require(half.half_speed(), "Half Time should remain enabled after recording");
    require(half.loop_frames() == 3U,
            "half-speed capture should store every other input frame, including an odd tail");
    require(half.play(), "half-speed captured loop should start");
    std::array<float, 6> output{};
    half.process(output, 1U);
    constexpr std::array<float, 6> expected{0.1F, 0.2F, 0.3F, 0.4F, 0.5F, 0.3F};
    for (std::size_t i = 0U; i < output.size(); ++i) {
        require(std::abs(output[i] - expected[i]) < 1.0e-6F,
                "half-rate captured samples should use the existing interpolated half-speed playback");
    }

    tabletfx::Looper transition(1U);
    transition.set_half_speed(true);
    require(transition.record(), "mode-transition fixture should start recording");
    std::array<float, 3> first{0.1F, 0.2F, 0.3F};
    transition.process(first, 1U);
    require(transition.loop_frames() == 2U,
            "half-speed capture should have a persistent every-other-frame phase");
    transition.set_half_speed(false);
    std::array<float, 2> second{0.4F, 0.5F};
    transition.process(second, 1U);
    transition.stop();
    require(transition.loop_frames() == 4U,
            "switching to full speed should capture each subsequent frame");
}

void test_overdub_undo_redo_record_replacement_and_clear() {
    tabletfx::Looper looper(1U);
    constexpr std::array<float, 2> original{0.1F, 0.2F};
    constexpr std::array<float, 2> layer{0.3F, 0.4F};
    record(looper, original, 1U);
    looper.set_overdub_level(0.5F);
    require(looper.overdub(), "nonempty loop should accept overdub");
    std::array<float, 2> overdub_input{layer[0], layer[1]};
    looper.process(overdub_input, 1U);
    require(std::abs(overdub_input[0] - 0.4F) < 1.0e-6F &&
                std::abs(overdub_input[1] - 0.6F) < 1.0e-6F,
            "overdub output must mix dry input with the old loop");
    looper.stop();

    require(looper.can_undo() && !looper.can_redo(),
            "completed edit should expose one undo");
    require(looper.undo(), "overdub should be undoable");
    std::array<float, 2> old_output{};
    require(looper.play(), "undo should restore a playable loop");
    looper.process(old_output, 1U);
    require(std::abs(old_output[0] - original[0]) < 1.0e-6F &&
                std::abs(old_output[1] - original[1]) < 1.0e-6F,
            "undo must restore the previous loop samples");

    require(looper.redo(), "overdub should be redoable");
    std::array<float, 2> new_output{};
    require(looper.play(), "redo should restore the edited loop");
    looper.process(new_output, 1U);
    require(std::abs(new_output[0] - 0.25F) < 1.0e-6F &&
                std::abs(new_output[1] - 0.4F) < 1.0e-6F,
            "redo must restore overdubbed samples");

    constexpr std::array<float, 3> replacement{0.55F, -0.2F, 0.7F};
    record(looper, replacement, 1U);
    require(looper.undo(), "replacement recording should preserve prior loop");
    require(looper.loop_frames() == original.size(),
            "undo replacement must restore the prior loop length");
    require(looper.clear(), "nonempty loop should clear");
    require(looper.loop_frames() == 0U, "clear must make the loop empty");
    require(looper.undo(), "clear should be undoable");
    require(looper.loop_frames() == original.size(),
            "undo clear must restore the loop length");
    require(looper.redo(), "clear should be redoable");
    require(looper.loop_frames() == 0U, "redo clear must empty the loop");
}

void test_doubler_level_attenuates_earlier_overdub_layers() {
    tabletfx::Looper looper(1U);
    constexpr std::array<float, 2> original{0.1F, 0.2F};
    constexpr std::array<float, 2> overdub{0.3F, 0.4F};
    const std::size_t fixed_memory = looper.memory_bytes();

    require(looper.doubler_level_gain() == 1.0F,
            "Doubler Level should default to neutral 0 dB");
    looper.set_doubler_level_db(-6.0206F);
    require(std::abs(looper.doubler_level_gain() - 0.5F) < 1.0e-5F,
            "Doubler Level should map dB attenuation to a bounded gain");
    require(looper.memory_bytes() == fixed_memory,
            "Doubler Level must not add storage or allocate loop buffers");
    record(looper, original, 1U);
    looper.set_overdub_level(1.0F);
    require(looper.overdub(), "Doubler Level fixture should begin overdubbing");
    std::array<float, 2> input = overdub;
    looper.process(input, 1U);
    require(std::abs(input[0] - 0.4F) < 1.0e-6F &&
                std::abs(input[1] - 0.6F) < 1.0e-6F,
            "live overdub monitoring should retain the previous loop level");
    looper.stop();

    std::array<float, 2> rendered{};
    require(looper.play(), "attenuated overdub should remain playable");
    looper.process(rendered, 1U);
    require(std::abs(rendered[0] - 0.35F) < 1.0e-5F &&
                std::abs(rendered[1] - 0.5F) < 1.0e-5F,
            "each new overdub should attenuate earlier layers by Doubler Level");
    require(looper.undo(), "Doubler Level overdub should remain undoable");
    std::array<float, 2> restored{};
    require(looper.play(), "undo should restore the original loop");
    looper.process(restored, 1U);
    require(restored == original,
            "undo should restore the unattenuated prior loop exactly");

    tabletfx::Looper repeated(1U);
    constexpr std::array<float, 2> second_overdub{0.5F, 0.6F};
    record(repeated, original, 1U);
    repeated.set_doubler_level_db(-6.0206F);
    repeated.set_overdub_level(1.0F);
    require(repeated.overdub(), "first repeated-layer overdub should start");
    auto repeated_input = overdub;
    repeated.process(repeated_input, 1U);
    repeated.stop();
    require(repeated.overdub(), "second repeated-layer overdub should start");
    repeated_input = second_overdub;
    repeated.process(repeated_input, 1U);
    repeated.stop();
    std::array<float, 2> repeated_render{};
    require(repeated.play(), "repeatedly attenuated layers should remain playable");
    repeated.process(repeated_render, 1U);
    require(std::abs(repeated_render[0] - 0.675F) < 1.0e-5F &&
                std::abs(repeated_render[1] - 0.85F) < 1.0e-5F,
            "each overdub should attenuate the accumulated earlier mix and add the new pass at unity");
    require(repeated.undo(), "the latest attenuated overdub should remain undoable");
    std::array<float, 2> repeated_undo{};
    require(repeated.play(), "undo should restore the earlier composite for playback");
    repeated.process(repeated_undo, 1U);
    require(std::abs(repeated_undo[0] - 0.35F) < 1.0e-5F &&
                std::abs(repeated_undo[1] - 0.5F) < 1.0e-5F,
            "undo should restore the earlier composite before the latest overdub");

    looper.set_doubler_level_db(-100.0F);
    require(std::abs(looper.doubler_level_gain() - 0.0031622776F) < 1.0e-7F,
            "Doubler Level should clamp to the -50 dB lower bound");
    looper.set_doubler_level_db(std::numeric_limits<float>::quiet_NaN());
    require(looper.doubler_level_gain() == 1.0F,
            "non-finite Doubler Level should restore the safe 0 dB default");
}

void test_doubler_extends_a_long_overdub_from_the_original_loop() {
    tabletfx::Looper looper(1U);
    constexpr std::array<float, 1> original{0.1F};
    constexpr std::array<float, 1> first_pass{0.3F};
    constexpr std::array<float, 1> second_pass{0.4F};
    constexpr std::array<float, 1> third_pass{0.5F};
    constexpr std::array<float, 1> fourth_pass{0.6F};
    const std::size_t fixed_memory = looper.memory_bytes();
    record(looper, original, 1U);
    looper.set_overdub_level(1.0F);
    require(looper.overdub(), "long-take fixture should enter overdub");

    count_allocations.store(true, std::memory_order_relaxed);
    const bool double_accepted = looper.double_loop();
    std::array<float, 1> first_pass_monitor = first_pass;
    looper.process(first_pass_monitor, 1U);
    const std::size_t frames_after_first_pass = looper.loop_frames();
    const bool first_pass_continues =
        looper.state() == tabletfx::LooperState::Overdubbing;

    std::array<float, 1> second_pass_monitor = second_pass;
    looper.process(second_pass_monitor, 1U);
    const std::size_t frames_after_second_pass = looper.loop_frames();

    std::array<float, 1> third_pass_monitor = third_pass;
    looper.process(third_pass_monitor, 1U);
    const bool stop_queued = looper.single_play();
    std::array<float, 1> fourth_pass_monitor = fourth_pass;
    looper.process(fourth_pass_monitor, 1U);
    const bool stopped_at_extended_boundary =
        looper.state() == tabletfx::LooperState::Stopped;
    const std::size_t allocations_during_edit =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(false, std::memory_order_relaxed);

    require(double_accepted,
            "Double during overdub should arm repeated-base extension");
    require(first_pass_continues &&
                frames_after_first_pass == original.size(),
            "armed long overdub should retain the completed loop until its repeated pass is captured");
    require(frames_after_second_pass == 2U,
            "a four-pass take should extend geometrically again after its second pass");
    require(std::abs(second_pass_monitor[0] - 0.5F) < 1.0e-6F,
            "extended overdub monitoring should repeat the original loop");
    require(stop_queued,
            "Single Play should queue a stop at the extended pass boundary");
    require(stopped_at_extended_boundary && looper.loop_frames() == 4U,
            "Stop should finish the extended overdub at its next boundary");
    require(allocations_during_edit == 0U,
            "long-overdub extension must not allocate in the audio path");
    require(looper.memory_bytes() == fixed_memory,
            "long-overdub extension must reuse the fixed loop buffers");

    std::array<float, 4> rendered{};
    require(looper.play(), "extended overdub should remain playable");
    looper.process(rendered, 1U);
    constexpr std::array<float, 4> expected{0.4F, 0.5F, 0.6F, 0.7F};
    for (std::size_t frame = 0U; frame < rendered.size(); ++frame) {
        require(std::abs(rendered[frame] - expected[frame]) < 1.0e-6F,
                "four-pass audio should repeat the pre-overdub loop, then capture each take segment");
    }
    require(looper.undo(), "extended overdub should remain undoable");
    std::array<float, 1> restored{};
    require(looper.play(), "undo should restore the original loop length");
    looper.process(restored, 1U);
    require(restored == original,
            "undo should restore the unextended original loop exactly");

    tabletfx::Looper partial(1U);
    record(partial, original, 1U);
    require(partial.overdub() && partial.double_loop(),
            "partial-take fixture should arm long-overdub extension");
    std::array<float, 1> partial_first = first_pass;
    partial.process(partial_first, 1U);
    std::array<float, 1> partial_extension{0.8F};
    partial.process(partial_extension, 1U);
    partial.stop();
    require(partial.loop_frames() == 2U,
            "stopping mid-extension should trim to captured frames only");
    std::array<float, 2> partial_render{};
    require(partial.play(), "trimmed long overdub should remain playable");
    partial.process(partial_render, 1U);
    require(std::abs(partial_render[0] - 0.4F) < 1.0e-6F &&
                std::abs(partial_render[1] - 0.9F) < 1.0e-6F,
            "stopping mid-extension must not expose unwritten or uninitialized samples");

    tabletfx::Looper capped(1U);
    const std::size_t capacity_source_frames =
        tabletfx::Looper::maximum_frames() / 2U;
    record_pattern(capped, capacity_source_frames, 1U);
    require(capped.overdub() && capped.double_loop(),
            "capacity fixture should arm long-overdub extension");
    std::array<float, 128> capacity_block{};
    capacity_block.fill(0.01F);
    const std::size_t capacity_memory = capped.memory_bytes();
    const std::size_t capacity_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t frame = 0U; frame < capacity_source_frames;
         frame += capacity_block.size()) {
        capacity_block.fill(0.01F);
        capped.process(capacity_block, 1U);
    }
    for (std::size_t frame = 0U; frame < capacity_source_frames;
         frame += capacity_block.size()) {
        capacity_block.fill(0.01F);
        capped.process(capacity_block, 1U);
    }
    const std::size_t capacity_allocations =
        allocation_count.load(std::memory_order_relaxed) -
        capacity_allocations_before;
    count_allocations.store(false, std::memory_order_relaxed);
    require(capped.state() == tabletfx::LooperState::Stopped &&
                capped.loop_frames() == tabletfx::Looper::maximum_frames(),
            "armed Double should stop cleanly after capturing the fixed capacity");
    require(capacity_allocations == 0U &&
                capped.memory_bytes() == capacity_memory,
            "capacity extension should reuse fixed memory without callback allocations");
    capped.set_reverse(true);
    require(capped.play(), "full-capacity repeated loop should remain playable");
    std::array<float, 1> capacity_tail{};
    capped.process(capacity_tail, 1U);
    const float expected_tail =
        loop_pattern(capacity_source_frames - 1U, 0U) + 0.01F;
    require(std::abs(capacity_tail[0] - expected_tail) < 1.0e-6F,
            "full-capacity extension should fully capture its repeated tail");
}

void test_double_loop_duplicates_as_two_consecutive_copies() {
    tabletfx::Looper looper(2U);
    constexpr std::array<float, 8> original{
        0.1F, -0.1F, 0.2F, -0.2F, -0.3F, 0.3F, -0.4F, 0.4F};
    record(looper, original, 2U);

    require(looper.double_loop(), "stopped nonempty loop should double");
    require(looper.state() == tabletfx::LooperState::Stopped &&
                looper.double_pending() &&
                looper.loop_frames() == original.size() / 2U,
            "stopped Double should stage while keeping transport and take unchanged");
    require(!looper.play() && !looper.undo(),
            "transport and history edits should wait for stopped Double staging");
    require(finish_pending_double(looper, 2U) == 1U &&
                looper.loop_frames() == 8U,
            "small stopped Double should finish in one bounded callback");
    require(looper.can_undo() && !looper.can_redo(),
            "doubling should create one undo and clear redo history");

    std::array<float, 16> doubled{};
    require(looper.play(), "doubled loop should be playable");
    looper.process(doubled, 2U);
    for (std::size_t i = 0U; i < original.size(); ++i) {
        require(std::abs(doubled[i] - original[i]) < 1.0e-7F &&
                    std::abs(doubled[i + original.size()] - original[i]) <
                        1.0e-7F,
                "doubled loop must contain two exact consecutive copies");
    }

    require(looper.undo(), "doubling should be undoable");
    require(looper.loop_frames() == original.size() / 2U,
            "undo doubling must restore the original loop length");
    require(looper.can_redo(), "undo doubling should enable redo");
    std::array<float, 8> restored{};
    require(looper.play(), "undone loop should be playable");
    looper.process(restored, 2U);
    require(restored == original,
            "undo doubling must restore the original loop samples");

    require(looper.redo(), "doubling should be redoable");
    require(looper.loop_frames() == 8U,
            "redo doubling must restore the doubled loop length");
    std::array<float, 16> redone{};
    require(looper.play(), "redone loop should be playable");
    looper.process(redone, 2U);
    for (std::size_t i = 0U; i < original.size(); ++i) {
        require(std::abs(redone[i] - original[i]) < 1.0e-7F &&
                    std::abs(redone[i + original.size()] - original[i]) <
                        1.0e-7F,
                "redo must restore both copies");
    }
}

void test_double_during_first_pass_saves_and_starts_overdub() {
    tabletfx::Looper looper(1U);
    constexpr std::array<float, 3U> first_pass{0.1F, 0.2F, 0.3F};
    constexpr std::array<float, 3U> overdub_input{0.01F, 0.02F, 0.03F};
    const std::size_t fixed_memory = looper.memory_bytes();
    require(looper.record(), "first-pass Double fixture should begin recording");
    std::array<float, 3U> recorded = first_pass;
    looper.process(recorded, 1U);
    require(looper.state() == tabletfx::LooperState::Recording &&
                looper.loop_frames() == first_pass.size(),
            "first-pass fixture should contain a saved loop before Double");

    count_allocations.store(true, std::memory_order_relaxed);
    const bool accepted = looper.double_loop();
    std::array<float, 3U> monitored = overdub_input;
    looper.process(monitored, 1U);
    const std::size_t allocations =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(false, std::memory_order_relaxed);

    require(accepted && looper.state() == tabletfx::LooperState::Overdubbing &&
                looper.loop_frames() == first_pass.size(),
            "Double during first-pass recording should save the take and begin overdubbing");
    for (std::size_t frame = 0U; frame < first_pass.size(); ++frame) {
        require(std::abs(monitored[frame] -
                         (first_pass[frame] + overdub_input[frame])) < 1.0e-6F,
                "first-pass Double should monitor the saved loop under the new overdub");
    }
    require(allocations == 0U && looper.memory_bytes() == fixed_memory,
            "first-pass Double should reuse fixed buffers without callback allocation");

    require(looper.single_play(),
            "Single Play should stop the first-pass Double overdub at its boundary");
    std::array<float, 3U> finish_overdub{};
    looper.process(finish_overdub, 1U);
    require(looper.state() == tabletfx::LooperState::Stopped,
            "Single Play should complete and stop the new overdub pass");
    require(looper.undo(), "the first-pass Double overdub should remain undoable");
    require(looper.play(), "undo should restore the first-pass recording");
    std::array<float, 3U> restored{};
    looper.process(restored, 1U);
    require(restored == first_pass,
            "undo after first-pass Double should restore the recorded take");
}

void test_first_pass_double_snapshot_is_bounded_and_undoable_at_capacity() {
    using tabletfx::Looper;
    using tabletfx::LooperState;
    constexpr std::size_t channels = 2U;
    constexpr std::size_t frames_per_callback = 128U;
    constexpr std::size_t test_frames = Looper::maximum_frames() - 1U;
    constexpr std::size_t expected_copy_callbacks =
        (test_frames * channels + 16U * 1024U - 1U) /
        (16U * 1024U);
    Looper looper(static_cast<std::uint16_t>(channels));
    std::array<float, frames_per_callback * channels> capture{};
    require(looper.record(), "maximum first-pass fixture should begin recording");
    for (std::size_t offset = 0U; offset < test_frames;) {
        const std::size_t frames = std::min(
            frames_per_callback, test_frames - offset);
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            const float sample = 0.1F +
                static_cast<float>((offset + frame) % 101U) * 0.0001F;
            capture[frame * channels] = sample;
            capture[frame * channels + 1U] = -sample;
        }
        looper.process(
            std::span<float>(capture.data(), frames * channels),
            static_cast<std::uint16_t>(channels));
        offset += frames;
    }
    const std::size_t fixed_memory = looper.memory_bytes();
    require(looper.state() == LooperState::Recording &&
                looper.loop_frames() == test_frames &&
                looper.double_loop() && looper.double_pending(),
            "near-capacity first-pass Double should enter bounded snapshot staging");

    std::array<float, frames_per_callback * channels> silent{};
    std::size_t copy_callbacks = 0U;
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    while (looper.double_pending() &&
           copy_callbacks <= expected_copy_callbacks) {
        looper.process(silent, static_cast<std::uint16_t>(channels));
        ++copy_callbacks;
    }
    count_allocations.store(false, std::memory_order_release);

    require(copy_callbacks == expected_copy_callbacks &&
                looper.state() == LooperState::Overdubbing &&
                looper.loop_frames() == test_frames &&
                !looper.double_pending(),
            "near-capacity first-pass Double should finish its exact bounded snapshot before overdubbing");
    require(allocation_count.load(std::memory_order_relaxed) == 0U &&
                looper.memory_bytes() == fixed_memory,
            "bounded first-pass snapshot should allocate nothing and reuse fixed storage");
    looper.stop();
    require(looper.undo() && looper.play(),
            "near-capacity first-pass Double overdub should undo to the saved take");
    std::array<float, frames_per_callback * channels> restored{};
    looper.process(restored, static_cast<std::uint16_t>(channels));
    for (std::size_t frame = 0U; frame < frames_per_callback; ++frame) {
        const float expected = 0.1F +
            static_cast<float>(frame % 101U) * 0.0001F;
        require(std::abs(restored[frame * channels] - expected) < 1.0e-6F &&
                    std::abs(restored[frame * channels + 1U] + expected) <
                        1.0e-6F,
                "bounded first-pass snapshot should preserve both channel samples for undo");
    }
}

void test_stop_cancels_first_pass_double_snapshot_without_losing_take() {
    using tabletfx::Looper;
    using tabletfx::LooperState;
    constexpr std::size_t source_frames = 16U * 1024U + 1U;
    Looper looper(1U);
    std::array<float, 128U> input{};
    require(looper.record(), "snapshot cancellation fixture should start recording");
    for (std::size_t offset = 0U; offset < source_frames;) {
        const std::size_t frames =
            std::min(input.size(), source_frames - offset);
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            input[frame] = 0.2F +
                static_cast<float>((offset + frame) % 37U) * 0.001F;
        }
        looper.process(std::span<float>(input.data(), frames), 1U);
        offset += frames;
    }
    const std::size_t fixed_memory = looper.memory_bytes();
    require(looper.double_loop() && looper.double_pending(),
            "snapshot cancellation fixture should enter staged Double");

    input.fill(0.0F);
    looper.process(input, 1U);
    require(looper.double_pending() &&
                looper.state() == LooperState::Stopped &&
                looper.loop_frames() == source_frames,
            "one callback should leave the near-capacity source pending");
    looper.stop();
    require(!looper.double_pending() &&
                looper.state() == LooperState::Stopped &&
                looper.loop_frames() == source_frames &&
                looper.memory_bytes() == fixed_memory,
            "Stop should cancel snapshot staging while retaining the recorded take");

    require(looper.play(), "the retained take should remain playable after cancel");
    std::array<float, 1U> output{};
    looper.process(output, 1U);
    const float expected = 0.2F;
    require(std::abs(output[0] - expected) < 1.0e-6F,
            "cancelled snapshot should preserve the original first sample");
}

void test_quantized_first_pass_double_waits_for_record_stop_boundary() {
    using tabletfx::Looper;
    using tabletfx::LooperState;
    Looper looper(1U);
    configure_short_quantization(looper);
    require(looper.record(), "quantized Double fixture should start at frame zero");
    std::array<float, 4U> first_pass{0.1F, 0.2F, 0.3F, 0.4F};
    looper.process(first_pass, 1U);
    require(looper.double_loop() && looper.double_pending() &&
                looper.state() == LooperState::Recording,
            "quantized first-pass Double should remain recording until the selected boundary");

    std::array<float, 263U> until_boundary{};
    looper.process(until_boundary, 1U);
    require(looper.state() == LooperState::Recording &&
                looper.loop_frames() == 267U && looper.double_pending(),
            "quantized first-pass Double should capture through frame 266 before boundary frame 267");
    std::array<float, 1U> boundary{};
    looper.process(boundary, 1U);
    require(looper.state() == LooperState::Stopped &&
                looper.loop_frames() == 267U && looper.double_pending(),
            "quantized first-pass Double should stop on the selected boundary before snapshot staging");
    std::array<float, 1U> staging{};
    looper.process(staging, 1U);
    require(looper.state() == LooperState::Overdubbing &&
                looper.loop_frames() == 267U && !looper.double_pending(),
            "quantized first-pass Double should begin overdubbing after its undo snapshot is ready");

    Looper cancelled(1U);
    configure_short_quantization(cancelled);
    require(cancelled.record(), "cancellation fixture should start recording");
    cancelled.process(first_pass, 1U);
    require(cancelled.double_loop() && cancelled.double_pending(),
            "quantized cancellation fixture should queue Double");
    cancelled.set_quantization_enabled(false);
    require(!cancelled.double_pending() &&
                cancelled.state() == LooperState::Recording,
            "disabling quantization should cancel the queued first-pass Double boundary");
}

void test_double_loop_rejects_empty_busy_and_over_capacity_without_mutation() {
    tabletfx::Looper empty(1U);
    require(!empty.double_loop(), "empty loop must not double");
    require(empty.state() == tabletfx::LooperState::Stopped &&
                empty.loop_frames() == 0U && !empty.can_undo() &&
                !empty.can_redo(),
            "rejected empty double must not change state");

    constexpr std::array<float, 3> original{0.1F, -0.2F, 0.3F};
    tabletfx::Looper playing(1U);
    record(playing, original, 1U);
    require(playing.play_once(), "one-shot fixture should start playback");
    require(!playing.double_loop(), "one-shot playback must not double");
    require(playing.state() == tabletfx::LooperState::Playing &&
                playing.loop_frames() == original.size() &&
                playing.can_undo(),
            "rejected one-shot double must preserve transport and history");
    std::array<float, 3> playing_output{};
    playing.process(playing_output, 1U);
    require(playing_output == original,
            "rejected one-shot double must preserve loop samples");

    tabletfx::Looper reverse(1U);
    record(reverse, original, 1U);
    reverse.set_reverse(true);
    require(reverse.play(), "reverse fixture should start playback");
    require(!reverse.double_loop() &&
                reverse.state() == tabletfx::LooperState::Playing &&
                reverse.loop_frames() == original.size(),
            "reverse playback must reject Double without mutation");

    tabletfx::Looper half_speed(1U);
    record(half_speed, original, 1U);
    half_speed.set_half_speed(true);
    require(half_speed.play(), "Half Time fixture should start playback");
    require(!half_speed.double_loop() &&
                half_speed.state() == tabletfx::LooperState::Playing &&
                half_speed.loop_frames() == original.size(),
            "Half Time playback must reject Double without mutation");

    tabletfx::Looper recording(1U);
    record(recording, original, 1U);
    require(recording.record(), "replacement should enter recording state");
    require(!recording.double_loop(), "recording loop must not double");
    require(recording.state() == tabletfx::LooperState::Recording &&
                recording.loop_frames() == 0U && recording.can_undo(),
            "rejected recording double must preserve capture and history");
    recording.stop();
    require(recording.undo() &&
                recording.loop_frames() == original.size(),
            "rejected recording double must leave the previous loop undoable");

    tabletfx::Looper overdubbing(1U);
    record(overdubbing, original, 1U);
    require(overdubbing.overdub(), "busy-state fixture should start overdub");
    require(overdubbing.double_loop(),
            "overdubbing loop should accept the long-take Double arm");
    require(overdubbing.state() == tabletfx::LooperState::Overdubbing &&
                overdubbing.loop_frames() == original.size() &&
                overdubbing.can_undo(),
            "overdub Double should arm without changing transport or history");
    require(overdubbing.undo(), "overdub Double should preserve undo");
    std::array<float, 3> overdub_restored{};
    require(overdubbing.play(), "restored loop should be playable");
    overdubbing.process(overdub_restored, 1U);
    require(overdub_restored == original,
            "undo should discard an armed but unextended overdub");

    tabletfx::Looper too_long(1U);
    const std::size_t over_limit =
        tabletfx::Looper::maximum_frames() / 2U + 1U;
    record_pattern(too_long, over_limit, 1U);
    require(!too_long.double_loop(),
            "loop larger than half capacity must not double");
    require(too_long.state() == tabletfx::LooperState::Stopped &&
                too_long.loop_frames() == over_limit && too_long.can_undo(),
            "rejected over-capacity double must not change state or history");
    require(too_long.play(), "over-capacity source loop should remain playable");
    std::array<float, 4> still_original{};
    too_long.process(still_original, 1U);
    for (std::size_t i = 0U; i < still_original.size(); ++i) {
        require(std::abs(still_original[i] - loop_pattern(i, 0U)) < 1.0e-7F,
                "rejected over-capacity double must preserve source samples");
    }
}

void test_double_loop_accepts_exact_capacity_boundary() {
    tabletfx::Looper looper(2U);
    const std::size_t half_capacity =
        tabletfx::Looper::maximum_frames() / 2U;
    record_pattern(looper, half_capacity, 2U);
    const std::size_t memory_before = looper.memory_bytes();

    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    const bool doubled = looper.double_loop();
    const bool pending_before_copy = looper.double_pending() &&
        looper.loop_frames() == half_capacity && !looper.undo();
    const std::size_t copy_callbacks = finish_pending_double(looper, 2U);
    const bool completed_at_capacity = !looper.double_pending() &&
        looper.loop_frames() == tabletfx::Looper::maximum_frames();
    const bool undone = looper.undo();
    const std::size_t frames_after_undo = looper.loop_frames();
    const bool redone = looper.redo();
    const std::size_t frames_after_redo = looper.loop_frames();
    count_allocations.store(false, std::memory_order_release);
    const std::size_t allocations =
        allocation_count.load(std::memory_order_relaxed);

    require(doubled,
            "loop at half capacity should double to exact capacity");
    require(pending_before_copy && completed_at_capacity &&
                copy_callbacks == 24U,
            "maximum stopped Double should copy 16,384 samples per callback and finish in 24 callbacks");
    require(frames_after_redo == tabletfx::Looper::maximum_frames(),
            "boundary double must fill but not exceed fixed capacity");
    require(undone, "boundary double should be undoable");
    require(frames_after_undo == half_capacity,
            "boundary double undo should retain the original loop length");
    require(redone, "boundary double should be redoable");
    require(looper.loop_frames() == tabletfx::Looper::maximum_frames(),
            "boundary double redo should restore exact capacity");
    require(allocations == 0U,
            "maximum-size Double, undo, and redo must not allocate");
    require(looper.memory_bytes() == memory_before,
            "maximum-size Double history must reuse the fixed stereo buffers");

    std::array<float, 8U> first_frames{};
    require(looper.play(), "maximum-size doubled loop should play");
    looper.process(first_frames, 2U);
    for (std::size_t frame = 0U; frame < 4U; ++frame) {
        for (std::size_t channel = 0U; channel < 2U; ++channel) {
            require(std::abs(first_frames[frame * 2U + channel] -
                             loop_pattern(frame, channel)) < 1.0e-7F,
                    "maximum-size Double must retain finite stereo samples");
        }
    }
}

void test_double_loop_during_playback_is_incremental_and_undoable() {
    using tabletfx::Looper;
    using tabletfx::LooperState;

    Looper looper(1U);
    constexpr std::size_t original_frames = 1'300U;
    std::array<float, original_frames> original{};
    for (std::size_t frame = 0U; frame < original.size(); ++frame) {
        original[frame] = 0.1F + static_cast<float>(frame) * 0.0005F;
    }
    record(looper, original, 1U);
    const std::size_t memory_before = looper.memory_bytes();
    require(looper.play(), "loop should start before playback Double");

    std::array<float, 7U> before_double{};
    looper.process(before_double, 1U);
    for (std::size_t frame = 0U; frame < before_double.size(); ++frame) {
        require(std::abs(before_double[frame] - original[frame]) < 1.0e-7F,
                "playback should advance normally before Double");
    }

    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    const bool accepted = looper.double_loop();
    const bool pending_after_start = looper.double_pending();
    const bool undo_during_copy = looper.undo();
    const bool redo_during_copy = looper.redo();
    const bool record_during_copy = looper.record();
    const bool cut_during_copy = looper.cut_at_playhead();
    const bool cut_frames_during_copy = looper.cut_after_frames(4U);
    const bool second_double = looper.double_loop();

    std::array<float, 1U> output{};
    std::size_t callbacks = 0U;
    std::size_t playback_frame = before_double.size();
    while (looper.double_pending() && callbacks < 64U) {
        output[0] = 0.0F;
        looper.process(output, 1U);
        require(std::abs(output[0] - original[playback_frame]) < 1.0e-7F,
                "playback audio must remain unchanged while Double copies");
        ++playback_frame;
        ++callbacks;
    }
    const bool pending_after_copy = looper.double_pending();
    const LooperState state_after_copy = looper.state();
    const std::size_t frames_after_copy = looper.loop_frames();
    std::array<float, 1U> after_copy_output{};
    looper.process(after_copy_output, 1U);
    const bool playback_cursor_continued =
        std::abs(after_copy_output[0] - original[playback_frame]) < 1.0e-7F;
    const bool undo_after_copy = looper.undo();
    const std::size_t frames_after_undo = looper.loop_frames();
    const bool redo_after_copy = looper.redo();
    const std::size_t frames_after_redo = looper.loop_frames();
    const bool played_after_redo = looper.play();
    std::array<float, original_frames * 2U> doubled_output{};
    if (played_after_redo) looper.process(doubled_output, 1U);
    count_allocations.store(false, std::memory_order_release);
    const std::size_t allocations =
        allocation_count.load(std::memory_order_relaxed);

    require(accepted && pending_after_start,
            "playing Double should start a background bounded copy");
    require(!undo_during_copy && !redo_during_copy && !record_during_copy &&
                !cut_during_copy && !cut_frames_during_copy && !second_double,
            "conflicting edits must be rejected while Double is pending");
    require(!pending_after_copy && callbacks > 1U,
            "large playback Double should finish over multiple callbacks");
    require(state_after_copy == LooperState::Playing &&
                frames_after_copy == original_frames * 2U,
            "completed Double must preserve playback and double loop length");
    require(playback_cursor_continued,
            "completed Double must continue from the current playback cursor");
    require(undo_after_copy && frames_after_undo == original_frames,
            "playback Double should be undoable to the original length");
    require(redo_after_copy && frames_after_redo == original_frames * 2U,
            "playback Double should be redoable to the extended length");
    require(played_after_redo,
            "redone playback Double should be playable from the start");
    for (std::size_t frame = 0U; frame < doubled_output.size(); ++frame) {
        require(std::abs(doubled_output[frame] -
                         original[frame % original_frames]) < 1.0e-7F,
                "playback Double must contain two exact consecutive copies");
    }
    require(allocations == 0U,
            "playback Double and its undo/redo must not allocate");
    require(looper.memory_bytes() == memory_before,
            "playback Double must reuse the existing fixed loop buffers");
}

void test_cut_at_playhead_keeps_prefix_and_supports_undo_redo() {
    using tabletfx::Looper;
    using tabletfx::LooperState;

    Looper looper(1U);
    constexpr std::array<float, 12U> original{
        0.1F, 0.2F, 0.3F, 0.4F, 0.5F, 0.6F,
        0.7F, 0.8F, 0.9F, 1.0F, 0.11F, 0.12F};
    record(looper, original, 1U);

    require(looper.play(), "loop should play before a playhead cut");
    require(!looper.cut_at_playhead(),
            "playhead cut at the first frame must reject an empty prefix");
    std::array<float, 5U> played{};
    looper.process(played, 1U);
    require(looper.cut_at_playhead(),
            "playhead cut should accept a nonempty forward prefix");
    require(looper.state() == LooperState::Stopped &&
                looper.loop_frames() == played.size(),
            "playhead cut should keep frames before the cursor and stop");
    require(looper.undo() && looper.loop_frames() == original.size(),
            "playhead cut should be undoable");
    require(looper.redo() && looper.loop_frames() == played.size(),
            "playhead cut should be redoable");

    std::array<float, 5U> retained{};
    require(looper.play(), "cut prefix should be playable");
    looper.process(retained, 1U);
    for (std::size_t frame = 0U; frame < retained.size(); ++frame) {
        require(std::abs(retained[frame] - original[frame]) < 1.0e-7F,
                "playhead cut must preserve the exact retained samples");
    }

    Looper reverse(1U);
    record(reverse, original, 1U);
    reverse.set_reverse(true);
    require(reverse.play(), "reverse loop should play for rejection test");
    require(!reverse.cut_at_playhead() &&
                reverse.state() == LooperState::Playing &&
                reverse.loop_frames() == original.size(),
            "playhead cut must reject reverse transport without mutation");

    Looper one_shot(1U);
    record(one_shot, original, 1U);
    require(one_shot.play_once(), "one-shot loop should play for rejection test");
    std::array<float, 2U> one_shot_frames{};
    one_shot.process(one_shot_frames, 1U);
    require(!one_shot.cut_at_playhead() &&
                one_shot.state() == LooperState::Playing &&
                one_shot.loop_frames() == original.size(),
            "playhead cut must reject one-shot transport without mutation");
}

void test_cut_after_frames_boundaries_undo_redo_and_recut() {
    using tabletfx::Looper;
    using tabletfx::LooperState;

    Looper looper(1U);
    require(!looper.cut_after_frames(1U),
            "an empty loop must reject a cut");
    record_pattern(looper, 4U, 1U);
    const std::size_t memory_before = looper.memory_bytes();
    const bool undo_before = looper.can_undo();
    const bool redo_before = looper.can_redo();

    require(!looper.cut_after_frames(0U), "a zero-length cut must be rejected");
    require(!looper.cut_after_frames(4U),
            "a cut that retains the full loop must be rejected");
    require(!looper.cut_after_frames(5U),
            "a cut beyond the loop length must be rejected");
    require(looper.loop_frames() == 4U && looper.can_undo() == undo_before &&
                looper.can_redo() == redo_before,
            "rejected cuts must not change loop or history state");

    require(looper.cut_after_frames(3U), "a valid prefix cut should succeed");
    require(looper.loop_frames() == 3U && looper.state() == LooperState::Stopped,
            "cut should retain the requested prefix and stop transport");
    require(looper.undo(), "cut should be undoable");
    require(looper.loop_frames() == 4U && looper.can_redo(),
            "undo should restore the complete pre-cut loop");
    require(looper.redo(), "cut should be redoable");
    require(looper.loop_frames() == 3U && looper.can_undo(),
            "redo should restore the shortened loop");
    require(looper.cut_after_frames(2U),
            "a new cut after redo should replace the redo history");
    require(looper.loop_frames() == 2U && looper.can_undo() &&
                !looper.can_redo(),
            "recut should keep only its immediate predecessor undoable");

    std::array<float, 2U> output{};
    require(looper.play(), "recut loop should play");
    looper.process(output, 1U);
    require(std::abs(output[0] - loop_pattern(0U, 0U)) < 1.0e-7F &&
                std::abs(output[1] - loop_pattern(1U, 0U)) < 1.0e-7F,
            "recut playback must preserve the selected prefix samples");
    require(looper.memory_bytes() == memory_before,
            "cut and its history must reuse fixed loop storage");
}

void test_cut_after_frames_playback_and_recording_states() {
    using tabletfx::Looper;
    using tabletfx::LooperState;

    Looper looper(1U);
    require(looper.record(), "recording should begin for state checks");
    constexpr std::array<float, 4U> source{0.1F, 0.2F, 0.3F, 0.4F};
    auto recording = source;
    looper.process(recording, 1U);
    require(!looper.cut_after_frames(2U),
            "cut must be rejected during recording");
    require(looper.state() == LooperState::Recording &&
                looper.loop_frames() == source.size(),
            "rejected recording-state cut must preserve transport and samples");
    looper.stop();

    require(looper.play(), "recorded loop should enter playback");
    require(looper.state() == LooperState::Playing,
            "play command should set playback state");
    require(looper.cut_after_frames(2U),
            "cut should be accepted during playback");
    require(looper.loop_frames() == 2U && looper.state() == LooperState::Stopped,
            "playback cut should reset the cursor and stop safely");

    require(looper.overdub(), "shortened loop should enter overdub");
    require(!looper.cut_after_frames(1U),
            "cut must be rejected during overdubbing");
    require(looper.state() == LooperState::Overdubbing &&
                looper.loop_frames() == 2U,
            "rejected overdub-state cut must preserve the loop and transport");
}

void test_cut_history_transitions_to_later_edits() {
    using tabletfx::Looper;

    Looper looper(1U);
    constexpr std::array<float, 4U> original{0.1F, 0.2F, 0.3F, 0.4F};
    record(looper, original, 1U);
    require(looper.cut_after_frames(3U), "initial prefix cut should succeed");
    require(looper.double_loop(),
            "double should work on a previously cut loop");
    require(finish_pending_double(looper, 1U) == 1U,
            "small stopped Double after a prefix cut should finish in one callback");
    require(looper.loop_frames() == 6U,
            "double should append the cut prefix to itself");
    require(looper.undo() && looper.loop_frames() == 3U,
            "undo after double should restore the cut prefix");
    require(looper.redo() && looper.loop_frames() == 6U,
            "redo after double should restore the doubled prefix");

    constexpr std::array<float, 2U> replacement{0.55F, -0.2F};
    record(looper, replacement, 1U);
    require(looper.loop_frames() == replacement.size(),
            "replacement recording after cut/double should have its new length");
    require(looper.undo() && looper.loop_frames() == 6U,
            "replacement undo should restore the doubled loop");
    std::array<float, 6U> doubled_output{};
    require(looper.play(), "undo should restore playable doubled audio");
    looper.process(doubled_output, 1U);
    const std::array<float, 6U> expected{
        0.1F, 0.2F, 0.3F, 0.1F, 0.2F, 0.3F};
    require(doubled_output == expected,
            "subsequent edit undo must preserve cut/doubled audio in place");
    require(looper.redo() && looper.loop_frames() == replacement.size(),
            "replacement redo should remain valid after the cut history path");
}

void test_cut_after_frames_is_allocation_free_and_audio_stays_finite() {
    using tabletfx::Looper;

    Looper looper(1U);
    const float nan = std::numeric_limits<float>::quiet_NaN();
    const float infinity = std::numeric_limits<float>::infinity();
    const std::array<float, 4U> source{0.25F, nan, infinity, -infinity};
    record(looper, source, 1U);
    const std::size_t memory_before = looper.memory_bytes();

    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    const bool cut = looper.cut_after_frames(3U);
    const bool undo = looper.undo();
    const bool redo = looper.redo();
    const bool recut = looper.cut_after_frames(2U);
    count_allocations.store(false, std::memory_order_release);
    const std::size_t allocations =
        allocation_count.load(std::memory_order_relaxed);

    require(cut && undo && redo && recut,
            "cut, undo, redo, and recut should all succeed");
    require(allocations == 0U,
            "cut history operations must not allocate sample storage");
    require(looper.memory_bytes() == memory_before,
            "cut history operations must not change fixed memory usage");

    std::array<float, 2U> output{};
    require(looper.play(), "finite-audio loop should play after recut");
    looper.process(output, 1U);
    for (float sample : output) {
        require(std::isfinite(sample) &&
                    std::abs(sample) <= Looper::kSafetyCeiling,
                "cut playback must remain finite and within the sample bound");
    }
}

void test_short_cut_replaces_from_playhead_and_is_undoable() {
    using tabletfx::Looper;
    using tabletfx::LooperState;

    Looper looper(1U);
    record_pattern(looper, 8U, 1U);
    require(looper.play(), "Short Cut fixture should start playback");

    std::array<float, 2U> advance{};
    looper.process(advance, 1U);
    require(looper.short_cut(),
            "Short Cut should start from active forward playback");
    require(looper.state() == LooperState::ShortCutRecording,
            "Short Cut should expose a distinct replacement-recording state");

    constexpr std::array<float, 3U> replacement{0.81F, -0.62F, 0.43F};
    auto capture = replacement;
    looper.process(capture, 1U);
    require(capture == replacement,
            "Short Cut capture should leave the input monitoring path unchanged");
    require(looper.state() == LooperState::ShortCutRecording &&
                looper.loop_frames() == 8U,
            "the original loop should remain available until the second tap");

    require(looper.short_cut(), "the second Short Cut tap should finish capture");
    require(looper.state() == LooperState::Stopped &&
                looper.loop_frames() == 5U,
            "the replacement should keep the prefix and append captured frames");
    require(looper.undo() && looper.loop_frames() == 8U,
            "Short Cut should restore the full original loop on undo");
    require(looper.redo() && looper.loop_frames() == 5U,
            "Short Cut redo should restore the replacement clip");

    require(looper.play(), "the replacement clip should play");
    std::array<float, 5U> output{};
    looper.process(output, 1U);
    const std::array<float, 5U> expected{
        loop_pattern(0U, 0U), loop_pattern(1U, 0U),
        replacement[0], replacement[1], replacement[2]};
    require(output == expected,
            "playback should combine the untouched prefix and replacement audio");

    looper.stop();
    require(looper.double_loop() && looper.double_pending(),
            "stopped Double should accept a split replacement loop");
    require(finish_pending_double(looper, 1U) == 1U &&
                looper.loop_frames() == 10U,
            "split replacement Double should finish without synchronous materialization");
    std::array<float, 10U> doubled_replacement{};
    require(looper.copy_loop_samples(doubled_replacement) ==
                doubled_replacement.size(),
            "completed split replacement Double should be snapshot-readable");
    for (std::size_t frame = 0U; frame < expected.size(); ++frame) {
        require(doubled_replacement[frame] == expected[frame] &&
                    doubled_replacement[frame + expected.size()] == expected[frame],
                "split replacement Double should repeat the logical loop exactly");
    }
}

void test_short_cut_rejects_unsupported_transport_and_does_not_allocate() {
    using tabletfx::Looper;
    using tabletfx::LooperState;

    Looper empty(1U);
    require(!empty.short_cut(), "Short Cut must reject an empty/stopped loop");

    Looper reverse(1U);
    record_pattern(reverse, 8U, 1U);
    reverse.set_reverse(true);
    require(reverse.play(), "reverse fixture should start playback");
    require(!reverse.short_cut() &&
                reverse.state() == LooperState::Playing,
            "Short Cut must reject reverse playback without changing transport");

    Looper half_speed(1U);
    record_pattern(half_speed, 8U, 1U);
    half_speed.set_half_speed(true);
    require(half_speed.play(), "half-speed fixture should start playback");
    require(!half_speed.short_cut() &&
                half_speed.state() == LooperState::Playing,
            "Short Cut must reject half-speed playback without changing transport");

    Looper measured(1U);
    record_pattern(measured, 32U, 1U);
    const std::size_t memory_before = measured.memory_bytes();
    require(measured.play(), "allocation fixture should start playback");
    std::array<float, 4U> advance{};
    measured.process(advance, 1U);
    std::array<float, 2U> replacement{0.5F, -0.25F};

    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    const bool started = measured.short_cut();
    measured.process(replacement, 1U);
    const bool finished = measured.short_cut();
    const bool undone = measured.undo();
    const bool redone = measured.redo();
    count_allocations.store(false, std::memory_order_release);

    require(started && finished && undone && redone,
            "Short Cut capture and its history transitions should succeed");
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "Short Cut start, capture, finish, undo, and redo must not allocate");
    require(measured.memory_bytes() == memory_before,
            "Short Cut must reuse the looper's existing fixed buffers");
}

void test_capacity_reset_and_invalid_samples() {
    tabletfx::Looper looper(1U);
    require(looper.record(), "record should start");
    std::array<float, 128> block{};
    block.fill(std::numeric_limits<float>::quiet_NaN());
    std::size_t remaining = tabletfx::Looper::maximum_frames();
    while (remaining > 0U) {
        const std::size_t count = std::min(remaining, block.size());
        looper.process(std::span<float>(block.data(), count), 1U);
        remaining -= count;
    }
    require(looper.loop_frames() == tabletfx::Looper::maximum_frames(),
            "recording must stop at the fixed capacity");
    require(looper.state() == tabletfx::LooperState::Playing,
            "a full recording should transition to playback");

    looper.reset();
    require(looper.state() == tabletfx::LooperState::Stopped &&
                looper.loop_frames() == 0U && !looper.can_undo() &&
                !looper.can_redo(),
            "reset must erase loop, history, and transport state");

    std::array<float, 4> dry{0.1F, 0.2F, 0.3F, 0.4F};
    const auto expected = dry;
    looper.process(dry, 1U);
    require(dry == expected, "reset looper must be dry pass-through");
}

void test_non_finite_samples_are_sanitized() {
    tabletfx::Looper looper(1U);
    std::array<float, 4> source{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(),
        std::numeric_limits<float>::max(),
    };
    record(looper, source, 1U);
    std::array<float, 4> output{};
    require(looper.play(), "sanitized loop should remain playable");
    looper.process(output, 1U);
    require(std::all_of(output.begin(), output.end(), [](float sample) {
                return std::isfinite(sample) &&
                       std::abs(sample) <= tabletfx::Looper::kSafetyCeiling;
            }),
            "stored invalid or excessive samples must remain finite and bounded");
}

void test_auto_record_triggers_at_threshold_and_captures_crossing_frame() {
    tabletfx::Looper looper(1U);
    looper.set_auto_record_threshold_db(-20.0F);
    looper.set_auto_record_enabled(true);

    std::array<float, 3> below{0.05F, -0.08F, 0.09F};
    looper.process(below, 1U);
    require(looper.state() == tabletfx::LooperState::Stopped &&
                looper.loop_frames() == 0U,
            "auto-record must wait while input remains below threshold");

    std::array<float, 3> crossing{0.1F, -0.2F, 0.25F};
    looper.process(crossing, 1U);
    require(looper.state() == tabletfx::LooperState::Recording &&
                looper.loop_frames() == crossing.size(),
            "threshold crossing must start recording and capture that frame");
    looper.stop();

    std::array<float, 3> playback{};
    require(looper.play(), "auto-recorded loop should be playable");
    looper.process(playback, 1U);
    require(playback == crossing,
            "auto-record must capture the crossing frame without dropping samples");
}

void test_auto_record_starts_replacement_with_undoable_previous_loop() {
    tabletfx::Looper looper(1U);
    constexpr std::array<float, 2> original{0.2F, 0.3F};
    record(looper, original, 1U);
    looper.set_auto_record_threshold_db(-30.0F);
    looper.set_auto_record_enabled(true);

    std::array<float, 2> quiet{0.01F, 0.02F};
    looper.process(quiet, 1U);
    std::array<float, 2> new_loop{0.5F, 0.6F};
    looper.process(new_loop, 1U);
    require(looper.state() == tabletfx::LooperState::Recording &&
                looper.loop_frames() == new_loop.size(),
            "auto-record should begin a replacement after the threshold crossing");
    looper.stop();
    require(looper.undo() && looper.loop_frames() == original.size(),
            "auto-record replacement should retain one undo level");
    std::array<float, 2> restored{};
    require(looper.play(), "undo should restore the original loop for playback");
    looper.process(restored, 1U);
    require(restored == original,
            "undo after auto-record must restore the previous loop samples");
}

void test_process_does_not_allocate() {
    tabletfx::Looper looper(2U);
    constexpr std::array<float, 8> source{
        0.1F, -0.1F, 0.2F, -0.2F, 0.3F, -0.3F, 0.4F, -0.4F};
    record(looper, source, 2U);
    require(looper.overdub(), "loop should start overdub for allocation test");
    std::array<float, 256> block{};
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (int iteration = 0; iteration < 40; ++iteration) {
        looper.process(block, 2U);
    }
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "process() must not allocate after construction");
}

void configure_short_quantization(tabletfx::Looper& looper) {
    using tabletfx::effects::LoopBeatSubdivision;
    looper.set_quantization_sample_rate(8'000.0);
    looper.set_quantization_bpm(300.0);
    looper.set_quantization_subdivision(
        LoopBeatSubdivision::sixteenth_note_triplet);
    looper.set_quantization_enabled(true);
}

void test_single_play_quantized_recording_starts_at_stop_boundary() {
    using tabletfx::Looper;
    using tabletfx::LooperState;

    Looper looper(1U);
    configure_short_quantization(looper);
    require(looper.record(), "quantized first pass should start at frame zero");
    constexpr std::array<float, 4U> start{0.1F, 0.2F, 0.3F, 0.4F};
    std::array<float, start.size()> captured = start;
    looper.process(captured, 1U);
    require(looper.single_play(),
            "quantized Single Play should queue a recording stop boundary");
    require(looper.state() == LooperState::Recording,
            "quantized recording should continue until its selected grid boundary");

    std::array<float, 263U> until_boundary{};
    looper.process(until_boundary, 1U);
    require(looper.state() == LooperState::Recording &&
                looper.loop_frames() == 267U,
            "the take should include recording through the selected frame 267 boundary");

    std::array<float, 16U> after_boundary{};
    looper.process(after_boundary, 1U);
    require(looper.state() == LooperState::Playing && looper.one_shot(),
            "Single Play should transition from recording to one-shot at the boundary");
    require(std::abs(after_boundary[0] - start[0]) < 1.0e-7F,
            "one-shot playback should begin on the same boundary frame");

    std::array<float, 300U> finish_pass{};
    looper.process(finish_pass, 1U);
    require(looper.state() == LooperState::Stopped && !looper.one_shot(),
            "the quantized recording take should stop after its one playback pass");
}

void test_double_and_cut_reject_pending_quantized_start() {
    tabletfx::Looper looper(1U);
    constexpr std::array<float, 4U> original{0.1F, -0.2F, 0.3F, -0.4F};
    record(looper, original, 1U);
    configure_short_quantization(looper);

    std::array<float, 1U> first_frame{};
    looper.process(first_frame, 1U);
    require(looper.record(), "quantized replacement should queue its start");
    require(looper.state() == tabletfx::LooperState::Stopped &&
                looper.loop_frames() == original.size(),
            "pending quantized start should leave the old loop stopped and intact");
    require(!looper.double_loop(),
            "Double must reject while a quantized record start is pending");
    require(!looper.cut_after_frames(2U),
            "Short Cut must reject while a quantized record start is pending");
    require(looper.state() == tabletfx::LooperState::Stopped &&
                looper.loop_frames() == original.size(),
            "rejected edits must preserve the loop while the start remains queued");
}

void test_quantization_is_opt_in_and_disabled_controls_remain_immediate() {
    tabletfx::Looper looper(1U);
    require(!looper.quantization_enabled(),
            "looper quantization must default to disabled");
    require(looper.record(), "disabled looper should accept record immediately");
    require(looper.state() == tabletfx::LooperState::Recording,
            "disabled record request must start immediately");

    constexpr std::array<float, 2U> input{0.25F, 0.5F};
    std::array<float, 2U> block = input;
    looper.process(block, 1U);
    looper.stop();
    require(looper.state() == tabletfx::LooperState::Stopped,
            "disabled stop request must stop immediately");
    require(looper.loop_frames() == input.size(),
            "immediate stop must retain the samples already recorded");
}

void test_speed_change_quantization_waits_for_project_measure_boundary() {
    using tabletfx::Looper;
    using tabletfx::LooperState;

    constexpr std::array<float, 4U> source{0.1F, -0.2F, 0.3F, -0.4F};
    Looper immediate(1U);
    require(!immediate.speed_change_tempo_sync_enabled() &&
                !immediate.speed_change_quantization_enabled() &&
                !immediate.speed_change_pending(),
            "Prime-inspired speed quantization controls must default off");
    record(immediate, source, 1U);
    require(immediate.play(), "immediate-speed fixture should start playback");
    immediate.set_half_speed(true);
    require(immediate.half_speed() && !immediate.speed_change_pending(),
            "Half Time must remain immediate by default");

    Looper quantized(1U);
    quantized.set_quantization_sample_rate(8'000.0);
    quantized.set_quantization_bpm(120.0);
    quantized.set_speed_change_tempo_sync_enabled(true);
    quantized.set_speed_change_quantization_enabled(true);
    require(!quantized.quantization_enabled(),
            "speed-change quantization must stay separate from record quantization");
    record(quantized, source, 1U);
    require(quantized.play(), "quantized-speed fixture should start playback");
    quantized.set_half_speed(true);
    require(!quantized.half_speed() && quantized.speed_change_pending(),
            "active speed changes should wait while both project options are on");

    std::array<float, 15'996U> before_measure{};
    quantized.process(before_measure, 1U);
    require(!quantized.half_speed() && quantized.speed_change_pending(),
            "speed must remain unchanged through the sample before the next 4/4 downbeat");
    std::array<float, 1U> downbeat{};
    quantized.process(downbeat, 1U);
    require(quantized.half_speed() && !quantized.speed_change_pending() &&
                quantized.state() == LooperState::Playing,
            "queued speed must apply at the next 4/4 downbeat without stopping playback");

    quantized.set_double_speed(true);
    require(quantized.half_speed() && !quantized.double_speed() &&
                quantized.speed_change_pending(),
            "queued 2x speed must preserve Half Time until its measure boundary");
    std::array<float, 15'999U> before_double_measure{};
    quantized.process(before_double_measure, 1U);
    require(quantized.half_speed() && !quantized.double_speed() &&
                quantized.speed_change_pending(),
            "queued 2x speed must remain unchanged through the prior sample");
    quantized.process(downbeat, 1U);
    require(quantized.double_speed() && !quantized.half_speed() &&
                !quantized.speed_change_pending() &&
                quantized.state() == LooperState::Playing,
            "queued 2x speed must apply at the next project measure boundary");

    quantized.stop();
    quantized.set_double_speed(false);
    require(!quantized.double_speed() && !quantized.half_speed() &&
                !quantized.speed_change_pending(),
            "normal speed should update the next-play setting immediately while stopped");
}

void test_speed_change_quantization_replaces_or_flushes_pending_request() {
    using tabletfx::Looper;
    constexpr std::array<float, 2U> source{0.1F, -0.2F};

    Looper looper(1U);
    looper.set_quantization_sample_rate(8'000.0);
    looper.set_quantization_bpm(120.0);
    record(looper, source, 1U);
    require(looper.play(), "pending-speed fixture should start playback");
    looper.set_speed_change_tempo_sync_enabled(true);
    looper.set_speed_change_quantization_enabled(true);
    looper.set_half_speed(true);
    require(looper.speed_change_pending() && !looper.half_speed(),
            "speed change should queue at the next bar");
    looper.set_half_speed(false);
    require(!looper.speed_change_pending() && !looper.half_speed(),
            "requesting the currently active speed should cancel the queued change");

    looper.set_half_speed(true);
    require(looper.speed_change_pending(),
            "a new speed request should queue after cancellation");
    looper.set_speed_change_tempo_sync_enabled(false);
    require(looper.half_speed() && !looper.speed_change_pending(),
            "turning project tempo sync off should apply the pending speed immediately");
}

void test_queued_speed_change_process_does_not_allocate() {
    using tabletfx::Looper;
    constexpr std::array<float, 4U> source{0.1F, -0.2F, 0.3F, -0.4F};
    Looper looper(1U);
    looper.set_quantization_sample_rate(8'000.0);
    looper.set_quantization_bpm(120.0);
    looper.set_speed_change_tempo_sync_enabled(true);
    looper.set_speed_change_quantization_enabled(true);
    record(looper, source, 1U);
    require(looper.play(), "allocation fixture should start playback");
    looper.set_half_speed(true);
    require(looper.speed_change_pending(),
            "allocation fixture should queue a bar-aligned speed change");

    std::array<float, 128U> block{};
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t callback = 0U; callback < 126U; ++callback) {
        looper.process(block, 1U);
    }
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "queued speed-change scheduling and callback processing must not allocate");
    require(looper.half_speed() && !looper.speed_change_pending(),
            "allocation fixture should apply the pending mode at its measure boundary");
}

void test_quantized_record_and_stop_snap_to_selected_grid() {
    using tabletfx::Looper;
    using tabletfx::LooperState;

    Looper looper(1U);
    configure_short_quantization(looper);
    std::array<float, 1U> first_frame{};
    looper.process(first_frame, 1U);
    require(looper.record(), "quantized record request should be accepted");
    require(looper.state() == LooperState::Stopped &&
                looper.loop_frames() == 0U,
            "quantized record must wait for the selected grid");
    require(!looper.record(), "a queued record request must not be duplicated");

    // At 8 kHz and 300 BPM, the selected sixteenth-triplet grid first lands
    // on frame 267, then on frame 533. The audio block crosses both boundaries
    // without per-frame event polling in the scheduling layer.
    std::array<float, 300U> until_after_start{};
    looper.process(until_after_start, 1U);
    require(looper.state() == LooperState::Recording,
            "recording should begin at the first selected grid boundary");
    require(looper.loop_frames() == 34U,
            "recording should include frames 267 through 300");

    looper.stop();
    require(looper.state() == LooperState::Recording,
            "quantized stop must remain recording while it is pending");
    std::array<float, 250U> across_stop{};
    looper.process(across_stop, 1U);
    require(looper.state() == LooperState::Stopped,
            "recording should stop on the next selected grid boundary");
    require(looper.loop_frames() == 266U,
            "the loop should cover exactly frames 267 through 532");
}

void test_quantized_auto_record_and_disable_cancels_pending_actions() {
    using tabletfx::Looper;
    using tabletfx::LooperState;

    Looper auto_record(1U);
    configure_short_quantization(auto_record);
    auto_record.set_auto_record_enabled(true);
    std::array<float, 1U> first_silent_frame{};
    auto_record.process(first_silent_frame, 1U);
    std::array<float, 300U> threshold_crossing{};
    threshold_crossing[0] = 0.5F;
    auto_record.process(threshold_crossing, 1U);
    require(auto_record.state() == LooperState::Recording,
            "auto-record should begin at the next selected grid boundary");
    require(auto_record.loop_frames() == 34U,
            "quantized auto-record should exclude audio before its grid start");

    Looper looper(1U);
    configure_short_quantization(looper);
    looper.process(first_silent_frame, 1U);
    require(looper.record(), "record request should queue before cancellation");
    looper.set_quantization_enabled(false);
    require(looper.state() == LooperState::Stopped &&
                !looper.quantization_enabled(),
            "disabling quantization should cancel a pending start");
    std::array<float, 300U> silent_block{};
    looper.process(silent_block, 1U);
    require(looper.state() == LooperState::Stopped && looper.loop_frames() == 0U,
            "cancelled start must not record later");

    looper.set_quantization_enabled(true);
    require(looper.record(), "record request should be accepted after re-enable");
    require(looper.state() == LooperState::Stopped,
            "quantizer clock should continue through disabled audio blocks");
    looper.set_quantization_enabled(false);

    Looper stop_cancel(1U);
    configure_short_quantization(stop_cancel);
    require(stop_cancel.record(), "frame-zero request should start immediately");
    stop_cancel.process(first_silent_frame, 1U);
    stop_cancel.stop();
    require(stop_cancel.state() == LooperState::Recording,
            "stop request should queue before cancellation");
    stop_cancel.set_quantization_enabled(false);
    stop_cancel.process(first_silent_frame, 1U);
    require(stop_cancel.state() == LooperState::Recording &&
                stop_cancel.loop_frames() == 2U,
            "disabling quantization should cancel a pending stop");
    stop_cancel.stop();
    require(stop_cancel.state() == LooperState::Stopped,
            "stop should be immediate again after quantization is disabled");
}

void test_quantized_process_does_not_allocate() {
    tabletfx::Looper looper(1U);
    configure_short_quantization(looper);
    std::array<float, 1U> initial_frame{};
    looper.process(initial_frame, 1U);
    require(looper.record(), "quantized record request should be accepted");

    std::array<float, 600U> block{};
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    looper.process(block, 1U);
    looper.stop();
    looper.process(block, 1U);
    count_allocations.store(false, std::memory_order_release);

    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "quantized process and boundary scheduling must not allocate");
}

void report_recording_budget_profile(bool half_time) {
    constexpr std::size_t channels = 2U;
    constexpr std::size_t frames_per_callback = 128U;
    constexpr std::size_t warmup_callbacks = 128U;
    constexpr std::size_t measured_callbacks = 1'024U;
    constexpr double sample_rate_hz = 48'000.0;
    constexpr double callback_budget_ms =
        1'000.0 * static_cast<double>(frames_per_callback) / sample_rate_hz;

    tabletfx::Looper looper(static_cast<std::uint16_t>(channels));
    looper.set_half_speed(half_time);
    require(looper.record(), "recording benchmark should enter recording state");

    std::array<float, frames_per_callback * channels> block{};
    std::vector<double> callback_ms;
    callback_ms.reserve(measured_callbacks);
    for (std::size_t callback = 0U;
         callback < warmup_callbacks + measured_callbacks; ++callback) {
        for (std::size_t frame = 0U; frame < frames_per_callback; ++frame) {
            const float sample =
                static_cast<float>((callback + frame * 7U) % 29U + 1U) / 100.0F;
            block[frame * channels] = sample;
            block[frame * channels + 1U] = -sample;
        }
        const auto start = std::chrono::steady_clock::now();
        looper.process(block, static_cast<std::uint16_t>(channels));
        const auto end = std::chrono::steady_clock::now();
        if (callback >= warmup_callbacks) {
            callback_ms.push_back(
                std::chrono::duration<double, std::milli>(end - start).count());
        }
    }

    const std::size_t expected_frames =
        warmup_callbacks + measured_callbacks > 0U
            ? ((warmup_callbacks + measured_callbacks) * frames_per_callback /
               (half_time ? 2U : 1U))
            : 0U;
    require(looper.state() == tabletfx::LooperState::Recording &&
                looper.loop_frames() == expected_frames,
            "recording benchmark must finish below capacity with expected frames");
    std::sort(callback_ms.begin(), callback_ms.end());
    const auto percentile = [&callback_ms](double fraction) {
        const auto index = static_cast<std::size_t>(
            std::ceil(fraction * static_cast<double>(callback_ms.size())) - 1.0);
        return callback_ms[std::min(index, callback_ms.size() - 1U)];
    };
    const double p50 = percentile(0.50);
    const double p95 = percentile(0.95);
    const double p99 = percentile(0.99);
    const double p999 = percentile(0.999);
    const double maximum = callback_ms.back();
    const std::size_t deadline_misses = static_cast<std::size_t>(
        std::count_if(callback_ms.begin(), callback_ms.end(),
                      [callback_budget_ms](double duration) {
                          return duration > callback_budget_ms;
                      }));
    const auto budget_percent = [callback_budget_ms](double duration) {
        return 100.0 * duration / callback_budget_ms;
    };

    std::cout << "Phrase Looper capture diagnostic profile="
              << (half_time ? "half_time" : "full_speed")
              << " callbacks=" << measured_callbacks
              << " frames_per_callback=" << frames_per_callback
              << " loop_frames=" << looper.loop_frames()
              << " fixed_memory_bytes=" << looper.memory_bytes()
              << " callback_budget_ms=" << std::fixed << std::setprecision(6)
              << callback_budget_ms
              << " budget_percent_p50/p95/p99/p99_9/max="
              << budget_percent(p50) << '/' << budget_percent(p95) << '/'
              << budget_percent(p99) << '/' << budget_percent(p999) << '/'
              << budget_percent(maximum)
              << " deadline_misses=" << deadline_misses << '/'
              << measured_callbacks << '\n';
    looper.stop();
}

void report_playback_double_budget_profile() {
    constexpr std::size_t channels = 2U;
    constexpr std::size_t frames_per_callback = 128U;
    constexpr std::size_t warmup_callbacks = 128U;
    constexpr std::size_t baseline_callbacks = 1'024U;
    constexpr double sample_rate_hz = 48'000.0;
    constexpr double callback_budget_ms =
        1'000.0 * static_cast<double>(frames_per_callback) / sample_rate_hz;
    constexpr std::size_t original_frames =
        tabletfx::Looper::maximum_frames() / 2U;

    tabletfx::Looper looper(static_cast<std::uint16_t>(channels));
    record_pattern(looper, original_frames,
                   static_cast<std::uint16_t>(channels));
    require(looper.play(), "Double budget profile should start playback");

    std::array<float, frames_per_callback * channels> block{};
    std::vector<double> baseline_ms;
    std::vector<double> double_ms;
    baseline_ms.reserve(baseline_callbacks);
    double_ms.reserve(1'024U);
    for (std::size_t callback = 0U;
         callback < warmup_callbacks + baseline_callbacks; ++callback) {
        block.fill(0.0F);
        const auto start = std::chrono::steady_clock::now();
        looper.process(block, static_cast<std::uint16_t>(channels));
        const auto end = std::chrono::steady_clock::now();
        if (callback >= warmup_callbacks) {
            baseline_ms.push_back(std::chrono::duration<double,
                std::milli>(end - start).count());
        }
    }

    const std::size_t memory_before = looper.memory_bytes();
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    const bool accepted = looper.double_loop();
    while (looper.double_pending() && double_ms.size() < 1'024U) {
        block.fill(0.0F);
        const auto start = std::chrono::steady_clock::now();
        looper.process(block, static_cast<std::uint16_t>(channels));
        const auto end = std::chrono::steady_clock::now();
        double_ms.push_back(std::chrono::duration<double,
            std::milli>(end - start).count());
    }
    count_allocations.store(false, std::memory_order_release);
    const std::size_t allocations =
        allocation_count.load(std::memory_order_relaxed);

    require(accepted && !looper.double_pending() &&
                looper.loop_frames() == original_frames * 2U,
            "maximum-size playback Double should finish within the callback bound");
    require(allocations == 0U,
            "maximum-size playback Double must not allocate in process()");
    require(looper.memory_bytes() == memory_before,
            "playback Double must not add fixed DSP memory");

    std::sort(baseline_ms.begin(), baseline_ms.end());
    std::sort(double_ms.begin(), double_ms.end());
    const auto percentile = [](const std::vector<double>& samples,
                               double fraction) {
        const auto index = static_cast<std::size_t>(
            std::ceil(fraction * static_cast<double>(samples.size())) - 1.0);
        return samples[std::min(index, samples.size() - 1U)];
    };
    const double baseline_p95 = percentile(baseline_ms, 0.95);
    const double double_p50 = percentile(double_ms, 0.50);
    const double double_p95 = percentile(double_ms, 0.95);
    const double double_p99 = percentile(double_ms, 0.99);
    const double double_p999 = percentile(double_ms, 0.999);
    const double double_maximum = double_ms.back();
    const auto budget_percent = [callback_budget_ms](double duration) {
        return 100.0 * duration / callback_budget_ms;
    };
    const std::size_t deadline_misses = static_cast<std::size_t>(
        std::count_if(double_ms.begin(), double_ms.end(),
                      [callback_budget_ms](double duration) {
                          return duration > callback_budget_ms;
                      }));

    std::cout << "Phrase Looper playback Double diagnostic"
              << " source_frames=" << original_frames
              << " doubled_frames=" << looper.loop_frames()
              << " copied_samples=" << (original_frames * channels * 2U)
              << " samples_per_callback=1024"
              << " copy_callbacks=" << double_ms.size()
              << " fixed_memory_bytes=" << looper.memory_bytes()
              << " operation_memory_growth_bytes=0"
              << " callback_budget_ms=" << std::fixed << std::setprecision(6)
              << callback_budget_ms
              << " baseline_p95_budget_percent="
              << budget_percent(baseline_p95)
              << " double_budget_percent_p50/p95/p99/p99_9/max="
              << budget_percent(double_p50) << '/'
              << budget_percent(double_p95) << '/'
              << budget_percent(double_p99) << '/'
              << budget_percent(double_p999) << '/'
              << budget_percent(double_maximum)
              << " p95_increment_percentage_points="
              << budget_percent(double_p95 - baseline_p95)
              << " deadline_misses=" << deadline_misses << '/'
              << double_ms.size() << " allocations=" << allocations << '\n';
    looper.stop();
}

void report_single_play_budget_profile() {
    constexpr std::size_t channels = 2U;
    constexpr std::size_t frames_per_callback = 128U;
    constexpr std::size_t warmup_callbacks = 128U;
    constexpr std::size_t measured_callbacks = 1'024U;
    constexpr double sample_rate_hz = 48'000.0;
    constexpr double callback_budget_ms =
        1'000.0 * static_cast<double>(frames_per_callback) / sample_rate_hz;

    tabletfx::Looper looper(static_cast<std::uint16_t>(channels));
    record_pattern(looper, tabletfx::Looper::maximum_frames(),
                   static_cast<std::uint16_t>(channels));
    require(looper.single_play(),
            "Single Play performance profile should arm a one-shot pass");

    std::array<float, frames_per_callback * channels> block{};
    std::vector<double> callback_ms;
    callback_ms.reserve(measured_callbacks);
    for (std::size_t callback = 0U;
         callback < warmup_callbacks + measured_callbacks; ++callback) {
        for (std::size_t frame = 0U; frame < frames_per_callback; ++frame) {
            const float sample = static_cast<float>(
                                     (callback + frame * 7U) % 29U + 1U) /
                                 100.0F;
            block[frame * channels] = sample;
            block[frame * channels + 1U] = -sample;
        }
        const auto start = std::chrono::steady_clock::now();
        looper.process(block, static_cast<std::uint16_t>(channels));
        const auto end = std::chrono::steady_clock::now();
        if (callback >= warmup_callbacks) {
            callback_ms.push_back(
                std::chrono::duration<double, std::milli>(end - start).count());
        }
        require(looper.state() == tabletfx::LooperState::Playing &&
                    looper.one_shot(),
                "Single Play benchmark must measure active one-shot playback");
    }

    std::sort(callback_ms.begin(), callback_ms.end());
    const auto percentile = [&callback_ms](double fraction) {
        const auto index = static_cast<std::size_t>(
            std::ceil(fraction * static_cast<double>(callback_ms.size())) - 1.0);
        return callback_ms[std::min(index, callback_ms.size() - 1U)];
    };
    const double p50 = percentile(0.50);
    const double p95 = percentile(0.95);
    const double p99 = percentile(0.99);
    const double p999 = percentile(0.999);
    const double maximum = callback_ms.back();
    const std::size_t deadline_misses = static_cast<std::size_t>(
        std::count_if(callback_ms.begin(), callback_ms.end(),
                      [callback_budget_ms](double duration) {
                          return duration > callback_budget_ms;
                      }));
    const auto budget_percent = [callback_budget_ms](double duration) {
        return 100.0 * duration / callback_budget_ms;
    };

    std::cout << "Phrase Looper Single Play active-playback diagnostic"
              << " callbacks=" << measured_callbacks
              << " frames_per_callback=" << frames_per_callback
              << " loop_frames=" << looper.loop_frames()
              << " fixed_memory_bytes=" << looper.memory_bytes()
              << " callback_budget_ms=" << std::fixed << std::setprecision(6)
              << callback_budget_ms
              << " budget_percent_p50/p95/p99/p99_9/max="
              << budget_percent(p50) << '/' << budget_percent(p95) << '/'
              << budget_percent(p99) << '/' << budget_percent(p999) << '/'
              << budget_percent(maximum)
              << " deadline_misses=" << deadline_misses << '/'
              << measured_callbacks << '\n';
}

void report_saved_loop_file_layers_budget_profile() {
    constexpr std::size_t channels = 2U;
    constexpr std::size_t frames_per_callback = 128U;
    constexpr std::size_t warmup_callbacks = 500U;
    constexpr std::size_t measured_callbacks = 10'000U;
    constexpr double sample_rate_hz = 48'000.0;
    constexpr double callback_budget_ms =
        1'000.0 * static_cast<double>(frames_per_callback) / sample_rate_hz;

    tabletfx::Looper looper(static_cast<std::uint16_t>(channels));
    const std::size_t base_memory = looper.memory_bytes();
    std::vector<float> full_stereo_layer(
        tabletfx::Looper::maximum_frames() * channels);
    for (std::size_t frame = 0U;
         frame < tabletfx::Looper::maximum_frames(); ++frame) {
        const float sample = static_cast<float>(frame % 997U) / 997.0F;
        full_stereo_layer[frame * channels] = sample;
        full_stereo_layer[frame * channels + 1U] = -sample;
    }
    for (std::size_t slot = 1U;
         slot <= tabletfx::Looper::kMaximumSavedLoopFileLayers; ++slot) {
        require(looper.load_saved_loop_file_layer(
                    slot, full_stereo_layer, static_cast<std::uint16_t>(channels),
                    48000U),
                "maximum saved-file CPU profile should stage four full-size layers");
    }
    require(looper.saved_loop_file_layer_count() ==
                tabletfx::Looper::kMaximumSavedLoopFileLayers,
            "maximum saved-file CPU profile should stage four layers");

    std::array<float, frames_per_callback * channels> block{};
    std::vector<double> baseline_ms;
    std::vector<double> active_ms;
    baseline_ms.reserve(measured_callbacks);
    active_ms.reserve(measured_callbacks);
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    const auto measure_profile = [&](bool playing,
                                     std::vector<double>& callback_ms) {
        if (playing) {
            require(looper.play(), "maximum saved-file profile should start");
        } else {
            looper.stop();
        }
        for (std::size_t callback = 0U;
             callback < warmup_callbacks + measured_callbacks; ++callback) {
            block.fill(0.0F);
            const auto start = std::chrono::steady_clock::now();
            looper.process(block, static_cast<std::uint16_t>(channels));
            const auto end = std::chrono::steady_clock::now();
            if (callback >= warmup_callbacks) {
                callback_ms.push_back(std::chrono::duration<double,
                    std::milli>(end - start).count());
            }
        }
    };
    measure_profile(false, baseline_ms);
    measure_profile(true, active_ms);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "baseline and four full-size saved layers must not allocate in process()");

    const auto percentile = [](std::vector<double>& callback_ms,
                              double fraction) {
        std::sort(callback_ms.begin(), callback_ms.end());
        const auto index = static_cast<std::size_t>(
            std::ceil(fraction * static_cast<double>(callback_ms.size())) - 1.0);
        return callback_ms[std::min(index, callback_ms.size() - 1U)];
    };
    struct ProfileSummary {
        double p50;
        double p95;
        double p99;
        double p999;
        double maximum;
        std::size_t deadline_misses;
    };
    const auto summarize = [&](std::vector<double>& callback_ms) {
        const double p50 = percentile(callback_ms, 0.50);
        const double p95 = percentile(callback_ms, 0.95);
        const double p99 = percentile(callback_ms, 0.99);
        const double p999 = percentile(callback_ms, 0.999);
        const double maximum = callback_ms.back();
        const std::size_t deadline_misses = static_cast<std::size_t>(
            std::count_if(callback_ms.begin(), callback_ms.end(),
                          [callback_budget_ms](double duration) {
                              return duration > callback_budget_ms;
                          }));
        return ProfileSummary{p50, p95, p99, p999, maximum,
                              deadline_misses};
    };
    const ProfileSummary baseline = summarize(baseline_ms);
    const ProfileSummary active = summarize(active_ms);
    const auto budget_percent = [callback_budget_ms](double duration) {
        return 100.0 * duration / callback_budget_ms;
    };

    std::cout << "Phrase Looper saved-file layer playback diagnostic"
              << " layers=" << tabletfx::Looper::kMaximumSavedLoopFileLayers
              << " frames_per_layer=" << tabletfx::Looper::maximum_frames()
              << " base_memory_bytes=" << base_memory
              << " active_memory_bytes=" << looper.memory_bytes()
              << " added_layer_memory_bytes="
              << looper.memory_bytes() - base_memory
              << " callbacks=" << measured_callbacks
              << " frames_per_callback=" << frames_per_callback
              << " callback_budget_ms=" << std::fixed << std::setprecision(6)
              << callback_budget_ms
              << " baseline_budget_percent_p50/p95/p99/p99_9/max="
              << budget_percent(baseline.p50) << '/'
              << budget_percent(baseline.p95) << '/'
              << budget_percent(baseline.p99) << '/'
              << budget_percent(baseline.p999) << '/'
              << budget_percent(baseline.maximum)
              << " active_budget_percent_p50/p95/p99/p99_9/max="
              << budget_percent(active.p50) << '/'
              << budget_percent(active.p95) << '/'
              << budget_percent(active.p99) << '/'
              << budget_percent(active.p999) << '/'
              << budget_percent(active.maximum)
              << " p95_increment_percentage_points="
              << budget_percent(active.p95 - baseline.p95)
              << " deadline_misses_baseline=" << baseline.deadline_misses
              << '/' << measured_callbacks
              << " active=" << active.deadline_misses << '/'
              << measured_callbacks << " allocations=0\n";
    looper.stop();
}

}  // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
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
        test_identity_bounds_and_constructor_validation();
        test_saved_loop_load_snapshot_and_state_guards();
        test_saved_loop_file_layers_playback_limits_and_allocation_safety();
        test_mono_stereo_record_play_and_layout_guard();
        test_stereo_isolation_and_dry_passthrough();
        test_reverse_and_half_speed_interpolation();
        test_double_speed_playback_and_capture_defaults();
        test_playback_level_range_and_loop_return_only();
        test_project_phrase_looper_cut_filters();
        test_play_once_forward_reverse_and_dry_passthrough();
        test_play_once_half_speed_and_callback_splits();
        test_play_once_process_does_not_allocate();
        test_single_play_finishes_each_supported_transport_state();
        test_single_play_process_does_not_allocate();
        test_half_speed_recording_captures_every_other_input_frame();
        test_overdub_undo_redo_record_replacement_and_clear();
        test_doubler_level_attenuates_earlier_overdub_layers();
        test_doubler_extends_a_long_overdub_from_the_original_loop();
        test_double_during_first_pass_saves_and_starts_overdub();
        test_first_pass_double_snapshot_is_bounded_and_undoable_at_capacity();
        test_stop_cancels_first_pass_double_snapshot_without_losing_take();
        test_quantized_first_pass_double_waits_for_record_stop_boundary();
        test_double_loop_duplicates_as_two_consecutive_copies();
        test_double_loop_rejects_empty_busy_and_over_capacity_without_mutation();
        test_double_loop_accepts_exact_capacity_boundary();
        test_double_loop_during_playback_is_incremental_and_undoable();
        test_cut_at_playhead_keeps_prefix_and_supports_undo_redo();
        test_cut_after_frames_boundaries_undo_redo_and_recut();
        test_cut_after_frames_playback_and_recording_states();
        test_cut_history_transitions_to_later_edits();
        test_cut_after_frames_is_allocation_free_and_audio_stays_finite();
        test_short_cut_replaces_from_playhead_and_is_undoable();
        test_short_cut_rejects_unsupported_transport_and_does_not_allocate();
        test_capacity_reset_and_invalid_samples();
        test_non_finite_samples_are_sanitized();
        test_auto_record_triggers_at_threshold_and_captures_crossing_frame();
        test_auto_record_starts_replacement_with_undoable_previous_loop();
        test_process_does_not_allocate();
        test_quantization_is_opt_in_and_disabled_controls_remain_immediate();
        test_speed_change_quantization_waits_for_project_measure_boundary();
        test_speed_change_quantization_replaces_or_flushes_pending_request();
        test_queued_speed_change_process_does_not_allocate();
        test_single_play_quantized_recording_starts_at_stop_boundary();
        test_double_and_cut_reject_pending_quantized_start();
        test_quantized_record_and_stop_snap_to_selected_grid();
        test_quantized_auto_record_and_disable_cancels_pending_actions();
        test_quantized_process_does_not_allocate();
        report_single_play_budget_profile();
        report_saved_loop_file_layers_budget_profile();
        report_recording_budget_profile(false);
        report_recording_budget_profile(true);
        report_playback_double_budget_profile();
        std::cout << "All looper tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::cerr << "Looper test failure: " << error.what() << '\n';
        return 1;
    }
}
