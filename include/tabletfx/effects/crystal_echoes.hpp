#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx {

enum class CrystalFeedbackMode : std::uint8_t {
    Dual,
    // Project choice: average the two delayed voices before feeding both
    // returns, keeping the combined signal normalized as well as bounded.
    Both,
    PingPong,
};

enum class CrystalDirection : std::uint8_t {
    Forward,
    Reverse,
};

struct CrystalEchoesParameters {
    // The current Fractal Blocks Guide describes two voices, shift up to +/-24
    // semitones, +/-50 cents of detune without LFO, and 0-2000 ms delay. It does
    // not publish exact splice/crossfade/diffusion, feedback, voice-level/pan
    // ranges or defaults. All values and limits below are project-authored.
    // This implementation omits Fractal's In Gain, per-voice EQ, Master Level,
    // Pan, Feedback, Pitch and Delay scaling, block Balance/Bypass/Kill Dry, and
    // Global Mix controls. It has no detector, note tracking, or detune LFO.
    // https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf
    std::array<float, 2> shift_semitones{12.0F, 7.0F};
    std::array<float, 2> detune_cents{0.0F, 0.0F};
    std::array<float, 2> delay_ms{350.0F, 525.0F};
    std::array<float, 2> splice_time_ms{80.0F, 80.0F};
    std::array<float, 2> delay_beats{1.0F, 1.5F};
    std::array<float, 2> splice_beats{0.5F, 0.5F};
    std::array<float, 2> feedback{0.28F, 0.24F};
    std::array<float, 2> voice_level{0.55F, 0.55F};
    std::array<float, 2> pan{-0.65F, 0.65F};
    std::array<bool, 2> delay_tempo_sync{false, false};
    std::array<bool, 2> splice_tempo_sync{false, false};
    float tempo_bpm = 120.0F;
    float crossfade_time_ms = 20.0F;
    float diffusion = 0.0F;
    float diffusion_time_ms = 8.0F;
    float mix = 0.30F;
    // Linear output gain; the project exposes this rather than claiming a
    // Fractal level scale because the manufacturer does not publish defaults.
    float output_level = 1.0F;
    CrystalFeedbackMode feedback_mode = CrystalFeedbackMode::Dual;
    CrystalDirection direction = CrystalDirection::Forward;
};

// Project-authored dual-voice granular pitch delay inspired by the structure
// documented for Fractal Crystal Echoes. It does not emulate Fractal DSP or
// track/polyphonically detect input notes. Dry stereo is immediate; wet voices
// use fixed preallocated histories and naturally begin after their splice/delay
// windows. All parameter preparation and allocation happen in construction or
// configure(), never in process().
class CrystalEchoes final : public Effect {
public:
    explicit CrystalEchoes(float sample_rate = 48000.0F,
                           CrystalEchoesParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "crystal_echoes";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;

    // Call from a non-audio thread. Rebuilds bounded histories for a changed
    // sample rate and resets the effect.
    void configure(float sample_rate, CrystalEchoesParameters parameters);
    // Updates all parameters without reallocating. Call from a non-audio thread
    // or from the serialized audio-worklet message path.
    void set_parameters(CrystalEchoesParameters parameters) noexcept;
    [[nodiscard]] CrystalEchoesParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float sample_rate() const noexcept { return sample_rate_; }
    [[nodiscard]] std::size_t input_history_capacity_frames() const noexcept {
        return input_history_.size();
    }
    [[nodiscard]] std::size_t delay_history_capacity_frames() const noexcept {
        return delay_history_[0].size();
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    struct VoiceRuntime {
        float ratio = 1.0F;
        float left_gain = 0.5F;
        float right_gain = 0.5F;
        std::size_t delay_frames = 0;
        std::size_t splice_frames = 1;
        std::size_t hop_frames = 1;
        std::size_t crossfade_frames = 1;
        std::size_t grain_phase = 0;
        float feedback_gain = 0.0F;
        float voice_gain = 0.0F;
    };

    struct DiffuserState {
        std::size_t delay_frames = 1;
        float coefficient = 0.0F;
    };

    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 192000.0F;
    static constexpr float kMaximumDelayMs = 2000.0F;
    static constexpr float kMaximumSpliceMs = 120.0F;
    static constexpr float kMaximumDiffusionMs = 20.0F;
    static constexpr float kMaximumFeedback = 0.90F;
    static constexpr std::size_t kVoiceCount = 2;

    [[nodiscard]] static float finite_or(float value, float fallback) noexcept;
    [[nodiscard]] static float clamp_finite(float value, float fallback,
                                            float minimum,
                                            float maximum) noexcept;
    [[nodiscard]] static CrystalEchoesParameters sanitize(
        CrystalEchoesParameters parameters) noexcept;
    [[nodiscard]] std::size_t frames_from_ms(float milliseconds) const noexcept;
    void prepare_parameters() noexcept;
    [[nodiscard]] float read_history(const std::vector<float>& history,
                                    std::size_t write_frame,
                                    float delay_frames) const noexcept;
    [[nodiscard]] float read_delay_line(std::size_t voice,
                                       std::size_t write_frame,
                                       std::size_t delay_frames) const noexcept;
    [[nodiscard]] float read_grain(const std::vector<float>& history,
                                  std::size_t write_frame,
                                  const VoiceRuntime& voice,
                                  std::size_t age) const noexcept;
    [[nodiscard]] float grain_window(const VoiceRuntime& voice,
                                    std::size_t age) const noexcept;
    [[nodiscard]] float diffuse(std::size_t voice, float input) noexcept;
    [[nodiscard]] float process_voice(std::size_t voice) noexcept;
    [[nodiscard]] static float safe_sample(float value) noexcept;
    [[nodiscard]] static float smoothstep(float value) noexcept;

    float sample_rate_ = 48000.0F;
    CrystalEchoesParameters parameters_{};
    std::array<VoiceRuntime, kVoiceCount> voices_{};
    std::array<DiffuserState, kVoiceCount> diffusers_{};
    std::vector<float> input_history_;
    std::array<std::vector<float>, kVoiceCount> feedback_history_{};
    std::array<std::vector<float>, kVoiceCount> delay_history_{};
    std::array<std::vector<float>, kVoiceCount> diffuser_input_history_{};
    std::array<std::vector<float>, kVoiceCount> diffuser_output_history_{};
    std::size_t history_write_frame_ = 0;
    std::size_t delay_write_frame_ = 0;
    std::size_t diffuser_write_frame_ = 0;
};

} // namespace tabletfx
