#pragma once

#include "tabletfx/effect.hpp"

#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>
#include <vector>

namespace tabletfx::effects {

enum class RatchetOperation : std::uint8_t {
    Normal = 0,
    DryKill = 1,
    MuteAll = 2,
};

struct RatchetParameters {
    // Project-authored defaults and bounds. The Helix Stadium manual lists
    // note divisions but does not publish numeric limits or default values.
    float time_seconds = 0.125F; // 1/16 note at 120 BPM
    float fx_level = 0.5F;
    float level = 1.0F;
    RatchetOperation operation = RatchetOperation::Normal;
};

class Ratchet final : public Effect {
public:
    static constexpr float kMinimumTimeSeconds = 0.001F;
    static constexpr float kMaximumTimeSeconds = 2.0F;
    static constexpr float kDefaultTimeSeconds = 0.125F;
    static constexpr float kMaximumFxLevel = 1.0F;
    static constexpr float kMaximumLevel = 2.0F;

    explicit Ratchet(float sample_rate = 48000.0F,
                     std::uint16_t channels = 2);

    [[nodiscard]] std::string_view id() const noexcept override;
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;

    [[nodiscard]] const RatchetParameters& parameters() const noexcept;
    [[nodiscard]] std::uint16_t channels() const noexcept;
    [[nodiscard]] std::size_t target_frames() const noexcept;
    [[nodiscard]] std::size_t captured_frames() const noexcept;
    [[nodiscard]] bool enabled() const noexcept;
    [[nodiscard]] bool capturing() const noexcept;

    // May grow the capture buffer, so call from configuration code, not from
    // the audio callback. Returns false if the requested storage cannot be
    // allocated; the previous time/buffer configuration remains active.
    [[nodiscard]] bool set_time_seconds(float seconds);
    void set_fx_level(float level) noexcept;
    void set_level(float level) noexcept;
    void set_operation(RatchetOperation operation) noexcept;

    // Enabling begins a fresh post-engage capture. Disabling clears the active
    // capture state while preserving the configured buffer capacity.
    void set_enabled(bool enabled) noexcept;
    void engage() noexcept;
    void reset() noexcept override;

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;

private:
    [[nodiscard]] std::size_t frames_for_time(float seconds) const noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2;
    RatchetParameters parameters_{};
    std::vector<float> capture_;
    std::size_t target_frames_ = 0;
    std::size_t captured_frames_ = 0;
    std::size_t playback_frame_ = 0;
    bool enabled_ = false;
    bool capturing_ = false;
};

} // namespace tabletfx::effects
