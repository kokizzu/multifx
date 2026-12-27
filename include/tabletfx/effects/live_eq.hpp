#pragma once

#include "tabletfx/effect.hpp"

#include <algorithm>
#include <array>

namespace tabletfx {

// Browser control messages are serialized between render blocks. Prepare an
// idle bank there, never in process(). A third bank coalesces rapid edits.
template<class Filter>
class LiveEQ : public Effect {
public:
    LiveEQ(float rate, std::uint16_t channels)
        : banks_{Filter(rate, channels), Filter(rate, channels),
                 Filter(rate, channels)}, channels_(channels == 1 ? 1 : 2) {}

    [[nodiscard]] std::string_view id() const noexcept override { return banks_[0].id(); }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override { return sizeof(*this); }

protected:
    Filter& latest_bank() noexcept {
        return banks_[(current_ + (queued_ ? 2 : fading_ ? 1 : 0)) % 3];
    }

    void settle_bypass(std::span<float> audio, std::uint16_t channels) noexcept {
        if (channels != channels_ || audio.empty() || audio.size() % channels != 0) return;
        if (fading_) reset();
        started_ = false;
        banks_[current_].process_bypassed(audio, channels);
    }

    template<class Configure>
    void prepare_bank(Configure configure) noexcept {
        const auto slot = !started_ ? current_ : (current_ + (fading_ ? 2 : 1)) % 3;
        configure(banks_[slot]);
        queued_ = fading_;
        fading_ = started_;
    }

public:
    void reset() noexcept override {
        current_ = (current_ + (queued_ ? 2 : fading_ ? 1 : 0)) % 3;
        banks_[current_].reset();
        started_ = fading_ = queued_ = false;
        position_ = 0;
    }

    void process(std::span<float> audio, std::uint16_t channels) noexcept override {
        if (channels != channels_ || audio.empty() || audio.size() % channels != 0) return;
        started_ = true;
        while (fading_ && !audio.empty()) {
            const auto frames = std::min({audio.size() / channels, kFrames - position_, std::size_t{128}});
            auto block = audio.first(frames * channels);
            std::array<float, 256> scratch;
            auto wet = std::span<float>(scratch).first(block.size());
            std::copy(block.begin(), block.end(), wet.begin());
            banks_[current_].process(block, channels);
            banks_[(current_ + 1) % 3].process(wet, channels);
            for (std::size_t i = 0; i < frames; ++i) {
                const float mix = static_cast<float>(position_++) / (kFrames - 1);
                for (std::size_t ch = 0; ch < channels; ++ch) {
                    const auto j = i * channels + ch;
                    block[j] += mix * (wet[j] - block[j]);
                }
            }
            audio = audio.subspan(block.size());
            if (position_ == kFrames) {
                current_ = (current_ + 1) % 3;
                position_ = 0;
                fading_ = queued_;
                queued_ = false;
            }
        }
        if (!audio.empty()) banks_[current_].process(audio, channels);
    }

private:
    static constexpr std::size_t kFrames = 256;
    std::array<Filter, 3> banks_;
    std::uint16_t channels_;
    std::size_t current_ = 0, position_ = 0;
    bool started_ = false, fading_ = false, queued_ = false;
};

} // namespace tabletfx
