#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx::audio {

// Fades the wet/output difference at an effect state boundary by default. A
// latency-bearing effect may opt into output anchoring when switching changes
// its fixed delay relative to the dry/bypass path.
class EffectSwitchTransition final {
public:
    static constexpr std::size_t kFrames = 256U;

    void begin_block(std::span<const float> input, std::uint16_t channels,
                     bool enabled,
                     bool align_to_output = false) noexcept {
        pending_ = false;
        if ((channels != 1U && channels != 2U) ||
            input.size() % channels != 0U) {
            return;
        }
        if (input.empty()) {
            return;
        }

        const std::size_t frames = input.size() / channels;
        pending_channels_ = channels;
        pending_enabled_ = enabled;
        pending_align_to_output_ = align_to_output;
        for (std::uint16_t channel = 0U; channel < channels; ++channel) {
            pending_first_input_[channel] = input[channel];
            pending_last_input_[channel] =
                input[(frames - 1U) * channels + channel];
        }
        pending_ = true;
    }

    void end_block(std::span<float> output, std::uint16_t channels) noexcept {
        if (!pending_ || channels != pending_channels_ ||
            output.size() % channels != 0U) {
            pending_ = false;
            return;
        }
        const std::size_t frames = output.size() / channels;
        if (frames == 0U) {
            pending_ = false;
            return;
        }

        if (!initialized_) {
            enabled_ = pending_enabled_;
            initialized_ = true;
        } else if (enabled_ != pending_enabled_) {
            enabled_ = pending_enabled_;
            remaining_ = last_output_valid_ && last_channels_ == channels
                ? kFrames : 0U;
            for (std::uint16_t channel = 0U; channel < channels; ++channel) {
                if (remaining_ == 0U) {
                    correction_[channel] = 0.0F;
                } else if (pending_align_to_output_) {
                    correction_[channel] =
                        last_output_[channel] - output[channel];
                } else {
                    correction_[channel] =
                        (last_output_[channel] - last_input_[channel]) -
                        (output[channel] - pending_first_input_[channel]);
                }
            }
        }

        for (std::size_t frame = 0U; frame < frames; ++frame) {
            if (remaining_ == 0U) {
                break;
            }
            const float gain = static_cast<float>(remaining_ - 1U) /
                               static_cast<float>(kFrames - 1U);
            for (std::uint16_t channel = 0U; channel < channels; ++channel) {
                output[frame * channels + channel] += correction_[channel] * gain;
            }
            --remaining_;
        }

        for (std::uint16_t channel = 0U; channel < channels; ++channel) {
            last_output_[channel] = output[(frames - 1U) * channels + channel];
            last_input_[channel] = pending_last_input_[channel];
        }
        last_channels_ = channels;
        last_output_valid_ = true;
        pending_ = false;
    }

    void reset() noexcept {
        initialized_ = false;
        enabled_ = false;
        remaining_ = 0U;
        last_channels_ = 0U;
        last_output_valid_ = false;
        pending_ = false;
        correction_.fill(0.0F);
        last_output_.fill(0.0F);
        last_input_.fill(0.0F);
        pending_first_input_.fill(0.0F);
        pending_last_input_.fill(0.0F);
    }

private:
    std::array<float, 2U> correction_{};
    std::array<float, 2U> last_output_{};
    std::array<float, 2U> last_input_{};
    std::array<float, 2U> pending_first_input_{};
    std::array<float, 2U> pending_last_input_{};
    std::size_t remaining_ = 0U;
    std::uint16_t last_channels_ = 0U;
    std::uint16_t pending_channels_ = 0U;
    bool enabled_ = false;
    bool pending_enabled_ = false;
    bool pending_align_to_output_ = false;
    bool initialized_ = false;
    bool last_output_valid_ = false;
    bool pending_ = false;
};

} // namespace tabletfx::audio
