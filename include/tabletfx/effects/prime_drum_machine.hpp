#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx::effects {

// Project-authored patterns; these names do not claim to match Prime's factory
// style names or its 134 documented styles.
enum class DrumMachineStyle : std::uint8_t {
    rock = 0,
    pop = 1,
    shuffle = 2,
    half_time = 3,
};

// The manual exposes an Accent Select control but does not publish its full
// list. These are project-authored synthesized sounds, not Prime kit samples.
enum class DrumMachineAccent : std::uint8_t {
    kick = 0,
    snare = 1,
    hi_hat = 2,
    tom = 3,
    crash = 4,
};

// Prime documents fixed, random, and round-robin fill selection but does not
// establish a universal fill count. TabletFX exposes four authored variations.
enum class DrumMachineFillSelect : std::uint8_t {
    round_robin = 0,
    random = 1,
    fixed = 2,
};

// The manufacturer documents these Next Pattern action modes but does not
// publish project Part contents or sequencing. These modes operate on the two
// original project Parts below; their timing and transition audio are project
// choices, not Prime/BFD behavior.
enum class DrumMachineNextPatternMode : std::uint8_t {
    bridge = 0,
    fill = 1,
    fill_hold = 2,
};

// Prime's v5.0 user guide and current support page identify these controls,
// but do not publish editable numeric ranges/defaults. All numeric values and
// defaults here are therefore TabletFX choices, not copied Prime settings.
// Evidence checked: Prime User Guide v5.0.0 §4.11, cumulative v5.0.0 release
// notes in Firmware Update Instructions v5.2.0 (Oct 2026), and the current
// Drum Machine support page:
// https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf
// https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf
// https://support.headrushfx.com/en/support/solutions/articles/69000875010-headrush-fx-drum-machine-setup-and-troubleshooting
// Prime §4.11.3 (printed pp. 46–47) describes fixed, random, and round-robin
// Fill Select plus per-fill enable boxes for Random/Round Robin. Its eight-slot
// screenshot is an example; the universal count, defaults, and v5.2 continuity
// are not established. TabletFX's four fills below are project-authored.
struct DrumMachineParameters {
    double tempo_bpm = 120.0;        // Project range: 40..300 BPM.
    // Project scale for the generated drum layer relative to the input.
    float mix = 0.25F;               // Project range: 0..1.
    // The Prime guide's main screen has a separate kit Volume control. 1.0 is
    // this project's unity-volume default, not a documented Prime default.
    float volume = 1.0F;              // Project range: 0..1.
    float intensity = 0.65F;         // Project range: 0..1.
    float groove = 0.0F;             // Project range: 0..1 swing amount.
    // These per-voice balances are project-only controls; Prime's reviewed
    // documentation does not list them as Drum Machine parameters.
    float kick_mix = 0.75F;          // Project range: 0..1.
    float snare_mix = 0.65F;         // Project range: 0..1.
    float cymbal_mix = 0.35F;        // Project range: 0..1.
    float tom_mix = 0.30F;           // Project range: 0..1.
    float eq_db = 0.0F;              // Project range: -12..+12 dB high shelf.
    float timbre = 0.5F;             // Project range: 0..1.
    float tuning_semitones = 0.0F;   // Project range: -12..+12 semitones.
    float reverb = 0.12F;            // Project range: 0..1.
    float drive = 0.0F;              // Project range: 0..1.
    // Project range: 1..4-bar phrase; a light tom turnaround marks its end.
    std::uint8_t length_bars = 1U;
    DrumMachineStyle style = DrumMachineStyle::rock;
    // Prime documents these behaviors but not their numeric defaults. The
    // project starts both off; style BPMs and fill interval are project-only.
    bool auto_tempo = false;
    bool auto_fill = false;
    std::uint8_t auto_fill_rate_bars = 4U;  // Project range: 1..16 bars.
    // Prime documents these four accent controls, but not their editable
    // ranges/defaults or the quantize grid. These values and beat-grid choice
    // are project-authored. One-Shot and Quantize default to the low-latency,
    // complete-hit behavior chosen for this synthesized accent voice.
    DrumMachineAccent accent_select = DrumMachineAccent::crash;
    bool accent_one_shot = true;
    bool accent_quantize = false;
    float accent_volume = 1.0F;  // Project range: 0..1, separate from kit volume.
    // Project-authored four-fill bank. The Prime screenshot's count/default
    // does not establish a universal factory count or enable mask.
    DrumMachineFillSelect fill_select = DrumMachineFillSelect::fixed;
    std::uint8_t fill_enabled_mask = 0x0FU;
    std::uint8_t fixed_fill_index = 0U;  // Project range: 0..3.
    // Project-authored Next Pattern gesture behavior. Bridge is the safe
    // default: a tap fills and stays on the current project Part.
    DrumMachineNextPatternMode next_pattern_mode =
        DrumMachineNextPatternMode::bridge;
};

// A small, deterministic synthesized rhythm generator for Loop & performance.
// It adds kick/snare/hat/tom/crash voices to the input without allocation.
// It is not a sampler and does not reproduce Prime's BFD assets, kits, styles,
// or pattern behavior. Its optional four-beat count-in uses the project's
// kick/hat synthesis; the manufacturer does not document the count-in sound.
class DrumMachine final : public tabletfx::Effect {
public:
    explicit DrumMachine(float sample_rate = 48000.0F,
                         std::uint16_t channels = 2U,
                         DrumMachineParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "drum-machine";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    [[nodiscard]] const DrumMachineParameters& parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] std::uint8_t current_step() const noexcept {
        return current_step_;
    }
    [[nodiscard]] std::uint8_t current_bar() const noexcept {
        return current_bar_;
    }
    [[nodiscard]] std::uint8_t selected_fill_index() const noexcept {
        return selected_fill_index_;
    }
    [[nodiscard]] bool running() const noexcept { return running_; }
    [[nodiscard]] std::uint8_t current_project_part() const noexcept {
        return variation_ ? 2U : 1U;
    }
    [[nodiscard]] bool bridge_transition_active() const noexcept {
        return bridge_transition_active_;
    }
    [[nodiscard]] bool outro_active() const noexcept { return outro_active_; }
    [[nodiscard]] bool count_in_active() const noexcept {
        return count_in_active_;
    }
    [[nodiscard]] bool muted() const noexcept { return muted_; }
    [[nodiscard]] std::size_t reverb_delay_frames(std::size_t line) const noexcept {
        return line < reverb_delays_.size() ? reverb_delays_[line] : 0U;
    }

    void configure(DrumMachineParameters parameters) noexcept;
    [[nodiscard]] bool set_sample_rate(float sample_rate) noexcept;
    void set_running(bool running) noexcept;
    // Starts a project-authored four-beat count-in before the pattern.
    void start_with_count_in() noexcept;
    void set_muted(bool muted) noexcept { muted_ = muted; }
    void set_variation(bool variation) noexcept { variation_ = variation; }
    // Trigger/release an accent. With Quantize on, a running pattern waits for
    // the next quarter-note boundary; a stopped generator triggers immediately.
    void trigger_accent() noexcept;
    void release_accent() noexcept;
    void trigger_fill() noexcept;
    // Project-authored Next Pattern gestures. The hold is evaluated at the
    // next bar boundary; request_outro is the double-tap action independent
    // of the selected Next Pattern mode.
    void next_pattern_press() noexcept;
    void next_pattern_release() noexcept;
    void request_outro() noexcept;
    void reset() noexcept override;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;

private:
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kAccentReleaseMs = 2.0F;
    // Four fixed delay lines sized for the longest 29.9 ms project-authored
    // reverb tap at any supported rate, including 96 kHz. 3072 frames cover
    // the 2871-frame maximum with bounded fixed storage.
    static constexpr float kMaximumSampleRate = 96000.0F;
    static constexpr float kMaximumGeneratedSample = 8.0F;
    static constexpr float kPi = 3.14159265358979323846F;
    static constexpr float kTwoPi = 2.0F * kPi;
    static constexpr std::size_t kReverbLineLength = 3072U;
    static constexpr std::size_t kStepCount = 16U;

    struct Voice {
        float envelope = 0.0F;
        float amplitude = 0.0F;
        float phase = 0.0F;
        float phase_increment = 0.0F;
        float previous_noise = 0.0F;
        float highpass_state = 0.0F;
        std::uint32_t random_state = 1U;
    };

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    [[nodiscard]] static double bounded(double value, double fallback,
                                        double minimum, double maximum) noexcept;
    [[nodiscard]] static bool valid_style(DrumMachineStyle style) noexcept;
    [[nodiscard]] std::uint8_t select_fill() noexcept;
    [[nodiscard]] std::uint32_t next_fill_random() noexcept;
    void handle_pattern_bar_boundary() noexcept;
    [[nodiscard]] static double project_tempo_for_style(
        DrumMachineStyle style) noexcept;
    [[nodiscard]] float next_noise(Voice& voice) noexcept;
    [[nodiscard]] float process_kick(Voice& voice) noexcept;
    [[nodiscard]] float process_snare(Voice& voice) noexcept;
    [[nodiscard]] float process_hat(Voice& voice) noexcept;
    [[nodiscard]] float process_tom(Voice& voice) noexcept;
    [[nodiscard]] float process_crash(Voice& voice) noexcept;
    [[nodiscard]] float process_accent() noexcept;
    void start_accent() noexcept;
    void trigger_step() noexcept;
    void trigger_count_in_beat() noexcept;
    void trigger_voice(Voice& voice, float amplitude) noexcept;
    void trigger_swing_hat(float amplitude) noexcept;
    void reverb_sample(float input, float& left, float& right) noexcept;
    [[nodiscard]] float saturate(float sample) const noexcept;
    [[nodiscard]] static float finite_input(float sample) noexcept;

    float sample_rate_;
    std::uint16_t channels_;
    DrumMachineParameters parameters_{};
    double step_phase_increment_ = 0.0;
    double step_phase_ = 0.0;
    float tuning_ratio_ = 1.0F;
    float high_shelf_gain_ = 1.0F;
    float tone_coefficient_ = 0.1F;
    float tone_state_[2]{};
    float decay_kick_ = 0.999F;
    float decay_snare_ = 0.999F;
    float decay_hat_ = 0.999F;
    float decay_tom_ = 0.999F;
    float decay_crash_ = 0.999F;
    Voice kick_{};
    Voice snare_{};
    Voice hat_{};
    Voice tom_{};
    Voice crash_{};
    Voice accent_voice_{};
    DrumMachineAccent active_accent_select_ = DrumMachineAccent::crash;
    std::uint32_t accent_release_remaining_frames_ = 0U;
    std::uint32_t accent_release_total_frames_ = 0U;
    std::uint32_t fill_random_state_ = 0x6D2B79F5U;
    std::array<std::array<float, kReverbLineLength>, 4U> reverb_lines_{};
    std::array<std::size_t, 4U> reverb_delays_{};
    std::array<float, 4U> reverb_feedback_{0.46F, 0.48F, 0.50F, 0.52F};
    std::size_t reverb_write_ = 0U;
    std::uint32_t swing_hat_delay_frames_ = 0U;
    float swing_hat_amplitude_ = 0.0F;
    std::uint8_t current_step_ = 0U;
    std::uint8_t current_bar_ = 0U;
    // Completed pattern bars since the most recent scheduled project fill.
    std::uint8_t bars_since_auto_fill_ = 0U;
    std::uint8_t selected_fill_index_ = 0U;
    std::uint8_t round_robin_next_fill_ = 0U;
    // Starting a new accompaniment is an explicit transport action; enabling
    // the effect must not unexpectedly add drums to playback.
    bool running_ = false;
    bool muted_ = false;
    bool variation_ = false;
    bool started_ = false;
    bool count_in_active_ = false;
    bool accent_pending_ = false;
    bool accent_beat_boundary_ = false;
    bool accent_releasing_ = false;
    bool fill_pending_ = false;
    bool next_pattern_pressed_ = false;
    bool next_pattern_fill_pending_ = false;
    bool next_pattern_fill_selected_ = false;
    bool next_pattern_fill_completed_ = false;
    bool next_pattern_action_pending_ = false;
    bool bridge_transition_active_ = false;
    bool bridge_transition_release_pending_ = false;
    bool outro_requested_ = false;
    bool outro_active_ = false;
};

}  // namespace tabletfx::effects
