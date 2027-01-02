#include "tabletfx/audio/preset_graph_runtime.hpp"

#include "tabletfx/audio/input_calibration_profile.hpp"
#include "tabletfx/effects.hpp"
#include "tabletfx/effects/poly_pitch_shifter.hpp"
#include "tabletfx/effects/shuffling_looper.hpp"
#include "tabletfx/effects/ten_tap_delay.hpp"
#include "tabletfx/effects/plex_delay.hpp"
#include "tabletfx/effects/multi_delay.hpp"
#include "tabletfx/effects/pitch_sequence.hpp"
#include "tabletfx/effects/porta_preamp.hpp"
#include "tabletfx/effects/vibe.hpp"
#include "tabletfx/effects/pugilist.hpp"
#include "tabletfx/effects/de_esser.hpp"
#include "tabletfx/effects/megatap_delay.hpp"
#include "tabletfx/effects/auto_pan.hpp"
#include "tabletfx/effects/auto_swell_delay.hpp"
#include "tabletfx/effects/harmonic_tremolo.hpp"
#include "tabletfx/effects/resonant_delay.hpp"
#include "tabletfx/effects/enhancer.hpp"
#include "tabletfx/effects/looper.hpp"
#include "tabletfx/effects/convolution_reverb.hpp"
#include "tabletfx/effects/shimmer_reverb.hpp"
#include "tabletfx/effects/feedback_generator.hpp"
#include "tabletfx/effects/pitch_feedback_delay.hpp"
#include "tabletfx/effects/grain_delay.hpp"
#include "tabletfx/effects/note_generator.hpp"
#include "tabletfx/effects/pitch_arpeggiator.hpp"
#include "tabletfx/effects/diatonic_harmonizer.hpp"
#include "tabletfx/effects/four_band_resonator.hpp"
#include "tabletfx/effects/triple_double_chorus.hpp"
#include "tabletfx/effects/dimension_chorus.hpp"
#include "tabletfx/effects/formant_filter.hpp"
#include "tabletfx/effects/filters.hpp"
#include "tabletfx/effects/octave_fuzz.hpp"
#include "tabletfx/effects/five_band_eq.hpp"
#include "tabletfx/effects/auto_swell.hpp"
#include "tabletfx/effects/bit_crusher.hpp"
#include "tabletfx/effects/modulated_delay.hpp"
#include "tabletfx/effects/ducking_delay.hpp"
#include "tabletfx/effects/reverse_delay.hpp"
#include "tabletfx/effects/step_filter.hpp"
#include "tabletfx/effects/rhythmic_slicer.hpp"
#include "tabletfx/effects/ring_modulator.hpp"
#include "tabletfx/effects/rotary_speaker.hpp"
#include "tabletfx/effects/harmonic_resonator.hpp"
#include "tabletfx/effects/notch_filter.hpp"
#include "tabletfx/effects/bass_attack_softener.hpp"
#include "tabletfx/effects/cabinet_ir.hpp"
#include "tabletfx/effects/compressor.hpp"
#include "tabletfx/effects/clean_boost.hpp"
#include "tabletfx/effects/envelope_wah.hpp"
#include "tabletfx/effects/wah.hpp"
#include "tabletfx/effects/bass_graphic_eq.hpp"
#include "tabletfx/effects/guitar_graphic_eq.hpp"
#include "tabletfx/effects/grunt_boost.hpp"
#include "tabletfx/effects/multiband_compressor.hpp"
#include "tabletfx/effects/high_gain_distortion.hpp"
#include "tabletfx/effects/mid_overdrive.hpp"
#include "tabletfx/effects/overdrive.hpp"
#include "tabletfx/effects/round_fuzz.hpp"
#include "tabletfx/effects/treble_booster.hpp"
#include "tabletfx/effects/mercator_distortion.hpp"
#include "tabletfx/effects/manual_thru_zero_flanger.hpp"
#include "tabletfx/effects/octobot.hpp"
#include "tabletfx/effects/chorus.hpp"
#include "tabletfx/effects/flanger.hpp"
#include "tabletfx/effects/phaser.hpp"
#include "tabletfx/effects/tremolo.hpp"
#include "tabletfx/effects/pedal_compressor.hpp"
#include "tabletfx/effects/optical_compressor.hpp"
#include "tabletfx/effects/fet_compressor.hpp"
#include "tabletfx/effects/vibrato.hpp"
#include "tabletfx/effects/am_ring_mod.hpp"
#include "tabletfx/effects/tape_echo.hpp"
#include "tabletfx/effects/three_band_eq.hpp"
#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/nam/model_runtime.hpp"
#include "tabletfx/effects/shelf_tilt_eq.hpp"
#include "tabletfx/effects/three_band_drive.hpp"
#include "tabletfx/level_meter.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <bit>
#include <cmath>
#include <exception>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <limits>
#include <memory>
#include <span>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

namespace tabletfx::audio {
namespace {

constexpr float kMinimumDelayMs = 1.0F;
constexpr float kMaximumDelayMs = 2000.0F;
constexpr float kMaximumFeedback = 0.95F;
constexpr float kMinimumGlobalGainDb = -24.0F;
constexpr float kMaximumGlobalGainDb = 12.0F;
constexpr float kGlobalGainRampMilliseconds = 10.0F;
constexpr float kMinimumGlobalGateThresholdDb = -80.0F;
constexpr float kMaximumGlobalGateThresholdDb = -20.0F;
constexpr float kDefaultGlobalGateThresholdDb = -62.0F;
// 10^(-6 dB / 20); precomputed so live threshold changes need no pow() in the
// audio callback.
constexpr float kGlobalGateCloseThresholdRatio = 0.5011872336F;
constexpr float kGlobalGateDetectorReleaseMilliseconds = 20.0F;
constexpr float kGlobalGateAttackMilliseconds = 2.0F;
constexpr float kGlobalGateHoldMilliseconds = 30.0F;
constexpr float kGlobalGateReleaseMilliseconds = 80.0F;
constexpr double kMinimumDattorroTimeSeconds = 0.2;
constexpr double kMaximumDattorroTimeSeconds = 10.0;
constexpr double kMaximumDattorroPredelayMs = 100.0;
constexpr std::array<std::string_view, 3U> kDattorroModes{
    "room", "plate", "large"};
constexpr std::array<std::string_view, 9U> kEnvelopeWahVoicings{
    "custom", "classic-funk", "soft-soul", "fast-quack", "wide-sweep",
    "dark-vowel", "reverse-funk", "single-coils", "humbuckers"};
constexpr std::array<std::string_view, 2U> kEnvelopeWahDirections{
    "up", "down"};
constexpr std::array<std::string_view, 3U> kEnvelopeWahFilterModes{
    "lowpass", "bandpass", "highpass"};
constexpr std::array<std::string_view, 3U> kGuitarGraphicEQLayouts{
    "five", "seven", "ten"};
constexpr std::array<std::string_view, 2U> kGuitarGraphicEQBandwidthModes{
    "constant", "variable"};
constexpr std::array<std::string_view, 2U> kGuitarGraphicEQOuterBandModes{
    "peaking", "shelving"};
constexpr std::array<std::string_view, 5U> kMonoGuitarSynthV1Waveforms{
    "sine", "triangle", "sawtooth", "square", "pwm"};
constexpr std::array<std::string_view, 9U> kMonoGuitarSynthV2Waveforms{
    "sine", "triangle", "sawtooth", "square", "pwm", "organ", "fm-keys", "fm-bass", "fm-bell"};
constexpr std::array<std::string_view, 10U> kMonoGuitarSynthV3Waveforms{
    "sine", "triangle", "sawtooth", "square", "pwm", "organ",
    "fm-keys", "fm-bass", "fm-bell", "fm-four-operator"};
constexpr std::array<std::string_view, 14U> kMonoGuitarSynthDivisions{
    "free", "whole", "half", "dotted-half", "quarter",
    "dotted-quarter", "quarter-triplet", "eighth", "dotted-eighth",
    "eighth-triplet", "sixteenth", "dotted-sixteenth",
    "sixteenth-triplet", "thirty-second"};
constexpr std::array<std::string_view, 30U> kMonoGuitarSynthParameters{
    "waveform", "mix", "level", "gate_threshold_db", "attack_ms",
    "release_ms", "portamento_ms", "arpeggiator_enabled",
    "arpeggiator_steps", "arpeggiator_division", "arpeggiator_tempo_bpm",
    "arpeggiator_gate_percent", "arpeggiator_release_ms",
    "arpeggiator_free_step_ms", "arp_step_1_semitones",
    "arp_step_2_semitones", "arp_step_3_semitones",
    "arp_step_4_semitones", "arp_step_5_semitones",
    "arp_step_6_semitones", "arp_step_7_semitones",
    "arp_step_8_semitones", "arp_step_9_semitones",
    "arp_step_10_semitones", "arp_step_11_semitones",
    "arp_step_12_semitones", "arp_step_13_semitones",
    "arp_step_14_semitones", "arp_step_15_semitones",
    "arp_step_16_semitones"};
constexpr std::array<std::string_view, 44U> kMonoGuitarSynthV3Parameters{
    "waveform", "mix", "level", "gate_threshold_db", "attack_ms",
    "release_ms", "portamento_ms", "arpeggiator_enabled",
    "arpeggiator_steps", "arpeggiator_division", "arpeggiator_tempo_bpm",
    "arpeggiator_gate_percent", "arpeggiator_release_ms",
    "arpeggiator_free_step_ms", "arp_step_1_semitones",
    "arp_step_2_semitones", "arp_step_3_semitones",
    "arp_step_4_semitones", "arp_step_5_semitones",
    "arp_step_6_semitones", "arp_step_7_semitones",
    "arp_step_8_semitones", "arp_step_9_semitones",
    "arp_step_10_semitones", "arp_step_11_semitones",
    "arp_step_12_semitones", "arp_step_13_semitones",
    "arp_step_14_semitones", "arp_step_15_semitones",
    "arp_step_16_semitones", "fm_algorithm", "fm_index",
    "fm_op1_ratio", "fm_op2_ratio", "fm_op3_ratio", "fm_op4_ratio",
    "fm_op1_level", "fm_op2_level", "fm_op3_level", "fm_op4_level",
    "fm_op1_feedback", "fm_op2_feedback", "fm_op3_feedback",
    "fm_op4_feedback"};
constexpr std::array<std::string_view, 12U> kMonoGuitarSynthFmAlgorithms{
    "routing-1", "routing-2", "routing-3", "routing-4", "routing-5",
    "routing-6", "routing-7", "routing-8", "routing-9", "routing-10",
    "routing-11", "routing-12"};
constexpr std::array<std::string_view, 1U> kToneTiltParameters{"gain_db"};
constexpr std::array<std::string_view, 6U> kBassAttackSoftenerParameters{
    "sensitivity", "softening", "tone_hz", "mix", "level_db",
    "smoothing_ms"};
constexpr std::array<std::string_view, 6U> kPickBurstParameters{
    "threshold_db", "decay_ms", "power", "tone_hz", "mix", "level_db"};
constexpr std::array<std::string_view, 10U> kPolyPitchParameters{
    "mode", "pitch_semitones", "expression_target_semitones",
    "expression_position_percent", "mix", "level_db",
    "global_mix_enabled", "global_mix_offset_pp",
    "pre_drop_pitch_semitones", "pre_drop_mix"};
constexpr std::array<std::string_view, 38U> kMultibandCompressorParameters{
    "low_mid_crossover_hz", "mid_high_crossover_hz", "crossover_slope",
    "auto_attack_release", "low_threshold_db", "low_ratio", "low_knee_db",
    "low_attack_ms", "low_release_ms", "low_level_db", "low_detector",
    "low_muted", "mid_threshold_db", "mid_ratio", "mid_knee_db",
    "mid_attack_ms", "mid_release_ms", "mid_level_db", "mid_detector",
    "mid_muted", "high_threshold_db", "high_ratio", "high_knee_db",
    "high_attack_ms", "high_release_ms", "high_level_db", "high_detector",
    "high_muted", "output_level_db", "balance_percent", "bypass_mode",
    "cross_band_link", "low_band_audio_high_pass", "peak_maximize", "mix",
    "low_harmonic_mode", "mid_harmonic_mode", "high_harmonic_mode"};
constexpr std::array<std::string_view, 2U> kMultibandCrossoverSlopes{
    "12db-per-octave", "24db-per-octave"};
constexpr std::array<std::string_view, 2U> kMultibandDetectors{
    "rms", "peak"};
constexpr std::array<std::string_view, 2U> kMultibandBypassModes{
    "thru", "mute"};
constexpr std::array<std::string_view, 3U> kMultibandHarmonicModes{
    "clean", "dist2", "dist3"};
constexpr std::array<std::string_view, 7U> kThreeBandDrivePostEqParameters{
    "post_eq_80_hz_db", "post_eq_180_hz_db", "post_eq_400_hz_db",
    "post_eq_800_hz_db", "post_eq_1600_hz_db", "post_eq_3000_hz_db",
    "post_eq_5000_hz_db"};
constexpr std::array<std::string_view, 23U> kThreeBandDriveParameters{
    "low_mid_crossover_hz", "mid_high_crossover_hz", "mid_drive",
    "high_drive", "low_level_db", "mid_level_db", "high_level_db",
    "low_mute", "mid_mute", "high_mute", "low_solo", "mid_solo",
    "high_solo", "mid_character", "high_character", "oversampling_4x",
    "post_eq_80_hz_db", "post_eq_180_hz_db", "post_eq_400_hz_db",
    "post_eq_800_hz_db", "post_eq_1600_hz_db", "post_eq_3000_hz_db",
    "post_eq_5000_hz_db"};
constexpr std::array<std::string_view, 24U> kThreeBandDriveV2Parameters{
    "low_mid_crossover_hz", "mid_high_crossover_hz", "mid_drive",
    "high_drive", "low_level_db", "mid_level_db", "high_level_db",
    "low_mute", "mid_mute", "high_mute", "low_solo", "mid_solo",
    "high_solo", "mid_character", "high_character", "oversampling_4x",
    "post_eq_80_hz_db", "post_eq_180_hz_db", "post_eq_400_hz_db",
    "post_eq_800_hz_db", "post_eq_1600_hz_db", "post_eq_3000_hz_db",
    "post_eq_5000_hz_db", "custom_cabinet_ir_enabled"};
constexpr std::array<std::string_view, 4U> kThreeBandDriveMidCharacters{
    "soft", "tube", "grind", "fuzz"};
constexpr std::array<std::string_view, 3U> kThreeBandDriveHighCharacters{
    "soft", "tube", "fizz"};
constexpr std::size_t kMaximumBlockFrames = 8192U;
constexpr std::size_t kMaximumNamSlots = 9U;
// NAM inference is synchronous in each callback. Keep enough headroom for a
// 256-frame preset crossfade, which processes both prepared graphs at once.
constexpr std::size_t kMaximumActiveNamEngines = 4U;
constexpr std::size_t kMaximumPresetIdentifierBytes = 64U;

// Only the stages selecting External right should see the detector. Other
// dynamics in the same chain still listen to their own program input.
template<class Compressor>
class KeyedDynamics final : public Effect {
public:
    template<class Parameters>
    KeyedDynamics(float rate, Parameters settings, const float* key)
        : processor_(rate, settings), key_(key) {}
    std::string_view id() const noexcept override { return processor_.id(); }
    std::size_t memory_bytes() const noexcept override { return sizeof(*this); }
    float gain_reduction_db() const noexcept override { return processor_.gain_reduction_db(); }
    void reset() noexcept override { processor_.reset(); }
    void process(std::span<float> audio, std::uint16_t channels) noexcept override {
        processor_.process_with_detector(audio, channels, {key_, audio.size() / channels}, 1U);
    }
private:
    Compressor processor_;
    const float* key_;
};

class DisabledNamStage final : public Effect {
public:
    [[nodiscard]] std::string_view id() const noexcept override {
        return "nam-amp";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    void process(std::span<float>, std::uint16_t) noexcept override {}
    void process_bypassed(std::span<float>, std::uint16_t) noexcept override {}
    void reset() noexcept override {}
};

void accumulate_peak(std::atomic<std::uint32_t>& peak_bits,
                     const float peak) noexcept {
    std::uint32_t previous_bits = peak_bits.load(std::memory_order_relaxed);
    while (std::bit_cast<float>(previous_bits) < peak &&
           !peak_bits.compare_exchange_weak(
               previous_bits, std::bit_cast<std::uint32_t>(peak),
               std::memory_order_relaxed, std::memory_order_relaxed)) {}
}

bool read_number(const preset::Parameter& parameter, double& value) noexcept {
    if (parameter.type != preset::ParameterType::number) return false;
    const auto* number = std::get_if<double>(&parameter.value);
    if (number == nullptr) return false;
    value = *number;
    return std::isfinite(value);
}

bool parameter_value(const preset::Stage& stage, std::string_view key,
                     double default_value, double minimum, double maximum,
                     float& result, std::string& error);
bool choice_value(const preset::Stage& stage, std::string_view key,
                  std::string_view default_value,
                  std::span<const std::string_view> allowed,
                  std::string& result, std::string& error);
bool only_parameters(const preset::Stage& stage,
                     std::span<const std::string_view> allowed,
                     std::string& error);

bool boolean_parameter(const preset::Stage& stage, std::string_view key,
                       bool default_value, bool& result,
                       std::string& error) {
    result = default_value;
    for (const auto& parameter : stage.parameters) {
        if (parameter.id != key) continue;
        const auto* value = parameter.type == preset::ParameterType::boolean
            ? std::get_if<bool>(&parameter.value) : nullptr;
        if (value == nullptr) {
            error = "parameter '" + parameter.id +
                    "' is not a supported boolean value";
            return false;
        }
        result = *value;
        return true;
    }
    return true;
}

bool asset_parameter(const preset::Stage& stage, std::string_view key,
                     std::string& asset_id, std::string& error,
                     std::string_view owner = "NAM stage") {
    for (const auto& parameter : stage.parameters) {
        if (parameter.id != key) continue;
        const auto* value = parameter.type == preset::ParameterType::asset
            ? std::get_if<std::string>(&parameter.value) : nullptr;
        if (value == nullptr || value->empty()) {
            error = std::string(owner) +
                    " requires an asset reference in parameter '" +
                    std::string(key) + "'";
            return false;
        }
        asset_id = *value;
        return true;
    }
    error = std::string(owner) +
            " requires an asset reference in parameter '" +
            std::string(key) + "'";
    return false;
}

bool resolve_asset_path(const std::filesystem::path& asset_root,
                        const preset::AssetRef& asset,
                        std::filesystem::path& path,
                        std::string& error) {
    if (asset_root.empty()) {
        error = "NAM stages require the preset asset root directory";
        return false;
    }
    std::error_code filesystem_error;
    const auto canonical_root = std::filesystem::canonical(
        asset_root, filesystem_error);
    if (filesystem_error ||
        !std::filesystem::is_directory(canonical_root, filesystem_error) ||
        filesystem_error) {
        error = "preset asset root is not an accessible directory";
        return false;
    }
    const auto candidate = std::filesystem::canonical(
        canonical_root / std::filesystem::path(asset.relative_path),
        filesystem_error);
    if (filesystem_error ||
        !std::filesystem::is_regular_file(candidate, filesystem_error) ||
        filesystem_error) {
        error = "NAM asset file is missing or is not a regular file";
        return false;
    }
    const auto relative = candidate.lexically_relative(canonical_root);
    if (relative.empty() || relative.is_absolute() ||
        *relative.begin() == std::filesystem::path("..")) {
        error = "NAM asset resolves outside the preset asset root";
        return false;
    }
    path = candidate;
    return true;
}

bool resolve_cabinet_asset_path(const std::filesystem::path& asset_root,
                                const preset::AssetRef& asset,
                                std::filesystem::path& path,
                                std::string& error) {
    if (asset_root.empty()) {
        error = "Cabinet IR stages require the preset asset root directory";
        return false;
    }
    std::error_code filesystem_error;
    const auto canonical_root = std::filesystem::canonical(
        asset_root, filesystem_error);
    if (filesystem_error ||
        !std::filesystem::is_directory(canonical_root, filesystem_error) ||
        filesystem_error) {
        error = "preset asset root is not an accessible directory";
        return false;
    }

    const std::filesystem::path relative(asset.relative_path);
    if (relative.empty() || relative.is_absolute() || relative.has_root_name() ||
        relative.has_root_directory()) {
        error = "Cabinet IR path must remain relative to the preset asset root";
        return false;
    }
    auto candidate = canonical_root;
    for (auto component = relative.begin(); component != relative.end();
         ++component) {
        if (component->empty() || *component == "." || *component == "..") {
            error = "Cabinet IR path contains an unsafe component";
            return false;
        }
        candidate /= *component;
        const auto status = std::filesystem::symlink_status(
            candidate, filesystem_error);
        if (filesystem_error || !std::filesystem::exists(status)) {
            error = "Cabinet IR asset file is missing";
            return false;
        }
        if (std::filesystem::is_symlink(status)) {
            error = "Cabinet IR asset paths cannot contain symlinks";
            return false;
        }
#ifdef _WIN32
        const DWORD attributes = GetFileAttributesW(candidate.c_str());
        if (attributes == INVALID_FILE_ATTRIBUTES ||
            (attributes & FILE_ATTRIBUTE_REPARSE_POINT) != 0U) {
            error = "Cabinet IR asset paths cannot contain reparse points";
            return false;
        }
#endif
        const auto next_component = std::next(component);
        if (next_component != relative.end() &&
            !std::filesystem::is_directory(status)) {
            error = "Cabinet IR asset parent is not a directory";
            return false;
        }
    }

    const auto canonical_candidate = std::filesystem::canonical(
        candidate, filesystem_error);
    if (filesystem_error ||
        !std::filesystem::is_regular_file(canonical_candidate,
                                          filesystem_error) ||
        filesystem_error) {
        error = "Cabinet IR asset is not a regular file";
        return false;
    }
    const auto relative_candidate =
        canonical_candidate.lexically_relative(canonical_root);
    if (relative_candidate.empty() || relative_candidate.is_absolute() ||
        *relative_candidate.begin() == std::filesystem::path("..")) {
        error = "Cabinet IR asset resolves outside the preset asset root";
        return false;
    }
    path = canonical_candidate;
    return true;
}

bool read_bounded_cabinet_asset(const std::filesystem::path& path,
                                std::string& bytes,
                                std::string& error) {
    std::error_code filesystem_error;
    const std::uintmax_t file_size =
        std::filesystem::file_size(path, filesystem_error);
    if (filesystem_error || file_size < 44U ||
        file_size > kMaximumCabinetIrWavBytes) {
        error = "Cabinet IR WAV is missing or outside the 16 MiB size limit";
        return false;
    }
    std::ifstream input(path, std::ios::binary);
    if (!input) {
        error = "Cabinet IR WAV could not be opened";
        return false;
    }
    bytes.resize(static_cast<std::size_t>(file_size));
    input.read(bytes.data(), static_cast<std::streamsize>(bytes.size()));
    if (input.gcount() != static_cast<std::streamsize>(bytes.size()) ||
        input.peek() != std::char_traits<char>::eof() || input.bad()) {
        error = "Cabinet IR WAV changed or ended during reading";
        bytes.clear();
        return false;
    }
    return true;
}

bool build_nam_options(const preset::Stage& stage,
                       tabletfx::nam::ModelRuntimeOptions& options,
                       std::string& asset_id, std::string& error) {
    constexpr std::array<std::string_view, 23U> allowed{
        "model", "input_compensation_db", "normalization_enabled",
        "normalization_trim_db", "amp_eq_enabled", "amp_eq_bass_db",
        "amp_eq_mid_db", "amp_eq_treble_db", "amp_eq_low_cut_enabled",
        "amp_eq_low_cut_hz", "amp_eq_high_cut_enabled", "amp_eq_high_cut_hz",
        "amp_eq_low_mid_hz", "amp_eq_low_mid_db", "amp_eq_low_mid_q",
        "amp_eq_presence_hz", "amp_eq_presence_db", "amp_eq_presence_q",
        "amp_eq_depth_db", "amp_eq_depth_hz", "tone_tilt_gain_db",
        "model_quality", "model_quality_sha256"};
    if (!only_parameters(stage, allowed, error) ||
        !asset_parameter(stage, "model", asset_id, error)) {
        return false;
    }

    options.max_block_frames = 128U;
    if (stage.effect_version == 2U) {
        constexpr std::array<std::string_view, 2U> model_qualities{
            "full", "lite"};
        std::string model_quality;
        if (!choice_value(stage, "model_quality", "full", model_qualities,
                          model_quality, error)) {
            return false;
        }
        const auto identity = std::find_if(
            stage.parameters.begin(), stage.parameters.end(),
            [](const preset::Parameter& parameter) {
                return parameter.id == "model_quality_sha256";
            });
        const auto* identity_value = identity == stage.parameters.end() ||
                identity->type != preset::ParameterType::string
            ? nullptr : std::get_if<std::string>(&identity->value);
        if (identity_value == nullptr || identity_value->size() != 64U) {
            error = "NAM v2 requires an exact model SHA-256 quality identity";
            return false;
        }
        options.model_quality = model_quality == "lite"
            ? tabletfx::nam::ModelQuality::Lite
            : tabletfx::nam::ModelQuality::Full;
        options.expected_model_file_sha256 = *identity_value;
    }
    float value = 0.0F;
    if (!parameter_value(stage, "input_compensation_db", 0.0, -24.0, 24.0,
                         value, error)) return false;
    options.input_compensation_db = value;
    if (!parameter_value(stage, "tone_tilt_gain_db", 0.0, -6.0, 6.0,
                         options.post_processing.tone_tilt_gain_db, error)) {
        return false;
    }
    if (!boolean_parameter(stage, "normalization_enabled", false,
                           options.post_processing.normalization_enabled,
                           error) ||
        !parameter_value(stage, "normalization_trim_db", 0.0, -24.0, 24.0,
                         options.post_processing.normalization_trim_db, error) ||
        !boolean_parameter(stage, "amp_eq_enabled", false,
                           options.post_processing.amp_eq.enabled, error)) {
        return false;
    }

    auto& eq = options.post_processing.amp_eq;
    const auto number_option = [&](std::string_view key, double fallback,
                                   double minimum, double maximum,
                                   float& target) {
        return parameter_value(stage, key, fallback, minimum, maximum,
                               target, error);
    };
    if (!number_option("amp_eq_bass_db", 0.0, -12.0, 12.0, eq.bass_db) ||
        !number_option("amp_eq_mid_db", 0.0, -12.0, 12.0, eq.mid_db) ||
        !number_option("amp_eq_treble_db", 0.0, -12.0, 12.0, eq.treble_db) ||
        !boolean_parameter(stage, "amp_eq_low_cut_enabled", false,
                           eq.low_cut_enabled, error) ||
        !number_option("amp_eq_low_cut_hz", 80.0, 20.0, 500.0,
                       eq.low_cut_hz) ||
        !boolean_parameter(stage, "amp_eq_high_cut_enabled", false,
                           eq.high_cut_enabled, error) ||
        !number_option("amp_eq_high_cut_hz", 8000.0, 2000.0, 20000.0,
                       eq.high_cut_hz) ||
        !number_option("amp_eq_low_mid_hz", 250.0, 80.0, 2000.0,
                       eq.low_mid_hz) ||
        !number_option("amp_eq_low_mid_db", 0.0, -12.0, 12.0,
                       eq.low_mid_db) ||
        !number_option("amp_eq_low_mid_q", 1.0, 0.3, 4.0, eq.low_mid_q) ||
        !number_option("amp_eq_presence_hz", 3000.0, 400.0, 12000.0,
                       eq.presence_hz) ||
        !number_option("amp_eq_presence_db", 0.0, -12.0, 12.0,
                       eq.presence_db) ||
        !number_option("amp_eq_presence_q", 1.0, 0.3, 4.0,
                       eq.presence_q) ||
        !number_option("amp_eq_depth_db", 0.0, -6.0, 6.0, eq.depth_db) ||
        !number_option("amp_eq_depth_hz", 100.0, 40.0, 250.0,
                       eq.depth_hz) ||
        !tabletfx::nam::valid_post_processing_options(options.post_processing)) {
        if (error.empty()) error = "NAM post-processing settings are invalid";
        return false;
    }
    return true;
}

bool parameter_value(const preset::Stage& stage, std::string_view key,
                     double default_value, double minimum, double maximum,
                     float& result, std::string& error) {
    result = static_cast<float>(default_value);
    for (const auto& parameter : stage.parameters) {
        if (parameter.id != key) continue;
        double value = 0.0;
        if (!read_number(parameter, value) || value < minimum || value > maximum) {
            error = "parameter '" + parameter.id + "' is not a supported finite value";
            return false;
        }
        result = static_cast<float>(value);
        return true;
    }
    return true;
}

bool choice_value(const preset::Stage& stage, std::string_view key,
                  std::string_view default_value,
                  std::span<const std::string_view> allowed,
                  std::string& result, std::string& error) {
    result.assign(default_value);
    for (const auto& parameter : stage.parameters) {
        if (parameter.id != key) continue;
        const auto* value = parameter.type == preset::ParameterType::choice
            ? std::get_if<std::string>(&parameter.value) : nullptr;
        if (value == nullptr ||
            std::find(allowed.begin(), allowed.end(), *value) == allowed.end()) {
            error = "parameter '" + parameter.id +
                    "' is not a supported choice value";
            return false;
        }
        result = *value;
        return true;
    }
    return true;
}

bool only_parameters(const preset::Stage& stage,
                     std::span<const std::string_view> allowed,
                     std::string& error) {
    for (const auto& parameter : stage.parameters) {
        if (std::find(allowed.begin(), allowed.end(), parameter.id) == allowed.end()) {
            error = "unsupported parameter '" + parameter.id +
                    "' on effect '" + stage.effect_id + "'";
            return false;
        }
    }
    return true;
}

// Called off the audio thread after document and merged-scene validation.
// Keep dormant settings and convert percentages only at the DSP boundary.
MultiDelayParameters multi_delay_parameters(const preset::Stage& stage) {
    std::unordered_map<std::string_view, double> values;
    values.reserve(stage.parameters.size());
    for (const auto& param : stage.parameters)
        values.emplace(param.id, std::get<double>(param.value));
    const auto get = [&](std::string_view key) { return static_cast<float>(values.at(key)); };
    const auto index = [&](std::string_view key) { return static_cast<unsigned>(values.at(key)); };
    const auto pct = [&](std::string_view key) { return static_cast<float>(values.at(key) / 100.0); };
    MultiDelayParameters p;
    p.topology = static_cast<MultiDelayTopology>(index("topology"));
    p.input_select = static_cast<MultiDelayInputSelect>(index("input_select"));
    p.tempo_bpm = get("tempo");
    p.series_feedback = pct("series_feedback");
    p.series_feedback_send = index("series_send");
    p.series_feedback_return = index("series_return");
    p.master_time = pct("diffusor_master_time");
    p.master_feedback = pct("diffusor_master_feedback");
    p.motor_speed = get("motor_speed");
    p.diffusor_filter_frequency_hz = {get("diffusor_frequency_left"), get("diffusor_frequency_right")};
    p.diffusor_filter_q = {get("diffusor_q_left"), get("diffusor_q_right")};
    p.diffusor_master_filter_frequency_scale = get("diffusor_master_frequency");
    p.diffusor_master_filter_q_scale = get("diffusor_master_q");
    p.diffusor_stereo_spread = pct("diffusor_stereo_spread");
    p.diffusor_swell_enabled = index("diffusor_swell_enabled") != 0;
    p.diffusor_swell_threshold_db = get("diffusor_swell_threshold");
    p.diffusor_swell_attack_ms = get("diffusor_swell_attack");
    p.diffusor_swell_release_ms = get("diffusor_swell_release");
    p.mix = pct("mix");
    p.level_db = get("level");
    p.kill_dry = index("kill_dry_enabled") != 0;
    p.global_mix_enabled = index("global_mix_enabled") != 0;
    p.global_mix_offset = pct("global_mix_offset");
    p.input_gain_db = get("input_gain");
    p.echo_drive_enabled = index("echo_drive_enabled") != 0;
    p.echo_drive_db = get("echo_drive_db");
    p.ducker_threshold_db = get("ducker_threshold");
    p.ducker_attenuation_db = get("ducker_attenuation");
    p.ducker_release_ms = get("ducker_release");
    p.low_cut_hz = get("low_cut");
    p.low_cut_slope_db_per_octave = index("low_cut_slope");
    p.high_cut_hz = get("high_cut");
    p.high_cut_slope_db_per_octave = index("high_cut_slope");
    p.master_filter_frequency_scale = get("bandpass_master_frequency");
    p.master_filter_q_scale = get("bandpass_master_q");
    p.master_chorus_rate_scale = get("chorus_master_rate");
    p.master_chorus_depth_scale = get("chorus_master_depth");
    p.master_ring_mod_frequency_scale = get("ring_mod_master_frequency");
    p.master_ring_mod_mix = pct("ring_mod_master_mix");
    p.comb_type = static_cast<MultiDelayCombType>(index("comb_type"));
    p.master_comb_time_scale = get("comb_master_time");
    p.master_comb_depth = pct("comb_master_depth");
    const auto lfo = [&](const std::string& prefix, auto& target) {
        target.waveform = static_cast<MultiDelayLfoWaveform>(index(prefix + "waveform"));
        target.phase_degrees = get(prefix + "phase_degrees");
        target.tempo_sync = index(prefix + "rate_mode") != 0;
        target.rate_hz = get(prefix + "rate_hz");
        target.division = static_cast<DelayDivision>(index(prefix + "division"));
    };
    lfo("diff_lfo_", p.diffusor_filter_lfo);
    p.diffusor_filter_lfo.depth_octaves = get("diff_lfo_depth_octaves");
    lfo("band_lfo_", p.bandpass_lfo);
    p.bandpass_lfo.depth_octaves = get("band_lfo_depth_octaves");
    for (std::size_t i = 0; i < p.time_lfo.size(); ++i) {
        const auto prefix = "lfo" + std::to_string(i + 1) + "_";
        lfo(prefix, p.time_lfo[i]);
        p.time_lfo[i].depth_ms = get(prefix + "depth_ms");
    }
    for (std::size_t i = 0; i < multi_delay_line_count; ++i) {
        const auto line = "line" + std::to_string(i + 1) + "_";
        p.time_mode[i] = static_cast<DelayTimeMode>(index(line + "time_mode"));
        p.time_ms[i] = get(line + "time_ms");
        p.division[i] = static_cast<DelayDivision>(index(line + "division"));
        p.feedback[i] = pct(line + "feedback");
        p.cross_feedback[i] = pct(line + "cross_feedback");
        p.level[i] = pct(line + "level");
        p.pan[i] = pct(line + "pan");
        p.ring_mod_frequency_hz[i] = get(line + "ring_mod_frequency_hz");
        p.ring_mod_mix[i] = pct(line + "ring_mod_mix");
        p.bandpass_frequency_hz[i] = get(line + "bandpass_frequency_hz");
        p.bandpass_q[i] = get(line + "bandpass_q");
        p.chorus_lfo[i].rate_hz = get(line + "chorus_rate_hz");
        p.chorus_lfo[i].depth_ms = get(line + "chorus_depth_ms");
        p.comb_time_ms[i] = get(line + "comb_time_ms");
        p.comb_feedback[i] = pct(line + "comb_feedback");
    }
    return p;
}

std::size_t multi_delay_lead(const MultiDelay& delay, float rate) {
    const auto p = delay.parameters();
    const bool cumulative = p.topology == MultiDelayTopology::quad_series ||
                            p.topology == MultiDelayTopology::quad_diffusor;
    float modulation_ms = 0;
    for (const auto& lfo : p.time_lfo) modulation_ms += lfo.depth_ms;
    std::size_t lead = 0;
    for (std::size_t i = 0; i < multi_delay_line_count; ++i) {
        float extra_ms = modulation_ms + p.chorus_lfo[i].depth_ms * p.master_chorus_depth_scale;
        if ((p.topology == MultiDelayTopology::quad_parallel ||
             p.topology == MultiDelayTopology::quad_series) &&
            p.master_comb_depth > 0 && p.comb_feedback[i] != 0)
            extra_ms += p.comb_time_ms[i] * p.master_comb_time_scale;
        const auto frames = delay.delay_samples(i) +
            static_cast<std::size_t>(std::ceil(extra_ms * rate / 1000.0));
        lead = cumulative ? lead + frames : std::max(lead, frames);
    }
    return lead;
}

bool resolve_scene(const preset::PresetDocument& document,
                   std::string_view scene_id,
                   std::vector<preset::Stage>& stages,
                   OutputDspSettings& output_dsp,
                   std::string& error) {
    stages = document.stages;
    output_dsp = document.output_dsp;
    if (scene_id.empty()) return true;
    const auto scene = std::find_if(
        document.scenes.begin(), document.scenes.end(),
        [scene_id](const preset::Scene& item) { return item.id == scene_id; });
    if (scene == document.scenes.end()) {
        error = "requested preset scene does not exist";
        return false;
    }
    if (scene->output_dsp.has_value()) output_dsp = *scene->output_dsp;
    for (const auto& override_value : scene->overrides) {
        const auto stage = std::find_if(
            stages.begin(), stages.end(), [&override_value](const preset::Stage& item) {
                return item.id == override_value.stage_id;
            });
        if (stage == stages.end()) {
            error = "scene refers to a stage that is not in the preset";
            return false;
        }
        if (override_value.enabled.has_value()) {
            stage->enabled = *override_value.enabled;
        }
        for (const auto& parameter_override : override_value.parameters) {
            const auto parameter = std::find_if(
                stage->parameters.begin(), stage->parameters.end(),
                [&parameter_override](const preset::Parameter& item) {
                    return item.id == parameter_override.id;
                });
            if (parameter == stage->parameters.end()) {
                error = "scene parameter does not exist on its preset stage";
                return false;
            }
            *parameter = parameter_override;
        }
    }
    return true;
}

bool same_graph_except_per_nam_tone_tilt(
    std::span<const preset::Stage> current,
    std::span<const preset::Stage> requested,
    bool& tone_tilt_changed) noexcept {
    tone_tilt_changed = false;
    if (current.size() != requested.size()) return false;
    for (std::size_t stage_index = 0U; stage_index < current.size();
         ++stage_index) {
        const auto& left = current[stage_index];
        const auto& right = requested[stage_index];
        if (left.id != right.id || left.effect_id != right.effect_id ||
            left.effect_version != right.effect_version ||
            left.enabled != right.enabled ||
            left.parameters.size() != right.parameters.size()) {
            return false;
        }
        for (std::size_t parameter_index = 0U;
             parameter_index < left.parameters.size(); ++parameter_index) {
            const auto& old_parameter = left.parameters[parameter_index];
            const auto& new_parameter = right.parameters[parameter_index];
            if (old_parameter.id != new_parameter.id ||
                old_parameter.type != new_parameter.type) {
                return false;
            }
            if (left.effect_id == "nam-amp" &&
                old_parameter.id == "tone_tilt_gain_db") {
                const auto* old_gain = std::get_if<double>(&old_parameter.value);
                const auto* new_gain = std::get_if<double>(&new_parameter.value);
                if (old_gain == nullptr || new_gain == nullptr) return false;
                tone_tilt_changed = tone_tilt_changed || *old_gain != *new_gain;
            } else if (old_parameter.value != new_parameter.value) {
                return false;
            }
        }
    }
    return true;
}

} // namespace

struct PresetGraphRuntime::Impl final {
    struct Graph final : RealtimeGraphProcessor {
        struct ControllerBinding final {
            enum class Target : std::uint8_t {
                CleanBoostGain,
                GruntBoostGain,
            };

            static constexpr std::uint32_t kUnsetPositionBits =
                std::numeric_limits<std::uint32_t>::max();

            preset::ControllerAssignment assignment;
            Effect* target_effect = nullptr;
            Target target = Target::CleanBoostGain;
            std::atomic<std::uint32_t> requested_position_bits{
                kUnsetPositionBits};
            std::uint32_t applied_position_bits = kUnsetPositionBits;

            ControllerBinding(preset::ControllerAssignment value,
                              Effect* effect, const Target target_kind)
                : assignment(std::move(value)), target_effect(effect),
                  target(target_kind) {}

            ControllerBinding(const ControllerBinding&) = delete;
            ControllerBinding& operator=(const ControllerBinding&) = delete;

            ControllerBinding(ControllerBinding&& other) noexcept
                : assignment(std::move(other.assignment)),
                  target_effect(other.target_effect), target(other.target),
                  requested_position_bits(other.requested_position_bits.load(
                      std::memory_order_relaxed)),
                  applied_position_bits(other.applied_position_bits) {}

            ControllerBinding& operator=(ControllerBinding&& other) noexcept {
                if (this == &other) return *this;
                assignment = std::move(other.assignment);
                target_effect = other.target_effect;
                target = other.target;
                requested_position_bits.store(
                    other.requested_position_bits.load(
                        std::memory_order_relaxed),
                    std::memory_order_relaxed);
                applied_position_bits = other.applied_position_bits;
                return *this;
            }

            void apply() noexcept {
                const std::uint32_t position_bits =
                    requested_position_bits.load(std::memory_order_relaxed);
                if (position_bits == kUnsetPositionBits ||
                    position_bits == applied_position_bits) {
                    return;
                }
                applied_position_bits = position_bits;
                float position = std::bit_cast<float>(position_bits);
                if (assignment.inverted) position = 1.0F - position;
                const float value = static_cast<float>(
                    assignment.minimum +
                    (assignment.maximum - assignment.minimum) * position);
                if (target == Target::CleanBoostGain) {
                    static_cast<CleanBoost*>(target_effect)->set_gain_db(value);
                } else {
                    static_cast<GruntBoost*>(target_effect)->set_parameters(
                        GruntBoostParameters{value});
                }
            }
        };

        std::string preset_id;
        std::string scene_id;
        std::size_t enabled_delay_tail_lead_frames = 0U;
        std::size_t enabled_reverb_tail_lead_frames = 0U;
        std::size_t enabled_spread_tail_lead_frames = 0U;
        effects::ShufflingLooper* shuffle = nullptr; // Owned by effects.
        Looper* phrase = nullptr; // Non-owning, backed by effects when enabled.
        std::array<std::unique_ptr<Effect>, preset::kMaxStages> effects{};
        std::vector<preset::Stage> resolved_stages;
        std::vector<preset::AssetRef> asset_refs;
        std::vector<ControllerBinding> controller_bindings;
        std::vector<float> right_key;
        RealtimeEffectChain chain;
        OutputDspProcessor output_dsp;
        OutputDspSettings output_dsp_settings{};
        preset::Routing routing{};
        preset::Tempo tempo{};
        preset::Quality quality{};

        [[nodiscard]] bool process(std::span<float> interleaved,
                                   const std::uint16_t channels,
                                   std::span<float> dry_scratch = {}) noexcept override {
            for (ControllerBinding& controller : controller_bindings) {
                controller.apply();
            }
            if (!right_key.empty()) {
                if (channels != 2 || interleaved.size() % 2 || interleaved.size() / 2 > right_key.size())
                    return false;
                for (std::size_t i = 0; i < interleaved.size(); i += 2) {
                    right_key[i / 2] = interleaved[i + 1];
                    interleaved[i + 1] = interleaved[i];
                }
            }
            return chain.process(interleaved, channels, dry_scratch) &&
                   output_dsp.process(interleaved, channels);
        }

        [[nodiscard]] std::size_t memory_bytes() const noexcept {
            std::size_t bytes = sizeof(*this) + chain.processor_bytes() + right_key.capacity() * sizeof(float) +
                output_dsp.memory_bytes() + preset_id.capacity() +
                scene_id.capacity() +
                resolved_stages.capacity() * sizeof(preset::Stage) +
                asset_refs.capacity() * sizeof(preset::AssetRef) +
                controller_bindings.capacity() * sizeof(ControllerBinding);
            for (const auto& stage : resolved_stages) {
                bytes += stage.id.capacity() + stage.effect_id.capacity() +
                    stage.parameters.capacity() * sizeof(preset::Parameter);
                for (const auto& parameter : stage.parameters) {
                    bytes += parameter.id.capacity();
                    if (const auto* string_value =
                            std::get_if<std::string>(&parameter.value)) {
                        bytes += string_value->capacity();
                    }
                }
            }
            for (const auto& asset : asset_refs) {
                bytes += asset.id.capacity() + asset.relative_path.capacity() +
                    asset.sha256.capacity() + asset.provenance.origin.capacity() +
                    asset.provenance.license.capacity() +
                    asset.provenance.attribution.capacity();
            }
            for (const auto& controller : controller_bindings) {
                bytes += controller.assignment.id.capacity() +
                    controller.assignment.source_id.capacity() +
                    controller.assignment.target_stage_id.capacity() +
                    controller.assignment.target_parameter_id.capacity();
            }
            return bytes;
        }
    };

    float sample_rate_hz = 0.0F;
    std::uint16_t channels = 0U;
    std::size_t max_block_frames = 0U;
    std::size_t gain_ramp_frames = 0U;
    std::atomic<std::uint32_t> input_gain_target_bits{
        std::bit_cast<std::uint32_t>(1.0F)};
    std::atomic<std::uint32_t> output_gain_target_bits{
        std::bit_cast<std::uint32_t>(1.0F)};
    std::atomic<std::uint32_t> input_gate_enabled_bits{0U};
    std::atomic<std::uint32_t> input_gate_threshold_db_bits{
        std::bit_cast<std::uint32_t>(kDefaultGlobalGateThresholdDb)};
    std::atomic<std::uint32_t> input_gate_threshold_linear_bits{
        std::bit_cast<std::uint32_t>(0.0007943282347F)};
    std::atomic<std::uint32_t> input_peak_bits{0U};
    std::atomic<std::uint32_t> output_peak_bits{0U};
    tabletfx::StereoCorrelationMeter output_correlation;
    float input_gain_target = 1.0F;
    float input_gain_current = 1.0F;
    float input_gain_step = 0.0F;
    std::size_t input_gain_remaining = 0U;
    float output_gain_target = 1.0F;
    float output_gain_current = 1.0F;
    float output_gain_step = 0.0F;
    std::size_t output_gain_remaining = 0U;
    float input_gate_threshold_db = kDefaultGlobalGateThresholdDb;
    float input_gate_open_threshold = 0.0F;
    float input_gate_close_threshold = 0.0F;
    float input_gate_detector_envelope = 0.0F;
    float input_gate_detector_release_coefficient = 0.0F;
    float input_gate_attack_coefficient = 0.0F;
    float input_gate_release_coefficient = 0.0F;
    float input_gate_gain = 1.0F;
    std::size_t input_gate_hold_duration_samples = 0U;
    std::size_t input_gate_hold_remaining_samples = 0U;
    bool input_gate_open = false;
    std::vector<float> active_audio;
    std::vector<float> active_dry_scratch;
    std::vector<float> replacement_dry_scratch;
    std::unique_ptr<Graph> active;
    std::unique_ptr<Graph> pending;
    RealtimeEffectGraphSwitcher switcher;
    bool configured = false;
    std::optional<double> input_calibration_reference_db_u;

    [[nodiscard]] std::unique_ptr<Graph> build(
        const preset::PresetDocument& document, std::string_view scene_id,
        const std::filesystem::path& asset_root, std::string& error,
        std::vector<preset::Stage>* pre_resolved_stages = nullptr,
        const OutputDspSettings* pre_resolved_output_dsp = nullptr) const {
        if (!preset::validate(document, error)) return nullptr;
        if (document.routing.input_layout != document.routing.output_layout) {
            error = "preset runtime requires matching input and output layouts";
            return nullptr;
        }
        const preset::ChannelLayout configured_layout = channels == 1U
            ? preset::ChannelLayout::mono : preset::ChannelLayout::stereo;
        if (document.routing.input_layout != configured_layout) {
            error = "preset routing does not match the configured host channels";
            return nullptr;
        }
        for (const auto& asset : document.assets) {
            if (asset.kind != preset::AssetKind::nam_model &&
                asset.kind != preset::AssetKind::impulse_response) {
                error = "preset graph supports NAM model and Cabinet IR assets only";
                return nullptr;
            }
        }
        const auto nam_slot_count = std::count_if(
            document.stages.begin(), document.stages.end(),
            [](const preset::Stage& stage) {
                return stage.effect_id == "nam-amp";
            });
        if (nam_slot_count > static_cast<std::ptrdiff_t>(kMaximumNamSlots)) {
            error = "preset graph supports at most nine NAM model slots";
            return nullptr;
        }
        if (document.tempo.sync ||
            document.quality.profile != preset::QualityProfile::balanced ||
            document.quality.oversampling != 1U) {
            error = "preset tempo sync or quality profile is not supported yet";
            return nullptr;
        }

        std::vector<preset::Stage> stages;
        OutputDspSettings output_dsp_settings;
        if (pre_resolved_stages != nullptr &&
            pre_resolved_output_dsp != nullptr) {
            stages = std::move(*pre_resolved_stages);
            output_dsp_settings = *pre_resolved_output_dsp;
        } else if (!resolve_scene(document, scene_id, stages,
                                  output_dsp_settings, error)) {
            return nullptr;
        }
        const auto enabled_nam_count = std::count_if(
            stages.begin(), stages.end(), [](const preset::Stage& stage) {
                return stage.effect_id == "nam-amp" && stage.enabled;
            });
        if (enabled_nam_count >
            static_cast<std::ptrdiff_t>(kMaximumActiveNamEngines)) {
            error = "a preset scene can enable at most four NAM inference engines";
            return nullptr;
        }
        if (!switcher.atomics_lock_free()) {
            error = "preset graph handoff atomics are not lock-free on this target";
            return nullptr;
        }

        auto graph = std::make_unique<Graph>();
        graph->preset_id = document.id;
        graph->scene_id = std::string(scene_id);
        graph->routing = document.routing;
        graph->tempo = document.tempo;
        graph->quality = document.quality;
        const bool has_nam_stage = std::any_of(
            stages.begin(), stages.end(), [](const preset::Stage& stage) {
                return stage.effect_id == "nam-amp";
            });
        const bool has_asset_stage = std::any_of(
            stages.begin(), stages.end(), [](const preset::Stage& stage) {
                return stage.effect_id == "nam-amp" ||
                       stage.effect_id == "cabinet-ir";
            });
        if (has_asset_stage) {
            graph->asset_refs = document.assets;
        }
        if (has_nam_stage) {
            graph->scene_id.reserve(kMaximumPresetIdentifierBytes);
        }
        if (!graph->chain.configure_lfo1(sample_rate_hz)) {
            error = "could not configure the preset graph modulation clock";
            return nullptr;
        }
        if (!graph->output_dsp.configure(sample_rate_hz, channels,
                                          output_dsp_settings, error)) {
            return nullptr;
        }
        graph->enabled_delay_tail_lead_frames =
            graph->output_dsp.delay_tail_lead_frames();
        graph->enabled_reverb_tail_lead_frames =
            graph->output_dsp.reverb_tail_lead_frames();
        graph->enabled_spread_tail_lead_frames =
            graph->output_dsp.spread_tail_lead_frames();

        constexpr std::array<std::string_view, 1> clean_boost_parameters{
            "gain_db"};
        constexpr std::array<std::string_view, 1> grunt_boost_parameters{
            "gain_db"};
        constexpr std::array<std::string_view, 7> compressor_parameters{
            "threshold_db", "ratio", "knee_db", "attack_ms", "release_ms",
            "makeup_db", "mix"};
        constexpr std::array<std::string_view, 3> delay_parameters{
            "time_ms", "feedback", "mix"};
        constexpr std::array<std::string_view, 4> delay_v2_parameters{
            "time_ms", "feedback", "mix", "stereo_wet_width"};
        constexpr std::array<std::string_view, 5> dattorro_parameters{
            "mode", "time_seconds", "predelay_ms", "color_percent",
            "mix_percent"};
        constexpr std::array<std::string_view, 11> envelope_wah_parameters{
            "sensitivity", "minimum_hz", "maximum_hz", "resonance_q",
            "level_db", "attack_ms", "release_ms", "smoothing_ms",
            "direction", "filter_mode", "voicing"};
        constexpr std::array<std::string_view, 14> guitar_graphic_eq_parameters{
            "layout", "bandwidth_mode", "outer_band_mode", "master_q",
            "band_1_db", "band_2_db", "band_3_db", "band_4_db",
            "band_5_db", "band_6_db", "band_7_db", "band_8_db",
            "band_9_db", "band_10_db"};
        constexpr std::array<std::string_view, 5> cabinet_ir_parameters{
            "ir", "hpf_enabled", "hpf_hz", "lpf_enabled", "lpf_hz"};
        for (std::size_t index = 0U; index < stages.size(); ++index) {
            const auto& stage = stages[index];
            if (stage.effect_version != 1U &&
                !(stage.effect_id == "nam-amp" &&
                  stage.effect_version == 2U) &&
                !(stage.effect_id == "multiband-compressor" &&
                  stage.effect_version == 2U) &&
                !(stage.effect_id == "delay" &&
                  stage.effect_version == 2U) &&
                !(stage.effect_id == "three-band-drive" &&
                  stage.effect_version == 2U) &&
                !(stage.effect_id == "mono-guitar-synth" &&
                  (stage.effect_version == 2U ||
                   stage.effect_version == 3U))) {
                error = "unsupported effect version for '" + stage.effect_id + "'";
                return nullptr;
            }
            std::unique_ptr<Effect> effect;
            if (stage.effect_id == "mono-guitar-synth") {
                const bool version_two = stage.effect_version == 2U;
                const bool version_three = stage.effect_version == 3U;
                const auto waveforms = version_three
                    ? std::span<const std::string_view>(
                          kMonoGuitarSynthV3Waveforms)
                    : version_two
                        ? std::span<const std::string_view>(
                              kMonoGuitarSynthV2Waveforms)
                        : std::span<const std::string_view>(
                              kMonoGuitarSynthV1Waveforms);
                const auto parameter_ids = version_three
                    ? std::span<const std::string_view>(
                          kMonoGuitarSynthV3Parameters)
                    : std::span<const std::string_view>(
                          kMonoGuitarSynthParameters);
                if ((stage.effect_version != 1U && !version_two &&
                     !version_three) ||
                    stage.parameters.size() != parameter_ids.size() ||
                    !only_parameters(stage, parameter_ids, error)) {
                    if (error.empty()) {
                        error = version_three
                            ? "Mono Guitar Synth v3 requires all 44 parameters"
                            : "Mono Guitar Synth v1/v2 requires all 30 parameters";
                    }
                    return nullptr;
                }
                tabletfx::effects::MonoGuitarSynthConfig parameters;
                std::string waveform;
                std::string division;
                float arpeggiator_steps =
                    static_cast<float>(parameters.arpeggiator_steps);
                if (!choice_value(stage, "waveform", "sawtooth",
                                  waveforms, waveform, error) ||
                    !parameter_value(stage, "mix", parameters.mix, 0.0, 1.0,
                                     parameters.mix, error) ||
                    !parameter_value(stage, "level", parameters.level,
                                     0.0, 2.0, parameters.level, error) ||
                    !parameter_value(stage, "gate_threshold_db",
                                     parameters.gate_threshold_db,
                                     -90.0, 0.0,
                                     parameters.gate_threshold_db, error) ||
                    !parameter_value(stage, "attack_ms", parameters.attack_ms,
                                     0.0, 2000.0,
                                     parameters.attack_ms, error) ||
                    !parameter_value(stage, "release_ms",
                                     parameters.release_ms,
                                     0.0, 5000.0,
                                     parameters.release_ms, error) ||
                    !parameter_value(stage, "portamento_ms",
                                     parameters.portamento_ms,
                                     0.0, 250.0,
                                     parameters.portamento_ms, error) ||
                    !boolean_parameter(stage, "arpeggiator_enabled",
                                       parameters.arpeggiator_enabled,
                                       parameters.arpeggiator_enabled, error) ||
                    !parameter_value(stage, "arpeggiator_steps",
                                     arpeggiator_steps,
                                     1.0, 16.0, arpeggiator_steps,
                                     error) ||
                    !choice_value(stage, "arpeggiator_division", "eighth",
                                  kMonoGuitarSynthDivisions, division, error) ||
                    !parameter_value(stage, "arpeggiator_tempo_bpm",
                                     parameters.arpeggiator_tempo_bpm,
                                     30.0, 300.0,
                                     parameters.arpeggiator_tempo_bpm, error) ||
                    !parameter_value(stage, "arpeggiator_gate_percent",
                                     parameters.arpeggiator_gate_percent,
                                     5.0, 100.0,
                                     parameters.arpeggiator_gate_percent,
                                     error) ||
                    !parameter_value(stage, "arpeggiator_release_ms",
                                     parameters.arpeggiator_release_ms,
                                     1.0, 100.0,
                                     parameters.arpeggiator_release_ms, error) ||
                    !parameter_value(stage, "arpeggiator_free_step_ms",
                                     parameters.arpeggiator_free_step_ms,
                                     10.0, 2000.0,
                                     parameters.arpeggiator_free_step_ms,
                                     error)) {
                    return nullptr;
                }
                parameters.arpeggiator_steps = static_cast<std::uint8_t>(
                    arpeggiator_steps);
                const auto waveform_index = static_cast<std::size_t>(
                    std::distance(waveforms.begin(),
                        std::find(waveforms.begin(), waveforms.end(), waveform)));
                parameters.waveform =
                    static_cast<tabletfx::effects::MonoGuitarSynthWaveform>(
                        waveform_index);
                const auto division_index = static_cast<std::size_t>(
                    std::distance(kMonoGuitarSynthDivisions.begin(),
                        std::find(kMonoGuitarSynthDivisions.begin(),
                                  kMonoGuitarSynthDivisions.end(), division)));
                parameters.arpeggiator_division =
                    static_cast<tabletfx::effects::MonoGuitarSynthDivision>(
                        division_index);
                for (std::size_t step_index = 0U;
                     step_index < parameters.arpeggiator_semitone_steps.size();
                     ++step_index) {
                    const std::string id = "arp_step_" +
                        std::to_string(step_index + 1U) + "_semitones";
                    float step = 0.0F;
                    if (!parameter_value(stage, id, 0.0, -24.0, 24.0,
                                         step, error)) return nullptr;
                    parameters.arpeggiator_semitone_steps[step_index] =
                        static_cast<int>(step);
                }
                if (version_three) {
                    std::string algorithm;
                    if (!choice_value(stage, "fm_algorithm", "routing-1",
                                      kMonoGuitarSynthFmAlgorithms, algorithm,
                                      error) ||
                        !parameter_value(stage, "fm_index", 1.0, 0.0, 4.0,
                                         parameters.fm_index, error)) {
                        return nullptr;
                    }
                    parameters.fm_algorithm = static_cast<std::uint8_t>(
                        std::distance(kMonoGuitarSynthFmAlgorithms.begin(),
                            std::find(kMonoGuitarSynthFmAlgorithms.begin(),
                                      kMonoGuitarSynthFmAlgorithms.end(),
                                      algorithm)));
                    for (std::size_t op = 0U; op < 4U; ++op) {
                        const std::string prefix =
                            "fm_op" + std::to_string(op + 1U) + "_";
                        if (!parameter_value(
                                stage, prefix + "ratio",
                                parameters.fm_operator_ratios[op],
                                0.25, 8.0,
                                parameters.fm_operator_ratios[op], error) ||
                            !parameter_value(
                                stage, prefix + "level",
                                parameters.fm_operator_levels[op],
                                0.0, 1.0,
                                parameters.fm_operator_levels[op], error) ||
                            !parameter_value(
                                stage, prefix + "feedback",
                                parameters.fm_operator_feedback[op],
                                0.0, 0.75,
                                parameters.fm_operator_feedback[op], error)) {
                            return nullptr;
                        }
                    }
                }
                effect = std::make_unique<
                    tabletfx::effects::MonoGuitarSynth>(sample_rate_hz,
                                                        parameters);
            } else if (stage.effect_id == "bass-attack-softener") {
                if (stage.effect_version != 1U ||
                    stage.parameters.size() !=
                        kBassAttackSoftenerParameters.size() ||
                    !only_parameters(stage, kBassAttackSoftenerParameters,
                                     error)) {
                    if (error.empty()) {
                        error = "Bass Attack Softener requires a supported complete six-parameter state";
                    }
                    return nullptr;
                }
                tabletfx::BassAttackSoftenerParameters parameters;
                if (!parameter_value(stage, "sensitivity", 1.5,
                                     0.25, 4.0, parameters.sensitivity,
                                     error) ||
                    !parameter_value(stage, "softening", 0.45,
                                     0.0, 1.0, parameters.softening, error) ||
                    !parameter_value(stage, "tone_hz", 4500.0,
                                     800.0, 18000.0, parameters.tone_hz,
                                     error) ||
                    !parameter_value(stage, "mix", 0.5,
                                     0.0, 1.0, parameters.mix, error) ||
                    !parameter_value(stage, "level_db", 0.0,
                                     -24.0, 12.0, parameters.level_db,
                                     error) ||
                    !parameter_value(stage, "smoothing_ms", 10.0,
                                     0.0, 100.0, parameters.smoothing_ms,
                                     error)) {
                    return nullptr;
                }
                effect = std::make_unique<tabletfx::BassAttackSoftener>(
                    sample_rate_hz, parameters);
            } else if (stage.effect_id == "pick-burst") {
                if (stage.effect_version != 1U ||
                    stage.parameters.size() != kPickBurstParameters.size() ||
                    !only_parameters(stage, kPickBurstParameters, error)) {
                    if (error.empty()) {
                        error = "Pick Burst requires a supported complete six-parameter state";
                    }
                    return nullptr;
                }
                tabletfx::PickBurstParameters parameters;
                if (!parameter_value(stage, "threshold_db", -24.0,
                                     -48.0, -6.0, parameters.threshold_db,
                                     error) ||
                    !parameter_value(stage, "decay_ms", 260.0,
                                     80.0, 1200.0, parameters.decay_ms,
                                     error) ||
                    !parameter_value(stage, "power", 0.35,
                                     0.0, 1.0, parameters.power, error) ||
                    !parameter_value(stage, "tone_hz", 3000.0,
                                     300.0, 12000.0, parameters.tone_hz,
                                     error) ||
                    !parameter_value(stage, "mix", 0.2,
                                     0.0, 1.0, parameters.mix, error) ||
                    !parameter_value(stage, "level_db", -6.0,
                                     -24.0, 12.0, parameters.level_db,
                                     error)) {
                    return nullptr;
                }
                effect = std::make_unique<tabletfx::PickBurst>(
                    sample_rate_hz, parameters);
            } else if (stage.effect_id == "poly-pitch") {
                if (stage.effect_version != 1U ||
                    stage.parameters.size() != kPolyPitchParameters.size() ||
                    !only_parameters(stage, kPolyPitchParameters, error)) {
                    if (error.empty()) {
                        error = "Poly Pitch requires a supported complete ten-parameter state";
                    }
                    return nullptr;
                }
                float mode = 0.0F;
                float pitch_semitones = 0.0F;
                float expression_target = 12.0F;
                float expression_position_percent = 0.0F;
                float mix = 1.0F;
                float level_db = 0.0F;
                float global_mix_enabled = 0.0F;
                float global_mix_offset_pp = 0.0F;
                float pre_drop_pitch_semitones = 0.0F;
                float pre_drop_mix = 1.0F;
                if (!parameter_value(stage, "mode", 0.0, 0.0, 2.0,
                                     mode, error) ||
                    !parameter_value(stage, "pitch_semitones", 0.0,
                                     -24.0, 24.0, pitch_semitones, error) ||
                    !parameter_value(stage, "expression_target_semitones",
                                     12.0, -24.0, 24.0, expression_target,
                                     error) ||
                    !parameter_value(stage, "expression_position_percent",
                                     0.0, 0.0, 100.0,
                                     expression_position_percent, error) ||
                    !parameter_value(stage, "mix", 1.0, 0.0, 1.0, mix,
                                     error) ||
                    !parameter_value(stage, "level_db", 0.0, -24.0, 12.0,
                                     level_db, error) ||
                    !parameter_value(stage, "global_mix_enabled", 0.0,
                                     0.0, 1.0, global_mix_enabled, error) ||
                    !parameter_value(stage, "global_mix_offset_pp", 0.0,
                                     -50.0, 50.0, global_mix_offset_pp,
                                     error) ||
                    !parameter_value(stage, "pre_drop_pitch_semitones", 0.0,
                                     -24.0, 24.0, pre_drop_pitch_semitones,
                                     error) ||
                    !parameter_value(stage, "pre_drop_mix", 1.0, 0.0, 1.0,
                                     pre_drop_mix, error)) {
                    return nullptr;
                }
                auto shifter = std::make_unique<tabletfx::PolyPitchShifter>(
                    sample_rate_hz, channels, 24.0F,
                    tabletfx::PolyPitchShifterProfile::BalancedV1);
                if (mode == 1.0F) {
                    shifter->set_expression_position(
                        expression_target,
                        expression_position_percent * 0.01F);
                } else {
                    shifter->set_pitch_semitones(pitch_semitones);
                }
                shifter->set_mix(mix);
                shifter->set_level_db(level_db);
                shifter->set_global_mix_enabled(
                    global_mix_enabled != 0.0F && mode != 2.0F);
                shifter->set_global_mix_offset_percentage_points(
                    global_mix_offset_pp);
                effect = std::move(shifter);
            } else if (stage.effect_id == "transparent-overdrive") {
                tabletfx::TransparentOverdriveParameters parameters;
                if (!parameter_value(stage, "drive", parameters.drive, 0.0, 0.5,
                                     parameters.drive, error) ||
                    !parameter_value(stage, "level_db", parameters.level_db, -24.0, 12.0,
                                     parameters.level_db, error) ||
                    !parameter_value(stage, "mix", parameters.mix, 0.0, 1.0,
                                     parameters.mix, error)) return nullptr;
                effect = std::make_unique<tabletfx::TransparentOverdrive>(
                    sample_rate_hz, parameters);
            } else if (stage.effect_id == "mid-focused-overdrive") {
                tabletfx::MidFocusedOverdriveParameters parameters;
                if (!parameter_value(stage, "drive", parameters.drive,
                                     0.0, 0.5, parameters.drive, error) ||
                    !parameter_value(stage, "mid_boost_db", parameters.mid_boost_db,
                                     0.0, 12.0, parameters.mid_boost_db, error) ||
                    !parameter_value(stage, "level_db", parameters.level_db,
                                     -24.0, 12.0, parameters.level_db, error) ||
                    !parameter_value(stage, "mix", parameters.mix,
                                     0.0, 1.0, parameters.mix, error)) return nullptr;
                effect = std::make_unique<tabletfx::MidFocusedOverdrive>(
                    sample_rate_hz, parameters);
            } else if (stage.effect_id == "high-gain-distortion") {
                tabletfx::HighGainDistortionParameters parameters;
                if (!parameter_value(stage, "drive", parameters.drive,
                                     0.0, 1.0, parameters.drive, error) ||
                    !parameter_value(stage, "pre_low_cut_hz", parameters.pre_low_cut_hz,
                                     20.0, 1000.0, parameters.pre_low_cut_hz, error) ||
                    !parameter_value(stage, "pre_high_cut_hz", parameters.pre_high_cut_hz,
                                     1000.0, 18000.0, parameters.pre_high_cut_hz, error) ||
                    !parameter_value(stage, "post_tone_hz", parameters.post_tone_hz,
                                     500.0, 18000.0, parameters.post_tone_hz, error) ||
                    !parameter_value(stage, "level_db", parameters.level_db,
                                     -24.0, 12.0, parameters.level_db, error) ||
                    !parameter_value(stage, "mix", parameters.mix,
                                     0.0, 1.0, parameters.mix, error)) return nullptr;
                effect = std::make_unique<tabletfx::HighGainDistortion>(
                    sample_rate_hz, parameters);
            } else if (stage.effect_id == "round-fuzz") {
                tabletfx::RoundFuzzParameters parameters;
                if (!parameter_value(stage, "fuzz", parameters.fuzz,
                                     0.0, 1.0, parameters.fuzz, error) ||
                    !parameter_value(stage, "level_db", parameters.level_db,
                                     -24.0, 12.0, parameters.level_db, error) ||
                    !parameter_value(stage, "mix", parameters.mix,
                                     0.0, 1.0, parameters.mix, error)) return nullptr;
                effect = std::make_unique<tabletfx::RoundFuzz>(
                    sample_rate_hz, parameters);
            } else if (stage.effect_id == "high-pass" || stage.effect_id == "low-pass") {
                const bool high = stage.effect_id == "high-pass";
                float hz;
                if (!parameter_value(stage, "cutoff_hz", high ? 80 : 12000, 20, 21600, hz, error))
                    return nullptr;
                if (hz > sample_rate_hz * 0.45F) {
                    error = "Filter cutoff exceeds the supported range at this sample rate";
                    return nullptr;
                }
                if (high)
                    effect = std::make_unique<HighPassFilter>(sample_rate_hz, channels, hz);
                else
                    effect = std::make_unique<LowPassFilter>(sample_rate_hz, channels, hz);
            } else if (stage.effect_id == "auto-swell" || stage.effect_id == "noise-gate" ||
                       stage.effect_id == "pedal-compressor" || stage.effect_id == "optical-compressor" ||
                       stage.effect_id == "fet-compressor") {
                float external;
                if (!parameter_value(stage, "external_right", 0, 0, 1, external, error)) return nullptr;
                const bool keyed = external != 0 && stage.enabled;
                if (keyed && channels != 2) {
                    error = "External right detection requires stereo";
                    return nullptr;
                }
                if (keyed && graph->right_key.empty()) graph->right_key.resize(max_block_frames);
                const auto install = [&]<class Compressor>(auto p) {
                    if (keyed)
                        effect = std::make_unique<KeyedDynamics<Compressor>>(sample_rate_hz, p, graph->right_key.data());
                    else
                        effect = std::make_unique<Compressor>(sample_rate_hz, p);
                };
                const auto configure = [&]<class Compressor>(auto p) {
                    if (!parameter_value(stage, "threshold_db", p.threshold_db, -60, 0, p.threshold_db, error) ||
                        !parameter_value(stage, "ratio", p.ratio, 1, 20, p.ratio, error) ||
                        !parameter_value(stage, "knee_db", p.knee_db, 0, 18, p.knee_db, error) ||
                        !parameter_value(stage, "attack_ms", p.attack_ms, 0.1, 200, p.attack_ms, error) ||
                        !parameter_value(stage, "release_ms", p.release_ms, 5, 2000, p.release_ms, error) ||
                        !parameter_value(stage, "makeup_db", p.makeup_db, -12, 18, p.makeup_db, error))
                        return false;
                    install.operator()<Compressor>(p);
                    return true;
                };
                if (stage.effect_id == "auto-swell") {
                    AutoSwellParameters p;
                    float taper;
                    if (!parameter_value(stage, "threshold_db", -36, -90, 0, p.threshold_db, error) ||
                        !parameter_value(stage, "attack_ms", 250, 1, 5000, p.attack_ms, error) ||
                        !parameter_value(stage, "release_ms", 250, 1, 5000, p.release_ms, error) ||
                        !parameter_value(stage, "hysteresis_db", 6, 0, 36, p.hysteresis_db, error) ||
                        !parameter_value(stage, "taper", 6, 0, 6, taper, error) ||
                        !parameter_value(stage, "volume", 1, 0, 2, p.volume, error))
                        return nullptr;
                    p.taper = static_cast<AutoSwellTaper>(static_cast<unsigned>(taper));
                    install.operator()<AutoSwell>(p);
                } else if (stage.effect_id == "noise-gate") {
                    NoiseGateParameters p;
                    if (!parameter_value(stage, "threshold_db", -60, -100, 0, p.threshold_db, error) ||
                        !parameter_value(stage, "attenuation_db", -72, -96, 0, p.attenuation_db, error) ||
                        !parameter_value(stage, "hysteresis_db", 3, 0, 24, p.hysteresis_db, error) ||
                        !parameter_value(stage, "attack_ms", 2, 0, 200, p.attack_ms, error) ||
                        !parameter_value(stage, "hold_ms", 20, 0, 1000, p.hold_ms, error) ||
                        !parameter_value(stage, "release_ms", 80, 0, 1000, p.release_ms, error))
                        return nullptr;
                    install.operator()<NoiseGate>(p);
                } else if (stage.effect_id == "pedal-compressor") {
                    PedalCompressorParameters p;
                    if (!parameter_value(stage, "sensitivity", 0.45, 0, 1, p.sensitivity, error) ||
                        !parameter_value(stage, "sustain", 0.45, 0, 1, p.sustain, error) ||
                        !parameter_value(stage, "attack", 0.25, 0, 1, p.attack, error) ||
                        !parameter_value(stage, "level_db", 0, -12, 12, p.level_db, error))
                        return nullptr;
                    install.operator()<PedalCompressor>(p);
                } else if (stage.effect_id == "optical-compressor") {
                    OpticalCompressorParameters p;
                    if (!parameter_value(stage, "program_release_ms", 600, 5, 5000, p.program_release_ms, error) ||
                        !parameter_value(stage, "rms_window_ms", 10, 1, 100, p.rms_window_ms, error) ||
                        !configure.operator()<OpticalCompressor>(p)) return nullptr;
                } else if (!configure.operator()<FetCompressor>(FetCompressorParameters{})) return nullptr;
            } else if (stage.effect_id == "tremolo") {
                TremoloParameters pulse;
                float waveform, sync, division, restart;
                if (!parameter_value(stage, "rate_hz", 5, 0.05, 20, pulse.rate_hz, error) ||
                    !parameter_value(stage, "depth", 0.5, 0, 1, pulse.depth, error) ||
                    !parameter_value(stage, "waveform", 0, 0, 2, waveform, error) ||
                    !parameter_value(stage, "tempo_sync", 0, 0, 1, sync, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 30, 300, pulse.tempo_bpm, error) ||
                    !parameter_value(stage, "division_index", 7, 0, 10, division, error) ||
                    !parameter_value(stage, "lfo_clip_percent", 0, 0, 100, pulse.lfo_clip_percent, error) ||
                    !parameter_value(stage, "duty_cycle_percent", 50, 5, 95, pulse.duty_cycle_percent, error) ||
                    !parameter_value(stage, "ducking_amount", 0, 0, 1, pulse.ducking_amount, error) ||
                    !parameter_value(stage, "start_phase_degrees", 0, 0, 360, pulse.start_phase_degrees, error) ||
                    !parameter_value(stage, "start_phase_on_engage", 0, 0, 1, restart, error) ||
                    !parameter_value(stage, "shape_percent", 50, 0, 100, pulse.shape_percent, error))
                    return nullptr;
                // Match the browser division values, including its rounded triplets.
                constexpr float beats[] = {0.166667F, 0.25F, 0.333333F, 0.375F, 0.5F,
                                           0.666667F, 0.75F, 1, 1.5F, 2, 4};
                pulse.beats_per_cycle = beats[static_cast<std::size_t>(division)];
                pulse.waveform = static_cast<TremoloWaveform>(waveform);
                pulse.tempo_sync = sync != 0;
                pulse.start_phase_on_engage = restart != 0;
                auto tremolo = std::make_unique<Tremolo>(sample_rate_hz, pulse);
                if (stage.enabled) tremolo->engage();
                effect = std::move(tremolo);
            } else if (stage.effect_id == "phaser") {
                PhaserParameters phase;
                float division, stereo, stages, global;
                if (!parameter_value(stage, "rate_hz", 0.5, 0.05, 8, phase.rate_hz, error) ||
                    !parameter_value(stage, "tap_division", -1, -1, 13, division, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 20, 300, phase.tempo_bpm, error) ||
                    !parameter_value(stage, "stereo", 1, 0, 1, stereo, error) ||
                    !parameter_value(stage, "minimum_hz", 250, 40, 6000, phase.minimum_hz, error) ||
                    !parameter_value(stage, "maximum_hz", 1600, 40, 6000, phase.maximum_hz, error) ||
                    !parameter_value(stage, "feedback", 0.2, -0.7, 0.7, phase.feedback, error) ||
                    !parameter_value(stage, "stages", 4, 4, 12, stages, error) ||
                    !parameter_value(stage, "mix", 0.5, 0, 1, phase.mix, error) ||
                    !parameter_value(stage, "global_mix_enabled", 0, 0, 1, global, error) ||
                    !parameter_value(stage, "global_mix_offset_pp", 0, -50, 50, phase.global_mix_offset, error))
                    return nullptr;
                phase.tempo_sync = division >= 0;
                if (phase.tempo_sync) phase.tap_division = static_cast<DelayDivision>(division);
                phase.stereo = stereo != 0;
                phase.stages = static_cast<std::uint8_t>(stages);
                phase.global_mix_enabled = global != 0;
                effect = std::make_unique<Phaser>(sample_rate_hz, channels, phase);
            } else if (stage.effect_id == "flanger") {
                FlangerParameters flange;
                float mode, polarity, division, global, profile, waveform, steps;
                if (!parameter_value(stage, "mode", 0, 0, 1, mode, error) ||
                    !parameter_value(stage, "rate_hz", 0.25, 0.05, 8, flange.rate_hz, error) ||
                    !parameter_value(stage, "base_delay_ms", 2, 0.5, 10, flange.base_delay_ms, error) ||
                    !parameter_value(stage, "depth_ms", 1, 0, 4.5, flange.depth_ms, error) ||
                    !parameter_value(stage, "feedback", 0.35, 0, 0.9, flange.feedback, error) ||
                    !parameter_value(stage, "feedback_polarity", 0, 0, 1, polarity, error) ||
                    !parameter_value(stage, "right_channel_phase_degrees", 180, 0, 360, flange.right_channel_phase_degrees, error) ||
                    !parameter_value(stage, "mix", 0.35, 0, 1, flange.mix, error) ||
                    !parameter_value(stage, "tap_division", -1, -1, 13, division, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 20, 300, flange.tempo_bpm, error) ||
                    !parameter_value(stage, "color", 0.35, 0, 0.9, flange.color, error) ||
                    !parameter_value(stage, "global_mix_enabled", 0, 0, 1, global, error) ||
                    !parameter_value(stage, "global_mix_offset", 0, -0.5, 0.5, flange.global_mix_offset, error) ||
                    !parameter_value(stage, "auto_depth", 0, 0, 3, profile, error) ||
                    !parameter_value(stage, "lfo_waveform", 0, 0, 5, waveform, error) ||
                    !parameter_value(stage, "lfo_quantize_steps", 0, 0, 16, steps, error) ||
                    !parameter_value(stage, "lfo_high_cut_hz", 50, 1, 50, flange.lfo_high_cut_hz, error))
                    return nullptr;
                flange.mode = static_cast<FlangerMode>(mode);
                flange.feedback_polarity = static_cast<FlangerFeedbackPolarity>(polarity);
                flange.tempo_sync = mode == 0 && division >= 0;
                if (flange.tempo_sync) flange.tap_division = static_cast<DelayDivision>(division);
                flange.global_mix_enabled = global != 0;
                flange.auto_depth = static_cast<FlangerAutoDepth>(profile);
                flange.lfo_waveform = static_cast<FlangerLfoWaveform>(waveform);
                if (waveform != 1 && waveform != 5)
                    flange.lfo_quantize_steps = static_cast<std::uint8_t>(steps);
                effect = std::make_unique<Flanger>(sample_rate_hz, channels, flange);
            } else if (stage.effect_id == "chorus") {
                ChorusParameters chorus;
                float mode, voices, reverse, global, shared_rate;
                if (!parameter_value(stage, "rate_hz", 0.8, 0.05, 8, chorus.rate_hz, error) ||
                    !parameter_value(stage, "minimum_delay_ms", 8, 0.1, 50, chorus.minimum_delay_ms, error) ||
                    !parameter_value(stage, "delay_range_ms", 14, 1, 40, chorus.delay_range_ms, error) ||
                    !parameter_value(stage, "mix", 0.3, 0, 1, chorus.mix, error) ||
                    !parameter_value(stage, "rate_mode", 0, 0, 2, mode, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 20, 300, chorus.tempo_bpm, error) ||
                    !parameter_value(stage, "voices", 1, 1, 8, voices, error) ||
                    !parameter_value(stage, "low_cut_hz", 0, 0, 1200, chorus.low_cut_hz, error) ||
                    !parameter_value(stage, "high_cut_hz", 0, 0, 20000, chorus.high_cut_hz, error) ||
                    !parameter_value(stage, "stereo_width", 1, 0, 2, chorus.stereo_width, error) ||
                    !parameter_value(stage, "phase_reverse", 0, 0, 3, reverse, error) ||
                    !parameter_value(stage, "global_mix_enabled", 0, 0, 1, global, error) ||
                    !parameter_value(stage, "global_mix_offset", 0, -0.5, 0.5, chorus.global_mix_offset, error) ||
                    !parameter_value(stage, "lfo_phase_degrees", 180, 0, 180, chorus.lfo_phase_degrees, error) ||
                    !parameter_value(stage, "right_delay_width_percent", 0, 0, 100, chorus.right_delay_width_percent, error) ||
                    !parameter_value(stage, "lfo1_rate_hz", 0.8, 0.05, 8, shared_rate, error))
                    return nullptr;
                chorus.tempo_sync = mode == 1;
                // Portable graphs have no shared phase source. Keep its captured frequency.
                if (mode == 2) chorus.rate_hz = shared_rate;
                chorus.number_of_voices = static_cast<std::uint8_t>(voices);
                chorus.phase_reverse = static_cast<ChorusPhaseReverse>(reverse);
                chorus.global_mix_enabled = global != 0;
                effect = std::make_unique<Chorus>(sample_rate_hz, channels, chorus);
            } else if (stage.effect_id == "vibrato") {
                VibratoParameters vibrato;
                if (!parameter_value(stage, "rate_hz", 5, 0.1, 10, vibrato.rate_hz, error) ||
                    !parameter_value(stage, "depth_ms", 0.35, 0, 1.5, vibrato.depth_ms, error) ||
                    !parameter_value(stage, "mix", 1, 0, 1, vibrato.mix, error))
                    return nullptr;
                effect = std::make_unique<Vibrato>(sample_rate_hz, channels, vibrato);
            } else if (stage.effect_id == "mice-distortion") {
                MiceDistortionParameters mice;
                if (!parameter_value(stage, "distortion", 0.35, 0, 1, mice.distortion, error) ||
                    !parameter_value(stage, "filter", 0.25, 0, 1, mice.filter, error) ||
                    !parameter_value(stage, "volume_db", 0, -24, 12, mice.volume_db, error) ||
                    !parameter_value(stage, "mix", 1, 0, 1, mice.mix, error) ||
                    !parameter_value(stage, "smoothing_ms", 10, 0, 100, mice.smoothing_ms, error))
                    return nullptr;
                effect = std::make_unique<MiceDistortion>(sample_rate_hz, mice);
            } else if (stage.effect_id == "three-stage-distortion") {
                tabletfx::MercatorDistParameters parameters;
                float bright_1 = 0.0F;
                float bright_2 = 0.0F;
                if (!parameter_value(stage, "drive", 0.45, 0, 1,
                                     parameters.drive, error) ||
                    !parameter_value(stage, "drive_2", 0.45, 0, 1,
                                     parameters.drive_2, error) ||
                    !parameter_value(stage, "bass_db", 0, -12, 12,
                                     parameters.bass_db, error) ||
                    !parameter_value(stage, "mid_db", 0, -12, 12,
                                     parameters.mid_db, error) ||
                    !parameter_value(stage, "treble_db", 0, -12, 12,
                                     parameters.treble_db, error) ||
                    !parameter_value(stage, "bright_1", 0, 0, 1,
                                     bright_1, error) ||
                    !parameter_value(stage, "bright_2", 0, 0, 1,
                                     bright_2, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12,
                                     parameters.level_db, error)) {
                    return nullptr;
                }
                parameters.bright_1 = bright_1 != 0.0F;
                parameters.bright_2 = bright_2 != 0.0F;
                effect = std::make_unique<tabletfx::MercatorDistortion>(
                    sample_rate_hz, parameters);
            } else if (stage.effect_id == "manual-thru-zero-flanger") {
                ManualThruZeroFlangerParameters parameters;
                float phase_reverse = 3.0F;
                float mode = 2.0F;
                float lfo_waveform = 0.0F;
                float vco_response = 0.0F;
                float lfo_bypass_reset = 0.0F;
                float auto_depth = 0.0F;
                float tempo_sync = 0.0F;
                float lfo1_sync = 0.0F;
                float lfo_quantize_steps = 0.0F;
                float tap_division = 4.0F;
                if (!parameter_value(stage, "minimum_time_ms", 0.34, 0.34, 19.99,
                                     parameters.minimum_time_ms, error) ||
                    !parameter_value(stage, "maximum_time_ms", 8.0, 0.35, 20.0,
                                     parameters.maximum_time_ms, error) ||
                    !parameter_value(stage, "manual", 6.25, 0.0, 10.0,
                                     parameters.manual, error) ||
                    !parameter_value(stage, "dry_delay_position", 0.5, 0.0, 1.0,
                                     parameters.dry_delay_position, error) ||
                    !parameter_value(stage, "feedback_percent", 0.0, -100.0, 100.0,
                                     parameters.feedback_percent, error) ||
                    !parameter_value(stage, "phase_reverse", 3.0, 0.0, 3.0,
                                     phase_reverse, error) ||
                    !parameter_value(stage, "mix", 0.5, 0.0, 1.0,
                                     parameters.mix, error) ||
                    !parameter_value(stage, "smoothing_ms", 10.0, 0.0, 1000.0,
                                     parameters.smoothing_ms, error) ||
                    !parameter_value(stage, "mode", 2.0, 0.0, 2.0,
                                     mode, error) ||
                    !parameter_value(stage, "lfo_rate_hz", 0.25, 0.05, 8.0,
                                     parameters.lfo_rate_hz, error) ||
                    !parameter_value(stage, "lfo_depth", 5.0, 0.0, 10.0,
                                     parameters.lfo_depth, error) ||
                    !parameter_value(stage, "lfo_waveform", 0.0, 0.0, 2.0,
                                     lfo_waveform, error) ||
                    !parameter_value(stage, "lfo_phase_degrees", 180.0, 0.0, 360.0,
                                     parameters.lfo_phase_degrees, error) ||
                    !parameter_value(stage, "vco_response", 0.0, 0.0, 2.0,
                                     vco_response, error) ||
                    !parameter_value(stage, "vco_exponent", 1.0, 0.25, 4.0,
                                     parameters.vco_exponent, error) ||
                    !parameter_value(stage, "lfo_high_cut_hz", 50.0, 1.0, 50.0,
                                     parameters.lfo_high_cut_hz, error) ||
                    !parameter_value(stage, "lfo_bypass_reset", 0.0, 0.0, 1.0,
                                     lfo_bypass_reset, error) ||
                    !parameter_value(stage, "auto_depth", 0.0, 0.0, 3.0,
                                     auto_depth, error) ||
                    !parameter_value(stage, "bass_focus_amount", 0.0, 0.0, 1.0,
                                     parameters.bass_focus_amount, error) ||
                    !parameter_value(stage, "lfo_quantize_steps", 0.0, 0.0, 16.0,
                                     lfo_quantize_steps, error) ||
                    !parameter_value(stage, "tempo_sync", 0.0, 0.0, 1.0,
                                     tempo_sync, error) ||
                    !parameter_value(stage, "tempo_bpm", 120.0, 20.0, 300.0,
                                     parameters.tempo_bpm, error) ||
                    !parameter_value(stage, "tap_division", 4.0, 0.0, 13.0,
                                     tap_division, error) ||
                    !parameter_value(stage, "lfo1_sync", 0.0, 0.0, 1.0,
                                     lfo1_sync, error)) {
                    return nullptr;
                }
                parameters.phase_reverse = static_cast<FlangerPhaseReverse>(
                    static_cast<std::uint8_t>(phase_reverse));
                parameters.mode = static_cast<ThruZeroMode>(
                    static_cast<std::uint8_t>(mode));
                parameters.lfo_waveform = static_cast<ThruZeroLfoWaveform>(
                    static_cast<std::uint8_t>(lfo_waveform));
                parameters.vco_response = static_cast<FlangerVcoResponse>(
                    static_cast<std::uint8_t>(vco_response));
                parameters.lfo_bypass_reset = lfo_bypass_reset != 0.0F;
                parameters.auto_depth = static_cast<FlangerAutoDepth>(
                    static_cast<std::uint8_t>(auto_depth));
                parameters.lfo_quantize_steps = static_cast<std::uint8_t>(
                    lfo_quantize_steps);
                parameters.tempo_sync = tempo_sync != 0.0F;
                parameters.lfo1_sync = lfo1_sync != 0.0F;
                parameters.tap_division = static_cast<DelayDivision>(
                    static_cast<std::uint8_t>(tap_division));
                effect = std::make_unique<ManualThruZeroFlanger>(
                    sample_rate_hz, channels, parameters);
            } else if (stage.effect_id == "octobot") {
                tabletfx::effects::OctobotParameters parameters;
                if (!parameter_value(stage, "direct", 0.65, 0.0, 1.0,
                                     parameters.direct, error) ||
                    !parameter_value(stage, "down", 0.20, 0.0, 1.0,
                                     parameters.down, error) ||
                    !parameter_value(stage, "sizzle", 0.25, 0.0, 1.0,
                                     parameters.sizzle, error)) {
                    return nullptr;
                }
                effect = std::make_unique<tabletfx::effects::Octobot>(
                    sample_rate_hz, channels, parameters);
            } else if (stage.effect_id == "treble-booster") {
                TrebleBoosterParameters boost;
                if (!parameter_value(stage, "cutoff_hz", 500, 200, 1800, boost.cutoff_hz, error) ||
                    !parameter_value(stage, "boost_db", 6, 0, 18, boost.boost_db, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12, boost.level_db, error) ||
                    !parameter_value(stage, "mix", 1, 0, 1, boost.mix, error) ||
                    !parameter_value(stage, "smoothing_ms", 10, 0, 100, boost.smoothing_ms, error))
                    return nullptr;
                effect = std::make_unique<TrebleBooster>(sample_rate_hz, boost);
            } else if (stage.effect_id == "am-ring-mod") {
                effects::AmRingModParameters am;
                if (!parameter_value(stage, "rate_hz", 440, 0.1, 2000, am.rate_hz, error) ||
                    !parameter_value(stage, "depth", 0.5, 0, 1, am.depth, error) ||
                    !parameter_value(stage, "mix", 1, 0, 1, am.mix, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12, am.level_db, error))
                    return nullptr;
                effect = std::make_unique<effects::AmRingMod>(sample_rate_hz, channels, am);
            } else if (stage.effect_id == "tape-echo") {
                TapeEchoParameters tape;
                float time_mode = 0.0F;
                float tap_division = 4.0F;
                float spillover = 0.0F;
                float independent_stereo_times = 0.0F;
                float left_tap_division = 4.0F;
                float right_tap_division = 4.0F;
                if (!parameter_value(stage, "time_mode", 0, 0, 1,
                                     time_mode, error) ||
                    !parameter_value(stage, "time_ms", 350, 1, 2000,
                                     tape.time_ms, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 20, 300,
                                     tape.tempo_bpm, error) ||
                    !parameter_value(stage, "tap_division", 4, 0, 13,
                                     tap_division, error) ||
                    !parameter_value(stage, "feedback", 0.35, 0, 0.95,
                                     tape.feedback, error) ||
                    !parameter_value(stage, "mix", 0.25, 0, 1,
                                     tape.mix, error) ||
                    !parameter_value(stage, "record_level", 0.25, 0, 1,
                                     tape.record_level, error) ||
                    !parameter_value(stage, "tape_bias", 0.35, 0, 1,
                                     tape.tape_bias, error) ||
                    !parameter_value(stage, "tape_noise", 0, 0, 1,
                                     tape.tape_noise, error) ||
                    !parameter_value(stage, "wow_flutter", 0.15, 0, 1,
                                     tape.wow_flutter, error) ||
                    !parameter_value(stage, "spillover", 0, 0, 1,
                                     spillover, error) ||
                    !parameter_value(stage, "independent_stereo_times", 0, 0, 1,
                                     independent_stereo_times, error) ||
                    !parameter_value(stage, "left_time_ms", 350, 1, 2000,
                                     tape.left_time_ms, error) ||
                    !parameter_value(stage, "right_time_ms", 350, 1, 2000,
                                     tape.right_time_ms, error) ||
                    !parameter_value(stage, "left_tap_division", 4, 0, 13,
                                     left_tap_division, error) ||
                    !parameter_value(stage, "right_tap_division", 4, 0, 13,
                                     right_tap_division, error)) {
                    return nullptr;
                }
                tape.time_mode = static_cast<DelayTimeMode>(
                    static_cast<unsigned>(time_mode));
                tape.tap_division = static_cast<DelayDivision>(
                    static_cast<unsigned>(tap_division));
                tape.spillover = spillover != 0.0F;
                tape.independent_stereo_times =
                    independent_stereo_times != 0.0F;
                tape.left_tap_division = static_cast<DelayDivision>(
                    static_cast<unsigned>(left_tap_division));
                tape.right_tap_division = static_cast<DelayDivision>(
                    static_cast<unsigned>(right_tap_division));
                effect = std::make_unique<TapeEcho>(
                    sample_rate_hz, channels, 2000.0F, tape);
            } else if (stage.effect_id == "octave-fuzz") {
                effects::OctaveFuzzParameters octave_fuzz;
                float octave_switch = 1.0F;
                if (!parameter_value(stage, "boost", 0.55, 0, 1,
                                     octave_fuzz.boost, error) ||
                    !parameter_value(stage, "volume", 0.75, 0, 2,
                                     octave_fuzz.volume, error) ||
                    !parameter_value(stage, "octave_switch", 1, 0, 1,
                                     octave_switch, error)) {
                    return nullptr;
                }
                octave_fuzz.octave_switch = octave_switch != 0.0F;
                effect = std::make_unique<effects::OctaveFuzz>(
                    sample_rate_hz, channels, octave_fuzz);
            } else if (stage.effect_id == "multi-delay") {
                const auto p = multi_delay_parameters(stage);
                auto delay = std::make_unique<MultiDelay>(sample_rate_hz, multi_delay_max_time_ms, p);
                if (stage.enabled && p.mix + (p.global_mix_enabled ? p.global_mix_offset : 0.0F) > 0)
                    graph->enabled_delay_tail_lead_frames += multi_delay_lead(*delay, sample_rate_hz);
                effect = std::move(delay);
            } else if (stage.effect_id == "pitch-sequence") {
                effects::PitchSequenceParameters p;
                float steps, run, time_mode, division, glitch_depth_semitones;
                if (!parameter_value(stage, "steps", 4, 1, 16, steps, error) ||
                    !parameter_value(stage, "run", 0, 0, 1, run, error) ||
                    !parameter_value(stage, "time_mode", 0, 0, 1, time_mode, error) ||
                    !parameter_value(stage, "division", 4, 0, 11, division, error) ||
                    !parameter_value(stage, "free_step_ms", 250, 20, 2000, p.free_step_ms, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 30, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "glide_ms", 15, 0, 250, p.glide_ms, error) ||
                    !parameter_value(stage, "glitch_depth_semitones", 7, 0, 12, glitch_depth_semitones, error) ||
                    !parameter_value(stage, "glitch_interval_ms", 40, 10, 250, p.glitch_interval_ms, error) ||
                    !parameter_value(stage, "freeze_window_ms", 80, 10, 120, p.freeze_window_ms, error) ||
                    !parameter_value(stage, "mix", 1, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "level", 1, 0, 2, p.level, error))
                    return nullptr;
                p.steps = static_cast<std::uint8_t>(steps);
                p.run = run != 0;
                p.time_mode = static_cast<DelayTimeMode>(static_cast<unsigned>(time_mode));
                p.division = static_cast<DelayDivision>(static_cast<unsigned>(division));
                p.glitch_depth_semitones = static_cast<std::uint8_t>(glitch_depth_semitones);
                for (std::size_t i = 0; i < p.semitones.size(); ++i) {
                    float shift, mode;
                    const auto key = std::to_string(i + 1);
                    if (!parameter_value(stage, "shift_" + key, 0, -12, 12, shift, error) ||
                        !parameter_value(stage, "mode_" + key, 0, 0, 2, mode, error))
                        return nullptr;
                    p.semitones[i] = static_cast<int>(shift);
                    p.mode[i] = static_cast<effects::PitchSequenceStepMode>(static_cast<unsigned>(mode));
                }
                auto sequence = std::make_unique<effects::PitchSequence>(sample_rate_hz, channels, p);
                if (stage.enabled && active) sequence->begin_live_activation();
                effect = std::move(sequence);
            } else if (stage.effect_id == "porta-preamp") {
                PortaPreampParameters p;
                if (!parameter_value(stage, "gain_1_db", 6, -12, 24, p.gain_1_db, error) ||
                    !parameter_value(stage, "gain_2_db", 3, -12, 24, p.gain_2_db, error) ||
                    !parameter_value(stage, "bass_db", 0, -12, 12, p.bass_db, error) ||
                    !parameter_value(stage, "treble_db", 0, -12, 12, p.treble_db, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12, p.level_db, error))
                    return nullptr;
                effect = std::make_unique<PortaPreamp>(sample_rate_hz, p);
            } else if (stage.effect_id == "vibe") {
                VibeParameters p;
                float stage_count, mode, division;
                if (!parameter_value(stage, "rate_hz", 1.5, 0.1, 10, p.rate_hz, error) ||
                    !parameter_value(stage, "depth", 0.7, 0, 1, p.depth, error) ||
                    !parameter_value(stage, "trem", 0.2, 0, 1, p.trem, error) ||
                    !parameter_value(stage, "stages", 2, 1, 2, stage_count, error) ||
                    !parameter_value(stage, "spread", 0.5, 0, 1, p.spread, error) ||
                    !parameter_value(stage, "level", 1, 0, 2, p.level, error) ||
                    !parameter_value(stage, "rate_mode", 0, 0, 1, mode, error) ||
                    !parameter_value(stage, "note_division", 4, 0, 11, division, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 20, 300, p.tempo_bpm, error))
                    return nullptr;
                p.stages = static_cast<std::uint8_t>(stage_count);
                p.rate_mode = mode == 0 ? VibeRateMode::Free : VibeRateMode::TempoNote;
                p.note_division = static_cast<VibeNoteDivision>(static_cast<unsigned>(division));
                effect = std::make_unique<Vibe>(sample_rate_hz, channels, p);
            } else if (stage.effect_id == "dual-engine-distortion") {
                DualEngineDistortionParameters p;
                float mode, boost;
                if (!parameter_value(stage, "gain_a", 0.25, 0, 1, p.gain_a, error) ||
                    !parameter_value(stage, "tone_a", 0.7, 0, 1, p.tone_a, error) ||
                    !parameter_value(stage, "gain_b", 0.6, 0, 1, p.gain_b, error) ||
                    !parameter_value(stage, "tone_b", 0.5, 0, 1, p.tone_b, error) ||
                    !parameter_value(stage, "blend", 0.5, 0, 1, p.blend, error) ||
                    !parameter_value(stage, "mode", 0, 0, 1, mode, error) ||
                    !parameter_value(stage, "bass_boost", 0, 0, 1, boost, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12, p.level_db, error))
                    return nullptr;
                p.mode = mode == 0 ? DualEngineDistortionMode::Blend : DualEngineDistortionMode::Series;
                p.bass_boost = boost != 0;
                effect = std::make_unique<DualEngineDistortion>(sample_rate_hz, p);
            } else if (stage.effect_id == "de-esser") {
                effects::DeEsserParameters p;
                if (!parameter_value(stage, "detector_frequency_hz", 6500, 1500, 12000, p.detector_frequency_hz, error) ||
                    !parameter_value(stage, "detector_q", 1.5, 0.5, 8, p.detector_q, error) ||
                    !parameter_value(stage, "threshold_dbfs", -30, -72, -6, p.threshold_dbfs, error) ||
                    !parameter_value(stage, "max_reduction_db", 12, 0, 18, p.max_reduction_db, error) ||
                    !parameter_value(stage, "attack_ms", 2, 0, 50, p.attack_ms, error) ||
                    !parameter_value(stage, "release_ms", 80, 5, 500, p.release_ms, error))
                    return nullptr;
                effect = std::make_unique<effects::DeEsser>(sample_rate_hz, channels, p);
            } else if (stage.effect_id == "megatap-delay") {
                MegatapDelayParameters p;
                float taps, amplitude, pan, feedback_tap, input_select, envelope, global;
                if (!parameter_value(stage, "delay_time_ms", 1000, 1, 4000, p.delay_time_ms, error) ||
                    !parameter_value(stage, "tap_count", 16, 1, 64, taps, error) ||
                    !parameter_value(stage, "time_alpha", 1, 0.25, 4, p.time_alpha, error) ||
                    !parameter_value(stage, "time_randomize_percent", 0, 0, 100, p.time_randomize_percent, error) ||
                    !parameter_value(stage, "amplitude_shape", 2, 0, 4, amplitude, error) ||
                    !parameter_value(stage, "amplitude_alpha", 1, 0.25, 4, p.amplitude_alpha, error) ||
                    !parameter_value(stage, "amplitude_randomize_percent", 0, 0, 100, p.amplitude_randomize_percent, error) ||
                    !parameter_value(stage, "pan_shape", 1, 0, 3, pan, error) ||
                    !parameter_value(stage, "pan_alpha_percent", 100, 0, 100, p.pan_alpha_percent, error) ||
                    !parameter_value(stage, "stereo_spread_percent", 0, -100, 100, p.stereo_spread_percent, error) ||
                    !parameter_value(stage, "predelay_ms", 0, 0, 1000, p.predelay_ms, error) ||
                    !parameter_value(stage, "feedback", 0, 0, 0.95, p.feedback, error) ||
                    !parameter_value(stage, "feedback_tap", 16, 1, 64, feedback_tap, error) ||
                    !parameter_value(stage, "low_cut_hz", 20, 0, 12000, p.low_cut_hz, error) ||
                    !parameter_value(stage, "high_cut_hz", 20000, 20, 20000, p.high_cut_hz, error) ||
                    !parameter_value(stage, "diffusion_mix", 0, 0, 1, p.diffusion_mix, error) ||
                    !parameter_value(stage, "diffusion_time_ms", 10, 0.1, 10, p.diffusion_time_ms, error) ||
                    !parameter_value(stage, "diffusion_lfo_rate_hz", 0.5, 0.05, 5, p.diffusion_lfo_rate_hz, error) ||
                    !parameter_value(stage, "diffusion_lfo_depth_ms", 0, 0, 2, p.diffusion_lfo_depth_ms, error) ||
                    !parameter_value(stage, "envelope_threshold_db", -70, -90, 0, p.envelope_threshold_db, error) ||
                    !parameter_value(stage, "envelope_attack_ms", 400, 1, 5000, p.envelope_attack_ms, error) ||
                    !parameter_value(stage, "envelope_release_ms", 15, 1, 5000, p.envelope_release_ms, error) ||
                    !parameter_value(stage, "input_gain_db", 0, -24, 24, p.input_gain_db, error) ||
                    !parameter_value(stage, "mix", 0.25, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12, p.level_db, error) ||
                    !parameter_value(stage, "input_select", 0, 0, 2, input_select, error) ||
                    !parameter_value(stage, "envelope_enabled", 0, 0, 1, envelope, error) ||
                    !parameter_value(stage, "global_mix_enabled", 0, 0, 1, global, error) ||
                    !parameter_value(stage, "global_mix_offset", 0, -0.5, 0.5, p.global_mix_offset, error))
                    return nullptr;
                p.tap_count = static_cast<std::uint8_t>(taps);
                p.amplitude_shape = static_cast<MegatapAmplitudeShape>(static_cast<unsigned>(amplitude));
                p.pan_shape = static_cast<MegatapPanShape>(static_cast<unsigned>(pan));
                p.feedback_tap = static_cast<std::uint8_t>(feedback_tap);
                p.input_select = static_cast<MegatapInputSelect>(static_cast<unsigned>(input_select));
                p.envelope_enabled = envelope != 0;
                p.global_mix_enabled = global != 0;
                auto delay = std::make_unique<MegatapDelay>(sample_rate_hz, p.delay_time_ms + p.predelay_ms, p);
                if (stage.enabled && p.mix + (p.global_mix_enabled ? p.global_mix_offset : 0.0F) > 0)
                    graph->enabled_delay_tail_lead_frames += delay->tap_delay_samples(p.tap_count - 1U);
                effect = std::move(delay);
            } else if (stage.effect_id == "auto-pan") {
                AutoPanParameters p;
                float waveform, sync, division;
                if (!parameter_value(stage, "rate_hz", 0.5, 0.05, 20, p.rate_hz, error) ||
                    !parameter_value(stage, "depth", 0.75, 0, 1, p.depth, error) ||
                    !parameter_value(stage, "waveform", 1, 0, 2, waveform, error) ||
                    !parameter_value(stage, "tempo_sync", 0, 0, 1, sync, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 30, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "division", 5, 1, 15, division, error))
                    return nullptr;
                p.waveform = static_cast<AutoPanWaveform>(static_cast<unsigned>(waveform));
                p.tempo_sync = sync != 0;
                p.division = static_cast<AutoPanDivision>(static_cast<unsigned>(division));
                effect = std::make_unique<AutoPan>(sample_rate_hz, p);
            } else if (stage.effect_id == "rhythm-tap-delay") {
                RhythmTapDelayParameters p;
                auto& c = p.common;
                float taps, quantize, shape, mono, global, bypass;
                if (!parameter_value(stage, "tap_count", 4, 1, 10, taps, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 20, 300, c.tempo_bpm, error) ||
                    !parameter_value(stage, "quantize", 0, 0, 15, quantize, error) ||
                    !parameter_value(stage, "feedback_percent", 25, 0, 95, p.feedback_percent, error) ||
                    !parameter_value(stage, "decay_percent", 0, 0, 100, c.decay_percent, error) ||
                    !parameter_value(stage, "spread_percent", 50, 0, 100, c.spread_percent, error) ||
                    !parameter_value(stage, "pan_shape", 1, 0, 3, shape, error) ||
                    !parameter_value(stage, "pan_alpha_percent", 100, 0, 100, c.pan_alpha_percent, error) ||
                    !parameter_value(stage, "low_cut_hz", 0, 0, 5000, c.low_cut_hz, error) ||
                    !parameter_value(stage, "high_cut_hz", 20000, 1000, 20000, c.high_cut_hz, error) ||
                    !parameter_value(stage, "mix", 0.25, 0, 1, c.mix, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12, c.level_db, error) ||
                    !parameter_value(stage, "mono", 0, 0, 1, mono, error) ||
                    !parameter_value(stage, "input_gain_db", 0, -24, 12, p.input_gain_db, error) ||
                    !parameter_value(stage, "global_mix_enabled", 0, 0, 1, global, error) ||
                    !parameter_value(stage, "global_mix_offset", 0, -50, 50, c.global_mix_offset, error) ||
                    !parameter_value(stage, "balance_percent", 0, -100, 100, p.balance_percent, error) ||
                    !parameter_value(stage, "bypass_mode", 0, 0, 1, bypass, error))
                    return nullptr;
                c.tap_count = static_cast<std::uint8_t>(taps);
                c.pan_shape = static_cast<TenTapPanShape>(static_cast<unsigned>(shape));
                c.mono = mono != 0;
                c.global_mix_enabled = global != 0;
                p.quantize = static_cast<TenTapDivision>(static_cast<unsigned>(quantize));
                p.bypass_mode = bypass ? RhythmTapBypassMode::mute_fx_in : RhythmTapBypassMode::thru;
                for (std::size_t i = 0; i < p.tap_time_values.size(); ++i) {
                    const auto key = std::to_string(i + 1);
                    if (!parameter_value(stage, "interval_" + key, 1, 1, quantize ? 16 : 2000,
                                         p.tap_time_values[i], error) ||
                        !parameter_value(stage, "tap_" + key + "_db", 0, -80, 20, c.tap_level_db[i], error))
                        return nullptr;
                }
                auto delay = std::make_unique<RhythmTapDelay>(sample_rate_hz, channels, p);
                if (stage.enabled && delay->effective_mix() > 0) {
                    const auto last = c.tap_count - 1U;
                    graph->enabled_delay_tail_lead_frames += std::max(
                        delay->tap_delay_samples(last, 0), delay->tap_delay_samples(last, 1));
                }
                effect = std::move(delay);
            } else if (stage.effect_id == "plex-delay") {
                PlexDelayParameters p;
                float pitch_mode, bypass_mode, active_lines, input_select;
                float master_level, master_pan, diffusion, input_diffusion_mix;
                float stack_mode, master_pitch, master_detune, pitch_direction;
                float mix, global_mix, kill_dry, balance, wet_filter_type;
                float filter_lfo_enabled, filter_lfo_type, delay_lfo_enabled;
                float delay_lfo_sync, delay_lfo_division, envelope_enabled;
                float stereo_spread;
                if (!parameter_value(stage, "pitch_mode", 0, 0, 2, pitch_mode, error) ||
                    !parameter_value(stage, "bypass_mode", 1, 0, 1, bypass_mode, error) ||
                    !parameter_value(stage, "pitch_granule_length_ms", 5.333, 1, 20,
                                     p.pitch_granule_length_ms, error) ||
                    !parameter_value(stage, "active_lines", 8, 1, 8, active_lines, error) ||
                    !parameter_value(stage, "input_select", 0, 0, 2, input_select, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 20, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "master_time", 1, 0.25, 4, p.master_time, error) ||
                    !parameter_value(stage, "master_level_percent", 100, 0, 200, master_level, error) ||
                    !parameter_value(stage, "master_pan_percent", 100, 0, 200, master_pan, error) ||
                    !parameter_value(stage, "decay_seconds", 3, 0.1, 30, p.decay_seconds, error) ||
                    !parameter_value(stage, "diffusion_percent", 50, 0, 100, diffusion, error) ||
                    !parameter_value(stage, "input_diffusion_mix_percent", 0, 0, 100,
                                     input_diffusion_mix, error) ||
                    !parameter_value(stage, "input_diffusion_time_ms", 10, 0.1, 50,
                                     p.input_diffusion_time_ms, error) ||
                    !parameter_value(stage, "low_cut_hz", 20, 0, 5000, p.low_cut_hz, error) ||
                    !parameter_value(stage, "high_cut_hz", 20000, 1000, 20000, p.high_cut_hz, error) ||
                    !parameter_value(stage, "pre_delay_ms", 0, 0, 600, p.pre_delay_ms, error) ||
                    !parameter_value(stage, "stack_mode", 0, 0, 2, stack_mode, error) ||
                    !parameter_value(stage, "master_pitch_percent", 100, 0, 200, master_pitch, error) ||
                    !parameter_value(stage, "master_detune_percent", 100, 0, 200, master_detune, error) ||
                    !parameter_value(stage, "pitch_direction", 0, 0, 1, pitch_direction, error) ||
                    !parameter_value(stage, "input_gain_db", 0, -24, 24, p.input_gain_db, error) ||
                    !parameter_value(stage, "mix_percent", 25, 0, 100, mix, error) ||
                    !parameter_value(stage, "global_mix_enabled", 0, 0, 1, global_mix, error) ||
                    !parameter_value(stage, "global_mix_offset_pp", 0, -50, 50,
                                     p.global_mix_offset_percentage_points, error) ||
                    !parameter_value(stage, "kill_dry", 0, 0, 1, kill_dry, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12, p.level_db, error) ||
                    !parameter_value(stage, "balance_percent", 0, -100, 100, balance, error) ||
                    !parameter_value(stage, "wet_filter_type", 0, 0, 8, wet_filter_type, error) ||
                    !parameter_value(stage, "wet_filter_frequency_hz", 2000, 20, 20000,
                                     p.wet_filter_frequency_hz, error) ||
                    !parameter_value(stage, "wet_filter_q", 0.707, 0.25, 12,
                                     p.wet_filter_q, error) ||
                    !parameter_value(stage, "wet_filter_gain_db", 0, -18, 18,
                                     p.wet_filter_gain_db, error) ||
                    !parameter_value(stage, "filter_lfo_enabled", 0, 0, 1,
                                     filter_lfo_enabled, error) ||
                    !parameter_value(stage, "filter_lfo_type", 0, 0, 3,
                                     filter_lfo_type, error) ||
                    !parameter_value(stage, "filter_lfo_rate_hz", 0.5, 0.01, 10,
                                     p.filter_lfo_rate_hz, error) ||
                    !parameter_value(stage, "filter_mod_frequency_hz", 2000, 20, 20000,
                                     p.filter_mod_frequency_hz, error) ||
                    !parameter_value(stage, "delay_lfo_enabled", 0, 0, 1,
                                     delay_lfo_enabled, error) ||
                    !parameter_value(stage, "delay_lfo_rate_hz", 0.5, 0.05, 10,
                                     p.delay_lfo_rate_hz, error) ||
                    !parameter_value(stage, "delay_lfo_depth_ms", 0, 0, 8,
                                     p.delay_lfo_depth_ms, error) ||
                    !parameter_value(stage, "delay_lfo_tempo_sync", 0, 0, 1,
                                     delay_lfo_sync, error) ||
                    !parameter_value(stage, "delay_lfo_division", 4, 0, 13,
                                     delay_lfo_division, error) ||
                    !parameter_value(stage, "envelope_enabled", 0, 0, 1,
                                     envelope_enabled, error) ||
                    !parameter_value(stage, "envelope_threshold_db", -70, -90, 0,
                                     p.envelope_threshold_db, error) ||
                    !parameter_value(stage, "envelope_attack_ms", 400, 1, 5000,
                                     p.envelope_attack_ms, error) ||
                    !parameter_value(stage, "envelope_release_ms", 15, 1, 5000,
                                     p.envelope_release_ms, error) ||
                    !parameter_value(stage, "ducker_attenuation_db", 0, 0, 36,
                                     p.ducker_attenuation_db, error) ||
                    !parameter_value(stage, "ducker_threshold_db", -30, -90, 0,
                                     p.ducker_threshold_db, error) ||
                    !parameter_value(stage, "ducker_release_ms", 200, 1, 5000,
                                     p.ducker_release_ms, error) ||
                    !parameter_value(stage, "stereo_spread_percent", 100, -200, 200,
                                     stereo_spread, error))
                    return nullptr;
                p.active_lines = static_cast<std::uint8_t>(active_lines);
                p.bypass_mode = bypass_mode != 0
                    ? PlexDelayBypassMode::mute_fx_in : PlexDelayBypassMode::thru;
                p.input_select = static_cast<PlexDelayInputSelect>(
                    static_cast<unsigned>(input_select));
                p.master_level = master_level / 100.0F;
                p.master_pan = master_pan / 100.0F;
                p.diffusion = diffusion / 100.0F;
                p.input_diffusion_mix = input_diffusion_mix / 100.0F;
                p.stack_mode = static_cast<PlexDelayStackMode>(
                    static_cast<unsigned>(stack_mode));
                p.pitch_shift_enabled = pitch_mode != 0;
                p.master_pitch = master_pitch / 100.0F;
                p.master_detune = master_detune / 100.0F;
                p.pitch_direction = static_cast<PlexPitchDirection>(
                    static_cast<unsigned>(pitch_direction));
                p.mix = mix / 100.0F;
                p.global_mix_enabled = global_mix != 0;
                p.kill_dry = kill_dry != 0;
                p.balance = balance / 100.0F;
                p.wet_filter_type = static_cast<PlexWetFilterType>(
                    static_cast<unsigned>(wet_filter_type));
                p.filter_lfo_enabled = filter_lfo_enabled != 0;
                p.filter_lfo_type = static_cast<PlexFilterLfoType>(
                    static_cast<unsigned>(filter_lfo_type));
                p.delay_lfo_enabled = delay_lfo_enabled != 0;
                p.delay_lfo_tempo_sync = delay_lfo_sync != 0;
                p.delay_lfo_division = static_cast<DelayDivision>(
                    static_cast<unsigned>(delay_lfo_division));
                p.envelope_enabled = envelope_enabled != 0;
                p.stereo_spread = stereo_spread / 100.0F;
                constexpr std::array<double, 8U> default_times{
                    45, 70, 110, 150, 220, 300, 450, 600};
                constexpr std::array<double, 8U> default_divisions{
                    9, 8, 7, 6, 4, 3, 2, 0};
                constexpr std::array<double, 8U> default_pans{
                    -85, -60, -35, -10, 10, 35, 60, 85};
                constexpr std::array<double, 8U> default_detunes{
                    -2, 2, -4, 4, -6, 6, -8, 8};
                for (std::size_t i = 0; i < plex_delay_line_count; ++i) {
                    const auto line = "line_" + std::to_string(i + 1U);
                    float time_mode, division, level, pan, shift, detune;
                    if (!parameter_value(stage, line + "_time_ms", default_times[i],
                                         1, 2000, p.time_ms[i], error) ||
                        !parameter_value(stage, line + "_time_mode", 0, 0, 1,
                                         time_mode, error) ||
                        !parameter_value(stage, line + "_division", default_divisions[i],
                                         0, 11, division, error) ||
                        !parameter_value(stage, line + "_level_percent", 100, 0, 200,
                                         level, error) ||
                        !parameter_value(stage, line + "_pan_percent", default_pans[i],
                                         -100, 100, pan, error) ||
                        !parameter_value(stage, line + "_pitch_shift_semitones", 0,
                                         -24, 24, shift, error) ||
                        !parameter_value(stage, line + "_pitch_detune_cents",
                                         default_detunes[i], -50, 50,
                                         detune, error))
                        return nullptr;
                    p.time_mode[i] = static_cast<DelayTimeMode>(
                        static_cast<unsigned>(time_mode));
                    p.division[i] = static_cast<DelayDivision>(
                        static_cast<unsigned>(division));
                    p.line_level[i] = level / 100.0F;
                    p.line_pan[i] = pan / 100.0F;
                    p.pitch_shift_semitones[i] = shift;
                    p.pitch_detune_cents[i] = detune;
                }
                auto delay = std::make_unique<PlexDelay>(sample_rate_hz, 2000.0F, p);
                if (stage.enabled && delay->effective_mix() > 0) {
                    std::size_t maximum = delay->pre_delay_samples();
                    for (std::size_t i = 0; i < p.active_lines; ++i)
                        maximum = std::max(maximum, delay->delay_samples(i));
                    graph->enabled_delay_tail_lead_frames += maximum;
                }
                effect = std::move(delay);
            } else if (stage.effect_id == "ten-tap-delay") {
                TenTapDelayParameters p;
                float taps, division, shape, mono, global;
                if (!parameter_value(stage, "tap_count", 4, 1, 10, taps, error) ||
                    !parameter_value(stage, "delay_time_ms", 220, 1, 2000, p.delay_time_ms, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 20, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "division", 0, 0, 15, division, error) ||
                    !parameter_value(stage, "decay_percent", 30, 0, 100, p.decay_percent, error) ||
                    !parameter_value(stage, "shuffle_percent", 0, 0, 100, p.shuffle_percent, error) ||
                    !parameter_value(stage, "spread_percent", 50, 0, 100, p.spread_percent, error) ||
                    !parameter_value(stage, "ratio_percent", 100, 50, 200, p.ratio_percent, error) ||
                    !parameter_value(stage, "pan_shape", 1, 0, 3, shape, error) ||
                    !parameter_value(stage, "pan_alpha_percent", 100, 0, 100, p.pan_alpha_percent, error) ||
                    !parameter_value(stage, "low_cut_hz", 0, 0, 5000, p.low_cut_hz, error) ||
                    !parameter_value(stage, "high_cut_hz", 20000, 1000, 20000, p.high_cut_hz, error) ||
                    !parameter_value(stage, "mix", 0.25, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12, p.level_db, error) ||
                    !parameter_value(stage, "mono", 0, 0, 1, mono, error) ||
                    !parameter_value(stage, "global_mix_enabled", 0, 0, 1, global, error) ||
                    !parameter_value(stage, "global_mix_offset", 0, -50, 50, p.global_mix_offset, error))
                    return nullptr;
                p.tap_count = static_cast<std::uint8_t>(taps);
                p.division = static_cast<TenTapDivision>(static_cast<unsigned>(division));
                p.pan_shape = static_cast<TenTapPanShape>(static_cast<unsigned>(shape));
                p.mono = mono != 0;
                p.global_mix_enabled = global != 0;
                for (std::size_t i = 0; i < p.tap_level_db.size(); ++i) {
                    if (!parameter_value(stage, "tap_" + std::to_string(i + 1) + "_db",
                                         0, -80, 20, p.tap_level_db[i], error))
                        return nullptr;
                }
                auto delay = std::make_unique<TenTapDelay>(sample_rate_hz, channels, 2000, p);
                if (stage.enabled && delay->effective_mix() > 0) {
                    const auto last = p.tap_count - 1U;
                    graph->enabled_delay_tail_lead_frames += std::max(
                        delay->tap_delay_samples(last, 0), delay->tap_delay_samples(last, 1));
                }
                effect = std::move(delay);
            } else if (stage.effect_id == "shuffling-looper") {
                effects::ShufflingLooperParameters p;
                float slices, length, first, second, quantize;
                if (!parameter_value(stage, "slices", 8, 2, 16, slices, error) ||
                    !parameter_value(stage, "sequence_length", 8, 1, 32, length, error) ||
                    !parameter_value(stage, "shuffle", 0.5, 0, 1, p.shuffle, error) ||
                    !parameter_value(stage, "pitch_probability", 0, 0, 1, p.pitch_probability, error) ||
                    !parameter_value(stage, "reverse_probability", 0, 0, 1, p.reverse_probability, error) ||
                    !parameter_value(stage, "repeat_probability", 0, 0, 1, p.repeat_probability, error) ||
                    !parameter_value(stage, "smoothing", 0, 0, 1, p.smoothing, error) ||
                    !parameter_value(stage, "sequence_drift", 0, 0, 1, p.sequence_drift, error) ||
                    !parameter_value(stage, "playback", 0.7, 0, 1, p.playback, error) ||
                    !parameter_value(stage, "low_cut_hz", 0, 0, 20000, p.low_cut_hz, error) ||
                    !parameter_value(stage, "high_cut_hz", 0, 0, 20000, p.high_cut_hz, error) ||
                    !parameter_value(stage, "interval1_semitones", -12, -12, 12, first, error) ||
                    !parameter_value(stage, "interval2_semitones", 12, -12, 12, second, error) ||
                    !parameter_value(stage, "quantize_recording", 0, 0, 1, quantize, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 40, 300, p.tempo_bpm, error))
                    return nullptr;
                p.slices = static_cast<std::uint8_t>(slices);
                p.sequence_length = static_cast<std::uint8_t>(length);
                p.interval1_semitones = static_cast<std::int8_t>(first);
                p.interval2_semitones = static_cast<std::int8_t>(second);
                p.quantize_recording = quantize != 0;
                auto loop = std::make_unique<effects::ShufflingLooper>(sample_rate_hz, channels);
                loop->configure(p);
                if (stage.enabled) graph->shuffle = loop.get();
                effect = std::move(loop);
            } else if (stage.effect_id == "auto-swell-delay") {
                AutoSwellDelayParameters p;
                float mode, division, taper, dry, spillover;
                if (!parameter_value(stage, "time_ms", 350, 1, 2000, p.time_ms, error) ||
                    !parameter_value(stage, "feedback", 0.25, 0, 0.95, p.feedback, error) ||
                    !parameter_value(stage, "mix", 0.25, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "time_mode", 0, 0, 1, mode, error) ||
                    !parameter_value(stage, "tap_division", 4, 0, 11, division, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 20, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "swell_ms", 300, 1, 5000, p.swell_ms, error) ||
                    !parameter_value(stage, "mod", 0.15, 0, 1, p.mod, error) ||
                    !parameter_value(stage, "tone", 0.7, 0, 1, p.tone, error) ||
                    !parameter_value(stage, "sense_db", -36, -72, 0, p.sense_db, error) ||
                    !parameter_value(stage, "taper", 1, 0, 2, taper, error) ||
                    !parameter_value(stage, "dry", 0, 0, 1, dry, error) ||
                    !parameter_value(stage, "spillover", 0, 0, 1, spillover, error))
                    return nullptr;
                p.time_mode = mode == 0 ? DelayTimeMode::milliseconds : DelayTimeMode::tempo_sync;
                p.tap_division = static_cast<DelayDivision>(static_cast<unsigned>(division));
                p.taper = static_cast<AutoSwellDelayTaper>(static_cast<unsigned>(taper));
                p.dry = dry != 0;
                p.spillover = spillover != 0;
                const float capacity = p.time_mode == DelayTimeMode::milliseconds ? p.time_ms : 2000.0F;
                auto delay = std::make_unique<AutoSwellDelay>(sample_rate_hz, channels, capacity, p);
                if (stage.enabled && p.mix > 0) {
                    graph->enabled_delay_tail_lead_frames += static_cast<std::size_t>(
                        std::ceil(static_cast<double>(sample_rate_hz) * (delay->effective_time_ms() + 2) / 1000.0));
                }
                effect = std::move(delay);
            } else if (stage.effect_id == "harmonic-tremolo") {
                HarmonicTremoloParameters p;
                float waveform, sync, division, stereo, mode;
                if (!parameter_value(stage, "rate_hz", 3, 0.05, 20, p.rate_hz, error) ||
                    !parameter_value(stage, "depth", 0.65, 0, 1, p.depth, error) ||
                    !parameter_value(stage, "crossover_hz", 700, 80, 8000, p.crossover_hz, error) ||
                    !parameter_value(stage, "waveform", 0, 0, 2, waveform, error) ||
                    !parameter_value(stage, "tempo_sync", 0, 0, 1, sync, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 30, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "division_index", 4, 0, 8, division, error) ||
                    !parameter_value(stage, "stereo_alternation", 1, 0, 1, stereo, error) ||
                    !parameter_value(stage, "smoothing_ms", 10, 0, 1000, p.smoothing_ms, error) ||
                    !parameter_value(stage, "mode", 0, 0, 1, mode, error))
                    return nullptr;
                p.waveform = static_cast<HarmonicTremoloWaveform>(static_cast<unsigned>(waveform));
                p.tempo_sync = sync != 0;
                p.beats_per_cycle = std::ldexp(1.0F, static_cast<int>(division) - 4);
                p.stereo_alternation = stereo != 0;
                p.mode = mode == 0 ? HarmonicTremoloMode::SixG4 : HarmonicTremoloMode::SixG4A;
                effect = std::make_unique<HarmonicTremolo>(sample_rate_hz, p);
            } else if (stage.effect_id == "resonant-delay") {
                ResonantDelayParameters p;
                if (!parameter_value(stage, "time_ms", 350, 1, 2000, p.time_ms, error) ||
                    !parameter_value(stage, "feedback", 0.35, 0, 0.95, p.feedback, error) ||
                    !parameter_value(stage, "center_hz", 800, 50, 8000, p.center_hz, error) ||
                    !parameter_value(stage, "resonance_q", 2, 0.5, 12, p.resonance_q, error) ||
                    !parameter_value(stage, "mix", 0.25, 0, 1, p.mix, error)) return nullptr;
                // Each scene gets a prepared ring sized for its own delay.
                if (stage.enabled && p.mix > 0) {
                    graph->enabled_delay_tail_lead_frames += static_cast<std::size_t>(
                        std::ceil(static_cast<double>(sample_rate_hz) * p.time_ms / 1000.0));
                }
                effect = std::make_unique<ResonantDelay>(sample_rate_hz, channels, p.time_ms, p);
            } else if (stage.effect_id == "enhancer") {
                EnhancerParameters p;
                float mode, phase, wobble, crossover, diffuse;
                if (!parameter_value(stage, "mode", 0, 0, 3, mode, error) ||
                    !parameter_value(stage, "width", 1, 0, 2, p.width, error) ||
                    !parameter_value(stage, "depth", 0.25, 0, 1, p.depth, error) ||
                    !parameter_value(stage, "low_cut_hz", 120, 20, 2000, p.low_cut_hz, error) ||
                    !parameter_value(stage, "high_cut_hz", 12000, 200, 20000, p.high_cut_hz, error) ||
                    !parameter_value(stage, "classic_delay_ms", 7, 0, 20, p.classic_delay_ms, error) ||
                    !parameter_value(stage, "phase_invert", 0, 0, 3, phase, error) ||
                    !parameter_value(stage, "pan_left", 0, 0, 1, p.pan_left, error) ||
                    !parameter_value(stage, "pan_right", 1, 0, 1, p.pan_right, error) ||
                    !parameter_value(stage, "balance", 0, -1, 1, p.balance, error) ||
                    !parameter_value(stage, "mix", 1, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "adt_spread_offset_ms", 15, -24, 24, p.adt_spread_offset_ms, error) ||
                    !parameter_value(stage, "adt_spread_wobble_percent", 25, 0, 100, p.adt_spread_wobble_percent, error) ||
                    !parameter_value(stage, "adt_spread_crossover_hz", 130, 32.5, 520, p.adt_spread_crossover_hz, error) ||
                    !parameter_value(stage, "adt_spread_wobble_enabled", 1, 0, 1, wobble, error) ||
                    !parameter_value(stage, "adt_spread_crossover_enabled", 1, 0, 1, crossover, error) ||
                    !parameter_value(stage, "adt_spread_diffuse_enabled", 1, 0, 1, diffuse, error))
                    return nullptr;
                p.mode = static_cast<EnhancerMode>(static_cast<unsigned>(mode));
                p.phase_invert = static_cast<EnhancerPhaseInvert>(static_cast<unsigned>(phase));
                p.adt_spread_wobble_enabled = wobble != 0;
                p.adt_spread_crossover_enabled = crossover != 0;
                p.adt_spread_diffuse_enabled = diffuse != 0;
                effect = std::make_unique<Enhancer>(sample_rate_hz, channels, p);
            } else if (stage.effect_id == "phrase-looper") {
                float reverse, speed, overdub, doubler, playback, high, low, threshold;
                float quantize, bpm, subdivision, sync, changes;
                if (!parameter_value(stage, "reverse", 0, 0, 1, reverse, error) ||
                    !parameter_value(stage, "speed", 0, 0, 2, speed, error) ||
                    !parameter_value(stage, "overdub", 1, 0, 1, overdub, error) ||
                    !parameter_value(stage, "doubler_db", 0, -50, 0, doubler, error) ||
                    !parameter_value(stage, "playback_db", 0, -50, 0, playback, error) ||
                    !parameter_value(stage, "high_pass_hz", 0, 0, 20000, high, error) ||
                    !parameter_value(stage, "low_pass_hz", 0, 0, 20000, low, error) ||
                    !parameter_value(stage, "threshold_db", -36, -90, 0, threshold, error) ||
                    !parameter_value(stage, "quantize", 0, 0, 1, quantize, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 40, 300, bpm, error) ||
                    !parameter_value(stage, "subdivision", 0, 0, 4, subdivision, error) ||
                    !parameter_value(stage, "speed_sync", 0, 0, 1, sync, error) ||
                    !parameter_value(stage, "quantize_speed", 0, 0, 1, changes, error))
                    return nullptr;
                auto loop = std::make_unique<Looper>(channels);
                loop->set_quantization_sample_rate(sample_rate_hz);
                loop->set_quantization_bpm(bpm);
                loop->set_quantization_subdivision(static_cast<effects::LoopBeatSubdivision>(
                    static_cast<unsigned>(subdivision)));
                loop->set_quantization_enabled(quantize != 0);
                loop->set_speed_change_tempo_sync_enabled(sync != 0);
                loop->set_speed_change_quantization_enabled(changes != 0);
                loop->set_reverse(reverse != 0);
                loop->set_playback_speed(speed == 1 ? LooperSpeed::Half :
                                         speed == 2 ? LooperSpeed::Double : LooperSpeed::Normal);
                loop->set_overdub_level(overdub);
                loop->set_doubler_level_db(doubler);
                loop->set_playback_level_db(playback);
                loop->set_low_cut_hz(high);
                loop->set_high_cut_hz(low);
                loop->set_auto_record_threshold_db(threshold);
                if (stage.enabled) graph->phrase = loop.get();
                effect = std::move(loop);
            } else if (stage.effect_id == "convolution-reverb") {
                ConvolutionReverbParameters p;
                float tails;
                if (!parameter_value(stage, "mix", 0.25, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12, p.level_db, error) ||
                    !parameter_value(stage, "high_pass_hz", 0, 0, 10000, p.high_pass_hz, error) ||
                    !parameter_value(stage, "low_pass_hz", 0, 0, 20000, p.low_pass_hz, error) ||
                    !parameter_value(stage, "tails", 0, 0, 1, tails, error))
                    return nullptr;
                p.tails = tails != 0;
                auto reverb = std::make_unique<ConvolutionReverb>(sample_rate_hz, channels, p);
                const auto ir = std::find_if(document.assets.begin(), document.assets.end(),
                    [](const auto& asset) { return asset.id == "asset.convolution"; });
                if (ir != document.assets.end()) {
                    std::filesystem::path path;
                    std::string bytes;
                    if (ir->kind != preset::AssetKind::impulse_response ||
                        !resolve_cabinet_asset_path(asset_root, *ir, path, error) ||
                        !read_bounded_cabinet_asset(path, bytes, error) ||
                        tabletfx::nam::sha256_hex(bytes) != ir->sha256) {
                        error = "Convolution IR is missing, unsafe or does not match the preset";
                        return nullptr;
                    }
                    const auto decoded = decode_convolution_ir_wav(std::as_bytes(std::span(bytes)));
                    if (!reverb->load_impulse_response(decoded.interleaved, decoded.channels, decoded.sample_rate)) {
                        error = "Convolution IR could not be prepared at this sample rate";
                        return nullptr;
                    }
                }
                effect = std::move(reverb);
            } else if (stage.effect_id == "shimmer-reverb") {
                ShimmerReverbParameters p;
                float spillover;
                if (!parameter_value(stage, "decay_seconds", 3, 0.2, 12, p.decay_seconds, error) ||
                    !parameter_value(stage, "damping_hz", 6500, 200, 18000, p.damping_hz, error) ||
                    !parameter_value(stage, "diffusion", 0.85, 0, 1, p.diffusion, error) ||
                    !parameter_value(stage, "feedback", 0.25, 0, 0.65, p.feedback, error) ||
                    !parameter_value(stage, "high_pass_hz", 80, 20, 1500, p.high_pass_hz, error) ||
                    !parameter_value(stage, "pitch_semitones", 12, 1, 12, p.pitch_semitones, error) ||
                    !parameter_value(stage, "shimmer_intensity", 1, 0, 1, p.shimmer_intensity, error) ||
                    !parameter_value(stage, "mix", 0.25, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12, p.level_db, error) ||
                    !parameter_value(stage, "spillover", 0, 0, 1, spillover, error))
                    return nullptr;
                p.spillover = spillover != 0;
                effect = std::make_unique<ShimmerReverb>(sample_rate_hz, channels, p);
            } else if (stage.effect_id == "celestial-reverb") {
                CelestialReverbParameters p;
                float spillover;
                if (!parameter_value(stage, "mix", 0.25, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "decay_seconds", 3, 0.2, 12, p.decay_seconds, error) ||
                    !parameter_value(stage, "pitch_1_semitones", 12, -12, 12,
                                     p.pitch_1_semitones, error) ||
                    !parameter_value(stage, "pitch_2_semitones", 7, -12, 12,
                                     p.pitch_2_semitones, error) ||
                    !parameter_value(stage, "pitch_decay_seconds", 2, 0.2, 12,
                                     p.pitch_decay_seconds, error) ||
                    !parameter_value(stage, "high_cut_hz", 9000, 200, 20000,
                                     p.high_cut_hz, error) ||
                    !parameter_value(stage, "blend", 0.5, 0, 1, p.blend, error) ||
                    !parameter_value(stage, "spillover", 0, 0, 1, spillover, error))
                    return nullptr;
                p.spillover = spillover != 0;
                effect = std::make_unique<CelestialReverb>(sample_rate_hz, channels, p);
            } else if (stage.effect_id == "feedback-generator") {
                effects::FeedbackGeneratorParameters p;
                float interval_type, dry_kill;
                if (!parameter_value(stage, "interval_type", 1, 0, 7, interval_type, error) ||
                    !parameter_value(stage, "feedback_gain", 0.35, 0, 1, p.feedback_gain, error) ||
                    !parameter_value(stage, "attack_ms", 15, 0, 2000, p.attack_ms, error) ||
                    !parameter_value(stage, "release_ms", 600, 0, 5000, p.release_ms, error) ||
                    !parameter_value(stage, "dry_kill", 0, 0, 1, dry_kill, error) ||
                    !parameter_value(stage, "dry_level", 1, 0, 1, p.dry_level, error) ||
                    !parameter_value(stage, "silence_threshold_db", -48, -90, 0, p.silence_threshold_db, error))
                    return nullptr;
                p.type = static_cast<effects::FeedbackGeneratorType>(static_cast<unsigned>(interval_type));
                p.dry_kill = static_cast<effects::FeedbackGeneratorDryKill>(static_cast<unsigned>(dry_kill));
                effect = std::make_unique<effects::FeedbackGenerator>(sample_rate_hz, channels, p);
            } else if (stage.effect_id == "pitch-feedback-delay") {
                PitchFeedbackDelayParameters p;
                if (!parameter_value(stage, "time_ms", 350, 40, 6000, p.time_ms, error) ||
                    !parameter_value(stage, "feedback", 0.35, 0, 0.95, p.feedback, error) ||
                    !parameter_value(stage, "mix", 0.25F, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "pitch_semitones", 7, -12, 12, p.pitch_semitones, error))
                    return nullptr;
                effect = std::make_unique<PitchFeedbackDelay>(sample_rate_hz, channels, 6000.0F, p);
            } else if (stage.effect_id == "grain-delay") {
                GrainDelayParameters p;
                float overlap;
                if (!parameter_value(stage, "time_ms", 350, 20, 2000, p.time_ms, error) ||
                    !parameter_value(stage, "feedback", 0.25, 0, 0.9, p.feedback, error) ||
                    !parameter_value(stage, "mix", 0.25, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "grain_size_ms", 80, 10, 250, p.grain_size_ms, error) ||
                    !parameter_value(stage, "overlap", 2, 1, 4, overlap, error) ||
                    !parameter_value(stage, "pitch_semitones", 0, -24, 24, p.pitch_semitones, error) ||
                    !parameter_value(stage, "spray_ms", 0, 0, 100, p.spray_ms, error))
                    return nullptr;
                p.overlap = static_cast<std::uint8_t>(overlap);
                effect = std::make_unique<GrainDelay>(sample_rate_hz, channels, p);
            } else if (stage.effect_id == "note-generator") {
                effects::NoteGeneratorParameters p;
                float voices;
                if (!parameter_value(stage, "voice_count", 3, 1, 3, voices, error) ||
                    !parameter_value(stage, "output_level", 0.6, 0, 1, p.output_level, error))
                    return nullptr;
                p.voice_count = static_cast<std::uint8_t>(voices);
                for (std::size_t i = 0; i < 3; ++i) {
                    const auto prefix = "voice_" + std::to_string(i + 1) + "_";
                    float waveform, note, octave;
                    auto& voice = p.voices[i];
                    if (!parameter_value(stage, prefix + "waveform", 0, 0, 3, waveform, error) ||
                        !parameter_value(stage, prefix + "note_number", 60, 0, 127, note, error) ||
                        !parameter_value(stage, prefix + "octave", 0, -2, 2, octave, error) ||
                        !parameter_value(stage, prefix + "level", 0, 0, 1, voice.level, error))
                        return nullptr;
                    voice.waveform = static_cast<effects::NoteGeneratorWaveform>(static_cast<unsigned>(waveform));
                    voice.note_number = static_cast<int>(note);
                    voice.octave = static_cast<int>(octave);
                }
                effect = std::make_unique<effects::NoteGenerator>(sample_rate_hz, p);
            } else if (stage.effect_id == "pitch-arpeggiator") {
                effects::PitchArpeggiatorParameters p;
                float run, key, scale, steps, repeats, step_division, amplitude_shape, pan_shape;
                if (!parameter_value(stage, "run", 1, 0, 1, run, error) ||
                    !parameter_value(stage, "mix", 1, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "output_level", 1, 0, 2, p.output_level, error) ||
                    !parameter_value(stage, "key", 0, 0, 11, key, error) ||
                    !parameter_value(stage, "scale", 0, 0, 12, scale, error) ||
                    !parameter_value(stage, "steps", 4, 1, 16, steps, error) ||
                    !parameter_value(stage, "repeats", 0, 0, 64, repeats, error) ||
                    !parameter_value(stage, "step_division", 7, 0, 13, step_division, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 30, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "free_step_ms", 250, 10, 2000, p.free_step_ms, error) ||
                    !parameter_value(stage, "amplitude_shape", 0, 0, 3, amplitude_shape, error) ||
                    !parameter_value(stage, "amplitude_alpha", 0, 0, 1, p.amplitude_alpha, error) ||
                    !parameter_value(stage, "pan_shape", 0, 0, 3, pan_shape, error) ||
                    !parameter_value(stage, "pan_alpha", 0, 0, 1, p.pan_alpha, error) ||
                    !parameter_value(stage, "trigger_threshold_dbfs", -90, -90, 0, p.trigger_threshold_dbfs, error))
                    return nullptr;
                p.run = run != 0;
                p.key = static_cast<int>(key);
                p.scale = static_cast<effects::DiatonicScale>(static_cast<unsigned>(scale));
                p.steps = static_cast<std::uint8_t>(steps);
                p.repeats = static_cast<std::uint8_t>(repeats);
                p.step_division = static_cast<effects::PitchArpeggiatorDivision>(static_cast<unsigned>(step_division));
                p.amplitude_shape = static_cast<effects::PitchArpeggiatorAmplitudeShape>(static_cast<unsigned>(amplitude_shape));
                p.pan_shape = static_cast<effects::PitchArpeggiatorPanShape>(static_cast<unsigned>(pan_shape));
                for (std::size_t i = 0; i < p.stage_shift_scale_degrees.size(); ++i) {
                    float shift;
                    if (!parameter_value(stage, "step_" + std::to_string(i + 1), 0, -24, 24, shift, error))
                        return nullptr;
                    p.stage_shift_scale_degrees[i] = static_cast<int>(shift);
                }
                auto arp = std::make_unique<effects::PitchArpeggiator>(sample_rate_hz, p);
                if (stage.enabled && active) arp->begin_live_activation();
                effect = std::move(arp);
            } else if (stage.effect_id == "diatonic-harmonizer") {
                effects::DiatonicHarmonizerConfig p;
                float pitch_interval, key, scale, tap_division, note_count;
                if (!parameter_value(stage, "mix", 0.35, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "pitch_interval", 2, -7, 14, pitch_interval, error) ||
                    !parameter_value(stage, "key", 0, 0, 11, key, error) ||
                    !parameter_value(stage, "scale", 0, 0, 13, scale, error) ||
                    !parameter_value(stage, "tone_hz", 8000, 500, 12000, p.tone_hz, error) ||
                    !parameter_value(stage, "delay_ms", 0, 0, 600, p.delay_ms, error) ||
                    !parameter_value(stage, "feedback", 0.2, 0, 0.85, p.feedback, error) ||
                    !parameter_value(stage, "tap_division", 0, 0, 8, tap_division, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 30, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "note_count", 7, 4, 8, note_count, error))
                    return nullptr;
                p.pitch_interval = static_cast<int>(pitch_interval);
                p.key = static_cast<int>(key);
                p.scale = static_cast<effects::DiatonicScale>(static_cast<unsigned>(scale));
                p.tap_division = static_cast<effects::TapDivision>(static_cast<unsigned>(tap_division));
                p.custom_scale_note_count = static_cast<std::uint8_t>(note_count);
                for (std::size_t i = 0; i < p.custom_scale_notes.size(); ++i) {
                    float note;
                    if (!parameter_value(stage, "note_" + std::to_string(i + 1), 0, 0, 11, note, error))
                        return nullptr;
                    p.custom_scale_notes[i] = static_cast<std::uint8_t>(note);
                }
                auto harmony = std::make_unique<effects::DiatonicHarmonizer>(sample_rate_hz, 14);
                harmony->configure(p);
                if (stage.enabled && active) harmony->begin_live_activation();
                effect = std::move(harmony);
            } else if (stage.effect_id == "four-band-resonator") {
                FourBandResonatorParameters p;
                float mode, chord, input_mode, bypass_mode, global_mix_enabled;
                if (!parameter_value(stage, "mode", 0, 0, 1, mode, error) ||
                    !parameter_value(stage, "chord", 0, 0, 8, chord, error) ||
                    !parameter_value(stage, "master_frequency", 1, 0.1, 10, p.master_frequency, error) ||
                    !parameter_value(stage, "chord_root_frequency_hz", 110, 50, 5000, p.chord_root_frequency_hz, error) ||
                    !parameter_value(stage, "input_mode", 0, 0, 1, input_mode, error) ||
                    !parameter_value(stage, "master_level", 1, 0, 2, p.master_level, error) ||
                    !parameter_value(stage, "master_pan", 1, -1, 1, p.master_pan, error) ||
                    !parameter_value(stage, "master_feedback", 1, 0, 1, p.master_feedback, error) ||
                    !parameter_value(stage, "master_q", 1, 0.1, 4, p.master_q, error) ||
                    !parameter_value(stage, "mix", 0.5, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "input_gain_db", 0, -24, 12, p.input_gain_db, error) ||
                    !parameter_value(stage, "bypass_mode", 0, 0, 1, bypass_mode, error) ||
                    !parameter_value(stage, "output_level_db", 0, -24, 12, p.output_level_db, error) ||
                    !parameter_value(stage, "balance_percent", 0, -100, 100, p.balance_percent, error) ||
                    !parameter_value(stage, "global_mix_enabled", 0, 0, 1, global_mix_enabled, error) ||
                    !parameter_value(stage, "global_mix_offset_pp", 0, -50, 50, p.global_mix_offset_percentage_points, error))
                    return nullptr;
                p.mode = static_cast<FourBandResonatorMode>(static_cast<unsigned>(mode));
                p.chord = static_cast<FourBandResonatorChord>(static_cast<unsigned>(chord));
                p.input_mode = static_cast<FourBandResonatorInputMode>(static_cast<unsigned>(input_mode));
                p.bypass_mode = static_cast<FourBandResonatorBypassMode>(static_cast<unsigned>(bypass_mode));
                p.global_mix_enabled = global_mix_enabled != 0;
                for (std::size_t i = 0; i < 4; ++i) {
                    const auto prefix = "band_" + std::to_string(i + 1) + "_";
                    float location;
                    if (!parameter_value(stage, prefix + "frequency_hz", p.manual_frequency_hz[i], 100, 10000, p.manual_frequency_hz[i], error) ||
                        !parameter_value(stage, prefix + "feedback", p.feedback[i], 0, 0.98, p.feedback[i], error) ||
                        !parameter_value(stage, prefix + "q", p.q[i], 0.5, 12, p.q[i], error) ||
                        !parameter_value(stage, prefix + "level", p.level[i], 0, 2, p.level[i], error) ||
                        !parameter_value(stage, prefix + "pan", p.pan[i], -1, 1, p.pan[i], error) ||
                        !parameter_value(stage, prefix + "filter_location", 1, 0, 1, location, error))
                        return nullptr;
                    p.filter_location[i] = static_cast<FourBandResonatorFilterLocation>(static_cast<unsigned>(location));
                }
                effect = std::make_unique<FourBandResonator>(sample_rate_hz, p);
            } else if (stage.effect_id == "triple-double-chorus") {
                effects::TripleDoubleChorusConfig p;
                float preset_switch, manual_switch, stereo_switch;
                if (!parameter_value(stage, "preset_switch", 0, 0, 1, preset_switch, error) ||
                    !parameter_value(stage, "manual_switch", 0, 0, 1, manual_switch, error) ||
                    !parameter_value(stage, "rate_hz", 0.8, 0.05, 8, p.rate_hz, error) ||
                    !parameter_value(stage, "left_depth_ms", 7, 0, 20, p.left_depth_ms, error) ||
                    !parameter_value(stage, "center_depth_ms", 5, 0, 20, p.center_depth_ms, error) ||
                    !parameter_value(stage, "right_depth_ms", 8, 0, 20, p.right_depth_ms, error) ||
                    !parameter_value(stage, "feedback", 0.1, -0.8, 0.8, p.feedback, error) ||
                    !parameter_value(stage, "sparkle", 0.2, 0, 1, p.sparkle, error) ||
                    !parameter_value(stage, "stereo_switch", 1, 0, 1, stereo_switch, error))
                    return nullptr;
                p.preset_switch = preset_switch != 0;
                p.manual_switch = manual_switch != 0;
                p.stereo_switch = stereo_switch != 0;
                auto chorus = std::make_unique<effects::TripleDoubleChorus>(sample_rate_hz);
                chorus->configure(p);
                chorus->reset();
                effect = std::move(chorus);
            } else if (stage.effect_id == "dimension-chorus") {
                DimensionChorusParameters p;
                float version, mode;
                if (!parameter_value(stage, "version", 0, 0, 1, version, error) ||
                    !parameter_value(stage, "mode", 0, 0, 9, mode, error) ||
                    !parameter_value(stage, "mix", 0.5, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12, p.level_db, error))
                    return nullptr;
                p.version = static_cast<DimensionChorusVersion>(static_cast<unsigned>(version));
                p.mode = static_cast<DimensionChorusMode>(static_cast<unsigned>(mode));
                effect = std::make_unique<DimensionChorus>(sample_rate_hz, channels, p);
            } else if (stage.effect_id == "formant-filter") {
                FormantFilterParameters p;
                float three_vowel_morph, start_vowel, middle_vowel, end_vowel;
                float control_source, control_lfo_waveform, bypass_mode;
                if (!parameter_value(stage, "vowel_position", 0, 0, 4, p.vowel_position, error) ||
                    !parameter_value(stage, "resonance_q", 4, 0.5, 12, p.resonance_q, error) ||
                    !parameter_value(stage, "mix", 1, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12, p.level_db, error) ||
                    !parameter_value(stage, "three_vowel_morph", 0, 0, 1, three_vowel_morph, error) ||
                    !parameter_value(stage, "start_vowel", 0, 0, 9, start_vowel, error) ||
                    !parameter_value(stage, "middle_vowel", 1, 0, 9, middle_vowel, error) ||
                    !parameter_value(stage, "end_vowel", 4, 0, 9, end_vowel, error) ||
                    !parameter_value(stage, "control_percent", 0, 0, 100, p.control_percent, error) ||
                    !parameter_value(stage, "balance_percent", 0, -100, 100, p.balance_percent, error) ||
                    !parameter_value(stage, "control_source", 0, 0, 2, control_source, error) ||
                    !parameter_value(stage, "control_lfo_waveform", 0, 0, 2, control_lfo_waveform, error) ||
                    !parameter_value(stage, "control_lfo_rate_hz", 0.5, 0.05, 8, p.control_lfo_rate_hz, error) ||
                    !parameter_value(stage, "control_lfo_min_percent", 0, 0, 100, p.control_lfo_min_percent, error) ||
                    !parameter_value(stage, "control_lfo_max_percent", 100, 0, 100, p.control_lfo_max_percent, error) ||
                    !parameter_value(stage, "bypass_mode", 0, 0, 1, bypass_mode, error) ||
                    !parameter_value(stage, "control_expression_position", 0, 0, 1, p.control_expression_position, error))
                    return nullptr;
                p.three_vowel_morph = three_vowel_morph != 0;
                p.control_lfo_enabled = control_source == 1;
                p.control_expression_enabled = control_source == 2;
                p.start_vowel = static_cast<FormantVowel>(static_cast<unsigned>(start_vowel));
                p.middle_vowel = static_cast<FormantVowel>(static_cast<unsigned>(middle_vowel));
                p.end_vowel = static_cast<FormantVowel>(static_cast<unsigned>(end_vowel));
                p.control_lfo_waveform = static_cast<FormantControlLfoWaveform>(static_cast<unsigned>(control_lfo_waveform));
                p.bypass_mode = static_cast<FormantBypassMode>(static_cast<unsigned>(bypass_mode));
                effect = std::make_unique<FormantFilter>(sample_rate_hz, p);
            } else if (stage.effect_id == "sweep-delay") {
                SweepDelayParameters p;
                float waveform, filter_type, sweep_rate_mode, sweep_tempo_division;
                if (!parameter_value(stage, "time_ms", 350, 1, 2000, p.time_ms, error) ||
                    !parameter_value(stage, "feedback", 0.25, 0, 0.95, p.feedback, error) ||
                    !parameter_value(stage, "mix", 0.25, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "start_hz", 250, 20, 18000, p.start_hz, error) ||
                    !parameter_value(stage, "stop_hz", 6000, 20, 18000, p.stop_hz, error) ||
                    !parameter_value(stage, "resonance_q", 1.2, 0.5, 12, p.resonance_q, error) ||
                    !parameter_value(stage, "rate_hz", 0.5, 0.05, 10, p.rate_hz, error) ||
                    !parameter_value(stage, "waveform", 0, 0, 2, waveform, error) ||
                    !parameter_value(stage, "phase_degrees", 90, 0, 360, p.phase_degrees, error) ||
                    !parameter_value(stage, "filter_type", 1, 0, 2, filter_type, error) ||
                    !parameter_value(stage, "sweep_rate_mode", 0, 0, 1, sweep_rate_mode, error) ||
                    !parameter_value(stage, "sweep_tempo_bpm", 120, 20, 300, p.sweep_tempo_bpm, error) ||
                    !parameter_value(stage, "sweep_tempo_division", 4, 0, 13, sweep_tempo_division, error))
                    return nullptr;
                if (std::max(p.start_hz, p.stop_hz) > sample_rate_hz * 0.45F) {
                    error = "Sweep Delay cutoff exceeds the supported range at this sample rate";
                    return nullptr;
                }
                p.waveform = static_cast<SweepDelayWaveform>(static_cast<unsigned>(waveform));
                p.filter_type = static_cast<SweepDelayFilterType>(static_cast<unsigned>(filter_type));
                p.sweep_rate_mode = static_cast<DelayTimeMode>(static_cast<unsigned>(sweep_rate_mode));
                p.sweep_tempo_division = static_cast<DelayDivision>(static_cast<unsigned>(sweep_tempo_division));
                effect = std::make_unique<SweepDelay>(sample_rate_hz, channels, 2000.0F, p);
            } else if (stage.effect_id == "filtered-delay") {
                FilteredDelayParameters p;
                float time_mode, division;
                if (!parameter_value(stage, "time_ms", 350, 1, 2000, p.time_ms, error) ||
                    !parameter_value(stage, "feedback", 0.25, 0, 0.95, p.feedback, error) ||
                    !parameter_value(stage, "mix", 0.25, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "low_cut_hz", 120, 20, 1000, p.low_cut_hz, error) ||
                    !parameter_value(stage, "high_cut_hz", 6000, 2000, 20000, p.high_cut_hz, error) ||
                    !parameter_value(stage, "time_mode", 0, 0, 1, time_mode, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 20, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "division", 4, 0, 13, division, error))
                    return nullptr;
                if (p.high_cut_hz > sample_rate_hz * 0.45F) {
                    error = "Filtered Delay high cut exceeds the supported range at this sample rate";
                    return nullptr;
                }
                p.time_mode = static_cast<DelayTimeMode>(static_cast<unsigned>(time_mode));
                p.division = static_cast<DelayDivision>(static_cast<unsigned>(division));
                effect = std::make_unique<FilteredDelay>(sample_rate_hz, channels, 2000.0F, p);
            } else if (stage.effect_id == "modulated-delay") {
                ModulatedDelayParameters p;
                float waveform;
                if (!parameter_value(stage, "time_ms", 350, 1, 2000, p.time_ms, error) ||
                    !parameter_value(stage, "feedback", 0.25, 0, 0.95, p.feedback, error) ||
                    !parameter_value(stage, "mix", 0.25, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "rate_hz", 0.8, 0.05, 10, p.rate_hz, error) ||
                    !parameter_value(stage, "depth_ms", 2, 0, 50, p.depth_ms, error) ||
                    !parameter_value(stage, "waveform", 0, 0, 3, waveform, error) ||
                    !parameter_value(stage, "stereo_spread_degrees", 180, 0, 180, p.stereo_spread_degrees, error) ||
                    !parameter_value(stage, "trigger_threshold_db", -24, -72, 0, p.trigger_threshold_db, error))
                    return nullptr;
                p.waveform = static_cast<ModulatedDelayWaveform>(static_cast<unsigned>(waveform));
                effect = std::make_unique<ModulatedDelay>(sample_rate_hz, channels, 2000.0F, p);
            } else if (stage.effect_id == "ducking-delay") {
                DuckingDelayParameters p;
                float time_mode, tap_division, spillover, modulation_mode;
                if (!parameter_value(stage, "time_ms", 350, 1, 2000, p.time_ms, error) ||
                    !parameter_value(stage, "feedback", 0.25, 0, 0.95, p.feedback, error) ||
                    !parameter_value(stage, "mix", 0.25, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "threshold_db", -30, -72, 0, p.threshold_db, error) ||
                    !parameter_value(stage, "attenuation_db", 12, 0, 60, p.attenuation_db, error) ||
                    !parameter_value(stage, "release_ms", 250, 1, 2000, p.release_ms, error) ||
                    !parameter_value(stage, "spillover", 0, 0, 1, spillover, error) ||
                    !parameter_value(stage, "time_mode", 0, 0, 1, time_mode, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 20, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "tap_division", 4, 0, 13, tap_division, error) ||
                    !parameter_value(stage, "low_cut_hz", 0, 0, 1000, p.low_cut_hz, error) ||
                    !parameter_value(stage, "high_cut_hz", 0, 0, 20000, p.high_cut_hz, error) ||
                    !parameter_value(stage, "mod_rate_hz", 0.8, 0.05, 10, p.mod_rate_hz, error) ||
                    !parameter_value(stage, "mod_depth_ms", 0, 0, 50, p.mod_depth_ms, error) ||
                    !parameter_value(stage, "modulation_mode", 0, 0, 3, modulation_mode, error))
                    return nullptr;
                if (p.high_cut_hz > sample_rate_hz * 0.45F) {
                    error = "Ducking Delay high cut exceeds the supported range at this sample rate";
                    return nullptr;
                }
                p.time_mode = static_cast<DuckingDelayTimeMode>(static_cast<unsigned>(time_mode));
                p.tap_division = static_cast<DuckingDelayTapDivision>(static_cast<unsigned>(tap_division));
                p.modulation_mode = static_cast<DuckingDelayModulationMode>(static_cast<unsigned>(modulation_mode));
                p.spillover = spillover != 0;
                effect = std::make_unique<DuckingDelay>(sample_rate_hz, channels, 2000.0F, p);
            } else if (stage.effect_id == "reverse-delay") {
                ReverseDelayParameters p;
                float time_mode, division, spillover, run;
                if (!parameter_value(stage, "time_ms", 350, 1, 2000, p.time_ms, error) ||
                    !parameter_value(stage, "feedback", 0.25, 0, 0.95, p.feedback, error) ||
                    !parameter_value(stage, "mix", 0.35, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "crossfade_ms", 10, 0, 50, p.crossfade_ms, error) ||
                    !parameter_value(stage, "time_mode", 0, 0, 1, time_mode, error) ||
                    !parameter_value(stage, "division", 4, 0, 11, division, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 20, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "low_cut_hz", 0, 0, 1000, p.low_cut_hz, error) ||
                    !parameter_value(stage, "high_cut_hz", 0, 0, 20000, p.high_cut_hz, error) ||
                    !parameter_value(stage, "forward_level", 0, 0, 1, p.forward_level, error) ||
                    !parameter_value(stage, "spillover", 0, 0, 1, spillover, error) ||
                    !parameter_value(stage, "run", 1, 0, 1, run, error))
                    return nullptr;
                if (p.high_cut_hz > sample_rate_hz * 0.45F) {
                    error = "Reverse Delay high cut exceeds the supported range at this sample rate";
                    return nullptr;
                }
                p.time_mode = static_cast<DelayTimeMode>(static_cast<unsigned>(time_mode));
                p.division = static_cast<DelayDivision>(static_cast<unsigned>(division));
                p.spillover = spillover != 0;
                auto reverse = std::make_unique<ReverseDelay>(sample_rate_hz, channels, 2000.0F, p);
                reverse->set_running(run != 0);
                effect = std::move(reverse);
            } else if (stage.effect_id == "step-filter") {
                StepFilterParameters p;
                float sync, division, mode;
                if (!parameter_value(stage, "tempo_sync", 1, 0, 1, sync, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 30, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "division", 8, 0, 12, division, error) ||
                    !parameter_value(stage, "rate_hz", 8, 0.05, 60, p.rate_hz, error) ||
                    !parameter_value(stage, "mode", 0, 0, 3, mode, error) ||
                    !parameter_value(stage, "minimum_cutoff_hz", 120, 20, 18000, p.minimum_cutoff_hz, error) ||
                    !parameter_value(stage, "maximum_cutoff_hz", 6000, 20, 18000, p.maximum_cutoff_hz, error) ||
                    !parameter_value(stage, "resonance_q", 0.707, 0.5, 12, p.resonance_q, error) ||
                    !parameter_value(stage, "depth", 1, 0, 1, p.depth, error) ||
                    !parameter_value(stage, "shape", 0.15, 0, 1, p.shape, error) ||
                    !parameter_value(stage, "smoothing_ms", 4, 0, 100, p.smoothing_ms, error) ||
                    !parameter_value(stage, "mix", 1, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "phase", 0, 0, 1, p.phase, error))
                    return nullptr;
                if (p.maximum_cutoff_hz > sample_rate_hz * 0.40F) {
                    error = "Step Filter cutoff exceeds the supported range at this sample rate";
                    return nullptr;
                }
                p.tempo_sync = sync != 0;
                p.division = static_cast<RhythmicDivision>(static_cast<unsigned>(division));
                p.mode = static_cast<StepFilterMode>(static_cast<unsigned>(mode));
                for (std::size_t i = 0; i < p.steps.size(); ++i)
                    if (!parameter_value(stage, "step_" + std::to_string(i + 1), p.steps[i],
                                         0, 1, p.steps[i], error))
                        return nullptr;
                effect = std::make_unique<StepFilter>(sample_rate_hz, p);
            } else if (stage.effect_id == "rhythmic-slicer") {
                RhythmicSlicerParameters p;
                float sync, division;
                if (!parameter_value(stage, "tempo_sync", 1, 0, 1, sync, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 30, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "division", 8, 0, 12, division, error) ||
                    !parameter_value(stage, "rate_hz", 8, 0.05, 60, p.rate_hz, error) ||
                    !parameter_value(stage, "depth", 1, 0, 1, p.depth, error) ||
                    !parameter_value(stage, "shape", 0.15, 0, 1, p.shape, error) ||
                    !parameter_value(stage, "attack_ms", 1, 0, 100, p.attack_ms, error) ||
                    !parameter_value(stage, "release_ms", 1, 0, 100, p.release_ms, error) ||
                    !parameter_value(stage, "phase", 0, 0, 1, p.phase, error))
                    return nullptr;
                p.tempo_sync = sync != 0;
                p.division = static_cast<RhythmicDivision>(static_cast<unsigned>(division));
                for (std::size_t i = 0; i < p.steps.size(); ++i)
                    if (!parameter_value(stage, "step_" + std::to_string(i + 1), p.steps[i],
                                         0, 1, p.steps[i], error))
                        return nullptr;
                effect = std::make_unique<RhythmicSlicer>(sample_rate_hz, p);
            } else if (stage.effect_id == "ring-mod") {
                RingModulatorParameters p;
                float type, tracking, mode;
                if (!parameter_value(stage, "type", 0, 0, 2, type, error) ||
                    !parameter_value(stage, "frequency_hz", 440, 2, 2000, p.frequency_hz, error) ||
                    !parameter_value(stage, "frequency_multiplier", 1, 0.25, 4, p.frequency_multiplier, error) ||
                    !parameter_value(stage, "high_cut_hz", 20000, 20, 20000, p.high_cut_hz, error) ||
                    !parameter_value(stage, "mix", 1, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "pitch_tracking", 0, 0, 1, tracking, error) ||
                    !parameter_value(stage, "tracking_mode", 0, 0, 1, mode, error))
                    return nullptr;
                p.type = static_cast<RingModulatorType>(static_cast<unsigned>(type));
                p.pitch_tracking = tracking != 0;
                p.tracking_mode = mode != 0 ? RingModulatorTrackingMode::bass : RingModulatorTrackingMode::guitar;
                effect = std::make_unique<RingModulator>(sample_rate_hz, channels, p);
            } else if (stage.effect_id == "rotary-speaker") {
                RotarySpeakerParameters p;
                float sync, speed, input;
                if (!parameter_value(stage, "rate_hz", 6, 0.1, 10, p.rate_hz, error) ||
                    !parameter_value(stage, "tempo_sync", 0, 0, 1, sync, error) ||
                    !parameter_value(stage, "tempo_bpm", 120, 20, 300, p.tempo_bpm, error) ||
                    !parameter_value(stage, "beats_per_rotation", 1, 0.125, 8, p.beats_per_rotation, error) ||
                    !parameter_value(stage, "speed", 0, 0, 1, speed, error) ||
                    !parameter_value(stage, "slow_speed_multiplier", 0.12, 0.02, 0.5, p.slow_speed_multiplier, error) ||
                    !parameter_value(stage, "drive", 0, 0, 1, p.drive, error) ||
                    !parameter_value(stage, "hi_depth", 0.75, 0, 1, p.hi_depth, error) ||
                    !parameter_value(stage, "high_level", 1, 0, 2, p.high_level, error) ||
                    !parameter_value(stage, "low_depth", 0.55, 0, 1, p.low_depth, error) ||
                    !parameter_value(stage, "rotor_length", 0.5, 0, 1, p.rotor_length, error) ||
                    !parameter_value(stage, "low_rate_multi", 0.72, 0, 1, p.low_rate_multi, error) ||
                    !parameter_value(stage, "low_time_constant_ms", 800, 10, 5000, p.low_time_constant_ms, error) ||
                    !parameter_value(stage, "hi_time_constant_ms", 450, 10, 5000, p.hi_time_constant_ms, error) ||
                    !parameter_value(stage, "low_mic_spacing", 0, 0, 1, p.low_mic_spacing, error) ||
                    !parameter_value(stage, "high_mic_spacing", 0, 0, 1, p.high_mic_spacing, error) ||
                    !parameter_value(stage, "mic_distance", 0.25, 0, 1, p.mic_distance, error) ||
                    !parameter_value(stage, "stereo_spread", 1, -2, 2, p.stereo_spread, error) ||
                    !parameter_value(stage, "mix", 1, 0, 1, p.mix, error) ||
                    !parameter_value(stage, "level", 1, 0, 2, p.level, error) ||
                    !parameter_value(stage, "balance", 0, -1, 1, p.balance, error) ||
                    !parameter_value(stage, "input_select", 0, 0, 3, input, error) ||
                    !parameter_value(stage, "tone_db", 0, -12, 12, p.tone_db, error))
                    return nullptr;
                p.tempo_sync = sync != 0;
                p.speed = speed != 0 ? RotarySpeed::fast : RotarySpeed::slow;
                p.input_select = static_cast<RotaryInputSelect>(static_cast<unsigned>(input));
                effect = std::make_unique<RotarySpeaker>(sample_rate_hz, channels, p);
            } else if (stage.effect_id == "harmonic-resonator") {
                HarmonicResonatorParameters p;
                if (!parameter_value(stage, "root_frequency_hz", 110, 20, 1000, p.root_frequency_hz, error) ||
                    !parameter_value(stage, "decay_seconds", 1.2, 0.05, 8, p.decay_seconds, error) ||
                    !parameter_value(stage, "brightness", 0.55, 0, 1, p.brightness, error) ||
                    !parameter_value(stage, "mix", 0.5, 0, 1, p.mix, error))
                    return nullptr;
                auto bank = std::make_unique<HarmonicResonator>(sample_rate_hz, p);
                if (bank->parameters().root_frequency_hz != p.root_frequency_hz) {
                    error = "Harmonic resonator root exceeds the supported range at this sample rate";
                    return nullptr;
                }
                effect = std::move(bank);
            } else if (stage.effect_id == "bit-crusher") {
                float depth, divisor, mix;
                if (!parameter_value(stage, "bit_depth", 16, 2, 24, depth, error) ||
                    !parameter_value(stage, "sample_rate_divisor", 1, 1, 128, divisor, error) ||
                    !parameter_value(stage, "mix", 1, 0, 1, mix, error))
                    return nullptr;
                effect = std::make_unique<BitCrusher>(sample_rate_hz, channels, BitCrusherParameters{
                    static_cast<std::uint8_t>(depth), static_cast<std::uint16_t>(divisor), mix});
            } else if (stage.effect_id == "notch-filter") {
                NotchFilterParameters p;
                if (!parameter_value(stage, "frequency_hz", 1000, 20, 18000, p.frequency_hz, error) ||
                    !parameter_value(stage, "q", 4, 0.5, 12, p.q, error) ||
                    !parameter_value(stage, "mix", 1, 0, 1, p.mix, error))
                    return nullptr;
                if (p.frequency_hz > sample_rate_hz * 0.40F) {
                    error = "Notch frequency exceeds the supported range at this sample rate";
                    return nullptr;
                }
                effect = std::make_unique<NotchFilter>(sample_rate_hz, p);
            } else if (stage.effect_id == "five-band-parametric-eq") {
                auto eq = std::make_unique<FiveBandParametricEQ>(sample_rate_hz, channels);
                auto bands = eq->parameters();
                for (std::size_t i = 0; i < bands.size(); ++i) {
                    const auto key = "band_" + std::to_string(i + 1);
                    auto& b = bands[i];
                    float shape, enabled;
                    if (!parameter_value(stage, key + "_hz", b.frequency_hz, 20, 20000, b.frequency_hz, error) ||
                        !parameter_value(stage, key + "_db", 0, -18, 18, b.gain_db, error) ||
                        !parameter_value(stage, key + "_q", 0.707, 0.25, 10, b.q, error) ||
                        !parameter_value(stage, key + "_shape", 0, 0, 7, shape, error) ||
                        !parameter_value(stage, key + "_slope", 12, 6, 36, b.slope_db_per_octave, error) ||
                        !parameter_value(stage, key + "_enabled", 1, 0, 1, enabled, error))
                        return nullptr;
                    if (b.frequency_hz > sample_rate_hz * 0.45F) {
                        error = "Five-band EQ exceeds the supported frequency at this sample rate";
                        return nullptr;
                    }
                    b.shape = static_cast<FiveBandEQShape>(static_cast<unsigned>(shape));
                    b.enabled = enabled != 0;
                }
                float solo;
                if (!parameter_value(stage, "solo_band", 0, 0, 5, solo, error)) return nullptr;
                eq->configure(bands);
                eq->set_solo_band(static_cast<unsigned>(solo));
                effect = std::move(eq);
            } else if (stage.effect_id == "three-band-parametric-eq") {
                std::array<float, 9> v{};
                for (std::size_t i = 0; i < 3; ++i) {
                    const auto key = "band_" + std::to_string(i + 1);
                    if (!parameter_value(stage, key + "_hz", 800, 20, 20000, v[3*i], error) ||
                        !parameter_value(stage, key + "_db", 0, -18, 18, v[3*i+1], error) ||
                        !parameter_value(stage, key + "_q", 0.707, 0.25, 10, v[3*i+2], error))
                        return nullptr;
                }
                auto eq = std::make_unique<ThreeBandParametricEQ>(sample_rate_hz, channels);
                eq->configure(v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8]);
                effect = std::move(eq);
            } else if (stage.effect_id == "soft-drive") {
                float drive = 1.0F;
                if (!parameter_value(stage, "drive", drive, 1.0, 20.0, drive, error)) return nullptr;
                effect = std::make_unique<tabletfx::SoftDrive>(drive);
            } else if (stage.effect_id == "clean-boost") {
                if (!only_parameters(stage, clean_boost_parameters, error)) return nullptr;
                float gain_db = 0.0F;
                if (!parameter_value(stage, "gain_db", 0.0, 0.0, 24.0,
                                    gain_db, error)) return nullptr;
                effect = std::make_unique<CleanBoost>(gain_db, sample_rate_hz);
            } else if (stage.effect_id == GruntBoost::kStableId) {
                if (!only_parameters(stage, grunt_boost_parameters, error)) {
                    return nullptr;
                }
                float gain_db = 0.0F;
                if (!parameter_value(stage, "gain_db", 0.0, 0.0, 20.0,
                                     gain_db, error)) return nullptr;
                effect = std::make_unique<GruntBoost>(
                    sample_rate_hz, GruntBoostParameters{gain_db});
            } else if (stage.effect_id == "compressor") {
                if (!only_parameters(stage, compressor_parameters, error)) {
                    return nullptr;
                }
                CompressorParameters parameters;
                if (!parameter_value(stage, "threshold_db",
                                     parameters.threshold_db, -60.0, 0.0,
                                     parameters.threshold_db, error) ||
                    !parameter_value(stage, "ratio", parameters.ratio,
                                     1.0, 20.0, parameters.ratio, error) ||
                    !parameter_value(stage, "knee_db", parameters.knee_db,
                                     0.0, 18.0, parameters.knee_db, error) ||
                    !parameter_value(stage, "attack_ms", parameters.attack_ms,
                                     0.1, 200.0, parameters.attack_ms, error) ||
                    !parameter_value(stage, "release_ms", parameters.release_ms,
                                     5.0, 2000.0, parameters.release_ms, error) ||
                    !parameter_value(stage, "makeup_db", parameters.makeup_db,
                                     -12.0, 18.0, parameters.makeup_db, error) ||
                    !parameter_value(stage, "mix", parameters.mix,
                                     0.0, 1.0, parameters.mix, error)) {
                    return nullptr;
                }
                effect = std::make_unique<Compressor>(sample_rate_hz, parameters);
            } else if (stage.effect_id == "multiband-compressor") {
                if (stage.effect_version != 2U ||
                    stage.parameters.size() !=
                        kMultibandCompressorParameters.size() ||
                    !only_parameters(stage, kMultibandCompressorParameters,
                                     error)) {
                    if (error.empty()) {
                        error = "Multiband Compressor v2 requires its complete 38-parameter state";
                    }
                    return nullptr;
                }
                MultibandCompressorParameters parameters;
                if (!parameter_value(stage, "low_mid_crossover_hz",
                                     parameters.low_mid_crossover_hz,
                                     50.0, 5000.0,
                                     parameters.low_mid_crossover_hz, error) ||
                    !parameter_value(stage, "mid_high_crossover_hz",
                                     parameters.mid_high_crossover_hz,
                                     100.0, 10000.0,
                                     parameters.mid_high_crossover_hz, error)) {
                    return nullptr;
                }
                std::string crossover_slope;
                if (!choice_value(stage, "crossover_slope",
                                  "24db-per-octave",
                                  kMultibandCrossoverSlopes,
                                  crossover_slope, error) ||
                    !boolean_parameter(stage, "auto_attack_release",
                                       false, parameters.auto_attack_release,
                                       error)) {
                    return nullptr;
                }
                parameters.crossover_slope = crossover_slope == "12db-per-octave"
                    ? MultibandCrossoverSlope::TwelveDbPerOctave
                    : MultibandCrossoverSlope::TwentyFourDbPerOctave;
                constexpr std::array<std::string_view, 3U> band_names{
                    "low", "mid", "high"};
                for (std::size_t band = 0U; band < band_names.size(); ++band) {
                    const std::string prefix{band_names[band]};
                    auto& band_parameters = parameters.bands[band];
                    std::string detector;
                    if (!parameter_value(stage, prefix + "_threshold_db",
                                         band_parameters.threshold_db,
                                         -60.0, 0.0,
                                         band_parameters.threshold_db, error) ||
                        !parameter_value(stage, prefix + "_ratio",
                                         band_parameters.ratio, 1.0, 20.0,
                                         band_parameters.ratio, error) ||
                        !parameter_value(stage, prefix + "_knee_db",
                                         band_parameters.knee_db, 0.0, 18.0,
                                         band_parameters.knee_db, error) ||
                        !parameter_value(stage, prefix + "_attack_ms",
                                         band_parameters.attack_ms, 0.1, 200.0,
                                         band_parameters.attack_ms, error) ||
                        !parameter_value(stage, prefix + "_release_ms",
                                         band_parameters.release_ms, 5.0, 2000.0,
                                         band_parameters.release_ms, error) ||
                        !parameter_value(stage, prefix + "_level_db",
                                         band_parameters.level_db, -24.0, 24.0,
                                         band_parameters.level_db, error) ||
                        !choice_value(stage, prefix + "_detector", "rms",
                                      kMultibandDetectors, detector, error) ||
                        !boolean_parameter(stage, prefix + "_muted", false,
                                           band_parameters.muted, error)) {
                        return nullptr;
                    }
                    band_parameters.detector = detector == "peak"
                        ? MultibandDetector::Peak : MultibandDetector::Rms;
                }
                std::string bypass_mode;
                if (!parameter_value(stage, "output_level_db",
                                     parameters.output_level_db,
                                     -24.0, 12.0,
                                     parameters.output_level_db, error) ||
                    !parameter_value(stage, "balance_percent",
                                     parameters.balance_percent,
                                     -100.0, 100.0,
                                     parameters.balance_percent, error) ||
                    !choice_value(stage, "bypass_mode", "thru",
                                  kMultibandBypassModes, bypass_mode, error) ||
                    !parameter_value(stage, "cross_band_link",
                                     parameters.cross_band_link,
                                     0.0, 1.0,
                                     parameters.cross_band_link, error) ||
                    !boolean_parameter(stage, "low_band_audio_high_pass",
                                       false,
                                       parameters.low_band_audio_high_pass,
                                       error) ||
                    !boolean_parameter(stage, "peak_maximize", false,
                                       parameters.peak_maximize, error) ||
                    !parameter_value(stage, "mix", 1.0, 0.0, 1.0,
                                     parameters.mix, error)) {
                    return nullptr;
                }
                parameters.bypass_mode = bypass_mode == "mute"
                    ? MultibandBypassMode::Mute
                    : MultibandBypassMode::Thru;
                constexpr std::array<std::string_view, 3U> mode_parameter_ids{
                    "low_harmonic_mode", "mid_harmonic_mode",
                    "high_harmonic_mode"};
                for (std::size_t band = 0U; band < mode_parameter_ids.size();
                     ++band) {
                    std::string mode;
                    if (!choice_value(stage, mode_parameter_ids[band], "clean",
                                      kMultibandHarmonicModes, mode, error)) {
                        return nullptr;
                    }
                    parameters.bands[band].harmonic_mode = mode == "dist2"
                        ? MultibandHarmonicMode::Dist2
                        : mode == "dist3" ? MultibandHarmonicMode::Dist3
                                           : MultibandHarmonicMode::Clean;
                }
                effect = std::make_unique<MultibandCompressor>(
                    sample_rate_hz, channels, parameters);
            } else if (stage.effect_id == "three-band-drive") {
                const bool version_two = stage.effect_version == 2U;
                const bool supported_version = stage.effect_version == 1U ||
                                               version_two;
                const bool parameter_set_valid = version_two
                    ? stage.parameters.size() ==
                          kThreeBandDriveV2Parameters.size() &&
                          only_parameters(stage, kThreeBandDriveV2Parameters,
                                          error)
                    : stage.parameters.size() ==
                          kThreeBandDriveParameters.size() &&
                          only_parameters(stage, kThreeBandDriveParameters,
                                          error);
                if (!supported_version || !parameter_set_valid) {
                    if (error.empty()) {
                        error = "ThreeBandDrive requires a supported complete parameter set";
                    }
                    return nullptr;
                }
                tabletfx::ThreeBandDriveParameters parameters;
                if (!parameter_value(stage, "low_mid_crossover_hz", 180.0,
                                     40.0, 1000.0,
                                     parameters.low_mid_crossover_hz, error) ||
                    !parameter_value(stage, "mid_high_crossover_hz", 2500.0,
                                     140.0, 19000.0,
                                     parameters.mid_high_crossover_hz, error) ||
                    !parameter_value(stage, "mid_drive", 0.0, 0.0, 4.0,
                                     parameters.mid_drive, error) ||
                    !parameter_value(stage, "high_drive", 0.0, 0.0, 4.0,
                                     parameters.high_drive, error) ||
                    !parameter_value(stage, "low_level_db", 0.0, -24.0, 12.0,
                                     parameters.low_level_db, error) ||
                    !parameter_value(stage, "mid_level_db", 0.0, -24.0, 12.0,
                                     parameters.mid_level_db, error) ||
                    !parameter_value(stage, "high_level_db", 0.0, -24.0, 12.0,
                                     parameters.high_level_db, error) ||
                    !boolean_parameter(stage, "low_mute", false,
                                       parameters.low_mute, error) ||
                    !boolean_parameter(stage, "mid_mute", false,
                                       parameters.mid_mute, error) ||
                    !boolean_parameter(stage, "high_mute", false,
                                       parameters.high_mute, error) ||
                    !boolean_parameter(stage, "low_solo", false,
                                       parameters.low_solo, error) ||
                    !boolean_parameter(stage, "mid_solo", false,
                                       parameters.mid_solo, error) ||
                    !boolean_parameter(stage, "high_solo", false,
                                       parameters.high_solo, error) ||
                    !boolean_parameter(stage, "oversampling_4x", false,
                                       parameters.oversampling_4x, error)) {
                    return nullptr;
                }
                if (version_two &&
                    !boolean_parameter(stage, "custom_cabinet_ir_enabled",
                                       false,
                                       parameters.custom_cabinet_ir_enabled,
                                       error)) {
                    return nullptr;
                }
                std::string mid_character;
                std::string high_character;
                if (!choice_value(stage, "mid_character", "soft",
                                  kThreeBandDriveMidCharacters, mid_character,
                                  error) ||
                    !choice_value(stage, "high_character", "soft",
                                  kThreeBandDriveHighCharacters, high_character,
                                  error)) {
                    return nullptr;
                }
                parameters.mid_character = mid_character == "tube"
                    ? tabletfx::ThreeBandDriveCharacter::Tube
                    : mid_character == "grind"
                        ? tabletfx::ThreeBandDriveCharacter::Grind
                        : mid_character == "fuzz"
                            ? tabletfx::ThreeBandDriveCharacter::Fuzz
                            : tabletfx::ThreeBandDriveCharacter::Soft;
                parameters.high_character = high_character == "tube"
                    ? tabletfx::ThreeBandDriveCharacter::Tube
                    : high_character == "fizz"
                        ? tabletfx::ThreeBandDriveCharacter::Fizz
                        : tabletfx::ThreeBandDriveCharacter::Soft;
                for (std::size_t band = 0U;
                     band < kThreeBandDrivePostEqParameters.size(); ++band) {
                    if (!parameter_value(
                            stage, kThreeBandDrivePostEqParameters[band], 0.0,
                            -12.0, 12.0, parameters.post_eq_gain_db[band], error)) {
                        return nullptr;
                    }
                }
                auto drive = std::make_unique<tabletfx::ThreeBandDrive>(
                    sample_rate_hz, channels);
                if (!stage.cabinet_fir_coefficients.empty()) {
                    if (sample_rate_hz != static_cast<float>(
                            stage.cabinet_fir_sample_rate_hz)) {
                        error = "ThreeBandDrive cabinet FIR sample rate does not match the prepared graph";
                        return nullptr;
                    }
                    if (!drive->set_custom_cabinet_ir(
                            stage.cabinet_fir_coefficients)) {
                        error = "ThreeBandDrive cabinet FIR failed its DSP alignment validation";
                        return nullptr;
                    }
                }
                drive->set_parameters(parameters);
                effect = std::move(drive);
            } else if (stage.effect_id == "delay") {
                const bool version_two = stage.effect_version == 2U;
                if (!only_parameters(
                        stage, version_two
                            ? std::span<const std::string_view>{delay_v2_parameters}
                            : std::span<const std::string_view>{delay_parameters},
                        error)) return nullptr;
                float time_ms = 350.0F;
                float feedback = 0.25F;
                float mix = 0.25F;
                float stereo_wet_width = Delay::default_stereo_wet_width;
                if (!parameter_value(stage, "time_ms", 350.0,
                                    kMinimumDelayMs, kMaximumDelayMs,
                                    time_ms, error) ||
                    !parameter_value(stage, "feedback", 0.25, 0.0,
                                    kMaximumFeedback, feedback, error) ||
                    !parameter_value(stage, "mix", 0.25, 0.0, 1.0,
                                    mix, error)) return nullptr;
                if (version_two &&
                    !parameter_value(
                        stage, "stereo_wet_width",
                        Delay::default_stereo_wet_width,
                        Delay::minimum_stereo_wet_width,
                        Delay::maximum_stereo_wet_width,
                        stereo_wet_width, error)) return nullptr;
                if (stage.enabled) {
                    const double delay_frames = std::ceil(
                        static_cast<double>(sample_rate_hz) *
                        static_cast<double>(time_ms) / 1000.0);
                    if (!std::isfinite(delay_frames) || delay_frames < 1.0 ||
                        delay_frames > static_cast<double>(
                            std::numeric_limits<std::size_t>::max() -
                            graph->enabled_delay_tail_lead_frames)) {
                        error = "enabled delay tail exceeds the supported frame bound";
                        return nullptr;
                    }
                    graph->enabled_delay_tail_lead_frames +=
                        static_cast<std::size_t>(delay_frames);
                }
                // The ring only reserves the saved delay time. A later longer
                // time setting prepares a new graph off callback, avoiding a
                // fixed two-second allocation for short-delay presets.
                effect = std::make_unique<Delay>(
                    sample_rate_hz, channels, time_ms, time_ms, feedback, mix);
                if (version_two) {
                    static_cast<Delay*>(effect.get())
                        ->configure_stereo_wet_width(stereo_wet_width);
                }
            } else if (stage.effect_id == "dattorro-reverb") {
                if (!only_parameters(stage, dattorro_parameters, error)) {
                    return nullptr;
                }
                std::string mode;
                DattorroReverbParameters parameters;
                float predelay_ms = parameters.predelay_ms;
                if (!choice_value(stage, "mode", "room", kDattorroModes,
                                  mode, error) ||
                    !parameter_value(stage, "time_seconds",
                                     parameters.time_seconds,
                                     kMinimumDattorroTimeSeconds,
                                     kMaximumDattorroTimeSeconds,
                                     parameters.time_seconds, error) ||
                    !parameter_value(stage, "predelay_ms",
                                     parameters.predelay_ms, 0.0,
                                     kMaximumDattorroPredelayMs,
                                     predelay_ms, error) ||
                    !parameter_value(stage, "color_percent",
                                     parameters.color_percent, 0.0, 100.0,
                                     parameters.color_percent, error) ||
                    !parameter_value(stage, "mix_percent",
                                     parameters.mix_percent, 0.0, 100.0,
                                     parameters.mix_percent, error)) {
                    return nullptr;
                }
                parameters.mode = mode == "plate"
                    ? DattorroReverbMode::Plate
                    : mode == "large" ? DattorroReverbMode::Large
                                       : DattorroReverbMode::Room;
                parameters.predelay_ms = predelay_ms;
                if (stage.enabled) {
                    const double mode_time_scale =
                        parameters.mode == DattorroReverbMode::Large
                            ? 1.2 : 1.0;
                    const double tail_seconds =
                        static_cast<double>(parameters.time_seconds) *
                            mode_time_scale +
                        static_cast<double>(parameters.predelay_ms) / 1000.0;
                    const double tail_frames = std::ceil(
                        static_cast<double>(sample_rate_hz) * tail_seconds);
                    if (!std::isfinite(tail_frames) || tail_frames < 1.0 ||
                        tail_frames > static_cast<double>(
                            std::numeric_limits<std::size_t>::max() -
                            graph->enabled_reverb_tail_lead_frames)) {
                        error = "enabled Dattorro reverb tail exceeds the supported frame bound";
                        return nullptr;
                    }
                    graph->enabled_reverb_tail_lead_frames +=
                        static_cast<std::size_t>(tail_frames);
                }
                effect = std::make_unique<DattorroReverb>(
                    sample_rate_hz, channels, parameters);
            } else if (stage.effect_id == "wah") {
                WahParameters p;
                if (!parameter_value(stage, "position", 0.5, 0, 1, p.position, error) ||
                    !parameter_value(stage, "minimum_hz", 350, 200, 800, p.minimum_hz, error) ||
                    !parameter_value(stage, "maximum_hz", 2200, 1000, 4000, p.maximum_hz, error) ||
                    !parameter_value(stage, "resonance_q", 4, 0.7, 10, p.resonance_q, error) ||
                    !parameter_value(stage, "level_db", 0, -24, 12, p.level_db, error))
                    return nullptr;
                if (p.maximum_hz > sample_rate_hz * 0.45F) {
                    error = "Wah sweep exceeds the supported range at this sample rate";
                    return nullptr;
                }
                effect = std::make_unique<Wah>(sample_rate_hz, channels, p);
            } else if (stage.effect_id == "envelope-wah") {
                if (!only_parameters(stage, envelope_wah_parameters, error)) {
                    return nullptr;
                }
                EnvelopeWahParameters parameters;
                std::string direction;
                std::string filter_mode;
                std::string voicing;
                if (!parameter_value(stage, "sensitivity", 0.5, 0.0, 1.0,
                                     parameters.sensitivity, error) ||
                    !parameter_value(stage, "minimum_hz", 350.0, 20.0, 5000.0,
                                     parameters.minimum_hz, error) ||
                    !parameter_value(stage, "maximum_hz", 2200.0, 20.0,
                                     30000.0, parameters.maximum_hz, error) ||
                    !parameter_value(stage, "resonance_q", 4.0, 0.7, 10.0,
                                     parameters.resonance_q, error) ||
                    !parameter_value(stage, "level_db", 0.0, -24.0, 12.0,
                                     parameters.level_db, error) ||
                    !parameter_value(stage, "attack_ms", 5.0, 0.0, 2000.0,
                                     parameters.attack_ms, error) ||
                    !parameter_value(stage, "release_ms", 80.0, 0.0, 5000.0,
                                     parameters.release_ms, error) ||
                    !parameter_value(stage, "smoothing_ms", 5.0, 0.0, 1000.0,
                                     parameters.smoothing_ms, error) ||
                    !choice_value(stage, "direction", "up",
                                  kEnvelopeWahDirections, direction, error) ||
                    !choice_value(stage, "filter_mode", "bandpass",
                                  kEnvelopeWahFilterModes, filter_mode, error) ||
                    !choice_value(stage, "voicing", "custom",
                                  kEnvelopeWahVoicings, voicing, error)) {
                    return nullptr;
                }
                parameters.direction = direction == "down"
                    ? EnvelopeWahDirection::Down : EnvelopeWahDirection::Up;
                parameters.filter_mode = filter_mode == "lowpass"
                    ? EnvelopeWahFilterMode::Lowpass
                    : filter_mode == "highpass"
                        ? EnvelopeWahFilterMode::Highpass
                        : EnvelopeWahFilterMode::Bandpass;
                const auto voicing_position = std::find(
                    kEnvelopeWahVoicings.begin(), kEnvelopeWahVoicings.end(),
                    voicing);
                parameters.voicing = static_cast<EnvelopeWahVoicing>(
                    std::distance(kEnvelopeWahVoicings.begin(),
                                  voicing_position));
                effect = std::make_unique<EnvelopeWah>(
                    sample_rate_hz, channels, parameters);
            } else if (stage.effect_id == "bass-graphic-eq") {
                if (sample_rate_hz < 16000) {
                    error = "Bass graphic EQ requires at least 16 kHz";
                    return nullptr;
                }
                float layout;
                if (!parameter_value(stage, "layout", 1, 0, 1, layout, error)) return nullptr;
                auto eq = std::make_unique<BassGraphicEQ>(sample_rate_hz, channels,
                    layout == 0 ? BassGraphicEQLayout::FourBand : BassGraphicEQLayout::SevenBand);
                for (std::size_t band = 0; band < eq->band_count(); ++band) {
                    float gain;
                    const auto key = "band_" + std::to_string(band + 1) + "_db";
                    if (!parameter_value(stage, key, 0, -12, 12, gain, error) ||
                        !eq->set_band_gain_db(band, gain)) return nullptr;
                }
                effect = std::move(eq);
            } else if (stage.effect_id == "guitar-graphic-eq") {
                if (!only_parameters(stage, guitar_graphic_eq_parameters, error)) {
                    return nullptr;
                }
                std::string layout_name;
                std::string bandwidth_mode_name;
                std::string outer_band_mode_name;
                float master_q = 1.0F;
                if (!choice_value(stage, "layout", "seven",
                                  kGuitarGraphicEQLayouts, layout_name, error) ||
                    !choice_value(stage, "bandwidth_mode", "constant",
                                  kGuitarGraphicEQBandwidthModes,
                                  bandwidth_mode_name, error) ||
                    !choice_value(stage, "outer_band_mode", "peaking",
                                  kGuitarGraphicEQOuterBandModes,
                                  outer_band_mode_name, error) ||
                    !parameter_value(stage, "master_q", 1.0, 0.25, 4.0,
                                     master_q, error)) {
                    return nullptr;
                }
                const auto layout_position = std::find(
                    kGuitarGraphicEQLayouts.begin(),
                    kGuitarGraphicEQLayouts.end(), layout_name);
                const auto layout = layout_position == kGuitarGraphicEQLayouts.begin()
                    ? GuitarGraphicEQLayout::FiveBand
                    : layout_position == kGuitarGraphicEQLayouts.begin() + 2
                        ? GuitarGraphicEQLayout::TenBand
                        : GuitarGraphicEQLayout::SevenBand;
                auto graphic_eq = std::make_unique<GuitarGraphicEQ>(
                    sample_rate_hz, channels, layout);
                graphic_eq->set_bandwidth_mode(
                    bandwidth_mode_name == "variable"
                        ? GuitarGraphicEQBandwidthMode::VariableQ
                        : GuitarGraphicEQBandwidthMode::ConstantQ);
                graphic_eq->set_outer_band_mode(
                    outer_band_mode_name == "shelving"
                        ? GuitarGraphicEQOuterBandMode::Shelving
                        : GuitarGraphicEQOuterBandMode::Peaking);
                graphic_eq->set_master_q(master_q);
                for (std::size_t band = 0U;
                     band < GuitarGraphicEQ::kMaximumBands; ++band) {
                    const std::string parameter_name =
                        "band_" + std::to_string(band + 1U) + "_db";
                    float gain_db = 0.0F;
                    if (!parameter_value(stage, parameter_name, 0.0,
                                         GuitarGraphicEQ::kMinimumGainDb,
                                         GuitarGraphicEQ::kMaximumGainDb,
                                         gain_db, error)) {
                        return nullptr;
                    }
                    if (band < graphic_eq->band_count() &&
                        !graphic_eq->set_band_gain_db(band, gain_db)) {
                        error = "Guitar Graphic EQ gain is outside its active layout";
                        return nullptr;
                    }
                }
                effect = std::move(graphic_eq);
            } else if (stage.effect_id == "tone-tilt") {
                if (!only_parameters(stage, kToneTiltParameters, error)) {
                    return nullptr;
                }
                float gain_db = 0.0F;
                if (!parameter_value(stage, "gain_db", 0.0, -6.0, 6.0,
                                     gain_db, error)) {
                    return nullptr;
                }
                effect = std::make_unique<ShelfTiltEQ>(
                    sample_rate_hz, channels, ShelfTiltMode::ToneTilt,
                    ShelfTiltEQ::kToneTiltPivotHz, gain_db);
            } else if (stage.effect_id == "cabinet-ir") {
                if (!only_parameters(stage, cabinet_ir_parameters, error)) {
                    return nullptr;
                }
                std::string ir_asset_id;
                if (!asset_parameter(stage, "ir", ir_asset_id, error,
                                     "Cabinet IR stage")) {
                    return nullptr;
                }
                const auto asset = std::find_if(
                    document.assets.begin(), document.assets.end(),
                    [&ir_asset_id](const preset::AssetRef& item) {
                        return item.id == ir_asset_id &&
                               item.kind == preset::AssetKind::impulse_response;
                    });
                if (asset == document.assets.end()) {
                    error = "Cabinet IR stage reference does not select an impulse-response asset";
                    return nullptr;
                }

                auto cabinet = std::make_unique<CabinetIr>(
                    sample_rate_hz, channels);
                CabinetIrFilterParameters filters;
                if (!boolean_parameter(stage, "hpf_enabled", false,
                                       filters.hpf_enabled, error) ||
                    !parameter_value(stage, "hpf_hz", 80.0,
                                     CabinetIr::kMinimumHpfHz,
                                     CabinetIr::kMaximumHpfHz,
                                     filters.hpf_hz, error) ||
                    !boolean_parameter(stage, "lpf_enabled", false,
                                       filters.lpf_enabled, error) ||
                    !parameter_value(stage, "lpf_hz", 12000.0,
                                     CabinetIr::kMinimumLpfHz,
                                     CabinetIr::kMaximumLpfHz,
                                     filters.lpf_hz, error)) {
                    return nullptr;
                }
                cabinet->configure_filters(filters);

                if (stage.enabled) {
                    std::filesystem::path ir_path;
                    if (!resolve_cabinet_asset_path(asset_root, *asset,
                                                    ir_path, error)) {
                        return nullptr;
                    }
                    std::string encoded_bytes;
                    if (!read_bounded_cabinet_asset(ir_path, encoded_bytes,
                                                    error)) {
                        return nullptr;
                    }
                    const std::string digest = tabletfx::nam::sha256_hex(
                        encoded_bytes);
                    if (digest != asset->sha256) {
                        error = "Cabinet IR asset SHA-256 does not match its preset record";
                        return nullptr;
                    }
                    tabletfx::AudioBuffer decoded;
                    try {
                        const std::span<const char> encoded_span(
                            encoded_bytes.data(), encoded_bytes.size());
                        decoded = tabletfx::decode_cabinet_ir_wav(
                            std::as_bytes(encoded_span));
                    } catch (const std::exception& exception) {
                        error = exception.what();
                        return nullptr;
                    }
                    std::string{}.swap(encoded_bytes);
                    if (!cabinet->load_library_impulse_response(
                            decoded.interleaved, decoded.channels,
                            decoded.sample_rate)) {
                        error = "Cabinet IR samples could not be prepared";
                        return nullptr;
                    }
                }
                effect = std::move(cabinet);
            } else if (stage.effect_id == "nam-amp") {
                tabletfx::nam::ModelRuntimeOptions options;
                std::string model_asset_id;
                if (!build_nam_options(stage, options, model_asset_id, error)) {
                    return nullptr;
                }
                options.sample_rate_hz = sample_rate_hz;
                options.input_calibration_reference_db_u =
                    input_calibration_reference_db_u;
                const auto asset = std::find_if(
                    document.assets.begin(), document.assets.end(),
                    [&model_asset_id](const preset::AssetRef& item) {
                        return item.id == model_asset_id &&
                               item.kind == preset::AssetKind::nam_model;
                    });
                if (asset == document.assets.end()) {
                    error = "NAM stage model reference does not select a NAM asset";
                    return nullptr;
                }
                if (stage.effect_version == 2U &&
                    (!options.expected_model_file_sha256.has_value() ||
                     *options.expected_model_file_sha256 != asset->sha256)) {
                    error = "NAM quality preference identity does not match its AssetRef";
                    return nullptr;
                }
                options.expected_model_file_sha256 = asset->sha256;
                if (!stage.enabled) {
                    // A bypassed model slot must be cheap: do not load weights,
                    // prewarm NAM Core, or spend inference CPU until a scene
                    // actually enables it. The handoff builds the real model
                    // off callback before the 256-frame transition.
                    effect = std::make_unique<DisabledNamStage>();
                } else {
                    std::filesystem::path model_path;
                    if (!resolve_asset_path(asset_root, *asset, model_path, error)) {
                        return nullptr;
                    }
                    auto model = std::make_unique<tabletfx::nam::NamAmpModel>(
                        tabletfx::nam::NamAmpModel::load_file(model_path, options));
                    if (model->inspection().file_sha256 != asset->sha256) {
                        error = "NAM asset SHA-256 does not match its preset record";
                        return nullptr;
                    }
                    effect = std::move(model);
                }
            } else {
                error = "unsupported preset effect '" + stage.effect_id + "'";
                return nullptr;
            }
            if (!graph->chain.add(*effect, stage.enabled)) {
                error = "preset exceeds the supported real-time stage capacity";
                return nullptr;
            }
            graph->effects[index] = std::move(effect);
        }

        graph->controller_bindings.reserve(document.controllers.size());
        for (const auto& assignment : document.controllers) {
            const auto target_stage = std::find_if(
                stages.begin(), stages.end(), [&assignment](const auto& stage) {
                    return stage.id == assignment.target_stage_id;
                });
            if (target_stage == stages.end()) {
                error = "controller target stage disappeared during graph preparation";
                return nullptr;
            }
            const std::size_t target_index = static_cast<std::size_t>(
                std::distance(stages.begin(), target_stage));
            Effect* const target_effect = graph->effects[target_index].get();
            Graph::ControllerBinding::Target target_kind;
            if (target_stage->effect_id == "clean-boost" &&
                assignment.target_parameter_id == "gain_db" &&
                assignment.minimum >= 0.0 && assignment.maximum <= 24.0) {
                target_kind =
                    Graph::ControllerBinding::Target::CleanBoostGain;
            } else if (target_stage->effect_id == GruntBoost::kStableId &&
                       assignment.target_parameter_id == "gain_db" &&
                       assignment.minimum >= 0.0 &&
                       assignment.maximum <= 20.0) {
                target_kind =
                    Graph::ControllerBinding::Target::GruntBoostGain;
            } else {
                error = "preset graph controller supports Clean Boost and "
                        "Grunt Boost gain ranges only";
                return nullptr;
            }
            if (target_effect == nullptr) {
                error = "controller target effect is unavailable";
                return nullptr;
            }
            graph->controller_bindings.emplace_back(
                assignment, target_effect, target_kind);
        }

        if (has_nam_stage) graph->resolved_stages = std::move(stages);
        graph->output_dsp_settings = output_dsp_settings;
        return graph;
    }

    [[nodiscard]] std::size_t memory_bytes() const noexcept {
        std::size_t bytes = sizeof(*this) +
            (active_audio.capacity() + active_dry_scratch.capacity() +
             replacement_dry_scratch.capacity()) * sizeof(float);
        if (active != nullptr) bytes += active->memory_bytes();
        if (pending != nullptr) bytes += pending->memory_bytes();
        return bytes;
    }
};

PresetGraphRuntime::PresetGraphRuntime() = default;
PresetGraphRuntime::~PresetGraphRuntime() = default;

bool PresetGraphRuntime::configure(float sample_rate_hz,
                                   std::uint16_t channels,
                                   std::size_t max_block_frames,
                                   std::string& error,
                                   const std::optional<double>
                                       input_calibration_reference_db_u) {
    if (input_calibration_reference_db_u.has_value() &&
        (!std::isfinite(*input_calibration_reference_db_u) ||
         *input_calibration_reference_db_u <
             input_calibration::kMinFullScaleReferenceDbU ||
         *input_calibration_reference_db_u >
             input_calibration::kMaxFullScaleReferenceDbU)) {
        error = "preset graph input calibration reference is outside the supported range";
        return false;
    }
    if (impl_ != nullptr && (impl_->active != nullptr || impl_->pending != nullptr)) {
        error = "cannot reconfigure a preset graph runtime after loading";
        return false;
    }
    if (!std::isfinite(sample_rate_hz) || sample_rate_hz < 8000.0F ||
        sample_rate_hz > 192000.0F || (channels != 1U && channels != 2U) ||
        max_block_frames == 0U || max_block_frames > kMaximumBlockFrames ||
        max_block_frames > std::numeric_limits<std::size_t>::max() / channels) {
        error = "preset graph runtime requires 8–192 kHz, mono/stereo, and blocks up to 8192 frames";
        return false;
    }
    try {
        if (impl_ == nullptr) impl_ = std::make_unique<Impl>();
        if (!impl_->input_gain_target_bits.is_lock_free() ||
            !impl_->output_gain_target_bits.is_lock_free() ||
            !impl_->input_gate_enabled_bits.is_lock_free() ||
            !impl_->input_gate_threshold_db_bits.is_lock_free() ||
            !impl_->input_gate_threshold_linear_bits.is_lock_free() ||
            !impl_->input_peak_bits.is_lock_free() ||
            !impl_->output_peak_bits.is_lock_free()) {
            error = "global control and peak atomics must be lock-free";
            return false;
        }
        const std::size_t samples = max_block_frames * channels;
        impl_->active_audio.assign(samples, 0.0F);
        impl_->active_dry_scratch.assign(samples, 0.0F);
        impl_->replacement_dry_scratch.assign(samples, 0.0F);
        impl_->sample_rate_hz = sample_rate_hz;
        impl_->output_correlation.configure(sample_rate_hz);
        impl_->channels = channels;
        impl_->max_block_frames = max_block_frames;
        impl_->gain_ramp_frames = static_cast<std::size_t>(std::llround(
            static_cast<double>(sample_rate_hz) *
            static_cast<double>(kGlobalGainRampMilliseconds) / 1000.0));
        impl_->input_gate_threshold_db = std::bit_cast<float>(
            impl_->input_gate_threshold_db_bits.load(std::memory_order_relaxed));
        impl_->input_gate_open_threshold = std::pow(
            10.0F, impl_->input_gate_threshold_db * 0.05F);
        impl_->input_gate_threshold_linear_bits.store(
            std::bit_cast<std::uint32_t>(impl_->input_gate_open_threshold),
            std::memory_order_relaxed);
        impl_->input_gate_close_threshold = impl_->input_gate_open_threshold *
            kGlobalGateCloseThresholdRatio;
        impl_->input_gate_detector_envelope = 0.0F;
        impl_->input_gate_detector_release_coefficient = std::exp(
            -1.0F / (sample_rate_hz *
                    kGlobalGateDetectorReleaseMilliseconds / 1000.0F));
        impl_->input_gate_attack_coefficient = std::exp(
            -1.0F / (sample_rate_hz *
                    kGlobalGateAttackMilliseconds / 1000.0F));
        impl_->input_gate_release_coefficient = std::exp(
            -1.0F / (sample_rate_hz *
                    kGlobalGateReleaseMilliseconds / 1000.0F));
        impl_->input_gate_gain = 1.0F;
        impl_->input_gate_hold_duration_samples = static_cast<std::size_t>(
            std::llround(static_cast<double>(sample_rate_hz) *
                         kGlobalGateHoldMilliseconds / 1000.0));
        impl_->input_gate_hold_remaining_samples = 0U;
        impl_->input_gate_open = false;
        impl_->input_peak_bits.store(0U, std::memory_order_relaxed);
        impl_->output_peak_bits.store(0U, std::memory_order_relaxed);
        impl_->input_calibration_reference_db_u =
            input_calibration_reference_db_u;
        impl_->configured = true;
        error.clear();
        return true;
    } catch (const std::exception& exception) {
        error = std::string("could not prepare preset graph workspaces: ") + exception.what();
        return false;
    }
}

bool PresetGraphRuntime::load_initial(const preset::PresetDocument& document,
                                     std::string_view scene_id,
                                     std::string& error) {
    return load_initial(document, scene_id, std::filesystem::path{}, error);
}

bool PresetGraphRuntime::load_initial(
    const preset::PresetDocument& document, std::string_view scene_id,
    const std::filesystem::path& asset_root, std::string& error) {
    if (impl_ == nullptr || !impl_->configured || impl_->active != nullptr) {
        error = "configure the runtime before loading exactly one initial preset";
        return false;
    }
    try {
        std::vector<preset::Stage> resolved_stages;
        OutputDspSettings requested_output_dsp;
        if (!preset::validate(document, error) ||
            !resolve_scene(document, scene_id, resolved_stages,
                           requested_output_dsp, error)) {
            return false;
        }
        auto graph = impl_->build(document, scene_id, asset_root, error,
                                  &resolved_stages,
                                  &requested_output_dsp);
        if (graph == nullptr) return false;
        if (!impl_->switcher.set_initial_graph(*graph)) {
            error = "the real-time preset graph switcher rejected its initial graph";
            return false;
        }
        impl_->active = std::move(graph);
        error.clear();
        return true;
    } catch (const std::exception& exception) {
        error = std::string("could not prepare initial preset graph: ") + exception.what();
        return false;
    }
}

bool PresetGraphRuntime::request(const preset::PresetDocument& document,
                                 std::string_view scene_id,
                                 GraphTailPolicy tail_policy,
                                 std::string& error) {
    return request(document, scene_id, tail_policy,
                   std::filesystem::path{}, error);
}

bool PresetGraphRuntime::request(
    const preset::PresetDocument& document, std::string_view scene_id,
    GraphTailPolicy tail_policy, const std::filesystem::path& asset_root,
    std::string& error) {
    if (impl_ == nullptr || !impl_->configured || impl_->active == nullptr ||
        impl_->pending != nullptr ||
        impl_->switcher.state() != RealtimeEffectGraphSwitcher::State::Idle) {
        error = "preset runtime is not ready to accept another graph";
        return false;
    }
    try {
        std::vector<preset::Stage> resolved_stages;
        OutputDspSettings requested_output_dsp;
        if (!preset::validate(document, error) ||
            !resolve_scene(document, scene_id, resolved_stages,
                           requested_output_dsp, error)) {
            return false;
        }
        bool tone_tilt_changed = false;
        const bool same_active_graph = impl_->active->preset_id == document.id &&
            impl_->active->controller_bindings.size() ==
                document.controllers.size() &&
            std::equal(
                impl_->active->controller_bindings.begin(),
                impl_->active->controller_bindings.end(),
                document.controllers.begin(),
                [](const Impl::Graph::ControllerBinding& current,
                   const preset::ControllerAssignment& requested) {
                    return current.assignment == requested;
                }) &&
            impl_->active->asset_refs == document.assets &&
            impl_->active->routing == document.routing &&
            impl_->active->tempo == document.tempo &&
            impl_->active->quality == document.quality &&
            impl_->active->output_dsp_settings == requested_output_dsp &&
            same_graph_except_per_nam_tone_tilt(
                impl_->active->resolved_stages, resolved_stages,
                tone_tilt_changed);
        if (same_active_graph && tone_tilt_changed) {
            std::string next_scene_id;
            next_scene_id.reserve(kMaximumPresetIdentifierBytes);
            next_scene_id.assign(scene_id);
            for (std::size_t index = 0U; index < resolved_stages.size(); ++index) {
                const auto& requested_stage = resolved_stages[index];
                if (requested_stage.effect_id != "nam-amp" ||
                    !requested_stage.enabled) continue;
                const auto requested_parameter = std::find_if(
                    requested_stage.parameters.begin(),
                    requested_stage.parameters.end(),
                    [](const preset::Parameter& value) {
                        return value.id == "tone_tilt_gain_db";
                    });
                const auto current_parameter = std::find_if(
                    impl_->active->resolved_stages[index].parameters.begin(),
                    impl_->active->resolved_stages[index].parameters.end(),
                    [](const preset::Parameter& value) {
                        return value.id == "tone_tilt_gain_db";
                    });
                const auto* gain = requested_parameter ==
                        requested_stage.parameters.end()
                    ? nullptr : std::get_if<double>(&requested_parameter->value);
                const auto* current_gain = current_parameter ==
                        impl_->active->resolved_stages[index].parameters.end()
                    ? nullptr : std::get_if<double>(&current_parameter->value);
                if (gain == nullptr || current_gain == nullptr) {
                    error = "active NAM stage has no valid per-pedal Tone Tilt value";
                    return false;
                }
                if (*gain == *current_gain) continue;
                auto* const model = dynamic_cast<tabletfx::nam::NamAmpModel*>(
                    impl_->active->effects[index].get());
                if (model == nullptr ||
                    !model->set_tone_tilt_gain_db(static_cast<float>(*gain))) {
                    error = "active NAM model rejected the per-pedal Tone Tilt update";
                    return false;
                }
            }
            impl_->active->resolved_stages = std::move(resolved_stages);
            impl_->active->scene_id.swap(next_scene_id);
            error.clear();
            return true;
        }
        auto graph = impl_->build(document, scene_id, asset_root, error,
                                  &resolved_stages,
                                  &requested_output_dsp);
        if (graph == nullptr) return false;
        if (tail_policy.mode == GraphTailPolicy::Mode::Drain) {
            const std::size_t delay_lead =
                impl_->active->enabled_delay_tail_lead_frames;
            const std::size_t reverb_lead =
                impl_->active->enabled_reverb_tail_lead_frames;
            const std::size_t spread_lead =
                impl_->active->enabled_spread_tail_lead_frames;
            const std::size_t ramp_frames =
                RealtimeEffectGraphSwitcher::kTailRampFrames;
            const std::size_t maximum =
                std::numeric_limits<std::size_t>::max();
            std::size_t minimum_frames = 0U;
            const auto add_required_frames = [&minimum_frames, maximum](
                const std::size_t frames) {
                if (frames > maximum - minimum_frames) return false;
                minimum_frames += frames;
                return true;
            };
            if (!add_required_frames(delay_lead) ||
                !add_required_frames(delay_lead) ||
                !add_required_frames(reverb_lead) ||
                !add_required_frames(spread_lead) ||
                !add_required_frames(tail_policy.quiet_frames) ||
                !add_required_frames(ramp_frames) ||
                tail_policy.maximum_frames < minimum_frames) {
                error = "tail drain frame bound is too short for the outgoing effect tails";
                return false;
            }
            tail_policy.quiet_frames += delay_lead;
        }
        if (!impl_->switcher.request_graph(*graph, tail_policy)) {
            error = "the real-time preset graph switcher rejected the prepared graph";
            return false;
        }
        impl_->pending = std::move(graph);
        error.clear();
        return true;
    } catch (const std::exception& exception) {
        error = std::string("could not prepare replacement preset graph: ") + exception.what();
        return false;
    }
}

bool PresetGraphRuntime::shuffle_transport(ShuffleCommand command) noexcept {
    if (!impl_ || impl_->switcher.state() != RealtimeEffectGraphSwitcher::State::Idle)
        return false;
    auto* graph = static_cast<Impl::Graph*>(impl_->switcher.current_graph());
    if (!graph || !graph->shuffle) return false;
    switch (command) {
    case ShuffleCommand::Record: return graph->shuffle->record();
    case ShuffleCommand::Finish: return graph->shuffle->stop_recording();
    case ShuffleCommand::Play: return graph->shuffle->play();
    case ShuffleCommand::Stop: graph->shuffle->stop(); return true;
    case ShuffleCommand::Randomize: return graph->shuffle->randomize_sequence();
    case ShuffleCommand::Clear: return graph->shuffle->clear();
    }
    return false;
}

bool PresetGraphRuntime::phrase_transport(PhraseCommand command) noexcept {
    if (!impl_ || impl_->switcher.state() != RealtimeEffectGraphSwitcher::State::Idle)
        return false;
    auto* graph = static_cast<Impl::Graph*>(impl_->switcher.current_graph());
    if (!graph || !graph->phrase) return false;
    switch (command) {
    case PhraseCommand::Record: return graph->phrase->record();
    case PhraseCommand::Stop: graph->phrase->stop(); return true;
    case PhraseCommand::Play: return graph->phrase->play();
    case PhraseCommand::Overdub: return graph->phrase->overdub();
    }
    return false;
}

bool PresetGraphRuntime::process(std::span<const float> input,
                                 std::span<float> output) noexcept {
    if (impl_ == nullptr || !impl_->configured ||
        impl_->switcher.current_graph() == nullptr ||
        input.empty() || input.size() != output.size() ||
        input.size() % impl_->channels != 0U ||
        input.size() > impl_->active_audio.size() ||
        input.size() / impl_->channels > impl_->max_block_frames ||
        !RealtimeEffectGraphSwitcher::input_output_ranges_valid(input, output)) {
        return false;
    }

    const auto retarget_gain = [this](
        const std::uint32_t target_bits, float& target, float& current,
        float& step, std::size_t& remaining) noexcept {
        const float requested = std::bit_cast<float>(target_bits);
        if (requested == target) return;
        target = requested;
        remaining = impl_->gain_ramp_frames;
        if (remaining == 0U) {
            current = target;
            step = 0.0F;
        } else {
            step = (target - current) / static_cast<float>(remaining);
        }
    };
    retarget_gain(impl_->input_gain_target_bits.load(std::memory_order_relaxed),
                  impl_->input_gain_target, impl_->input_gain_current,
                  impl_->input_gain_step, impl_->input_gain_remaining);
    retarget_gain(impl_->output_gain_target_bits.load(std::memory_order_relaxed),
                  impl_->output_gain_target, impl_->output_gain_current,
                  impl_->output_gain_step, impl_->output_gain_remaining);

    const bool input_gate_enabled =
        impl_->input_gate_enabled_bits.load(std::memory_order_relaxed) != 0U;
    const float requested_gate_threshold = std::bit_cast<float>(
        impl_->input_gate_threshold_linear_bits.load(std::memory_order_relaxed));
    if (requested_gate_threshold != impl_->input_gate_open_threshold) {
        impl_->input_gate_open_threshold = requested_gate_threshold;
        impl_->input_gate_close_threshold = requested_gate_threshold *
            kGlobalGateCloseThresholdRatio;
    }

    const bool input_gain_active = impl_->input_gain_remaining != 0U ||
                                   impl_->input_gain_current != 1.0F;
    const bool input_gate_active = input_gate_enabled ||
                                   impl_->input_gate_gain != 1.0F;
    const bool input_stage_active = input_gain_active || input_gate_active;
    std::span<const float> graph_input = input;
    float block_input_peak = 0.0F;
    if (input_stage_active) {
        if (input.data() != output.data()) {
            std::copy(input.begin(), input.end(), output.begin());
        }
        const std::size_t frames = input.size() / impl_->channels;
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            if (impl_->input_gain_remaining != 0U) {
                impl_->input_gain_current += impl_->input_gain_step;
                --impl_->input_gain_remaining;
                if (impl_->input_gain_remaining == 0U) {
                    impl_->input_gain_current = impl_->input_gain_target;
                }
            }
            const std::size_t offset = frame * impl_->channels;
            float frame_peak = 0.0F;
            for (std::uint16_t channel = 0U; channel < impl_->channels; ++channel) {
                float& sample = output[offset + channel];
                if (input_gain_active) sample *= impl_->input_gain_current;
                if (input_gate_active && !std::isfinite(sample)) sample = 0.0F;
                if (std::isfinite(sample)) {
                    frame_peak = std::max(frame_peak, std::abs(sample));
                }
            }
            block_input_peak = std::max(block_input_peak, frame_peak);

            if (!input_gate_active) continue;
            if (input_gate_enabled) {
                impl_->input_gate_detector_envelope = std::max(
                    frame_peak,
                    impl_->input_gate_detector_envelope *
                        impl_->input_gate_detector_release_coefficient);
                if (impl_->input_gate_detector_envelope >=
                    impl_->input_gate_open_threshold) {
                    impl_->input_gate_open = true;
                    impl_->input_gate_hold_remaining_samples =
                        impl_->input_gate_hold_duration_samples;
                } else if (impl_->input_gate_open &&
                           impl_->input_gate_detector_envelope <
                               impl_->input_gate_close_threshold) {
                    if (impl_->input_gate_hold_remaining_samples > 0U) {
                        --impl_->input_gate_hold_remaining_samples;
                    } else {
                        impl_->input_gate_open = false;
                    }
                }
            }
            const float gate_target =
                input_gate_enabled && !impl_->input_gate_open ? 0.0F : 1.0F;
            const float coefficient = gate_target > impl_->input_gate_gain
                ? impl_->input_gate_attack_coefficient
                : impl_->input_gate_release_coefficient;
            impl_->input_gate_gain = gate_target + coefficient *
                (impl_->input_gate_gain - gate_target);
            if (std::abs(impl_->input_gate_gain - gate_target) < 1.0e-6F) {
                impl_->input_gate_gain = gate_target;
            }
            for (std::uint16_t channel = 0U; channel < impl_->channels; ++channel) {
                output[offset + channel] *= impl_->input_gate_gain;
            }
        }
        graph_input = output;
    } else {
        for (const float sample : input) {
            if (std::isfinite(sample)) {
                block_input_peak = std::max(block_input_peak, std::abs(sample));
            }
        }
    }
    accumulate_peak(impl_->input_peak_bits, block_input_peak);

    if (!impl_->switcher.process(
            graph_input, output, impl_->channels, impl_->active_audio,
            impl_->active_dry_scratch, impl_->replacement_dry_scratch)) {
        return false;
    }
    float block_output_peak = 0.0F;
    double output_lr_sum = 0.0;
    double output_ll_sum = 0.0;
    double output_rr_sum = 0.0;
    if (impl_->output_gain_remaining != 0U ||
        impl_->output_gain_current != 1.0F) {
        const std::size_t frames = output.size() / impl_->channels;
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            if (impl_->output_gain_remaining != 0U) {
                impl_->output_gain_current += impl_->output_gain_step;
                --impl_->output_gain_remaining;
                if (impl_->output_gain_remaining == 0U) {
                    impl_->output_gain_current = impl_->output_gain_target;
                }
            }
            const std::size_t offset = frame * impl_->channels;
            for (std::uint16_t channel = 0U; channel < impl_->channels; ++channel) {
                float& sample = output[offset + channel];
                sample *= impl_->output_gain_current;
                const float magnitude = std::isfinite(sample)
                    ? std::abs(sample) : 2.0F;
                block_output_peak = std::max(block_output_peak, magnitude);
            }
            if (impl_->channels == 2U) {
                const double left = std::isfinite(output[offset])
                    ? static_cast<double>(output[offset]) : 0.0;
                const double right = std::isfinite(output[offset + 1U])
                    ? static_cast<double>(output[offset + 1U]) : 0.0;
                output_lr_sum += left * right;
                output_ll_sum += left * left;
                output_rr_sum += right * right;
            }
        }
    } else {
        for (std::size_t index = 0U; index < output.size(); ++index) {
            const float sample = output[index];
            const float magnitude = std::isfinite(sample)
                ? std::abs(sample) : 2.0F;
            block_output_peak = std::max(block_output_peak, magnitude);
            if (impl_->channels == 2U && (index % 2U) == 0U) {
                const double left = std::isfinite(sample)
                    ? static_cast<double>(sample) : 0.0;
                const float raw_right = output[index + 1U];
                const double right = std::isfinite(raw_right)
                    ? static_cast<double>(raw_right) : 0.0;
                output_lr_sum += left * right;
                output_ll_sum += left * left;
                output_rr_sum += right * right;
            }
        }
    }
    impl_->output_correlation.update(
        output_lr_sum, output_ll_sum, output_rr_sum,
        output.size() / impl_->channels, impl_->channels);
    accumulate_peak(impl_->output_peak_bits, block_output_peak);
    return true;
}

bool PresetGraphRuntime::set_input_gain_db(const float gain_db) noexcept {
    if (impl_ == nullptr || !impl_->configured || !std::isfinite(gain_db)) {
        return false;
    }
    const float bounded = std::clamp(
        gain_db, kMinimumGlobalGainDb, kMaximumGlobalGainDb);
    const float linear = std::pow(10.0F, bounded * 0.05F);
    impl_->input_gain_target_bits.store(std::bit_cast<std::uint32_t>(linear),
                                        std::memory_order_relaxed);
    return true;
}

bool PresetGraphRuntime::set_output_gain_db(const float gain_db) noexcept {
    if (impl_ == nullptr || !impl_->configured || !std::isfinite(gain_db)) {
        return false;
    }
    const float bounded = std::clamp(
        gain_db, kMinimumGlobalGainDb, kMaximumGlobalGainDb);
    const float linear = std::pow(10.0F, bounded * 0.05F);
    impl_->output_gain_target_bits.store(std::bit_cast<std::uint32_t>(linear),
                                         std::memory_order_relaxed);
    return true;
}

float PresetGraphRuntime::input_gain_db() const noexcept {
    if (impl_ == nullptr) return 0.0F;
    const float linear = std::bit_cast<float>(
        impl_->input_gain_target_bits.load(std::memory_order_relaxed));
    return linear == 1.0F ? 0.0F : 20.0F * std::log10(linear);
}

float PresetGraphRuntime::output_gain_db() const noexcept {
    if (impl_ == nullptr) return 0.0F;
    const float linear = std::bit_cast<float>(
        impl_->output_gain_target_bits.load(std::memory_order_relaxed));
    return linear == 1.0F ? 0.0F : 20.0F * std::log10(linear);
}

bool PresetGraphRuntime::set_controller_value(
    const std::string_view source_id,
    const float normalized_position) noexcept {
    if (impl_ == nullptr || !impl_->configured || source_id.empty() ||
        !std::isfinite(normalized_position) || normalized_position < 0.0F ||
        normalized_position > 1.0F) {
        return false;
    }

    const std::uint32_t value_bits =
        std::bit_cast<std::uint32_t>(normalized_position);
    bool matched = false;
    const auto publish = [source_id, value_bits, &matched](
                             Impl::Graph* graph) noexcept {
        if (graph == nullptr) return;
        for (Impl::Graph::ControllerBinding& binding :
             graph->controller_bindings) {
            if (binding.assignment.source_id != source_id) continue;
            binding.requested_position_bits.store(
                value_bits, std::memory_order_relaxed);
            matched = true;
        }
    };
    publish(impl_->active.get());
    publish(impl_->pending.get());
    return matched;
}

bool PresetGraphRuntime::set_input_gate_enabled(const bool enabled) noexcept {
    if (impl_ == nullptr || !impl_->configured) return false;
    impl_->input_gate_enabled_bits.store(enabled ? 1U : 0U,
                                         std::memory_order_relaxed);
    return true;
}

bool PresetGraphRuntime::set_input_gate_threshold_db(
    const float threshold_db) noexcept {
    if (impl_ == nullptr || !impl_->configured || !std::isfinite(threshold_db)) {
        return false;
    }
    const float bounded = std::clamp(
        threshold_db, kMinimumGlobalGateThresholdDb,
        kMaximumGlobalGateThresholdDb);
    const float linear = std::pow(10.0F, bounded * 0.05F);
    impl_->input_gate_threshold_db_bits.store(
        std::bit_cast<std::uint32_t>(bounded), std::memory_order_relaxed);
    impl_->input_gate_threshold_linear_bits.store(
        std::bit_cast<std::uint32_t>(linear), std::memory_order_relaxed);
    return true;
}

bool PresetGraphRuntime::input_gate_enabled() const noexcept {
    return impl_ != nullptr &&
           impl_->input_gate_enabled_bits.load(std::memory_order_relaxed) != 0U;
}

float PresetGraphRuntime::input_gate_threshold_db() const noexcept {
    return impl_ == nullptr ? kDefaultGlobalGateThresholdDb
        : std::bit_cast<float>(impl_->input_gate_threshold_db_bits.load(
              std::memory_order_relaxed));
}

float PresetGraphRuntime::take_input_peak() noexcept {
    return impl_ == nullptr ? 0.0F : std::bit_cast<float>(
        impl_->input_peak_bits.exchange(0U, std::memory_order_relaxed));
}

float PresetGraphRuntime::take_output_peak() noexcept {
    return impl_ == nullptr ? 0.0F : std::bit_cast<float>(
        impl_->output_peak_bits.exchange(0U, std::memory_order_relaxed));
}

float PresetGraphRuntime::output_correlation() const noexcept {
    return impl_ == nullptr ? 1.0F : impl_->output_correlation.value();
}

bool PresetGraphRuntime::reclaim_retired() noexcept {
    if (impl_ == nullptr || impl_->active == nullptr || impl_->pending == nullptr) {
        return false;
    }
    RealtimeGraphProcessor* const retired = impl_->switcher.take_retired_graph();
    if (retired == nullptr) return false;
    if (retired != impl_->active.get()) return false;
    impl_->active.swap(impl_->pending);
    impl_->pending.reset();
    return true;
}

RealtimeEffectGraphSwitcher::State PresetGraphRuntime::state() const noexcept {
    return impl_ == nullptr
        ? RealtimeEffectGraphSwitcher::State::Unconfigured
        : impl_->switcher.state();
}

std::string_view PresetGraphRuntime::active_preset_id() const noexcept {
    if (impl_ == nullptr) return {};
    const auto* const current = impl_->switcher.current_graph();
    if (impl_->pending != nullptr && current == impl_->pending.get()) {
        return impl_->pending->preset_id;
    }
    return impl_->active == nullptr ? std::string_view{}
                                    : impl_->active->preset_id;
}

std::string_view PresetGraphRuntime::active_scene_id() const noexcept {
    if (impl_ == nullptr) return {};
    const auto* const current = impl_->switcher.current_graph();
    if (impl_->pending != nullptr && current == impl_->pending.get()) {
        return impl_->pending->scene_id;
    }
    return impl_->active == nullptr ? std::string_view{}
                                    : impl_->active->scene_id;
}

std::size_t PresetGraphRuntime::active_graph_memory_bytes() const noexcept {
    if (impl_ == nullptr) return 0U;
    const auto* const current = impl_->switcher.current_graph();
    if (impl_->pending != nullptr && current == impl_->pending.get()) {
        return impl_->pending->memory_bytes();
    }
    return impl_->active == nullptr ? 0U : impl_->active->memory_bytes();
}

std::size_t PresetGraphRuntime::pending_graph_memory_bytes() const noexcept {
    if (impl_ == nullptr || impl_->pending == nullptr) return 0U;
    const auto* const current = impl_->switcher.current_graph();
    if (current == impl_->pending.get()) {
        return impl_->active == nullptr ? 0U : impl_->active->memory_bytes();
    }
    return impl_->pending->memory_bytes();
}

std::size_t PresetGraphRuntime::memory_bytes() const noexcept {
    return impl_ == nullptr ? sizeof(*this) : impl_->memory_bytes();
}

} // namespace tabletfx::audio
