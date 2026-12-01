#pragma once

#include "tabletfx/effect.hpp"

#include <atomic>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>
#include <vector>

namespace tabletfx {

enum class TesselatorDirection : std::uint32_t {
    forward,
    reverse,
    forward_reverse,
};

enum class TesselatorRamp : std::uint32_t {
    speed,
    pitch,
};

enum class TesselatorOperation : std::uint32_t {
    normal,
    dry_kill,
    mute_all,
};

struct TesselatorParameters {
    // These millisecond ranges are project choices. The source does not
    // publish numeric bounds for First/Last; the buffer cap may lower the
    // effective maximum on high sample-rate sessions.
    float first_ms = 250.0F;
    float last_ms = 250.0F;
    std::uint32_t steps = 1U;
    TesselatorDirection direction = TesselatorDirection::forward;
    bool boomerang = false;
    TesselatorRamp ramp = TesselatorRamp::speed;
    // Speed is expressed as percent of normal playback, 0–200. Pitch ramp
    // uses semitones, -12…+12, implemented as varispeed (pitch and duration
    // are coupled); it is not a pitch-preserving shifter.
    float speed_percent = 100.0F;
    float pitch_semitones = 0.0F;
    // The filters start wide open and approach these targets across the steps.
    float hp_filter_hz = 20.0F;
    float lp_filter_hz = 20000.0F;
    float fx_level_db = 0.0F;
    float level_db = 0.0F;
    TesselatorOperation operation = TesselatorOperation::normal;
    // Project-authored wet/dry transition to reduce switching clicks. It adds
    // no fixed path latency; the dry signal remains available immediately.
    float transition_ms = 5.0F;
};

inline constexpr std::size_t tesselator_storage_limit_bytes = 1024U * 1024U;

/*
 * Project-authored sampler delay informed by Line 6's Tesselator description:
 * it captures audio from before activation, repeats successively sized steps,
 * and morphs step direction, playback speed/pitch, and filtering. It supports
 * the documented 1–50 step count and the Normal, Dry Kill, and Mute All signal
 * operations. First/Last bounds, interpolation, one-pole filters, exact loop
 * scheduling, and the varispeed pitch implementation are project choices, not
 * a recreation of Line 6 DSP or current Helix Stadium parameter parity. This
 * first version uses milliseconds only; tempo-synced note divisions and
 * manufacturer-specific ranges/defaults are not inferred.
 *
 * The constructor allocates one bounded stereo history ring (up to 1 MiB).
 * Processing is allocation-free and uses the same ring for the pre-trigger
 * capture and frozen loop, so activating the block does not copy audio or
 * allocate memory. The dry path has no fixed latency.
 */
class TesselatorDelay final : public Effect {
public:
    explicit TesselatorDelay(float sample_rate = 48000.0F,
                             TesselatorParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "tesselator-delay";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this) + storage_.capacity() * sizeof(float);
    }
    [[nodiscard]] float sample_rate() const noexcept { return sample_rate_; }
    [[nodiscard]] float maximum_step_ms() const noexcept;
    [[nodiscard]] TesselatorParameters parameters() const noexcept {
        return parameters_;
    }

    // configure() is intended to be called from the owning audio/control
    // thread, matching the other effect processors in the project.
    void configure(TesselatorParameters parameters) noexcept;
    void set_enabled(bool enabled) noexcept {
        enabled_.store(enabled, std::memory_order_relaxed);
    }
    [[nodiscard]] bool enabled() const noexcept {
        return enabled_.load(std::memory_order_relaxed);
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 384000.0F;
    static constexpr float kMinimumStepMs = 20.0F;
    static constexpr float kPublishedMaximumStepMs = 2000.0F;
    static constexpr float kMaximumFilterHz = 20000.0F;
    static constexpr float kMinimumFilterHz = 20.0F;
    static constexpr float kMaximumLevelDb = 12.0F;
    static constexpr float kMinimumLevelDb = -60.0F;

    [[nodiscard]] float parameter_step_ms(std::uint32_t step) const noexcept;
    void begin_capture() noexcept;
    void begin_step() noexcept;
    void advance_step() noexcept;
    [[nodiscard]] float step_position() const noexcept;
    [[nodiscard]] float step_speed() const noexcept;
    [[nodiscard]] float read_capture(std::size_t step_frames,
                                     float position,
                                     std::uint16_t channel) const noexcept;
    [[nodiscard]] std::size_t wrapped_index(std::int64_t index) const noexcept;
    void write_history(float left, float right) noexcept;

    float sample_rate_ = 48000.0F;
    std::size_t capacity_frames_ = 1U;
    std::vector<float> storage_{};
    TesselatorParameters parameters_{};
    std::atomic<bool> enabled_{false};
    bool capture_frozen_ = false;
    bool sequence_descending_ = false;
    bool segment_reverse_ = false;
    std::uint32_t current_step_ = 0U;
    std::uint64_t step_serial_ = 0U;
    std::size_t write_frame_ = 0U;
    std::size_t capture_end_frame_ = 0U;
    std::size_t segment_frames_ = 1U;
    float segment_elapsed_ = 0.0F;
    float wet_mix_ = 0.0F;
    float wet_mix_step_ = 1.0F;
    float playback_speed_ = 1.0F;
    float hp_alpha_ = 1.0F;
    float lp_alpha_ = 0.0F;
    bool hp_enabled_ = false;
    bool lp_enabled_ = false;
    float hp_previous_input_[2]{};
    float hp_previous_output_[2]{};
    float lp_previous_output_[2]{};
};

} // namespace tabletfx
