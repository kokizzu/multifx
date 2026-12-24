#pragma once

#include "tabletfx/audio/block_mix.hpp"
#include "tabletfx/audio/effect_switch_transition.hpp"
#include "tabletfx/audio/lfo1_controller.hpp"
#include "tabletfx/effect.hpp"

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx::audio {

// Minimal prepared-graph process contract used by the block-boundary
// switcher. A graph may wrap the fixed pedal chain with separate output DSP
// while keeping all state ownership and preparation off the callback.
class RealtimeGraphProcessor {
public:
    virtual ~RealtimeGraphProcessor() = default;
    [[nodiscard]] virtual bool process(
        std::span<float> interleaved, std::uint16_t channels,
        std::span<float> dry_scratch = {}) noexcept = 0;
};

// Fixed-capacity, non-owning serial chain for real-time callbacks. Build the
// chain and keep every Effect alive before publishing it to the audio thread.
// Stage enable changes are atomic; adding stages is setup-only.
class RealtimeEffectChain final : public RealtimeGraphProcessor {
public:
    // Matches the 13-slot production graph required by the ToneGrid source
    // crosswalk while keeping all stage ownership outside the callback.
    static constexpr std::size_t kMaxStages = 13U;

    RealtimeEffectChain() noexcept = default;
    RealtimeEffectChain(const RealtimeEffectChain&) = delete;
    RealtimeEffectChain& operator=(const RealtimeEffectChain&) = delete;
    RealtimeEffectChain(RealtimeEffectChain&&) = delete;
    RealtimeEffectChain& operator=(RealtimeEffectChain&&) = delete;

    // New stages start bypassed so adding a processor cannot change the sound
    // until the caller explicitly enables it.
    [[nodiscard]] bool add(Effect& effect, bool enabled = false) noexcept {
        if (stage_count_ == stages_.size()) {
            return false;
        }
        Stage& stage = stages_[stage_count_++];
        stage.effect = &effect;
        stage.enabled.store(enabled, std::memory_order_relaxed);
        return true;
    }

    [[nodiscard]] std::size_t size() const noexcept { return stage_count_; }
    [[nodiscard]] std::size_t storage_bytes() const noexcept { return sizeof(*this); }

    // Configure before audio callbacks begin. The controller owns one
    // chain-level clock shared by every stage using LFO1 Sync.
    [[nodiscard]] bool configure_lfo1(
        float sample_rate_hz,
        float rate_hz = Lfo1Controller::kDefaultRateHz) noexcept {
        return lfo1_controller_.configure(sample_rate_hz, rate_hz);
    }

    [[nodiscard]] bool set_lfo1_rate_hz(float rate_hz) noexcept {
        return lfo1_controller_.set_rate_hz(rate_hz);
    }

    [[nodiscard]] float lfo1_rate_hz() const noexcept {
        return lfo1_controller_.rate_hz();
    }

    [[nodiscard]] std::size_t processor_bytes() const noexcept {
        std::size_t total = 0U;
        for (std::size_t index = 0U; index < stage_count_; ++index) {
            total += stages_[index].effect->memory_bytes();
        }
        return total;
    }

    [[nodiscard]] std::string_view effect_id(std::size_t index) const noexcept {
        return index < stage_count_ ? stages_[index].effect->id() : std::string_view{};
    }

    [[nodiscard]] bool enabled(std::size_t index) const noexcept {
        return index < stage_count_ &&
               stages_[index].enabled.load(std::memory_order_acquire);
    }

    [[nodiscard]] bool set_enabled(std::size_t index, bool enabled_value) noexcept {
        if (index >= stages_.size() || index >= stage_count_) {
            return false;
        }
        stages_[index].enabled.store(enabled_value, std::memory_order_release);
        return true;
    }

    // Set a project-authored per-block linear wet/dry blend. The control is
    // lock-free and defaults to 100% processed signal.
    [[nodiscard]] bool set_block_mix_percent(
        std::size_t index, std::uint32_t wet_percent) noexcept {
        if (index >= stage_count_ || wet_percent > 100U) {
            return false;
        }
        stages_[index].block_mix_percent.store(
            static_cast<std::uint8_t>(wet_percent),
            std::memory_order_release);
        return true;
    }

    [[nodiscard]] std::uint8_t block_mix_percent(
        std::size_t index) const noexcept {
        return index < stage_count_
            ? stages_[index].block_mix_percent.load(std::memory_order_acquire)
            : kDefaultBlockMixPercent;
    }

    // Only mono and stereo are accepted. Invalid layouts leave audio unchanged.
    // Enable changes smooth only the wet/output difference over 256 frames;
    // the current dry input remains immediate and process_bypassed() retains
    // its tail behavior. The caller supplies dry_scratch only when a reduced
    // block mix requires it. Processing performs no allocation, locking, or
    // waiting.
    [[nodiscard]] bool process(std::span<float> interleaved,
                               std::uint16_t channels,
                               std::span<float> dry_scratch = {}) noexcept override {
        return process_stages(
            interleaved, channels, dry_scratch,
            [&](Effect& effect, const Lfo1Block& lfo1) noexcept {
                effect.process_with_lfo1(interleaved, channels, lfo1);
            });
    }

    // Process a synchronized external detector bus alongside the program
    // signal. The detector is intentionally not run through the serial effect
    // stages; dynamics can inspect the original bus while stages process the
    // program signal. Both buses must have the same complete frame count.
    // This path performs no allocation, locking, or waiting.
    [[nodiscard]] bool process_with_detector(
        std::span<float> interleaved, std::uint16_t channels,
        std::span<const float> detector,
        std::uint16_t detector_channels,
        std::span<float> dry_scratch = {}) noexcept {
        if ((channels != 1U && channels != 2U) ||
            interleaved.size() % channels != 0U ||
            (detector_channels != 1U && detector_channels != 2U) ||
            detector.size() % detector_channels != 0U ||
            interleaved.size() / channels !=
                detector.size() / detector_channels) {
            return false;
        }
        return process_stages(
            interleaved, channels, dry_scratch,
            [&](Effect& effect, const Lfo1Block& lfo1) noexcept {
                effect.process_with_detector_and_lfo1(
                    interleaved, channels, detector, detector_channels, lfo1);
            });
    }

    // Process a program stream with a synchronized guide stream. The guide is
    // passed in parallel to each active effect; only effects that explicitly
    // support it consume that bus. Bypassed stages retain their normal tail
    // behavior. Both streams must contain the same complete frame count.
    [[nodiscard]] bool process_with_guide(
        std::span<float> interleaved, std::uint16_t channels,
        std::span<const float> guide,
        std::uint16_t guide_channels,
        std::span<float> dry_scratch = {}) noexcept {
        if ((channels != 1U && channels != 2U) ||
            interleaved.size() % channels != 0U ||
            (guide_channels != 1U && guide_channels != 2U) ||
            guide.size() % guide_channels != 0U ||
            interleaved.size() / channels !=
                guide.size() / guide_channels) {
            return false;
        }
        return process_stages(
            interleaved, channels, dry_scratch,
            [&](Effect& effect, const Lfo1Block& lfo1) noexcept {
                effect.process_with_guide_and_lfo1(
                    interleaved, channels, guide, guide_channels, lfo1);
            });
    }

    void reset() noexcept {
        lfo1_controller_.reset();
        for (std::size_t index = 0U; index < stage_count_; ++index) {
            stages_[index].transition.reset();
            stages_[index].effect->reset();
        }
    }

    void reset_modulation_phase() noexcept {
        lfo1_controller_.reset();
        for (std::size_t index = 0U; index < stage_count_; ++index) {
            stages_[index].effect->reset_modulation_phase();
        }
    }

private:
    static constexpr std::uint8_t kEnabledStageFlag = 0x80U;
    static constexpr std::uint8_t kStageMixPercentMask = 0x7fU;

    struct Stage final {
        Effect* effect = nullptr;
        std::atomic<bool> enabled{false};
        std::atomic<std::uint8_t> block_mix_percent{
            kDefaultBlockMixPercent};
        EffectSwitchTransition transition{};
    };

    template <typename ProcessEnabled>
    [[nodiscard]] bool process_stages(
        std::span<float> interleaved, std::uint16_t channels,
        std::span<float> dry_scratch,
        ProcessEnabled&& process_enabled) noexcept {
        if ((channels != 1U && channels != 2U) ||
            interleaved.size() % channels != 0U) {
            return false;
        }
        const std::size_t samples = interleaved.size();
        std::array<std::uint8_t, kMaxStages> stage_state{};
        std::array<bool, kMaxStages> target_enabled{};
        for (std::size_t index = 0U; index < stage_count_; ++index) {
            const Stage& stage = stages_[index];
            const bool requested_enabled =
                stage.enabled.load(std::memory_order_acquire);
            const std::uint8_t wet_percent =
                stage.block_mix_percent.load(std::memory_order_acquire);
            target_enabled[index] = requested_enabled;
            stage_state[index] = static_cast<std::uint8_t>(
                (requested_enabled ? kEnabledStageFlag : 0U) | wet_percent);
            if (requested_enabled &&
                wet_percent < kDefaultBlockMixPercent &&
                dry_scratch.size() < samples) {
                return false;
            }
        }

        const Lfo1Block lfo1 = lfo1_controller_.begin_block(
            interleaved.size() / channels);
        for (std::size_t index = 0U; index < stage_count_; ++index) {
            Stage& stage = stages_[index];
            const std::uint8_t state = stage_state[index];
            stage.transition.begin_block(
                interleaved, channels, target_enabled[index],
                stage.effect->needs_output_anchored_switch());
            if ((state & kEnabledStageFlag) != 0U) {
                const std::uint8_t wet_percent =
                    static_cast<std::uint8_t>(state & kStageMixPercentMask);
                if (wet_percent < kDefaultBlockMixPercent) {
                    std::copy(interleaved.begin(), interleaved.end(),
                              dry_scratch.begin());
                }
                process_enabled(*stage.effect, lfo1);
                if (wet_percent < kDefaultBlockMixPercent) {
                    const std::span<float> dry(
                        dry_scratch.data(), samples);
                    (void)stage.effect->align_block_mix_dry(
                        dry, channels, wet_percent);
                    if (!apply_linear_block_mix(dry, interleaved,
                                                wet_percent)) {
                        return false;
                    }
                }
            } else {
                stage.effect->process_bypassed(interleaved, channels);
            }
            stage.transition.end_block(interleaved, channels);
        }
        return true;
    }

    std::array<Stage, kMaxStages> stages_{};
    std::size_t stage_count_ = 0U;
    Lfo1Controller lfo1_controller_{};
};

} // namespace tabletfx::audio
