#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

enum class GuitarGraphicEQLayout : std::uint8_t {
    FiveBand,
    SevenBand,
    TenBand,
};

enum class GuitarGraphicEQBandwidthMode : std::uint8_t {
    ConstantQ,
    VariableQ,
};

enum class GuitarGraphicEQOuterBandMode : std::uint8_t {
    Peaking,
    Shelving,
};

struct GuitarGraphicEQParameters {
    GuitarGraphicEQLayout layout = GuitarGraphicEQLayout::SevenBand;
    GuitarGraphicEQBandwidthMode bandwidth_mode =
        GuitarGraphicEQBandwidthMode::ConstantQ;
    GuitarGraphicEQOuterBandMode outer_band_mode =
        GuitarGraphicEQOuterBandMode::Peaking;
    float master_q = 1.0F;
    std::array<float, 10> gains_db{};
};

// A project-authored guitar graphic EQ with fixed-frequency bands. Optional
// shelving applies low/high shelf filters to the first/last active bands.
// Static setters are intended for setup; set_parameters() is safe for runtime
// control and crossfades between fixed-state paths without allocation.
// Sample rates outside [16 kHz, 384 kHz] fall back to 48 kHz; channel counts
// other than one select stereo.
class GuitarGraphicEQ final : public Effect {
public:
    static constexpr std::size_t kMaximumBands = 10;
    static constexpr std::size_t kParameterTransitionFrames = 256;
    static constexpr float kMinimumGainDb = -12.0F;
    static constexpr float kMaximumGainDb = 12.0F;
    static constexpr float kMinimumMasterQ = 0.25F;
    static constexpr float kMaximumMasterQ = 4.0F;

    explicit GuitarGraphicEQ(float sample_rate = 48000.0F,
                             std::uint16_t channels = 2,
                             GuitarGraphicEQLayout layout = GuitarGraphicEQLayout::SevenBand) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override;
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;

    [[nodiscard]] float sample_rate() const noexcept;
    [[nodiscard]] std::uint16_t channels() const noexcept;
    [[nodiscard]] GuitarGraphicEQLayout layout() const noexcept;
    [[nodiscard]] GuitarGraphicEQBandwidthMode bandwidth_mode() const noexcept;
    [[nodiscard]] GuitarGraphicEQOuterBandMode outer_band_mode() const noexcept;
    [[nodiscard]] float master_q() const noexcept;
    [[nodiscard]] std::size_t band_count() const noexcept;
    [[nodiscard]] float band_frequency_hz(std::size_t band) const noexcept;
    [[nodiscard]] float band_gain_db(std::size_t band) const noexcept;

    // Returns false for an index outside the active layout. Non-finite gains
    // are treated as 0 dB; finite gains are bounded to +/-12 dB. This updates
    // coefficients and clears filter state, so call outside process().
    [[nodiscard]] bool set_band_gain_db(std::size_t band, float gain_db) noexcept;

    // Switching layouts clears all band gains and filter state.
    void set_layout(GuitarGraphicEQLayout layout) noexcept;

    // Master Q and Variable-Q mapping are project-authored. Constant Q uses
    // each layout's fixed base width; Variable Q scales that Q from 50% at
    // zero boost/cut toward 100% at the +/-12 dB limit. Changes rebuild
    // coefficients and clear filter history, so call outside process().
    void set_bandwidth_mode(GuitarGraphicEQBandwidthMode mode) noexcept;
    // Shelving is an optional project-authored mode. In shelf mode, Master Q
    // maps to the RBJ shelf-slope parameter; Variable Q scales that slope with
    // gain. The project default remains all-peaking for existing presets.
    void set_outer_band_mode(GuitarGraphicEQOuterBandMode mode) noexcept;
    void set_master_q(float q) noexcept;

    // Atomically replace all EQ controls. Runtime changes crossfade the old
    // and new fixed-state filter paths for 256 frames. Pass false only while
    // preparing an effect off the audio callback (for example, a new graph).
    void set_parameters(const GuitarGraphicEQParameters& parameters,
                        bool smooth = true) noexcept;
    [[nodiscard]] std::size_t parameter_transition_remaining_frames() const noexcept;

    void process(std::span<float> interleaved, std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    struct Coefficients {
        float b0 = 1.0F;
        float b1 = 0.0F;
        float b2 = 0.0F;
        float a1 = 0.0F;
        float a2 = 0.0F;
    };

    struct SectionState {
        float z1 = 0.0F;
        float z2 = 0.0F;
    };

    struct ChannelState {
        std::array<SectionState, kMaximumBands> bands{};
    };

    [[nodiscard]] static float center_frequency_hz(GuitarGraphicEQLayout layout,
                                                    std::size_t band) noexcept;
    [[nodiscard]] float q_for_band(std::size_t band) const noexcept;
    [[nodiscard]] float shelf_slope_for_band(std::size_t band) const noexcept;
    [[nodiscard]] static std::size_t band_count_for_layout(
        GuitarGraphicEQLayout layout) noexcept;
    [[nodiscard]] static GuitarGraphicEQLayout valid_layout(
        GuitarGraphicEQLayout layout) noexcept;
    [[nodiscard]] static Coefficients make_peak(float frequency_hz,
                                                float gain_db,
                                                float q,
                                                float sample_rate) noexcept;
    [[nodiscard]] static Coefficients make_shelf(float frequency_hz,
                                                 float gain_db,
                                                 float slope,
                                                 float sample_rate,
                                                 bool low_shelf) noexcept;
    [[nodiscard]] static bool process_section(float& sample,
                                             const Coefficients& coefficients,
                                             SectionState& state) noexcept;

    void rebuild_coefficients() noexcept;
    void calculate_coefficients() noexcept;
    void reset_channel(std::uint16_t channel) noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2;
    GuitarGraphicEQLayout layout_ = GuitarGraphicEQLayout::SevenBand;
    GuitarGraphicEQBandwidthMode bandwidth_mode_ =
        GuitarGraphicEQBandwidthMode::ConstantQ;
    GuitarGraphicEQOuterBandMode outer_band_mode_ =
        GuitarGraphicEQOuterBandMode::Peaking;
    float master_q_ = 1.0F;
    std::size_t band_count_ = 7;
    std::array<float, kMaximumBands> gains_db_{};
    std::array<Coefficients, kMaximumBands> coefficients_{};
    std::array<ChannelState, 2> states_{};
    std::size_t previous_band_count_ = 7;
    std::array<float, kMaximumBands> previous_gains_db_{};
    std::array<Coefficients, kMaximumBands> previous_coefficients_{};
    std::array<ChannelState, 2> previous_states_{};
    std::size_t parameter_transition_remaining_frames_ = 0;
};

} // namespace tabletfx
