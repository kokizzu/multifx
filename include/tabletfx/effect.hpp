#pragma once

#include <cstddef>
#include <cstdint>
#include <cmath>
#include <span>
#include <string_view>

namespace tabletfx {

// One immutable, sample-aligned view of the chain's shared modulation clock.
// Consumers derive their local waveform from the same phase/timebase. This is
// a project-authored routing facility and does not assert any vendor waveform
// or controller parity.
struct Lfo1Block final {
    double phase_cycles = 0.0;
    double cycles_per_sample = 0.0;
    float rate_hz = 0.8F;
    std::size_t frames = 0U;

    [[nodiscard]] double phase_at(std::size_t frame) const noexcept {
        const std::size_t bounded_frame = frame <= frames ? frame : frames;
        const double cycles = phase_cycles + cycles_per_sample *
            static_cast<double>(bounded_frame);
        return cycles - std::floor(cycles);
    }
    [[nodiscard]] bool valid_for(std::size_t frame_count) const noexcept {
        return frame_count == frames && frame_count != 0U &&
               std::isfinite(phase_cycles) && phase_cycles >= 0.0 &&
               phase_cycles < 1.0 && std::isfinite(cycles_per_sample) &&
               cycles_per_sample > 0.0 && std::isfinite(rate_hz) &&
               rate_hz >= 0.05F && rate_hz <= 8.0F;
    }
};

class Effect {
public:
    virtual ~Effect() = default;
    [[nodiscard]] virtual std::string_view id() const noexcept = 0;
    virtual void process(std::span<float> interleaved, std::uint16_t channels) noexcept = 0;
    // Optional shared phase/timebase for effects that expose LFO1 Sync. By
    // default the effect keeps its existing local oscillator behavior.
    virtual void process_with_lfo1(std::span<float> interleaved,
                                   std::uint16_t channels,
                                   const Lfo1Block&) noexcept {
        process(interleaved, channels);
    }
    // Latency-bearing effects may override this to align their dry path before
    // the caller applies its ordinary block wet/dry gain. Return true only
    // when the supplied dry span has been aligned in place.
    virtual bool align_block_mix_dry(std::span<float> dry,
                                     std::uint16_t channels,
                                     std::uint32_t wet_percent) noexcept {
        (void)dry;
        (void)channels;
        (void)wet_percent;
        return false;
    }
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
    virtual void process_with_detector_and_lfo1(
        std::span<float> interleaved, std::uint16_t channels,
        std::span<const float> detector,
        std::uint16_t detector_channels, const Lfo1Block&) noexcept {
        process_with_detector(interleaved, channels, detector,
                              detector_channels);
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
    virtual void process_with_guide_and_lfo1(
        std::span<float> interleaved, std::uint16_t channels,
        std::span<const float> guide, std::uint16_t guide_channels,
        const Lfo1Block&) noexcept {
        process_with_guide(interleaved, channels, guide, guide_channels);
    }
    // Effects with spillover can emit their stored tail while passing a bypassed
    // signal through. Other effects remain transparent while bypassed.
    virtual void process_bypassed(std::span<float>, std::uint16_t) noexcept {}
    // Return true when enabling this effect changes its fixed delay relative
    // to the dry/bypass path. The switch transition then anchors to the prior
    // output while ordinary zero-latency effects retain an immediate dry path.
    [[nodiscard]] virtual bool needs_output_anchored_switch() const noexcept {
        return false;
    }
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
