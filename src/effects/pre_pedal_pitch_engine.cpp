#include "tabletfx/effects/pre_pedal_pitch_engine.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace tabletfx {
namespace {

constexpr std::uint32_t kWarmupPaddingSamples = 128U;
constexpr float kTransitionMilliseconds = 10.0F;
constexpr float kLevelRampMilliseconds = 25.0F;
static_assert(std::atomic<std::uint32_t>::is_always_lock_free,
              "pre-pedal parameter snapshots must stay lock-free");

std::uint32_t bounded_block_size(std::uint32_t value) noexcept {
    return std::clamp(value, 1U, 65536U);
}

std::uint32_t frames_for_ms(float sample_rate, float milliseconds) noexcept {
    return std::max(1U, static_cast<std::uint32_t>(std::lround(
        static_cast<double>(sample_rate) * milliseconds / 1000.0)));
}

std::uint32_t pack_parameters(
    const PrePedalPitchParameters& parameters) noexcept {
    const auto quantize_percent = [](float value) noexcept {
        return static_cast<std::uint32_t>(std::clamp(
            std::lround(static_cast<double>(value) * 2.0), 0L, 200L));
    };
    const std::uint32_t mode = static_cast<std::uint32_t>(parameters.mode);
    const std::uint32_t semitones = static_cast<std::uint32_t>(
        parameters.semitones + 24);
    return mode | (semitones << 2U) |
           (quantize_percent(parameters.dry_percent) << 8U) |
           (quantize_percent(parameters.down_percent) << 16U) |
           (quantize_percent(parameters.up_percent) << 24U);
}

PrePedalPitchParameters unpack_parameters(std::uint32_t packed) noexcept {
    PrePedalPitchParameters result;
    result.mode = static_cast<PrePedalPitchMode>(packed & 0x3U);
    result.semitones = static_cast<std::int32_t>((packed >> 2U) & 0x3fU) - 24;
    result.dry_percent = static_cast<float>((packed >> 8U) & 0xffU) * 0.5F;
    result.down_percent = static_cast<float>((packed >> 16U) & 0xffU) * 0.5F;
    result.up_percent = static_cast<float>((packed >> 24U) & 0xffU) * 0.5F;
    return result;
}

} // namespace

bool valid_pre_pedal_pitch_parameters(
    const PrePedalPitchParameters& parameters) noexcept {
    const auto mode = static_cast<std::uint8_t>(parameters.mode);
    return mode <= static_cast<std::uint8_t>(PrePedalPitchMode::Octaver) &&
           parameters.semitones >= -24 && parameters.semitones <= 24 &&
           std::isfinite(parameters.dry_percent) &&
           parameters.dry_percent >= 0.0F && parameters.dry_percent <= 100.0F &&
           std::isfinite(parameters.down_percent) &&
           parameters.down_percent >= 0.0F && parameters.down_percent <= 100.0F &&
           std::isfinite(parameters.up_percent) &&
           parameters.up_percent >= 0.0F && parameters.up_percent <= 100.0F;
}

PrePedalPitchEngine::PrePedalPitchEngine(float sample_rate,
                                         std::uint32_t maximum_block_frames)
    : sample_rate_(std::isfinite(sample_rate) && sample_rate >= 8000.0F &&
                           sample_rate <= 384000.0F
                       ? sample_rate
                       : 48000.0F),
      maximum_block_frames_(bounded_block_size(maximum_block_frames)),
      transition_frames_(frames_for_ms(sample_rate_, kTransitionMilliseconds)),
      voice_a_(std::make_unique<PolyPitchShifter>(
          sample_rate_, 1U, 24.0F, PolyPitchShifterProfile::EcoV1)),
      voice_b_(std::make_unique<PolyPitchShifter>(
          sample_rate_, 1U, 24.0F, PolyPitchShifterProfile::EcoV1)),
      raw_scratch_(maximum_block_frames_),
      voice_a_scratch_(maximum_block_frames_),
      voice_b_scratch_(maximum_block_frames_),
      delayed_dry_scratch_(maximum_block_frames_),
      wet_candidate_scratch_(maximum_block_frames_),
      wet_mix_scratch_(maximum_block_frames_),
      dry_delay_left_(PolyPitchShifter::profile_info(
                          PolyPitchShifterProfile::EcoV1)
                          .algorithmic_latency_samples,
                      0.0F),
      dry_delay_right_(dry_delay_left_.size(), 0.0F) {}

PrePedalPitchEngine::~PrePedalPitchEngine() = default;

bool PrePedalPitchEngine::set_parameters(
    const PrePedalPitchParameters& parameters) noexcept {
    if (!valid_pre_pedal_pitch_parameters(parameters)) return false;
    requested_parameters_.store(pack_parameters(parameters),
                                std::memory_order_release);
    return true;
}

PrePedalPitchParameters PrePedalPitchEngine::parameters() const noexcept {
    return unpack_parameters(
        requested_parameters_.load(std::memory_order_acquire));
}

void PrePedalPitchEngine::start_warmup(PrePedalPitchMode mode,
                                      std::int32_t semitones) noexcept {
    active_mode_ = mode;
    active_semitones_ = semitones;
    pending_mode_ = PrePedalPitchMode::Off;
    pending_semitones_ = 0;
    wet_mix_ = 0.0F;
    wet_mix_step_ = 0.0F;
    wet_mix_remaining_ = 0U;
    if (mode == PrePedalPitchMode::Transpose) {
        voice_a_->set_pitch_semitones(static_cast<float>(semitones));
    } else if (mode == PrePedalPitchMode::Octaver) {
        voice_a_->set_pitch_semitones(-12.0F);
        voice_b_->set_pitch_semitones(12.0F);
    }
    warmup_frames_ = PolyPitchShifter::profile_info(
                         PolyPitchShifterProfile::EcoV1)
                         .analysis_window_samples +
                     kWarmupPaddingSamples;
    phase_ = Phase::Warmup;
}

void PrePedalPitchEngine::start_fade_in() noexcept {
    phase_ = Phase::FadeIn;
    wet_mix_remaining_ = transition_frames_;
    wet_mix_step_ = (1.0F - wet_mix_) /
                    static_cast<float>(wet_mix_remaining_);
}

void PrePedalPitchEngine::start_fade_out(
    PrePedalPitchMode next_mode, std::int32_t next_semitones) noexcept {
    pending_mode_ = next_mode;
    pending_semitones_ = next_semitones;
    phase_ = Phase::FadeOut;
    wet_mix_remaining_ = transition_frames_;
    wet_mix_step_ = wet_mix_remaining_ == 0U
        ? 0.0F
        : -wet_mix_ / static_cast<float>(wet_mix_remaining_);
}

void PrePedalPitchEngine::apply_requested_mode(
    const PrePedalPitchParameters& parameters) noexcept {
    const bool mode_changed = parameters.mode != last_requested_mode_;
    const bool transpose_changed = parameters.semitones != last_requested_semitones_;
    if (!mode_changed && !transpose_changed) return;

    last_requested_mode_ = parameters.mode;
    last_requested_semitones_ = parameters.semitones;

    if (phase_ == Phase::Warmup || phase_ == Phase::PendingWarmup) {
        if (parameters.mode == PrePedalPitchMode::Off) {
            active_mode_ = PrePedalPitchMode::Off;
            pending_mode_ = PrePedalPitchMode::Off;
            phase_ = Phase::Idle;
            warmup_frames_ = 0U;
            wet_mix_ = 0.0F;
        } else {
            start_warmup(parameters.mode, parameters.semitones);
        }
        return;
    }

    if (phase_ == Phase::Idle) {
        if (parameters.mode != PrePedalPitchMode::Off) {
            start_warmup(parameters.mode, parameters.semitones);
        }
        return;
    }

    if (phase_ == Phase::FadeOut) {
        const bool pitch_retarget =
            active_mode_ == PrePedalPitchMode::Transpose &&
            parameters.mode == PrePedalPitchMode::Transpose &&
            transpose_changed;
        if (parameters.mode == active_mode_ && !pitch_retarget) {
            pending_mode_ = PrePedalPitchMode::Off;
            start_fade_in();
        } else {
            pending_mode_ = parameters.mode;
            pending_semitones_ = parameters.semitones;
        }
        return;
    }

    if (phase_ == Phase::FadeIn || phase_ == Phase::Active) {
        if (parameters.mode != active_mode_ ||
            (active_mode_ == PrePedalPitchMode::Transpose &&
             transpose_changed)) {
            start_fade_out(parameters.mode, parameters.semitones);
        }
    }
}

float PrePedalPitchEngine::process_dry_delay(float input) noexcept {
    if (dry_delay_left_.empty()) return input;
    const float delayed = dry_delay_left_[dry_delay_position_];
    dry_delay_left_[dry_delay_position_] = input;
    dry_delay_right_[dry_delay_position_] = input;
    dry_delay_position_ = static_cast<std::uint32_t>(
        (dry_delay_position_ + 1U) % dry_delay_left_.size());
    return delayed;
}

float PrePedalPitchEngine::next_smoothed(float& current, float target,
                                         float& step,
                                         std::uint32_t& remaining) noexcept {
    if (remaining != 0U) {
        current += step;
        --remaining;
        if (remaining == 0U) current = target;
    }
    return current;
}

void PrePedalPitchEngine::process_chunk(
    std::span<float> mono,
    std::span<const float> delayed_dry,
    const PrePedalPitchParameters& parameters) noexcept {
    if (mono.data() != raw_scratch_.data()) {
        std::copy(mono.begin(), mono.end(), raw_scratch_.begin());
    }
    const bool process_voice_a =
        active_mode_ == PrePedalPitchMode::Transpose ||
        (active_mode_ == PrePedalPitchMode::Octaver &&
         (down_gain_ > 0.0F || parameters.down_percent > 0.0F));
    const bool process_voice_b =
        active_mode_ == PrePedalPitchMode::Octaver &&
        (up_gain_ > 0.0F || parameters.up_percent > 0.0F);
    if (process_voice_a) {
        std::copy_n(raw_scratch_.begin(), mono.size(), voice_a_scratch_.begin());
        auto voice_a = std::span<float>(voice_a_scratch_.data(), mono.size());
        voice_a_->process(voice_a, 1U);
    }
    if (process_voice_b) {
        std::copy_n(raw_scratch_.begin(), mono.size(), voice_b_scratch_.begin());
        auto voice_b = std::span<float>(voice_b_scratch_.data(), mono.size());
        voice_b_->process(voice_b, 1U);
    }

    const std::uint32_t level_ramp = frames_for_ms(
        sample_rate_, kLevelRampMilliseconds);
    const float dry_target = parameters.dry_percent * 0.01F;
    const float down_target = parameters.down_percent * 0.01F;
    const float up_target = parameters.up_percent * 0.01F;
    if (dry_target != dry_target_) {
        dry_target_ = dry_target;
        dry_gain_remaining_ = level_ramp;
        dry_gain_step_ = (dry_target - dry_gain_) /
                         static_cast<float>(dry_gain_remaining_);
    }
    if (down_target != down_target_) {
        down_target_ = down_target;
        down_gain_remaining_ = level_ramp;
        down_gain_step_ = (down_target - down_gain_) /
                          static_cast<float>(down_gain_remaining_);
    }
    if (up_target != up_target_) {
        up_target_ = up_target;
        up_gain_remaining_ = level_ramp;
        up_gain_step_ = (up_target - up_gain_) /
                        static_cast<float>(up_gain_remaining_);
    }

    for (std::size_t frame = 0U; frame < mono.size(); ++frame) {
        if (phase_ == Phase::PendingWarmup) {
            start_warmup(pending_mode_, pending_semitones_);
        }
        const float delayed = delayed_dry[frame];
        const float dry_gain = next_smoothed(
            dry_gain_, dry_target, dry_gain_step_, dry_gain_remaining_);
        const float down_gain = next_smoothed(
            down_gain_, down_target, down_gain_step_, down_gain_remaining_);
        const float up_gain = next_smoothed(
            up_gain_, up_target, up_gain_step_, up_gain_remaining_);
        float processed = voice_a_scratch_[frame];
        if (active_mode_ == PrePedalPitchMode::Octaver) {
            processed = delayed * dry_gain;
            if (down_gain > 0.0F) {
                processed += voice_a_scratch_[frame] * down_gain;
            }
            if (up_gain > 0.0F) {
                processed += voice_b_scratch_[frame] * up_gain;
            }
        }

        if (phase_ == Phase::Warmup) {
            mono[frame] = raw_scratch_[frame];
            wet_candidate_scratch_[frame] = raw_scratch_[frame];
            wet_mix_scratch_[frame] = 0.0F;
            if (warmup_frames_ != 0U) --warmup_frames_;
            if (warmup_frames_ == 0U) start_fade_in();
            continue;
        }
        if (phase_ == Phase::Idle || phase_ == Phase::PendingWarmup) {
            mono[frame] = raw_scratch_[frame];
            wet_candidate_scratch_[frame] = raw_scratch_[frame];
            wet_mix_scratch_[frame] = 0.0F;
            continue;
        }
        const float wet_mix = phase_ == Phase::Active ? 1.0F : wet_mix_;
        wet_candidate_scratch_[frame] = processed;
        wet_mix_scratch_[frame] = wet_mix;
        mono[frame] = raw_scratch_[frame] * (1.0F - wet_mix) +
                      processed * wet_mix;
        if (phase_ == Phase::FadeOut || phase_ == Phase::FadeIn) {
            if (wet_mix_remaining_ != 0U) {
                wet_mix_ += wet_mix_step_;
                --wet_mix_remaining_;
                if (wet_mix_remaining_ == 0U) {
                    if (phase_ == Phase::FadeIn) {
                        wet_mix_ = 1.0F;
                        phase_ = Phase::Active;
                    } else {
                        wet_mix_ = 0.0F;
                        active_mode_ = PrePedalPitchMode::Off;
                        phase_ = pending_mode_ == PrePedalPitchMode::Off
                            ? Phase::Idle
                            : Phase::PendingWarmup;
                    }
                }
            }
        }
    }
}

void PrePedalPitchEngine::process(std::span<float> mono) noexcept {
    if (mono.empty()) return;
    const PrePedalPitchParameters requested = parameters();
    apply_requested_mode(requested);

    std::size_t offset = 0U;
    while (offset < mono.size()) {
        if (phase_ == Phase::PendingWarmup) {
            start_warmup(pending_mode_, pending_semitones_);
        }
        const std::size_t count = std::min<std::size_t>(
            maximum_block_frames_, mono.size() - offset);
        const auto chunk = mono.subspan(offset, count);
        auto delayed = std::span<float>(delayed_dry_scratch_.data(), count);
        for (std::size_t frame = 0U; frame < count; ++frame) {
            delayed[frame] = process_dry_delay(chunk[frame]);
        }
        if (phase_ != Phase::Idle) {
            process_chunk(chunk, delayed, requested);
        }
        offset += count;
    }
}

void PrePedalPitchEngine::process_interleaved(
    std::span<float> interleaved, std::uint16_t channels) noexcept {
    if (channels == 1U) {
        process(interleaved);
        return;
    }
    if (channels != 2U || interleaved.size() % 2U != 0U ||
        interleaved.empty()) {
        return;
    }
    const PrePedalPitchParameters requested = parameters();
    apply_requested_mode(requested);

    const std::size_t total_frames = interleaved.size() / 2U;
    std::size_t offset = 0U;
    while (offset < total_frames) {
        if (phase_ == Phase::PendingWarmup) {
            start_warmup(pending_mode_, pending_semitones_);
        }
        const std::size_t count = std::min<std::size_t>(
            maximum_block_frames_, total_frames - offset);
        for (std::size_t frame = 0U; frame < count; ++frame) {
            const std::size_t sample_index = (offset + frame) * 2U;
            const float input_left = interleaved[sample_index];
            const float input_right = interleaved[sample_index + 1U];
            const float delayed_left = dry_delay_left_[dry_delay_position_];
            const float delayed_right = dry_delay_right_[dry_delay_position_];
            raw_scratch_[frame] = 0.5F * (input_left + input_right);
            delayed_dry_scratch_[frame] =
                0.5F * (delayed_left + delayed_right);
            dry_delay_left_[dry_delay_position_] = input_left;
            dry_delay_right_[dry_delay_position_] = input_right;
            dry_delay_position_ = static_cast<std::uint32_t>(
                (dry_delay_position_ + 1U) % dry_delay_left_.size());
        }
        if (phase_ != Phase::Idle) {
            auto mono = std::span<float>(raw_scratch_.data(), count);
            process_chunk(mono,
                          std::span<const float>(delayed_dry_scratch_.data(), count),
                          requested);
            for (std::size_t frame = 0U; frame < count; ++frame) {
                const float mix = wet_mix_scratch_[frame];
                const float wet = wet_candidate_scratch_[frame];
                const float dry_mix = 1.0F - mix;
                const std::size_t sample_index = (offset + frame) * 2U;
                interleaved[sample_index] =
                    interleaved[sample_index] * dry_mix + wet * mix;
                interleaved[sample_index + 1U] =
                    interleaved[sample_index + 1U] * dry_mix + wet * mix;
            }
        }
        offset += count;
    }
}

void PrePedalPitchEngine::reset() noexcept {
    voice_a_->reset();
    voice_b_->reset();
    std::fill(dry_delay_left_.begin(), dry_delay_left_.end(), 0.0F);
    std::fill(dry_delay_right_.begin(), dry_delay_right_.end(), 0.0F);
    dry_delay_position_ = 0U;
    warmup_frames_ = 0U;
    active_mode_ = PrePedalPitchMode::Off;
    pending_mode_ = PrePedalPitchMode::Off;
    active_semitones_ = 0;
    pending_semitones_ = 0;
    last_requested_mode_ = static_cast<PrePedalPitchMode>(255U);
    last_requested_semitones_ = std::numeric_limits<std::int32_t>::min();
    phase_ = Phase::Idle;
    wet_mix_ = 0.0F;
    wet_mix_step_ = 0.0F;
    wet_mix_remaining_ = 0U;
    dry_gain_ = 1.0F;
    dry_target_ = 1.0F;
    down_gain_ = 0.5F;
    down_target_ = 0.5F;
    up_gain_ = 0.0F;
    up_target_ = 0.0F;
    dry_gain_remaining_ = down_gain_remaining_ = up_gain_remaining_ = 0U;
    dry_gain_step_ = down_gain_step_ = up_gain_step_ = 0.0F;
}

std::uint32_t PrePedalPitchEngine::latency_samples() const noexcept {
    return PolyPitchShifter::profile_info(PolyPitchShifterProfile::EcoV1)
        .algorithmic_latency_samples;
}

std::size_t PrePedalPitchEngine::memory_bytes() const noexcept {
    return sizeof(*this) + voice_a_->memory_bytes() + voice_b_->memory_bytes() +
           raw_scratch_.capacity() * sizeof(float) +
           voice_a_scratch_.capacity() * sizeof(float) +
           voice_b_scratch_.capacity() * sizeof(float) +
           delayed_dry_scratch_.capacity() * sizeof(float) +
           wet_candidate_scratch_.capacity() * sizeof(float) +
           wet_mix_scratch_.capacity() * sizeof(float) +
           dry_delay_left_.capacity() * sizeof(float) +
           dry_delay_right_.capacity() * sizeof(float);
}

} // namespace tabletfx
