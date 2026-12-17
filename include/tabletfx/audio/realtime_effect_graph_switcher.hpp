#pragma once

#include "tabletfx/audio/realtime_effect_chain.hpp"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <span>

namespace tabletfx::audio {

struct GraphTailPolicy final {
    enum class Mode : std::uint8_t {
        Cut,
        Drain,
    };

    Mode mode = Mode::Cut;
    std::size_t maximum_frames = 0U;
    std::size_t quiet_frames = 0U;
    float silence_threshold = 1.0e-5F;

    [[nodiscard]] static constexpr GraphTailPolicy cut() noexcept {
        return {};
    }

    [[nodiscard]] static constexpr GraphTailPolicy drain(
        std::size_t maximum_frames, std::size_t quiet_frames,
        float silence_threshold = 1.0e-5F) noexcept {
        return {Mode::Drain, maximum_frames, quiet_frames, silence_threshold};
    }
};

// Hands a prepared graph to the audio thread at a block boundary, renders both
// graphs briefly, then cuts or drains the old graph before reclamation.
// The host owns three workspaces and both graph objects. No graph is constructed
// or destroyed and no audio-format conversion occurs in process().
class RealtimeEffectGraphSwitcher final {
public:
    static constexpr std::size_t kCrossfadeFrames = 256U;
    static constexpr std::size_t kTailRampFrames = 256U;

    enum class State : std::uint32_t {
        Unconfigured,
        Initializing,
        Idle,
        Preparing,
        Pending,
        Fading,
        DrainingTail,
        Retired,
        Reclaiming,
    };

    RealtimeEffectGraphSwitcher() noexcept = default;
    RealtimeEffectGraphSwitcher(const RealtimeEffectGraphSwitcher&) = delete;
    RealtimeEffectGraphSwitcher& operator=(
        const RealtimeEffectGraphSwitcher&) = delete;

    // Call before playback starts. The graph and all its processors must remain
    // alive until take_retired_graph() returns them to the control thread.
    [[nodiscard]] bool set_initial_graph(RealtimeGraphProcessor& graph) noexcept {
        if (!atomics_lock_free()) return false;
        State expected = State::Unconfigured;
        if (!state_.compare_exchange_strong(
                expected, State::Initializing,
                std::memory_order_acq_rel, std::memory_order_acquire)) {
            return false;
        }
        active_ = &graph;
        current_graph_.store(&graph, std::memory_order_release);
        state_.store(State::Idle, std::memory_order_release);
        return true;
    }

    // Submit a fully configured replacement from a non-audio thread. The
    // caller keeps ownership; a second request is rejected until the old graph
    // has been reclaimed. A successful request is applied at a later block
    // boundary, never while processing an effect.
    [[nodiscard]] bool request_graph(
        RealtimeGraphProcessor& replacement,
        GraphTailPolicy tail_policy = GraphTailPolicy::cut()) noexcept {
        if (current_graph_.load(std::memory_order_acquire) == &replacement) {
            return false;
        }
        if (!tail_policy_valid(tail_policy)) return false;
        State expected = State::Idle;
        if (!state_.compare_exchange_strong(
                expected, State::Preparing,
                std::memory_order_acq_rel, std::memory_order_acquire)) {
            return false;
        }
        tail_policy_ = tail_policy;
        pending_graph_.store(&replacement, std::memory_order_relaxed);
        state_.store(State::Pending, std::memory_order_release);
        return true;
    }

    // The control thread calls this after the fade. It is the only path that
    // transfers the old graph back to its owner for reuse or destruction.
    [[nodiscard]] RealtimeGraphProcessor* take_retired_graph() noexcept {
        State expected = State::Retired;
        if (!state_.compare_exchange_strong(
                expected, State::Reclaiming,
                std::memory_order_acq_rel, std::memory_order_acquire)) {
            return nullptr;
        }
        RealtimeGraphProcessor* const retired =
            retired_graph_.exchange(nullptr, std::memory_order_acq_rel);
        state_.store(State::Idle, std::memory_order_release);
        return retired;
    }

    [[nodiscard]] RealtimeGraphProcessor* current_graph() const noexcept {
        return current_graph_.load(std::memory_order_acquire);
    }

    [[nodiscard]] State state() const noexcept {
        return state_.load(std::memory_order_acquire);
    }

    // Check during control-thread setup. Unsupported ABIs must not start this
    // handoff on the audio callback if any pointer/state atomic uses a lock.
    [[nodiscard]] bool atomics_lock_free() const noexcept {
        return state_.is_lock_free() && current_graph_.is_lock_free() &&
            pending_graph_.is_lock_free() && retired_graph_.is_lock_free();
    }

    // Workspace is caller-owned and allocated before playback: one old-graph
    // audio block and one reduced-wet scratch block per graph. The output block
    // holds the replacement graph. At 128-frame stereo, extra workspace is
    // 3 KiB. This is float32 memory movement, not ADC/DAC conversion.
    [[nodiscard]] static constexpr std::size_t workspace_bytes(
        std::size_t sample_count) noexcept {
        constexpr std::size_t bytes_per_sample = 3U * sizeof(float);
        return sample_count > std::numeric_limits<std::size_t>::max() /
                                  bytes_per_sample
            ? std::numeric_limits<std::size_t>::max()
            : sample_count * bytes_per_sample;
    }

    [[nodiscard]] std::size_t storage_bytes() const noexcept {
        return sizeof(*this);
    }

    // input and output are float32 spans at the host boundary. Conversion from
    // endpoint PCM happens before this call and conversion back happens after
    // it, exactly once per endpoint buffer. The caller provides all workspaces
    // before playback; this method allocates nothing and adds no fixed latency.
    [[nodiscard]] bool process(
        std::span<const float> input, std::span<float> output,
        std::uint16_t channels, std::span<float> active_audio,
        std::span<float> active_dry_scratch,
        std::span<float> replacement_dry_scratch) noexcept {
        if ((channels != 1U && channels != 2U) || input.empty() ||
            input.size() % channels != 0U || output.size() != input.size() ||
            !input_output_ranges_valid(input, output) ||
            active_audio.size() < input.size() ||
            active_dry_scratch.size() < input.size() ||
            replacement_dry_scratch.size() < input.size()) {
            return false;
        }

        State observed = state_.load(std::memory_order_acquire);
        if (observed == State::Unconfigured ||
            observed == State::Initializing) {
            return false;
        }
        if (observed == State::Pending) {
            RealtimeGraphProcessor* const replacement =
                pending_graph_.exchange(nullptr, std::memory_order_acq_rel);
            if (replacement == nullptr) {
                return false;
            }
            transition_from_ = active_;
            transition_to_ = replacement;
            remaining_frames_ = kCrossfadeFrames;
            state_.store(State::Fading, std::memory_order_release);
            observed = State::Fading;
        }

        if (observed == State::Fading) {
            return process_fade(input, output, channels, active_audio,
                                active_dry_scratch,
                                replacement_dry_scratch);
        }
        if (observed == State::DrainingTail) {
            return process_tail(input, output, channels, active_audio,
                                active_dry_scratch,
                                replacement_dry_scratch);
        }
        if (active_ == nullptr) {
            return false;
        }

        if (input.data() != output.data()) {
            std::copy(input.begin(), input.end(), output.begin());
        }
        if (!active_->process(output.first(input.size()), channels,
                              active_dry_scratch.first(input.size()))) {
            return false;
        }
        return true;
    }

    [[nodiscard]] static bool input_output_ranges_valid(
        std::span<const float> input, std::span<float> output) noexcept {
        if (input.data() == output.data()) return true;
        const auto input_begin = reinterpret_cast<std::uintptr_t>(input.data());
        const auto output_begin = reinterpret_cast<std::uintptr_t>(output.data());
        const auto max_address = std::numeric_limits<std::uintptr_t>::max();
        const auto input_bytes = static_cast<std::uintmax_t>(input.size_bytes());
        const auto output_bytes = static_cast<std::uintmax_t>(output.size_bytes());
        if (input_bytes > static_cast<std::uintmax_t>(max_address - input_begin) ||
            output_bytes > static_cast<std::uintmax_t>(max_address - output_begin)) {
            return false;
        }
        const auto input_end = input_begin + static_cast<std::uintptr_t>(input_bytes);
        const auto output_end = output_begin + static_cast<std::uintptr_t>(output_bytes);
        return input_end <= output_begin || output_end <= input_begin;
    }

private:
    [[nodiscard]] static bool tail_policy_valid(
        const GraphTailPolicy& policy) noexcept {
        if (policy.mode == GraphTailPolicy::Mode::Cut) return true;
        return policy.mode == GraphTailPolicy::Mode::Drain &&
            policy.maximum_frames >= 2U * kTailRampFrames &&
            policy.quiet_frames > 0U &&
            std::isfinite(policy.silence_threshold) &&
            policy.silence_threshold > 0.0F;
    }

    void retire_transition_graph() noexcept {
        RealtimeGraphProcessor* const retired = transition_from_;
        transition_from_ = nullptr;
        transition_to_ = nullptr;
        retired_graph_.store(retired, std::memory_order_release);
        state_.store(State::Retired, std::memory_order_release);
    }

    [[nodiscard]] bool process_fade(
        std::span<const float> input, std::span<float> output,
        std::uint16_t channels, std::span<float> active_audio,
        std::span<float> active_dry_scratch,
        std::span<float> replacement_dry_scratch) noexcept {
        if (transition_from_ == nullptr || transition_to_ == nullptr ||
            remaining_frames_ == 0U) {
            return false;
        }

        const std::size_t frames = input.size() / channels;
        const std::size_t fade_frames = std::min(frames, remaining_frames_);
        const std::size_t fade_samples = fade_frames * channels;
        if (input.data() != output.data()) {
            std::copy(input.begin(), input.end(), output.begin());
        }
        std::copy_n(input.begin(), fade_samples, active_audio.begin());

        if (!transition_from_->process(
                active_audio.first(fade_samples), channels,
                active_dry_scratch.first(fade_samples)) ||
            !transition_to_->process(
                output.first(input.size()), channels,
                replacement_dry_scratch.first(input.size()))) {
            return false;
        }

        const std::size_t completed_frames = kCrossfadeFrames - remaining_frames_;
        for (std::size_t frame = 0U; frame < fade_frames; ++frame) {
            const float new_gain = static_cast<float>(completed_frames + frame) /
                static_cast<float>(kCrossfadeFrames - 1U);
            const float old_gain = 1.0F - new_gain;
            for (std::uint16_t channel = 0U; channel < channels; ++channel) {
                const std::size_t sample = frame * channels + channel;
                output[sample] = active_audio[sample] * old_gain +
                    output[sample] * new_gain;
            }
        }

        remaining_frames_ -= fade_frames;
        if (remaining_frames_ == 0U) {
            active_ = transition_to_;
            transition_to_ = nullptr;
            current_graph_.store(active_, std::memory_order_release);
            if (tail_policy_.mode == GraphTailPolicy::Mode::Drain) {
                tail_frames_ = 0U;
                tail_quiet_frames_ = 0U;
                tail_ramp_frames_ = 0U;
                state_.store(State::DrainingTail, std::memory_order_release);
            } else {
                retire_transition_graph();
            }
        }
        return true;
    }

    [[nodiscard]] bool process_tail(
        std::span<const float> input, std::span<float> output,
        std::uint16_t channels, std::span<float> active_audio,
        std::span<float> active_dry_scratch,
        std::span<float> replacement_dry_scratch) noexcept {
        if (active_ == nullptr || transition_from_ == nullptr ||
            tail_frames_ >= tail_policy_.maximum_frames) {
            return false;
        }

        if (input.data() != output.data()) {
            std::copy(input.begin(), input.end(), output.begin());
        }
        if (!active_->process(output.first(input.size()), channels,
                              replacement_dry_scratch.first(input.size()))) {
            return false;
        }

        const std::size_t frames = input.size() / channels;
        const std::size_t drain_frames = std::min(
            frames, tail_policy_.maximum_frames - tail_frames_);
        const std::size_t drain_samples = drain_frames * channels;
        std::fill_n(active_audio.begin(), drain_samples, 0.0F);
        if (!transition_from_->process(
                active_audio.first(drain_samples), channels,
                active_dry_scratch.first(drain_samples))) {
            return false;
        }

        float peak = 0.0F;
        const std::size_t fade_out_start =
            tail_policy_.maximum_frames - kTailRampFrames;
        for (std::size_t frame = 0U; frame < drain_frames; ++frame) {
            const std::size_t elapsed = tail_ramp_frames_ + frame;
            const float fade_in_gain = static_cast<float>(std::min(
                elapsed, kTailRampFrames - 1U)) /
                static_cast<float>(kTailRampFrames - 1U);
            const std::size_t tail_position = tail_frames_ + frame;
            float fade_out_gain = 1.0F;
            if (tail_position >= fade_out_start) {
                const std::size_t remaining =
                    tail_policy_.maximum_frames - 1U - tail_position;
                fade_out_gain = static_cast<float>(remaining) /
                    static_cast<float>(kTailRampFrames - 1U);
            }
            const float tail_gain = fade_in_gain * fade_out_gain;
            for (std::uint16_t channel = 0U; channel < channels; ++channel) {
                const std::size_t sample = frame * channels + channel;
                const float tail_sample = active_audio[sample];
                peak = std::max(peak, std::abs(tail_sample));
                output[sample] += tail_sample * tail_gain;
            }
        }

        tail_ramp_frames_ = std::min(
            kTailRampFrames, tail_ramp_frames_ + drain_frames);
        tail_frames_ += drain_frames;
        if (peak <= tail_policy_.silence_threshold) {
            tail_quiet_frames_ += drain_frames;
        } else {
            tail_quiet_frames_ = 0U;
        }
        if (tail_frames_ >= tail_policy_.maximum_frames ||
            tail_quiet_frames_ >= tail_policy_.quiet_frames) {
            retire_transition_graph();
        }
        return true;
    }

    std::atomic<State> state_{State::Unconfigured};
    std::atomic<RealtimeGraphProcessor*> current_graph_{nullptr};
    std::atomic<RealtimeGraphProcessor*> pending_graph_{nullptr};
    std::atomic<RealtimeGraphProcessor*> retired_graph_{nullptr};
    RealtimeGraphProcessor* active_ = nullptr;
    RealtimeGraphProcessor* transition_from_ = nullptr;
    RealtimeGraphProcessor* transition_to_ = nullptr;
    GraphTailPolicy tail_policy_{};
    std::size_t remaining_frames_ = 0U;
    std::size_t tail_frames_ = 0U;
    std::size_t tail_quiet_frames_ = 0U;
    std::size_t tail_ramp_frames_ = 0U;
};

} // namespace tabletfx::audio
