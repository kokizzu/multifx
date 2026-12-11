#pragma once

#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

class Effect {
public:
    virtual ~Effect() = default;
    [[nodiscard]] virtual std::string_view id() const noexcept = 0;
    virtual void process(std::span<float> interleaved, std::uint16_t channels) noexcept = 0;
    // Dynamics that support an independent detector can override this entry.
    // Other effects process their program signal and ignore the detector bus.
    // Both spans are frame-aligned and remain caller-owned.
    virtual void process_with_detector(
        std::span<float> interleaved, std::uint16_t channels,
        std::span<const float> detector,
        std::uint16_t detector_channels) noexcept {
        (void)detector;
        (void)detector_channels;
        process(interleaved, channels);
    }
    // Process program audio with a synchronized auxiliary guide/reference bus.
    // Pitch- or control-guided effects may use the guide while preserving the
    // program as their output source; all other effects receive their ordinary
    // program processing. Both spans remain caller-owned and frame-aligned.
    virtual void process_with_guide(
        std::span<float> interleaved, std::uint16_t channels,
        std::span<const float> guide,
        std::uint16_t guide_channels) noexcept {
        (void)guide;
        (void)guide_channels;
        process(interleaved, channels);
    }
    // Effects with spillover can emit their stored tail while passing a bypassed
    // signal through. Other effects remain transparent while bypassed.
    virtual void process_bypassed(std::span<float>, std::uint16_t) noexcept {}
    // Restart modulation phase without resetting the effect's other state.
    virtual void reset_modulation_phase() noexcept {}
    virtual void reset() noexcept {}
    // Object plus memory owned directly by the processor; excludes caller buffers,
    // allocator metadata, and backend/runtime overhead.
    [[nodiscard]] virtual std::size_t memory_bytes() const noexcept = 0;
    // Current applied compressor attenuation, excluding makeup/output level.
    // Non-compressors report zero. The value is observational and must not alter
    // processor state or audio output.
    [[nodiscard]] virtual float gain_reduction_db() const noexcept { return 0.0F; }
};

[[nodiscard]] inline std::size_t frame_count(std::span<const float> interleaved,
                                              std::uint16_t channels) noexcept {
    return channels == 0 ? 0 : interleaved.size() / channels;
}

} // namespace tabletfx
