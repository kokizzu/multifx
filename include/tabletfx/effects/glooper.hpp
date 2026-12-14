#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effects/poly_pitch_shifter.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <span>
#include <string_view>

namespace tabletfx::effects {

enum class GlooperLaneState : std::uint8_t {
    Empty,
    Recording,
    Playing,
    Stopped,
};

struct GlooperLaneParameters {
    // Project-authored controls. A v1.4 / Rev E guide mirror lists Time, but
    // Fender's current Guide H PDF could not be inspected to confirm this.
    // Fender publishes no numeric range, default, or buffer limit here.
    float time_seconds = 2.0F;  // [0.25, 2.0], max capture duration per take.
    float playback_rate = 1.0F;  // [0.25, 4]; resampling also changes pitch.
    float level = 0.5F;          // [0, 1].
    bool reverse = false;
    bool frozen = false;
    bool overdub = false;
};

/*
 * A project-authored, two-lane looping processor inspired by the high-level
 * Fender Tone Master Pro Glooper description. Fender describes multiple loops
 * at different speeds that can be adjusted, pitch-shifted, frozen, and
 * reversed. A non-official mirror of the v1.4 / Rev E Model Guide lists Time;
 * the current official Guide H PDF body could not be inspected. Fender does
 * not publish numeric bounds/defaults, DSP, or latency. Two lanes, two seconds
 * of backing storage per lane, the 0.25–2.0 s Time range, and the controls
 * below are project choices; this class does not claim Fender settings,
 * algorithm, DSP, or sound parity.
 *
 * At 48 kHz stereo, the two fixed loop buffers own 1,536,000 bytes in total.
 * All storage is allocated once in the constructor. process() performs no
 * allocation, locking, or deferred buffer growth. Recording passes the dry
 * input immediately, and the neutral pitch setting mixes playback into that
 * same frame, so it adds zero latency. The optional shared ±12-semitone pitch
 * control uses the existing project Eco STFT shifter on the summed loop
 * return only; it adds 128 samples of wet loop latency at 48 kHz while leaving
 * the live dry input immediate. This does not claim Fender controls or DSP.
 * A rate change uses linear resampling; faster/slower playback therefore
 * changes pitch and is not pitch-preserving time stretching. Rates above 1 may
 * skip source samples and alias.
 *
 * Recording destructively replaces that lane's previous loop. Reaching the
 * fixed capacity automatically finalizes the recording and starts playback.
 * Freeze while recording finalizes the captured part and prevents subsequent
 * capture/overdub writes; frozen playback continues. Overdub is a project
 * choice that blends each incoming sample into the playing loop at the
 * current playback position (90% previous sample, 10% new input). Transport
 * and parameter changes must be serialized with process() by the host.
 */
class Glooper final : public tabletfx::Effect {
public:
    static constexpr std::size_t kLaneCount = 2U;
    static constexpr float kDefaultSampleRate = 48000.0F;
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 96000.0F;
    static constexpr float kLaneDurationSeconds = 2.0F;
    static constexpr float kMinimumTimeSeconds = 0.25F;
    static constexpr float kMaximumTimeSeconds = kLaneDurationSeconds;
    static constexpr float kMinimumPlaybackRate = 0.25F;
    static constexpr float kMaximumPlaybackRate = 4.0F;
    static constexpr float kMinimumPitchShiftSemitones = -12.0F;
    static constexpr float kMaximumPitchShiftSemitones = 12.0F;
    static constexpr std::size_t kPitchShiftProcessFrames = 128U;
    static constexpr float kMinimumLevel = 0.0F;
    static constexpr float kMaximumLevel = 1.0F;
    static constexpr std::uint16_t kMinimumChannels = 1U;
    static constexpr std::uint16_t kMaximumChannels = 2U;
    static constexpr float kSampleCeiling = 16.0F;

    explicit Glooper(float sample_rate = kDefaultSampleRate,
                     std::uint16_t channels = 2U);

    Glooper(const Glooper&) = delete;
    Glooper& operator=(const Glooper&) = delete;
    Glooper(Glooper&&) = delete;
    Glooper& operator=(Glooper&&) = delete;

    [[nodiscard]] std::string_view id() const noexcept override;
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;

    [[nodiscard]] float sample_rate() const noexcept { return sample_rate_; }
    [[nodiscard]] std::uint16_t channels() const noexcept { return channels_; }
    [[nodiscard]] std::size_t capacity_frames() const noexcept {
        return capacity_frames_;
    }
    [[nodiscard]] float capacity_seconds() const noexcept {
        return static_cast<float>(capacity_frames_) / sample_rate_;
    }
    [[nodiscard]] std::size_t storage_bytes() const noexcept {
        return capacity_frames_ * kLaneCount *
               static_cast<std::size_t>(channels_) * sizeof(float);
    }
    [[nodiscard]] static constexpr std::size_t fixed_latency_frames() noexcept {
        return 0U;
    }
    [[nodiscard]] static constexpr std::uint32_t
    pitch_shift_algorithmic_latency_frames() noexcept {
        return PolyPitchShifter::profile_info(
            PolyPitchShifterProfile::EcoV1).algorithmic_latency_samples;
    }
    [[nodiscard]] std::uint32_t algorithmic_latency_frames() const noexcept {
        return pitch_shift_semitones_ == 0.0F
                   ? 0U
                   : pitch_shift_algorithmic_latency_frames();
    }
    [[nodiscard]] float pitch_shift_semitones() const noexcept {
        return pitch_shift_semitones_;
    }

    [[nodiscard]] GlooperLaneState state(std::size_t lane) const noexcept;
    [[nodiscard]] std::size_t loop_frames(std::size_t lane) const noexcept;
    [[nodiscard]] bool has_loop(std::size_t lane) const noexcept;
    [[nodiscard]] const GlooperLaneParameters& parameters(
        std::size_t lane) const noexcept;

    // Begin destructive replacement recording for one lane.
    [[nodiscard]] bool record(std::size_t lane) noexcept;
    // Finalize a recording and begin playback from its first frame.
    [[nodiscard]] bool stop_recording(std::size_t lane) noexcept;
    // Start playback from the direction-dependent loop boundary.
    [[nodiscard]] bool play(std::size_t lane) noexcept;
    // Stop a lane without deleting its loop.
    void stop(std::size_t lane) noexcept;
    // Clear one lane; other lanes continue unaffected.
    [[nodiscard]] bool clear(std::size_t lane) noexcept;

    // Time controls the maximum capture length for the next take. During an
    // active take, changing it updates the cap immediately; shortening below
    // the already-recorded frame count finalizes that take. Existing loops are
    // not truncated by later Time edits. All bounds/defaults are project
    // choices; selected Time does not resize the fixed two-second buffers.
    void set_time_seconds(std::size_t lane, float seconds) noexcept;
    // Non-finite values retain their previous setting; finite values clamp to
    // the project-authored bounds.
    void set_playback_rate(std::size_t lane, float rate) noexcept;
    // Pitch affects the summed loop return, not live dry input or lane speed.
    // The project-authored range is ±12 semitones; zero bypasses the shifter.
    void set_pitch_shift_semitones(float semitones) noexcept;
    void set_level(std::size_t lane, float level) noexcept;
    void set_reverse(std::size_t lane, bool reverse) noexcept;
    // Freezing during capture finalizes the portion captured so far. Frozen
    // lanes keep playing but do not capture or overdub input.
    void set_frozen(std::size_t lane, bool frozen) noexcept;
    void set_overdub(std::size_t lane, bool enabled) noexcept;

    // Clears both loops and transport while retaining lane parameter values.
    void reset() noexcept override;

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;

private:
    struct Lane {
        GlooperLaneParameters parameters{};
        GlooperLaneState state = GlooperLaneState::Empty;
        std::size_t loop_frames = 0U;
        std::size_t recording_limit_frames = 0U;
        double playhead = 0.0;
    };

    [[nodiscard]] static std::uint16_t validate_channels(std::uint16_t channels);
    [[nodiscard]] bool valid_lane(std::size_t lane) const noexcept;
    [[nodiscard]] std::size_t time_limit_frames(float seconds) const noexcept;
    [[nodiscard]] float* lane_samples(std::size_t lane) noexcept;
    [[nodiscard]] const float* lane_samples(std::size_t lane) const noexcept;
    void finish_recording(std::size_t lane) noexcept;
    [[nodiscard]] float read_sample(std::size_t lane, double position,
                                    std::size_t channel) const noexcept;
    void write_overdub(std::size_t lane, double position,
                       std::span<const float> input) noexcept;

    float sample_rate_ = kDefaultSampleRate;
    const std::uint16_t channels_;
    std::size_t capacity_frames_ = 0U;
    std::unique_ptr<float[]> samples_;
    std::unique_ptr<PolyPitchShifter> pitch_shifter_;
    std::array<Lane, kLaneCount> lanes_{};
    std::array<float, kPitchShiftProcessFrames * kMaximumChannels>
        pitch_shift_scratch_{};
    float pitch_shift_semitones_ = 0.0F;

    void process_pitch_shifted(std::span<float> interleaved) noexcept;
};

}  // namespace tabletfx::effects
