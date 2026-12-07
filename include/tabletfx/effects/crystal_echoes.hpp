#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>
#include <vector>

namespace tabletfx {

enum class CrystalFeedbackMode : std::uint8_t {
    Dual,
    Both,
    PingPong,
};

enum class CrystalDirection : std::uint8_t {
    Forward,
    Reverse,
};

struct CrystalEchoesParameters {
    std::array<float, 2> shift_semitones{12.0F, 7.0F};
    std::array<float, 2> detune_cents{0.0F, 0.0F};
    std::array<float, 2> delay_ms{350.0F, 525.0F};
    std::array<float, 2> delay_beats{1.0F, 1.5F};
    std::array<bool, 2> delay_tempo_sync{false, false};
    std::array<float, 2> feedback{0.28F, 0.24F};
    std::array<float, 2> splice_time_ms{80.0F, 80.0F};
    std::array<float, 2> splice_beats{0.5F, 0.5F};
    std::array<bool, 2> splice_tempo_sync{false, false};
    std::array<float, 2> voice_level{0.55F, 0.55F};
    std::array<float, 2> pan{-0.65F, 0.65F};
    float crossfade_time_ms = 8.0F;
    CrystalDirection direction = CrystalDirection::Forward;
    CrystalFeedbackMode feedback_mode = CrystalFeedbackMode::Dual;
    float input_gain = 1.0F;
    float mix = 0.3F;
    float output_level = 1.0F;
    float tempo_bpm = 120.0F;
    float diffusion = 0.0F;
    float diffusion_time_ms = 20.0F;
};

// Project-authored, two-voice granular pitch delay inspired by the Crystal
// Echoes type described in the Fractal Audio Blocks Guide. The guide documents
// two voices, ±24-semitone shifting, ±50-cent detune, up to 2 s of delay,
// forward/reverse granules, crossfade, diffusion and Dual/Both/Ping-Pong
// feedback. It does not publish bounds/defaults for the granular controls;
// those exposed here are TabletFX choices, not Fractal settings or parity.
//
// The callback uses preallocated delay and all-pass buffers and a prepared
// crossfade table. It performs no allocation, locking, or trigonometric work.
class CrystalEchoes final : public Effect {
public:
    explicit CrystalEchoes(float sample_rate = 48000.0F,
                           CrystalEchoesParameters parameters = {});
    CrystalEchoes(float sample_rate, std::uint16_t channels,
                  CrystalEchoesParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "crystal-echoes";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;

    void configure(CrystalEchoesParameters parameters) noexcept;
    // Adapter-facing name; forwards to configure and keeps one parameter store.
    void set_parameters(CrystalEchoesParameters parameters) noexcept {
        configure(parameters);
    }
    [[nodiscard]] CrystalEchoesParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float sample_rate() const noexcept { return sample_rate_; }
    [[nodiscard]] std::uint16_t channels() const noexcept { return channels_; }

    // The dry path has no fixed processing latency. Wet grains read this far
    // behind the write head at most; this is a source look-back, not dry-path
    // latency, and excludes the user-set delay time.
    [[nodiscard]] constexpr std::size_t fixed_latency_samples() const noexcept {
        return 0U;
    }
    [[nodiscard]] std::size_t maximum_wet_read_lookback_samples() const noexcept;

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    // Bypass passes the current input dry while allowing existing feedback
    // tails to drain without feeding new input into either voice.
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kVoiceCount = 2;
    static constexpr std::size_t kDiffuserStages = 4;
    static constexpr std::size_t kWindowTableSize = 512;
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 96000.0F;
    static constexpr float kMinimumSpliceMs = 5.0F;
    static constexpr float kMaximumSpliceMs = 120.0F;
    static constexpr float kMaximumDelayMs = 2000.0F;
    static constexpr float kMaximumDiffusionTimeMs = 20.0F;

    struct RuntimeVoice {
        double pitch_ratio = 2.0;
        float phase_increment = 0.0F;
        float effective_splice_ms = 8.0F;
        float left_gain = 1.0F;
        float right_gain = 1.0F;
        std::size_t delay_samples = 0;
        std::size_t splice_samples = 0;
        std::array<std::size_t, kDiffuserStages> diffusion_delays{};
        std::array<float, kWindowTableSize> crossfade_window{};
    };

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static CrystalDirection sanitize_direction(
        CrystalDirection value, CrystalDirection fallback) noexcept;
    void prepare_runtime() noexcept;
    void prepare_crossfade(RuntimeVoice& runtime,
                           float crossfade_time_ms) noexcept;
    [[nodiscard]] float feedback_source(std::size_t voice,
                                       std::size_t channel) const noexcept;
    [[nodiscard]] float read_delay(std::size_t voice, std::size_t channel,
                                   float age_samples) const noexcept;
    [[nodiscard]] float diffuse(std::size_t voice, std::size_t channel,
                                float input) noexcept;
    [[nodiscard]] float lookup_crossfade(const RuntimeVoice& runtime,
                                         float phase) const noexcept;
    void process_impl(std::span<float> interleaved, std::uint16_t channels,
                      bool bypassed) noexcept;

    float sample_rate_ = 48000.0F;
    std::uint16_t channels_ = 2;
    CrystalEchoesParameters parameters_{};
    std::array<RuntimeVoice, kVoiceCount> runtime_{};
    std::array<float, kVoiceCount> phase_{};
    std::array<std::array<float, 2>, kVoiceCount> previous_voice_output_{};
    std::vector<float> delay_ring_{};
    std::vector<float> diffusion_ring_{};
    std::size_t delay_capacity_ = 0;
    std::size_t diffusion_capacity_ = 0;
    std::size_t write_index_ = 0;
    std::size_t diffusion_write_index_ = 0;
};

} // namespace tabletfx
