#include "tabletfx/effects.hpp"
#include "tabletfx/audio/realtime_effect_chain.hpp"
#include "tabletfx/audio/realtime_effect_graph_switcher.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <memory>
#include <new>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::atomic<std::size_t> allocation_count{0};

class TestChainEffect final : public tabletfx::Effect {
public:
    explicit TestChainEffect(float gain) noexcept : gain_(gain) {}

    [[nodiscard]] std::string_view id() const noexcept override { return "test-chain"; }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override { return sizeof(*this); }

    void process(std::span<float> samples, std::uint16_t) noexcept override {
        ++process_calls;
        for (float& sample : samples) {
            sample *= gain_;
        }
    }

    void process_with_guide(std::span<float> samples, std::uint16_t channels,
                            std::span<const float> guide,
                            std::uint16_t guide_channels) noexcept override {
        ++guide_calls;
        last_guide_channels = guide_channels;
        last_guide_frames = guide.size() / guide_channels;
        process(samples, channels);
    }

    void process_bypassed(std::span<float>, std::uint16_t) noexcept override {
        ++bypassed_calls;
    }

    void reset() noexcept override { ++reset_calls; }
    void reset_modulation_phase() noexcept override { ++phase_reset_calls; }

    std::size_t process_calls = 0U;
    std::size_t guide_calls = 0U;
    std::size_t bypassed_calls = 0U;
    std::size_t reset_calls = 0U;
    std::size_t phase_reset_calls = 0U;
    std::uint16_t last_guide_channels = 0U;
    std::size_t last_guide_frames = 0U;

private:
    float gain_;
};

class TailProbeEffect final : public tabletfx::Effect {
public:
    [[nodiscard]] std::string_view id() const noexcept override {
        return "tail-probe";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    void process(std::span<float> samples, std::uint16_t) noexcept override {
        for (float& sample : samples) {
            if (std::abs(sample) > 1.0e-6F) {
                tail_ = sample * 0.25F;
            } else {
                sample = tail_;
                tail_ *= 0.99F;
            }
        }
    }

private:
    float tail_ = 0.0F;
};

class LfoProbeEffect final : public tabletfx::Effect {
public:
    [[nodiscard]] std::string_view id() const noexcept override {
        return "lfo-probe";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    void process(std::span<float>, std::uint16_t) noexcept override {}
    void process_with_lfo1(std::span<float> samples, std::uint16_t channels,
                           const tabletfx::Lfo1Block& lfo1) noexcept override {
        ++calls;
        const std::size_t frames = samples.size() / channels;
        captured_frames = std::min(frames, phases.size());
        for (std::size_t frame = 0U; frame < captured_frames; ++frame) {
            phases[frame] = lfo1.phase_at(frame);
        }
    }

    std::array<double, 128U> phases{};
    std::size_t calls = 0U;
    std::size_t captured_frames = 0U;
};

void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

void test_gain() {
    tabletfx::Gain gain(-6.0F);
    std::vector<float> samples{1.0F, -1.0F, 0.5F, -0.5F};
    gain.process(samples, 2);
    const float expected = std::pow(10.0F, -6.0F / 20.0F);
    require(std::abs(samples[0] - expected) < 1.0e-5F, "gain does not match dB value");
    require(std::abs(samples[1] + expected) < 1.0e-5F, "gain stereo channel mismatch");
}

void test_soft_drive_live_edits() {
    tabletfx::SoftDrive drive(3.0F);
    std::array<float, 24> audio;
    audio.fill(0.25F);
    const auto before = allocation_count.load(std::memory_order_relaxed);
    drive.ramp_drive(1.0F, 4);
    drive.process(std::span(audio).first(4), 2);
    drive.ramp_drive(1.0F, 4); // Duplicate change must not restart the ramp.
    drive.process(std::span(audio).subspan(4, 6), 2);
    drive.ramp_drive(5.0F, 4);
    drive.process(std::span(audio).subspan(10, 4), 2);
    drive.ramp_drive(1.0F, 4); // Retarget from the audible 3x.
    drive.process(std::span(audio).subspan(14), 2);
    const auto after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "live drive edit allocated");
    constexpr float gains[] = {2.5F, 2, 1.5F, 1, 1, 2, 3, 2.5F, 2, 1.5F, 1, 1};
    for (std::size_t i = 0; i < audio.size(); ++i) {
        const float gain = gains[i / 2];
        const float expected = gain == 1 ? 0.25F : std::tanh(0.25F * gain) / std::tanh(gain);
        require(std::abs(audio[i] - expected) < 1e-6F, "incorrect stereo drive ramp");
    }
}

void test_gate_and_drive_are_finite() {
    tabletfx::NoiseGate gate(48000.0F, -45.0F, -72.0F, 1.0F, 50.0F);
    tabletfx::SoftDrive drive(4.0F);
    std::vector<float> samples(4096);
    for (std::size_t i = 0; i < samples.size(); ++i) {
        samples[i] = static_cast<float>(std::sin(static_cast<double>(i) * 0.07) * 0.25);
    }
    gate.process(samples, 2);
    drive.process(samples, 2);
    for (float sample : samples) {
        require(std::isfinite(sample), "processor emitted a non-finite sample");
    }
}

void test_delay_impulse_position() {
    tabletfx::Delay delay(1000.0F, 1, 1000.0F, 2.0F, 0.0F, 1.0F);
    std::vector<float> samples(8, 0.0F);
    samples[0] = 1.0F;
    delay.process(samples, 1);
    require(std::abs(samples[2] - 1.0F) < 1.0e-6F, "delay impulse appeared at the wrong sample");
    for (std::size_t i : {std::size_t{0}, std::size_t{1}, std::size_t{3}, std::size_t{4}}) {
        require(std::abs(samples[i]) < 1.0e-6F, "unexpected delay output sample");
    }
}

void test_effect_processing_allocates_nothing() {
    tabletfx::Gain gain(3.0F);
    tabletfx::NoiseGate gate(48000.0F, -48.0F);
    tabletfx::SoftDrive drive(3.0F);
    tabletfx::Delay delay(48000.0F, 2, 2000.0F);
    require(delay.memory_bytes() >= sizeof(delay) + 96000U * 2U * sizeof(float),
            "delay memory estimate must include its owned delay line");
    std::vector<float> samples(256 * 2, 0.1F);
    const auto before = allocation_count.load(std::memory_order_relaxed);
    gain.process(samples, 2);
    gate.process(samples, 2);
    drive.process(samples, 2);
    delay.process(samples, 2);
    const auto after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "an effect allocated memory during process()");
}

void test_wav_float_round_trip() {
    const auto nonce = std::to_string(std::chrono::steady_clock::now().time_since_epoch().count());
    const auto path = std::filesystem::temp_directory_path() / ("tabletfx-" + nonce + ".wav");
    const tabletfx::AudioBuffer input{48000, 2, {0.0F, 1.0F, -1.0F, 0.25F, -0.25F, 0.75F}};
    tabletfx::write_wav_float32(path, input);
    const tabletfx::AudioBuffer output = tabletfx::read_wav(path);
    std::filesystem::remove(path);
    require(output.sample_rate == input.sample_rate, "WAV sample rate did not round-trip");
    require(output.channels == input.channels, "WAV channel count did not round-trip");
    require(output.interleaved.size() == input.interleaved.size(), "WAV frame count did not round-trip");
    for (std::size_t i = 0; i < input.interleaved.size(); ++i) {
        require(output.interleaved[i] == input.interleaved[i], "WAV float sample changed during round-trip");
    }
}

void test_realtime_effect_chain_defaults_and_bypass() {
    tabletfx::audio::RealtimeEffectChain chain;
    TestChainEffect first(2.0F);
    TestChainEffect second(0.5F);
    require(chain.size() == 0U, "new real-time chain must start empty");
    require(chain.add(first), "real-time chain rejected its first stage");
    require(chain.add(second, true), "real-time chain rejected its second stage");
    require(!chain.enabled(0U) && chain.enabled(1U),
            "new stages must be bypassed unless explicitly enabled");
    require(chain.effect_id(0U) == "test-chain" && chain.effect_id(2U).empty(),
            "real-time chain stage lookup is incorrect");
    require(chain.storage_bytes() == sizeof(chain),
            "real-time chain storage estimate must include its fixed stage array");
    require(chain.processor_bytes() == first.memory_bytes() + second.memory_bytes(),
            "real-time chain processor memory estimate is incorrect");

    std::array<float, 4U> samples{0.25F, -0.5F, 0.75F, -1.0F};
    require(chain.process(samples, 2U), "real-time chain rejected stereo audio");
    require(samples == std::array<float, 4U>{0.125F, -0.25F, 0.375F, -0.5F},
            "default bypass changed the signal or active stages ran out of order");
    require(first.process_calls == 0U && first.bypassed_calls == 1U &&
                second.process_calls == 1U,
            "real-time chain did not dispatch active and bypassed stages correctly");

    require(chain.set_enabled(0U, true), "real-time chain could not enable a stage");
    require(chain.set_enabled(1U, false), "real-time chain could not bypass a stage");
    require(!chain.set_enabled(8U, true), "real-time chain accepted an invalid stage index");
    require(chain.enabled(0U) && !chain.enabled(1U),
            "real-time chain enable state did not update");
    std::array<float, 512U> switched_samples{};
    std::array<float, 512U> switch_scratch{};
    for (std::size_t frame = 0U; frame < switched_samples.size() / 2U; ++frame) {
        switched_samples[frame * 2U] = 0.25F;
        switched_samples[frame * 2U + 1U] = -0.5F;
    }
    require(chain.process(switched_samples, 2U, switch_scratch),
            "real-time chain rejected stereo audio during enable transitions");
    require(switched_samples[switched_samples.size() - 2U] == 0.5F &&
                switched_samples.back() == -1.0F,
            "real-time chain did not apply the selected stage");
    chain.reset();
    chain.reset_modulation_phase();
    require(first.reset_calls == 1U && second.reset_calls == 1U &&
                first.phase_reset_calls == 1U && second.phase_reset_calls == 1U,
            "real-time chain reset was not forwarded to every stage");
}

void test_realtime_effect_chain_switches_without_audible_gap() {
    using tabletfx::audio::RealtimeEffectChain;
    constexpr std::size_t frames_per_block = 64U;
    constexpr std::size_t samples_per_block = frames_per_block * 2U;
    constexpr std::size_t transition_frames = 256U;

    RealtimeEffectChain chain;
    TestChainEffect effect(2.0F);
    require(chain.add(effect), "switching chain setup failed");
    std::array<float, samples_per_block> audio{};
    std::array<float, samples_per_block> scratch{};
    float previous_left = 0.25F;
    float previous_right = 0.25F;
    float largest_step = 0.0F;
    bool callback_allocations_free = true;
    const auto check_block = [&](bool provide_scratch = true) {
        audio.fill(0.25F);
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        const bool processed = provide_scratch
            ? chain.process(audio, 2U, scratch)
            : chain.process(audio, 2U);
        callback_allocations_free = callback_allocations_free &&
            allocation_count.load(std::memory_order_relaxed) == allocations_before;
        require(processed,
                "switching chain rejected a block with transition scratch");
        for (std::size_t frame = 0U; frame < frames_per_block; ++frame) {
            const float left = audio[frame * 2U];
            const float right = audio[frame * 2U + 1U];
            require(std::abs(left) > 0.24F && std::abs(right) > 0.24F,
                    "effect switching introduced a silent or near-silent frame");
            largest_step = std::max(largest_step,
                std::max(std::abs(left - previous_left),
                         std::abs(right - previous_right)));
            previous_left = left;
            previous_right = right;
        }
    };

    check_block();
    require(chain.set_enabled(0U, true),
            "switching chain could not request enable");
    check_block(false);
    for (std::size_t block = 0U; block < transition_frames / frames_per_block;
         ++block) {
        if (block == 0U) continue;
        check_block();
    }
    require(std::abs(previous_left - 0.5F) < 1.0e-6F,
            "enable transition did not reach the processed signal");

    require(chain.set_enabled(0U, false),
            "switching chain could not request bypass");
    for (std::size_t block = 0U; block < transition_frames / frames_per_block;
         ++block) {
        check_block();
    }
    require(std::abs(previous_left - 0.25F) < 1.0e-6F,
            "bypass transition did not return to the dry signal");
    require(largest_step <= 0.002F,
            "effect switching introduced an abrupt sample discontinuity");
    require(effect.process_calls == 4U && effect.bypassed_calls == 5U,
            "effect or bypass-tail processing stopped during switching");
    require(callback_allocations_free,
            "effect switching allocated memory in the real-time callback");
}

void test_realtime_graph_switcher_crossfades_without_a_gap() {
    using tabletfx::audio::RealtimeEffectChain;
    using tabletfx::audio::RealtimeEffectGraphSwitcher;
    constexpr std::size_t channels = 2U;
    constexpr std::size_t max_samples = 512U * channels;
    constexpr float input_value = 0.6F;

    const auto run_block_size = [=](std::size_t block_frames) {
        RealtimeEffectChain old_graph;
        RealtimeEffectChain new_graph;
        TestChainEffect old_effect(1.0F);
        TestChainEffect new_effect(0.5F);
        require(old_graph.add(old_effect, true) && new_graph.add(new_effect, true),
                "graph-switch test setup failed to add effects");

        RealtimeEffectGraphSwitcher switcher;
        require(switcher.set_initial_graph(old_graph),
                "graph switcher rejected its initial graph");
        require(switcher.atomics_lock_free(),
                "graph switcher accepted a non-lock-free realtime ABI");
        std::array<float, max_samples> input{};
        std::array<float, max_samples> output{};
        std::array<float, max_samples> old_buffer{};
        std::array<float, max_samples> old_dry{};
        std::array<float, max_samples> new_dry{};
        output.fill(1.0F);
        require(!switcher.process(
                    std::span<const float>(input).first(8U),
                    std::span<float>(output).first(8U), channels,
                    std::span<float>(old_buffer).first(7U),
                    std::span<float>(old_dry).first(8U),
                    std::span<float>(new_dry).first(8U)) &&
                    std::all_of(output.begin(), output.begin() + 8,
                                [](float sample) { return sample == 1.0F; }) &&
                    old_effect.process_calls == 0U,
                "short workspace changed output or invoked an effect");
        const auto process_block = [&](std::size_t frames,
                                       std::size_t completed_frames,
                                       bool steady_state = false,
                                       bool old_state = false) {
            const std::size_t samples = frames * channels;
            for (std::size_t frame = 0U; frame < frames; ++frame) {
                const float sample = input_value + 0.1F * std::sin(
                    static_cast<float>(frame) * 0.2F);
                input[frame * channels] = sample;
                input[frame * channels + 1U] = sample;
            }
            const auto before = allocation_count.load(std::memory_order_relaxed);
            const bool processed = switcher.process(
                std::span<const float>(input).first(samples),
                std::span<float>(output).first(samples), channels,
                std::span<float>(old_buffer).first(samples),
                std::span<float>(old_dry).first(samples),
                std::span<float>(new_dry).first(samples));
            const bool no_callback_allocations =
                allocation_count.load(std::memory_order_relaxed) == before;
            require(processed, "graph switcher rejected a valid audio block");
            require(no_callback_allocations,
                    "graph switch callback allocated memory");
            for (std::size_t frame = 0U; frame < frames; ++frame) {
                const std::size_t progress = completed_frames + frame;
                const float source = input[frame * channels];
                const float new_sample = source * 0.5F;
                const float expected = old_state ? source : steady_state
                    ? new_sample : progress <
                        RealtimeEffectGraphSwitcher::kCrossfadeFrames
                    ? source + (new_sample - source) *
                        static_cast<float>(progress) /
                            static_cast<float>(RealtimeEffectGraphSwitcher::
                                kCrossfadeFrames - 1U)
                    : new_sample;
                for (std::size_t channel = 0U; channel < channels; ++channel) {
                    const float actual = output[frame * channels + channel];
                    require(std::abs(actual - expected) < 1.0e-6F,
                            "graph switch output did not follow the sample crossfade");
                    require(std::abs(actual) > 0.2F,
                            "graph switch produced a silent or near-silent frame");
                }
            }
        };

        process_block(8U, 0U, false, true);
        require(switcher.request_graph(new_graph),
                "graph switcher rejected a prepared replacement graph");
        require(!switcher.request_graph(old_graph),
                "graph switcher accepted a second request while one was pending");
        require(switcher.take_retired_graph() == nullptr,
                "graph switcher retired the active graph before a handoff");

        const std::size_t measured_frames = std::max(
            block_frames, RealtimeEffectGraphSwitcher::kCrossfadeFrames);
        std::size_t completed_frames = 0U;
        while (completed_frames < measured_frames) {
            const std::size_t frames = std::min(
                block_frames, measured_frames - completed_frames);
            process_block(frames, completed_frames);
            completed_frames += frames;
            if (completed_frames <
                RealtimeEffectGraphSwitcher::kCrossfadeFrames) {
                require(switcher.state() ==
                            RealtimeEffectGraphSwitcher::State::Fading,
                        "replacement graph handoff skipped its fade state");
                require(!switcher.request_graph(new_graph),
                        "graph switcher accepted a second graph during its fade");
                require(switcher.take_retired_graph() == nullptr,
                        "old graph was released before the fade completed");
            }
        }

        require(switcher.current_graph() == &new_graph,
                "new graph did not become current after the crossfade");
        require(switcher.take_retired_graph() == &old_graph,
                "old graph was not returned for deferred reclamation after use ended");
        require(switcher.take_retired_graph() == nullptr,
                "old graph was returned more than once");
        require(old_effect.process_calls >= 2U && new_effect.process_calls >= 1U,
                "both graphs were not processed during the handoff");
        require(switcher.workspace_bytes(max_samples) ==
                    max_samples * sizeof(float) * 3U,
                "graph-switch workspace accounting is incorrect");

        process_block(std::min(block_frames, std::size_t{16U}), 0U, true);
        for (std::size_t sample = 0U;
             sample < std::min(block_frames, std::size_t{16U}) * channels;
             ++sample) {
            const float expected = input[sample] * 0.5F;
            require(std::abs(output[sample] - expected) < 1.0e-6F,
                    "steady-state processing did not use only the new graph");
        }
        require(new_effect.process_calls >= 2U,
                "steady-state processing did not continue on the new graph");
    };

    run_block_size(32U);
    run_block_size(64U);
    run_block_size(128U);
    run_block_size(256U);
    run_block_size(512U);
}

void test_realtime_graph_switcher_mono_and_in_place_processing() {
    using tabletfx::audio::RealtimeEffectChain;
    using tabletfx::audio::RealtimeEffectGraphSwitcher;
    RealtimeEffectChain graph;
    TestChainEffect effect(2.0F);
    require(graph.add(effect, true), "mono graph-switch setup failed");
    RealtimeEffectGraphSwitcher switcher;
    require(switcher.set_initial_graph(graph),
            "mono graph switcher rejected its initial graph");

    std::array<float, 16U> samples{};
    for (std::size_t index = 0U; index < 8U; ++index) {
        samples[index] = 0.125F * static_cast<float>(index + 1U);
    }
    const auto original = samples;
    std::array<float, 8U> active_audio{};
    std::array<float, 8U> active_dry{};
    std::array<float, 8U> replacement_dry{};
    require(!switcher.process(
                std::span<const float>(samples).first(8U),
                std::span<float>(samples).subspan(1U, 8U), 1U,
                active_audio, active_dry, replacement_dry) &&
                samples == original && effect.process_calls == 0U,
            "partially overlapping graph buffers were accepted or mutated");

    const auto before = allocation_count.load(std::memory_order_relaxed);
    const bool processed = switcher.process(
        std::span<const float>(samples).first(8U),
        std::span<float>(samples).first(8U), 1U,
        active_audio, active_dry, replacement_dry);
    const auto after = allocation_count.load(std::memory_order_relaxed);
    require(processed, "mono in-place graph processing failed");
    require(after == before,
            "mono in-place graph processing allocated memory");
    for (std::size_t index = 0U; index < 8U; ++index) {
        require(std::abs(samples[index] - original[index] * 2.0F) < 1.0e-6F,
                "mono in-place graph output was incorrect");
    }
}

void test_realtime_graph_switcher_drains_old_graph_tail() {
    using tabletfx::audio::GraphTailPolicy;
    using tabletfx::audio::RealtimeEffectChain;
    using tabletfx::audio::RealtimeEffectGraphSwitcher;
    constexpr std::uint16_t channels = 2U;
    constexpr std::size_t frames = 128U;
    constexpr std::size_t samples = frames * channels;

    RealtimeEffectChain old_graph;
    RealtimeEffectChain new_graph;
    TailProbeEffect tail_effect;
    TestChainEffect new_effect(0.5F);
    require(old_graph.add(tail_effect, true) && new_graph.add(new_effect, true),
            "tail-drain graph setup failed");
    RealtimeEffectGraphSwitcher switcher;
    require(switcher.set_initial_graph(old_graph),
            "tail-drain switcher rejected its initial graph");

    std::array<float, samples> input{};
    std::array<float, samples> output{};
    std::array<float, samples> old_audio{};
    std::array<float, samples> old_dry{};
    std::array<float, samples> new_dry{};
    input.fill(0.4F);
    const auto process_block = [&]() {
        const auto before = allocation_count.load(std::memory_order_relaxed);
        const bool processed = switcher.process(
            input, output, channels, old_audio, old_dry, new_dry);
        const auto after = allocation_count.load(std::memory_order_relaxed);
        require(processed, "tail-drain switcher rejected a valid block");
        require(after == before, "tail-drain callback allocated memory");
    };

    require(!switcher.request_graph(
                new_graph, GraphTailPolicy::drain(256U, 64U, 1.0e-5F)),
            "tail-drain accepted a cap too short for its fade-in/out ramps");
    require(!switcher.request_graph(
                new_graph, GraphTailPolicy::drain(512U, 0U, 1.0e-5F)),
            "tail-drain accepted an empty quiet window");
    require(switcher.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "invalid tail policy changed the graph-switcher state");
    require(switcher.request_graph(
                new_graph, GraphTailPolicy::drain(512U, 64U, 1.0e-5F)),
            "tail-drain graph request was rejected");
    process_block();
    require(switcher.state() == RealtimeEffectGraphSwitcher::State::Fading,
            "tail-drain request did not enter the fade state");
    process_block();
    require(switcher.state() == RealtimeEffectGraphSwitcher::State::DrainingTail,
            "old graph did not enter its tail-drain state");
    require(switcher.current_graph() == &new_graph &&
                switcher.take_retired_graph() == nullptr,
            "old graph was retired before its configured tail drain");

    for (std::size_t block = 0U; block < 4U; ++block) {
        process_block();
        if (block < 3U) {
            require(output.back() > 0.2F,
                    "old graph tail was not smoothly mixed with the new graph");
        } else {
            require(output[0U] > 0.2F &&
                        std::abs(output.back() - 0.2F) < 1.0e-6F,
                    "frame-capped tail did not fade smoothly to zero");
        }
        if (block < 3U) {
            require(switcher.state() ==
                        RealtimeEffectGraphSwitcher::State::DrainingTail &&
                        switcher.take_retired_graph() == nullptr,
                    "old graph tail ended before its maximum-frame bound");
        }
    }

    require(switcher.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "old graph tail did not retire at its configured frame cap");
    require(switcher.take_retired_graph() == &old_graph,
            "drained old graph was not returned for deferred reclamation");
    require(switcher.take_retired_graph() == nullptr,
            "drained old graph was returned more than once");
    process_block();
    for (float sample : output) {
        require(std::abs(sample - 0.2F) < 1.0e-6F,
                "steady state did not continue on the replacement graph");
    }
}

void test_realtime_graph_switcher_retires_quiet_tail_early() {
    using tabletfx::audio::GraphTailPolicy;
    using tabletfx::audio::RealtimeEffectChain;
    using tabletfx::audio::RealtimeEffectGraphSwitcher;
    constexpr std::uint16_t channels = 2U;
    constexpr std::size_t frames = 128U;
    constexpr std::size_t samples = frames * channels;

    RealtimeEffectChain old_graph;
    RealtimeEffectChain new_graph;
    TailProbeEffect tail_effect;
    TestChainEffect new_effect(0.5F);
    require(old_graph.add(tail_effect, true) && new_graph.add(new_effect, true),
            "quiet-tail graph setup failed");
    RealtimeEffectGraphSwitcher switcher;
    require(switcher.set_initial_graph(old_graph),
            "quiet-tail switcher rejected its initial graph");

    std::array<float, samples> input{};
    std::array<float, samples> output{};
    std::array<float, samples> old_audio{};
    std::array<float, samples> old_dry{};
    std::array<float, samples> new_dry{};
    input.fill(0.4F);
    const auto process_block = [&]() {
        const auto before = allocation_count.load(std::memory_order_relaxed);
        const bool processed = switcher.process(
            input, output, channels, old_audio, old_dry, new_dry);
        const auto after = allocation_count.load(std::memory_order_relaxed);
        require(processed, "quiet-tail switcher rejected a valid block");
        require(after == before, "quiet-tail callback allocated memory");
    };

    require(switcher.request_graph(
                new_graph, GraphTailPolicy::drain(4096U, 64U, 1.0e-5F)),
            "quiet-tail graph request was rejected");
    process_block();
    process_block();
    require(switcher.state() == RealtimeEffectGraphSwitcher::State::DrainingTail,
            "quiet-tail request did not enter its drain state");
    for (std::size_t block = 0U; block < 16U &&
         switcher.state() == RealtimeEffectGraphSwitcher::State::DrainingTail;
         ++block) {
        process_block();
    }
    require(switcher.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "quiet old graph did not retire after the configured quiet window");
    require(std::abs(output.back() - 0.2F) < 1.0e-5F,
            "quiet tail was not below threshold when retired");
    require(switcher.take_retired_graph() == &old_graph,
            "quiet old graph was not returned for deferred reclamation");
}

void test_realtime_effect_chain_rejects_invalid_layout_without_mutation() {
    tabletfx::audio::RealtimeEffectChain chain;
    TestChainEffect effect(2.0F);
    require(chain.add(effect, true), "real-time chain rejected test stage");
    std::array<float, 3U> samples{0.25F, -0.5F, 0.75F};
    const auto original = samples;
    require(!chain.process(samples, 0U), "real-time chain accepted zero channels");
    require(!chain.process(samples, 3U), "real-time chain accepted more than stereo");
    require(!chain.process(samples, 2U), "real-time chain accepted a partial frame");
    require(samples == original && effect.process_calls == 0U,
            "invalid real-time layout changed samples or dispatched an effect");
}

void test_realtime_effect_chain_supports_thirteen_stages() {
    using tabletfx::audio::RealtimeEffectChain;
    constexpr std::size_t expected_stages = 13U;
    require(RealtimeEffectChain::kMaxStages == expected_stages,
            "real-time chain capacity must match ToneGrid's 13-slot graph");

    std::vector<TestChainEffect> effects;
    effects.reserve(expected_stages + 1U);
    for (std::size_t index = 0U; index < expected_stages + 1U; ++index) {
        effects.emplace_back(1.01F);
    }
    tabletfx::audio::RealtimeEffectChain bounded;
    for (std::size_t index = 0U; index < expected_stages; ++index) {
        require(bounded.add(effects[index], true),
                "real-time chain rejected a stage below capacity");
    }
    require(!bounded.add(effects.back()), "real-time chain exceeded its fixed stage capacity");
    require(bounded.size() == expected_stages,
            "real-time chain did not retain all thirteen stages");

    std::array<float, 4U> samples{0.25F, -0.5F, 0.75F, -1.0F};
    const auto original = samples;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    const bool processed = bounded.process(samples, 2U);
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    require(processed,
            "real-time chain failed to process a thirteen-stage block");
    require(allocations_after == allocations_before,
            "thirteen-stage processing allocated in the callback");
    const float expected_gain = std::pow(1.01F, static_cast<float>(expected_stages));
    require(std::abs(samples[0] - original[0] * expected_gain) < 1.0e-5F,
            "thirteen-stage chain did not run every active effect");
    for (std::size_t index = 0U; index < expected_stages; ++index) {
        require(effects[index].process_calls == 1U,
                "real-time chain skipped a configured stage");
    }

    std::array<float, 128U> block{};
    std::array<float, 128U> scratch{};
    block.fill(0.1F);
    require(bounded.process(block, 2U, scratch),
            "thirteen-stage chain failed its continuity warmup block");

    const std::size_t transition_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    bool all_blocks_processed = true;
    bool remained_audible = true;
    float largest_adjacent_step = 0.0F;
    float previous_sample = block.back();
    for (const bool enabled : {false, true}) {
        for (std::size_t index = 0U; index < expected_stages; ++index) {
            all_blocks_processed = bounded.set_enabled(index, enabled) &&
                all_blocks_processed;
        }
        for (std::size_t transition_block = 0U; transition_block < 4U;
             ++transition_block) {
            block.fill(0.1F);
            all_blocks_processed = bounded.process(block, 2U, scratch) &&
                all_blocks_processed;
            for (float sample : block) {
                remained_audible = remained_audible &&
                    std::abs(sample) > 0.08F;
                largest_adjacent_step = std::max(
                    largest_adjacent_step, std::abs(sample - previous_sample));
                previous_sample = sample;
            }
        }
    }
    const std::size_t transition_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    require(all_blocks_processed,
            "thirteen-stage chain rejected an enable/bypass transition block");
    require(transition_allocations_after == transition_allocations_before,
            "thirteen-stage enable/bypass callbacks allocated");
    require(remained_audible && largest_adjacent_step < 0.005F,
            "thirteen-stage enable/bypass transition introduced a gap or click");
}

void test_realtime_effect_chain_per_block_mix() {
    using tabletfx::audio::RealtimeEffectChain;
    tabletfx::audio::RealtimeEffectChain chain;
    TestChainEffect effect(2.0F);
    require(chain.add(effect, true), "block-mix chain setup failed");
    require(chain.block_mix_percent(0U) == 100U,
            "block mix must default to 100% processed signal");
    require(!chain.set_block_mix_percent(0U, 101U) &&
                !chain.set_block_mix_percent(1U, 50U),
            "block mix accepted an invalid percentage or stage");

    std::array<float, 4U> samples{0.25F, -0.5F, 0.75F, -1.0F};
    const auto dry = samples;
    require(chain.process(samples, 2U),
            "100% block mix should not require a dry scratch buffer");
    require(samples == std::array<float, 4U>{0.5F, -1.0F, 1.5F, -2.0F},
            "100% block mix changed the processed signal");

    require(chain.set_block_mix_percent(0U, 50U),
            "chain could not set 50% block mix");
    samples = dry;
    require(!chain.process(samples, 2U) && samples == dry,
            "a reduced mix without scratch must reject before changing audio");
    std::array<float, 4U> scratch{};
    require(chain.process(samples, 2U, scratch),
            "chain rejected a reduced mix with sufficient scratch");
    require(samples == std::array<float, 4U>{0.375F, -0.75F, 1.125F, -1.5F},
            "50% block mix did not linearly blend dry and processed audio");

    require(chain.set_block_mix_percent(0U, 0U),
            "chain could not set 0% block mix");
    samples = dry;
    require(chain.process(samples, 2U, scratch) && samples == dry,
            "0% block mix did not restore the stage input");
    require(effect.process_calls == 3U,
            "0% block mix must continue advancing the enabled effect state");

    require(chain.set_block_mix_percent(0U, 50U) &&
                chain.set_enabled(0U, false),
            "could not prepare bypass/tail behavior check");
    std::array<float, 512U> transition_samples{};
    std::array<float, 512U> transition_scratch{};
    for (std::size_t frame = 0U; frame < transition_samples.size() / 2U; ++frame) {
        transition_samples[frame * 2U] = 1.0F;
        transition_samples[frame * 2U + 1U] = -1.0F;
    }
    require(chain.process(transition_samples, 2U, transition_scratch) &&
                transition_samples[transition_samples.size() - 2U] == 1.0F &&
                transition_samples.back() == -1.0F &&
                effect.bypassed_calls == 1U,
            "bypass transition did not reach dry audio or skipped tail dispatch");
    samples = {1.0F, -1.0F, 1.0F, -1.0F};
    const auto bypass_input = samples;
    require(chain.process(samples, 2U) && samples == bypass_input &&
                effect.bypassed_calls == 2U,
            "bypassed block mix changed ordinary bypass/tail handling");

    std::array<float, 2U> output{2.0F, 3.0F};
    const std::array<float, 2U> input{1.0F, -1.0F};
    const auto unchanged_wet = output;
    require(tabletfx::audio::apply_linear_block_mix(input, output, 50U) &&
                output == std::array<float, 2U>{1.5F, 1.0F},
            "linear block mix helper returned the wrong midpoint");
    require(tabletfx::audio::apply_linear_block_mix(input, output, 0U) &&
                output == input,
            "linear block mix helper failed at 0% wet");
    output = unchanged_wet;
    require(tabletfx::audio::apply_linear_block_mix(input, output, 100U) &&
                output == unchanged_wet,
            "linear block mix helper failed its 100% no-op");
    require(!tabletfx::audio::apply_linear_block_mix(input, output, 101U) &&
                !tabletfx::audio::apply_linear_block_mix(
                    std::span<const float>(input).first(1U), output, 50U),
            "linear block mix helper accepted invalid inputs");

    tabletfx::audio::RealtimeEffectChain guided_chain;
    TestChainEffect guided_effect(2.0F);
    require(guided_chain.add(guided_effect, true) &&
                guided_chain.set_block_mix_percent(0U, 50U),
            "guided block-mix chain setup failed");
    const std::array<float, 4U> detector{0.1F, 0.2F, 0.3F, 0.4F};
    samples = dry;
    require(guided_chain.process_with_detector(
                samples, 2U, detector, 2U, scratch) &&
                samples == std::array<float, 4U>{0.375F, -0.75F, 1.125F, -1.5F},
            "external-detector block mix did not blend processed audio");
    samples = dry;
    require(guided_chain.process_with_guide(
                samples, 2U, detector, 2U, scratch) &&
                samples == std::array<float, 4U>{0.375F, -0.75F, 1.125F, -1.5F},
            "guide-bus block mix did not blend processed audio");
}

void test_realtime_effect_chain_processing_allocates_nothing() {
    tabletfx::audio::RealtimeEffectChain chain;
    TestChainEffect first(1.01F);
    TestChainEffect second(0.99F);
    require(chain.add(first, true) && chain.add(second, true),
            "real-time chain setup failed");
    require(chain.set_block_mix_percent(0U, 50U) &&
                chain.set_block_mix_percent(1U, 0U),
            "real-time chain could not configure reduced block mixes");
    std::array<float, 256U> samples{};
    std::array<float, 256U> scratch{};
    samples.fill(0.1F);
    const auto before = allocation_count.load(std::memory_order_relaxed);
    bool processed = true;
    for (std::size_t block = 0U; block < 500U; ++block) {
        processed = chain.process(samples, 2U, scratch) && processed;
    }
    const auto after = allocation_count.load(std::memory_order_relaxed);
    require(processed, "real-time chain rejected a fixed stereo block");
    require(after == before, "real-time effect chain allocated while processing");
}

void test_realtime_effect_chain_lfo1_shares_phase_across_stages() {
    tabletfx::audio::RealtimeEffectChain chain;
    LfoProbeEffect first;
    LfoProbeEffect second;
    require(chain.configure_lfo1(8000.0F, 2.0F),
            "real-time chain rejected valid LFO1 settings");
    require(chain.add(first, true) && chain.add(second, true),
            "LFO1 chain setup failed");

    std::array<float, 80U> samples{};
    require(chain.process(std::span<float>(samples).first(32U), 1U),
            "LFO1 chain rejected first mono block");
    require(first.calls == 1U && second.calls == 1U &&
                first.captured_frames == 32U && second.captured_frames == 32U,
            "LFO1 context did not reach every active stage");
    for (std::size_t frame = 0U; frame < first.captured_frames; ++frame) {
        require(std::abs(first.phases[frame] - second.phases[frame]) < 1.0e-15,
                "active stages did not receive the same sample-aligned LFO1 phase");
        require(std::abs(first.phases[frame] -
                         static_cast<double>(frame) * 2.0 / 8000.0) < 1.0e-15,
                "LFO1 phase increment is incorrect");
    }

    require(chain.set_enabled(1U, false), "LFO1 stage could not be bypassed");
    require(chain.process(std::span<float>(samples).subspan(32U, 16U), 1U),
            "LFO1 chain rejected bypassed-stage block");
    require(second.calls == 1U,
            "bypassed LFO1 stage should not receive an active context");
    require(chain.set_enabled(1U, true), "LFO1 stage could not be re-enabled");
    require(chain.process(std::span<float>(samples).subspan(48U, 32U), 1U),
            "LFO1 chain rejected post-bypass block");
    require(std::abs(first.phases[0U] - 0.012) < 1.0e-15 &&
                std::abs(second.phases[0U] - 0.012) < 1.0e-15,
            "bypass changed or stopped the chain-level LFO1 clock");

    chain.reset_modulation_phase();
    require(chain.process(std::span<float>(samples).first(8U), 1U),
            "LFO1 chain rejected block after phase reset");
    require(first.phases[0U] == 0.0 && second.phases[0U] == 0.0,
            "chain modulation reset did not reset LFO1 phase");
    const float previous_rate = chain.lfo1_rate_hz();
    require(!chain.set_lfo1_rate_hz(0.0F) &&
                chain.lfo1_rate_hz() == previous_rate,
            "invalid LFO1 rate changed the configured source");
}

void test_realtime_effect_chain_synchronized_guide_dispatch() {
    tabletfx::audio::RealtimeEffectChain chain;
    TestChainEffect active(2.0F);
    TestChainEffect bypassed(3.0F);
    require(chain.add(active, true) && chain.add(bypassed, false),
            "guide-chain setup failed");

    std::array<float, 8U> program{0.1F, 0.2F, 0.2F, 0.3F,
                                  0.3F, 0.4F, 0.4F, 0.5F};
    const std::array<float, 4U> guide{0.7F, 0.8F, 0.9F, 1.0F};
    require(chain.process_with_guide(program, 2U, guide, 1U),
            "real-time chain rejected synchronized mono guide audio");
    require(program == std::array<float, 8U>{0.2F, 0.4F, 0.4F, 0.6F,
                                             0.6F, 0.8F, 0.8F, 1.0F},
            "guide processing did not preserve normal program-stage order");
    require(active.guide_calls == 1U && active.last_guide_channels == 1U &&
                active.last_guide_frames == 4U &&
                bypassed.guide_calls == 0U && bypassed.bypassed_calls == 1U,
            "synchronized guide was not delivered only to active stages");

    const auto unchanged = program;
    require(!chain.process_with_guide(program, 2U,
                                      std::span<const float>(guide).first(3U), 1U),
            "real-time chain accepted mismatched guide frame counts");
    require(!chain.process_with_guide(program, 2U, guide, 0U),
            "real-time chain accepted an invalid guide channel count");
    require(program == unchanged && active.guide_calls == 1U,
            "invalid guide layout mutated audio or dispatched a stage");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) {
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
        test_gain();
        test_soft_drive_live_edits();
        test_gate_and_drive_are_finite();
        test_delay_impulse_position();
        test_effect_processing_allocates_nothing();
        test_wav_float_round_trip();
        test_realtime_effect_chain_defaults_and_bypass();
        test_realtime_effect_chain_switches_without_audible_gap();
        test_realtime_graph_switcher_crossfades_without_a_gap();
        test_realtime_graph_switcher_mono_and_in_place_processing();
        test_realtime_graph_switcher_drains_old_graph_tail();
        test_realtime_graph_switcher_retires_quiet_tail_early();
        test_realtime_effect_chain_rejects_invalid_layout_without_mutation();
        test_realtime_effect_chain_supports_thirteen_stages();
        test_realtime_effect_chain_per_block_mix();
        test_realtime_effect_chain_processing_allocates_nothing();
        test_realtime_effect_chain_lfo1_shares_phase_across_stages();
        test_realtime_effect_chain_synchronized_guide_dispatch();
        std::cout << "All TabletFX offline DSP tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "TEST FAILURE: " << error.what() << '\n';
        return 1;
    }
}
