#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx::audio {

// Fixed-capacity, non-owning serial chain for real-time callbacks. Build the
// chain and keep every Effect alive before publishing it to the audio thread.
// Stage enable changes are atomic; adding stages is setup-only.
class RealtimeEffectChain final {
public:
    static constexpr std::size_t kMaxStages = 8U;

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

    // Only mono and stereo are accepted. Invalid layouts leave audio unchanged.
    // The method performs no allocation, locking, or waiting.
    [[nodiscard]] bool process(std::span<float> interleaved,
                               std::uint16_t channels) noexcept {
        if ((channels != 1U && channels != 2U) ||
            interleaved.size() % channels != 0U) {
            return false;
        }
        for (std::size_t index = 0U; index < stage_count_; ++index) {
            Stage& stage = stages_[index];
            if (stage.enabled.load(std::memory_order_acquire)) {
                stage.effect->process(interleaved, channels);
            } else {
                stage.effect->process_bypassed(interleaved, channels);
            }
        }
        return true;
    }

    // Process a synchronized external detector bus alongside the program
    // signal. The detector is intentionally not run through the serial effect
    // stages; dynamics can inspect the original bus while stages process the
    // program signal. Both buses must have the same complete frame count.
    // This path performs no allocation, locking, or waiting.
    [[nodiscard]] bool process_with_detector(
        std::span<float> interleaved, std::uint16_t channels,
        std::span<const float> detector,
        std::uint16_t detector_channels) noexcept {
        if ((channels != 1U && channels != 2U) ||
            interleaved.size() % channels != 0U ||
            (detector_channels != 1U && detector_channels != 2U) ||
            detector.size() % detector_channels != 0U ||
            interleaved.size() / channels !=
                detector.size() / detector_channels) {
            return false;
        }
        for (std::size_t index = 0U; index < stage_count_; ++index) {
            Stage& stage = stages_[index];
            if (stage.enabled.load(std::memory_order_acquire)) {
                stage.effect->process_with_detector(
                    interleaved, channels, detector, detector_channels);
            } else {
                stage.effect->process_bypassed(interleaved, channels);
            }
        }
        return true;
    }

    // Process a program stream with a synchronized guide stream. The guide is
    // passed in parallel to each active effect; only effects that explicitly
    // support it consume that bus. Bypassed stages retain their normal tail
    // behavior. Both streams must contain the same complete frame count.
    [[nodiscard]] bool process_with_guide(
        std::span<float> interleaved, std::uint16_t channels,
        std::span<const float> guide,
        std::uint16_t guide_channels) noexcept {
        if ((channels != 1U && channels != 2U) ||
            interleaved.size() % channels != 0U ||
            (guide_channels != 1U && guide_channels != 2U) ||
            guide.size() % guide_channels != 0U ||
            interleaved.size() / channels !=
                guide.size() / guide_channels) {
            return false;
        }
        for (std::size_t index = 0U; index < stage_count_; ++index) {
            Stage& stage = stages_[index];
            if (stage.enabled.load(std::memory_order_acquire)) {
                stage.effect->process_with_guide(
                    interleaved, channels, guide, guide_channels);
            } else {
                stage.effect->process_bypassed(interleaved, channels);
            }
        }
        return true;
    }

    void reset() noexcept {
        for (std::size_t index = 0U; index < stage_count_; ++index) {
            stages_[index].effect->reset();
        }
    }

    void reset_modulation_phase() noexcept {
        for (std::size_t index = 0U; index < stage_count_; ++index) {
            stages_[index].effect->reset_modulation_phase();
        }
    }

private:
    struct Stage final {
        Effect* effect = nullptr;
        std::atomic<bool> enabled{false};
    };

    std::array<Stage, kMaxStages> stages_{};
    std::size_t stage_count_ = 0U;
};

} // namespace tabletfx::audio
