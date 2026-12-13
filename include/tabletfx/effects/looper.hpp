#pragma once

#include "tabletfx/effects/loop_quantizer.hpp"

#include "tabletfx/effect.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <memory>
#include <span>
#include <stdexcept>
#include <string_view>
#include <utility>
#include <vector>

namespace tabletfx {

enum class LooperState : std::uint8_t {
    Stopped,
    Recording,
    Playing,
    Overdubbing,
    ShortCutRecording,
};

enum class LooperSpeed : std::uint8_t {
    Half,
    Normal,
    Double,
};

/*
 * A small project-authored mono/stereo phrase looper. At 48 kHz, stereo
 * capacity is four seconds. A second equally sized buffer supports one-level
 * undo/redo; both are reserved in the constructor, and process() does not
 * allocate. Up to four additional saved-file layers can be staged on demand
 * while stopped; their sample vectors are also read without allocation in
 * process(). Undo snapshots are copied when a recording, overdub, or clear is
 * requested, outside the audio callback. The fixed frame cap keeps memory
 * bounded at other sample rates too (so duration is shorter above 48 kHz).
 *
 * This is an intentionally small core, not a recreation of a commercial
 * looper. It has one recorded loop plus up to four separately loaded saved-file
 * layers, optional project-authored recording quantization, host-owned WAV
 * slots, and no overdub while reversed or half-speed. Saved-file layers mix
 * additively with the active input/base-loop output, using 1/sqrt(N) layer
 * normalization to bound aggregate gain; their playback positions restart at
 * frame zero on Play and their lengths wrap independently.
 * Quantization defaults off. When enabled, manual and threshold-triggered
 * recording starts and recording stops wait for the next selected grid; its
 * choices and timing bounds are project-authored. A monotonic absolute frame
 * clock advances once per valid process block and continues across quantizer
 * toggles and audio resets. The project-authored double_loop() action makes a
 * second copy of the recorded loop. While stopped it copies synchronously;
 * during forward, full-speed cyclic playback it copies at most 1,024
 * interleaved samples per process() call while playback continues. The
 * project-authored cut_at_playhead() keeps the prefix before the current
 * forward playback cursor and stops. XR1 User Manual V1.1.0 describes Doubler
 * during playback and Cut after Double, but not this copy schedule or the
 * playhead interaction; this implementation does not claim vendor parity:
 * https://wiki.xrecer.com/docs/looper/index.html
 * The project-authored Doubler Level applies a bounded gain to the previously
 * accumulated loop on each new overdub. It defaults to 0 dB (no attenuation);
 * the XR1 manual names a similarly ranged control but does not specify its
 * precise per-sample implementation or firmware applicability. Double can be
 * armed during overdubbing to extend a longer take: each completed loop adds
 * another repeated copy of the pre-overdub loop, with the take captured into
 * the new region. Extension reuses the fixed buffers, grows geometrically up
 * to capacity, and stops at capacity rather than wrapping or allocating.
 * Optional project-authored auto-record waits while stopped for an input-peak
 * threshold crossing; the crossing frame is included in the replacement loop
 * and the previous loop remains undoable.
 * Stored and overdubbed samples are sanitized and bounded to +/-16.0 to keep
 * accumulated floating-point audio finite while allowing internal headroom.
 * Reverse and half-speed affect playback only; half-speed uses linear
 * interpolation and lowers pitch by an octave. The owner should serialize
 * control calls with audio processing or issue them at callback boundaries.
 * The browser worklet handles controls between process() calls on the audio
 * thread; snapshot copies may delay a later callback and have not been
 * profiled for glitch-free real-time operation.
 *
 * Manufacturer comparison context checked 2026-11-22 (these limits are not
 * inherited by this class):
 * - MELOFTY Axom Max User Manual V1.7.4 documents a stereo phrase looper up
 *   to 3,600 seconds, reverse/half-speed, and threshold-triggered Auto Record
 *   standby; it does not publish the threshold range or default:
 *   https://cdn.rockboard.de/nos/data/erp/Artikell_PDF/Manual_PDF/Melofty/EN/MEL_AXOM_MAX_Manual_EN.pdf
 * - Fender's v1.7 update article says the looper was extended to three
 *   minutes, while its product page still advertises 60 seconds stereo.
 *   Firmware notes v1.4.71 list reverse, half-speed, and undo assignments
 *   for the Global Looper. Keep these source/version claims distinct:
 *   https://www.fender.com/articles/parts-and-accessories/tone-master-pros-latest-firmware-update-is-one
 *   https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates
 * - Helix Stadium Models manual rev-d-v1.3 documents multiple looper block
 *   types and different mono/stereo and half-speed limits: Deluxe/1 Switch
 *   up to 120 s mono or 60 s stereo (double at half speed); Shuffling up to
 *   60 s mono or 30 s stereo. One looper block is allowed per preset:
 *   https://manuals.line6.com/en/helix-stadium/live/looper-block
 * - Fractal's FM9 Blocks Guide documents a stereo looper up to 120 seconds
 *   with undo. The guide's exact applicability to FM9 Mk II Turbo/current
 *   firmware has not been established:
 *   https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf
 * - HeadRush Prime's official FAQ documents up to 50 layers, five minutes
 *   per layer, and 20 minutes total; the FAQ's exact firmware applicability
 *   was not stated:
 *   https://support.headrushfx.com/en/support/solutions/articles/69000834532-headrush-prime-frequently-asked-questions
 * - XRecer's official XR1 FAQ documents up to four minutes per loop and
 *   eight saved Loop Files; its effect is a one-block-per-preset Looper or
 *   Simple Looper. Current firmware applicability is not stated:
 *   https://www.xrecer.com/pages/faq
 */
class Looper final : public Effect {
public:
    static constexpr std::size_t kMaximumFrames = 4U * 48000U;
    static constexpr std::size_t kMaximumSavedLoopFileLayers = 4U;
    static constexpr std::size_t kMaximumSavedLoopFileSlots = 8U;
    static constexpr std::uint16_t kMinimumChannels = 1U;
    static constexpr std::uint16_t kMaximumChannels = 2U;
    static constexpr float kSafetyCeiling = 16.0F;
    static constexpr float kMinimumPlaybackLevelDb = -50.0F;
    static constexpr float kMaximumPlaybackLevelDb = 0.0F;
    static constexpr float kDefaultPlaybackLevelDb = 0.0F;
    static constexpr float kMinimumDoublerLevelDb = -50.0F;
    static constexpr float kMaximumDoublerLevelDb = 0.0F;
    static constexpr float kDefaultDoublerLevelDb = 0.0F;
    static constexpr float kMinimumDoublerLevelGain = 0.00316227766F;
    static constexpr float kMaximumDoublerLevelGain = 1.0F;
    static constexpr float kMaximumCutoffHz = 20000.0F;
    static constexpr float kDefaultAutoRecordThresholdDb = -36.0F;
    static constexpr float kMinimumAutoRecordThresholdDb = -90.0F;
    static constexpr float kMaximumAutoRecordThresholdDb = 0.0F;

    explicit Looper(std::uint16_t channels = 2U)
        : channels_(validate_channels(channels)),
          first_buffer_(std::make_unique<float[]>(kMaximumFrames * channels_)),
          second_buffer_(std::make_unique<float[]>(kMaximumFrames * channels_)),
          active_buffer_(first_buffer_.get()),
          history_buffer_(second_buffer_.get()) {}

    Looper(const Looper&) = delete;
    Looper& operator=(const Looper&) = delete;
    Looper(Looper&&) = delete;
    Looper& operator=(Looper&&) = delete;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "phrase-looper";
    }

    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        std::size_t result = sizeof(*this) +
            2U * kMaximumFrames * static_cast<std::size_t>(channels_) *
                sizeof(float);
        if (saved_loop_file_layers_) {
            result += sizeof(*saved_loop_file_layers_);
            for (const SavedLoopFileLayer& layer : *saved_loop_file_layers_) {
                result += layer.samples.capacity() * sizeof(float);
            }
        }
        return result;
    }

    [[nodiscard]] std::uint16_t channels() const noexcept { return channels_; }
    [[nodiscard]] LooperState state() const noexcept { return state_; }
    [[nodiscard]] std::size_t loop_frames() const noexcept { return loop_frames_; }
    [[nodiscard]] bool double_pending() const noexcept {
        return double_pending_ || pending_record_stop_overdub_;
    }

    // Host-side persistence helpers. Call only while control access is
    // serialized with process(); the browser worklet and WASAPI host do this
    // from their audio/control boundary. These operations copy into already
    // reserved storage and never allocate. The fixed four-second capacity is
    // a project limit; it does not inherit XR1 Loop File duration or format.
    [[nodiscard]] std::size_t copy_loop_samples(
        std::span<float> destination) const noexcept {
        if (state_ != LooperState::Stopped || loop_frames_ == 0U ||
            pending_record_start_ || pending_record_stop_ ||
            pending_speed_change_ || double_pending_) {
            return 0U;
        }
        const std::size_t sample_count = loop_frames_ * channels_;
        if (destination.size() < sample_count) return 0U;
        std::copy_n(active_buffer_, sample_count, destination.data());
        return sample_count;
    }

    [[nodiscard]] bool load_loop_samples(
        std::span<const float> samples) noexcept {
        if (state_ != LooperState::Stopped || pending_record_start_ ||
            pending_record_stop_ || pending_speed_change_ || double_pending_ ||
            samples.empty() ||
            samples.size() % channels_ != 0U) {
            return false;
        }
        const std::size_t frames = samples.size() / channels_;
        if (frames == 0U || frames > kMaximumFrames) return false;

        for (std::size_t sample = 0U; sample < samples.size(); ++sample) {
            history_buffer_[sample] = bounded_sample(samples[sample]);
        }

        history_frames_ = loop_frames_;
        std::swap(active_buffer_, history_buffer_);
        loop_frames_ = frames;
        history_is_shared_ = false;
        undo_available_ = history_frames_ > 0U;
        redo_available_ = false;
        split_clip_ = false;
        short_cut_history_edit_ = false;
        split_start_frame_ = 0U;
        split_replacement_frames_ = 0U;
        short_cut_previous_frames_ = 0U;
        short_cut_new_frames_ = 0U;
        short_cut_start_frame_ = 0U;
        short_cut_capture_frames_ = 0U;
        record_position_ = 0U;
        playback_position_ = 0.0;
        pending_record_start_ = false;
        pending_record_stop_ = false;
        pending_record_stop_play_once_ = false;
        pending_record_stop_overdub_ = false;
        pending_speed_change_ = false;
        pending_playback_speed_ = LooperSpeed::Normal;
        reverse_ = false;
        playback_speed_ = LooperSpeed::Normal;
        one_shot_ = false;
        stop_overdub_at_boundary_ = false;
        overdub_double_armed_ = false;
        overdub_extension_target_frames_ = 0U;
        auto_record_above_threshold_ = false;
        state_ = LooperState::Stopped;
        reset_cutoff_state();
        return true;
    }

    // Saved files are project-authored accompaniment layers. Prepare or
    // remove them only while stopped; process() reads fixed vectors and never
    // allocates. Browser hosts may fill a prepared layer incrementally between
    // callbacks through begin/write-buffer/advance/finish.
    [[nodiscard]] bool begin_saved_loop_file_layer(
        std::size_t slot, std::size_t frames, std::uint16_t channels,
        std::uint32_t sample_rate_hz) noexcept {
        if (slot == 0U || slot > kMaximumSavedLoopFileSlots || frames == 0U ||
            frames > kMaximumFrames || channels != channels_ ||
            sample_rate_hz != quantizer_.sample_rate_hz() ||
            state_ != LooperState::Stopped || saved_loop_files_playing_ ||
            double_pending_) {
            return false;
        }
        try {
            if (!saved_loop_file_layers_) {
                saved_loop_file_layers_ =
                    std::make_unique<SavedLoopFileLayerArray>();
            }
            SavedLoopFileLayer* layer = find_saved_loop_file_layer(slot);
            if (layer != nullptr) return false;
            layer = find_empty_saved_loop_file_layer();
            if (layer == nullptr) return false;
            layer->slot = slot;
            layer->frames = frames;
            layer->sample_rate_hz = sample_rate_hz;
            layer->write_offset = 0U;
            layer->loading = true;
            layer->loaded = false;
            layer->playback_frame = 0U;
            layer->samples.resize(frames * channels_);
            return true;
        } catch (...) {
            if (saved_loop_file_layers_) {
                if (SavedLoopFileLayer* layer = find_saved_loop_file_layer(slot)) {
                    *layer = {};
                }
            }
            return false;
        }
    }

    [[nodiscard]] float* saved_loop_file_layer_write_buffer(
        std::size_t slot) noexcept {
        SavedLoopFileLayer* layer = find_saved_loop_file_layer(slot);
        return layer != nullptr && layer->loading
                   ? layer->samples.data()
                   : nullptr;
    }

    [[nodiscard]] bool advance_saved_loop_file_layer(
        std::size_t slot, std::size_t sample_count) noexcept {
        SavedLoopFileLayer* layer = find_saved_loop_file_layer(slot);
        if (layer == nullptr || !layer->loading || sample_count == 0U ||
            sample_count > layer->samples.size() - layer->write_offset) {
            return false;
        }
        const std::size_t end = layer->write_offset + sample_count;
        for (std::size_t index = layer->write_offset; index < end; ++index) {
            layer->samples[index] = bounded_sample(layer->samples[index]);
        }
        layer->write_offset = end;
        return true;
    }

    [[nodiscard]] bool finish_saved_loop_file_layer(
        std::size_t slot) noexcept {
        SavedLoopFileLayer* layer = find_saved_loop_file_layer(slot);
        if (layer == nullptr || !layer->loading ||
            layer->write_offset != layer->samples.size()) {
            return false;
        }
        layer->loading = false;
        layer->loaded = true;
        layer->write_offset = 0U;
        return true;
    }

    [[nodiscard]] bool load_saved_loop_file_layer(
        std::size_t slot, std::span<const float> samples,
        std::uint16_t channels, std::uint32_t sample_rate_hz) noexcept {
        if (channels == 0U || samples.empty() || samples.size() % channels != 0U ||
            !begin_saved_loop_file_layer(slot, samples.size() / channels,
                                         channels, sample_rate_hz)) {
            return false;
        }
        float* destination = saved_loop_file_layer_write_buffer(slot);
        if (destination == nullptr) {
            (void)remove_saved_loop_file_layer(slot);
            return false;
        }
        std::copy(samples.begin(), samples.end(), destination);
        if (!advance_saved_loop_file_layer(slot, samples.size()) ||
            !finish_saved_loop_file_layer(slot)) {
            (void)remove_saved_loop_file_layer(slot);
            return false;
        }
        return true;
    }

    // Transfer an already-decoded host buffer into the stopped looper without
    // a second full-size allocation or sample copy. The caller keeps ownership
    // if validation fails; on success the layer owns and sanitizes the vector.
    [[nodiscard]] bool adopt_saved_loop_file_layer(
        std::size_t slot, std::vector<float>&& samples,
        std::uint16_t channels, std::uint32_t sample_rate_hz) noexcept {
        if (slot == 0U || slot > kMaximumSavedLoopFileSlots ||
            samples.empty() || channels == 0U || channels != channels_ ||
            samples.size() % channels != 0U ||
            samples.size() / channels > kMaximumFrames ||
            sample_rate_hz != quantizer_.sample_rate_hz() ||
            state_ != LooperState::Stopped || saved_loop_files_playing_) {
            return false;
        }
        try {
            if (!saved_loop_file_layers_) {
                saved_loop_file_layers_ =
                    std::make_unique<SavedLoopFileLayerArray>();
            }
            if (find_saved_loop_file_layer(slot) != nullptr) return false;
            SavedLoopFileLayer* layer = find_empty_saved_loop_file_layer();
            if (layer == nullptr) return false;
            for (float& sample : samples) sample = bounded_sample(sample);
            layer->samples = std::move(samples);
            layer->slot = slot;
            layer->frames = layer->samples.size() / channels_;
            layer->playback_frame = 0U;
            layer->write_offset = 0U;
            layer->sample_rate_hz = sample_rate_hz;
            layer->loading = false;
            layer->loaded = true;
            return true;
        } catch (...) {
            return false;
        }
    }

    [[nodiscard]] bool remove_saved_loop_file_layer(
        std::size_t slot) noexcept {
        if (slot == 0U || slot > kMaximumSavedLoopFileSlots ||
            state_ != LooperState::Stopped || saved_loop_files_playing_) {
            return false;
        }
        SavedLoopFileLayer* layer = find_saved_loop_file_layer(slot);
        if (layer == nullptr) return false;
        *layer = {};
        return true;
    }

    [[nodiscard]] bool saved_loop_file_layer_loaded(
        std::size_t slot) const noexcept {
        const SavedLoopFileLayer* layer = find_saved_loop_file_layer(slot);
        return layer != nullptr && layer->loaded;
    }

    [[nodiscard]] std::size_t saved_loop_file_layer_frames(
        std::size_t slot) const noexcept {
        const SavedLoopFileLayer* layer = find_saved_loop_file_layer(slot);
        return layer != nullptr && layer->loaded ? layer->frames : 0U;
    }

    [[nodiscard]] std::size_t saved_loop_file_layer_count() const noexcept {
        if (!saved_loop_file_layers_) return 0U;
        return static_cast<std::size_t>(std::count_if(
            saved_loop_file_layers_->begin(), saved_loop_file_layers_->end(),
            [](const SavedLoopFileLayer& layer) { return layer.loaded; }));
    }

    [[nodiscard]] bool saved_loop_files_playing() const noexcept {
        return saved_loop_files_playing_;
    }

    [[nodiscard]] static constexpr std::size_t maximum_frames() noexcept {
        return kMaximumFrames;
    }
    [[nodiscard]] bool can_undo() const noexcept { return undo_available_; }
    [[nodiscard]] bool can_redo() const noexcept { return redo_available_; }
    [[nodiscard]] bool reverse() const noexcept { return reverse_; }
    [[nodiscard]] bool half_speed() const noexcept {
        return playback_speed_ == LooperSpeed::Half;
    }
    [[nodiscard]] bool double_speed() const noexcept {
        return playback_speed_ == LooperSpeed::Double;
    }
    [[nodiscard]] LooperSpeed playback_speed() const noexcept {
        return playback_speed_;
    }
    [[nodiscard]] bool one_shot() const noexcept { return one_shot_; }
    [[nodiscard]] float overdub_level() const noexcept { return overdub_level_; }
    [[nodiscard]] float doubler_level_gain() const noexcept {
        return earlier_layer_gain_;
    }
    [[nodiscard]] float playback_level_db() const noexcept {
        return playback_level_db_;
    }
    [[nodiscard]] float low_cut_hz() const noexcept { return low_cut_hz_; }
    [[nodiscard]] float high_cut_hz() const noexcept { return high_cut_hz_; }
    [[nodiscard]] float maximum_cutoff_hz() const noexcept {
        return std::min(kMaximumCutoffHz,
                        0.45F * static_cast<float>(
                                    quantizer_.sample_rate_hz()));
    }
    [[nodiscard]] bool auto_record_enabled() const noexcept {
        return auto_record_enabled_;
    }
    [[nodiscard]] float auto_record_threshold_db() const noexcept {
        return auto_record_threshold_db_;
    }
    [[nodiscard]] bool quantization_enabled() const noexcept {
        return quantizer_.enabled();
    }
    [[nodiscard]] std::uint32_t quantization_sample_rate_hz() const noexcept {
        return quantizer_.sample_rate_hz();
    }
    [[nodiscard]] double quantization_bpm() const noexcept {
        return quantizer_.bpm();
    }
    [[nodiscard]] effects::LoopBeatSubdivision quantization_subdivision() const noexcept {
        return quantizer_.subdivision();
    }
    [[nodiscard]] bool speed_change_tempo_sync_enabled() const noexcept {
        return speed_change_tempo_sync_enabled_;
    }
    [[nodiscard]] bool speed_change_quantization_enabled() const noexcept {
        return speed_change_quantization_enabled_;
    }
    [[nodiscard]] bool speed_change_pending() const noexcept {
        return pending_speed_change_;
    }

    // Quantization is an opt-in project timing aid, not a hardware-parity
    // claim. Toggling it cancels queued record/stop actions and restarts the
    // quantizer's absolute frame clock.
    void set_quantization_enabled(bool enabled) noexcept {
        if (quantizer_.enabled() == enabled) return;
        quantizer_.set_enabled(enabled);
        pending_record_start_ = false;
        pending_record_stop_ = false;
        pending_record_stop_play_once_ = false;
        pending_record_stop_overdub_ = false;
    }
    void set_quantization_sample_rate(double sample_rate_hz) noexcept {
        const std::uint32_t previous_sample_rate =
            quantizer_.sample_rate_hz();
        quantizer_.set_sample_rate(sample_rate_hz);
        if (quantizer_.sample_rate_hz() == previous_sample_rate) return;
        reschedule_pending_speed_change();
        low_cut_hz_ = std::min(low_cut_hz_, maximum_cutoff_hz());
        high_cut_hz_ = std::min(high_cut_hz_, maximum_cutoff_hz());
        update_cutoff_coefficients();
        reset_cutoff_state();
    }
    void set_quantization_bpm(double bpm) noexcept {
        quantizer_.set_bpm(bpm);
        reschedule_pending_speed_change();
    }
    void set_quantization_subdivision(
        effects::LoopBeatSubdivision subdivision) noexcept {
        quantizer_.set_subdivision(subdivision);
    }

    // These project-authored options are independent of record start/stop
    // quantization. The current application supplies a local 4/4 tempo phase;
    // it has no shared song-position or MIDI-clock input.
    void set_speed_change_tempo_sync_enabled(bool enabled) noexcept {
        speed_change_tempo_sync_enabled_ = enabled;
        if (!speed_change_tempo_sync_enabled_) apply_pending_speed_change();
    }
    void set_speed_change_quantization_enabled(bool enabled) noexcept {
        speed_change_quantization_enabled_ = enabled;
        if (!speed_change_quantization_enabled_) apply_pending_speed_change();
    }

    // Starts a replacement recording. The prior loop remains undoable.
    [[nodiscard]] bool record() noexcept {
        if (double_pending_ || state_ == LooperState::Recording ||
            state_ == LooperState::ShortCutRecording || pending_record_start_) {
            return false;
        }
        (void)request_recording_at(quantization_frame_);
        return true;
    }

    // Starts playback at the beginning (or end when reverse is selected).
    [[nodiscard]] bool play() noexcept {
        if (double_pending_) return false;
        if (loop_frames_ != 0U) {
            if (!start_playback(false)) return false;
        } else {
            if (state_ != LooperState::Stopped ||
                saved_loop_file_layer_count() == 0U) {
                return false;
            }
            state_ = LooperState::Playing;
        }
        start_saved_loop_files();
        return state_ == LooperState::Playing;
    }

    // Plays one pass through the loop, then returns to dry pass-through.
    // Reverse and Half Time use the same position stepping as ordinary Play.
    [[nodiscard]] bool play_once() noexcept {
        return start_playback(true);
    }

    // Completes the current transport pass. From stopped this starts one
    // one-shot pass; during first-pass recording it finalizes the take and
    // plays it once; during overdub it saves the edit at the next loop wrap.
    // This is a project-authored interpretation of the XR1 manual's Single
    // Play behavior, not XR1 UI or DSP parity.
    [[nodiscard]] bool single_play() noexcept {
        if (double_pending_ || loop_frames_ == 0U || pending_record_start_ ||
            state_ == LooperState::ShortCutRecording) {
            return false;
        }

        switch (state_) {
        case LooperState::Stopped:
            if (pending_record_stop_) return false;
            return start_playback(true);
        case LooperState::Playing:
            if (pending_record_stop_) return false;
            one_shot_ = true;
            return true;
        case LooperState::Recording:
            if (pending_record_stop_) {
                if (pending_record_stop_overdub_) return false;
                pending_record_stop_play_once_ = true;
                return true;
            }
            if (quantizer_.enabled()) {
                const std::uint64_t frames_until_boundary =
                    quantizer_.frames_until_next_boundary(quantization_frame_);
                if (frames_until_boundary > 0U) {
                    pending_record_stop_ = true;
                    pending_record_stop_play_once_ = true;
                    pending_record_stop_frame_ = saturating_add(
                        quantization_frame_, frames_until_boundary);
                    return true;
                }
            }
            finish_recording_for_playback(true);
            return true;
        case LooperState::Overdubbing:
            if (pending_record_stop_) return false;
            stop_overdub_at_boundary_ = true;
            return true;
        case LooperState::ShortCutRecording:
            return false;
        }
        return false;
    }

    // Two taps replace the loop from the current forward, full-speed playhead.
    // The captured suffix uses the fixed history buffer and is not copied into
    // the audio callback. Reverse and Half Time are rejected because the XR1
    // manual does not describe Short Cut behavior in those modes.
    [[nodiscard]] bool short_cut() noexcept {
        if (double_pending_) return false;
        if (state_ == LooperState::ShortCutRecording) {
            return finish_short_cut_recording();
        }
        if (state_ != LooperState::Playing || loop_frames_ == 0U || reverse_ ||
            playback_speed_ != LooperSpeed::Normal || one_shot_ ||
            pending_record_start_ ||
            pending_record_stop_) {
            return false;
        }
        materialize_split_clip();
        short_cut_previous_frames_ = loop_frames_;
        short_cut_start_frame_ = std::min(
            static_cast<std::size_t>(playback_position_), loop_frames_ - 1U);
        short_cut_capture_frames_ = 0U;
        short_cut_resume_position_ = playback_position_;
        undo_available_ = false;
        redo_available_ = false;
        short_cut_history_edit_ = false;
        state_ = LooperState::ShortCutRecording;
        one_shot_ = false;
        return true;
    }

    // Starts a forward, full-speed overdub of the existing loop.
    [[nodiscard]] bool overdub() noexcept {
        if (double_pending_ || loop_frames_ == 0U ||
            state_ == LooperState::Recording ||
            state_ == LooperState::Overdubbing ||
            state_ == LooperState::ShortCutRecording || pending_record_start_) {
            return false;
        }
        snapshot_for_edit();
        reset_cutoff_state();
        record_position_ = 0U;
        playback_position_ = 0.0;
        one_shot_ = false;
        stop_overdub_at_boundary_ = false;
        overdub_double_armed_ = false;
        overdub_extension_target_frames_ = 0U;
        state_ = LooperState::Overdubbing;
        return true;
    }

    // Keep a nonempty prefix of the current loop. The cut retains the audio in
    // place and records only the previous length for constant-time undo/redo.
    [[nodiscard]] bool cut_after_frames(std::size_t frames_to_keep) noexcept {
        if (double_pending_ || loop_frames_ == 0U || frames_to_keep == 0U ||
            frames_to_keep >= loop_frames_ ||
            state_ == LooperState::Recording ||
            state_ == LooperState::Overdubbing ||
            state_ == LooperState::ShortCutRecording || pending_record_start_ ||
            pending_record_stop_) {
            return false;
        }

        materialize_split_clip();

        // This edit only changes the logical loop length. Keep the samples in
        // place and use the history length for constant-time undo and redo.
        history_frames_ = loop_frames_;
        history_is_shared_ = true;
        undo_available_ = true;
        redo_available_ = false;
        short_cut_history_edit_ = false;
        loop_frames_ = frames_to_keep;
        record_position_ = 0U;
        playback_position_ = 0.0;
        one_shot_ = false;
        state_ = LooperState::Stopped;
        return true;
    }

    // Project-authored Cut-at-Playhead control. It keeps the forward,
    // full-speed prefix before the current cursor and stops transport. This
    // gesture is not specified by the XR1 manual; its position is the cursor
    // at the serialized control boundary.
    [[nodiscard]] bool cut_at_playhead() noexcept {
        if (double_pending_ || state_ != LooperState::Playing ||
            loop_frames_ == 0U || reverse_ ||
            playback_speed_ != LooperSpeed::Normal || one_shot_ ||
            pending_record_start_ || pending_record_stop_ ||
            pending_speed_change_ || split_clip_) {
            return false;
        }
        const std::size_t frames_to_keep =
            static_cast<std::size_t>(playback_position_);
        return cut_after_frames(frames_to_keep);
    }

    // A stopped loop is doubled through bounded process() chunks while it
    // stays stopped. During first-pass recording, Double finishes the take and
    // starts an undoable overdub after a bounded snapshot copy. During forward,
    // full-speed playback, the same result is copied into the fixed history
    // buffer in bounded process() chunks so playback can continue without a
    // whole-loop copy in one real-time callback. During overdubbing it arms
    // automatic extension at each loop boundary; appended samples repeat the
    // pre-overdub loop.
    [[nodiscard]] bool double_loop() noexcept {
        if (double_pending_ || pending_record_start_ || pending_record_stop_ ||
            pending_speed_change_ || loop_frames_ == 0U) {
            return false;
        }

        if (state_ == LooperState::Recording) {
            if (quantizer_.enabled()) {
                const std::uint64_t frames_until_boundary =
                    quantizer_.frames_until_next_boundary(quantization_frame_);
                if (frames_until_boundary > 0U) {
                    pending_record_stop_ = true;
                    pending_record_stop_overdub_ = true;
                    pending_record_stop_frame_ = saturating_add(
                        quantization_frame_, frames_until_boundary);
                    return true;
                }
            }
            finish_recording_for_double_overdub();
            return true;
        }

        if (state_ == LooperState::Overdubbing) {
            if (overdub_double_armed_ || loop_frames_ >= kMaximumFrames) {
                return false;
            }
            overdub_double_armed_ = true;
            return true;
        }

        if (loop_frames_ > kMaximumFrames / 2U) return false;

        if (state_ == LooperState::Playing) {
            if (reverse_ || playback_speed_ != LooperSpeed::Normal ||
                one_shot_ || split_clip_ ||
                saved_loop_files_playing_) {
                return false;
            }

            double_copy_original_frames_ = loop_frames_;
            double_copy_source_samples_ = loop_frames_ * channels_;
            double_copy_cursor_samples_ = 0U;
            undo_available_ = false;
            redo_available_ = false;
            short_cut_history_edit_ = false;
            double_pending_ = true;
            return true;
        }

        if (state_ != LooperState::Stopped) return false;
        double_copy_original_frames_ = loop_frames_;
        double_copy_source_samples_ = loop_frames_ * channels_;
        double_copy_cursor_samples_ = 0U;
        undo_available_ = false;
        redo_available_ = false;
        double_pending_ = true;
        return true;
    }

    void stop() noexcept {
        saved_loop_files_playing_ = false;
        if (state_ == LooperState::Overdubbing && overdub_double_armed_ &&
            overdub_extension_target_frames_ > loop_frames_) {
            loop_frames_ = std::max(
                loop_frames_,
                std::min(record_position_, overdub_extension_target_frames_));
        }
        if (pending_record_start_) pending_record_start_ = false;
        if (state_ == LooperState::Recording && quantizer_.enabled()) {
            if (pending_record_stop_) return;
            const std::uint64_t frames_until_boundary =
                quantizer_.frames_until_next_boundary(quantization_frame_);
            if (frames_until_boundary > 0U) {
                pending_record_stop_ = true;
                pending_record_stop_frame_ = saturating_add(
                    quantization_frame_, frames_until_boundary);
                return;
            }
        }
        stop_immediately();
    }

    [[nodiscard]] bool undo() noexcept {
        if (double_pending_) return false;
        if (state_ == LooperState::ShortCutRecording) return false;
        if (short_cut_history_edit_) {
            if (!split_clip_ || !undo_available_) return false;
            loop_frames_ = history_frames_;
            split_clip_ = false;
            undo_available_ = false;
            redo_available_ = true;
            stop_immediately();
            return true;
        }
        if (!undo_available_) return false;
        swap_current_and_history();
        undo_available_ = false;
        redo_available_ = true;
        stop_immediately();
        return true;
    }

    [[nodiscard]] bool redo() noexcept {
        if (double_pending_) return false;
        if (state_ == LooperState::ShortCutRecording) return false;
        if (short_cut_history_edit_) {
            if (split_clip_ || !redo_available_) return false;
            loop_frames_ = short_cut_new_frames_;
            split_clip_ = true;
            undo_available_ = true;
            redo_available_ = false;
            stop_immediately();
            return true;
        }
        if (!redo_available_) return false;
        swap_current_and_history();
        undo_available_ = true;
        redo_available_ = false;
        stop_immediately();
        return true;
    }

    // Clearing is an undoable edit. Clearing an already empty loop is a no-op.
    [[nodiscard]] bool clear() noexcept {
        if (double_pending_) return false;
        stop_immediately();
        if (loop_frames_ == 0U) return false;
        snapshot_for_edit();
        loop_frames_ = 0U;
        playback_position_ = 0.0;
        reverse_ = false;
        playback_speed_ = LooperSpeed::Normal;
        return true;
    }

    // Full host reset: erase loop and history and return to dry pass-through.
    void reset() noexcept override {
        // Lengths gate all reads; stale samples are unreachable until a new
        // recording writes them, so reset is constant-time.
        active_buffer_ = first_buffer_.get();
        history_buffer_ = second_buffer_.get();
        loop_frames_ = 0U;
        history_frames_ = 0U;
        history_is_shared_ = false;
        double_pending_ = false;
        first_pass_double_copy_pending_ = false;
        double_copy_original_frames_ = 0U;
        double_copy_source_samples_ = 0U;
        double_copy_cursor_samples_ = 0U;
        split_clip_ = false;
        short_cut_history_edit_ = false;
        split_start_frame_ = 0U;
        split_replacement_frames_ = 0U;
        short_cut_previous_frames_ = 0U;
        short_cut_new_frames_ = 0U;
        short_cut_start_frame_ = 0U;
        short_cut_capture_frames_ = 0U;
        record_position_ = 0U;
        half_speed_record_phase_ = false;
        playback_position_ = 0.0;
        pending_record_start_ = false;
        pending_record_stop_ = false;
        pending_record_stop_play_once_ = false;
        pending_record_stop_overdub_ = false;
        pending_speed_change_ = false;
        state_ = LooperState::Stopped;
        auto_record_above_threshold_ = false;
        reverse_ = false;
        playback_speed_ = LooperSpeed::Normal;
        one_shot_ = false;
        stop_overdub_at_boundary_ = false;
        overdub_double_armed_ = false;
        overdub_extension_target_frames_ = 0U;
        undo_available_ = false;
        redo_available_ = false;
        reset_cutoff_state();
    }

    void set_reverse(bool enabled) noexcept {
        if (double_pending_) return;
        reverse_ = enabled;
    }
    void set_half_speed(bool enabled) noexcept {
        set_playback_speed(enabled ? LooperSpeed::Half : LooperSpeed::Normal);
    }
    void set_double_speed(bool enabled) noexcept {
        set_playback_speed(enabled ? LooperSpeed::Double : LooperSpeed::Normal);
    }
    void set_playback_speed(LooperSpeed requested) noexcept {
        if (double_pending_) return;
        if (requested != LooperSpeed::Half &&
            requested != LooperSpeed::Normal &&
            requested != LooperSpeed::Double) {
            requested = LooperSpeed::Normal;
        }
        if (pending_speed_change_ && requested == playback_speed_) {
            pending_speed_change_ = false;
            return;
        }
        if (requested == playback_speed_) return;
        if (speed_change_tempo_sync_enabled_ &&
            speed_change_quantization_enabled_ &&
            state_ != LooperState::Stopped) {
            pending_playback_speed_ = requested;
            pending_speed_change_ = true;
            schedule_pending_speed_change();
            return;
        }
        playback_speed_ = requested;
        pending_speed_change_ = false;
    }
    void set_overdub_level(float level) noexcept {
        overdub_level_ = std::isfinite(level)
                             ? std::clamp(level, 0.0F, 1.0F)
                             : 1.0F;
    }
    void set_doubler_level_db(float level_db) noexcept {
        const float bounded = std::isfinite(level_db)
                                  ? std::clamp(level_db,
                                               kMinimumDoublerLevelDb,
                                               kMaximumDoublerLevelDb)
                                  : kDefaultDoublerLevelDb;
        set_doubler_level_gain(std::pow(10.0F, bounded / 20.0F));
    }
    void set_doubler_level_gain(float gain) noexcept {
        earlier_layer_gain_ = std::isfinite(gain)
                                  ? std::clamp(gain,
                                               kMinimumDoublerLevelGain,
                                               kMaximumDoublerLevelGain)
                                  : kMaximumDoublerLevelGain;
    }
    void set_playback_level_db(float level_db) noexcept {
        playback_level_db_ = std::isfinite(level_db)
                                 ? std::clamp(level_db,
                                              kMinimumPlaybackLevelDb,
                                              kMaximumPlaybackLevelDb)
                                 : kDefaultPlaybackLevelDb;
        playback_gain_ = std::pow(10.0F, playback_level_db_ / 20.0F);
    }
    // Project-authored loop-return filters. Zero disables each filter;
    // source documentation does not publish frequency ranges or defaults.
    void set_low_cut_hz(float frequency_hz) noexcept {
        const float bounded = bounded_cutoff(frequency_hz);
        if (low_cut_hz_ == bounded) return;
        low_cut_hz_ = bounded;
        update_cutoff_coefficients();
        reset_cutoff_state();
    }
    void set_high_cut_hz(float frequency_hz) noexcept {
        const float bounded = bounded_cutoff(frequency_hz);
        if (high_cut_hz_ == bounded) return;
        high_cut_hz_ = bounded;
        update_cutoff_coefficients();
        reset_cutoff_state();
    }
    void set_auto_record_enabled(bool enabled) noexcept {
        if (double_pending_) return;
        if (auto_record_enabled_ != enabled) {
            auto_record_above_threshold_ = false;
        }
        auto_record_enabled_ = enabled;
    }
    void set_auto_record_threshold_db(float threshold_db) noexcept {
        auto_record_threshold_db_ = std::isfinite(threshold_db)
                                        ? std::clamp(
                                              threshold_db,
                                              kMinimumAutoRecordThresholdDb,
                                              kMaximumAutoRecordThresholdDb)
                                        : kDefaultAutoRecordThresholdDb;
        auto_record_threshold_amplitude_ = std::pow(
            10.0F, auto_record_threshold_db_ / 20.0F);
        auto_record_above_threshold_ = false;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override {
        if (channels != channels_ || channels == 0U ||
            interleaved.size() % channels != 0U) {
            return;
        }
        advance_pending_double_copy();
        const std::size_t frames = interleaved.size() / channels_;
        const std::uint64_t block_frame_start = quantization_frame_;
        if (state_ == LooperState::Playing && loop_frames_ == 0U &&
            saved_loop_files_playing_) {
            mix_saved_loop_files(interleaved, frames);
            quantization_frame_ = saturating_add(
                block_frame_start, static_cast<std::uint64_t>(frames));
            return;
        }
        if (!quantizer_.enabled() && !pending_speed_change_) {
            if (state_ == LooperState::Stopped && !auto_record_enabled_) {
                quantization_frame_ = saturating_add(
                    block_frame_start, static_cast<std::uint64_t>(frames));
                return;
            }
            (void)process_audio_range(
                interleaved, 0U, frames, block_frame_start, false);
            mix_saved_loop_files(interleaved, frames);
            quantization_frame_ = saturating_add(
                block_frame_start, static_cast<std::uint64_t>(frames));
            return;
        }

        if (state_ == LooperState::Stopped && !auto_record_enabled_ &&
            !pending_record_start_ && !pending_record_stop_ &&
            !pending_speed_change_) {
            quantization_frame_ = saturating_add(
                block_frame_start, static_cast<std::uint64_t>(frames));
            return;
        }

        std::size_t frame = 0U;
        while (frame < frames) {
            const std::uint64_t absolute_frame = saturating_add(
                block_frame_start, static_cast<std::uint64_t>(frame));
            if (apply_due_quantized_action(absolute_frame)) continue;

            std::size_t segment_end = frames;
            std::uint64_t target_frame =
                std::numeric_limits<std::uint64_t>::max();
            if (pending_record_start_) {
                target_frame = pending_record_start_frame_;
            }
            if (pending_record_stop_) {
                target_frame = std::min(target_frame,
                                        pending_record_stop_frame_);
            }
            if (pending_speed_change_) {
                target_frame = std::min(target_frame,
                                        pending_speed_change_frame_);
            }
            if (target_frame > absolute_frame) {
                const std::uint64_t target_offset =
                    target_frame - block_frame_start;
                if (target_offset < static_cast<std::uint64_t>(frames) &&
                    target_offset > static_cast<std::uint64_t>(frame)) {
                    segment_end = static_cast<std::size_t>(target_offset);
                }
            }

            if (segment_end <= frame) continue;
            frame = process_audio_range(
                interleaved, frame, segment_end, block_frame_start, true);
        }

        mix_saved_loop_files(interleaved, frames);

        quantization_frame_ = saturating_add(
            block_frame_start, static_cast<std::uint64_t>(frames));
    }

private:
    static constexpr std::size_t kDoubleCopySamplesPerProcess = 1024U;
    static constexpr std::size_t kFirstPassSnapshotSamplesPerProcess =
        16U * 1024U;

    struct SavedLoopFileLayer {
        std::size_t slot = 0U;
        std::size_t frames = 0U;
        std::size_t playback_frame = 0U;
        std::size_t write_offset = 0U;
        std::uint32_t sample_rate_hz = 0U;
        bool loading = false;
        bool loaded = false;
        std::vector<float> samples;
    };

    using SavedLoopFileLayerArray =
        std::array<SavedLoopFileLayer, kMaximumSavedLoopFileLayers>;

    [[nodiscard]] SavedLoopFileLayer* find_saved_loop_file_layer(
        std::size_t slot) noexcept {
        if (!saved_loop_file_layers_) return nullptr;
        for (SavedLoopFileLayer& layer : *saved_loop_file_layers_) {
            if (layer.slot == slot) return &layer;
        }
        return nullptr;
    }

    [[nodiscard]] const SavedLoopFileLayer* find_saved_loop_file_layer(
        std::size_t slot) const noexcept {
        if (!saved_loop_file_layers_) return nullptr;
        for (const SavedLoopFileLayer& layer : *saved_loop_file_layers_) {
            if (layer.slot == slot) return &layer;
        }
        return nullptr;
    }

    [[nodiscard]] SavedLoopFileLayer* find_empty_saved_loop_file_layer()
        noexcept {
        if (!saved_loop_file_layers_) return nullptr;
        for (SavedLoopFileLayer& layer : *saved_loop_file_layers_) {
            if (layer.slot == 0U) return &layer;
        }
        return nullptr;
    }

    void start_saved_loop_files() noexcept {
        std::size_t active_count = 0U;
        if (saved_loop_file_layers_) {
            for (SavedLoopFileLayer& layer : *saved_loop_file_layers_) {
                if (!layer.loaded ||
                    layer.sample_rate_hz != quantizer_.sample_rate_hz()) {
                    continue;
                }
                layer.playback_frame = 0U;
                ++active_count;
            }
        }
        saved_loop_files_playing_ = active_count != 0U;
        if (loop_frames_ == 0U && saved_loop_files_playing_) {
            state_ = LooperState::Playing;
        }
    }

    void mix_saved_loop_files(std::span<float> interleaved,
                              std::size_t frames) noexcept {
        if (!saved_loop_files_playing_ || !saved_loop_file_layers_) return;
        std::size_t active_count = 0U;
        for (const SavedLoopFileLayer& layer : *saved_loop_file_layers_) {
            if (layer.loaded &&
                layer.sample_rate_hz == quantizer_.sample_rate_hz()) {
                ++active_count;
            }
        }
        if (active_count == 0U) return;
        const float layer_gain =
            1.0F / std::sqrt(static_cast<float>(active_count));
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            const std::size_t sample_offset = frame * channels_;
            for (SavedLoopFileLayer& layer : *saved_loop_file_layers_) {
                if (!layer.loaded ||
                    layer.sample_rate_hz != quantizer_.sample_rate_hz()) {
                    continue;
                }
                const std::size_t layer_offset =
                    layer.playback_frame * channels_;
                for (std::size_t channel = 0U; channel < channels_; ++channel) {
                    const std::size_t index = sample_offset + channel;
                    const float input = std::isfinite(interleaved[index])
                                            ? interleaved[index]
                                            : 0.0F;
                    interleaved[index] = bounded_sample(
                        input + layer.samples[layer_offset + channel] * layer_gain);
                }
                if (++layer.playback_frame == layer.frames) {
                    layer.playback_frame = 0U;
                }
            }
        }
    }

    [[nodiscard]] static std::uint64_t saturating_add(
        std::uint64_t left, std::uint64_t right) noexcept {
        constexpr std::uint64_t maximum =
            std::numeric_limits<std::uint64_t>::max();
        return right > maximum - left ? maximum : left + right;
    }

    // Returns true when the request starts immediately; otherwise it queues a
    // start at the next project-selected grid boundary.
    [[nodiscard]] bool request_recording_at(
        std::uint64_t absolute_frame) noexcept {
        if (quantizer_.enabled()) {
            const std::uint64_t frames_until_boundary =
                quantizer_.frames_until_next_boundary(absolute_frame);
            if (frames_until_boundary > 0U) {
                pending_record_start_ = true;
                pending_record_start_frame_ = saturating_add(
                    absolute_frame, frames_until_boundary);
                return false;
            }
        }
        begin_replacement_recording();
        return true;
    }

    [[nodiscard]] bool apply_due_quantized_action(
        std::uint64_t absolute_frame) noexcept {
        if (pending_record_start_ &&
            absolute_frame >= pending_record_start_frame_) {
            pending_record_start_ = false;
            begin_replacement_recording();
            return true;
        }
        if (pending_record_stop_ &&
            absolute_frame >= pending_record_stop_frame_) {
            if (pending_record_stop_overdub_) {
                finish_recording_for_double_overdub();
            } else if (pending_record_stop_play_once_) {
                finish_recording_for_playback(true);
            } else {
                stop_immediately();
            }
            return true;
        }
        if (pending_speed_change_ &&
            absolute_frame >= pending_speed_change_frame_) {
            apply_pending_speed_change();
            return true;
        }
        return false;
    }

    void schedule_pending_speed_change() noexcept {
        const std::uint64_t frames_until_boundary =
            quantizer_.frames_until_next_bar_boundary(quantization_frame_);
        if (frames_until_boundary == 0U) {
            apply_pending_speed_change();
            return;
        }
        pending_speed_change_frame_ = saturating_add(
            quantization_frame_, frames_until_boundary);
        pending_speed_change_ = true;
    }

    void reschedule_pending_speed_change() noexcept {
        if (pending_speed_change_) schedule_pending_speed_change();
    }

    void apply_pending_speed_change() noexcept {
        if (!pending_speed_change_) return;
        playback_speed_ = pending_playback_speed_;
        pending_speed_change_ = false;
    }

    void stop_immediately() noexcept {
        apply_pending_speed_change();
        pending_record_start_ = false;
        pending_record_stop_ = false;
        pending_record_stop_play_once_ = false;
        pending_record_stop_overdub_ = false;
        if (first_pass_double_copy_pending_) {
            first_pass_double_copy_pending_ = false;
            double_pending_ = false;
            double_copy_original_frames_ = 0U;
            double_copy_source_samples_ = 0U;
            double_copy_cursor_samples_ = 0U;
        }
        stop_overdub_at_boundary_ = false;
        overdub_double_armed_ = false;
        overdub_extension_target_frames_ = 0U;
        state_ = LooperState::Stopped;
        saved_loop_files_playing_ = false;
        record_position_ = 0U;
        half_speed_record_phase_ = false;
        one_shot_ = false;
        short_cut_capture_frames_ = 0U;
        reset_cutoff_state();
    }

    void advance_pending_double_copy() noexcept {
        if (!double_pending_ || double_copy_source_samples_ == 0U) return;

        if (first_pass_double_copy_pending_) {
            const std::size_t remaining_samples =
                double_copy_source_samples_ - double_copy_cursor_samples_;
            const std::size_t budget = std::min(
                kFirstPassSnapshotSamplesPerProcess, remaining_samples);
            std::copy_n(active_buffer_ + double_copy_cursor_samples_, budget,
                        history_buffer_ + double_copy_cursor_samples_);
            double_copy_cursor_samples_ += budget;
            if (double_copy_cursor_samples_ != double_copy_source_samples_) {
                return;
            }

            history_frames_ = double_copy_original_frames_;
            history_is_shared_ = false;
            undo_available_ = true;
            redo_available_ = false;
            short_cut_history_edit_ = false;
            record_position_ = 0U;
            playback_position_ = 0.0;
            one_shot_ = false;
            stop_overdub_at_boundary_ = false;
            overdub_double_armed_ = false;
            overdub_extension_target_frames_ = 0U;
            first_pass_double_copy_pending_ = false;
            double_pending_ = false;
            double_copy_original_frames_ = 0U;
            double_copy_source_samples_ = 0U;
            double_copy_cursor_samples_ = 0U;
            reset_cutoff_state();
            state_ = LooperState::Overdubbing;
            return;
        }

        const std::size_t total_samples = double_copy_source_samples_ * 2U;
        if (state_ == LooperState::Stopped) {
            std::size_t budget = std::min(
                kFirstPassSnapshotSamplesPerProcess,
                total_samples - double_copy_cursor_samples_);
            const std::size_t split_start_sample =
                split_start_frame_ * channels_;
            const std::size_t split_end_frame = std::min(
                split_start_frame_ + split_replacement_frames_, loop_frames_);
            const std::size_t split_end_sample = split_end_frame * channels_;

            while (budget > 0U) {
                if (double_copy_cursor_samples_ < double_copy_source_samples_) {
                    const std::size_t source_offset =
                        double_copy_cursor_samples_;
                    const float* source = active_buffer_ + source_offset;
                    std::size_t count = std::min(
                        budget,
                        double_copy_source_samples_ - source_offset);
                    if (split_clip_ && source_offset < split_end_sample &&
                        source_offset >= split_start_sample) {
                        source = history_buffer_ + source_offset;
                        count = std::min(count,
                                         split_end_sample - source_offset);
                    } else if (split_clip_ &&
                               source_offset < split_start_sample) {
                        count = std::min(count,
                                         split_start_sample - source_offset);
                    }
                    std::copy_n(source, count,
                                history_buffer_ + double_copy_cursor_samples_);
                    double_copy_cursor_samples_ += count;
                    budget -= count;
                    if (double_copy_cursor_samples_ ==
                        double_copy_source_samples_) {
                        split_clip_ = false;
                        short_cut_history_edit_ = false;
                        split_start_frame_ = 0U;
                        split_replacement_frames_ = 0U;
                    }
                    continue;
                }

                const std::size_t source_offset =
                    double_copy_cursor_samples_ - double_copy_source_samples_;
                const std::size_t count = std::min(
                    budget, total_samples - double_copy_cursor_samples_);
                std::copy_n(history_buffer_ + source_offset, count,
                            history_buffer_ + double_copy_cursor_samples_);
                double_copy_cursor_samples_ += count;
                budget -= count;
            }

            if (double_copy_cursor_samples_ != total_samples) return;

            std::swap(active_buffer_, history_buffer_);
            history_frames_ = double_copy_original_frames_;
            history_is_shared_ = false;
            loop_frames_ = double_copy_original_frames_ * 2U;
            record_position_ = 0U;
            playback_position_ = 0.0;
            undo_available_ = true;
            redo_available_ = false;
            short_cut_history_edit_ = false;
            double_pending_ = false;
            double_copy_original_frames_ = 0U;
            double_copy_source_samples_ = 0U;
            double_copy_cursor_samples_ = 0U;
            return;
        }

        std::size_t budget = std::min(
            kDoubleCopySamplesPerProcess,
            total_samples - double_copy_cursor_samples_);
        while (budget > 0U) {
            const std::size_t source_offset =
                double_copy_cursor_samples_ % double_copy_source_samples_;
            const std::size_t count = std::min(
                budget, double_copy_source_samples_ - source_offset);
            std::copy_n(active_buffer_ + source_offset, count,
                        history_buffer_ + double_copy_cursor_samples_);
            double_copy_cursor_samples_ += count;
            budget -= count;
        }

        if (double_copy_cursor_samples_ != total_samples) return;

        std::swap(active_buffer_, history_buffer_);
        history_frames_ = double_copy_original_frames_;
        history_is_shared_ = false;
        loop_frames_ = double_copy_original_frames_ * 2U;
        record_position_ = 0U;
        undo_available_ = true;
        redo_available_ = false;
        short_cut_history_edit_ = false;
        double_pending_ = false;
        double_copy_original_frames_ = 0U;
        double_copy_source_samples_ = 0U;
        double_copy_cursor_samples_ = 0U;
    }

    [[nodiscard]] bool start_playback(bool one_shot) noexcept {
        if (double_pending_ || loop_frames_ == 0U ||
            state_ == LooperState::Recording ||
            state_ == LooperState::ShortCutRecording) return false;
        reset_cutoff_state();
        playback_position_ = reverse_
                                 ? static_cast<double>(loop_frames_ - 1U)
                                 : 0.0;
        one_shot_ = one_shot;
        stop_overdub_at_boundary_ = false;
        overdub_double_armed_ = false;
        overdub_extension_target_frames_ = 0U;
        state_ = LooperState::Playing;
        return true;
    }

    void finish_recording_for_playback(bool one_shot) noexcept {
        pending_record_stop_ = false;
        pending_record_stop_play_once_ = false;
        pending_record_stop_overdub_ = false;
        state_ = LooperState::Stopped;
        record_position_ = 0U;
        half_speed_record_phase_ = false;
        one_shot_ = false;
        if (loop_frames_ > 0U) (void)start_playback(one_shot);
    }

    void finish_recording_for_double_overdub() noexcept {
        pending_record_stop_ = false;
        pending_record_stop_play_once_ = false;
        pending_record_stop_overdub_ = false;
        state_ = LooperState::Stopped;
        record_position_ = 0U;
        half_speed_record_phase_ = false;
        one_shot_ = false;
        if (loop_frames_ == 0U) return;

        double_copy_original_frames_ = loop_frames_;
        double_copy_source_samples_ = loop_frames_ * channels_;
        double_copy_cursor_samples_ = 0U;
        first_pass_double_copy_pending_ = true;
        double_pending_ = true;
        undo_available_ = false;
        redo_available_ = false;
        short_cut_history_edit_ = false;
    }

    void finish_one_shot() noexcept {
        playback_position_ = 0.0;
        state_ = LooperState::Stopped;
        saved_loop_files_playing_ = false;
        one_shot_ = false;
    }

    // Processes a half-open frame range. The range is split at pending grid
    // events by process(), so this inner audio loop performs no event polling.
    [[nodiscard]] std::size_t process_audio_range(
        std::span<float> interleaved, std::size_t first_frame,
        std::size_t end_frame, std::uint64_t block_frame_start,
        bool quantization_enabled) noexcept {
        for (std::size_t frame = first_frame; frame < end_frame; ++frame) {
            const std::size_t sample_offset = frame * channels_;
            bool auto_record_crossing = false;
            if (auto_record_enabled_) {
                float input_peak = 0.0F;
                for (std::size_t channel = 0U; channel < channels_; ++channel) {
                    const float sample = interleaved[sample_offset + channel];
                    if (std::isfinite(sample)) {
                        input_peak = std::max(input_peak, std::abs(sample));
                    }
                }
                const bool above_threshold =
                    input_peak >= auto_record_threshold_amplitude_;
                auto_record_crossing = above_threshold &&
                                       !auto_record_above_threshold_;
                auto_record_above_threshold_ = above_threshold;
            }
            if (state_ == LooperState::Stopped) {
                if (double_pending_ || !auto_record_crossing ||
                    pending_record_start_) continue;
                if (quantization_enabled &&
                    !request_recording_at(saturating_add(
                        block_frame_start, static_cast<std::uint64_t>(frame)))) {
                    // The crossing frame is a dry pass-through while the
                    // quantized start waits for its selected grid boundary.
                    return frame + 1U;
                }
                if (!quantization_enabled) begin_replacement_recording();
            }
            if (state_ == LooperState::Recording) {
                if (loop_frames_ >= kMaximumFrames) {
                    if (pending_record_stop_overdub_) {
                        finish_recording_for_double_overdub();
                    } else {
                        finish_recording_for_playback(
                            pending_record_stop_play_once_);
                        render_playback_frame(interleaved, sample_offset);
                    }
                    continue;
                }
                // The XR1 Looper guide says Half Time records and plays back
                // at half speed but does not describe its resampling. This
                // project interpretation captures every other input frame;
                // playback already advances by half a frame per output frame.
                if (playback_speed_ == LooperSpeed::Half) {
                    if (half_speed_record_phase_) {
                        half_speed_record_phase_ = false;
                        continue;
                    }
                    half_speed_record_phase_ = true;
                } else {
                    half_speed_record_phase_ = false;
                }
                const std::size_t destination = loop_frames_ * channels_;
                for (std::size_t channel = 0U; channel < channels_; ++channel) {
                    active_buffer_[destination + channel] = bounded_sample(
                        interleaved[sample_offset + channel]);
                }
                ++loop_frames_;
                if (loop_frames_ == kMaximumFrames) {
                    if (pending_record_stop_overdub_) {
                        finish_recording_for_double_overdub();
                    } else {
                        finish_recording_for_playback(
                            pending_record_stop_play_once_);
                    }
                }
                continue;
            }

            if (state_ == LooperState::ShortCutRecording) {
                const std::size_t available =
                    kMaximumFrames - short_cut_start_frame_;
                if (short_cut_capture_frames_ >= available) {
                    (void)finish_short_cut_recording();
                    continue;
                }
                const std::size_t destination =
                    (short_cut_start_frame_ + short_cut_capture_frames_) * channels_;
                for (std::size_t channel = 0U; channel < channels_; ++channel) {
                    history_buffer_[destination + channel] =
                        bounded_sample(interleaved[sample_offset + channel]);
                }
                ++short_cut_capture_frames_;
                if (short_cut_capture_frames_ == available) {
                    (void)finish_short_cut_recording();
                }
                continue;
            }

            if (state_ == LooperState::Overdubbing) {
                const std::size_t destination = record_position_ * channels_;
                const bool repeated_base = overdub_double_armed_ &&
                    history_frames_ > 0U && record_position_ >= history_frames_;
                const std::size_t repeated_base_frame = repeated_base
                    ? record_position_ % history_frames_
                    : 0U;
                for (std::size_t channel = 0U; channel < channels_; ++channel) {
                    const std::size_t index = sample_offset + channel;
                    const float input = bounded_sample(interleaved[index]);
                    const float old_loop = repeated_base
                        ? history_buffer_[repeated_base_frame * channels_ + channel]
                        : active_buffer_[destination + channel];
                    active_buffer_[destination + channel] = bounded_sample(
                        old_loop * earlier_layer_gain_ +
                        input * overdub_level_);
                    interleaved[index] = input +
                        filter_loop_return(old_loop, channel) * playback_gain_;
                }
                ++record_position_;
                const std::size_t overdub_boundary =
                    overdub_extension_target_frames_ > loop_frames_
                        ? overdub_extension_target_frames_
                        : loop_frames_;
                if (record_position_ == overdub_boundary) {
                    if (overdub_extension_target_frames_ > loop_frames_) {
                        loop_frames_ = overdub_extension_target_frames_;
                        overdub_extension_target_frames_ = 0U;
                    }
                    if (stop_overdub_at_boundary_) {
                        stop_overdub_at_boundary_ = false;
                        overdub_double_armed_ = false;
                        state_ = LooperState::Stopped;
                    } else if (overdub_double_armed_) {
                        if (loop_frames_ >= kMaximumFrames) {
                            overdub_double_armed_ = false;
                            state_ = LooperState::Stopped;
                        } else {
                            overdub_extension_target_frames_ =
                                loop_frames_ <= kMaximumFrames / 2U
                                    ? loop_frames_ * 2U
                                : kMaximumFrames;
                        }
                    } else {
                        record_position_ = 0U;
                    }
                }
                continue;
            }

            render_playback_frame(interleaved, sample_offset);
        }
        return end_frame;
    }
    [[nodiscard]] static std::uint16_t validate_channels(
        std::uint16_t channels) {
        if (channels < kMinimumChannels || channels > kMaximumChannels) {
            throw std::invalid_argument("Looper supports mono or stereo only");
        }
        return channels;
    }

    [[nodiscard]] static float bounded_sample(float sample) noexcept {
        if (!std::isfinite(sample)) return 0.0F;
        return std::clamp(sample, -kSafetyCeiling, kSafetyCeiling);
    }

    [[nodiscard]] float bounded_cutoff(float frequency_hz) const noexcept {
        if (!std::isfinite(frequency_hz) || frequency_hz <= 0.0F) return 0.0F;
        return std::min(frequency_hz, maximum_cutoff_hz());
    }

    void update_cutoff_coefficients() noexcept {
        const float sample_rate =
            static_cast<float>(quantizer_.sample_rate_hz());
        if (low_cut_hz_ > 0.0F) {
            const float ratio = 6.2831853071795864769F * low_cut_hz_ /
                               sample_rate;
            high_pass_coefficient_ = 1.0F / (1.0F + ratio);
        } else {
            high_pass_coefficient_ = 1.0F;
        }
        if (high_cut_hz_ > 0.0F) {
            const float ratio = 6.2831853071795864769F * high_cut_hz_ /
                               sample_rate;
            low_pass_coefficient_ = 1.0F - std::exp(-ratio);
        } else {
            low_pass_coefficient_ = 1.0F;
        }
    }

    void reset_cutoff_state() noexcept {
        high_pass_previous_input_.fill(0.0F);
        high_pass_previous_output_.fill(0.0F);
        low_pass_output_.fill(0.0F);
    }

    [[nodiscard]] float filter_loop_return(float sample,
                                           std::size_t channel) noexcept {
        if (low_cut_hz_ > 0.0F) {
            const float output = high_pass_coefficient_ *
                (high_pass_previous_output_[channel] + sample -
                 high_pass_previous_input_[channel]);
            high_pass_previous_input_[channel] = sample;
            high_pass_previous_output_[channel] = output;
            sample = output;
        }
        if (high_cut_hz_ > 0.0F) {
            low_pass_output_[channel] += low_pass_coefficient_ *
                (sample - low_pass_output_[channel]);
            sample = low_pass_output_[channel];
        }
        return sample;
    }

    void snapshot_for_edit() noexcept {
        materialize_split_clip();
        const std::size_t samples = loop_frames_ * channels_;
        std::copy_n(active_buffer_, samples, history_buffer_);
        history_frames_ = loop_frames_;
        history_is_shared_ = false;
        undo_available_ = true;
        redo_available_ = false;
        short_cut_history_edit_ = false;
    }

    void begin_replacement_recording() noexcept {
        materialize_split_clip();
        pending_record_start_ = false;
        pending_record_stop_ = false;
        pending_record_stop_play_once_ = false;
        pending_record_stop_overdub_ = false;
        stop_overdub_at_boundary_ = false;
        overdub_double_armed_ = false;
        overdub_extension_target_frames_ = 0U;
        std::swap(active_buffer_, history_buffer_);
        history_frames_ = loop_frames_;
        history_is_shared_ = false;
        undo_available_ = true;
        redo_available_ = false;
        short_cut_history_edit_ = false;
        loop_frames_ = 0U;
        record_position_ = 0U;
        playback_position_ = 0.0;
        half_speed_record_phase_ = false;
        reverse_ = false;
        one_shot_ = false;
        state_ = LooperState::Recording;
    }

    [[nodiscard]] bool finish_short_cut_recording() noexcept {
        if (state_ != LooperState::ShortCutRecording) return false;
        if (short_cut_capture_frames_ == 0U) {
            state_ = LooperState::Playing;
            playback_position_ = short_cut_resume_position_;
            return true;
        }

        history_frames_ = short_cut_previous_frames_;
        history_is_shared_ = false;
        split_start_frame_ = short_cut_start_frame_;
        split_replacement_frames_ = short_cut_capture_frames_;
        short_cut_new_frames_ = short_cut_start_frame_ +
                                short_cut_capture_frames_;
        loop_frames_ = short_cut_new_frames_;
        split_clip_ = true;
        short_cut_history_edit_ = true;
        undo_available_ = true;
        redo_available_ = false;
        record_position_ = 0U;
        playback_position_ = 0.0;
        one_shot_ = false;
        state_ = LooperState::Stopped;
        short_cut_capture_frames_ = 0U;
        return true;
    }

    void materialize_split_clip() noexcept {
        if (!split_clip_) return;
        const std::size_t end_frame = std::min(
            split_start_frame_ + split_replacement_frames_, loop_frames_);
        for (std::size_t frame = split_start_frame_; frame < end_frame; ++frame) {
            const std::size_t offset = frame * channels_;
            std::copy_n(history_buffer_ + offset, channels_, active_buffer_ + offset);
        }
        split_clip_ = false;
        short_cut_history_edit_ = false;
        split_start_frame_ = 0U;
        split_replacement_frames_ = 0U;
    }

    void swap_current_and_history() noexcept {
        if (!history_is_shared_) {
            std::swap(active_buffer_, history_buffer_);
        }
        std::swap(loop_frames_, history_frames_);
    }

    [[nodiscard]] float loop_sample(std::size_t frame,
                                    std::size_t channel) const noexcept {
        const std::size_t next = frame + 1U == loop_frames_ ? 0U : frame + 1U;
        const double fraction = playback_position_ -
                                static_cast<double>(frame);
        const float first = loop_source_sample(frame, channel);
        const float second = loop_source_sample(next, channel);
        return static_cast<float>(static_cast<double>(first) * (1.0 - fraction) +
                                  static_cast<double>(second) * fraction);
    }

    [[nodiscard]] float loop_source_sample(std::size_t frame,
                                           std::size_t channel) const noexcept {
        const std::size_t index = frame * channels_ + channel;
        if (split_clip_ && frame >= split_start_frame_ &&
            frame < split_start_frame_ + split_replacement_frames_) {
            return history_buffer_[index];
        }
        return active_buffer_[index];
    }

    void render_playback_frame(std::span<float> interleaved,
                               std::size_t sample_offset) noexcept {
        if (loop_frames_ == 0U) {
            state_ = LooperState::Stopped;
            one_shot_ = false;
            return;
        }
        const std::size_t frame = static_cast<std::size_t>(playback_position_);
        for (std::size_t channel = 0U; channel < channels_; ++channel) {
            const std::size_t index = sample_offset + channel;
            const float input = std::isfinite(interleaved[index])
                                    ? interleaved[index]
                                    : 0.0F;
            interleaved[index] = input +
                filter_loop_return(loop_sample(frame, channel), channel) *
                    playback_gain_;
        }

        const double step = playback_speed_ == LooperSpeed::Half
                                ? 0.5
                                : playback_speed_ == LooperSpeed::Double
                                      ? 2.0
                                      : 1.0;
        if (reverse_) {
            playback_position_ -= step;
            if (playback_position_ < 0.0) {
                if (one_shot_) {
                    finish_one_shot();
                    return;
                }
                playback_position_ += static_cast<double>(loop_frames_);
            }
        } else {
            playback_position_ += step;
            if (playback_position_ >= static_cast<double>(loop_frames_)) {
                if (one_shot_) {
                    finish_one_shot();
                    return;
                }
                playback_position_ -= static_cast<double>(loop_frames_);
            }
        }
    }

    const std::uint16_t channels_;
    std::unique_ptr<float[]> first_buffer_;
    std::unique_ptr<float[]> second_buffer_;
    std::unique_ptr<SavedLoopFileLayerArray> saved_loop_file_layers_;
    float* active_buffer_;
    float* history_buffer_;
    std::size_t loop_frames_ = 0U;
    std::size_t history_frames_ = 0U;
    std::size_t double_copy_original_frames_ = 0U;
    std::size_t double_copy_source_samples_ = 0U;
    std::size_t double_copy_cursor_samples_ = 0U;
    bool history_is_shared_ = false;
    std::size_t record_position_ = 0U;
    bool half_speed_record_phase_ = false;
    double playback_position_ = 0.0;
    float overdub_level_ = 1.0F;
    float earlier_layer_gain_ = 1.0F;
    float playback_level_db_ = kDefaultPlaybackLevelDb;
    float playback_gain_ = 1.0F;
    float low_cut_hz_ = 0.0F;
    float high_cut_hz_ = 0.0F;
    float high_pass_coefficient_ = 1.0F;
    float low_pass_coefficient_ = 1.0F;
    std::array<float, kMaximumChannels> high_pass_previous_input_{};
    std::array<float, kMaximumChannels> high_pass_previous_output_{};
    std::array<float, kMaximumChannels> low_pass_output_{};
    float auto_record_threshold_db_ = kDefaultAutoRecordThresholdDb;
    float auto_record_threshold_amplitude_ =
        std::pow(10.0F, kDefaultAutoRecordThresholdDb / 20.0F);
    effects::LoopQuantizer quantizer_{};
    std::uint64_t quantization_frame_ = 0U;
    std::uint64_t pending_record_start_frame_ = 0U;
    std::uint64_t pending_record_stop_frame_ = 0U;
    std::uint64_t pending_speed_change_frame_ = 0U;
    LooperState state_ = LooperState::Stopped;
    bool pending_record_start_ = false;
    bool pending_record_stop_ = false;
    bool pending_record_stop_play_once_ = false;
    bool pending_record_stop_overdub_ = false;
    bool pending_speed_change_ = false;
    LooperSpeed pending_playback_speed_ = LooperSpeed::Normal;
    bool double_pending_ = false;
    bool first_pass_double_copy_pending_ = false;
    std::size_t overdub_extension_target_frames_ = 0U;
    bool speed_change_tempo_sync_enabled_ = false;
    bool speed_change_quantization_enabled_ = false;
    bool stop_overdub_at_boundary_ = false;
    bool overdub_double_armed_ = false;
    bool auto_record_enabled_ = false;
    bool auto_record_above_threshold_ = false;
    bool reverse_ = false;
    LooperSpeed playback_speed_ = LooperSpeed::Normal;
    bool one_shot_ = false;
    bool saved_loop_files_playing_ = false;
    bool undo_available_ = false;
    bool redo_available_ = false;
    bool split_clip_ = false;
    bool short_cut_history_edit_ = false;
    std::size_t split_start_frame_ = 0U;
    std::size_t split_replacement_frames_ = 0U;
    std::size_t short_cut_previous_frames_ = 0U;
    std::size_t short_cut_new_frames_ = 0U;
    std::size_t short_cut_start_frame_ = 0U;
    std::size_t short_cut_capture_frames_ = 0U;
    double short_cut_resume_position_ = 0.0;
};

}  // namespace tabletfx
