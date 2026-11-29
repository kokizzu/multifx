#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx::effects {

enum class PrimeGlobalEqEdgeMode : std::uint8_t {
    Shelf,
    Cut,
};

// Project-authored defaults and limits for a four-band output EQ. The
// HeadRush Prime v5.0 guide names Frequency, Gain, Quality, Low/High Band
// Shelf/Cut mode, EQ On, and output Level, but publishes no numeric bounds or
// factory values. These settings are not a claim of Prime DSP or parity.
struct PrimeGlobalEqBandParameters {
    float frequency_hz = 90.0F;
    float gain_db = 0.0F;
    // A project-authored width control: larger values produce a broader band.
    float quality = 1.0F;
};

struct PrimeGlobalEqBusParameters {
    bool eq_on = false;
    float level_db = 0.0F;
    PrimeGlobalEqEdgeMode low_band_mode = PrimeGlobalEqEdgeMode::Shelf;
    PrimeGlobalEqEdgeMode high_band_mode = PrimeGlobalEqEdgeMode::Shelf;
    std::array<PrimeGlobalEqBandParameters, 4> bands{{
        {90.0F, 0.0F, 1.0F},
        {350.0F, 0.0F, 1.0F},
        {2500.0F, 0.0F, 1.0F},
        {8000.0F, 0.0F, 1.0F},
    }};
};

struct PrimeGlobalEqConfig {
    // The guide describes separate four-band EQ settings for these two output
    // groups. Their project-authored state remains independent.
    PrimeGlobalEqBusParameters xlr{};
    PrimeGlobalEqBusParameters quarter_inch{};
};

// Project-authored four-band parametric output EQ inspired by the documented
// HeadRush Prime Global EQ control layout. Exact-model evidence checked:
// Prime User Guide v5.0.0, section 4.21, which names EQ On, Level, four
// Frequency/Gain/Quality bands, and Shelf/Cut modes for the edge bands, with
// independent XLR and 1/4-inch output settings. The official current v5.2.0
// update notes do not mention a Global EQ change; the listed v5.2.0 guide was
// too large for the available text reader, and installed unit firmware is
// unknown. The manual gives no numeric bounds/defaults; screenshot numbers are
// not treated as factory values. Source:
// https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf
// XLR and 1/4-inch output groups have independent settings and filter state.
// `process_*` accepts mono or
// interleaved stereo buffers, performs fixed-storage IIR processing, and does
// not allocate. It adds no sample buffer or fixed algorithmic delay; IIR phase
// response is frequency-dependent. This class is an output-stage utility, not
// a pedal/effect-picker block or Prime algorithm emulation.
class PrimeGlobalEq final {
public:
    explicit PrimeGlobalEq(float sample_rate = 48000.0F,
                           PrimeGlobalEqConfig config = {}) noexcept;

    void configure(const PrimeGlobalEqConfig& config) noexcept;
    [[nodiscard]] const PrimeGlobalEqConfig& config() const noexcept {
        return config_;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept {
        return sizeof(*this);
    }

    void process_xlr(std::span<float> interleaved,
                     std::uint16_t channels) noexcept;
    void process_quarter_inch(std::span<float> interleaved,
                              std::uint16_t channels) noexcept;
    void reset() noexcept;

private:
    static constexpr std::size_t kBandCount = 4U;
    static constexpr std::size_t kBusCount = 2U;
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 192000.0F;
    static constexpr float kMinimumFrequencyHz = 20.0F;
    static constexpr float kMaximumGainDb = 18.0F;
    static constexpr float kMinimumGainDb = -18.0F;
    static constexpr float kMinimumQuality = 0.25F;
    static constexpr float kMaximumQuality = 4.0F;
    static constexpr float kMinimumLevelDb = -24.0F;
    static constexpr float kMaximumLevelDb = 12.0F;
    static constexpr float kMaximumSignalMagnitude = 1000000.0F;

    struct Biquad {
        float b0 = 1.0F;
        float b1 = 0.0F;
        float b2 = 0.0F;
        float a1 = 0.0F;
        float a2 = 0.0F;
        std::array<float, 2> z1{};
        std::array<float, 2> z2{};
    };

    struct BusState {
        std::array<Biquad, kBandCount> filters{};
        float level_gain = 1.0F;
    };

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static PrimeGlobalEqEdgeMode sanitize_mode(
        PrimeGlobalEqEdgeMode mode) noexcept;
    void configure_bus(PrimeGlobalEqBusParameters& parameters,
                       BusState& state) noexcept;
    void configure_filter(const PrimeGlobalEqBandParameters& parameters,
                          std::size_t band, PrimeGlobalEqEdgeMode mode,
                          Biquad& filter) noexcept;
    void process_bus(std::span<float> interleaved, std::uint16_t channels,
                     std::size_t bus) noexcept;
    void reset_bus(std::size_t bus) noexcept;

    float sample_rate_;
    PrimeGlobalEqConfig config_{};
    std::array<BusState, kBusCount> state_{};
};

}  // namespace tabletfx::effects
