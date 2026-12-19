#pragma once

#include "tabletfx/effects/convolution_reverb.hpp"
#include "tabletfx/effect.hpp"

#include <cstddef>
#include <cstdint>
#include <memory>
#include <span>

namespace tabletfx {

// Project-authored cabinet-output filters. The XR1 V1.1.0 Single IR - Cab
// control surface names HPF and LPF, but does not publish their ranges, slopes,
// defaults, placement, or DSP. TabletFX uses first-order 6 dB/octave filters
// after convolution, disabled by default to preserve the existing IR sound.
struct CabinetIrFilterParameters {
    bool hpf_enabled = false;
    float hpf_hz = 80.0F;
    bool lpf_enabled = false;
    float lpf_hz = 12000.0F;
};

// Project-authored mono/stereo cabinet convolution. The XR1-compatible loader
// retains its documented mono PCM24/48 kHz/2,048-frame shape. A separate
// library loader accepts mono/stereo WAV samples from 8–192 kHz and up to two
// seconds, then normalizes and prepares them off callback. File importers must
// enforce the 16 MiB source-file limit before decoding. The shared
// nonuniform convolver keeps the first 128 frames at zero algorithmic latency
// and partitions longer tails more coarsely to bound CPU use.
class CabinetIr final : public Effect {
public:
    static constexpr std::uint32_t kRequiredIrSampleRate = 48000;
    static constexpr std::uint16_t kRequiredIrBitsPerSample = 24;
    static constexpr std::size_t kRequiredIrFrames = 2048;
    static constexpr std::size_t kMaximumSourceSeconds = 2U;
    // Retained as a convenient legacy test/render chunk size; the current
    // nonuniform convolver is no longer partition-latency-bound to this value.
    static constexpr std::size_t kPartitionFrames = 64U;
    static constexpr std::size_t kLatencyFrames = 0U;
    static constexpr float kMinimumHpfHz = 20.0F;
    static constexpr float kMaximumHpfHz = 2000.0F;
    static constexpr float kMinimumLpfHz = 1000.0F;
    static constexpr float kMaximumLpfHz = 20000.0F;

    explicit CabinetIr(float sample_rate = 48000.0F,
                       std::uint16_t channels = 2);

    [[nodiscard]] std::string_view id() const noexcept override {
        return "cabinet-ir";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] bool has_impulse_response() const noexcept {
        return impulse_frames_ != 0U;
    }
    // Returns the resampled frame count for the configured processing rate.
    [[nodiscard]] std::size_t impulse_frames() const noexcept {
        return impulse_frames_;
    }
    [[nodiscard]] float normalization_gain() const noexcept {
        return normalization_gain_;
    }

    // Project-selected HPF/LPF settings affect only the convolved output.
    // Bounds and filter slopes are TabletFX choices, not XR1 specifications.
    void configure_filters(CabinetIrFilterParameters parameters) noexcept;
    [[nodiscard]] CabinetIrFilterParameters filter_parameters() const noexcept {
        return filter_parameters_;
    }

    // The XR1-compatible path keeps the documented mono 24-bit/48 kHz/
    // 2,048-frame input contract. The WAV reader must verify RIFF/PCM structure
    // and supply the original bit depth. Like the library loader, call only
    // while this processor is inactive in process(); a graph owner should
    // prepare and publish replacements off the real-time thread.
    [[nodiscard]] bool load_impulse_response(std::span<const float> mono_pcm,
                                             std::uint16_t ir_channels,
                                             std::uint32_t ir_sample_rate,
                                             std::uint16_t bits_per_sample) noexcept;

    // Project-authored user-library path. The caller supplies decoded WAV
    // samples; this validates mono/stereo, 8–192 kHz, <=2 s, finite bounded
    // non-silent values, and normalizes 80 Hz–8 kHz response energy before
    // preparing an atomic replacement. Importers must enforce the 16 MiB
    // encoded source-file limit before decoding. A failed load leaves the
    // currently active response intact.
    [[nodiscard]] bool load_library_impulse_response(
        std::span<const float> interleaved, std::uint16_t ir_channels,
        std::uint32_t ir_sample_rate) noexcept;

    // Clear only while inactive in process(); this releases prepared state.
    void clear_impulse_response() noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    [[nodiscard]] bool prepare_impulse_response(
        std::span<const float> interleaved, std::uint16_t ir_channels,
        std::uint32_t ir_sample_rate, bool normalize) noexcept;
    [[nodiscard]] ConvolutionReverbParameters convolver_parameters() const noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2U;
    CabinetIrFilterParameters filter_parameters_{};
    std::unique_ptr<ConvolutionReverb> convolver_;
    std::size_t impulse_frames_ = 0U;
    float normalization_gain_ = 1.0F;
};

} // namespace tabletfx
