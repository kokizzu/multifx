#include "tabletfx/effect.hpp"
#include "tabletfx/audio/block_mix.hpp"
#include "tabletfx/audio/effect_switch_transition.hpp"
#include "tabletfx/audio/lfo1_controller.hpp"
#include "tabletfx/audio/output_dsp.hpp"
#include "tabletfx/channel_conversion.hpp"
#include "tabletfx/effects.hpp"
#include "tabletfx/effects/euclidean_delay.hpp"
#include "tabletfx/effects/spectral_reverb.hpp"
#include "tabletfx/effects/chamber_reverb.hpp"
#include "tabletfx/effects/dattorro_reverb.hpp"
#include "tabletfx/effects/enhancer.hpp"
#include "tabletfx/effects/spring_reverb.hpp"
#include "tabletfx/effects/synth_texture_reverb.hpp"
#include "tabletfx/effects/prime_drum_machine.hpp"
#include "tabletfx/effects/prime_global_eq.hpp"
#include "tabletfx/effects/prime_rig_width.hpp"
#include "tabletfx/effects/resonator.hpp"
#include "tabletfx/effects/studio_pan_delay.hpp"
#include "tabletfx/effects/dynamic_bloom.hpp"
#include "tabletfx/effects/crystal_echoes.hpp"
#include "tabletfx/effects/crisscross_delay.hpp"
#include "tabletfx/effects/tesselator_delay.hpp"
#include "tabletfx/effects/acoustic_simulator.hpp"
#include "tabletfx/effects/bass_attack_softener.hpp"
#include "tabletfx/effects/pick_burst.hpp"
#include "tabletfx/effects/porta_box424.hpp"
#include "tabletfx/effects/prime_eleven_reverb.hpp"
#include "tabletfx/effects/prime_bbd_delay.hpp"
#include "tabletfx/effects/feedbacker.hpp"
#include "tabletfx/effects/reverse_reverb.hpp"
#include "tabletfx/effects/barber_pole_phaser.hpp"
#include "tabletfx/effects/essex_vibe.hpp"
#include "tabletfx/effects/mercator_distortion.hpp"
#include "tabletfx/effects/clean_boost.hpp"
#include "tabletfx/effects/three_band_drive.hpp"
#include "tabletfx/effects/chorus.hpp"
#include "tabletfx/effects/dimension_chorus.hpp"
#include "tabletfx/effects/tone_master_pro_3d_chorus.hpp"
#include "tabletfx/effects/fractal_surround_delay.hpp"
#include "tabletfx/effects/compressor.hpp"
#include "tabletfx/effects/envelope_wah.hpp"
#include "tabletfx/effects/flanger.hpp"
#include "tabletfx/effects/filters.hpp"
#include "tabletfx/effects/hall_reverb.hpp"
#include "tabletfx/effects/plate_reverb.hpp"
#include "tabletfx/effects/spring_reverb.hpp"
#include "tabletfx/effects/shimmer_reverb.hpp"
#include "tabletfx/effects/convolution_reverb.hpp"
#include "tabletfx/effects/cabinet_ir.hpp"
#include "tabletfx/effects/double_take.hpp"
#include "tabletfx/effects/eq5_graphic.hpp"
#include "tabletfx/effects/optical_tremolo.hpp"
#include "tabletfx/effects/fractal_bias_trem.hpp"
#include "tabletfx/effects/vibratone.hpp"
#include "tabletfx/effects/auto_swell.hpp"
#include "tabletfx/effects/auto_swell_delay.hpp"
#include "tabletfx/effects/auto_pan.hpp"
#include "tabletfx/effects/megatap_delay.hpp"
#include "tabletfx/effects/de_esser.hpp"
#include "tabletfx/effects/poly_detune.hpp"
#include "tabletfx/effects/pre_pedal_pitch_engine.hpp"
#include "tabletfx/effects/pedal_detune.hpp"
#include "tabletfx/effects/mutant_filter.hpp"
#include "tabletfx/effects/fractal_chromatic_pitch.hpp"
#include "tabletfx/effects/fractal_diatonic_harmonizer.hpp"
#include "tabletfx/effects/fractal_custom_shifter.hpp"
#include "tabletfx/effects/shuffling_looper.hpp"
#include "tabletfx/effects/ten_tap_delay.hpp"
#include "tabletfx/effects/rotary_speaker.hpp"
#include "tabletfx/effects/ring_modulator.hpp"
#include "tabletfx/effects/rhythmic_slicer.hpp"
#include "tabletfx/effects/step_filter.hpp"
#include "tabletfx/effects/deluxe_looper.hpp"
#include "tabletfx/effects/asheville_pattrn.hpp"
#include "tabletfx/effects/notch_filter.hpp"
#include "tabletfx/effects/formant_filter.hpp"
#include "tabletfx/effects/four_band_resonator.hpp"
#include "tabletfx/effects/harmonic_resonator.hpp"
#include "tabletfx/effects/multiband_compressor.hpp"
#include "tabletfx/effects/multiband_compressor_profiles.hpp"
#include "tabletfx/effects/reverse_delay.hpp"
#include "tabletfx/effects/ducking_delay.hpp"
#include "tabletfx/effects/modulated_delay.hpp"
#include "tabletfx/effects/tone_master_small_hall.hpp"
#include "tabletfx/effects/tone_master_modulated_large_hall.hpp"
#include "tabletfx/effects/optical_compressor.hpp"
#include "tabletfx/effects/fet_compressor.hpp"
#include "tabletfx/effects/five_band_eq.hpp"
#include "tabletfx/effects/stadium_seven_band_peq.hpp"
#include "tabletfx/effects/guitar_graphic_eq.hpp"
#include "tabletfx/effects/bass_graphic_eq.hpp"
#include "tabletfx/effects/shelf_tilt_eq.hpp"
#include "tabletfx/effects/high_gain_distortion.hpp"
#include "tabletfx/effects/mid_overdrive.hpp"
#include "tabletfx/effects/muff_fuzz.hpp"
#include "tabletfx/effects/glooper.hpp"
#include "tabletfx/effects/overdrive.hpp"
#include "tabletfx/effects/peak_limiter.hpp"
#include "tabletfx/effects/phase_invert.hpp"
#include "tabletfx/effects/plex_verb.hpp"
#include "tabletfx/effects/round_fuzz.hpp"
#include "tabletfx/effects/pedal_compressor.hpp"
#include "tabletfx/effects/phaser.hpp"
#include "tabletfx/effects/poly_pitch_shifter.hpp"
#include "tabletfx/effects/three_band_eq.hpp"
#include "tabletfx/effects/tremolo.hpp"
#include "tabletfx/effects/harmonic_tremolo.hpp"
#include "tabletfx/effects/stereo_harmonic_tremolo.hpp"
#include "tabletfx/effects/ratchet.hpp"
#include "tabletfx/effects/vibrato.hpp"
#include "tabletfx/effects/volume_pedal.hpp"
#include "tabletfx/effects/manual_thru_zero_flanger.hpp"
#include "tabletfx/effects/octobot.hpp"
#include "tabletfx/effects/am_ring_mod.hpp"
#include "tabletfx/effects/tape_echo.hpp"
#include "tabletfx/effects/xr1_wow_flutter.hpp"
#include "tabletfx/effects/octave_fuzz.hpp"
#include "tabletfx/effects/rock_box_dist.hpp"
#include "tabletfx/effects/greer_lightspeed.hpp"
#include "tabletfx/effects/grunt_boost.hpp"
#include "tabletfx/effects/mice_distortion.hpp"
#include "tabletfx/effects/treble_booster.hpp"
#include "tabletfx/effects/reel_distorted.hpp"
#include "tabletfx/effects/brit_viceroy.hpp"
#include "tabletfx/effects/twelve_string_doubler.hpp"
#include "tabletfx/effects/audio_driven_synth.hpp"
#include "tabletfx/effects/tone_master_tube_bias_tremolo.hpp"
#include "tabletfx/effects/rock_box_boost.hpp"
#include "tabletfx/effects/stereo_panner.hpp"
#include "tabletfx/effects/stereo_crossover.hpp"
#include "tabletfx/effects/wah.hpp"
#include "tabletfx/level_meter.hpp"
#include "tabletfx/parallel_mixer.hpp"
#include "tabletfx/signal_controls.hpp"
#include "tabletfx/tuner.hpp"
#include "tabletfx/nam/model_runtime.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <exception>
#include <limits>
#include <memory>
#include <new>
#include <span>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#if defined(__EMSCRIPTEN__)
#include <emscripten/emscripten.h>
#define TABLETFX_WASM_EXPORT EMSCRIPTEN_KEEPALIVE
#else
#define TABLETFX_WASM_EXPORT
#endif

namespace {

struct EffectEntry {
    std::unique_ptr<tabletfx::Effect> effect;
    bool enabled = false;
};

constexpr std::uint32_t kDattorroReverbIndex = 162U;
constexpr std::uint32_t kThreeBandDriveIndex = 163U;
constexpr std::uint32_t kReelDistortedIndex = 164U;
constexpr std::uint32_t kBritViceroyIndex = 165U;
constexpr std::uint32_t kBassAttackSoftenerIndex = 166U;
constexpr std::uint32_t kPickBurstIndex = 167U;
constexpr std::size_t kEffectSlotCapacity =
    static_cast<std::size_t>(kPickBurstIndex) + 1U;
constexpr std::size_t kPhaseInvertWordCapacity =
    (kEffectSlotCapacity + 63U) / 64U;
constexpr std::uint32_t kNamDocumentLimitBytes = 16U * 1024U * 1024U;
constexpr std::size_t kNamErrorCapacity = 256U;
constexpr std::size_t kNamPostProcessingValueCount = 19U;
constexpr std::size_t kNamSlotCount = 2U;
constexpr float kGlobalInputGateMinimumDb = -80.0F;
constexpr float kGlobalInputGateMaximumDb = -20.0F;
constexpr float kGlobalInputGateDefaultDb = -62.0F;
constexpr float kGlobalInputGateHysteresisDb = 6.0F;
constexpr float kGlobalInputGateDetectorReleaseMs = 20.0F;
constexpr float kGlobalInputGateAttackMs = 2.0F;
constexpr float kGlobalInputGateHoldMs = 30.0F;
constexpr float kGlobalInputGateReleaseMs = 80.0F;

struct NamSlot final {
    std::unique_ptr<tabletfx::nam::NamAmpModel> model;
    tabletfx::audio::EffectSwitchTransition transition{};
    bool enabled = false;
    float input_compensation_db = 0.0F;
    float tone_tilt_gain_db = 0.0F;
    tabletfx::nam::PostProcessingOptions post_processing{};
};

[[nodiscard]] bool parse_nam_post_processing_values(
    const std::span<const float> values,
    tabletfx::nam::PostProcessingOptions& options) noexcept {
    const auto flag = [&](const std::size_t index, bool& output) {
        if (values[index] != 0.0F && values[index] != 1.0F) return false;
        output = values[index] == 1.0F;
        return true;
    };
    if (values.size() != kNamPostProcessingValueCount) return false;
    auto& eq = options.amp_eq;
    if (!flag(0U, options.normalization_enabled) ||
        !flag(2U, eq.enabled) || !flag(6U, eq.low_cut_enabled) ||
        !flag(8U, eq.high_cut_enabled)) {
        return false;
    }
    options.normalization_trim_db = values[1U];
    eq.bass_db = values[3U];
    eq.mid_db = values[4U];
    eq.treble_db = values[5U];
    eq.low_cut_hz = values[7U];
    eq.high_cut_hz = values[9U];
    eq.low_mid_hz = values[10U];
    eq.low_mid_db = values[11U];
    eq.low_mid_q = values[12U];
    eq.presence_hz = values[13U];
    eq.presence_db = values[14U];
    eq.presence_q = values[15U];
    eq.depth_db = values[16U];
    eq.depth_hz = values[17U];
    options.tone_tilt_gain_db = values[18U];
    return tabletfx::nam::valid_post_processing_options(options);
}

class WasmChain {
public:
    WasmChain(std::uint32_t sample_rate, std::uint16_t channels,
              std::uint32_t max_frames)
        : sample_rate_(sample_rate),
          lfo1_controller_(static_cast<float>(sample_rate)),
          channels_(channels), max_frames_(max_frames),
          input_(static_cast<std::size_t>(channels) * max_frames, 0.0F),
          dry_(static_cast<std::size_t>(channels) * max_frames, 0.0F),
          work_(static_cast<std::size_t>(channels) * max_frames, 0.0F),
          output_(static_cast<std::size_t>(channels) * max_frames, 0.0F),
          compressor_external_detector_(max_frames, 0.0F),
          output_gain_(0.0F, static_cast<float>(sample_rate), 10.0F),
          output_limiter_(static_cast<float>(sample_rate), -1.0F, 80.0F),
          output_dsp_chorus_(std::make_unique<tabletfx::Chorus>(
              static_cast<float>(sample_rate), channels)),
          output_dsp_tremolo_(std::make_unique<tabletfx::Tremolo>(
              static_cast<float>(sample_rate))),
          output_dsp_phaser_(std::make_unique<tabletfx::Phaser>(
              static_cast<float>(sample_rate), channels)),
          output_dsp_flanger_(std::make_unique<tabletfx::Flanger>(
              static_cast<float>(sample_rate), channels)),
          output_dsp_delay_(std::make_unique<tabletfx::Delay>(
              static_cast<float>(sample_rate), channels, 2000.0F,
              320.0F, 0.25F, 0.18F)),
          output_dsp_reverb_(std::make_unique<tabletfx::DattorroReverb>(
              static_cast<float>(sample_rate), channels)),
          output_dsp_spring_reverb_(std::make_unique<tabletfx::SpringReverb>(
              static_cast<float>(sample_rate), channels)),
          output_dsp_spread_(channels == 2U
              ? std::make_unique<tabletfx::Enhancer>(
                    static_cast<float>(sample_rate), channels)
              : nullptr),
          prime_global_eq_(static_cast<float>(sample_rate)),
          signal_controls_(static_cast<float>(sample_rate)),
          pre_pedal_pitch_engine_(static_cast<float>(sample_rate), max_frames),
          tuner_(static_cast<float>(sample_rate)),
          input_meter_(0.999F, static_cast<float>(sample_rate), false),
          output_meter_(0.999F, static_cast<float>(sample_rate)),
          cabinet_ir_(static_cast<float>(sample_rate),
                      static_cast<std::uint16_t>(channels)),
          octave_divider_(static_cast<float>(sample_rate),
                          static_cast<std::uint16_t>(channels)),
          double_take_(static_cast<float>(sample_rate),
                       static_cast<std::uint16_t>(channels)),
          eq5_graphic_(static_cast<float>(sample_rate),
                       static_cast<std::uint16_t>(channels)),
          xr1_global_eq_(static_cast<float>(sample_rate),
                         static_cast<std::uint16_t>(channels)),
          xr1_global_output_eq_(static_cast<float>(sample_rate),
                                static_cast<std::uint16_t>(channels)),
          stadium_seven_band_peq_(static_cast<float>(sample_rate),
                                  static_cast<std::uint16_t>(channels)),
          optical_tremolo_(std::make_unique<tabletfx::OpticalTremolo>(
              static_cast<float>(sample_rate))),
          fractal_bias_trem_(static_cast<float>(sample_rate)),
          vibratone_(static_cast<float>(sample_rate),
                     static_cast<std::uint16_t>(channels)),
          uni_verse_vibe_(static_cast<float>(sample_rate),
                          static_cast<std::uint16_t>(channels), {},
                          tabletfx::VibeModel::UniVerse),
          four_osc_generator_(static_cast<float>(sample_rate)),
          poly_detune_(static_cast<float>(sample_rate),
                       static_cast<std::uint16_t>(channels)),
          pedal_detune_(static_cast<float>(sample_rate),
                        static_cast<std::uint16_t>(channels)),
          mutant_filter_(static_cast<float>(sample_rate),
                         static_cast<std::uint16_t>(channels)),
          tone_master_pro_3d_chorus_(static_cast<float>(sample_rate),
                                     static_cast<std::uint16_t>(channels)),
          fractal_surround_delay_(static_cast<float>(sample_rate)),
          fender_memory_delay_(std::make_unique<tabletfx::ModulatedDelay>(
              static_cast<float>(sample_rate),
              static_cast<std::uint16_t>(channels), 2000.0F)),
          tone_master_small_hall_(
              std::make_unique<tabletfx::ToneMasterSmallHallReverb>(
                  static_cast<float>(sample_rate),
                  static_cast<std::uint16_t>(channels))),
          tone_master_modulated_large_hall_(
              std::make_unique<tabletfx::ToneMasterModulatedLargeHallReverb>(
                  static_cast<float>(sample_rate),
                  static_cast<std::uint16_t>(channels))),
          pitch_ring_mod_(std::make_unique<tabletfx::effects::PitchRingMod>(
              static_cast<float>(sample_rate),
              static_cast<std::uint16_t>(channels))),
          resonator_(std::make_unique<tabletfx::Resonator>(
              static_cast<float>(sample_rate))),
          studio_pan_delay_(std::make_unique<tabletfx::StudioPanDelay>(
              static_cast<float>(sample_rate),
              tabletfx::StudioPanDelayParameters{.bypass = true})),
          essex_vibe_(std::make_unique<tabletfx::EssexVibe>(
              static_cast<float>(sample_rate))) {
        input_gate_detector_release_coefficient_ = std::exp(
            -1.0F / (static_cast<float>(sample_rate_) *
                     kGlobalInputGateDetectorReleaseMs * 0.001F));
        input_gate_attack_coefficient_ = std::exp(
            -1.0F / (static_cast<float>(sample_rate_) *
                     kGlobalInputGateAttackMs * 0.001F));
        input_gate_release_coefficient_ = std::exp(
            -1.0F / (static_cast<float>(sample_rate_) *
                     kGlobalInputGateReleaseMs * 0.001F));
        input_gate_hold_duration_samples_ = static_cast<std::size_t>(
            std::llround(static_cast<double>(sample_rate_) *
                         kGlobalInputGateHoldMs * 0.001));
        (void)set_input_gate_threshold_db(kGlobalInputGateDefaultDb);
        block_mix_percentages_.fill(
            tabletfx::audio::kDefaultBlockMixPercent);
        tabletfx::XR1GlobalEQParameters output_eq_defaults;
        output_eq_defaults.bypass = true;
        xr1_global_output_eq_.configure(output_eq_defaults);
        output_dsp_delay_->configure_trails_on_bypass(true);
        effects_.reserve(126);
        effects_.push_back({std::make_unique<tabletfx::Gain>(
                                0.0F, static_cast<float>(sample_rate), 10.0F),
                            false});
        effects_.push_back({std::make_unique<tabletfx::VolumePedal>(
                                static_cast<float>(sample_rate)),
                            true});
        effects_.push_back({std::make_unique<tabletfx::LiveCutoff<tabletfx::HighPassFilter>>(
                                static_cast<float>(sample_rate), channels, 80.0F),
                            false});
        effects_.push_back({std::make_unique<tabletfx::LiveCutoff<tabletfx::LowPassFilter>>(
                                static_cast<float>(sample_rate), channels, 12000.0F),
                            false});
        effects_.push_back({std::make_unique<tabletfx::NoiseGate>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::PedalCompressor>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::Compressor>(
                                static_cast<float>(sample_rate)),
                            true});
        effects_.push_back({std::make_unique<tabletfx::Wah>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::EnvelopeWah>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::CleanBoost>(
                                0.0F, static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::TransparentOverdrive>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::MidFocusedOverdrive>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::HighGainDistortion>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::RoundFuzz>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::SoftDrive>(3.0F), false});
        effects_.push_back({std::make_unique<tabletfx::Tremolo>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::Chorus>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::Flanger>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::Phaser>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::Vibrato>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::LiveThreeBandEQ>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::Delay>(
                                static_cast<float>(sample_rate), channels,
                                tabletfx::standard_delay_maximum_ms,
                                350.0F, 0.25F, 0.25F, true),
                            false});
        effects_.push_back({std::make_unique<tabletfx::PolyPitchShifter>(
                                static_cast<float>(sample_rate), channels, 24.0F),
                            false});
        effects_.push_back({std::make_unique<tabletfx::OpticalCompressor>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::FetCompressor>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::GuitarGraphicEQ>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::LiveBassGraphicEQ>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::LiveShelfTiltEQ>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::RoomReverb>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::HallReverb>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::PlateReverb>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::SpringReverb>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::AutoSwell>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::RotarySpeaker>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::RingModulator>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::RhythmicSlicer>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::StepFilter>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::NotchFilter>(
                                static_cast<float>(sample_rate)),
                            false});
        auto reverse_delay = std::make_unique<tabletfx::ReverseDelay>(
            static_cast<float>(sample_rate), channels);
        reverse_delay->set_enabled(false);
        effects_.push_back({std::move(reverse_delay), false});
        effects_.push_back({std::make_unique<tabletfx::DuckingDelay>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::ModulatedDelay>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::FilteredDelay>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::SweepDelay>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::FormantFilter>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::HarmonicResonator>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::MultibandCompressor>(
                                static_cast<float>(sample_rate), channels,
                                tabletfx::MultibandCompressorParameters{}),
                            false});
        effects_.push_back({std::make_unique<tabletfx::BitCrusher>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::DimensionChorus>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::TripleDoubleChorus>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::FourBandResonator>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::DiatonicHarmonizer>(
                                static_cast<float>(sample_rate), 14),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::PitchArpeggiator>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::MonoGuitarSynth>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::NoteGenerator>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::GrainDelay>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::PitchFeedbackDelay>(
                                static_cast<float>(sample_rate), channels, 6000.0F),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::FeedbackGenerator>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::ShimmerReverb>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::ConvolutionReverb>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::FiveBandParametricEQ>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::Looper>(channels), false});
        effects_.push_back({std::make_unique<tabletfx::Enhancer>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::ResonantDelay>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::HarmonicTremolo>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::AutoSwellDelay>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::ShufflingLooper>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::TenTapDelay>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::AutoPan>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::MegatapDelay>(
                                static_cast<float>(sample_rate), 5000.0F),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::DeEsser>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::DualEngineDistortion>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::Vibe>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::MultiDelay>(
                                static_cast<float>(sample_rate), 2000.0F),
                            false});
        effects_.push_back({std::make_unique<tabletfx::PortaPreamp>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::PitchSequence>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::RhythmTapDelay>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::PlexDelay>(
                                static_cast<float>(sample_rate), 2000.0F),
                            false});
        effects_.push_back({std::make_unique<tabletfx::CelestialReverb>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::FractalThreeVoiceSynth>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::CloudReverb>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::MercatorDistortion>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::ManualThruZeroFlanger>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::Octobot>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::AmRingMod>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::TapeEcho>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::OctaveFuzz>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::StereoCrossover>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::ProjectAshevillePattrn>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::RockBoxDistortion>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::RockBoxBoost>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::StereoPanner>(
                                static_cast<float>(sample_rate)),
                            false});
        effects_.push_back({std::make_unique<tabletfx::effects::PolySustain>(
                                static_cast<float>(sample_rate), channels),
                            false});
        effects_.push_back({std::make_unique<tabletfx::StepFilterDelay>(
                                static_cast<float>(sample_rate), channels, 2000.0F),
                            false});
        effects_.push_back({std::make_unique<tabletfx::VolumePan>(), false});
        stereo_filter_ = std::make_unique<tabletfx::StereoFilter>(
            static_cast<float>(sample_rate));
        step_tremolo_ = std::make_unique<tabletfx::StepTremolo>(
            static_cast<float>(sample_rate));
        deluxe_looper_ = std::make_unique<tabletfx::DeluxeLooper>(
            channels, static_cast<float>(sample_rate));
        chromatic_pitch_delay_ =
            std::make_unique<tabletfx::ChromaticPitchDelay>(
                static_cast<float>(sample_rate), channels);
        fast_hard_gate_ = std::make_unique<tabletfx::FastHardGate>(
            static_cast<float>(sample_rate));
        tesselator_delay_ = std::make_unique<tabletfx::TesselatorDelay>(
            static_cast<float>(sample_rate));
        acoustic_simulator_ = std::make_unique<tabletfx::AcousticSimulator>(
            static_cast<float>(sample_rate));
        bass_attack_softener_ =
            std::make_unique<tabletfx::BassAttackSoftener>(
                static_cast<float>(sample_rate));
        pick_burst_ = std::make_unique<tabletfx::PickBurst>(
            static_cast<float>(sample_rate));
        porta_box424_ = std::make_unique<tabletfx::PortaBox424>(
            static_cast<float>(sample_rate));
        prime_eleven_reverb_ = std::make_unique<tabletfx::PrimeElevenReverb>(
            static_cast<float>(sample_rate),
            static_cast<std::uint16_t>(channels));
        prime_bbd_delay_ = std::make_unique<tabletfx::PrimeBbdDelay>(
            static_cast<float>(sample_rate));
        feedbacker_ = std::make_unique<tabletfx::effects::Feedbacker>(
            static_cast<float>(sample_rate),
            static_cast<std::uint16_t>(channels));
        reverse_reverb_ = std::make_unique<tabletfx::effects::ReverseReverb>(
            static_cast<float>(sample_rate),
            static_cast<std::uint16_t>(channels));
        barber_pole_phaser_ = std::make_unique<tabletfx::BarberPolePhaser>(
            static_cast<float>(sample_rate),
            static_cast<std::uint16_t>(channels));
    }

    [[nodiscard]] std::size_t effect_count() const noexcept {
        return effects_.size() + 74; // Optional IDs through 167 are exposed here.
    }

    bool acoustic_simulator_enabled_ = false;
    bool bass_attack_softener_enabled_ = false;
    bool pick_burst_enabled_ = false;
    bool porta_box424_enabled_ = false;
    bool prime_eleven_reverb_enabled_ = false;
    bool prime_bbd_delay_enabled_ = false;
    bool reverse_reverb_enabled_ = false;
    bool barber_pole_phaser_enabled_ = false;
    bool fractal_custom_shifter_enabled_ = false;
    bool feedbacker_enabled_ = false;

    [[nodiscard]] float* input_data() noexcept { return input_.data(); }
    [[nodiscard]] float* work_data() noexcept { return work_.data(); }
    [[nodiscard]] float* output_data() noexcept { return output_.data(); }

    void process_tuner() noexcept {
        if (frames_ == 0) return;
        const std::size_t samples = static_cast<std::size_t>(frames_) * channels_;
        tuner_.analyze(std::span<const float>(input_.data(), samples), channels_);
    }

    [[nodiscard]] bool set_enabled(std::uint32_t index, bool enabled) noexcept {
        if (index == effects_.size()) {
            output_gain_enabled_ = enabled;
            return true;
        }
        if (index == effects_.size() + 1) {
            output_limiter_enabled_ = enabled;
            return true;
        }
        if (index == 96U) {
            stereo_filter_enabled_ = enabled;
            return true;
        }
        if (index == 97U) {
            step_tremolo_enabled_ = enabled;
            return true;
        }
        if (index == 98U) {
            deluxe_looper_enabled_ = enabled;
            return true;
        }
        if (index == 99U) {
            chromatic_pitch_delay_enabled_ = enabled;
            if (!enabled && !chromatic_pitch_delay_->parameters().spillover) {
                chromatic_pitch_delay_->reset();
            }
            return true;
        }
        if (index == 100U) {
            cabinet_ir_enabled_ = enabled;
            if (!enabled) cabinet_ir_.reset();
            return true;
        }
        if (index == 101U) {
            octave_divider_enabled_ = enabled;
            if (!enabled) octave_divider_.reset();
            return true;
        }
        if (index == 102U) {
            double_take_enabled_ = enabled;
            if (!enabled) double_take_.reset();
            return true;
        }
        if (index == 103U) {
            eq5_graphic_enabled_ = enabled;
            if (!enabled) eq5_graphic_.reset();
            return true;
        }
        if (index == 104U) {
            optical_tremolo_enabled_ = enabled;
            if (!enabled) optical_tremolo_->reset();
            return true;
        }
        if (index == 105U) {
            fractal_bias_trem_enabled_ = enabled;
            if (!enabled) fractal_bias_trem_.reset();
            return true;
        }
        if (index == 106U) {
            vibratone_enabled_ = enabled;
            if (!enabled) vibratone_.reset();
            return true;
        }
        if (index == 107U) {
            uni_verse_vibe_enabled_ = enabled;
            if (!enabled) uni_verse_vibe_.reset();
            return true;
        }
        if (index == 108U) {
            four_osc_generator_enabled_ = enabled;
            if (!enabled) four_osc_generator_.reset();
            return true;
        }
        if (index == 109U) {
            poly_detune_enabled_ = enabled;
            if (!enabled) poly_detune_.reset();
            return true;
        }
        if (index == 110U) {
            pedal_detune_enabled_ = enabled;
            if (!enabled) pedal_detune_.reset();
            return true;
        }
        if (index == 111U) {
            mutant_filter_enabled_ = enabled;
            if (!enabled) mutant_filter_.reset();
            return true;
        }
        if (index == 112U) {
            if (enabled && !ensure_fractal_chromatic_pitch()) return false;
            if (enabled) apply_fractal_chromatic_pitch_parameters();
            fractal_chromatic_pitch_enabled_ = enabled;
            if (!enabled && fractal_chromatic_pitch_ &&
                fractal_chromatic_pitch_->parameters().bypass_mode ==
                    tabletfx::FractalChromaticPitchBypassMode::Thru) {
                fractal_chromatic_pitch_->reset();
            }
            return true;
        }
        if (index == 113U) {
            xr1_global_eq_enabled_ = enabled;
            if (!enabled) xr1_global_eq_.reset();
            return true;
        }
        if (index == 114U) {
            stadium_seven_band_peq_enabled_ = enabled;
            if (!enabled) stadium_seven_band_peq_.reset();
            return true;
        }
        if (index == 115U) {
            if (enabled && !ensure_fractal_diatonic_harmonizer()) return false;
            fractal_diatonic_harmonizer_enabled_ = enabled;
            if (fractal_diatonic_harmonizer_) {
                fractal_diatonic_harmonizer_->set_enabled(enabled);
            }
            return true;
        }
        if (index == 116U) {
            tone_master_pro_3d_chorus_enabled_ = enabled;
            if (!enabled) tone_master_pro_3d_chorus_.reset();
            return true;
        }
        if (index == 117U) {
            fractal_surround_delay_enabled_ = enabled;
            if (!enabled) fractal_surround_delay_.reset();
            return true;
        }
        if (index == 118U) {
            if (!enabled && !fender_memory_delay_->parameters().spillover) {
                fender_memory_delay_->reset();
            }
            fender_memory_delay_enabled_ = enabled;
            return true;
        }
        if (index == 119U) {
            if (!enabled && !tone_master_small_hall_->parameters().spillover) {
                tone_master_small_hall_->reset();
            }
            tone_master_small_hall_enabled_ = enabled;
            return true;
        }
        if (index == 120U) {
            if (!enabled &&
                !tone_master_modulated_large_hall_->parameters().spillover) {
                tone_master_modulated_large_hall_->reset();
            }
            tone_master_modulated_large_hall_enabled_ = enabled;
            return true;
        }
        if (index == 121U) {
            if (!enabled) pitch_ring_mod_->reset();
            pitch_ring_mod_enabled_ = enabled;
            return true;
        }
        if (index == 122U) {
            resonator_enabled_ = enabled;
            return true;
        }
        if (index == 123U) {
            if (enabled && !studio_pan_delay_->prepare()) return false;
            studio_pan_delay_enabled_ = enabled;
            studio_pan_delay_->set_bypass(!enabled);
            return true;
        }
        if (index == 124U) {
            if (!enabled) essex_vibe_->reset();
            essex_vibe_enabled_ = enabled;
            return true;
        }
        if (index == 125U) {
            if (!enabled) {
                euclidean_delay_enabled_ = false;
                if (euclidean_delay_ && !euclidean_delay_parameters_.trails) {
                    euclidean_delay_->reset();
                }
                return true;
            }
            if (!euclidean_delay_) {
                try {
                    euclidean_delay_ =
                        std::make_unique<tabletfx::EuclideanDelay>(
                            static_cast<float>(sample_rate_),
                            euclidean_delay_parameters_);
                } catch (...) {
                    euclidean_delay_enabled_ = false;
                    return false;
                }
            } else {
                euclidean_delay_->configure(euclidean_delay_parameters_);
            }
            euclidean_delay_enabled_ = true;
            return true;
        }
        if (index == 126U) {
            if (!enabled) {
                synth_texture_reverb_enabled_ = false;
                if (synth_texture_reverb_ &&
                    !synth_texture_reverb_parameters_.spillover) {
                    synth_texture_reverb_->reset();
                }
                return true;
            }
            if (!synth_texture_reverb_) {
                try {
                    synth_texture_reverb_ = std::make_unique<
                        tabletfx::effects::SynthTextureReverb>(
                            static_cast<float>(sample_rate_), channels_,
                            synth_texture_reverb_parameters_);
                } catch (...) {
                    synth_texture_reverb_enabled_ = false;
                    return false;
                }
            } else {
                synth_texture_reverb_->configure(
                    synth_texture_reverb_parameters_);
            }
            synth_texture_reverb_enabled_ = true;
            return true;
        }
        if (index == 127U) {
            if (!enabled) {
                prime_drum_machine_enabled_ = false;
                if (prime_drum_machine_) {
                    prime_drum_machine_->reset();
                }
                return true;
            }
            if (!prime_drum_machine_) {
                try {
                    prime_drum_machine_ = std::make_unique<
                        tabletfx::effects::DrumMachine>(
                            static_cast<float>(sample_rate_), channels_,
                            prime_drum_machine_parameters_);
                } catch (...) {
                    prime_drum_machine_enabled_ = false;
                    return false;
                }
            }
            prime_drum_machine_enabled_ = true;
            return true;
        }
        if (index == 128U) {
            fast_hard_gate_enabled_ = enabled;
            if (!enabled) fast_hard_gate_->reset();
            return true;
        }
        if (index == 129U) {
            if (enabled && !plex_verb_) {
                try {
                    plex_verb_ = std::make_unique<tabletfx::PlexVerb>(
                        static_cast<float>(sample_rate_), channels_,
                        plex_verb_parameters_);
                } catch (...) {
                    plex_verb_enabled_ = false;
                    return false;
                }
            }
            plex_verb_enabled_ = enabled;
            if (!enabled && plex_verb_ &&
                !plex_verb_parameters_.spillover) {
                plex_verb_->reset();
            }
            return true;
        }
        if (index == 130U) {
            if (enabled && !muff_fuzz_) {
                try {
                    muff_fuzz_ = std::make_unique<tabletfx::MuffFuzz>(
                        static_cast<float>(sample_rate_), muff_fuzz_parameters_);
                } catch (...) {
                    return false;
                }
            }
            muff_fuzz_enabled_ = enabled;
            if (!enabled && muff_fuzz_) muff_fuzz_->reset();
            return true;
        }
        if (index == 131U) {
            if (enabled && !glooper_) {
                try {
                    glooper_ = std::make_unique<tabletfx::effects::Glooper>(
                        static_cast<float>(sample_rate_), channels_);
                } catch (...) {
                    glooper_enabled_ = false;
                    return false;
                }
                configure_glooper(glooper_parameters_.data());
            }
            glooper_enabled_ = enabled;
            if (!enabled && glooper_) glooper_->reset();
            return true;
        }
        if (index == 132U) {
            if (enabled && !ladder_filter_) {
                try {
                    ladder_filter_ = std::make_unique<tabletfx::LadderFilter>(
                        static_cast<float>(sample_rate_));
                } catch (...) {
                    ladder_filter_enabled_ = false;
                    return false;
                }
                configure_ladder_filter(ladder_filter_parameters_.data());
            }
            ladder_filter_enabled_ = enabled;
            if (!enabled && ladder_filter_) ladder_filter_->reset();
            return true;
        }
        if (index == 133U) {
            if (enabled && !stereo_harmonic_tremolo_) {
                try {
                    stereo_harmonic_tremolo_ =
                        std::make_unique<tabletfx::StereoHarmonicTremolo>(
                            static_cast<float>(sample_rate_));
                } catch (...) {
                    stereo_harmonic_tremolo_enabled_ = false;
                    return false;
                }
                configure_stereo_harmonic_tremolo(
                    stereo_harmonic_tremolo_parameters_.data());
            }
            stereo_harmonic_tremolo_enabled_ = enabled;
            if (!enabled && stereo_harmonic_tremolo_) {
                stereo_harmonic_tremolo_->reset();
            }
            return true;
        }
        if (index == 134U) {
            if (enabled && !ratchet_) {
                try {
                    ratchet_ = std::make_unique<tabletfx::effects::Ratchet>(
                        static_cast<float>(sample_rate_), channels_);
                } catch (...) {
                    return false;
                }
                configure_ratchet(ratchet_parameters_.data());
            }
            if (ratchet_) ratchet_->set_enabled(enabled);
            return true;
        }
        if (index == 135U) {
            if (enabled && !nonlinear_reverb_) {
                try {
                    nonlinear_reverb_ =
                        std::make_unique<tabletfx::effects::NonlinearReverb>(
                            static_cast<float>(sample_rate_), channels_);
                } catch (...) {
                    nonlinear_reverb_enabled_ = false;
                    return false;
                }
                configure_nonlinear_reverb(
                    nonlinear_reverb_parameters_.data());
            }
            nonlinear_reverb_enabled_ = enabled;
            return true;
        }
        if (index == 136U) {
            if (enabled && !heliosphere_delay_) {
                try {
                    heliosphere_delay_ =
                        std::make_unique<tabletfx::effects::HeliosphereDelay>(
                            static_cast<float>(sample_rate_), channels_);
                } catch (...) {
                    heliosphere_delay_enabled_ = false;
                    return false;
                }
                configure_heliosphere_delay(
                    heliosphere_delay_parameters_.data());
            }
            heliosphere_delay_enabled_ = enabled;
            return true;
        }
        if (index == 137U) {
            if (enabled && !dynamic_bloom_) {
                try {
                    dynamic_bloom_ =
                        std::make_unique<tabletfx::effects::DynamicBloomReverb>(
                            static_cast<float>(sample_rate_), channels_);
                } catch (...) {
                    dynamic_bloom_enabled_ = false;
                    return false;
                }
                configure_dynamic_bloom(dynamic_bloom_parameters_.data());
            }
            dynamic_bloom_enabled_ = enabled;
            return true;
        }
        if (index == 138U) {
            if (enabled && !crystal_echoes_) {
                try {
                    crystal_echoes_ = std::make_unique<tabletfx::CrystalEchoes>(
                        static_cast<float>(sample_rate_));
                } catch (...) {
                    crystal_echoes_enabled_ = false;
                    return false;
                }
                configure_crystal_echoes(crystal_echoes_parameters_.data());
            }
            crystal_echoes_enabled_ = enabled;
            return true;
        }
        if (index == 139U) {
            if (enabled && !crisscross_delay_) {
                try {
                    crisscross_delay_ = std::make_unique<tabletfx::CrisscrossDelay>(
                        static_cast<float>(sample_rate_));
                } catch (...) {
                    crisscross_delay_enabled_ = false;
                    return false;
                }
                configure_crisscross_delay(crisscross_delay_parameters_.data());
            }
            crisscross_delay_enabled_ = enabled;
            return true;
        }
        if (index == 140U) {
            if (!tesselator_delay_) return false;
            tesselator_delay_->set_enabled(enabled);
            return true;
        }
        if (index == 141U) {
            if (!acoustic_simulator_) return false;
            acoustic_simulator_enabled_ = enabled;
            return true;
        }
        if (index == kBassAttackSoftenerIndex) {
            if (!bass_attack_softener_) return false;
            bass_attack_softener_enabled_ = enabled;
            return true;
        }
        if (index == kPickBurstIndex) {
            if (!pick_burst_) return false;
            pick_burst_enabled_ = enabled;
            return true;
        }
        if (index == 142U) {
            if (!porta_box424_) return false;
            porta_box424_enabled_ = enabled;
            return true;
        }
        if (index == 143U) {
            if (!prime_eleven_reverb_) return false;
            prime_eleven_reverb_enabled_ = enabled;
            return true;
        }
        if (index == 144U) {
            if (!reverse_reverb_) return false;
            reverse_reverb_enabled_ = enabled;
            return true;
        }
        if (index == 145U) {
            if (!barber_pole_phaser_) return false;
            barber_pole_phaser_enabled_ = enabled;
            return true;
        }
        if (index == 146U) {
            if (enabled && !ensure_fractal_custom_shifter()) return false;
            fractal_custom_shifter_enabled_ = enabled;
            if (fractal_custom_shifter_) {
                fractal_custom_shifter_->set_enabled(enabled);
            }
            return true;
        }
        if (index == 147U) {
            if (!prime_bbd_delay_) return false;
            if (!enabled && prime_bbd_delay_enabled_) {
                prime_bbd_delay_->reset();
            }
            prime_bbd_delay_enabled_ = enabled;
            return true;
        }
        if (index == 148U) {
            if (!feedbacker_) return false;
            feedbacker_enabled_ = enabled;
            return true;
        }
        if (index == 149U) {
            if (enabled && !shimmer_verb_) {
                try {
                    shimmer_verb_ = std::make_unique<tabletfx::ShimmerVerb>(
                        static_cast<float>(sample_rate_), shimmer_verb_parameters_);
                } catch (...) {
                    shimmer_verb_enabled_ = false;
                    return false;
                }
            }
            shimmer_verb_enabled_ = enabled;
            if (!enabled && shimmer_verb_ &&
                !shimmer_verb_parameters_.spillover) {
                shimmer_verb_->reset();
            }
            return true;
        }
        if (index == 150U) {
            if (enabled && !xr1_wow_flutter_) {
                try {
                    xr1_wow_flutter_ =
                        std::make_unique<tabletfx::Xr1WowFlutter>(
                            static_cast<float>(sample_rate_), channels_,
                            xr1_wow_flutter_parameters_);
                } catch (...) {
                    xr1_wow_flutter_enabled_ = false;
                    return false;
                }
            }
            xr1_wow_flutter_enabled_ = enabled;
            if (!enabled && xr1_wow_flutter_) xr1_wow_flutter_->reset();
            return true;
        }
        if (index == 151U) {
            if (enabled && !mice_distortion_) {
                try {
                    mice_distortion_ = std::make_unique<tabletfx::MiceDistortion>(
                        static_cast<float>(sample_rate_),
                        mice_distortion_parameters_);
                } catch (...) {
                    mice_distortion_enabled_ = false;
                    return false;
                }
            }
            mice_distortion_enabled_ = enabled;
            if (!enabled && mice_distortion_) mice_distortion_->reset();
            return true;
        }
        if (index == 152U) {
            if (enabled && !twelve_string_doubler_) {
                try {
                    twelve_string_doubler_ = std::make_unique<
                        tabletfx::TwelveStringDoubler>(
                            static_cast<float>(sample_rate_), channels_,
                            twelve_string_doubler_parameters_);
                } catch (...) {
                    twelve_string_doubler_enabled_ = false;
                    return false;
                }
            }
            twelve_string_doubler_enabled_ = enabled;
            if (!enabled && twelve_string_doubler_) twelve_string_doubler_->reset();
            return true;
        }
        if (index == 153U) {
            if (enabled && !audio_driven_synth_) {
                try {
                    audio_driven_synth_ =
                        std::make_unique<tabletfx::AudioDrivenSynth>(
                            static_cast<float>(sample_rate_),
                            audio_driven_synth_parameters_);
                } catch (...) {
                    audio_driven_synth_enabled_ = false;
                    return false;
                }
            }
            audio_driven_synth_enabled_ = enabled;
            if (!enabled && audio_driven_synth_) audio_driven_synth_->reset();
            return true;
        }
        if (index == 154U) {
            if (enabled && !tone_master_tube_bias_tremolo_) {
                try {
                    tone_master_tube_bias_tremolo_ = std::make_unique<
                        tabletfx::ToneMasterTubeBiasTremolo>(
                            static_cast<float>(sample_rate_),
                            tone_master_tube_bias_tremolo_parameters_);
                } catch (...) {
                    tone_master_tube_bias_tremolo_enabled_ = false;
                    return false;
                }
            }
            tone_master_tube_bias_tremolo_enabled_ = enabled;
            if (!enabled && tone_master_tube_bias_tremolo_) {
                tone_master_tube_bias_tremolo_->reset();
            }
            return true;
        }
        if (index == 155U) {
            if (enabled && !spectral_reverb_) {
                try {
                    spectral_reverb_ = std::make_unique<
                        tabletfx::effects::SpectralReverb>(
                            static_cast<float>(sample_rate_), channels_,
                            spectral_reverb_parameters_);
                } catch (...) {
                    spectral_reverb_enabled_ = false;
                    return false;
                }
            }
            spectral_reverb_enabled_ = enabled;
            if (!enabled && spectral_reverb_ &&
                !spectral_reverb_parameters_.spillover) {
                spectral_reverb_->reset();
            }
            return true;
        }
        if (index == 156U) {
            if (enabled && !chamber_reverb_) {
                try {
                    chamber_reverb_ = std::make_unique<tabletfx::ChamberReverb>(
                        static_cast<float>(sample_rate_), channels_,
                        chamber_reverb_parameters_);
                } catch (...) {
                    chamber_reverb_enabled_ = false;
                    return false;
                }
            }
            chamber_reverb_enabled_ = enabled;
            if (!enabled && chamber_reverb_ &&
                !chamber_reverb_parameters_.spillover) {
                chamber_reverb_->reset();
            }
            return true;
        }
        if (index == 157U) {
            if (enabled && !greer_lightspeed_) {
                try {
                    greer_lightspeed_ = std::make_unique<
                        tabletfx::GreerLightspeed>(
                            static_cast<float>(sample_rate_),
                            greer_lightspeed_parameters_);
                } catch (...) {
                    greer_lightspeed_enabled_ = false;
                    return false;
                }
            }
            greer_lightspeed_enabled_ = enabled;
            if (!enabled && greer_lightspeed_) greer_lightspeed_->reset();
            return true;
        }
        if (index == 158U) {
            if (enabled && !gate_expander_) {
                try {
                    gate_expander_ = std::make_unique<tabletfx::GateExpander>(
                        static_cast<float>(sample_rate_),
                        gate_expander_parameters_);
                } catch (...) {
                    gate_expander_enabled_ = false;
                    return false;
                }
            }
            gate_expander_enabled_ = enabled;
            if (!enabled && gate_expander_) {
                gate_expander_->reset();
            }
            return true;
        }
        if (index == 159U) {
            if (enabled && !adaptive_noise_reducer_) {
                try {
                    adaptive_noise_reducer_ =
                        std::make_unique<tabletfx::AdaptiveNoiseReducer>(
                            static_cast<float>(sample_rate_),
                            adaptive_noise_reducer_parameters_);
                } catch (...) {
                    adaptive_noise_reducer_enabled_ = false;
                    return false;
                }
            }
            adaptive_noise_reducer_enabled_ = enabled;
            if (!enabled && adaptive_noise_reducer_) {
                adaptive_noise_reducer_->reset();
            }
            return true;
        }
        if (index == 160U) {
            if (enabled && !grunt_boost_) {
                try {
                    grunt_boost_ = std::make_unique<tabletfx::GruntBoost>(
                        static_cast<float>(sample_rate_),
                        grunt_boost_parameters_);
                } catch (...) {
                    grunt_boost_enabled_ = false;
                    return false;
                }
            }
            grunt_boost_enabled_ = enabled;
            if (!enabled && grunt_boost_) {
                grunt_boost_->reset();
            }
            return true;
        }
        if (index == 161U) {
            if (enabled && !treble_booster_) {
                try {
                    treble_booster_ = std::make_unique<tabletfx::TrebleBooster>(
                        static_cast<float>(sample_rate_),
                        treble_booster_parameters_);
                } catch (...) {
                    treble_booster_enabled_ = false;
                    return false;
                }
            }
            treble_booster_enabled_ = enabled;
            if (!enabled && treble_booster_) {
                treble_booster_->reset();
            }
            return true;
        }
        if (index == kDattorroReverbIndex) {
            if (enabled && !dattorro_reverb_) {
                try {
                    dattorro_reverb_ = std::make_unique<
                        tabletfx::DattorroReverb>(
                            static_cast<float>(sample_rate_), channels_,
                            dattorro_reverb_parameters_);
                } catch (...) {
                    dattorro_reverb_enabled_ = false;
                    return false;
                }
            }
            dattorro_reverb_enabled_ = enabled;
            // Keep the delay and filter state intact on bypass so the tank
            // continues producing its tail and can be re-enabled smoothly.
            return true;
        }
        if (index == kThreeBandDriveIndex) {
            if (enabled && !three_band_drive_) {
                try {
                    three_band_drive_ = std::make_unique<
                        tabletfx::ThreeBandDrive>(
                            static_cast<float>(sample_rate_), channels_);
                    three_band_drive_->set_parameters(
                        three_band_drive_parameters_);
                } catch (...) {
                    three_band_drive_enabled_ = false;
                    return false;
                }
            }
            three_band_drive_enabled_ = enabled;
            return true;
        }
        if (index == kReelDistortedIndex) {
            if (enabled && !reel_distorted_) {
                try {
                    reel_distorted_ = std::make_unique<
                        tabletfx::ReelDistorted>(
                            static_cast<float>(sample_rate_),
                            reel_distorted_parameters_);
                } catch (...) {
                    reel_distorted_enabled_ = false;
                    return false;
                }
            }
            reel_distorted_enabled_ = enabled;
            if (!enabled && reel_distorted_) reel_distorted_->reset();
            return true;
        }
        if (index == kBritViceroyIndex) {
            if (enabled && !brit_viceroy_) {
                try {
                    brit_viceroy_ = std::make_unique<tabletfx::BritViceroy>(
                        static_cast<float>(sample_rate_),
                        brit_viceroy_parameters_);
                } catch (...) {
                    brit_viceroy_enabled_ = false;
                    return false;
                }
            }
            brit_viceroy_enabled_ = enabled;
            if (!enabled && brit_viceroy_) brit_viceroy_->reset();
            return true;
        }
        if (index >= effects_.size()) {
            return false;
        }
        if ((index >= 28U && index <= 31U) && effects_[index].enabled && !enabled) {
            bool spillover = false;
            switch (index) {
            case 28U:
                spillover = static_cast<tabletfx::RoomReverb*>(
                    effects_[index].effect.get())->parameters().spillover;
                break;
            case 29U:
                spillover = static_cast<tabletfx::HallReverb*>(
                    effects_[index].effect.get())->parameters().spillover;
                break;
            case 30U:
                spillover = static_cast<tabletfx::PlateReverb*>(
                    effects_[index].effect.get())->parameters().spillover;
                break;
            case 31U:
                spillover = static_cast<tabletfx::SpringReverb*>(
                    effects_[index].effect.get())->parameters().spillover;
                break;
            default:
                break;
            }
            if (!spillover) effects_[index].effect->reset();
        }
        if ((index == 20U || index == 32U) && effects_[index].enabled && !enabled) {
            effects_[index].effect->reset();
        }
        if (index == 49U && effects_[index].enabled && !enabled) {
            effects_[index].effect->reset();
        }
        if (index == 38U) {
            static_cast<tabletfx::ReverseDelay*>(effects_[index].effect.get())
                ->set_enabled(enabled);
        }
        if (index == 64U) {
            static_cast<tabletfx::AutoSwellDelay*>(effects_[index].effect.get())
                ->set_enabled(enabled);
        }
        if (index == 50U) {
            auto* harmony = static_cast<tabletfx::effects::DiatonicHarmonizer*>(
                effects_[index].effect.get());
            harmony->set_enabled(enabled);
            if (enabled && !effects_[index].enabled && frames_ != 0)
                harmony->begin_live_activation();
        }
        if (index == 51U && effects_[index].enabled != enabled) {
            auto* arp = static_cast<tabletfx::effects::PitchArpeggiator*>(effects_[index].effect.get());
            if (!enabled) arp->reset();
            else if (frames_ != 0) arp->begin_live_activation();
        }
        if (index == 52U && effects_[index].enabled && !enabled) {
            effects_[index].effect->reset();
        }
        if (index == 55U && effects_[index].enabled && !enabled) {
            effects_[index].effect->reset();
        }
        if (index == 56U && effects_[index].enabled && !enabled) {
            effects_[index].effect->reset();
        }
        if (index == 57U && effects_[index].enabled && !enabled &&
            !static_cast<tabletfx::ShimmerReverb*>(
                 effects_[index].effect.get())->parameters().spillover) {
            effects_[index].effect->reset();
        }
        if (index == 61U && effects_[index].enabled && !enabled) {
            effects_[index].effect->reset();
        }
        if (index == 62U && effects_[index].enabled && !enabled) {
            effects_[index].effect->reset();
        }
        if (index == 68U && effects_[index].enabled && !enabled) {
            effects_[index].effect->reset();
        }
        if (index == 69U && effects_[index].enabled && !enabled) {
            effects_[index].effect->reset();
        }
        if (index == 70U && effects_[index].enabled && !enabled) {
            effects_[index].effect->reset();
        }
        if (index == 71U && effects_[index].enabled && !enabled) {
            effects_[index].effect->reset();
        }
        if (index == 72U && effects_[index].enabled && !enabled) {
            effects_[index].effect->reset();
        }
        if (index == 74U && effects_[index].enabled != enabled) {
            auto* sequence = static_cast<tabletfx::effects::PitchSequence*>(effects_[index].effect.get());
            if (!enabled) sequence->reset();
            else if (frames_ != 0) sequence->begin_live_activation();
        }
        if (index == 86U && effects_[index].enabled && !enabled) {
            effects_[index].effect->reset();
        }
        if (index == 15U && enabled && !effects_[index].enabled) {
            static_cast<tabletfx::Tremolo*>(effects_[index].effect.get())->engage();
        }
        effects_[index].enabled = enabled;
        return true;
    }

    [[nodiscard]] bool set_phase_invert(std::uint32_t index,
                                        bool enabled) noexcept {
        if (index >= effect_count() || index >= kEffectSlotCapacity) return false;
        const std::size_t word = static_cast<std::size_t>(index / 64U);
        const std::uint64_t bit = std::uint64_t{1} << (index % 64U);
        if (enabled) {
            phase_invert_flags_[word] |= bit;
        } else {
            phase_invert_flags_[word] &= ~bit;
        }
        return true;
    }

    [[nodiscard]] bool set_block_mix_percent(
        std::uint32_t index, std::uint32_t wet_percent) noexcept {
        if (index >= effect_count() || index >= block_mix_percentages_.size() ||
            wet_percent > 100U) return false;
        block_mix_percentages_[index] = static_cast<std::uint8_t>(wet_percent);
        return true;
    }

    [[nodiscard]] std::uint32_t index_capacity_self_test() noexcept {
        constexpr std::uint32_t last_index = kPickBurstIndex;
        constexpr std::uint32_t past_last_index = last_index + 1U;
        if (effect_count() != kEffectSlotCapacity) return 4U;
        if (!set_block_mix_percent(last_index, 73U) ||
            !set_phase_invert(last_index, true)) {
            return 1U;
        }
        const bool last_index_writable =
            block_mix_percentages_[last_index] == 73U &&
            phase_inverted(last_index);
        const bool out_of_range_rejected =
            !set_block_mix_percent(past_last_index, 100U) &&
            !set_phase_invert(past_last_index, true);
        (void)set_block_mix_percent(last_index,
                                    tabletfx::audio::kDefaultBlockMixPercent);
        (void)set_phase_invert(last_index, false);
        if (!last_index_writable) return 2U;
        return out_of_range_rejected ? 0U : 3U;
    }

    [[nodiscard]] std::uint32_t begin(std::uint32_t frames) noexcept {
        block_active_ = false;
        block_finished_ = false;
        nam_processed_this_block_ = false;
        if (frames == 0 || frames > max_frames_) {
            frames_ = 0;
            return 0;
        }
        frames_ = frames;
        block_active_ = true;
        const std::size_t samples = static_cast<std::size_t>(frames) * channels_;
        signal_controls_.process_input(
            std::span<const float>(input_.data(), samples),
            std::span<float>(work_.data(), samples), channels_);
        const bool fractal_guide_enabled =
            fractal_diatonic_harmonizer_enabled_ &&
            fractal_diatonic_external_guide_;
        const bool fast_hard_gate_sidechain_enabled =
            fast_hard_gate_enabled_ && fast_hard_gate_external_sidechain_;
        const bool noise_gate_sidechain_enabled =
            effects_[4].enabled && noise_gate_external_sidechain_;
        const bool auto_swell_sidechain_enabled =
            effects_[32].enabled && auto_swell_external_sidechain_;
        const bool pedal_compressor_sidechain_enabled =
            effects_[5].enabled && pedal_compressor_external_sidechain_;
        const bool optical_compressor_sidechain_enabled =
            effects_[23].enabled && optical_compressor_external_sidechain_;
        const bool fet_compressor_sidechain_enabled =
            effects_[24].enabled && fet_compressor_external_sidechain_;
        const bool multiband_compressor_sidechain_enabled =
            effects_[45].enabled && multiband_compressor_external_sidechain_;
        const bool gate_expander_sidechain_enabled =
            gate_expander_enabled_ && gate_expander_external_sidechain_;
        if (compressor_external_sidechain_ || fractal_guide_enabled ||
            fast_hard_gate_sidechain_enabled ||
            noise_gate_sidechain_enabled ||
            auto_swell_sidechain_enabled ||
            pedal_compressor_sidechain_enabled ||
            optical_compressor_sidechain_enabled ||
            fet_compressor_sidechain_enabled ||
            multiband_compressor_sidechain_enabled ||
            gate_expander_sidechain_enabled) {
            if (channels_ != 2U) {
                frames_ = 0;
                block_active_ = false;
                return 0;
            }
            for (std::uint32_t frame = 0; frame < frames; ++frame) {
                const std::size_t offset = static_cast<std::size_t>(frame) * 2U;
                compressor_external_detector_[frame] = work_[offset + 1U];
                work_[offset + 1U] = work_[offset];
            }
        }
        lfo1_block_ = lfo1_controller_.begin_block(frames);
        return frames_;
    }

    void process_effect(std::uint32_t index) noexcept {
        if (frames_ == 0 || index >= effect_count()) return;
        const bool pipeline_effect = index < effects_.size();
        const bool extra_effect = index >= 96U && index < effect_count();
        const bool four_osc_generator = index == 108U;
        const bool mixable_stage = pipeline_effect || extra_effect;
        const std::uint8_t wet_percent =
            mixable_stage ? block_mix_percentages_[index]
                          : tabletfx::audio::kDefaultBlockMixPercent;
        const bool mix_stage = mixable_stage && stage_enabled(index) &&
                               wet_percent <
                                   tabletfx::audio::kDefaultBlockMixPercent;
        const bool audio_in_work = pipeline_effect || four_osc_generator;
        float* const audio = audio_in_work ? work_.data() : output_.data();
        float* const scratch = audio_in_work ? output_.data() : work_.data();
        const std::size_t samples = static_cast<std::size_t>(frames_) * channels_;
        auto audio_span = std::span<float>(audio, samples);
        auto& transition = effect_switch_transitions_[index];
        if (pipeline_effect || extra_effect) {
            transition.begin_block(
                audio_span, channels_, stage_enabled(index),
                index == kThreeBandDriveIndex && three_band_drive_ != nullptr &&
                    three_band_drive_->needs_output_anchored_switch());
        }
        if (mix_stage) std::copy_n(audio, samples, scratch);

        process_effect_impl(index);

        if ((pipeline_effect || extra_effect) && phase_inverted(index) &&
            stage_enabled(index)) {
            if (four_osc_generator) {
                phase_invert_.process(
                    std::span<float>(work_.data(), samples), channels_);
                if (!mix_stage) {
                    phase_invert_.process(
                        std::span<float>(dry_.data(), samples), channels_);
                }
            } else if (pipeline_effect) {
                phase_invert_.process(
                    std::span<float>(work_.data(), samples), channels_);
            } else {
                phase_invert_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
        }

        if (mix_stage) {
            const std::span<float> dry(scratch, samples);
            if (index == kThreeBandDriveIndex && three_band_drive_) {
                (void)three_band_drive_->align_block_mix_dry(
                    dry, channels_, wet_percent);
            }
            (void)tabletfx::audio::apply_linear_block_mix(
                std::span<const float>(dry.data(), dry.size()),
                audio_span, wet_percent);
            if (four_osc_generator) {
                std::copy_n(work_.begin(), samples, dry_.begin());
            }
        }
        if (pipeline_effect || extra_effect) {
            transition.end_block(audio_span, channels_);
        }
        if (index == 0U) {
            // Slot 0 is the existing global input-trim stage. Keep its meter
            // immediately after trim and before the independent route gate.
            input_meter_.process(audio_span, channels_);
            process_global_input_gate(audio_span);
            // The dry/global-bypass path starts after route input processing
            // too, so enabling bypass never removes the global gate.
            std::copy_n(work_.begin(), samples, dry_.begin());
        }
        if (index == 4U) {
            pre_pedal_pitch_engine_.process_interleaved(
                std::span<float>(work_.data(), samples), channels_);
        }
    }

    void process_effect_impl(std::uint32_t index) noexcept {
        if (frames_ == 0) {
            return;
        }
        const std::size_t samples = static_cast<std::size_t>(frames_) * channels_;
        if (index == 6U) {
            auto* compressor = static_cast<tabletfx::Compressor*>(effects_[6].effect.get());
            const auto audio = std::span<float>(work_.data(), samples);
            if (!effects_[6].enabled) {
                compressor->process_bypassed(audio, channels_);
            } else if (compressor_external_sidechain_) {
                compressor->process_with_detector(
                    audio, channels_,
                    std::span<const float>(compressor_external_detector_.data(), frames_),
                    1U);
            } else if (compressor_pre_effect_detector_) {
                compressor->process_with_detector(
                    audio, std::span<const float>(dry_.data(), samples), channels_);
            } else {
                compressor->process(audio, channels_);
            }
            return;
        }
        if (index == 96U) {
            if (stereo_filter_enabled_) {
                stereo_filter_->process_with_detector(
                    std::span<float>(output_.data(), samples),
                    std::span<const float>(input_.data(), samples), channels_);
            }
            return;
        }
        if (index == 97U) {
            if (step_tremolo_enabled_) {
                step_tremolo_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 98U) {
            if (deluxe_looper_enabled_) {
                deluxe_looper_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 99U) {
            const auto output = std::span<float>(output_.data(), samples);
            if (chromatic_pitch_delay_enabled_) {
                chromatic_pitch_delay_->process(output, channels_);
            } else {
                chromatic_pitch_delay_->process_bypassed(output, channels_);
            }
            return;
        }
        if (index == 100U) {
            const auto output = std::span<float>(output_.data(), samples);
            if (cabinet_ir_enabled_) {
                cabinet_ir_.process(output, channels_);
            } else {
                cabinet_ir_.process_bypassed(output, channels_);
            }
            return;
        }
        if (index == 101U) {
            if (octave_divider_enabled_) {
                octave_divider_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 102U) {
            if (double_take_enabled_) {
                double_take_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 103U) {
            if (eq5_graphic_enabled_) {
                eq5_graphic_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 104U) {
            if (optical_tremolo_enabled_) {
                optical_tremolo_->process(
                    std::span<float>(output_.data(), samples), channels_);
            } else if (optical_tremolo_mute_bypass_) {
                std::fill_n(output_.data(), samples, 0.0F);
            }
            return;
        }
        if (index == 105U) {
            if (fractal_bias_trem_enabled_) {
                fractal_bias_trem_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 106U) {
            if (vibratone_enabled_) {
                vibratone_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 107U) {
            if (uni_verse_vibe_enabled_) {
                uni_verse_vibe_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 108U) {
            if (four_osc_generator_enabled_) {
                auto generated = std::span<float>(work_.data(), samples);
                four_osc_generator_.process(generated, channels_);
                std::copy_n(work_.begin(), samples, dry_.begin());
            }
            return;
        }
        if (index == 109U) {
            if (poly_detune_enabled_) {
                poly_detune_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 110U) {
            if (pedal_detune_enabled_) {
                pedal_detune_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 111U) {
            if (mutant_filter_enabled_) {
                mutant_filter_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 112U) {
            if (fractal_chromatic_pitch_) {
                const auto audio =
                    std::span<float>(output_.data(), samples);
                if (fractal_chromatic_pitch_enabled_) {
                    fractal_chromatic_pitch_->process(audio, channels_);
                } else {
                    fractal_chromatic_pitch_->process_bypassed(audio,
                                                               channels_);
                }
            }
            return;
        }
        if (index == 113U) {
            if (xr1_global_eq_enabled_) {
                xr1_global_eq_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 114U) {
            if (stadium_seven_band_peq_enabled_) {
                stadium_seven_band_peq_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 115U) {
            if (fractal_diatonic_harmonizer_enabled_ &&
                fractal_diatonic_harmonizer_) {
                const auto program =
                    std::span<float>(output_.data(), samples);
                if (fractal_diatonic_external_guide_) {
                    fractal_diatonic_harmonizer_->process_with_guide(
                        program, channels_,
                        std::span<const float>(
                            compressor_external_detector_.data(), frames_),
                        1U);
                } else {
                    fractal_diatonic_harmonizer_->process(program, channels_);
                }
            }
            return;
        }
        if (index == 116U) {
            if (tone_master_pro_3d_chorus_enabled_) {
                tone_master_pro_3d_chorus_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 117U) {
            if (fractal_surround_delay_enabled_) {
                fractal_surround_delay_.process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 118U) {
            const auto audio = std::span<float>(output_.data(), samples);
            if (fender_memory_delay_enabled_) {
                fender_memory_delay_->process(audio, channels_);
            } else {
                fender_memory_delay_->process_bypassed(audio, channels_);
            }
            return;
        }
        if (index == 119U) {
            const auto audio = std::span<float>(output_.data(), samples);
            if (tone_master_small_hall_enabled_) {
                tone_master_small_hall_->process(audio, channels_);
            } else {
                tone_master_small_hall_->process_bypassed(audio, channels_);
            }
            return;
        }
        if (index == 120U) {
            const auto audio = std::span<float>(output_.data(), samples);
            if (tone_master_modulated_large_hall_enabled_) {
                tone_master_modulated_large_hall_->process(audio, channels_);
            } else {
                tone_master_modulated_large_hall_->process_bypassed(audio,
                                                                    channels_);
            }
            return;
        }
        if (index == 121U) {
            if (pitch_ring_mod_enabled_) {
                pitch_ring_mod_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 122U) {
            const auto audio = std::span<float>(output_.data(), samples);
            if (resonator_enabled_) {
                resonator_->process(audio, channels_);
            } else {
                resonator_->process_bypassed(audio, channels_);
            }
            return;
        }
        if (index == 123U) {
            studio_pan_delay_->process(
                std::span<float>(output_.data(), samples), channels_);
            return;
        }
        if (index == 124U) {
            if (essex_vibe_enabled_) {
                essex_vibe_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 125U) {
            if (euclidean_delay_ && euclidean_delay_enabled_) {
                euclidean_delay_->process(
                    std::span<float>(output_.data(), samples), channels_);
            } else if (euclidean_delay_) {
                euclidean_delay_->process_bypassed(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 126U) {
            if (synth_texture_reverb_enabled_ && synth_texture_reverb_) {
                synth_texture_reverb_->process(
                    std::span<float>(output_.data(), samples), channels_);
            } else if (synth_texture_reverb_ &&
                       synth_texture_reverb_parameters_.spillover) {
                synth_texture_reverb_->process_bypassed(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 127U) {
            if (prime_drum_machine_enabled_ && prime_drum_machine_) {
                prime_drum_machine_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 128U) {
            if (fast_hard_gate_enabled_) {
                const auto audio = std::span<float>(output_.data(), samples);
                if (fast_hard_gate_external_sidechain_) {
                    fast_hard_gate_->process_with_detector(
                        audio, channels_,
                        std::span<const float>(
                            compressor_external_detector_.data(), frames_),
                        1U);
                } else {
                    fast_hard_gate_->process(audio, channels_);
                }
            }
            return;
        }
        if (index == 129U) {
            if (plex_verb_) {
                if (plex_verb_enabled_) {
                    plex_verb_->process(
                        std::span<float>(output_.data(), samples), channels_);
                } else if (plex_verb_parameters_.spillover) {
                    plex_verb_->process_bypassed(
                        std::span<float>(output_.data(), samples), channels_);
                }
            }
            return;
        }
        if (index == 130U) {
            if (muff_fuzz_enabled_ && muff_fuzz_) {
                muff_fuzz_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 131U) {
            if (glooper_enabled_ && glooper_) {
                glooper_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 132U) {
            if (ladder_filter_enabled_ && ladder_filter_) {
                ladder_filter_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 133U) {
            if (stereo_harmonic_tremolo_enabled_ &&
                stereo_harmonic_tremolo_) {
                stereo_harmonic_tremolo_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 134U) {
            if (ratchet_) {
                ratchet_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 135U) {
            if (nonlinear_reverb_) {
                const std::span<float> block(output_.data(), samples);
                if (nonlinear_reverb_enabled_) {
                    nonlinear_reverb_->process(block, channels_);
                } else {
                    nonlinear_reverb_->process_bypassed(block, channels_);
                }
            }
            return;
        }
        if (index == 136U) {
            if (heliosphere_delay_) {
                const std::span<float> block(output_.data(), samples);
                if (heliosphere_delay_enabled_) {
                    heliosphere_delay_->process(block, channels_);
                } else {
                    heliosphere_delay_->process_bypassed(block, channels_);
                }
            }
            return;
        }
        if (index == 137U) {
            if (dynamic_bloom_) {
                const std::span<float> block(output_.data(), samples);
                if (dynamic_bloom_enabled_) {
                    dynamic_bloom_->process(block, channels_);
                } else {
                    dynamic_bloom_->process_bypassed(block, channels_);
                }
            }
            return;
        }
        if (index == 138U) {
            if (crystal_echoes_ && crystal_echoes_enabled_) {
                const std::span<float> block(output_.data(), samples);
                crystal_echoes_->process(block, channels_);
            }
            return;
        }
        if (index == 139U) {
            if (crisscross_delay_) {
                const std::span<float> block(output_.data(), samples);
                if (crisscross_delay_enabled_) {
                    crisscross_delay_->process(block, channels_);
                } else {
                    crisscross_delay_->process_bypassed(block, channels_);
                }
            }
            return;
        }
        if (index == 140U) {
            if (tesselator_delay_) {
                const std::span<float> block(output_.data(), samples);
                tesselator_delay_->process(block, channels_);
            }
            return;
        }
        if (index == 141U) {
            if (acoustic_simulator_ && acoustic_simulator_enabled_) {
                const std::span<float> block(output_.data(), samples);
                acoustic_simulator_->process(block, channels_);
            }
            return;
        }
        if (index == 142U) {
            if (porta_box424_ && porta_box424_enabled_) {
                const std::span<float> block(output_.data(), samples);
                porta_box424_->process(block, channels_);
            }
            return;
        }
        if (index == 143U) {
            if (prime_eleven_reverb_) {
                const std::span<float> block(output_.data(), samples);
                if (prime_eleven_reverb_enabled_) {
                    prime_eleven_reverb_->process(block, channels_);
                } else {
                    prime_eleven_reverb_->process_bypassed(block, channels_);
                }
            }
            return;
        }
        if (index == 144U) {
            if (reverse_reverb_) {
                const std::span<float> block(output_.data(), samples);
                if (reverse_reverb_enabled_) {
                    reverse_reverb_->process(block, channels_);
                } else {
                    reverse_reverb_->process_bypassed(block, channels_);
                }
            }
            return;
        }
        if (index == 145U) {
            if (barber_pole_phaser_ && barber_pole_phaser_enabled_) {
                const std::span<float> block(output_.data(), samples);
                barber_pole_phaser_->process(block, channels_);
            }
            return;
        }
        if (index == 146U) {
            if (fractal_custom_shifter_ && fractal_custom_shifter_enabled_) {
                fractal_custom_shifter_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 147U) {
            if (prime_bbd_delay_ && prime_bbd_delay_enabled_) {
                prime_bbd_delay_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 148U) {
            if (feedbacker_) {
                const std::span<float> block(output_.data(), samples);
                if (feedbacker_enabled_) {
                    feedbacker_->process(block, channels_);
                } else {
                    feedbacker_->process_bypassed(block, channels_);
                }
            }
            return;
        }
        if (index == 149U) {
            if (shimmer_verb_) {
                if (shimmer_verb_enabled_) {
                    shimmer_verb_->process(
                        std::span<float>(output_.data(), samples), channels_);
                } else if (shimmer_verb_parameters_.spillover) {
                    shimmer_verb_->process_bypassed(
                        std::span<float>(output_.data(), samples), channels_);
                }
            }
            return;
        }
        if (index == 150U) {
            if (xr1_wow_flutter_enabled_ && xr1_wow_flutter_) {
                xr1_wow_flutter_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 151U) {
            if (mice_distortion_enabled_ && mice_distortion_) {
                mice_distortion_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 152U) {
            if (twelve_string_doubler_enabled_ && twelve_string_doubler_) {
                twelve_string_doubler_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 153U) {
            if (audio_driven_synth_enabled_ && audio_driven_synth_) {
                audio_driven_synth_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 154U) {
            if (tone_master_tube_bias_tremolo_enabled_ &&
                tone_master_tube_bias_tremolo_) {
                tone_master_tube_bias_tremolo_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 155U) {
            if (spectral_reverb_) {
                const std::span<float> block(output_.data(), samples);
                if (spectral_reverb_enabled_) {
                    spectral_reverb_->process(block, channels_);
                } else {
                    spectral_reverb_->process_bypassed(block, channels_);
                }
            }
            return;
        }
        if (index == 156U) {
            if (chamber_reverb_) {
                const std::span<float> block(output_.data(), samples);
                if (chamber_reverb_enabled_) {
                    chamber_reverb_->process(block, channels_);
                } else {
                    chamber_reverb_->process_bypassed(block, channels_);
                }
            }
            return;
        }
        if (index == 157U) {
            if (greer_lightspeed_enabled_ && greer_lightspeed_) {
                greer_lightspeed_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 158U) {
            if (gate_expander_enabled_ && gate_expander_) {
                const auto audio = std::span<float>(output_.data(), samples);
                if (gate_expander_external_sidechain_) {
                    gate_expander_->process_with_detector(
                        audio, channels_,
                        std::span<const float>(
                            compressor_external_detector_.data(), frames_),
                        1U);
                } else {
                    gate_expander_->process(audio, channels_);
                }
            }
            return;
        }
        if (index == 159U) {
            if (adaptive_noise_reducer_enabled_ && adaptive_noise_reducer_) {
                adaptive_noise_reducer_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 160U) {
            if (grunt_boost_enabled_ && grunt_boost_) {
                grunt_boost_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == 161U) {
            if (treble_booster_enabled_ && treble_booster_) {
                treble_booster_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == kDattorroReverbIndex) {
            if (dattorro_reverb_) {
                const std::span<float> block(output_.data(), samples);
                if (dattorro_reverb_enabled_) {
                    dattorro_reverb_->process(block, channels_);
                } else {
                    dattorro_reverb_->process_bypassed(block, channels_);
                }
            }
            return;
        }
        if (index == kThreeBandDriveIndex) {
            if (three_band_drive_) {
                const std::span<float> block(output_.data(), samples);
                if (three_band_drive_enabled_) {
                    three_band_drive_->process(block, channels_);
                } else {
                    three_band_drive_->process_bypassed(block, channels_);
                }
            }
            return;
        }
        if (index == kReelDistortedIndex) {
            if (reel_distorted_) {
                if (reel_distorted_enabled_) {
                    reel_distorted_->process(
                        std::span<float>(output_.data(), samples), channels_);
                }
            }
            return;
        }
        if (index == kBritViceroyIndex) {
            if (brit_viceroy_ && brit_viceroy_enabled_) {
                brit_viceroy_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == kBassAttackSoftenerIndex) {
            if (bass_attack_softener_ && bass_attack_softener_enabled_) {
                bass_attack_softener_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index == kPickBurstIndex) {
            if (pick_burst_ && pick_burst_enabled_) {
                pick_burst_->process(
                    std::span<float>(output_.data(), samples), channels_);
            }
            return;
        }
        if (index >= effects_.size()) {
            return;
        }
        if (!effects_[index].enabled && index != 38U && index != 64U) {
            effects_[index].effect->process_bypassed(
                std::span<float>(work_.data(), samples), channels_);
            return;
        }
        const auto audio = std::span<float>(work_.data(), samples);
        if (index == 5U && pedal_compressor_external_sidechain_) {
            effects_[index].effect->process_with_detector(
                audio, channels_,
                std::span<const float>(compressor_external_detector_.data(),
                                       frames_),
                1U);
        } else if (index == 23U && optical_compressor_external_sidechain_) {
            effects_[index].effect->process_with_detector(
                audio, channels_,
                std::span<const float>(compressor_external_detector_.data(),
                                       frames_),
                1U);
        } else if (index == 24U && fet_compressor_external_sidechain_) {
            effects_[index].effect->process_with_detector(
                audio, channels_,
                std::span<const float>(compressor_external_detector_.data(),
                                       frames_),
                1U);
        } else if (index == 45U &&
                   multiband_compressor_external_sidechain_) {
            effects_[index].effect->process_with_detector(
                audio, channels_,
                std::span<const float>(compressor_external_detector_.data(),
                                       frames_),
                1U);
        } else if (index == 4U && noise_gate_external_sidechain_) {
            effects_[index].effect->process_with_detector(
                audio, channels_,
                std::span<const float>(compressor_external_detector_.data(),
                                       frames_),
                1U);
        } else if (index == 32U && auto_swell_external_sidechain_) {
            effects_[index].effect->process_with_detector(
                audio, channels_,
                std::span<const float>(compressor_external_detector_.data(),
                                       frames_),
                1U);
        } else {
            effects_[index].effect->process_with_lfo1(audio, channels_,
                                                       lfo1_block_);
        }
    }

    void set_mix(float mix) noexcept {
        signal_controls_.set_mix(mix);
    }

    [[nodiscard]] bool set_lfo1_rate_hz(float rate_hz) noexcept {
        return lfo1_controller_.set_rate_hz(rate_hz);
    }

    void set_global_bypass(bool bypassed) noexcept {
        signal_controls_.set_global_bypassed(bypassed);
    }

    void set_input_muted(bool muted) noexcept {
        signal_controls_.set_input_muted(muted);
    }

    void set_panic_muted(bool muted) noexcept {
        signal_controls_.set_panic_muted(muted);
    }

    void finish(std::uint32_t frames) noexcept {
        if (!block_active_ || frames_ == 0 || frames != frames_) {
            block_active_ = false;
            block_finished_ = false;
            return;
        }
        const std::size_t samples = static_cast<std::size_t>(frames_) * channels_;
        signal_controls_.process_output(
            std::span<const float>(dry_.data(), samples),
            std::span<const float>(work_.data(), samples),
            std::span<float>(output_.data(), samples), channels_);
        block_active_ = false;
        block_finished_ = true;
    }

    // NAM import and replacement allocate, parse, prewarm, and retire a model.
    // Call only while playback is stopped and outside begin()/finish(); the
    // Worklet caller must never invoke this from process().
    [[nodiscard]] bool load_nam_document(const char* document,
                                         std::uint32_t length) noexcept {
        const NamSlot& slot = nam_slots_[0U];
        return load_nam_slot_document(0U, document, length,
                                      slot.post_processing,
                                      tabletfx::nam::ModelQuality::Full, {});
    }

    [[nodiscard]] bool load_nam_document(
        const char* document, const std::uint32_t length,
        const tabletfx::nam::PostProcessingOptions& post_processing,
        const tabletfx::nam::ModelQuality model_quality,
        const std::string_view expected_model_file_sha256) noexcept {
        return load_nam_slot_document(0U, document, length, post_processing,
                                      model_quality,
                                      expected_model_file_sha256);
    }

    [[nodiscard]] bool load_nam_slot_document(
        const std::uint32_t slot_index, const char* document,
        const std::uint32_t length,
        const tabletfx::nam::PostProcessingOptions& post_processing,
        const tabletfx::nam::ModelQuality model_quality,
        const std::string_view expected_model_file_sha256) noexcept {
        clear_nam_error();
        if (slot_index >= kNamSlotCount) {
            set_nam_error("NAM slot index is outside the supported range.");
            return false;
        }
        if (model_quality != tabletfx::nam::ModelQuality::Full &&
            model_quality != tabletfx::nam::ModelQuality::Lite) {
            set_nam_error("NAM model quality must be Full or Lite.");
            return false;
        }
        if (block_active_) {
            set_nam_error("Stop audio processing before loading a NAM model.");
            return false;
        }
        if (document == nullptr || length == 0U ||
            length > kNamDocumentLimitBytes) {
            set_nam_error("NAM document must be non-empty and at most 16 MiB.");
            return false;
        }

        try {
            NamSlot& slot = nam_slots_[slot_index];
            tabletfx::nam::ModelRuntimeOptions options;
            options.sample_rate_hz = static_cast<double>(sample_rate_);
            options.input_compensation_db = slot.input_compensation_db;
            options.model_quality = model_quality;
            options.post_processing = post_processing;
            if (!expected_model_file_sha256.empty()) {
                options.expected_model_file_sha256 =
                    std::string(expected_model_file_sha256);
            }
            // Keep the model's two mono scratch arrays sized for the standard
            // Worklet quantum. Larger host blocks are split by NamAmpModel,
            // so the chain's 8192-frame capacity does not allocate 64 KiB of
            // unused NAM scratch for ordinary 128-frame callbacks.
            options.max_block_frames = std::min<std::uint32_t>(max_frames_, 128U);
            options.inspection_limits.max_file_bytes = kNamDocumentLimitBytes;
            options.inspection_limits.max_weight_count = 750'000U;
            options.inspection_limits.max_json_values = 1'000'000U;
            options.inspection_limits.max_depth = 32U;
            options.inspection_limits.max_object_members = 256U;
            options.inspection_limits.max_key_bytes = 128U;
            options.inspection_limits.max_string_bytes = 2048U;
            options.inspection_limits.min_sample_rate_hz = 8000.0;
            options.inspection_limits.max_sample_rate_hz = 192000.0;

            std::string serialized(document, static_cast<std::size_t>(length));
            auto candidate = std::make_unique<tabletfx::nam::NamAmpModel>(
                tabletfx::nam::NamAmpModel::load_document(
                    std::move(serialized), options));
            // Publish only after full validation and prewarming succeed. The
            // old slot model is retired here, on the stopped control path.
            slot.model.swap(candidate);
            slot.enabled = false;
            slot.post_processing = post_processing;
            slot.tone_tilt_gain_db = post_processing.tone_tilt_gain_db;
            slot.transition.reset();
            nam_processed_this_block_ = false;
            return true;
        } catch (const std::exception& error) {
            set_nam_error(error.what());
        } catch (...) {
            set_nam_error("Unexpected NAM model loading failure.");
        }
        return false;
    }

    [[nodiscard]] bool set_nam_enabled(std::uint32_t enabled) noexcept {
        return set_nam_slot_enabled(0U, enabled);
    }

    [[nodiscard]] bool set_nam_slot_enabled(
        const std::uint32_t slot_index, const std::uint32_t enabled) noexcept {
        clear_nam_error();
        if (slot_index >= kNamSlotCount) {
            set_nam_error("NAM slot index is outside the supported range.");
            return false;
        }
        NamSlot& slot = nam_slots_[slot_index];
        if (enabled > 1U || slot.model == nullptr) {
            set_nam_error(enabled > 1U
                ? "NAM enabled must be 0 or 1."
                : "Load a supported NAM model into this slot before enabling it.");
            return false;
        }
        if (block_active_) {
            set_nam_error("Change NAM enable state between audio blocks.");
            return false;
        }
        slot.enabled = enabled != 0U;
        return true;
    }

    [[nodiscard]] bool set_nam_input_compensation_db(float value) noexcept {
        return set_nam_slot_input_compensation_db(0U, value);
    }

    [[nodiscard]] bool set_nam_slot_input_compensation_db(
        const std::uint32_t slot_index, const float value) noexcept {
        clear_nam_error();
        if (slot_index >= kNamSlotCount) {
            set_nam_error("NAM slot index is outside the supported range.");
            return false;
        }
        NamSlot& slot = nam_slots_[slot_index];
        if (!std::isfinite(value) || value < -24.0F || value > 24.0F) {
            set_nam_error("NAM input compensation must be finite and between -24 and +24 dB.");
            return false;
        }
        if (block_active_) {
            set_nam_error("Change NAM input compensation between audio blocks.");
            return false;
        }
        if (slot.model != nullptr &&
            !slot.model->set_input_compensation_db(value)) {
            set_nam_error("The loaded NAM model rejected input compensation.");
            return false;
        }
        if (slot.model == nullptr && value != 0.0F) {
            set_nam_error("Load a NAM model before setting non-neutral compensation.");
            return false;
        }
        slot.input_compensation_db = value;
        return true;
    }

    [[nodiscard]] bool set_nam_tone_tilt_gain_db(float value) noexcept {
        return set_nam_slot_tone_tilt_gain_db(0U, value);
    }

    [[nodiscard]] bool set_nam_slot_tone_tilt_gain_db(
        const std::uint32_t slot_index, const float value) noexcept {
        clear_nam_error();
        if (slot_index >= kNamSlotCount) {
            set_nam_error("NAM slot index is outside the supported range.");
            return false;
        }
        NamSlot& slot = nam_slots_[slot_index];
        if (!std::isfinite(value) || value < -6.0F || value > 6.0F) {
            set_nam_error("Per-NAM Tone Tilt must be finite and between -6 and +6 dB.");
            return false;
        }
        if (block_active_) {
            set_nam_error("Change per-NAM Tone Tilt between audio blocks.");
            return false;
        }
        if (slot.model != nullptr &&
            !slot.model->set_tone_tilt_gain_db(value)) {
            set_nam_error("The loaded NAM model rejected per-pedal Tone Tilt.");
            return false;
        }
        if (slot.model == nullptr && value != 0.0F) {
            set_nam_error("Load a NAM model before setting non-neutral Tone Tilt.");
            return false;
        }
        slot.tone_tilt_gain_db = value;
        slot.post_processing.tone_tilt_gain_db = value;
        return true;
    }

    [[nodiscard]] bool set_nam_post_processing(
        const tabletfx::nam::PostProcessingOptions& options) noexcept {
        return set_nam_slot_post_processing(0U, options);
    }

    [[nodiscard]] bool set_nam_slot_post_processing(
        const std::uint32_t slot_index,
        const tabletfx::nam::PostProcessingOptions& options) noexcept {
        clear_nam_error();
        if (slot_index >= kNamSlotCount) {
            set_nam_error("NAM slot index is outside the supported range.");
            return false;
        }
        NamSlot& slot = nam_slots_[slot_index];
        if (!tabletfx::nam::valid_post_processing_options(options)) {
            set_nam_error("NAM normalization and Amp EQ settings are outside the supported bounds.");
            return false;
        }
        if (block_active_) {
            set_nam_error("Change NAM output processing between audio blocks.");
            return false;
        }
        if (slot.model == nullptr) {
            set_nam_error("Load a NAM model before setting its output processing.");
            return false;
        }
        if (!slot.model->set_post_processing_options(options)) {
            set_nam_error("Wait for the current NAM output processing fade to finish.");
            return false;
        }
        slot.post_processing = options;
        slot.tone_tilt_gain_db = options.tone_tilt_gain_db;
        return true;
    }

    [[nodiscard]] std::uint32_t nam_post_processing_transition_frames() const noexcept {
        return nam_slot_post_processing_transition_frames(0U);
    }

    [[nodiscard]] std::uint32_t nam_slot_post_processing_transition_frames(
        const std::uint32_t slot_index) const noexcept {
        if (slot_index >= kNamSlotCount) return 0U;
        const auto& model = nam_slots_[slot_index].model;
        return model == nullptr ? 0U : static_cast<std::uint32_t>(
            model->post_processing_transition_frames());
    }

    // Called after finish() and after all pedal stages, before output DSP. The
    // loaded NAM slots process the existing interleaved float32 output in slot
    // order; device PCM conversion remains exclusively at host capture/render
    // edges.
    void process_nam() noexcept {
        if (!block_finished_ ||
            nam_processed_this_block_ || frames_ == 0U) {
            return;
        }
        const std::size_t samples = static_cast<std::size_t>(frames_) * channels_;
        auto audio = std::span<float>(output_.data(), samples);
        for (NamSlot& slot : nam_slots_) {
            if (slot.model == nullptr) continue;
            slot.transition.begin_block(audio, channels_, slot.enabled);
            if (slot.enabled) {
                slot.model->process(audio, channels_);
            } else {
                // Advancing each recurrent model while bypassed costs that
                // model's normal CPU, but avoids stale state on re-enable.
                slot.model->process_bypassed(audio, channels_);
            }
            slot.transition.end_block(audio, channels_);
        }
        nam_processed_this_block_ = true;
    }

    [[nodiscard]] std::uint32_t nam_slot_memory_lower_bound_bytes(
        const std::uint32_t slot_index) const noexcept {
        if (slot_index >= kNamSlotCount ||
            nam_slots_[slot_index].model == nullptr) return 0U;
        const std::size_t bytes = nam_slots_[slot_index].model->memory_bytes();
        return bytes > std::numeric_limits<std::uint32_t>::max()
            ? std::numeric_limits<std::uint32_t>::max()
            : static_cast<std::uint32_t>(bytes);
    }

    [[nodiscard]] std::uint32_t nam_memory_lower_bound_bytes() const noexcept {
        std::size_t bytes = 0U;
        for (const NamSlot& slot : nam_slots_) {
            if (slot.model != nullptr) bytes += slot.model->memory_bytes();
        }
        return bytes > std::numeric_limits<std::uint32_t>::max()
            ? std::numeric_limits<std::uint32_t>::max()
            : static_cast<std::uint32_t>(bytes);
    }

    [[nodiscard]] std::uint32_t nam_slimmable_quality_applied() const noexcept {
        return nam_slot_slimmable_quality_applied(0U);
    }

    [[nodiscard]] std::uint32_t nam_slot_slimmable_quality_applied(
        const std::uint32_t slot_index) const noexcept {
        return slot_index < kNamSlotCount &&
               nam_slots_[slot_index].model != nullptr &&
               nam_slots_[slot_index].model->slimmable_quality_applied()
            ? 1U : 0U;
    }

    [[nodiscard]] std::uint32_t active_nam_slot_count() const noexcept {
        std::uint32_t count = 0U;
        for (const NamSlot& slot : nam_slots_) {
            if (slot.model != nullptr && slot.enabled) ++count;
        }
        return count;
    }

    [[nodiscard]] bool nam_slot_is_loaded(
        const std::uint32_t slot_index) const noexcept {
        return slot_index < kNamSlotCount &&
               nam_slots_[slot_index].model != nullptr;
    }

    [[nodiscard]] bool nam_slot_is_enabled(
        const std::uint32_t slot_index) const noexcept {
        return slot_index < kNamSlotCount &&
               nam_slots_[slot_index].model != nullptr &&
               nam_slots_[slot_index].enabled;
    }

    [[nodiscard]] const char* nam_last_error_message() const noexcept {
        return nam_last_error_.data();
    }

    [[nodiscard]] bool nam_is_loaded() const noexcept {
        return nam_slot_is_loaded(0U);
    }

    [[nodiscard]] bool nam_is_enabled() const noexcept {
        return nam_slot_is_enabled(0U);
    }

    [[nodiscard]] std::uint32_t configure_output_dsp(
        const std::uint32_t modulation_enabled,
        const std::uint32_t modulation_type,
        const float chorus_rate, const float chorus_depth,
        const float chorus_level, const float tremolo_rate,
        const float tremolo_depth, const float tremolo_level,
        const float phaser_rate, const float phaser_depth,
        const float phaser_level, const float flanger_rate,
        const float flanger_depth, const float flanger_level,
        const std::uint32_t delay_enabled, const float delay_time_ms,
        const float delay_feedback_percent,
        const float delay_mix_percent, const std::uint32_t reverb_enabled,
        const std::uint32_t reverb_mode, const float reverb_time_seconds,
        const float reverb_predelay_ms, const float reverb_color_percent,
        const float reverb_mix_percent, const std::uint32_t spread_enabled,
        const float spread_offset_ms, const float spread_wobble_percent,
        const float spread_crossover_hz, const float spread_mix_percent,
        const std::uint32_t spread_wobble_enabled,
        const std::uint32_t spread_crossover_enabled,
        const std::uint32_t spread_diffuse_enabled) noexcept {
        if (modulation_enabled > 1U || delay_enabled > 1U ||
            reverb_enabled > 1U || reverb_mode > 3U ||
            spread_enabled > 1U || spread_wobble_enabled > 1U ||
            spread_crossover_enabled > 1U || spread_diffuse_enabled > 1U ||
            modulation_type > 3U ||
            !valid_output_dsp_voice(chorus_rate, chorus_depth, chorus_level) ||
            !valid_output_dsp_voice(tremolo_rate, tremolo_depth, tremolo_level) ||
            !valid_output_dsp_voice(phaser_rate, phaser_depth, phaser_level) ||
            !valid_output_dsp_voice(flanger_rate, flanger_depth, flanger_level) ||
            !std::isfinite(delay_time_ms) || delay_time_ms < 1.0F ||
            delay_time_ms > 2000.0F ||
            !std::isfinite(delay_feedback_percent) ||
            delay_feedback_percent < 0.0F || delay_feedback_percent > 95.0F ||
            !std::isfinite(delay_mix_percent) ||
            delay_mix_percent < 0.0F || delay_mix_percent > 100.0F ||
            !std::isfinite(reverb_time_seconds) ||
            reverb_time_seconds < 0.2F || reverb_time_seconds > 10.0F ||
            !std::isfinite(reverb_predelay_ms) ||
            reverb_predelay_ms < 0.0F || reverb_predelay_ms > 100.0F ||
            !std::isfinite(reverb_color_percent) ||
            reverb_color_percent < 0.0F || reverb_color_percent > 100.0F ||
            !std::isfinite(reverb_mix_percent) ||
            reverb_mix_percent < 0.0F || reverb_mix_percent > 100.0F ||
            !std::isfinite(spread_offset_ms) || spread_offset_ms < -24.0F ||
            spread_offset_ms > 24.0F ||
            !std::isfinite(spread_wobble_percent) ||
            spread_wobble_percent < 0.0F || spread_wobble_percent > 100.0F ||
            !std::isfinite(spread_crossover_hz) ||
            spread_crossover_hz < 32.5F || spread_crossover_hz > 520.0F ||
            !std::isfinite(spread_mix_percent) || spread_mix_percent < 0.0F ||
            spread_mix_percent > 100.0F ||
            (spread_enabled != 0U && output_dsp_spread_ == nullptr)) {
            return 0U;
        }

        tabletfx::audio::OutputDspSettings requested = output_dsp_settings_;
        requested.modulation.enabled = modulation_enabled != 0U;
        requested.modulation.type = static_cast<
            tabletfx::audio::OutputModulationType>(modulation_type);
        requested.modulation.voices = {{{chorus_rate, chorus_depth, chorus_level},
                                        {tremolo_rate, tremolo_depth, tremolo_level},
                                        {phaser_rate, phaser_depth, phaser_level},
                                        {flanger_rate, flanger_depth, flanger_level}}};
        requested.delay.enabled = delay_enabled != 0U;
        requested.delay.time_ms = delay_time_ms;
        requested.delay.feedback_percent = delay_feedback_percent;
        requested.delay.mix_percent = delay_mix_percent;
        requested.reverb.enabled = reverb_enabled != 0U;
        requested.reverb.mode = static_cast<
            tabletfx::audio::OutputReverbMode>(reverb_mode);
        requested.reverb.time_seconds = reverb_time_seconds;
        requested.reverb.predelay_ms = reverb_predelay_ms;
        requested.reverb.color_percent = reverb_color_percent;
        requested.reverb.mix_percent = reverb_mix_percent;
        requested.spread.enabled = spread_enabled != 0U;
        requested.spread.offset_ms = spread_offset_ms;
        requested.spread.wobble_percent = spread_wobble_percent;
        requested.spread.crossover_hz = spread_crossover_hz;
        requested.spread.mix_percent = spread_mix_percent;
        requested.spread.wobble_enabled = spread_wobble_enabled != 0U;
        requested.spread.crossover_enabled =
            spread_crossover_enabled != 0U;
        requested.spread.diffuse_enabled = spread_diffuse_enabled != 0U;

        tabletfx::EnhancerParameters spread_parameters;
        spread_parameters.mode = tabletfx::EnhancerMode::ADTSpread;
        spread_parameters.mix = requested.spread.mix_percent * 0.01F;
        spread_parameters.adt_spread_offset_ms = requested.spread.offset_ms;
        spread_parameters.adt_spread_wobble_percent =
            requested.spread.wobble_percent;
        spread_parameters.adt_spread_crossover_hz =
            requested.spread.crossover_hz;
        spread_parameters.adt_spread_wobble_enabled =
            requested.spread.wobble_enabled;
        spread_parameters.adt_spread_crossover_enabled =
            requested.spread.crossover_enabled;
        spread_parameters.adt_spread_diffuse_enabled =
            requested.spread.diffuse_enabled;
        if (output_dsp_spread_ != nullptr) {
            output_dsp_spread_->set_parameters(spread_parameters);
        }

        const auto old_reverb_mode = output_dsp_settings_.reverb.mode;
        const bool old_spring =
            old_reverb_mode == tabletfx::audio::OutputReverbMode::Spring;
        const bool new_spring = requested.reverb.mode ==
            tabletfx::audio::OutputReverbMode::Spring;
        if (output_dsp_settings_.reverb.enabled && requested.reverb.enabled &&
            old_reverb_mode != requested.reverb.mode &&
            old_spring != new_spring) {
            output_dsp_reverb_route_from_mode_ = old_reverb_mode;
            output_dsp_reverb_route_transition_remaining_ =
                tabletfx::audio::EffectSwitchTransition::kFrames;
        } else if (!requested.reverb.enabled ||
                   old_spring == new_spring) {
            output_dsp_reverb_route_transition_remaining_ = 0U;
        }

        const auto old_type = output_dsp_settings_.modulation.type;
        const auto old_enabled = output_dsp_settings_.modulation.enabled;
        const auto old_level = selected_output_dsp_voice(output_dsp_settings_).level_percent;
        const auto& next_voice = selected_output_dsp_voice(requested);
        const bool modulation_route_changed =
            old_type != requested.modulation.type ||
            old_enabled != requested.modulation.enabled || old_level != next_voice.level_percent;
        if (modulation_route_changed) {
            output_dsp_transition_from_ = output_dsp_settings_;
            output_dsp_transition_remaining_ =
                tabletfx::audio::EffectSwitchTransition::kFrames;
        }

        configure_output_dsp_modulation(requested.modulation.type, next_voice);
        if (requested.delay.enabled) {
            output_dsp_delay_->configure(
                requested.delay.time_ms,
                requested.delay.feedback_percent * 0.01F,
                requested.delay.mix_percent * 0.01F);
        }
        if (requested.reverb.mode ==
            tabletfx::audio::OutputReverbMode::Spring) {
            tabletfx::SpringReverbParameters spring_parameters;
            spring_parameters.decay_seconds = reverb_time_seconds;
            spring_parameters.pre_delay_ms = reverb_predelay_ms;
            spring_parameters.damping_hz =
                1000.0F + reverb_color_percent * 170.0F;
            spring_parameters.mix = reverb_mix_percent * 0.01F;
            output_dsp_spring_reverb_->configure(spring_parameters);
        } else {
            tabletfx::DattorroReverbParameters reverb_parameters;
            reverb_parameters.mode = static_cast<tabletfx::DattorroReverbMode>(
                reverb_mode);
            reverb_parameters.time_seconds = reverb_time_seconds;
            reverb_parameters.predelay_ms = reverb_predelay_ms;
            reverb_parameters.color_percent = reverb_color_percent;
            reverb_parameters.mix_percent = reverb_mix_percent;
            output_dsp_reverb_->configure(reverb_parameters);
        }
        output_dsp_settings_ = requested;
        return 1U;
    }

    void process_output_dsp() noexcept {
        if (frames_ == 0U) return;
        const std::size_t samples = static_cast<std::size_t>(frames_) * channels_;
        auto output = std::span<float>(output_.data(), samples);

        if (output_dsp_transition_remaining_ > 0U) {
            auto dry = std::span<float>(work_.data(), samples);
            std::copy(output.begin(), output.end(), dry.begin());
            const auto from_type = output_dsp_transition_from_.modulation.type;
            const auto to_type = output_dsp_settings_.modulation.type;
            const auto& from_voice = selected_output_dsp_voice(
                output_dsp_transition_from_);
            const auto& to_voice = selected_output_dsp_voice(output_dsp_settings_);
            if (from_type == to_type) {
                if (output_dsp_transition_from_.modulation.enabled ||
                    output_dsp_settings_.modulation.enabled) {
                    process_output_dsp_modulation(to_type, output);
                    const float from_gain = output_dsp_transition_from_.modulation.enabled
                        ? from_voice.level_percent * 0.01F : 0.0F;
                    const float to_gain = output_dsp_settings_.modulation.enabled
                        ? to_voice.level_percent * 0.01F : 0.0F;
                    for (std::size_t frame = 0U; frame < frames_; ++frame) {
                        const std::size_t remaining = output_dsp_transition_remaining_ > frame
                            ? output_dsp_transition_remaining_ - frame : 0U;
                        const float progress = remaining == 0U
                            ? 1.0F
                            : 1.0F - static_cast<float>(remaining - 1U) /
                                static_cast<float>(tabletfx::audio::EffectSwitchTransition::kFrames - 1U);
                        const float gain = from_gain + (to_gain - from_gain) * progress;
                        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
                            const std::size_t index = frame * channels_ + channel;
                            output[index] = dry[index] + (output[index] - dry[index]) * gain;
                        }
                    }
                }
            } else {
                if (output_dsp_transition_from_.modulation.enabled) {
                    process_output_dsp_modulation(from_type, dry);
                    apply_output_dsp_level(dry, from_voice.level_percent);
                }
                if (output_dsp_settings_.modulation.enabled) {
                    process_output_dsp_modulation(to_type, output);
                    apply_output_dsp_level(output, to_voice.level_percent);
                }
                for (std::size_t frame = 0U; frame < frames_; ++frame) {
                    const std::size_t remaining = output_dsp_transition_remaining_ > frame
                        ? output_dsp_transition_remaining_ - frame : 0U;
                    const float progress = remaining == 0U
                        ? 1.0F
                        : 1.0F - static_cast<float>(remaining - 1U) /
                            static_cast<float>(tabletfx::audio::EffectSwitchTransition::kFrames - 1U);
                    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
                        const std::size_t index = frame * channels_ + channel;
                        output[index] = dry[index] + (output[index] - dry[index]) * progress;
                    }
                }
            }
            output_dsp_transition_remaining_ = output_dsp_transition_remaining_ > frames_
                ? output_dsp_transition_remaining_ - frames_ : 0U;
        } else if (output_dsp_settings_.modulation.enabled) {
            const auto& voice = selected_output_dsp_voice(output_dsp_settings_);
            process_output_dsp_modulation(output_dsp_settings_.modulation.type, output);
            apply_output_dsp_level(output, voice.level_percent);
        }

        auto& delay_transition = output_dsp_delay_transition_;
        delay_transition.begin_block(output, channels_, output_dsp_settings_.delay.enabled);
        if (output_dsp_settings_.delay.enabled) {
            output_dsp_delay_->process(output, channels_);
            output_dsp_delay_was_enabled_ = true;
        } else if (output_dsp_delay_was_enabled_) {
            output_dsp_delay_->process_bypassed(output, channels_);
        }
        delay_transition.end_block(output, channels_);

        auto& spread_transition = output_dsp_spread_transition_;
        spread_transition.begin_block(
            output, channels_, output_dsp_settings_.spread.enabled);
        if (output_dsp_settings_.spread.enabled &&
            output_dsp_spread_ != nullptr) {
            output_dsp_spread_->process(output, channels_);
            output_dsp_spread_was_enabled_ = true;
        } else if (output_dsp_spread_was_enabled_ &&
                   output_dsp_spread_ != nullptr) {
            output_dsp_spread_->process_bypassed(output, channels_);
        }
        spread_transition.end_block(output, channels_);

        auto& reverb_transition = output_dsp_reverb_transition_;
        reverb_transition.begin_block(
            output, channels_, output_dsp_settings_.reverb.enabled);
        if (output_dsp_settings_.reverb.enabled) {
            const auto process_reverb = [this](
                std::span<float> block,
                const tabletfx::audio::OutputReverbMode mode) noexcept {
                if (mode == tabletfx::audio::OutputReverbMode::Spring) {
                    output_dsp_spring_reverb_->process(block, channels_);
                } else {
                    output_dsp_reverb_->process(block, channels_);
                }
            };
            const std::size_t sample_count =
                static_cast<std::size_t>(frames_) * channels_;
            if (output_dsp_reverb_route_transition_remaining_ > 0U) {
                auto previous = std::span<float>(work_.data(), sample_count);
                std::copy(output.begin(), output.end(), previous.begin());
                process_reverb(previous, output_dsp_reverb_route_from_mode_);
                process_reverb(output, output_dsp_settings_.reverb.mode);
                const std::size_t frames = sample_count / channels_;
                for (std::size_t frame = 0U; frame < frames; ++frame) {
                    const std::size_t remaining =
                        output_dsp_reverb_route_transition_remaining_ > frame
                            ? output_dsp_reverb_route_transition_remaining_ - frame
                            : 0U;
                    const float progress = remaining == 0U
                        ? 1.0F
                        : 1.0F - static_cast<float>(remaining - 1U) /
                            static_cast<float>(tabletfx::audio::
                                EffectSwitchTransition::kFrames - 1U);
                    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
                        const std::size_t index = frame * channels_ + channel;
                        output[index] = previous[index] +
                            (output[index] - previous[index]) * progress;
                    }
                }
                output_dsp_reverb_route_transition_remaining_ =
                    output_dsp_reverb_route_transition_remaining_ > frames_
                        ? output_dsp_reverb_route_transition_remaining_ - frames_
                        : 0U;
            } else {
                process_reverb(output, output_dsp_settings_.reverb.mode);
            }
            output_dsp_reverb_was_enabled_ = true;
        } else if (output_dsp_reverb_was_enabled_) {
            if (output_dsp_settings_.reverb.mode ==
                tabletfx::audio::OutputReverbMode::Spring) {
                output_dsp_spring_reverb_->process_bypassed(output, channels_);
            } else {
                output_dsp_reverb_->process_bypassed(output, channels_);
            }
        }
        reverb_transition.end_block(output, channels_);
    }

    [[nodiscard]] std::uint32_t output_dsp_memory_bytes() const noexcept {
        return static_cast<std::uint32_t>(
            output_dsp_chorus_->memory_bytes() + output_dsp_tremolo_->memory_bytes() +
            output_dsp_phaser_->memory_bytes() + output_dsp_flanger_->memory_bytes() +
            output_dsp_delay_->memory_bytes() + output_dsp_reverb_->memory_bytes() +
            output_dsp_spring_reverb_->memory_bytes() +
            (output_dsp_spread_ == nullptr
                ? 0U : output_dsp_spread_->memory_bytes()));
    }

    void process_output_gain() noexcept {
        if (frames_ == 0) return;
        const std::size_t samples = static_cast<std::size_t>(frames_) * channels_;
        auto output = std::span<float>(output_.data(), samples);
        auto& transition = effect_switch_transitions_[effects_.size()];
        transition.begin_block(output, channels_, output_gain_enabled_);
        if (output_gain_enabled_) {
            output_gain_.process(output, channels_);
            if (phase_inverted(static_cast<std::uint32_t>(effects_.size()))) {
                phase_invert_.process(output, channels_);
            }
        }
        transition.end_block(output, channels_);
    }

    void process_output_limiter() noexcept {
        if (frames_ == 0) {
            return;
        }
        const std::size_t samples = static_cast<std::size_t>(frames_) * channels_;
        auto output = std::span<float>(output_.data(), samples);
        auto& transition = effect_switch_transitions_[effects_.size() + 1U];
        transition.begin_block(output, channels_, output_limiter_enabled_);
        if (output_limiter_enabled_) {
            output_limiter_.process(output, channels_);
            if (phase_inverted(static_cast<std::uint32_t>(effects_.size() + 1U))) {
                phase_invert_.process(output, channels_);
            }
        }
        transition.end_block(output, channels_);
        tuner_.apply_output_mute(output, channels_);
        output_meter_.process(std::span<const float>(output.data(), samples), channels_);
    }

    void process_prime_global_eq() noexcept {
        if (frames_ == 0U || prime_global_eq_output_bus_ > 1U) {
            return;
        }
        const auto& config = prime_global_eq_.config();
        const auto& bus = prime_global_eq_output_bus_ == 0U
            ? config.xlr : config.quarter_inch;
        if (!bus.eq_on && bus.level_db == 0.0F) {
            return;
        }
        const std::size_t samples = static_cast<std::size_t>(frames_) * channels_;
        std::span<float> output(output_.data(), samples);
        if (prime_global_eq_output_bus_ == 0U) {
            prime_global_eq_.process_xlr(output, channels_);
        } else {
            prime_global_eq_.process_quarter_inch(output, channels_);
        }
    }

    void process_xr1_global_output_eq() noexcept {
        if (frames_ == 0U) return;
        const std::size_t samples = static_cast<std::size_t>(frames_) * channels_;
        xr1_global_output_eq_.process(
            std::span<float>(output_.data(), samples), channels_);
    }

    void process_prime_rig_width() noexcept {
        if (frames_ == 0U) return;
        const std::size_t samples = static_cast<std::size_t>(frames_) * channels_;
        prime_rig_width_.process(
            std::span<float>(output_.data(), samples), channels_);
    }

    [[nodiscard]] bool set_prime_rig_width(float width_percent) noexcept {
        return prime_rig_width_.configure(width_percent);
    }

    [[nodiscard]] std::uint32_t prime_rig_width_memory_bytes() const noexcept {
        return static_cast<std::uint32_t>(prime_rig_width_.memory_bytes());
    }

    [[nodiscard]] std::uint32_t prime_rig_width_self_test() const noexcept {
        tabletfx::PrimeRigWidth width;
        std::array<float, 2U> full_width{0.25F, -0.75F};
        const auto original = full_width;
        width.process(full_width, 2U);
        if (full_width != original) return 1U;
        std::array<float, 2U> stereo{1.0F, -1.0F};
        if (!width.configure(50.0F)) return 2U;
        width.process(stereo, 2U);
        if (stereo[0] != 0.5F || stereo[1] != -0.5F) return 3U;
        if (!width.configure(0.0F)) return 4U;
        width.process(stereo, 2U);
        if (stereo[0] != 0.0F || stereo[1] != 0.0F) return 5U;
        return 0U;
    }

    void reset() noexcept {
        lfo1_controller_.reset();
        lfo1_block_ = {};
        for (auto& transition : effect_switch_transitions_) {
            transition.reset();
        }
        for (EffectEntry& entry : effects_) {
            entry.effect->reset();
        }
        output_gain_.reset();
        output_limiter_.reset();
        output_dsp_chorus_->reset();
        output_dsp_tremolo_->reset();
        output_dsp_phaser_->reset();
        output_dsp_flanger_->reset();
        output_dsp_delay_->reset();
        output_dsp_reverb_->reset();
        output_dsp_spring_reverb_->reset();
        if (output_dsp_spread_ != nullptr) output_dsp_spread_->reset();
        output_dsp_transition_remaining_ = 0U;
        output_dsp_delay_transition_.reset();
        output_dsp_delay_was_enabled_ = false;
        output_dsp_reverb_transition_.reset();
        output_dsp_reverb_route_from_mode_ =
            tabletfx::audio::OutputReverbMode::Room;
        output_dsp_reverb_route_transition_remaining_ = 0U;
        output_dsp_reverb_was_enabled_ = false;
        output_dsp_spread_transition_.reset();
        output_dsp_spread_was_enabled_ = false;
        prime_global_eq_.reset();
        tone_master_small_hall_->reset();
        tone_master_modulated_large_hall_->reset();
        pitch_ring_mod_->reset();
        resonator_->reset();
        if (ladder_filter_) ladder_filter_->reset();
        if (stereo_harmonic_tremolo_) stereo_harmonic_tremolo_->reset();
        if (ratchet_) {
            const bool was_enabled = ratchet_->enabled();
            ratchet_->reset();
            if (was_enabled) ratchet_->engage();
        }
        if (nonlinear_reverb_) nonlinear_reverb_->reset();
        if (heliosphere_delay_) heliosphere_delay_->reset();
        if (dynamic_bloom_) dynamic_bloom_->reset();
        if (crystal_echoes_) crystal_echoes_->reset();
        if (crisscross_delay_) crisscross_delay_->reset();
        if (tesselator_delay_) tesselator_delay_->reset();
        if (acoustic_simulator_) acoustic_simulator_->reset();
        if (bass_attack_softener_) bass_attack_softener_->reset();
        if (pick_burst_) pick_burst_->reset();
        if (porta_box424_) porta_box424_->reset();
        if (prime_eleven_reverb_) prime_eleven_reverb_->reset();
        if (prime_bbd_delay_) prime_bbd_delay_->reset();
        if (feedbacker_) feedbacker_->reset();
        if (shimmer_verb_) shimmer_verb_->reset();
        if (xr1_wow_flutter_) xr1_wow_flutter_->reset();
        if (mice_distortion_) mice_distortion_->reset();
        if (twelve_string_doubler_) twelve_string_doubler_->reset();
        if (audio_driven_synth_) audio_driven_synth_->reset();
        if (tone_master_tube_bias_tremolo_) {
            tone_master_tube_bias_tremolo_->reset();
        }
        if (spectral_reverb_) spectral_reverb_->reset();
        if (chamber_reverb_) chamber_reverb_->reset();
        if (dattorro_reverb_) dattorro_reverb_->reset();
        if (greer_lightspeed_) greer_lightspeed_->reset();
        if (gate_expander_) gate_expander_->reset();
        if (adaptive_noise_reducer_) adaptive_noise_reducer_->reset();
        if (grunt_boost_) grunt_boost_->reset();
        if (treble_booster_) treble_booster_->reset();
        if (reel_distorted_) reel_distorted_->reset();
        if (brit_viceroy_) brit_viceroy_->reset();
        if (reverse_reverb_) reverse_reverb_->reset();
        if (barber_pole_phaser_) barber_pole_phaser_->reset();
        studio_pan_delay_->reset();
        essex_vibe_->reset();
        if (euclidean_delay_) euclidean_delay_->reset();
        if (prime_drum_machine_) prime_drum_machine_->reset();
        fast_hard_gate_->reset();
        if (plex_verb_) plex_verb_->reset();
        if (muff_fuzz_) muff_fuzz_->reset();
        stereo_filter_->reset();
        step_tremolo_->reset();
        deluxe_looper_->reset();
        chromatic_pitch_delay_->reset();
        cabinet_ir_.reset();
        octave_divider_.reset();
        double_take_.reset();
        xr1_global_eq_.reset();
        xr1_global_output_eq_.reset();
        stadium_seven_band_peq_.reset();
        optical_tremolo_->reset();
        fractal_bias_trem_.reset();
        vibratone_.reset();
        uni_verse_vibe_.reset();
        four_osc_generator_.reset();
        poly_detune_.reset();
        mutant_filter_.reset();
        if (fractal_chromatic_pitch_) {
            fractal_chromatic_pitch_->reset();
        }
        if (fractal_diatonic_harmonizer_) {
            fractal_diatonic_harmonizer_->reset();
        }
        if (fractal_custom_shifter_) {
            fractal_custom_shifter_->reset();
        }
        tone_master_pro_3d_chorus_.reset();
        fractal_surround_delay_.reset();
        signal_controls_.reset();
        tuner_.reset();
        input_meter_.reset();
        output_meter_.reset();
        global_input_gate_open_ = false;
        global_input_gate_detector_envelope_ = 0.0F;
        global_input_gate_hold_remaining_samples_ = 0U;
        global_input_gate_gain_ = global_input_gate_enabled_ ? 0.0F : 1.0F;
        frames_ = 0;
        block_active_ = false;
        block_finished_ = false;
        nam_processed_this_block_ = false;
        for (NamSlot& slot : nam_slots_) slot.transition.reset();
    }

    void reset_modulation_phase() noexcept {
        lfo1_controller_.reset();
        lfo1_block_ = {};
        for (EffectEntry& entry : effects_) {
            entry.effect->reset_modulation_phase();
        }
        essex_vibe_->reset_modulation_phase();
    }

    [[nodiscard]] float meter_peak(std::uint32_t index) const noexcept {
        if (index == 0) {
            return input_meter_.peak();
        }
        if (index == 1) {
            return output_meter_.peak();
        }
        return 0.0F;
    }

    [[nodiscard]] float meter_rms(std::uint32_t index) const noexcept {
        if (index == 0) {
            return input_meter_.rms();
        }
        if (index == 1) {
            return output_meter_.rms();
        }
        return 0.0F;
    }

    [[nodiscard]] float meter_correlation(std::uint32_t index) const noexcept {
        if (index == 0U) return input_meter_.correlation();
        if (index == 1U) return output_meter_.correlation();
        return 1.0F;
    }

    [[nodiscard]] std::uint32_t meter_flags(std::uint32_t index) const noexcept {
        if (index == 0) {
            return input_meter_.clip_flags();
        }
        if (index == 1) {
            return output_meter_.clip_flags();
        }
        return 0;
    }

    [[nodiscard]] std::uint32_t meter_invalid_samples(std::uint32_t index) const noexcept {
        if (index == 0) {
            return input_meter_.invalid_samples();
        }
        if (index == 1) {
            return output_meter_.invalid_samples();
        }
        return 0;
    }

    void clear_meter_clip(std::uint32_t index) noexcept {
        if (index == 0) {
            input_meter_.clear_clip_latch();
        } else if (index == 1) {
            output_meter_.clear_clip_latch();
        }
    }

    void set_tuner_reference(float frequency_hz) noexcept {
        tuner_.set_reference_a4_hz(frequency_hz);
    }

    void set_tuner_muted(bool muted) noexcept {
        tuner_.set_muted_output(muted);
    }

    [[nodiscard]] tabletfx::TunerReading tuner_reading() const noexcept {
        return tuner_.reading();
    }

    [[nodiscard]] std::uint32_t tuner_memory_bytes() const noexcept {
        return static_cast<std::uint32_t>(tuner_.memory_bytes());
    }

    [[nodiscard]] std::uint32_t xr1_global_output_eq_memory_bytes() const noexcept {
        return static_cast<std::uint32_t>(xr1_global_output_eq_.memory_bytes());
    }

    void configure_compressor(float threshold_db, float ratio, float knee_db,
                              float attack_ms, float release_ms,
                              float makeup_db, float mix) noexcept {
        auto* compressor = static_cast<tabletfx::Compressor*>(effects_[6].effect.get());
        tabletfx::CompressorParameters parameters;
        parameters.threshold_db = threshold_db;
        parameters.ratio = ratio;
        parameters.knee_db = knee_db;
        parameters.attack_ms = attack_ms;
        parameters.release_ms = release_ms;
        parameters.makeup_db = makeup_db;
        parameters.mix = mix;
        compressor->set_parameters(parameters);
    }

    [[nodiscard]] bool set_compressor_sidechain_source(std::uint32_t source) noexcept {
        if (source > 2U || (source == 2U && channels_ != 2U)) {
            return false;
        }
        compressor_pre_effect_detector_ = source == 1U;
        compressor_external_sidechain_ = source == 2U;
        return true;
    }

    [[nodiscard]] bool set_pedal_compressor_sidechain_source(
        std::uint32_t source) noexcept {
        if (source > 1U || (source == 1U && channels_ != 2U)) {
            return false;
        }
        pedal_compressor_external_sidechain_ = source == 1U;
        return true;
    }

    [[nodiscard]] bool set_optical_compressor_sidechain_source(
        std::uint32_t source) noexcept {
        if (source > 1U || (source == 1U && channels_ != 2U)) {
            return false;
        }
        optical_compressor_external_sidechain_ = source == 1U;
        return true;
    }

    [[nodiscard]] bool set_fet_compressor_sidechain_source(
        std::uint32_t source) noexcept {
        if (source > 1U || (source == 1U && channels_ != 2U)) {
            return false;
        }
        fet_compressor_external_sidechain_ = source == 1U;
        return true;
    }

    [[nodiscard]] bool set_multiband_compressor_sidechain_source(
        std::uint32_t source) noexcept {
        if (source > 1U || (source == 1U && channels_ != 2U)) {
            return false;
        }
        multiband_compressor_external_sidechain_ = source == 1U;
        return true;
    }

    [[nodiscard]] bool set_fast_hard_gate_sidechain_source(
        std::uint32_t source) noexcept {
        if (source > 1U || (source == 1U && channels_ != 2U)) {
            return false;
        }
        fast_hard_gate_external_sidechain_ = source == 1U;
        return true;
    }

    [[nodiscard]] bool set_noise_gate_sidechain_source(
        std::uint32_t source) noexcept {
        if (source > 1U || (source == 1U && channels_ != 2U)) {
            return false;
        }
        noise_gate_external_sidechain_ = source == 1U;
        return true;
    }

    [[nodiscard]] bool set_auto_swell_sidechain_source(
        std::uint32_t source) noexcept {
        if (source > 1U || (source == 1U && channels_ != 2U)) {
            return false;
        }
        auto_swell_external_sidechain_ = source == 1U;
        return true;
    }

    [[nodiscard]] bool set_gate_expander_sidechain_source(
        std::uint32_t source) noexcept {
        if (source > 1U || (source == 1U && channels_ != 2U)) {
            return false;
        }
        gate_expander_external_sidechain_ = source == 1U;
        return true;
    }

    void edit_drive(float drive) noexcept {
        auto* effect = static_cast<tabletfx::SoftDrive*>(effects_[14].effect.get());
        effect->ramp_drive(drive, effects_[14].enabled ? (sample_rate_ + 99U) / 100U : 0U);
    }

    void configure_drive(float drive) noexcept {
        static_cast<tabletfx::SoftDrive*>(effects_[14].effect.get())->set_drive(drive);
    }

    void configure_clean_boost(float gain_db) noexcept {
        static_cast<tabletfx::CleanBoost*>(effects_[9].effect.get())->set_gain_db(gain_db);
    }

    void configure_overdrive(float drive, float level_db, float mix) noexcept {
        auto* overdrive = static_cast<tabletfx::TransparentOverdrive*>(effects_[10].effect.get());
        tabletfx::TransparentOverdriveParameters parameters;
        parameters.drive = drive;
        parameters.level_db = level_db;
        parameters.mix = mix;
        overdrive->configure(parameters);
    }

    void configure_mid_overdrive(float drive, float boost_db, float level_db,
                                 float mix) noexcept {
        auto* overdrive = static_cast<tabletfx::MidFocusedOverdrive*>(
            effects_[11].effect.get());
        tabletfx::MidFocusedOverdriveParameters parameters;
        parameters.drive = drive;
        parameters.mid_boost_db = boost_db;
        parameters.level_db = level_db;
        parameters.mix = mix;
        overdrive->configure(parameters);
    }

    void configure_high_gain_distortion(float drive, float pre_low_cut_hz,
                                        float pre_high_cut_hz, float post_tone_hz,
                                        float level_db, float mix) noexcept {
        auto* distortion = static_cast<tabletfx::HighGainDistortion*>(effects_[12].effect.get());
        tabletfx::HighGainDistortionParameters parameters;
        parameters.drive = drive;
        parameters.pre_low_cut_hz = pre_low_cut_hz;
        parameters.pre_high_cut_hz = pre_high_cut_hz;
        parameters.post_tone_hz = post_tone_hz;
        parameters.level_db = level_db;
        parameters.mix = mix;
        distortion->configure(parameters);
    }

    void configure_round_fuzz(float fuzz, float level_db, float mix) noexcept {
        auto* effect = static_cast<tabletfx::RoundFuzz*>(effects_[13].effect.get());
        tabletfx::RoundFuzzParameters parameters;
        parameters.fuzz = fuzz;
        parameters.level_db = level_db;
        parameters.mix = mix;
        effect->configure(parameters);
    }

    void configure_eq(float f1, float g1, float q1, float f2, float g2, float q2,
                      float f3, float g3, float q3) noexcept {
        static_cast<tabletfx::LiveThreeBandEQ*>(effects_[20].effect.get())
            ->configure(f1, g1, q1, f2, g2, q2, f3, g3, q3);
    }

    void configure_five_band_eq(float f1, float g1, float q1,
                                std::uint32_t shape1, float slope1,
                                float f2, float g2, float q2,
                                std::uint32_t shape2, float slope2,
                                float f3, float g3, float q3,
                                std::uint32_t shape3, float slope3,
                                float f4, float g4, float q4,
                                std::uint32_t shape4, float slope4,
                                float f5, float g5, float q5,
                                std::uint32_t shape5, float slope5,
                                std::uint32_t solo_band) noexcept {
        const auto shape = [](std::uint32_t value) noexcept {
            return static_cast<tabletfx::FiveBandEQShape>(
                value <= 7U ? value : 255U);
        };
        const std::array<tabletfx::FiveBandEQBand, 5> bands{{
            {f1, g1, q1, shape(shape1), slope1},
            {f2, g2, q2, shape(shape2), slope2},
            {f3, g3, q3, shape(shape3), slope3},
            {f4, g4, q4, shape(shape4), slope4},
            {f5, g5, q5, shape(shape5), slope5},
        }};
        auto* eq = static_cast<tabletfx::FiveBandParametricEQ*>(
            effects_[59].effect.get());
        auto configured_bands = bands;
        const auto current_bands = eq->parameters();
        for (std::size_t band = 0U; band < configured_bands.size(); ++band) {
            configured_bands[band].enabled = current_bands[band].enabled;
        }
        eq->configure(configured_bands);
        eq->set_solo_band(solo_band);
    }

    void set_five_band_eq_band_enabled(std::uint32_t band,
                                       bool enabled) noexcept {
        if (band >= 5U) return;
        static_cast<tabletfx::FiveBandParametricEQ*>(
            effects_[59].effect.get())->set_band_enabled(band, enabled);
    }

    [[nodiscard]] bool looper_command(std::uint32_t command) noexcept {
        auto* looper = static_cast<tabletfx::Looper*>(effects_[60].effect.get());
        switch (command) {
        case 0U: return looper->record();
        case 1U: return looper->play();
        case 2U: return looper->overdub();
        case 3U:
            looper->stop();
            return true;
        case 4U: return looper->undo();
        case 5U: return looper->redo();
        case 6U: return looper->clear();
        case 7U: return looper->double_loop();
        case 8U: return looper->play_once();
        case 9U: return looper->short_cut();
        case 10U: return looper->single_play();
        default: return false;
        }
    }

    [[nodiscard]] bool looper_cut(std::uint32_t keep_percent) noexcept {
        if (keep_percent == 0U || keep_percent >= 100U) {
            return false;
        }
        auto* looper = static_cast<tabletfx::Looper*>(effects_[60].effect.get());
        const std::size_t frames_to_keep =
            looper->loop_frames() * static_cast<std::size_t>(keep_percent) / 100U;
        return looper->cut_after_frames(frames_to_keep);
    }

    [[nodiscard]] bool looper_cut_at_playhead() noexcept {
        return static_cast<tabletfx::Looper*>(effects_[60].effect.get())
            ->cut_at_playhead();
    }

    void configure_looper(bool reverse, bool half_speed, bool double_speed,
                          float overdub_level,
                          float doubler_level_gain,
                          float playback_level_db,
                          float low_cut_hz, float high_cut_hz,
                          bool auto_record_enabled,
                          float auto_record_threshold_db,
                          bool quantization_enabled, double quantization_bpm,
                          std::uint32_t quantization_subdivision,
                          double quantization_sample_rate_hz,
                          bool speed_change_tempo_sync_enabled,
                          bool speed_change_quantization_enabled) noexcept {
        auto* looper = static_cast<tabletfx::Looper*>(effects_[60].effect.get());
        looper->set_reverse(reverse);
        looper->set_overdub_level(overdub_level);
        looper->set_doubler_level_gain(doubler_level_gain);
        looper->set_playback_level_db(playback_level_db);
        looper->set_low_cut_hz(low_cut_hz);
        looper->set_high_cut_hz(high_cut_hz);
        looper->set_auto_record_enabled(auto_record_enabled);
        looper->set_auto_record_threshold_db(auto_record_threshold_db);
        looper->set_quantization_sample_rate(quantization_sample_rate_hz);
        looper->set_quantization_bpm(quantization_bpm);
        looper->set_quantization_subdivision(
            static_cast<tabletfx::effects::LoopBeatSubdivision>(
                quantization_subdivision));
        looper->set_quantization_enabled(quantization_enabled);
        looper->set_speed_change_tempo_sync_enabled(
            speed_change_tempo_sync_enabled);
        looper->set_speed_change_quantization_enabled(
            speed_change_quantization_enabled);
        looper->set_playback_speed(
            double_speed ? tabletfx::LooperSpeed::Double
                         : half_speed ? tabletfx::LooperSpeed::Half
                                      : tabletfx::LooperSpeed::Normal);
    }

    [[nodiscard]] std::uint32_t looper_state() const noexcept {
        const auto* looper = static_cast<const tabletfx::Looper*>(
            effects_[60].effect.get());
        return static_cast<std::uint32_t>(looper->state());
    }

    [[nodiscard]] std::uint32_t looper_frames() const noexcept {
        const auto* looper = static_cast<const tabletfx::Looper*>(
            effects_[60].effect.get());
        const std::size_t frames = looper->loop_frames();
        return frames > std::numeric_limits<std::uint32_t>::max()
                   ? std::numeric_limits<std::uint32_t>::max()
                   : static_cast<std::uint32_t>(frames);
    }

    [[nodiscard]] std::uint32_t looper_channels() const noexcept {
        return static_cast<const tabletfx::Looper*>(
                   effects_[60].effect.get())->channels();
    }

    [[nodiscard]] std::uint32_t looper_copy_samples(
        float* destination, std::uint32_t capacity) const noexcept {
        if (destination == nullptr || capacity == 0U) return 0U;
        const std::size_t copied =
            static_cast<const tabletfx::Looper*>(
                effects_[60].effect.get())->copy_loop_samples(
                    std::span<float>(destination, capacity));
        return copied > std::numeric_limits<std::uint32_t>::max()
                   ? std::numeric_limits<std::uint32_t>::max()
                   : static_cast<std::uint32_t>(copied);
    }

    [[nodiscard]] bool looper_load_samples(
        const float* samples, std::uint32_t sample_count) noexcept {
        if (samples == nullptr || sample_count == 0U) return false;
        return static_cast<tabletfx::Looper*>(
                   effects_[60].effect.get())->load_loop_samples(
                       std::span<const float>(samples, sample_count));
    }

    [[nodiscard]] float* looper_begin_saved_file_layer(
        std::uint32_t slot, std::uint32_t frames, std::uint32_t channels,
        std::uint32_t sample_rate_hz) noexcept {
        auto* looper = static_cast<tabletfx::Looper*>(effects_[60].effect.get());
        if (!looper->begin_saved_loop_file_layer(
                slot, frames, static_cast<std::uint16_t>(channels),
                sample_rate_hz)) {
            return nullptr;
        }
        return looper->saved_loop_file_layer_write_buffer(slot);
    }

    [[nodiscard]] bool looper_advance_saved_file_layer(
        std::uint32_t slot, std::uint32_t sample_count) noexcept {
        return static_cast<tabletfx::Looper*>(effects_[60].effect.get())
            ->advance_saved_loop_file_layer(slot, sample_count);
    }

    [[nodiscard]] bool looper_finish_saved_file_layer(
        std::uint32_t slot) noexcept {
        return static_cast<tabletfx::Looper*>(effects_[60].effect.get())
            ->finish_saved_loop_file_layer(slot);
    }

    [[nodiscard]] bool looper_remove_saved_file_layer(
        std::uint32_t slot) noexcept {
        return static_cast<tabletfx::Looper*>(effects_[60].effect.get())
            ->remove_saved_loop_file_layer(slot);
    }

    [[nodiscard]] std::uint32_t looper_saved_file_layer_count() const noexcept {
        return static_cast<std::uint32_t>(
            static_cast<const tabletfx::Looper*>(effects_[60].effect.get())
                ->saved_loop_file_layer_count());
    }

    [[nodiscard]] std::uint32_t looper_half_speed() const noexcept {
        const auto* looper = static_cast<const tabletfx::Looper*>(
            effects_[60].effect.get());
        return looper->half_speed() ? 1U : 0U;
    }

    [[nodiscard]] std::uint32_t looper_double_speed() const noexcept {
        const auto* looper = static_cast<const tabletfx::Looper*>(
            effects_[60].effect.get());
        return looper->double_speed() ? 1U : 0U;
    }

    [[nodiscard]] std::uint32_t looper_speed_change_pending() const noexcept {
        const auto* looper = static_cast<const tabletfx::Looper*>(
            effects_[60].effect.get());
        return looper->speed_change_pending() ? 1U : 0U;
    }

    [[nodiscard]] std::uint32_t looper_double_pending() const noexcept {
        const auto* looper = static_cast<const tabletfx::Looper*>(
            effects_[60].effect.get());
        return looper->double_pending() ? 1U : 0U;
    }

    [[nodiscard]] bool shuffling_looper_command(std::uint32_t command) noexcept {
        auto* looper = static_cast<tabletfx::effects::ShufflingLooper*>(
            effects_[65].effect.get());
        switch (command) {
        case 0U: return looper->record();
        case 1U: return looper->stop_recording();
        case 2U: return looper->play();
        case 3U:
            looper->stop();
            return true;
        case 4U: return looper->randomize_sequence();
        case 5U: return looper->clear();
        default: return false;
        }
    }

    [[nodiscard]] bool deluxe_looper_command(std::uint32_t command) noexcept {
        switch (command) {
        case 0U: return deluxe_looper_->record();
        case 1U: return deluxe_looper_->play();
        case 2U: return deluxe_looper_->overdub();
        case 3U:
            deluxe_looper_->stop();
            return true;
        case 4U: return deluxe_looper_->undo();
        case 5U: return deluxe_looper_->redo();
        case 6U:
            deluxe_looper_->clear();
            return true;
        case 7U: return deluxe_looper_->play_once();
        default: return false;
        }
    }

    void configure_deluxe_looper(bool reverse, bool half_speed,
                                 float playback_level,
                                 float overdub_decay_db,
                                 float low_cut_hz,
                                 float high_cut_hz) noexcept {
        deluxe_looper_->set_reverse(reverse);
        deluxe_looper_->set_half_speed(half_speed);
        deluxe_looper_->set_playback_level(playback_level);
        deluxe_looper_->set_overdub_decay_db(overdub_decay_db);
        deluxe_looper_->set_low_cut_hz(low_cut_hz);
        deluxe_looper_->set_high_cut_hz(high_cut_hz);
    }

    [[nodiscard]] std::uint32_t deluxe_looper_state() const noexcept {
        return static_cast<std::uint32_t>(deluxe_looper_->state());
    }

    [[nodiscard]] std::uint32_t deluxe_looper_frames() const noexcept {
        const std::size_t frames = deluxe_looper_->loop_frames();
        return frames > std::numeric_limits<std::uint32_t>::max()
                   ? std::numeric_limits<std::uint32_t>::max()
                   : static_cast<std::uint32_t>(frames);
    }

    void configure_shuffling_looper(
        std::uint32_t slices, std::uint32_t sequence_length,
        float shuffle, float pitch_probability, float reverse_probability,
        float repeat_probability, float smoothing, float sequence_drift,
        float playback, float low_cut_hz, float high_cut_hz,
        std::int32_t interval1_semitones,
        std::int32_t interval2_semitones,
        std::uint32_t quantize_recording, float tempo_bpm) noexcept {
        tabletfx::effects::ShufflingLooperParameters parameters;
        parameters.slices = static_cast<std::uint8_t>(
            std::clamp(slices, 2U, 16U));
        parameters.sequence_length = static_cast<std::uint8_t>(
            std::clamp(sequence_length, 1U, 32U));
        parameters.shuffle = shuffle;
        parameters.pitch_probability = pitch_probability;
        parameters.reverse_probability = reverse_probability;
        parameters.repeat_probability = repeat_probability;
        parameters.smoothing = smoothing;
        parameters.sequence_drift = sequence_drift;
        parameters.playback = playback;
        parameters.low_cut_hz = low_cut_hz;
        parameters.high_cut_hz = high_cut_hz;
        parameters.interval1_semitones = static_cast<std::int8_t>(
            std::clamp(interval1_semitones, -12, 12));
        parameters.interval2_semitones = static_cast<std::int8_t>(
            std::clamp(interval2_semitones, -12, 12));
        parameters.quantize_recording = quantize_recording != 0U;
        parameters.tempo_bpm = tempo_bpm;
        static_cast<tabletfx::effects::ShufflingLooper*>(
            effects_[65].effect.get())->configure(parameters);
    }

    [[nodiscard]] std::uint32_t configure_shuffling_looper_capacity(
        const float requested_seconds) noexcept {
        auto* looper = static_cast<tabletfx::effects::ShufflingLooper*>(
            effects_[65].effect.get());
        return static_cast<std::uint32_t>(
            looper->configure_capacity_seconds(requested_seconds));
    }

    [[nodiscard]] std::uint32_t shuffling_looper_state() const noexcept {
        const auto* looper = static_cast<const tabletfx::effects::ShufflingLooper*>(
            effects_[65].effect.get());
        return static_cast<std::uint32_t>(looper->state());
    }

    [[nodiscard]] std::uint32_t shuffling_looper_frames() const noexcept {
        const auto* looper = static_cast<const tabletfx::effects::ShufflingLooper*>(
            effects_[65].effect.get());
        const std::size_t frames = looper->loop_frames();
        return frames > std::numeric_limits<std::uint32_t>::max()
                   ? std::numeric_limits<std::uint32_t>::max()
                   : static_cast<std::uint32_t>(frames);
    }

    [[nodiscard]] std::uint32_t shuffling_looper_steps() const noexcept {
        return static_cast<std::uint32_t>(
            static_cast<const tabletfx::effects::ShufflingLooper*>(
                effects_[65].effect.get())->sequence_steps());
    }

    [[nodiscard]] std::uint32_t shuffling_looper_capacity_status() const noexcept {
        const auto* looper = static_cast<const tabletfx::effects::ShufflingLooper*>(
            effects_[65].effect.get());
        return static_cast<std::uint32_t>(looper->capacity_status());
    }

    [[nodiscard]] float shuffling_looper_capacity_seconds() const noexcept {
        return static_cast<const tabletfx::effects::ShufflingLooper*>(
            effects_[65].effect.get())->capacity_seconds();
    }

    [[nodiscard]] std::uint32_t shuffling_looper_capacity_bytes() const noexcept {
        const std::size_t bytes = static_cast<const tabletfx::effects::ShufflingLooper*>(
            effects_[65].effect.get())->capacity_storage_bytes();
        return bytes > std::numeric_limits<std::uint32_t>::max()
                   ? std::numeric_limits<std::uint32_t>::max()
                   : static_cast<std::uint32_t>(bytes);
    }

    void configure_ten_tap_delay(
        std::uint32_t tap_count, float delay_time_ms, float tempo_bpm,
        std::uint32_t division, float decay_percent, float shuffle_percent,
        float spread_percent, float ratio_percent, std::uint32_t pan_shape,
        float pan_alpha_percent, float low_cut_hz, float high_cut_hz,
        float mix, float level_db, std::uint32_t mono,
        std::uint32_t global_mix_enabled, float global_mix_offset) noexcept {
        auto* delay = static_cast<tabletfx::TenTapDelay*>(effects_[66].effect.get());
        auto parameters = delay->parameters();
        parameters.tap_count = static_cast<std::uint8_t>(
            std::clamp(tap_count, 1U, 10U));
        parameters.delay_time_ms = delay_time_ms;
        parameters.tempo_bpm = tempo_bpm;
        parameters.division = static_cast<tabletfx::TenTapDivision>(
            std::min(division, 15U));
        parameters.decay_percent = decay_percent;
        parameters.shuffle_percent = shuffle_percent;
        parameters.spread_percent = spread_percent;
        parameters.ratio_percent = ratio_percent;
        parameters.pan_shape = static_cast<tabletfx::TenTapPanShape>(
            std::min(pan_shape, 3U));
        parameters.pan_alpha_percent = pan_alpha_percent;
        parameters.low_cut_hz = low_cut_hz;
        parameters.high_cut_hz = high_cut_hz;
        parameters.mix = mix;
        parameters.level_db = level_db;
        parameters.mono = mono != 0U;
        parameters.global_mix_enabled = global_mix_enabled != 0U;
        parameters.global_mix_offset = global_mix_offset;
        delay->set_parameters(parameters);
    }

    void configure_ten_tap_delay_level(std::uint32_t tap, float level_db) noexcept {
        if (tap >= tabletfx::ten_tap_delay_max_taps) return;
        auto* delay = static_cast<tabletfx::TenTapDelay*>(effects_[66].effect.get());
        auto parameters = delay->parameters();
        parameters.tap_level_db[tap] = level_db;
        delay->set_parameters(parameters);
    }

    void configure_rhythm_tap_delay(const float* values,
                                    std::uint32_t value_count) noexcept {
        constexpr std::uint32_t kParameterCount = 38U;
        if (values == nullptr || value_count != kParameterCount) return;
        auto* delay = static_cast<tabletfx::RhythmTapDelay*>(
            effects_[75].effect.get());
        auto parameters = delay->parameters();
        const auto bounded_integer = [](float value,
                                        std::uint32_t maximum) noexcept {
            if (!std::isfinite(value)) return 0U;
            return static_cast<std::uint32_t>(std::clamp(
                value, 0.0F, static_cast<float>(maximum)));
        };
        parameters.common.tap_count = static_cast<std::uint8_t>(
            std::clamp(bounded_integer(values[0], 10U), 1U, 10U));
        parameters.common.tempo_bpm = values[1];
        parameters.quantize = static_cast<tabletfx::TenTapDivision>(
            std::min(bounded_integer(values[2], 15U), 15U));
        parameters.feedback_percent = values[3];
        parameters.common.decay_percent = values[4];
        parameters.common.spread_percent = values[5];
        parameters.common.pan_shape = static_cast<tabletfx::TenTapPanShape>(
            std::min(bounded_integer(values[6], 3U), 3U));
        parameters.common.pan_alpha_percent = values[7];
        parameters.common.low_cut_hz = values[8];
        parameters.common.high_cut_hz = values[9];
        parameters.common.mix = values[10];
        parameters.common.level_db = values[11];
        parameters.common.mono = bounded_integer(values[12], 1U) != 0U;
        for (std::size_t tap = 0; tap < tabletfx::ten_tap_delay_max_taps; ++tap) {
            parameters.tap_time_values[tap] = values[13U + tap];
            parameters.common.tap_level_db[tap] = values[23U + tap];
        }
        parameters.input_gain_db = values[33U];
        parameters.common.global_mix_enabled =
            bounded_integer(values[34U], 1U) != 0U;
        parameters.common.global_mix_offset = values[35U];
        parameters.balance_percent = values[36U];
        parameters.bypass_mode = values[37U] >= 0.5F
            ? tabletfx::RhythmTapBypassMode::mute_fx_in
            : tabletfx::RhythmTapBypassMode::thru;
        delay->set_parameters(parameters);
    }

    void configure_plex_delay_global(
        std::uint32_t active_lines, float tempo_bpm, float master_time,
        float master_level, float master_pan, float decay_seconds,
        float diffusion, float low_cut_hz, float high_cut_hz,
        float pre_delay_ms, std::uint32_t stack_mode, float input_gain_db,
        float mix, float level_db, float balance,
        std::uint32_t input_select, float input_diffusion_mix,
        float input_diffusion_time_ms,
        std::uint32_t kill_dry, std::uint32_t global_mix_enabled,
        float global_mix_offset_percentage_points,
        std::uint32_t bypass_mode) noexcept {
        auto* delay = static_cast<tabletfx::PlexDelay*>(
            effects_[76].effect.get());
        auto parameters = delay->parameters();
        parameters.active_lines = static_cast<std::uint8_t>(
            std::clamp(active_lines, 1U, 8U));
        parameters.tempo_bpm = tempo_bpm;
        parameters.master_time = master_time;
        parameters.master_level = master_level;
        parameters.master_pan = master_pan;
        parameters.decay_seconds = decay_seconds;
        parameters.diffusion = diffusion;
        parameters.low_cut_hz = low_cut_hz;
        parameters.high_cut_hz = high_cut_hz;
        parameters.pre_delay_ms = pre_delay_ms;
        parameters.stack_mode = static_cast<tabletfx::PlexDelayStackMode>(
            std::min(stack_mode, 2U));
        parameters.input_select = static_cast<tabletfx::PlexDelayInputSelect>(
            std::min(input_select, 2U));
        parameters.input_diffusion_mix = input_diffusion_mix;
        parameters.input_diffusion_time_ms = input_diffusion_time_ms;
        parameters.input_gain_db = input_gain_db;
        parameters.mix = mix;
        parameters.global_mix_enabled = global_mix_enabled != 0U;
        parameters.global_mix_offset_percentage_points =
            global_mix_offset_percentage_points;
        parameters.kill_dry = kill_dry != 0U;
        parameters.level_db = level_db;
        parameters.balance = balance;
        parameters.bypass_mode = bypass_mode == 0U
            ? tabletfx::PlexDelayBypassMode::thru
            : tabletfx::PlexDelayBypassMode::mute_fx_in;
        delay->configure(parameters);
    }

    void configure_plex_delay_advanced(
        std::uint32_t filter_type, float filter_frequency_hz, float filter_q,
        float filter_gain_db, std::uint32_t filter_lfo_enabled,
        std::uint32_t filter_lfo_type, float filter_lfo_rate_hz,
        float filter_mod_frequency_hz, std::uint32_t envelope_enabled,
        float envelope_threshold_db, float envelope_attack_ms,
        float envelope_release_ms, float ducker_attenuation_db,
        float ducker_threshold_db, float ducker_release_ms,
        float stereo_spread, std::uint32_t delay_lfo_enabled,
        float delay_lfo_rate_hz, float delay_lfo_depth_ms,
        std::uint32_t delay_lfo_tempo_sync,
        std::uint32_t delay_lfo_division) noexcept {
        auto* delay = static_cast<tabletfx::PlexDelay*>(
            effects_[76].effect.get());
        auto parameters = delay->parameters();
        parameters.wet_filter_type = static_cast<tabletfx::PlexWetFilterType>(
            std::min(filter_type, 8U));
        parameters.wet_filter_frequency_hz = filter_frequency_hz;
        parameters.wet_filter_q = filter_q;
        parameters.wet_filter_gain_db = filter_gain_db;
        parameters.filter_lfo_enabled = filter_lfo_enabled != 0U;
        parameters.filter_lfo_type = static_cast<tabletfx::PlexFilterLfoType>(
            std::min(filter_lfo_type, 3U));
        parameters.filter_lfo_rate_hz = filter_lfo_rate_hz;
        parameters.filter_mod_frequency_hz = filter_mod_frequency_hz;
        parameters.envelope_enabled = envelope_enabled != 0U;
        parameters.envelope_threshold_db = envelope_threshold_db;
        parameters.envelope_attack_ms = envelope_attack_ms;
        parameters.envelope_release_ms = envelope_release_ms;
        parameters.ducker_attenuation_db = ducker_attenuation_db;
        parameters.ducker_threshold_db = ducker_threshold_db;
        parameters.ducker_release_ms = ducker_release_ms;
        parameters.stereo_spread = stereo_spread;
        parameters.delay_lfo_enabled = delay_lfo_enabled != 0U;
        parameters.delay_lfo_rate_hz = delay_lfo_rate_hz;
        parameters.delay_lfo_depth_ms = delay_lfo_depth_ms;
        parameters.delay_lfo_tempo_sync = delay_lfo_tempo_sync != 0U;
        parameters.delay_lfo_division = static_cast<tabletfx::DelayDivision>(
            std::min(delay_lfo_division, 13U));
        delay->configure(parameters);
    }

    void configure_plex_delay_line(std::uint32_t line, float time_ms,
                                   std::uint32_t time_mode,
                                   std::uint32_t division, float level,
                                   float pan) noexcept {
        if (line >= tabletfx::plex_delay_line_count) return;
        auto* delay = static_cast<tabletfx::PlexDelay*>(
            effects_[76].effect.get());
        auto parameters = delay->parameters();
        parameters.time_ms[line] = time_ms;
        parameters.time_mode[line] = static_cast<tabletfx::DelayTimeMode>(
            std::min(time_mode, 1U));
        parameters.division[line] = static_cast<tabletfx::DelayDivision>(
            std::min(division, 11U));
        parameters.line_level[line] = level;
        parameters.line_pan[line] = pan;
        delay->configure(parameters);
    }

    void configure_plex_shift(std::uint32_t enabled, float master_pitch,
                              float master_detune,
                              std::uint32_t direction,
                              float granule_length_ms) noexcept {
        auto* delay = static_cast<tabletfx::PlexDelay*>(
            effects_[76].effect.get());
        auto parameters = delay->parameters();
        parameters.pitch_shift_enabled = enabled != 0U;
        parameters.master_pitch = master_pitch;
        parameters.master_detune = master_detune;
        parameters.pitch_direction = static_cast<tabletfx::PlexPitchDirection>(
            std::min(direction, 1U));
        parameters.pitch_granule_length_ms = granule_length_ms;
        delay->configure(parameters);
    }

    void configure_plex_shift_line(std::uint32_t line, float semitones,
                                   float detune_cents) noexcept {
        if (line >= tabletfx::plex_delay_line_count) return;
        auto* delay = static_cast<tabletfx::PlexDelay*>(
            effects_[76].effect.get());
        auto parameters = delay->parameters();
        parameters.pitch_shift_semitones[line] = semitones;
        parameters.pitch_detune_cents[line] = detune_cents;
        delay->configure(parameters);
    }

    void configure_auto_pan(float rate_hz, float depth, std::uint32_t waveform,
                            std::uint32_t tempo_sync, float tempo_bpm,
                            std::uint32_t division) noexcept {
        auto* panner = static_cast<tabletfx::AutoPan*>(effects_[67].effect.get());
        panner->set_rate_hz(rate_hz);
        panner->set_depth(depth);
        panner->set_waveform(static_cast<tabletfx::AutoPanWaveform>(waveform));
        panner->set_tempo_sync(tempo_sync != 0U, tempo_bpm,
                               static_cast<tabletfx::AutoPanDivision>(division));
    }

    void configure_megatap_delay(
        float delay_time_ms, std::uint32_t tap_count, float time_alpha,
        float time_randomize_percent, std::uint32_t amplitude_shape,
        float amplitude_alpha, float amplitude_randomize_percent,
        std::uint32_t pan_shape, float pan_alpha_percent,
        float stereo_spread_percent, float predelay_ms, float feedback,
        std::uint32_t feedback_tap, float low_cut_hz, float high_cut_hz,
        float diffusion_mix, float diffusion_time_ms,
        float diffusion_lfo_rate_hz, float diffusion_lfo_depth_ms,
        float envelope_threshold_db, float envelope_attack_ms,
        float envelope_release_ms, float input_gain_db, float mix,
        float level_db, std::uint32_t input_select,
        std::uint32_t envelope_enabled,
        std::uint32_t megatap_global_mix_enabled,
        float megatap_global_mix_offset) noexcept {
        auto* delay = static_cast<tabletfx::MegatapDelay*>(effects_[68].effect.get());
        auto parameters = delay->parameters();
        parameters.delay_time_ms = delay_time_ms;
        parameters.tap_count = static_cast<std::uint8_t>(
            std::clamp(tap_count, 1U, 64U));
        parameters.time_alpha = time_alpha;
        parameters.time_randomize_percent = time_randomize_percent;
        parameters.amplitude_shape = static_cast<tabletfx::MegatapAmplitudeShape>(
            std::min(amplitude_shape, 4U));
        parameters.amplitude_alpha = amplitude_alpha;
        parameters.amplitude_randomize_percent = amplitude_randomize_percent;
        parameters.pan_shape = static_cast<tabletfx::MegatapPanShape>(
            std::min(pan_shape, 3U));
        parameters.pan_alpha_percent = pan_alpha_percent;
        parameters.stereo_spread_percent = stereo_spread_percent;
        parameters.predelay_ms = predelay_ms;
        parameters.feedback = feedback;
        parameters.feedback_tap = static_cast<std::uint8_t>(
            std::clamp(feedback_tap, 1U, 64U));
        parameters.low_cut_hz = low_cut_hz;
        parameters.high_cut_hz = high_cut_hz;
        parameters.diffusion_mix = diffusion_mix;
        parameters.diffusion_time_ms = diffusion_time_ms;
        parameters.diffusion_lfo_rate_hz = diffusion_lfo_rate_hz;
        parameters.diffusion_lfo_depth_ms = diffusion_lfo_depth_ms;
        parameters.envelope_threshold_db = envelope_threshold_db;
        parameters.envelope_attack_ms = envelope_attack_ms;
        parameters.envelope_release_ms = envelope_release_ms;
        parameters.input_gain_db = input_gain_db;
        parameters.mix = mix;
        parameters.level_db = level_db;
        parameters.input_select = static_cast<tabletfx::MegatapInputSelect>(
            std::min(input_select, 2U));
        parameters.envelope_enabled = envelope_enabled != 0U;
        parameters.global_mix_enabled = megatap_global_mix_enabled != 0U;
        parameters.global_mix_offset = megatap_global_mix_offset;
        delay->set_parameters(parameters);
    }

    void configure_de_esser(float detector_frequency_hz, float detector_q,
                            float threshold_dbfs, float max_reduction_db,
                            float attack_ms, float release_ms) noexcept {
        auto* de_esser = static_cast<tabletfx::effects::DeEsser*>(
            effects_[69].effect.get());
        auto parameters = de_esser->parameters();
        parameters.detector_frequency_hz = detector_frequency_hz;
        parameters.detector_q = detector_q;
        parameters.threshold_dbfs = threshold_dbfs;
        parameters.max_reduction_db = max_reduction_db;
        parameters.attack_ms = attack_ms;
        parameters.release_ms = release_ms;
        de_esser->configure(parameters);
    }

    void configure_dual_engine_distortion(
        float gain_a, float tone_a, float gain_b, float tone_b,
        float blend, std::uint32_t mode, std::uint32_t bass_boost,
        float level_db) noexcept {
        auto* distortion = static_cast<tabletfx::DualEngineDistortion*>(
            effects_[70].effect.get());
        auto parameters = distortion->parameters();
        parameters.gain_a = gain_a;
        parameters.tone_a = tone_a;
        parameters.gain_b = gain_b;
        parameters.tone_b = tone_b;
        parameters.blend = blend;
        parameters.mode = mode == 1U
            ? tabletfx::DualEngineDistortionMode::Series
            : tabletfx::DualEngineDistortionMode::Blend;
        parameters.bass_boost = bass_boost != 0U;
        parameters.level_db = level_db;
        distortion->set_parameters(parameters);
    }

    void configure_vibe(float rate_hz, float depth, float trem,
                        std::uint32_t stages, float spread,
                        float level, std::uint32_t rate_mode,
                        std::uint32_t note_division,
                        float tempo_bpm) noexcept {
        auto* vibe = static_cast<tabletfx::Vibe*>(effects_[71].effect.get());
        tabletfx::VibeParameters parameters;
        parameters.rate_hz = rate_hz;
        parameters.depth = depth;
        parameters.trem = trem;
        parameters.stages = static_cast<std::uint8_t>(stages);
        parameters.spread = spread;
        parameters.level = level;
        parameters.rate_mode = rate_mode == 1U
            ? tabletfx::VibeRateMode::TempoNote
            : tabletfx::VibeRateMode::Free;
        parameters.note_division = note_division <= static_cast<std::uint32_t>(
                tabletfx::VibeNoteDivision::SixteenthTriplet)
            ? static_cast<tabletfx::VibeNoteDivision>(note_division)
            : tabletfx::VibeNoteDivision::Quarter;
        parameters.tempo_bpm = tempo_bpm;
        vibe->set_parameters(parameters);
    }

    void configure_uni_verse_vibe(float speed_hz, float intensity,
                                  float volume, std::uint32_t rate_mode,
                                  std::uint32_t note_division,
                                  float tempo_bpm,
                                  std::uint32_t tone_mode,
                                  std::uint32_t modulation_mode) noexcept {
        tabletfx::VibeParameters parameters;
        parameters.rate_hz = speed_hz;
        parameters.depth = intensity;
        parameters.trem = 0.0F;
        parameters.stages = 2;
        parameters.spread = 0.0F;
        parameters.level = volume;
        parameters.rate_mode = rate_mode == 1U
            ? tabletfx::VibeRateMode::TempoNote
            : tabletfx::VibeRateMode::Free;
        parameters.note_division = note_division <= static_cast<std::uint32_t>(
                tabletfx::VibeNoteDivision::SixteenthTriplet)
            ? static_cast<tabletfx::VibeNoteDivision>(note_division)
            : tabletfx::VibeNoteDivision::Quarter;
        parameters.tempo_bpm = tempo_bpm;
        parameters.tone_mode = tone_mode == 1U
            ? tabletfx::VibeToneMode::Vintage
            : tabletfx::VibeToneMode::Modern;
        parameters.modulation_mode = modulation_mode == 1U
            ? tabletfx::VibeModulationMode::Vibrato
            : tabletfx::VibeModulationMode::Chorus;
        uni_verse_vibe_.set_parameters(parameters);
    }

    void configure_multi_delay_line(
        std::uint32_t line, float time_ms, std::uint32_t time_mode,
        std::uint32_t division, float feedback, float cross_feedback,
        float level, float pan) noexcept {
        if (line >= tabletfx::multi_delay_line_count) return;
        auto* delay = static_cast<tabletfx::MultiDelay*>(effects_[72].effect.get());
        auto parameters = delay->parameters();
        parameters.time_ms[line] = time_ms;
        parameters.time_mode[line] = time_mode <= 1U
            ? static_cast<tabletfx::DelayTimeMode>(time_mode)
            : static_cast<tabletfx::DelayTimeMode>(255U);
        parameters.division[line] = division < 12U
            ? static_cast<tabletfx::DelayDivision>(division)
            : static_cast<tabletfx::DelayDivision>(255U);
        parameters.feedback[line] = feedback;
        parameters.cross_feedback[line] = cross_feedback;
        parameters.level[line] = level;
        parameters.pan[line] = pan;
        delay->configure(parameters);
    }

    void configure_multi_delay_global(
        float tempo_bpm, float low_cut_hz, float high_cut_hz,
        std::uint32_t low_cut_slope_db_per_octave,
        std::uint32_t high_cut_slope_db_per_octave,
        float input_gain_db, float mix, float level_db,
        std::uint32_t global_mix_enabled, float global_mix_offset,
        std::uint32_t kill_dry) noexcept {
        auto* delay = static_cast<tabletfx::MultiDelay*>(effects_[72].effect.get());
        auto parameters = delay->parameters();
        parameters.tempo_bpm = tempo_bpm;
        parameters.low_cut_hz = low_cut_hz;
        parameters.high_cut_hz = high_cut_hz;
        parameters.low_cut_slope_db_per_octave =
            low_cut_slope_db_per_octave;
        parameters.high_cut_slope_db_per_octave =
            high_cut_slope_db_per_octave;
        parameters.input_gain_db = input_gain_db;
        parameters.mix = mix;
        parameters.level_db = level_db;
        parameters.global_mix_enabled = global_mix_enabled != 0U;
        parameters.global_mix_offset = global_mix_offset;
        parameters.kill_dry = kill_dry != 0U;
        delay->configure(parameters);
    }

    void configure_multi_delay_input_select(
        std::uint32_t input_select) noexcept {
        auto* delay = static_cast<tabletfx::MultiDelay*>(effects_[72].effect.get());
        auto parameters = delay->parameters();
        parameters.input_select = input_select <= 2U
            ? static_cast<tabletfx::MultiDelayInputSelect>(input_select)
            : tabletfx::MultiDelayInputSelect::sum;
        delay->configure(parameters);
    }

    void configure_multi_delay_topology(
        std::uint32_t topology, float series_feedback,
        std::uint32_t feedback_send, std::uint32_t feedback_return,
        float master_time, float master_feedback, float motor_speed) noexcept {
        auto* delay = static_cast<tabletfx::MultiDelay*>(effects_[72].effect.get());
        auto parameters = delay->parameters();
        parameters.topology = topology <= 5U
            ? static_cast<tabletfx::MultiDelayTopology>(topology)
            : static_cast<tabletfx::MultiDelayTopology>(255U);
        parameters.series_feedback = series_feedback;
        parameters.series_feedback_send = feedback_send;
        parameters.series_feedback_return = feedback_return;
        parameters.master_time = master_time;
        parameters.master_feedback = master_feedback;
        parameters.motor_speed = motor_speed;
        delay->configure(parameters);
    }

    void configure_multi_delay_time_lfo(
        std::uint32_t lfo_index, std::uint32_t waveform,
        float phase_degrees, float rate_hz, std::uint32_t tempo_sync,
        std::uint32_t division, float depth_ms) noexcept {
        if (lfo_index >= tabletfx::multi_delay_time_lfo_count) return;
        auto* delay = static_cast<tabletfx::MultiDelay*>(effects_[72].effect.get());
        auto parameters = delay->parameters();
        auto& lfo = parameters.time_lfo[lfo_index];
        lfo.waveform = waveform <= 9U
            ? static_cast<tabletfx::MultiDelayLfoWaveform>(waveform)
            : static_cast<tabletfx::MultiDelayLfoWaveform>(255U);
        lfo.phase_degrees = phase_degrees;
        lfo.rate_hz = rate_hz;
        lfo.tempo_sync = tempo_sync != 0U;
        lfo.division = division <= 13U
            ? static_cast<tabletfx::DelayDivision>(division)
            : static_cast<tabletfx::DelayDivision>(255U);
        lfo.depth_ms = depth_ms;
        delay->configure(parameters);
    }

    void configure_multi_delay_chorus_lfo(
        std::uint32_t line, float rate_hz, float depth_ms) noexcept {
        if (line >= tabletfx::multi_delay_line_count) return;
        auto* delay = static_cast<tabletfx::MultiDelay*>(
            effects_[72].effect.get());
        auto parameters = delay->parameters();
        parameters.chorus_lfo[line].rate_hz = rate_hz;
        parameters.chorus_lfo[line].depth_ms = depth_ms;
        delay->configure(parameters);
    }

    void configure_multi_delay_chorus_master(
        float rate_scale, float depth_scale) noexcept {
        auto* delay = static_cast<tabletfx::MultiDelay*>(
            effects_[72].effect.get());
        auto parameters = delay->parameters();
        parameters.master_chorus_rate_scale = rate_scale;
        parameters.master_chorus_depth_scale = depth_scale;
        delay->configure(parameters);
    }

    void configure_multi_delay_ring_mod(
        float frequency_1_hz, float frequency_2_hz,
        float frequency_3_hz, float frequency_4_hz,
        float mix_1, float mix_2, float mix_3, float mix_4,
        float master_frequency_scale, float master_mix) noexcept {
        auto* delay = static_cast<tabletfx::MultiDelay*>(effects_[72].effect.get());
        auto parameters = delay->parameters();
        parameters.ring_mod_frequency_hz = {
            frequency_1_hz, frequency_2_hz, frequency_3_hz, frequency_4_hz};
        parameters.ring_mod_mix = {mix_1, mix_2, mix_3, mix_4};
        parameters.master_ring_mod_frequency_scale = master_frequency_scale;
        parameters.master_ring_mod_mix = master_mix;
        delay->configure(parameters);
    }

    void configure_multi_delay_bandpass(
        float frequency_1_hz, float frequency_2_hz,
        float frequency_3_hz, float frequency_4_hz,
        float q_1, float q_2, float q_3, float q_4,
        float master_frequency_scale, float master_q_scale) noexcept {
        auto* delay = static_cast<tabletfx::MultiDelay*>(effects_[72].effect.get());
        auto parameters = delay->parameters();
        parameters.bandpass_frequency_hz = {
            frequency_1_hz, frequency_2_hz, frequency_3_hz, frequency_4_hz};
        parameters.bandpass_q = {q_1, q_2, q_3, q_4};
        parameters.master_filter_frequency_scale = master_frequency_scale;
        parameters.master_filter_q_scale = master_q_scale;
        delay->configure(parameters);
    }

    void configure_multi_delay_filter_lfo(
        std::uint32_t waveform, float phase_degrees, float rate_hz,
        std::uint32_t tempo_sync, std::uint32_t division,
        float depth_octaves) noexcept {
        auto* delay = static_cast<tabletfx::MultiDelay*>(effects_[72].effect.get());
        auto parameters = delay->parameters();
        auto& lfo = parameters.bandpass_lfo;
        lfo.waveform = waveform <= 9U
            ? static_cast<tabletfx::MultiDelayLfoWaveform>(waveform)
            : static_cast<tabletfx::MultiDelayLfoWaveform>(255U);
        lfo.phase_degrees = phase_degrees;
        lfo.rate_hz = rate_hz;
        lfo.tempo_sync = tempo_sync != 0U;
        lfo.division = division <= 13U
            ? static_cast<tabletfx::DelayDivision>(division)
            : static_cast<tabletfx::DelayDivision>(255U);
        lfo.depth_octaves = depth_octaves;
        delay->configure(parameters);
    }

    void configure_multi_delay_comb(
        std::uint32_t type,
        float time_1_ms, float time_2_ms,
        float time_3_ms, float time_4_ms,
        float feedback_1, float feedback_2,
        float feedback_3, float feedback_4,
        float master_time_scale, float master_depth) noexcept {
        auto* delay = static_cast<tabletfx::MultiDelay*>(
            effects_[72].effect.get());
        auto parameters = delay->parameters();
        parameters.comb_type = type <= 1U
            ? static_cast<tabletfx::MultiDelayCombType>(type)
            : static_cast<tabletfx::MultiDelayCombType>(255U);
        parameters.comb_time_ms = {
            time_1_ms, time_2_ms, time_3_ms, time_4_ms};
        parameters.comb_feedback = {
            feedback_1, feedback_2, feedback_3, feedback_4};
        parameters.master_comb_time_scale = master_time_scale;
        parameters.master_comb_depth = master_depth;
        delay->configure(parameters);
    }

    void configure_multi_delay_ducker(
        float threshold_db, float attenuation_db, float release_ms) noexcept {
        auto* delay = static_cast<tabletfx::MultiDelay*>(
            effects_[72].effect.get());
        auto parameters = delay->parameters();
        parameters.ducker_threshold_db = threshold_db;
        parameters.ducker_attenuation_db = attenuation_db;
        parameters.ducker_release_ms = release_ms;
        delay->configure(parameters);
    }

    void configure_multi_delay_diffusor_filters(
        float frequency_left_hz, float frequency_right_hz,
        float q_left, float q_right, float master_frequency_scale,
        float master_q_scale, float stereo_spread) noexcept {
        auto* delay = static_cast<tabletfx::MultiDelay*>(
            effects_[72].effect.get());
        auto parameters = delay->parameters();
        parameters.diffusor_filter_frequency_hz = {
            frequency_left_hz, frequency_right_hz};
        parameters.diffusor_filter_q = {q_left, q_right};
        parameters.diffusor_master_filter_frequency_scale =
            master_frequency_scale;
        parameters.diffusor_master_filter_q_scale = master_q_scale;
        parameters.diffusor_stereo_spread = stereo_spread;
        delay->configure(parameters);
    }

    void configure_multi_delay_diffusor_filter_lfo(
        std::uint32_t waveform, float phase_degrees, float rate_hz,
        std::uint32_t tempo_sync, std::uint32_t division,
        float depth_octaves) noexcept {
        auto* delay = static_cast<tabletfx::MultiDelay*>(
            effects_[72].effect.get());
        auto parameters = delay->parameters();
        auto& lfo = parameters.diffusor_filter_lfo;
        lfo.waveform = waveform <= 9U
            ? static_cast<tabletfx::MultiDelayLfoWaveform>(waveform)
            : static_cast<tabletfx::MultiDelayLfoWaveform>(255U);
        lfo.phase_degrees = phase_degrees;
        lfo.rate_hz = rate_hz;
        lfo.tempo_sync = tempo_sync != 0U;
        lfo.division = division <= 13U
            ? static_cast<tabletfx::DelayDivision>(division)
            : static_cast<tabletfx::DelayDivision>(255U);
        lfo.depth_octaves = depth_octaves;
        delay->configure(parameters);
    }

    void configure_multi_delay_diffusor_envelope(
        std::uint32_t enabled, float threshold_db, float attack_ms,
        float release_ms) noexcept {
        auto* delay = static_cast<tabletfx::MultiDelay*>(
            effects_[72].effect.get());
        auto parameters = delay->parameters();
        parameters.diffusor_swell_enabled = enabled != 0U;
        parameters.diffusor_swell_threshold_db = threshold_db;
        parameters.diffusor_swell_attack_ms = attack_ms;
        parameters.diffusor_swell_release_ms = release_ms;
        delay->configure(parameters);
    }

    void configure_multi_delay_echo_drive(
        std::uint32_t enabled, float drive_db) noexcept {
        auto* delay = static_cast<tabletfx::MultiDelay*>(
            effects_[72].effect.get());
        auto parameters = delay->parameters();
        parameters.echo_drive_enabled = enabled != 0U;
        parameters.echo_drive_db = drive_db;
        delay->configure(parameters);
    }

    void configure_porta_preamp(float gain_1_db, float gain_2_db,
                                float bass_db, float treble_db,
                                float level_db) noexcept {
        auto* preamp = static_cast<tabletfx::PortaPreamp*>(
            effects_[73].effect.get());
        auto parameters = preamp->parameters();
        parameters.gain_1_db = gain_1_db;
        parameters.gain_2_db = gain_2_db;
        parameters.bass_db = bass_db;
        parameters.treble_db = treble_db;
        parameters.level_db = level_db;
        preamp->set_parameters(parameters);
    }

    void configure_pitch_sequence(const float* values,
                                  std::uint32_t value_count) noexcept {
        constexpr std::uint32_t kParameterCount = 44U;
        if (values == nullptr || value_count != kParameterCount) return;
        const auto selector = [](float value, std::uint32_t maximum) noexcept {
            if (!std::isfinite(value)) return 0U;
            return static_cast<std::uint32_t>(std::clamp(
                std::lround(value), 0L, static_cast<long>(maximum)));
        };
        tabletfx::effects::PitchSequenceParameters parameters;
        for (std::size_t step = 0; step < parameters.semitones.size(); ++step) {
            const float requested = values[step];
            parameters.semitones[step] = std::isfinite(requested)
                ? static_cast<int>(std::lround(std::clamp(requested, -12.0F, 12.0F)))
                : 0;
            parameters.mode[step] = static_cast<
                tabletfx::effects::PitchSequenceStepMode>(
                    selector(values[16U + step], 2U));
        }
        parameters.steps = static_cast<std::uint8_t>(selector(values[32], 16U));
        parameters.run = std::isfinite(values[33]) && values[33] >= 0.5F;
        parameters.time_mode = selector(values[34], 1U) == 1U
            ? tabletfx::DelayTimeMode::tempo_sync
            : tabletfx::DelayTimeMode::milliseconds;
        parameters.division = static_cast<tabletfx::DelayDivision>(
            selector(values[35], static_cast<std::uint32_t>(
                tabletfx::DelayDivision::sixteenth_triplet)));
        parameters.free_step_ms = values[36];
        parameters.tempo_bpm = values[37];
        parameters.glide_ms = values[38];
        parameters.glitch_depth_semitones = static_cast<std::uint8_t>(
            selector(values[39], 12U));
        parameters.glitch_interval_ms = values[40];
        parameters.freeze_window_ms = values[41];
        parameters.mix = values[42];
        parameters.level = values[43];
        static_cast<tabletfx::effects::PitchSequence*>(effects_[74].effect.get())
            ->configure(parameters);
    }

    void configure_poly_sustain(float interval_semitones, float attack_ms,
                                float decay_ms, float fx_level, float level_db,
                                std::uint32_t operation) noexcept {
        tabletfx::effects::PolySustainParameters parameters;
        parameters.interval_semitones = interval_semitones;
        parameters.attack_ms = attack_ms;
        parameters.decay_ms = decay_ms;
        parameters.fx_level = fx_level;
        parameters.level_db = level_db;
        parameters.operation = static_cast<
            tabletfx::effects::PolySustainOperation>(
                std::min(operation, 2U));
        static_cast<tabletfx::effects::PolySustain*>(effects_[91].effect.get())
            ->configure(parameters);
    }

    void configure_step_filter_delay(const float* values,
                                     std::uint32_t value_count) noexcept {
        if (values == nullptr || value_count != 33U) return;
        const auto enum_index = [](float value, std::uint32_t maximum) noexcept {
            if (!std::isfinite(value)) return 0U;
            return static_cast<std::uint32_t>(std::clamp(
                std::round(value), 0.0F, static_cast<float>(maximum)));
        };
        tabletfx::StepFilterDelayParameters parameters;
        parameters.delay_time_ms = values[0];
        parameters.delay_tempo_sync = std::isfinite(values[1]) && values[1] >= 0.5F;
        parameters.delay_division = static_cast<tabletfx::DelayDivision>(
            enum_index(values[2], static_cast<std::uint32_t>(
                tabletfx::DelayDivision::sixty_fourth)));
        parameters.step_tempo_sync = std::isfinite(values[3]) && values[3] >= 0.5F;
        parameters.tempo_bpm = values[4];
        parameters.step_division = static_cast<tabletfx::DelayDivision>(
            enum_index(values[5], static_cast<std::uint32_t>(
                tabletfx::DelayDivision::sixty_fourth)));
        parameters.step_rate_hz = values[6];
        parameters.feedback = values[7];
        parameters.mix = values[8];
        parameters.filter_mode = static_cast<tabletfx::StepFilterDelayMode>(
            enum_index(values[9], static_cast<std::uint32_t>(
                tabletfx::StepFilterDelayMode::Notch)));
        parameters.minimum_cutoff_hz = values[10];
        parameters.maximum_cutoff_hz = values[11];
        parameters.resonance_q = values[12];
        parameters.depth = values[13];
        parameters.shape = values[14];
        parameters.smoothing_ms = values[15];
        parameters.step_phase = values[16];
        for (std::size_t index = 0; index < parameters.steps.size(); ++index) {
            parameters.steps[index] = values[17U + index];
        }
        static_cast<tabletfx::StepFilterDelay*>(effects_[92].effect.get())
            ->configure(parameters);
    }

    void configure_volume_pan(const float* values,
                              std::uint32_t value_count) noexcept {
        if (values == nullptr || value_count != 11U) return;
        const auto enum_index = [](float value, std::uint32_t maximum) noexcept {
            if (!std::isfinite(value)) return 0U;
            return static_cast<std::uint32_t>(std::clamp(
                std::round(value), 0.0F, static_cast<float>(maximum)));
        };
        tabletfx::VolumePanParameters parameters;
        parameters.volume = values[0];
        parameters.minimum_db = values[1];
        parameters.maximum_db = values[2];
        parameters.taper = static_cast<tabletfx::VolumePanTaper>(
            enum_index(values[3], 6U));
        parameters.balance_percent = values[4];
        parameters.input_select = static_cast<tabletfx::VolumePanInputSelect>(
            enum_index(values[5], 2U));
        parameters.pan_left_percent = values[6];
        parameters.pan_right_percent = values[7];
        parameters.output_level_db = values[8];
        parameters.bypassed = std::isfinite(values[9]) && values[9] >= 0.5F;
        parameters.bypass_mode = static_cast<tabletfx::VolumePanBypassMode>(
            enum_index(values[10], 1U));
        static_cast<tabletfx::VolumePan*>(effects_[93].effect.get())
            ->set_parameters(parameters);
    }

    void configure_stereo_filter(const float* values,
                                 std::uint32_t value_count) noexcept {
        if (values == nullptr || (value_count != 35U && value_count != 36U &&
                                  value_count != 37U && value_count != 38U &&
                                  value_count != 39U)) {
            return;
        }
        const auto enum_index = [](float value, std::uint32_t maximum) noexcept {
            if (!std::isfinite(value)) return 0U;
            return static_cast<std::uint32_t>(std::clamp(
                std::round(value), 0.0F, static_cast<float>(maximum)));
        };
        tabletfx::StereoFilterParameters parameters;
        parameters.type = static_cast<tabletfx::StereoFilterType>(
            enum_index(values[0], 20U));
        parameters.frequency_hz = values[1];
        parameters.order = static_cast<std::uint8_t>(enum_index(values[2], 4U));
        parameters.q = values[3];
        parameters.gain_db = values[4];
        parameters.low_cut_hz = values[5];
        parameters.high_cut_hz = values[6];
        parameters.pan_left_percent = values[7];
        parameters.pan_right_percent = values[8];
        parameters.phase_invert = static_cast<tabletfx::StereoFilterPhaseInvert>(
            enum_index(values[9], 3U));
        parameters.delay_time_ms = values[10];
        parameters.depth = values[11];
        parameters.feedback = values[12];
        parameters.level_db = values[13];
        parameters.balance_percent = values[14];
        parameters.lfo_enabled = std::isfinite(values[15]) && values[15] >= 0.5F;
        parameters.lfo_shape = static_cast<tabletfx::StereoFilterLfoShape>(
            enum_index(values[16], 9U));
        parameters.lfo_rate_hz = values[17];
        parameters.lfo_duty_percent = values[18];
        parameters.mod_frequency_hz = values[19];
        parameters.lfo_quantize_steps = static_cast<std::uint8_t>(
            enum_index(values[20], 32U));
        parameters.mode = static_cast<tabletfx::StereoFilterMode>(
            enum_index(values[21], 3U));
        parameters.sweep_shape = values[22];
        parameters.lfo_tempo_sync =
            std::isfinite(values[23]) && values[23] >= 0.5F;
        parameters.lfo_tempo_bpm = values[24];
        parameters.lfo_beats_per_cycle = values[25];
        parameters.sensitivity_db = values[26];
        parameters.attack_time_ms = values[27];
        parameters.release_time_ms = values[28];
        parameters.emphasis = values[29];
        parameters.ladder_resonance = values[30];
        parameters.ladder_drive = values[31];
        parameters.ladder_bass_comp = values[32];
        parameters.ladder_order = static_cast<std::uint8_t>(
            enum_index(values[33], 4U));
        parameters.mix_percent = values[34];
        if (value_count >= 36U) {
            parameters.detector_source =
                static_cast<tabletfx::StereoFilterDetectorSource>(
                    enum_index(values[35], 1U));
        }
        if (value_count >= 37U) {
            parameters.allpass_stages = static_cast<std::uint8_t>(
                enum_index(values[36], 12U));
        }
        if (value_count >= 38U) {
            parameters.allpass_feedback = values[37];
        }
        if (value_count >= 39U) {
            parameters.lfo_astable_beta = values[38];
        }
        stereo_filter_->set_parameters(parameters);
    }

    // Config vector order: rate Hz, depth, step count, 16 normalized levels,
    // transition milliseconds. These are project-authored controls.
    void configure_step_tremolo(const float* values,
                                std::uint32_t value_count) noexcept {
        if (values == nullptr || value_count != 20U) return;
        const float requested_count = std::isfinite(values[2])
                                          ? std::round(values[2])
                                          : 8.0F;
        const auto step_count = static_cast<std::uint8_t>(std::clamp(
            requested_count, 1.0F,
            static_cast<float>(tabletfx::kStepTremoloMaximumSteps)));

        step_tremolo_->set_rate_hz(values[0]);
        step_tremolo_->set_depth(values[1]);
        step_tremolo_->set_step_count(step_count);
        for (std::size_t step = 0;
             step < tabletfx::kStepTremoloMaximumSteps; ++step) {
            step_tremolo_->set_step_level(
                static_cast<std::uint8_t>(step), values[3U + step]);
        }
        step_tremolo_->set_transition_ms(values[19]);
    }

    void configure_delay(float delay_ms, float feedback, float mix) noexcept {
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure(delay_ms, feedback, mix);
    }

    void configure_delay_stereo_wet_width(float width) noexcept {
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure_stereo_wet_width(width);
    }

    [[nodiscard]] float delay_stereo_wet_width() const noexcept {
        return static_cast<const tabletfx::Delay*>(effects_[21].effect.get())
            ->stereo_wet_width();
    }

    void configure_delay_repeat_filters(bool enabled, float low_cut_hz,
                                        float high_cut_hz) noexcept {
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure_repeat_filters(enabled, low_cut_hz, high_cut_hz);
    }

    void configure_delay_global_mix(bool enabled, float offset) noexcept {
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure_global_mix_offset(enabled, offset);
    }

    [[nodiscard]] float delay_time_ms() const noexcept {
        return static_cast<const tabletfx::Delay*>(effects_[21].effect.get())
            ->delay_time_ms();
    }

    [[nodiscard]] float delay_storage_peak() const noexcept {
        return static_cast<const tabletfx::Delay*>(effects_[21].effect.get())
            ->storage_peak();
    }

    [[nodiscard]] float delay_tap_sample(std::uint16_t channel) const noexcept {
        return static_cast<const tabletfx::Delay*>(effects_[21].effect.get())
            ->tap_sample(channel);
    }

    [[nodiscard]] std::uint32_t delay_write_frame() const noexcept {
        return static_cast<std::uint32_t>(
            static_cast<const tabletfx::Delay*>(effects_[21].effect.get())->write_frame());
    }

    [[nodiscard]] bool effect_enabled(std::uint32_t index) const noexcept {
        return stage_enabled(index);
    }

    [[nodiscard]] float compressor_gain_reduction_db(
        std::uint32_t index) const noexcept {
        if (index >= effects_.size() || !effects_[index].enabled) {
            return 0.0F;
        }
        switch (index) {
        case 5U:
        case 6U:
        case 23U:
        case 24U:
        case 45U:
            return effects_[index].effect->gain_reduction_db();
        default:
            return 0.0F;
        }
    }

    [[nodiscard]] std::uintptr_t
    multiband_compressor_band_gain_reduction_buffer() noexcept {
        if (!effect_enabled(45U)) {
            multiband_compressor_band_gain_reduction_snapshot_ = {};
        } else {
            const auto* compressor =
                static_cast<const tabletfx::MultibandCompressor*>(
                    effects_[45U].effect.get());
            multiband_compressor_band_gain_reduction_snapshot_ =
                compressor->gain_reduction_db_by_band();
        }
        return reinterpret_cast<std::uintptr_t>(
            multiband_compressor_band_gain_reduction_snapshot_.data());
    }

    void configure_delay_trails_on_bypass(bool enabled) noexcept {
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure_trails_on_bypass(enabled);
    }

    void configure_delay_bbd_style(bool enabled) noexcept {
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure_bbd_style(enabled);
    }

    void configure_delay_bbd_mode(bool mod) noexcept {
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure_bbd_mode(mod);
    }

    void configure_delay_tape_echo(bool enabled, float saturation,
                                   float wow_depth_ms, float wow_rate_hz,
                                   float flutter_depth_ms,
                                   float flutter_rate_hz) noexcept {
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure_tape_echo(enabled, saturation, wow_depth_ms, wow_rate_hz,
                                  flutter_depth_ms, flutter_rate_hz);
    }

    void configure_delay_tempo(float bpm, std::uint32_t division,
                               float feedback, float mix) noexcept {
        const auto safe_division = division <= 13U
            ? static_cast<tabletfx::DelayDivision>(division)
            : static_cast<tabletfx::DelayDivision>(255U);
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure_tempo(bpm, safe_division, feedback, mix);
    }

    void configure_delay_ping_pong(bool enabled) noexcept {
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure_ping_pong(enabled);
    }

    void configure_delay_dual(float delay_a_ms, float feedback_a, float mix_a,
                               float delay_b_ms, float feedback_b, float mix_b) noexcept {
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure_dual(delay_a_ms, feedback_a, mix_a,
                             delay_b_ms, feedback_b, mix_b);
    }

    void configure_delay_multitap(bool enabled, float feedback, float mix) noexcept {
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure_multitap(enabled, feedback, mix);
    }

    void configure_delay_multitap_tap(std::uint32_t tap, float delay_ms,
                                      float level, float pan) noexcept {
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure_multitap_tap(tap, delay_ms, level, pan);
    }

    void configure_delay_tape_heads(bool enabled, float spacing_ms,
                                    std::uint32_t selected_heads) noexcept {
        static_cast<tabletfx::Delay*>(effects_[21].effect.get())
            ->configure_tape_heads(enabled, spacing_ms,
                                   static_cast<std::uint8_t>(selected_heads));
    }

    void configure_pitch(float semitones) noexcept {
        static_cast<tabletfx::PolyPitchShifter*>(effects_[22].effect.get())
            ->set_pitch_semitones(semitones);
    }

    void configure_pitch_mix(float mix) noexcept {
        static_cast<tabletfx::PolyPitchShifter*>(effects_[22].effect.get())
            ->set_mix(mix);
    }

    void configure_pitch_level(float level_db) noexcept {
        static_cast<tabletfx::PolyPitchShifter*>(effects_[22].effect.get())
            ->set_level_db(level_db);
    }

    void configure_pitch_global_mix(std::uint32_t enabled,
                                    float offset_percentage_points) noexcept {
        auto* shifter =
            static_cast<tabletfx::PolyPitchShifter*>(effects_[22].effect.get());
        shifter->set_global_mix_enabled(enabled != 0U);
        shifter->set_global_mix_offset_percentage_points(offset_percentage_points);
    }

    void configure_pitch_expression(float target_semitones,
                                    float position) noexcept {
        static_cast<tabletfx::PolyPitchShifter*>(effects_[22].effect.get())
            ->set_expression_position(target_semitones, position);
    }

    void configure_chromatic_pitch_delay(
        tabletfx::ChromaticPitchDelayParameters parameters) noexcept {
        chromatic_pitch_delay_->configure(parameters);
    }

    void configure_filters(float high_pass_hz, float low_pass_hz) noexcept {
        static_cast<tabletfx::LiveCutoff<tabletfx::HighPassFilter>*>(effects_[2].effect.get())->configure(high_pass_hz);
        static_cast<tabletfx::LiveCutoff<tabletfx::LowPassFilter>*>(effects_[3].effect.get())->configure(low_pass_hz);
    }

    void configure_input_gain(float gain_db) noexcept {
        static_cast<tabletfx::Gain*>(effects_[0].effect.get())->set_gain_db_immediate(gain_db);
    }

    void configure_output_gain(float gain_db) noexcept {
        output_gain_.set_gain_db_immediate(gain_db);
    }

    void configure_prime_global_eq_bus(
        std::uint32_t output_bus, std::uint32_t eq_on, float level_db,
        std::uint32_t low_band_mode, std::uint32_t high_band_mode,
        float frequency_0, float gain_0, float quality_0,
        float frequency_1, float gain_1, float quality_1,
        float frequency_2, float gain_2, float quality_2,
        float frequency_3, float gain_3, float quality_3) noexcept {
        if (output_bus > 1U) return;
        auto config = prime_global_eq_.config();
        auto& bus = output_bus == 0U ? config.xlr : config.quarter_inch;
        bus.eq_on = eq_on != 0U;
        bus.level_db = level_db;
        bus.low_band_mode = static_cast<tabletfx::effects::PrimeGlobalEqEdgeMode>(
            low_band_mode);
        bus.high_band_mode = static_cast<tabletfx::effects::PrimeGlobalEqEdgeMode>(
            high_band_mode);
        bus.bands = {{{frequency_0, gain_0, quality_0},
                      {frequency_1, gain_1, quality_1},
                      {frequency_2, gain_2, quality_2},
                      {frequency_3, gain_3, quality_3}}};
        prime_global_eq_.configure(config);
    }

    void set_prime_global_eq_output_bus(std::uint32_t output_bus) noexcept {
        if (output_bus <= 1U) prime_global_eq_output_bus_ = output_bus;
    }

    void ramp_input_gain(float gain_db) noexcept {
        static_cast<tabletfx::Gain*>(effects_[0].effect.get())->set_gain_db(gain_db);
    }

    [[nodiscard]] bool set_input_gate_enabled(bool enabled) noexcept {
        global_input_gate_enabled_ = enabled;
        return true;
    }

    [[nodiscard]] bool set_input_gate_threshold_db(float threshold_db) noexcept {
        if (!std::isfinite(threshold_db)) return false;
        global_input_gate_threshold_db_ = std::clamp(
            threshold_db, kGlobalInputGateMinimumDb,
            kGlobalInputGateMaximumDb);
        global_input_gate_open_threshold_ = std::pow(
            10.0F, global_input_gate_threshold_db_ * 0.05F);
        global_input_gate_close_threshold_ =
            global_input_gate_open_threshold_ * std::pow(
                10.0F, -kGlobalInputGateHysteresisDb * 0.05F);
        return true;
    }

    void process_global_input_gate(std::span<float> audio) noexcept {
        const bool gate_active = global_input_gate_enabled_ ||
                                 global_input_gate_gain_ != 1.0F;
        if (!gate_active) return;
        const std::size_t frames = audio.size() / channels_;
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            const std::size_t offset = frame * channels_;
            float frame_peak = 0.0F;
            for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
                const float sample = audio[offset + channel];
                if (std::isfinite(sample)) {
                    frame_peak = std::max(frame_peak, std::abs(sample));
                }
            }
            if (global_input_gate_enabled_) {
                global_input_gate_detector_envelope_ = std::max(
                    frame_peak, global_input_gate_detector_envelope_ *
                        input_gate_detector_release_coefficient_);
                if (global_input_gate_detector_envelope_ >=
                    global_input_gate_open_threshold_) {
                    global_input_gate_open_ = true;
                    global_input_gate_hold_remaining_samples_ =
                        input_gate_hold_duration_samples_;
                } else if (global_input_gate_open_ &&
                           global_input_gate_detector_envelope_ <
                               global_input_gate_close_threshold_) {
                    if (global_input_gate_hold_remaining_samples_ > 0U) {
                        --global_input_gate_hold_remaining_samples_;
                    } else {
                        global_input_gate_open_ = false;
                    }
                }
            }
            const float target = global_input_gate_enabled_ &&
                                 !global_input_gate_open_ ? 0.0F : 1.0F;
            const float coefficient = target > global_input_gate_gain_
                ? input_gate_attack_coefficient_
                : input_gate_release_coefficient_;
            global_input_gate_gain_ = target + coefficient *
                (global_input_gate_gain_ - target);
            if (std::abs(global_input_gate_gain_ - target) < 1.0e-6F) {
                global_input_gate_gain_ = target;
            }
            for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
                float& sample = audio[offset + channel];
                if (!std::isfinite(sample)) sample = 0.0F;
                sample *= global_input_gate_gain_;
            }
        }
    }

    void ramp_output_gain(float gain_db) noexcept {
        output_gain_.set_gain_db(gain_db);
    }

    void configure_pedal_compressor(float sensitivity, float sustain, float attack,
                                    float level_db) noexcept {
        tabletfx::PedalCompressorParameters parameters;
        parameters.sensitivity = sensitivity;
        parameters.sustain = sustain;
        parameters.attack = attack;
        parameters.level_db = level_db;
        static_cast<tabletfx::PedalCompressor*>(effects_[5].effect.get())
            ->set_parameters(parameters);
    }

    void configure_noise_gate(float threshold_db, float attenuation_db,
                              float hysteresis_db, float attack_ms,
                              float hold_ms, float release_ms) noexcept {
        tabletfx::NoiseGateParameters parameters;
        parameters.threshold_db = threshold_db;
        parameters.attenuation_db = attenuation_db;
        parameters.hysteresis_db = hysteresis_db;
        parameters.attack_ms = attack_ms;
        parameters.hold_ms = hold_ms;
        parameters.release_ms = release_ms;
        static_cast<tabletfx::NoiseGate*>(effects_[4].effect.get())
            ->configure(static_cast<float>(sample_rate_), parameters);
    }

    [[nodiscard]] bool configure_pre_pedal_pitch(
        std::uint32_t mode, std::int32_t semitones, float dry_percent,
        float down_percent, float up_percent) noexcept {
        if (mode > static_cast<std::uint32_t>(
                       tabletfx::PrePedalPitchMode::Octaver)) {
            return false;
        }
        tabletfx::PrePedalPitchParameters parameters;
        parameters.mode = static_cast<tabletfx::PrePedalPitchMode>(mode);
        parameters.semitones = semitones;
        parameters.dry_percent = dry_percent;
        parameters.down_percent = down_percent;
        parameters.up_percent = up_percent;
        return pre_pedal_pitch_engine_.set_parameters(parameters);
    }

    [[nodiscard]] std::size_t pre_pedal_pitch_memory_bytes() const noexcept {
        return pre_pedal_pitch_engine_.memory_bytes();
    }

    [[nodiscard]] std::uint32_t pre_pedal_pitch_latency_samples()
        const noexcept {
        return pre_pedal_pitch_engine_.latency_samples();
    }

    void configure_fast_hard_gate(float threshold_db, float floor_db,
                                  float hysteresis_db, float attack_ms,
                                  float hold_ms, float release_ms) noexcept {
        tabletfx::FastHardGateParameters parameters;
        parameters.threshold_db = threshold_db;
        parameters.floor_db = floor_db;
        parameters.hysteresis_db = hysteresis_db;
        parameters.attack_ms = attack_ms;
        parameters.hold_ms = hold_ms;
        parameters.release_ms = release_ms;
        fast_hard_gate_->configure(static_cast<float>(sample_rate_), parameters);
    }

    void configure_gate_expander(float mode, float threshold_db, float ratio,
                                 float attenuation_db, float attack_ms,
                                 float release_ms, float hold_ms, float knee_db,
                                 float detector, float sidechain,
                                 float low_cut_hz, float high_cut_hz) noexcept {
        const auto selector = [](float value, std::uint32_t maximum,
                                 std::uint32_t fallback) noexcept {
            if (!std::isfinite(value)) return fallback;
            return static_cast<std::uint32_t>(std::lround(std::clamp(
                value, 0.0F, static_cast<float>(maximum))));
        };
        gate_expander_parameters_.mode =
            static_cast<tabletfx::GateExpanderMode>(selector(mode, 3U, 2U));
        gate_expander_parameters_.threshold_db = threshold_db;
        gate_expander_parameters_.ratio = ratio;
        gate_expander_parameters_.attenuation_db = attenuation_db;
        gate_expander_parameters_.attack_ms = attack_ms;
        gate_expander_parameters_.release_ms = release_ms;
        gate_expander_parameters_.hold_ms = hold_ms;
        gate_expander_parameters_.knee_db = knee_db;
        gate_expander_parameters_.detector =
            static_cast<tabletfx::GateExpanderDetector>(selector(detector, 1U, 1U));
        gate_expander_parameters_.sidechain =
            static_cast<tabletfx::GateExpanderSidechain>(selector(sidechain, 2U, 0U));
        gate_expander_parameters_.low_cut_hz = low_cut_hz;
        gate_expander_parameters_.high_cut_hz = high_cut_hz;
        if (gate_expander_) {
            gate_expander_->configure(static_cast<float>(sample_rate_),
                                      gate_expander_parameters_);
        }
    }

    void configure_adaptive_noise_reducer(float line_frequency,
                                           float strength_percent,
                                           float learn_below_dbfs,
                                           float quiet_hold_ms) noexcept {
        tabletfx::AdaptiveNoiseReducerParameters parameters;
        if (std::isfinite(line_frequency)) {
            const auto selected = static_cast<std::uint32_t>(std::lround(
                std::clamp(line_frequency, 0.0F, 1.0F)));
            parameters.line_frequency = selected == 0U
                ? tabletfx::ACLineFrequency::Hz50
                : tabletfx::ACLineFrequency::Hz60;
        }
        parameters.strength_percent = strength_percent;
        parameters.learn_below_dbfs = learn_below_dbfs;
        parameters.quiet_hold_ms = quiet_hold_ms;
        adaptive_noise_reducer_parameters_ = parameters;
        if (adaptive_noise_reducer_) {
            adaptive_noise_reducer_->configure(
                static_cast<float>(sample_rate_),
                adaptive_noise_reducer_parameters_);
        }
    }

    void configure_plex_verb(float reverb_size, float decay_seconds,
                             float mix_percent, float spillover) noexcept {
        if (!std::isfinite(reverb_size)) {
            reverb_size = plex_verb_parameters_.reverb_size;
        }
        if (!std::isfinite(decay_seconds)) {
            decay_seconds = plex_verb_parameters_.decay_seconds;
        }
        if (!std::isfinite(mix_percent)) {
            mix_percent = plex_verb_parameters_.mix * 100.0F;
        }
        if (!std::isfinite(spillover)) {
            spillover = plex_verb_parameters_.spillover ? 1.0F : 0.0F;
        }
        plex_verb_parameters_.reverb_size =
            std::clamp(reverb_size, 0.0F, 1.0F);
        plex_verb_parameters_.decay_seconds =
            std::clamp(decay_seconds, 0.2F, 12.0F);
        plex_verb_parameters_.mix =
            std::clamp(mix_percent * 0.01F, 0.0F, 1.0F);
        plex_verb_parameters_.spillover = spillover >= 0.5F;
        if (plex_verb_) {
            plex_verb_->configure(plex_verb_parameters_);
            if (!plex_verb_enabled_ && !plex_verb_parameters_.spillover) {
                plex_verb_->reset();
            }
        }
    }

    void configure_project_shimmer_verb(
        float size, float decay_seconds, float intensity, float direction,
        float mix_percent, float pitch_shift, float spillover) noexcept {
        if (!std::isfinite(size)) size = shimmer_verb_parameters_.size;
        if (!std::isfinite(decay_seconds)) {
            decay_seconds = shimmer_verb_parameters_.decay_time_seconds;
        }
        if (!std::isfinite(intensity)) {
            intensity = shimmer_verb_parameters_.shimmer_intensity;
        }
        if (!std::isfinite(direction)) {
            direction = shimmer_verb_parameters_.direction ==
                                tabletfx::ShimmerVerbDirection::Reverse
                            ? 1.0F
                            : 0.0F;
        }
        if (!std::isfinite(mix_percent)) {
            mix_percent = shimmer_verb_parameters_.mix * 100.0F;
        }
        if (!std::isfinite(pitch_shift)) {
            pitch_shift = shimmer_verb_parameters_.pitch_shift ==
                                  tabletfx::ShimmerVerbPitchShift::OctaveDown
                              ? 1.0F
                              : 0.0F;
        }
        if (!std::isfinite(spillover)) {
            spillover = shimmer_verb_parameters_.spillover ? 1.0F : 0.0F;
        }
        shimmer_verb_parameters_.size = std::clamp(size, 0.5F, 2.0F);
        shimmer_verb_parameters_.decay_time_seconds =
            std::clamp(decay_seconds, 0.2F, 12.0F);
        shimmer_verb_parameters_.shimmer_intensity =
            std::clamp(intensity, 0.0F, 10.0F);
        shimmer_verb_parameters_.direction = direction >= 0.5F
            ? tabletfx::ShimmerVerbDirection::Reverse
            : tabletfx::ShimmerVerbDirection::Forward;
        shimmer_verb_parameters_.mix =
            std::clamp(mix_percent * 0.01F, 0.0F, 1.0F);
        shimmer_verb_parameters_.pitch_shift = pitch_shift >= 0.5F
            ? tabletfx::ShimmerVerbPitchShift::OctaveDown
            : tabletfx::ShimmerVerbPitchShift::OctaveUp;
        shimmer_verb_parameters_.spillover = spillover >= 0.5F;
        if (shimmer_verb_) {
            shimmer_verb_->configure(shimmer_verb_parameters_);
            if (!shimmer_verb_enabled_ &&
                !shimmer_verb_parameters_.spillover) {
                shimmer_verb_->reset();
            }
        }
    }

    void configure_project_xr1_wow_flutter(
        float wow_rate_hz, float wow_depth_ms, float flutter_rate_hz,
        float flutter_depth_ms, float mix_percent) noexcept {
        if (!std::isfinite(wow_rate_hz)) {
            wow_rate_hz = xr1_wow_flutter_parameters_.wow_rate_hz;
        }
        if (!std::isfinite(wow_depth_ms)) {
            wow_depth_ms = xr1_wow_flutter_parameters_.wow_depth_ms;
        }
        if (!std::isfinite(flutter_rate_hz)) {
            flutter_rate_hz = xr1_wow_flutter_parameters_.flutter_rate_hz;
        }
        if (!std::isfinite(flutter_depth_ms)) {
            flutter_depth_ms = xr1_wow_flutter_parameters_.flutter_depth_ms;
        }
        if (!std::isfinite(mix_percent)) {
            mix_percent = xr1_wow_flutter_parameters_.mix * 100.0F;
        }
        xr1_wow_flutter_parameters_.wow_rate_hz =
            std::clamp(wow_rate_hz, 0.1F, 2.0F);
        xr1_wow_flutter_parameters_.wow_depth_ms =
            std::clamp(wow_depth_ms, 0.0F, 1.0F);
        xr1_wow_flutter_parameters_.flutter_rate_hz =
            std::clamp(flutter_rate_hz, 2.0F, 12.0F);
        xr1_wow_flutter_parameters_.flutter_depth_ms =
            std::clamp(flutter_depth_ms, 0.0F, 0.5F);
        xr1_wow_flutter_parameters_.mix =
            std::clamp(mix_percent * 0.01F, 0.0F, 1.0F);
        if (xr1_wow_flutter_) {
            xr1_wow_flutter_->set_parameters(xr1_wow_flutter_parameters_);
        }
    }

    void configure_muff_fuzz(float sustain, float level_db, float tone,
                             float clean_blend, float mids) noexcept {
        muff_fuzz_parameters_.sustain = sustain;
        muff_fuzz_parameters_.level_db = level_db;
        muff_fuzz_parameters_.tone = tone;
        muff_fuzz_parameters_.clean_blend = clean_blend;
        muff_fuzz_parameters_.mids = mids;
        if (muff_fuzz_) muff_fuzz_->configure(muff_fuzz_parameters_);
    }

    void configure_volume_pedal(float position, float minimum_db,
                                float maximum_db, std::uint32_t taper) noexcept {
        auto* pedal = static_cast<tabletfx::VolumePedal*>(effects_[1].effect.get());
        pedal->set_endpoints_db(minimum_db, maximum_db);
        pedal->set_taper(taper == 0 ? tabletfx::VolumePedalTaper::LinearAmplitude
                                    : tabletfx::VolumePedalTaper::AudioTaperDb);
        pedal->set_position(position);
    }

    void configure_wah(float position, float minimum_hz, float maximum_hz,
                       float resonance_q, float level_db) noexcept {
        auto* wah = static_cast<tabletfx::Wah*>(effects_[7].effect.get());
        wah->set_sweep_range_hz(minimum_hz, maximum_hz);
        wah->set_resonance_q(resonance_q);
        wah->set_level_db(level_db);
        wah->set_position(position);
    }

    void configure_envelope_wah(float sensitivity, float minimum_hz,
                                float maximum_hz, float resonance_q,
                                float level_db, float attack_ms, float release_ms,
                                float smoothing_ms, std::uint32_t direction,
                                std::uint32_t filter_mode,
                                std::uint32_t voicing) noexcept {
        tabletfx::EnvelopeWahParameters parameters;
        parameters.sensitivity = sensitivity;
        parameters.minimum_hz = minimum_hz;
        parameters.maximum_hz = maximum_hz;
        parameters.resonance_q = resonance_q;
        parameters.level_db = level_db;
        parameters.attack_ms = attack_ms;
        parameters.release_ms = release_ms;
        parameters.smoothing_ms = smoothing_ms;
        parameters.direction = direction == 1 ? tabletfx::EnvelopeWahDirection::Down
                                              : tabletfx::EnvelopeWahDirection::Up;
        parameters.filter_mode = filter_mode == 0
            ? tabletfx::EnvelopeWahFilterMode::Lowpass
            : filter_mode == 2
                ? tabletfx::EnvelopeWahFilterMode::Highpass
                : tabletfx::EnvelopeWahFilterMode::Bandpass;
        parameters.voicing = static_cast<tabletfx::EnvelopeWahVoicing>(voicing);
        static_cast<tabletfx::EnvelopeWah*>(effects_[8].effect.get())
            ->set_parameters(parameters);
    }

    void configure_tremolo(float rate_hz, float depth, std::uint32_t waveform,
                           std::uint32_t tempo_sync, float tempo_bpm,
                           float beats_per_cycle,
                           float lfo_clip_percent,
                           float duty_cycle_percent,
                           float ducking_amount,
                           float start_phase_degrees,
                            std::uint32_t start_phase_on_engage,
                            float shape_percent) noexcept {
        auto* tremolo = static_cast<tabletfx::Tremolo*>(effects_[15].effect.get());
        tremolo->set_rate_hz(rate_hz);
        tremolo->set_lfo_clip_percent(lfo_clip_percent);
        tremolo->set_shape_percent(shape_percent);
        tremolo->set_duty_cycle_percent(duty_cycle_percent);
        tremolo->set_ducking_amount(ducking_amount);
        tremolo->set_start_phase_degrees(start_phase_degrees);
        tremolo->set_start_phase_on_engage(start_phase_on_engage != 0U);
        switch (waveform) {
        case 1:
            tremolo->set_waveform(tabletfx::TremoloWaveform::Triangle);
            break;
        case 2:
            tremolo->set_waveform(tabletfx::TremoloWaveform::Square);
            break;
        default:
            tremolo->set_waveform(tabletfx::TremoloWaveform::Sine);
            break;
        }
        tremolo->set_tempo_sync(tempo_sync != 0, tempo_bpm, beats_per_cycle);
        tremolo->set_depth(depth);
    }

    void configure_harmonic_tremolo(float rate_hz, float depth,
                                    float crossover_hz,
                                    std::uint32_t waveform,
                                    std::uint32_t tempo_sync,
                                    float tempo_bpm, float beats_per_cycle,
                                    std::uint32_t stereo_alternation,
                                    float smoothing_ms,
                                    std::uint32_t mode) noexcept {
        auto* tremolo = static_cast<tabletfx::HarmonicTremolo*>(
            effects_[63].effect.get());
        tremolo->set_smoothing_ms(smoothing_ms);
        tremolo->set_mode(mode == 1U
                              ? tabletfx::HarmonicTremoloMode::SixG4A
                              : tabletfx::HarmonicTremoloMode::SixG4);
        tremolo->set_rate_hz(rate_hz);
        tremolo->set_depth(depth);
        tremolo->set_crossover_hz(crossover_hz);
        switch (waveform) {
        case 1:
            tremolo->set_waveform(tabletfx::HarmonicTremoloWaveform::Triangle);
            break;
        case 2:
            tremolo->set_waveform(tabletfx::HarmonicTremoloWaveform::Square);
            break;
        default:
            tremolo->set_waveform(tabletfx::HarmonicTremoloWaveform::Sine);
            break;
        }
        tremolo->set_tempo_sync(tempo_sync != 0, tempo_bpm, beats_per_cycle);
        tremolo->set_stereo_alternation(stereo_alternation != 0);
    }

    void configure_auto_swell_delay(
        float time_ms, float feedback, float mix, std::uint32_t time_mode,
        std::uint32_t tap_division, float tempo_bpm, float swell_ms, float mod,
        float tone, float sense_db, std::uint32_t taper,
        std::uint32_t dry, std::uint32_t spillover) noexcept {
        tabletfx::AutoSwellDelayParameters parameters;
        parameters.time_ms = time_ms;
        parameters.feedback = feedback;
        parameters.mix = mix;
        parameters.time_mode = time_mode == 1U
            ? tabletfx::DelayTimeMode::tempo_sync
            : tabletfx::DelayTimeMode::milliseconds;
        parameters.tap_division = static_cast<tabletfx::DelayDivision>(
            std::min(tap_division, 11U));
        parameters.tempo_bpm = tempo_bpm;
        parameters.swell_ms = swell_ms;
        parameters.mod = mod;
        parameters.tone = tone;
        parameters.sense_db = sense_db;
        parameters.taper = static_cast<tabletfx::AutoSwellDelayTaper>(
            std::min(taper, 2U));
        parameters.dry = dry != 0U;
        parameters.spillover = spillover != 0U;
        static_cast<tabletfx::AutoSwellDelay*>(effects_[64].effect.get())
            ->configure(parameters);
    }

    void configure_chorus(float rate_hz, float base_delay_ms, float depth_ms,
                          float mix, std::uint32_t tempo_sync,
                          float tempo_bpm,
                          std::uint32_t number_of_voices, float low_cut_hz,
                          float high_cut_hz, float stereo_width,
                          std::uint32_t phase_reverse,
                          std::uint32_t global_mix_enabled,
                          float global_mix_offset) noexcept {
        tabletfx::ChorusParameters parameters;
        parameters.rate_hz = rate_hz;
        parameters.tempo_sync = tempo_sync != 0U;
        parameters.tempo_bpm = tempo_bpm;
        parameters.base_delay_ms = base_delay_ms;
        parameters.depth_ms = depth_ms;
        parameters.mix = mix;
        parameters.number_of_voices = static_cast<std::uint8_t>(
            std::clamp(number_of_voices, 1U, 8U));
        parameters.low_cut_hz = low_cut_hz;
        parameters.high_cut_hz = high_cut_hz;
        parameters.stereo_width = stereo_width;
        parameters.phase_reverse = static_cast<tabletfx::ChorusPhaseReverse>(
            std::min(phase_reverse, 3U));
        parameters.global_mix_enabled = global_mix_enabled != 0U;
        parameters.global_mix_offset = global_mix_offset;
        static_cast<tabletfx::Chorus*>(effects_[16].effect.get())
            ->set_parameters(parameters);
    }

    void configure_chorus_min_range(
        float rate_hz, float minimum_delay_ms, float delay_range_ms,
        float mix, std::uint32_t tempo_sync, float tempo_bpm,
        std::uint32_t number_of_voices, float low_cut_hz,
        float high_cut_hz, float stereo_width,
        std::uint32_t phase_reverse,
        std::uint32_t global_mix_enabled,
        float global_mix_offset) noexcept {
        tabletfx::ChorusParameters parameters;
        parameters.rate_hz = rate_hz;
        parameters.tempo_sync = tempo_sync != 0U;
        parameters.tempo_bpm = tempo_bpm;
        parameters.minimum_delay_ms = minimum_delay_ms;
        parameters.delay_range_ms = delay_range_ms;
        parameters.mix = mix;
        parameters.number_of_voices = static_cast<std::uint8_t>(
            std::clamp(number_of_voices, 1U, 8U));
        parameters.low_cut_hz = low_cut_hz;
        parameters.high_cut_hz = high_cut_hz;
        parameters.stereo_width = stereo_width;
        parameters.phase_reverse = static_cast<tabletfx::ChorusPhaseReverse>(
            std::min(phase_reverse, 3U));
        parameters.global_mix_enabled = global_mix_enabled != 0U;
        parameters.global_mix_offset = global_mix_offset;
        static_cast<tabletfx::Chorus*>(effects_[16].effect.get())
            ->set_parameters(parameters);
    }

    void configure_chorus_lfo1_sync(std::uint32_t enabled) noexcept {
        auto* chorus = static_cast<tabletfx::Chorus*>(effects_[16].effect.get());
        tabletfx::ChorusParameters parameters = chorus->parameters();
        parameters.lfo1_sync = enabled != 0U;
        chorus->set_parameters(parameters);
    }

    void configure_chorus_lfo_phase(float phase_degrees) noexcept {
        auto* chorus = static_cast<tabletfx::Chorus*>(effects_[16].effect.get());
        tabletfx::ChorusParameters parameters = chorus->parameters();
        parameters.lfo_phase_degrees = phase_degrees;
        chorus->set_parameters(parameters);
    }

    void configure_chorus_right_delay_width(float width_percent) noexcept {
        auto* chorus = static_cast<tabletfx::Chorus*>(effects_[16].effect.get());
        tabletfx::ChorusParameters parameters = chorus->parameters();
        parameters.right_delay_width_percent = width_percent;
        chorus->set_parameters(parameters);
    }

    void configure_dimension_chorus(std::uint32_t version, std::uint32_t mode,
                                    float mix, float level_db) noexcept {
        tabletfx::DimensionChorusParameters parameters;
        parameters.version = static_cast<tabletfx::DimensionChorusVersion>(version);
        parameters.mode = static_cast<tabletfx::DimensionChorusMode>(mode);
        parameters.mix = mix;
        parameters.level_db = level_db;
        static_cast<tabletfx::DimensionChorus*>(effects_[47].effect.get())
            ->set_parameters(parameters);
    }

    void configure_tone_master_pro_3d_chorus(std::uint32_t mode) noexcept {
        tone_master_pro_3d_chorus_.set_mode(static_cast<
            tabletfx::ToneMasterPro3DChorusMode>(std::min(mode, 3U)));
    }

    void configure_fractal_surround_delay(
        float time_ms, float master_time_percent,
        float right_time_ratio_percent, float feedback_left_percent,
        float feedback_right_percent, float master_feedback_percent,
        float rotation_percent, float width_percent, float mix_percent,
        float level_db, std::uint32_t global_mix_enabled,
        float global_mix_offset) noexcept {
        tabletfx::FractalSurroundDelayParameters parameters;
        parameters.time_ms = time_ms;
        parameters.master_time_percent = master_time_percent;
        parameters.right_time_ratio_percent = right_time_ratio_percent;
        parameters.feedback_left_percent = feedback_left_percent;
        parameters.feedback_right_percent = feedback_right_percent;
        parameters.master_feedback_percent = master_feedback_percent;
        parameters.rotation_percent = rotation_percent;
        parameters.width_percent = width_percent;
        parameters.mix_percent = mix_percent;
        parameters.level_db = level_db;
        parameters.global_mix_enabled = global_mix_enabled != 0U;
        parameters.global_mix_offset = global_mix_offset;
        fractal_surround_delay_.set_parameters(parameters);
    }

    void configure_triple_double_chorus(
        std::uint32_t preset_switch, std::uint32_t manual_switch,
        float rate_hz, float left_depth_ms, float center_depth_ms,
        float right_depth_ms, float feedback, float sparkle,
        std::uint32_t stereo_switch) noexcept {
        tabletfx::effects::TripleDoubleChorusConfig config;
        config.preset_switch = preset_switch != 0;
        config.manual_switch = manual_switch != 0;
        config.rate_hz = rate_hz;
        config.left_depth_ms = left_depth_ms;
        config.center_depth_ms = center_depth_ms;
        config.right_depth_ms = right_depth_ms;
        config.feedback = feedback;
        config.sparkle = sparkle;
        config.stereo_switch = stereo_switch != 0;
        static_cast<tabletfx::effects::TripleDoubleChorus*>(
            effects_[48].effect.get())->configure(config);
    }

    void configure_four_band_resonator(const float* values,
                                       std::uint32_t value_count) noexcept {
        constexpr std::uint32_t kLegacyParameterCount = 35U;
        constexpr std::uint32_t kBypassParameterCount = 36U;
        constexpr std::uint32_t kParameterCount = 40U;
        if (values == nullptr ||
            (value_count != kLegacyParameterCount &&
             value_count != kBypassParameterCount &&
             value_count != kParameterCount)) {
            return;
        }
        const auto selector = [](float value, std::uint32_t maximum) noexcept {
            if (!std::isfinite(value)) {
                return 0U;
            }
            return static_cast<std::uint32_t>(
                std::clamp(value, 0.0F, static_cast<float>(maximum)) + 0.5F);
        };
        tabletfx::FourBandResonatorParameters parameters;
        parameters.mode = static_cast<tabletfx::FourBandResonatorMode>(
            selector(values[0], 1U));
        parameters.chord = static_cast<tabletfx::FourBandResonatorChord>(
            selector(values[1], 8U));
        parameters.master_frequency = values[2];
        for (std::size_t band = 0; band < 4U; ++band) {
            parameters.manual_frequency_hz[band] = values[3U + band];
        }
        parameters.chord_root_frequency_hz = values[7];
        for (std::size_t band = 0; band < 4U; ++band) {
            parameters.feedback[band] = values[8U + band];
            parameters.q[band] = values[12U + band];
            parameters.level[band] = values[16U + band];
            parameters.pan[band] = values[20U + band];
            parameters.filter_location[band] =
                static_cast<tabletfx::FourBandResonatorFilterLocation>(
                    selector(values[24U + band], 1U));
        }
        parameters.input_mode = static_cast<tabletfx::FourBandResonatorInputMode>(
            selector(values[28], 1U));
        parameters.master_level = values[29];
        parameters.master_pan = values[30];
        parameters.master_feedback = values[31];
        parameters.master_q = values[32];
        parameters.mix = values[33];
        parameters.input_gain_db = values[34];
        if (value_count >= kBypassParameterCount) {
            parameters.bypass_mode =
                static_cast<tabletfx::FourBandResonatorBypassMode>(
                    selector(values[35], 1U));
        }
        if (value_count == kParameterCount) {
            parameters.output_level_db = values[36];
            parameters.balance_percent = values[37];
            parameters.global_mix_enabled = selector(values[38], 1U) != 0U;
            parameters.global_mix_offset_percentage_points = values[39];
        }
        static_cast<tabletfx::FourBandResonator*>(effects_[49].effect.get())
            ->set_parameters(parameters);
    }

    void configure_diatonic_harmonizer(float mix, float pitch_interval,
                                        std::uint32_t key, std::uint32_t scale,
                                        float tone_hz, float delay_ms,
                                        float feedback, std::uint32_t tap_division,
                                        float tempo_bpm) noexcept {
        auto* harmonizer = static_cast<tabletfx::effects::DiatonicHarmonizer*>(
            effects_[50].effect.get());
        auto config = harmonizer->config();
        config.mix = mix;
        config.pitch_interval = static_cast<int>(std::lround(pitch_interval));
        config.key = static_cast<int>(key);
        config.scale = static_cast<tabletfx::effects::DiatonicScale>(scale);
        config.tone_hz = tone_hz;
        config.delay_ms = delay_ms;
        config.feedback = feedback;
        config.tap_division = static_cast<tabletfx::effects::TapDivision>(tap_division);
        config.tempo_bpm = tempo_bpm;
        config.spillover = false;
        harmonizer->configure(config);
    }

    void configure_diatonic_custom_scale(
        std::uint32_t note_count, std::uint32_t note_0, std::uint32_t note_1,
        std::uint32_t note_2, std::uint32_t note_3, std::uint32_t note_4,
        std::uint32_t note_5, std::uint32_t note_6,
        std::uint32_t note_7) noexcept {
        auto* harmonizer = static_cast<tabletfx::effects::DiatonicHarmonizer*>(
            effects_[50].effect.get());
        auto config = harmonizer->config();
        config.custom_scale_note_count = static_cast<std::uint8_t>(
            std::clamp(note_count, 0U, 255U));
        const std::array<std::uint32_t, 8> requested{
            note_0, note_1, note_2, note_3, note_4, note_5, note_6, note_7};
        for (std::size_t index = 0; index < requested.size(); ++index) {
            config.custom_scale_notes[index] = static_cast<std::uint8_t>(
                std::min(requested[index], 11U));
        }
        harmonizer->configure(config);
    }

    void configure_pitch_arpeggiator(const float* values,
                                      std::uint32_t value_count) noexcept {
        constexpr std::uint32_t kParameterCount = 31U;
        if (values == nullptr || value_count != kParameterCount) {
            return;
        }
        const auto selector = [](float value, std::uint32_t maximum) noexcept {
            if (!std::isfinite(value)) {
                return 0U;
            }
            return static_cast<std::uint32_t>(
                std::clamp(value, 0.0F, static_cast<float>(maximum)) + 0.5F);
        };
        tabletfx::effects::PitchArpeggiatorParameters parameters;
        parameters.run = std::isfinite(values[0]) && values[0] >= 0.5F;
        parameters.mix = values[1];
        parameters.output_level = values[2];
        parameters.key = static_cast<int>(selector(values[3], 11U));
        parameters.scale = static_cast<tabletfx::effects::DiatonicScale>(
            selector(values[4], static_cast<std::uint32_t>(
                                    tabletfx::effects::DiatonicScale::Chromatic)));
        parameters.steps = static_cast<std::uint8_t>(selector(values[5], 16U));
        parameters.repeats = static_cast<std::uint8_t>(selector(values[6], 64U));
        parameters.step_division =
            static_cast<tabletfx::effects::PitchArpeggiatorDivision>(
                selector(values[7], static_cast<std::uint32_t>(
                                        tabletfx::effects::PitchArpeggiatorDivision::ThirtySecond)));
        parameters.tempo_bpm = values[8];
        parameters.free_step_ms = values[9];
        parameters.amplitude_shape =
            static_cast<tabletfx::effects::PitchArpeggiatorAmplitudeShape>(
                selector(values[10], static_cast<std::uint32_t>(
                                         tabletfx::effects::PitchArpeggiatorAmplitudeShape::Triangle)));
        parameters.amplitude_alpha = values[11];
        parameters.pan_shape =
            static_cast<tabletfx::effects::PitchArpeggiatorPanShape>(
                selector(values[12], static_cast<std::uint32_t>(
                                         tabletfx::effects::PitchArpeggiatorPanShape::PingPong)));
        parameters.pan_alpha = values[13];
        parameters.trigger_threshold_dbfs = values[30];
        for (std::size_t step = 0; step < parameters.stage_shift_scale_degrees.size(); ++step) {
            const float requested = values[14U + step];
            parameters.stage_shift_scale_degrees[step] = std::isfinite(requested)
                ? static_cast<int>(std::lround(std::clamp(requested, -24.0F, 24.0F)))
                : 0;
        }
        static_cast<tabletfx::effects::PitchArpeggiator*>(effects_[51].effect.get())
            ->configure(parameters);
    }

    void configure_mono_guitar_synth(const float* values,
                                     std::uint32_t value_count) noexcept {
        constexpr std::uint32_t kParameterCount = 44U;
        if (values == nullptr || value_count != kParameterCount) {
            return;
        }
        const auto selector = [](float value, std::uint32_t maximum) noexcept {
            if (!std::isfinite(value)) {
                return 2U;
            }
            return static_cast<std::uint32_t>(
                std::clamp(value, 0.0F, static_cast<float>(maximum)) + 0.5F);
        };
        tabletfx::effects::MonoGuitarSynthConfig config;
        using Waveform = tabletfx::effects::MonoGuitarSynthWaveform;
        config.waveform = static_cast<Waveform>(
            selector(values[0], static_cast<std::uint32_t>(
                Waveform::FmFourOperator)));
        config.mix = values[1];
        config.level = values[2];
        config.gate_threshold_db = values[3];
        config.attack_ms = values[4];
        config.release_ms = values[5];
        config.portamento_ms = values[6];
        config.arpeggiator_enabled = std::isfinite(values[7]) &&
                                     values[7] >= 0.5F;
        config.arpeggiator_steps = static_cast<std::uint8_t>(
            selector(values[8], 16U));
        config.arpeggiator_division =
            static_cast<tabletfx::effects::MonoGuitarSynthDivision>(
                selector(values[9], static_cast<std::uint32_t>(
                    tabletfx::effects::MonoGuitarSynthDivision::ThirtySecond)));
        config.arpeggiator_tempo_bpm = values[10];
        config.arpeggiator_gate_percent = values[11];
        config.arpeggiator_release_ms = values[12];
        config.arpeggiator_free_step_ms = values[13];
        for (std::size_t step = 0U;
             step < config.arpeggiator_semitone_steps.size(); ++step) {
            const float requested = values[14U + step];
            config.arpeggiator_semitone_steps[step] = std::isfinite(requested)
                ? static_cast<int>(std::lround(
                      std::clamp(requested, -24.0F, 24.0F)))
                : 0;
        }
        config.fm_algorithm = static_cast<std::uint8_t>(
            selector(values[30U], 11U));
        config.fm_index = values[31U];
        for (std::size_t op = 0U; op < 4U; ++op) {
            config.fm_operator_ratios[op] = values[32U + op];
            config.fm_operator_levels[op] = values[36U + op];
            config.fm_operator_feedback[op] = values[40U + op];
        }
        static_cast<tabletfx::effects::MonoGuitarSynth*>(effects_[52].effect.get())
            ->configure(config);
    }

    void configure_note_generator(const float* values,
                                  std::uint32_t value_count) noexcept {
        constexpr std::uint32_t kParameterCount = 14U;
        if (values == nullptr || value_count != kParameterCount) return;
        const auto selector = [](float value, std::uint32_t maximum) noexcept {
            if (!std::isfinite(value)) return 0U;
            return static_cast<std::uint32_t>(
                std::clamp(value, 0.0F, static_cast<float>(maximum)) + 0.5F);
        };
        const auto integer = [](float value, int minimum, int maximum,
                                int fallback) noexcept {
            if (!std::isfinite(value)) return fallback;
            return static_cast<int>(std::lround(std::clamp(
                value, static_cast<float>(minimum), static_cast<float>(maximum))));
        };
        tabletfx::effects::NoteGeneratorParameters parameters;
        parameters.voice_count = static_cast<std::uint8_t>(selector(values[0], 3U));
        for (std::size_t voice = 0; voice < 3U; ++voice) {
            const std::size_t offset = 1U + voice * 4U;
            parameters.voices[voice].waveform =
                static_cast<tabletfx::effects::NoteGeneratorWaveform>(
                    selector(values[offset], 3U));
            parameters.voices[voice].note_number =
                integer(values[offset + 1U], 0, 127, 60);
            parameters.voices[voice].octave =
                integer(values[offset + 2U], -2, 2, 0);
            parameters.voices[voice].level = values[offset + 3U];
        }
        parameters.output_level = values[13U];
        static_cast<tabletfx::effects::NoteGenerator*>(effects_[53].effect.get())
            ->configure(parameters);
    }

    void configure_four_osc_generator(const float* values,
                                     std::uint32_t value_count) noexcept {
        constexpr std::uint32_t kParameterCount = 17U;
        if (values == nullptr || value_count != kParameterCount) return;
        const auto selector = [](float value, std::uint32_t maximum) noexcept {
            if (!std::isfinite(value)) return 0U;
            return static_cast<std::uint32_t>(
                std::clamp(value, 0.0F, static_cast<float>(maximum)) + 0.5F);
        };
        const auto integer = [](float value, int minimum, int maximum,
                                int fallback) noexcept {
            if (!std::isfinite(value)) return fallback;
            return static_cast<int>(std::lround(std::clamp(
                value, static_cast<float>(minimum), static_cast<float>(maximum))));
        };
        tabletfx::effects::NoteGeneratorParameters parameters;
        parameters.voice_count = 4U;
        for (std::size_t voice = 0; voice < parameters.voices.size(); ++voice) {
            const std::size_t offset = voice * 4U;
            parameters.voices[voice].waveform =
                static_cast<tabletfx::effects::NoteGeneratorWaveform>(
                    selector(values[offset], 3U));
            parameters.voices[voice].note_number =
                integer(values[offset + 1U], 0, 127, 60);
            parameters.voices[voice].octave =
                integer(values[offset + 2U], -2, 2, 0);
            parameters.voices[voice].level = values[offset + 3U];
        }
        parameters.output_level = values[16U];
        four_osc_generator_.configure(parameters);
    }

    void configure_poly_detune(std::uint32_t voice_count, float rate_hz,
                               float depth_ms, float width, float mix,
                               float level_db) noexcept {
        tabletfx::PolyDetuneParameters parameters;
        parameters.voice_count = static_cast<std::uint8_t>(
            std::clamp(voice_count, 1U, 2U));
        parameters.rate_hz = rate_hz;
        parameters.depth_ms = depth_ms;
        parameters.width = width;
        parameters.mix = mix;
        parameters.level_db = level_db;
        poly_detune_.set_parameters(parameters);
    }

    void configure_pedal_detune(std::uint32_t mode, float position) noexcept {
        tabletfx::PedalDetuneParameters parameters;
        parameters.mode = mode == 1U ? tabletfx::PedalDetuneMode::Deep
                                     : tabletfx::PedalDetuneMode::Shallow;
        parameters.position = position;
        pedal_detune_.set_parameters(parameters);
    }

    void configure_mutant_filter(std::uint32_t mode, float sensitivity,
                                 float minimum_hz, float maximum_hz,
                                 float resonance_q, float level_db,
                                 float attack_ms, float release_ms,
                                 float smoothing_ms,
                                 std::uint32_t direction) noexcept {
        tabletfx::EnvelopeWahParameters parameters;
        switch (mode) {
        case 0U:
            parameters.filter_mode = tabletfx::EnvelopeWahFilterMode::Lowpass;
            break;
        case 2U:
            parameters.filter_mode = tabletfx::EnvelopeWahFilterMode::Highpass;
            break;
        default:
            parameters.filter_mode = tabletfx::EnvelopeWahFilterMode::Bandpass;
            break;
        }
        parameters.sensitivity = sensitivity;
        parameters.minimum_hz = minimum_hz;
        parameters.maximum_hz = maximum_hz;
        parameters.resonance_q = resonance_q;
        parameters.level_db = level_db;
        parameters.attack_ms = attack_ms;
        parameters.release_ms = release_ms;
        parameters.smoothing_ms = smoothing_ms;
        parameters.direction = direction == 1U
                                   ? tabletfx::EnvelopeWahDirection::Down
                                   : tabletfx::EnvelopeWahDirection::Up;
        mutant_filter_.configure(static_cast<float>(sample_rate_), channels_,
                                 parameters);
    }

    void configure_fractal_chromatic_pitch(
        const float* values, std::uint32_t value_count) noexcept {
        constexpr std::uint32_t kLegacyParameterCount = 44U;
        constexpr std::uint32_t kKillDryParameterCount = 45U;
        constexpr std::uint32_t kInputGainParameterCount = 46U;
        constexpr std::uint32_t kVoiceMixParameterCount = 50U;
        constexpr std::uint32_t kProfileParameterCount = 51U;
        constexpr std::uint32_t kBalanceParameterCount = 52U;
        constexpr std::uint32_t kBlockLevelParameterCount = 53U;
        constexpr std::uint32_t kGlobalMixParameterCount = 55U;
        constexpr std::uint32_t kPitchBypassModeParameterCount = 56U;
        if (values == nullptr ||
            (value_count != kLegacyParameterCount &&
             value_count != kKillDryParameterCount &&
             value_count != kInputGainParameterCount &&
             value_count != kVoiceMixParameterCount &&
             value_count != kProfileParameterCount &&
             value_count != kBalanceParameterCount &&
             value_count != kBlockLevelParameterCount &&
             value_count != kGlobalMixParameterCount &&
             value_count != kPitchBypassModeParameterCount)) return;
        std::copy_n(values, value_count,
                    fractal_chromatic_pitch_parameters_.begin());
        if (value_count == kLegacyParameterCount) {
            fractal_chromatic_pitch_parameters_[44] = 0.0F;
        }
        if (value_count < kInputGainParameterCount) {
            fractal_chromatic_pitch_parameters_[45] = 0.0F;
        }
        if (value_count < kVoiceMixParameterCount) {
            std::fill(fractal_chromatic_pitch_parameters_.begin() + 46,
                      fractal_chromatic_pitch_parameters_.begin() + 50, 1.0F);
        }
        if (value_count < kProfileParameterCount) {
            fractal_chromatic_pitch_parameters_[50] = 1.0F;
        }
        if (value_count < kBalanceParameterCount) {
            fractal_chromatic_pitch_parameters_[51] = 0.0F;
        }
        if (value_count < kBlockLevelParameterCount) {
            fractal_chromatic_pitch_parameters_[52] = 0.0F;
        }
        if (value_count < kGlobalMixParameterCount) {
            fractal_chromatic_pitch_parameters_[53] = 0.0F;
            fractal_chromatic_pitch_parameters_[54] = 0.0F;
        }
        if (value_count < kPitchBypassModeParameterCount) {
            fractal_chromatic_pitch_parameters_[55] = 0.0F;
        }
        fractal_chromatic_pitch_parameters_valid_ = true;
        if (!ensure_fractal_chromatic_pitch()) return;
        apply_fractal_chromatic_pitch_parameters();
    }

    void configure_fractal_diatonic(int voice_count, int key, int scale,
                                    float mix, float glide_ms,
                                    int learn, int pitch_quantize_mode) noexcept {
        auto& config = fractal_diatonic_harmonizer_config_;
        config.voice_count = static_cast<std::uint8_t>(
            std::clamp(voice_count, 1, 4));
        config.key = std::clamp(key, 0, 11);
        config.scale = static_cast<tabletfx::effects::DiatonicScale>(
            std::clamp(scale, 0, 13));
        config.mix = mix;
        config.glide_ms = glide_ms;
        config.learn = learn != 0;
        config.pitch_quantize_mode = pitch_quantize_mode == 1
            ? tabletfx::effects::FractalDiatonicPitchQuantizeMode::Stepped
            : tabletfx::effects::FractalDiatonicPitchQuantizeMode::Smooth;
        if (fractal_diatonic_harmonizer_) {
            fractal_diatonic_harmonizer_->configure(config);
            config = fractal_diatonic_harmonizer_->config();
        }
    }

    void set_fractal_diatonic_external_guide(bool enabled) noexcept {
        fractal_diatonic_external_guide_ = enabled;
    }

    void configure_fractal_diatonic_custom_scale(
        int note_count, int n0, int n1, int n2, int n3, int n4, int n5,
        int n6, int n7) noexcept {
        const std::array<std::uint8_t, 8> notes{
            static_cast<std::uint8_t>(std::clamp(n0, 0, 255)),
            static_cast<std::uint8_t>(std::clamp(n1, 0, 255)),
            static_cast<std::uint8_t>(std::clamp(n2, 0, 255)),
            static_cast<std::uint8_t>(std::clamp(n3, 0, 255)),
            static_cast<std::uint8_t>(std::clamp(n4, 0, 255)),
            static_cast<std::uint8_t>(std::clamp(n5, 0, 255)),
            static_cast<std::uint8_t>(std::clamp(n6, 0, 255)),
            static_cast<std::uint8_t>(std::clamp(n7, 0, 255)),
        };
        auto& config = fractal_diatonic_harmonizer_config_;
        config.custom_scale_note_count = static_cast<std::uint8_t>(
            std::clamp(note_count, 0, 255));
        config.custom_scale_notes = notes;
        if (fractal_diatonic_harmonizer_) {
            fractal_diatonic_harmonizer_->configure(config);
            config = fractal_diatonic_harmonizer_->config();
        }
    }

    void configure_fractal_diatonic_voice(
        int voice, int harmony_steps, float detune_cents, float level,
        float pan, float delay_ms, float feedback) noexcept {
        if (voice < 0 || voice >= 4) return;
        tabletfx::effects::FractalDiatonicVoiceParameters parameters;
        parameters.harmony_steps = harmony_steps;
        parameters.detune_cents = detune_cents;
        parameters.level = level;
        parameters.pan = pan;
        parameters.delay_ms = delay_ms;
        parameters.feedback = feedback;
        fractal_diatonic_harmonizer_config_.voices[
            static_cast<std::size_t>(voice)] = parameters;
        if (fractal_diatonic_harmonizer_ &&
            fractal_diatonic_harmonizer_->set_voice_parameters(
                static_cast<std::uint8_t>(voice), parameters)) {
            fractal_diatonic_harmonizer_config_ =
                fractal_diatonic_harmonizer_->config();
        }
    }

    void configure_fractal_custom_shifter(
        const float* values, std::uint32_t value_count) noexcept {
        constexpr std::uint32_t kParameterCount = 38U;
        if (values == nullptr || value_count != kParameterCount) return;
        const auto bounded = [](float value, float fallback, float minimum,
                                float maximum) noexcept {
            return std::clamp(std::isfinite(value) ? value : fallback,
                              minimum, maximum);
        };
        auto config = fractal_custom_shifter_config_;
        config.key = static_cast<int>(std::lround(
            bounded(values[0], static_cast<float>(config.key), 0.0F, 11.0F)));
        config.glide_ms = values[1];
        config.mix = values[2];
        config.master_level_db = values[3];
        config.formant_correction_enabled = values[36U] >= 0.5F;
        config.formant_shift_semitones = values[37U];
        for (std::size_t voice = 0U; voice < config.voices.size(); ++voice) {
            const std::size_t offset = 4U + voice * 16U;
            for (std::size_t note = 0U; note < 12U; ++note) {
                const float fallback = static_cast<float>(
                    config.voices[voice].note_shift_semitones[note]);
                const float shift = bounded(values[offset + note], fallback,
                                            -24.0F, 24.0F);
                config.voices[voice].note_shift_semitones[note] =
                    static_cast<std::int8_t>(std::lround(shift));
            }
            config.voices[voice].detune_cents = values[offset + 12U];
            config.voices[voice].delay_ms = values[offset + 13U];
            config.voices[voice].level_db = values[offset + 14U];
            config.voices[voice].pan_percent = values[offset + 15U];
        }
        config = tabletfx::effects::FractalCustomShifter::sanitize(config);
        if (fractal_custom_shifter_ &&
            !fractal_custom_shifter_->configure(config)) {
            return;
        }
        fractal_custom_shifter_config_ = config;
    }

    [[nodiscard]] bool ensure_fractal_custom_shifter() noexcept {
        if (fractal_custom_shifter_) return true;
        try {
            fractal_custom_shifter_ =
                std::make_unique<tabletfx::effects::FractalCustomShifter>(
                    static_cast<float>(sample_rate_), channels_);
        } catch (...) {
            return false;
        }
        return fractal_custom_shifter_->configure(
            fractal_custom_shifter_config_);
    }

    [[nodiscard]] bool ensure_fractal_chromatic_pitch() noexcept {
        if (fractal_chromatic_pitch_) return true;
        try {
            fractal_chromatic_pitch_ =
                std::make_unique<tabletfx::FractalChromaticPitch>(
                    static_cast<float>(sample_rate_));
        } catch (...) {
            return false;
        }
        return true;
    }

    [[nodiscard]] bool ensure_fractal_diatonic_harmonizer() noexcept {
        if (fractal_diatonic_harmonizer_) return true;
        try {
            fractal_diatonic_harmonizer_ =
                std::make_unique<tabletfx::effects::FractalDiatonicHarmonizer>(
                    static_cast<float>(sample_rate_), channels_);
        } catch (...) {
            return false;
        }
        fractal_diatonic_harmonizer_->configure(
            fractal_diatonic_harmonizer_config_);
        fractal_diatonic_harmonizer_config_ =
            fractal_diatonic_harmonizer_->config();
        return true;
    }

    void apply_fractal_chromatic_pitch_parameters() noexcept {
        if (!fractal_chromatic_pitch_ ||
            !fractal_chromatic_pitch_parameters_valid_) return;
        const auto previous_bypass_mode =
            fractal_chromatic_pitch_->parameters().bypass_mode;
        tabletfx::FractalChromaticPitchParameters parameters;
        const float mode = fractal_chromatic_pitch_parameters_[28];
        parameters.mode = mode < 0.5F
                              ? tabletfx::FractalChromaticPitchMode::Dual
                          : mode < 1.5F
                              ? tabletfx::FractalChromaticPitchMode::Quad
                              : tabletfx::FractalChromaticPitchMode::QuadDelay;
        parameters.stereo_input = fractal_chromatic_pitch_parameters_[29] >= 0.5F;
        parameters.mix = fractal_chromatic_pitch_parameters_[30];
        parameters.master_level_db = fractal_chromatic_pitch_parameters_[31];
        parameters.lfo_rate_hz = fractal_chromatic_pitch_parameters_[32];
        parameters.lfo_tempo_bpm = fractal_chromatic_pitch_parameters_[33];
        parameters.lfo_tempo_beats = fractal_chromatic_pitch_parameters_[34];
        parameters.lfo_depth_cents = fractal_chromatic_pitch_parameters_[35];
        parameters.master_pan_scale =
            fractal_chromatic_pitch_parameters_[36];
        parameters.master_feedback_scale =
            fractal_chromatic_pitch_parameters_[37];
        parameters.master_pitch_scale =
            fractal_chromatic_pitch_parameters_[38];
        parameters.master_delay_scale =
            fractal_chromatic_pitch_parameters_[39];
        parameters.low_cut_hz = fractal_chromatic_pitch_parameters_[40];
        parameters.high_cut_hz = fractal_chromatic_pitch_parameters_[41];
        parameters.formant_correction_enabled =
            fractal_chromatic_pitch_parameters_[42] >= 0.5F;
        parameters.formant_shift_semitones =
            fractal_chromatic_pitch_parameters_[43];
        parameters.kill_dry =
            fractal_chromatic_pitch_parameters_[44] >= 0.5F;
        parameters.input_gain_db = fractal_chromatic_pitch_parameters_[45];
        parameters.balance_percent = fractal_chromatic_pitch_parameters_[51];
        parameters.block_level_db = fractal_chromatic_pitch_parameters_[52];
        parameters.global_mix_enabled =
            fractal_chromatic_pitch_parameters_[53] >= 0.5F;
        parameters.global_mix_offset_percentage_points =
            fractal_chromatic_pitch_parameters_[54];
        parameters.bypass_mode =
            fractal_chromatic_pitch_parameters_[55] >= 0.5F
                ? tabletfx::FractalChromaticPitchBypassMode::MuteFxIn
                : tabletfx::FractalChromaticPitchBypassMode::Thru;
        const float profile = fractal_chromatic_pitch_parameters_[50];
        parameters.profile = profile < 0.5F
                                 ? tabletfx::PolyPitchShifterProfile::EcoV1
                             : profile < 1.5F
                                 ? tabletfx::PolyPitchShifterProfile::BalancedV1
                                 : tabletfx::PolyPitchShifterProfile::HighQualityV1;
        for (std::uint8_t voice = 0; voice < 4U; ++voice) {
            const std::uint32_t offset = static_cast<std::uint32_t>(voice) * 7U;
            auto& voice_parameters = parameters.voices[voice];
            voice_parameters.enabled =
                parameters.mode != tabletfx::FractalChromaticPitchMode::Dual ||
                voice < 2U;
            voice_parameters.shift_semitones =
                fractal_chromatic_pitch_parameters_[offset];
            voice_parameters.detune_cents =
                fractal_chromatic_pitch_parameters_[offset + 1U];
            const float linear_level = std::max(
                fractal_chromatic_pitch_parameters_[offset + 2U], 0.001F);
            voice_parameters.level_db = 20.0F * std::log10(linear_level);
            voice_parameters.pan_percent =
                100.0F * fractal_chromatic_pitch_parameters_[offset + 3U];
            voice_parameters.delay_ms =
                fractal_chromatic_pitch_parameters_[offset + 4U];
            voice_parameters.feedback =
                fractal_chromatic_pitch_parameters_[offset + 5U];
            voice_parameters.delay_tempo_beats =
                fractal_chromatic_pitch_parameters_[offset + 6U];
            voice_parameters.mix =
                fractal_chromatic_pitch_parameters_[46U + voice];
        }
        // Reuse the four prepared voices during playback. Profile changes
        // require setup and are locked by the browser while playing.
        if (parameters.profile == fractal_chromatic_pitch_->parameters().profile) {
            if (!fractal_chromatic_pitch_->set_parameters_realtime(parameters)) return;
        } else {
            fractal_chromatic_pitch_->set_parameters(parameters);
        }
        if (!fractal_chromatic_pitch_enabled_ &&
            previous_bypass_mode != parameters.bypass_mode &&
            parameters.bypass_mode ==
                tabletfx::FractalChromaticPitchBypassMode::Thru) {
            fractal_chromatic_pitch_->reset();
        }
    }

    void configure_fractal_three_voice_synth(
        const float* values, std::uint32_t value_count) noexcept {
        constexpr std::uint32_t kLegacyParameterCount = 34U;
        constexpr std::uint32_t kParameterCount = 35U;
        constexpr std::uint32_t kMixParameterCount = 38U;
        constexpr std::uint32_t kBalanceParameterCount = 39U;
        constexpr std::uint32_t kBypassModeParameterCount = 40U;
        if (values == nullptr ||
            (value_count != kLegacyParameterCount &&
             value_count != kParameterCount &&
             value_count != kMixParameterCount &&
             value_count != kBalanceParameterCount &&
             value_count != kBypassModeParameterCount)) {
            return;
        }
        const auto selector = [](float value, std::uint32_t maximum) noexcept {
            if (!std::isfinite(value)) return 0U;
            return static_cast<std::uint32_t>(
                std::clamp(value, 0.0F, static_cast<float>(maximum)) + 0.5F);
        };
        const auto integer = [](float value, int minimum, int maximum,
                                int fallback) noexcept {
            if (!std::isfinite(value)) return fallback;
            return static_cast<int>(std::lround(std::clamp(
                value, static_cast<float>(minimum), static_cast<float>(maximum))));
        };
        tabletfx::effects::FractalThreeVoiceSynthConfig config;
        config.output_level_db = value_count == kParameterCount
            || value_count == kMixParameterCount
            || value_count == kBalanceParameterCount
            || value_count == kBypassModeParameterCount
            ? values[34U]
            : 0.0F;
        if (value_count == kMixParameterCount ||
            value_count == kBalanceParameterCount ||
            value_count == kBypassModeParameterCount) {
            config.mix = values[35U];
            config.global_mix_enabled = std::isfinite(values[36U]) && values[36U] >= 0.5F;
            config.global_mix_offset_percentage_points = values[37U];
        }
        if (value_count == kBalanceParameterCount ||
            value_count == kBypassModeParameterCount) {
            config.balance = values[38U];
        }
        if (value_count == kBypassModeParameterCount) {
            config.bypass_mode = static_cast<
                tabletfx::effects::FractalSynthBypassMode>(
                    selector(values[39U], 1U));
        }
        config.tracking_mode =
            static_cast<tabletfx::effects::FractalSynthTrackingMode>(
                selector(values[33U], 1U));
        for (std::size_t voice = 0; voice < config.voices.size(); ++voice) {
            const std::size_t offset = voice * 11U;
            auto& parameters = config.voices[voice];
            parameters.waveform =
                static_cast<tabletfx::effects::FractalSynthWaveform>(
                    selector(values[offset], 7U));
            parameters.tracking =
                static_cast<tabletfx::effects::FractalSynthTracking>(
                    selector(values[offset + 1U], 3U));
            parameters.frequency_hz = values[offset + 2U];
            parameters.shift_semitones = integer(
                values[offset + 3U], -24, 24, 0);
            parameters.tune_cents = values[offset + 4U];
            parameters.duty_cycle = values[offset + 5U];
            parameters.pan = values[offset + 6U];
            parameters.filter_frequency_hz = values[offset + 7U];
            parameters.filter_q = values[offset + 8U];
            parameters.attack_ms = values[offset + 9U];
            parameters.level = values[offset + 10U];
        }
        static_cast<tabletfx::effects::FractalThreeVoiceSynth*>(
            effects_[78].effect.get())->configure(config);
    }

    void configure_enhancer(const float* values,
                            std::uint32_t value_count) noexcept {
        constexpr std::uint32_t kParameterCount = 11U;
        constexpr std::uint32_t kAdtParameterCount = 17U;
        if (values == nullptr ||
            (value_count != kParameterCount &&
             value_count != kAdtParameterCount)) {
            return;
        }
        const auto integer = [](float value, int minimum, int maximum,
                                int fallback) noexcept {
            if (!std::isfinite(value)) return fallback;
            return static_cast<int>(std::lround(std::clamp(
                value, static_cast<float>(minimum), static_cast<float>(maximum))));
        };
        tabletfx::EnhancerParameters parameters;
        parameters.mode = static_cast<tabletfx::EnhancerMode>(
            integer(values[0], 0, 3, 0));
        parameters.width = values[1];
        parameters.depth = values[2];
        parameters.low_cut_hz = values[3];
        parameters.high_cut_hz = values[4];
        parameters.classic_delay_ms = values[5];
        parameters.phase_invert = static_cast<tabletfx::EnhancerPhaseInvert>(
            integer(values[6], 0, 3, 0));
        parameters.pan_left = values[7];
        parameters.pan_right = values[8];
        parameters.balance = values[9];
        parameters.mix = values[10];
        if (value_count == kAdtParameterCount) {
            const auto bounded = [](float value, float minimum, float maximum,
                                    float fallback) noexcept {
                if (!std::isfinite(value)) return fallback;
                return std::clamp(value, minimum, maximum);
            };
            parameters.adt_spread_offset_ms = bounded(
                values[11], -24.0F, 24.0F, 15.0F);
            parameters.adt_spread_wobble_percent = bounded(
                values[12], 0.0F, 100.0F, 25.0F);
            parameters.adt_spread_crossover_hz = bounded(
                values[13], 32.5F, 520.0F, 130.0F);
            parameters.adt_spread_wobble_enabled =
                integer(values[14], 0, 1, 1) != 0;
            parameters.adt_spread_crossover_enabled =
                integer(values[15], 0, 1, 1) != 0;
            parameters.adt_spread_diffuse_enabled =
                integer(values[16], 0, 1, 1) != 0;
        }
        static_cast<tabletfx::Enhancer*>(effects_[61].effect.get())
            ->set_parameters(parameters);
    }

    void configure_resonant_delay(const float* values,
                                  std::uint32_t value_count) noexcept {
        if (values == nullptr || value_count != 5U) return;
        tabletfx::ResonantDelayParameters parameters;
        parameters.time_ms = values[0];
        parameters.feedback = values[1];
        parameters.center_hz = values[2];
        parameters.resonance_q = values[3];
        parameters.mix = values[4];
        static_cast<tabletfx::ResonantDelay*>(effects_[62].effect.get())
            ->configure(parameters);
    }

    void configure_grain_delay(float time_ms, float feedback, float mix,
                               float grain_size_ms, std::uint32_t overlap,
                               float pitch_semitones, float spray_ms) noexcept {
        tabletfx::GrainDelayParameters parameters;
        parameters.time_ms = time_ms;
        parameters.feedback = feedback;
        parameters.mix = mix;
        parameters.grain_size_ms = grain_size_ms;
        parameters.overlap = static_cast<std::uint8_t>(
            std::clamp(overlap, 0U, 255U));
        parameters.pitch_semitones = pitch_semitones;
        parameters.spray_ms = spray_ms;
        static_cast<tabletfx::GrainDelay*>(effects_[54].effect.get())
            ->configure(parameters);
    }

    void configure_pitch_feedback_delay(float time_ms, float feedback,
                                        float mix, float pitch_semitones) noexcept {
        tabletfx::PitchFeedbackDelayParameters parameters;
        parameters.time_ms = time_ms;
        parameters.feedback = feedback;
        parameters.mix = mix;
        parameters.pitch_semitones = pitch_semitones;
        static_cast<tabletfx::PitchFeedbackDelay*>(effects_[55].effect.get())
            ->configure(parameters);
    }

    void configure_feedback_generator(
        std::uint32_t type, float gain, float attack_ms, float release_ms,
        std::uint32_t dry_kill, float dry_level,
        float silence_threshold_db) noexcept {
        tabletfx::effects::FeedbackGeneratorParameters parameters;
        parameters.type = static_cast<tabletfx::effects::FeedbackGeneratorType>(type);
        parameters.feedback_gain = gain;
        parameters.attack_ms = attack_ms;
        parameters.release_ms = release_ms;
        parameters.dry_kill = static_cast<tabletfx::effects::FeedbackGeneratorDryKill>(dry_kill);
        parameters.dry_level = dry_level;
        parameters.silence_threshold_db = silence_threshold_db;
        static_cast<tabletfx::effects::FeedbackGenerator*>(effects_[56].effect.get())
            ->configure(parameters);
    }

    void configure_feedbacker(
        float type, float gain, float attack_ms, float release_ms,
        float dry_kill, float dry_level, float silence_threshold_db,
        float onset_threshold_db, float offset_threshold_db,
        float trails_on_bypass) noexcept {
        if (!feedbacker_) return;
        const auto choice = [](const float value, const int maximum) noexcept {
            if (!std::isfinite(value)) return 0;
            return static_cast<int>(std::lround(std::clamp(
                value, 0.0F, static_cast<float>(maximum))));
        };
        tabletfx::effects::FeedbackerParameters parameters;
        parameters.type = static_cast<tabletfx::effects::FeedbackerType>(
            choice(type, 11));
        parameters.feedback_gain = gain;
        parameters.attack_ms = attack_ms;
        parameters.release_ms = release_ms;
        parameters.dry_kill = static_cast<tabletfx::effects::FeedbackerDryKill>(
            choice(dry_kill, 2));
        parameters.dry_level = dry_level;
        parameters.silence_threshold_db = silence_threshold_db;
        parameters.onset_threshold_db = onset_threshold_db;
        parameters.offset_threshold_db = offset_threshold_db;
        parameters.trails_on_bypass = std::isfinite(trails_on_bypass) &&
                                      trails_on_bypass >= 0.5F;
        feedbacker_->configure(parameters);
    }

    void retrigger_feedbacker() noexcept {
        if (feedbacker_) feedbacker_->retrigger();
    }

    void configure_shimmer_reverb(const float* values) noexcept {
        if (values == nullptr) return;
        tabletfx::ShimmerReverbParameters parameters;
        parameters.decay_seconds = values[0];
        parameters.damping_hz = values[1];
        parameters.diffusion = values[2];
        parameters.feedback = values[3];
        parameters.high_pass_hz = values[4];
        parameters.pitch_semitones = values[5];
        parameters.shimmer_intensity = values[6];
        parameters.mix = values[7];
        parameters.level_db = values[8];
        parameters.spillover = values[9] >= 0.5F;
        auto* shimmer_reverb = static_cast<tabletfx::ShimmerReverb*>(
            effects_[57].effect.get());
        shimmer_reverb->configure(parameters);
        if (!effects_[57].enabled && !parameters.spillover) {
            shimmer_reverb->reset();
        }
    }

    void configure_celestial_reverb(const float* values) noexcept {
        if (values == nullptr) return;
        tabletfx::CelestialReverbParameters parameters;
        parameters.mix = values[0];
        parameters.decay_seconds = values[1];
        parameters.pitch_1_semitones = values[2];
        parameters.pitch_2_semitones = values[3];
        parameters.pitch_decay_seconds = values[4];
        parameters.high_cut_hz = values[5];
        parameters.blend = values[6];
        parameters.spillover = values[7] != 0.0F;
        static_cast<tabletfx::CelestialReverb*>(effects_[77].effect.get())
            ->configure(parameters);
    }

    void configure_cloud_reverb(const float* values) noexcept {
        if (values == nullptr) return;
        tabletfx::CloudReverbParameters parameters;
        parameters.mix = values[0];
        parameters.tone = values[1];
        parameters.decay_seconds = values[2];
        parameters.diffusion = values[3];
        parameters.high_damp_hz = values[4];
        parameters.low_damp_hz = values[5];
        parameters.modulation_rate_hz = values[6];
        parameters.modulation_depth = values[7];
        parameters.spillover = values[8] != 0.0F;
        static_cast<tabletfx::CloudReverb*>(effects_[79].effect.get())
            ->configure(parameters);
    }

    void configure_mercator_distortion(const float* values) noexcept {
        if (values == nullptr) return;
        tabletfx::MercatorDistParameters parameters;
        parameters.drive = values[0];
        parameters.drive_2 = values[1];
        parameters.bass_db = values[2];
        parameters.mid_db = values[3];
        parameters.treble_db = values[4];
        parameters.bright_1 = values[5] != 0.0F;
        parameters.bright_2 = values[6] != 0.0F;
        parameters.level_db = values[7];
        static_cast<tabletfx::MercatorDistortion*>(effects_[80].effect.get())
            ->set_parameters(parameters);
    }

    void configure_manual_thru_zero_flanger(const float* values) noexcept {
        if (values == nullptr) return;
        tabletfx::ManualThruZeroFlangerParameters parameters;
        parameters.minimum_time_ms = values[0];
        parameters.maximum_time_ms = values[1];
        parameters.manual = values[2];
        parameters.dry_delay_position = values[3];
        parameters.feedback_percent = values[4];
        const auto phase = static_cast<int>(values[5]);
        parameters.phase_reverse = phase <= 0
            ? tabletfx::FlangerPhaseReverse::None
            : phase == 1 ? tabletfx::FlangerPhaseReverse::Left
            : phase == 2 ? tabletfx::FlangerPhaseReverse::Right
                         : tabletfx::FlangerPhaseReverse::Both;
        parameters.mix = values[6];
        parameters.smoothing_ms = values[7];
        const auto mode = static_cast<int>(values[8]);
        parameters.mode = mode == 0 ? tabletfx::ThruZeroMode::Off
            : mode == 1 ? tabletfx::ThruZeroMode::Auto
                        : tabletfx::ThruZeroMode::Manual;
        parameters.lfo_rate_hz = values[9];
        parameters.lfo_depth = values[10];
        const int lfo_waveform = std::isfinite(values[11])
            ? static_cast<int>(std::lround(values[11])) : 0;
        parameters.lfo_waveform = lfo_waveform == 1
            ? tabletfx::ThruZeroLfoWaveform::Triangle
            : lfo_waveform == 2 ? tabletfx::ThruZeroLfoWaveform::Square
                                : tabletfx::ThruZeroLfoWaveform::Sine;
        parameters.lfo_phase_degrees = values[12];
        const auto vco_response = static_cast<int>(values[13]);
        parameters.vco_response = vco_response == 1
            ? tabletfx::FlangerVcoResponse::Exponential
            : vco_response == 2 ? tabletfx::FlangerVcoResponse::SquareLaw
                                : tabletfx::FlangerVcoResponse::Linear;
        parameters.vco_exponent = values[14];
        parameters.lfo_high_cut_hz = values[15];
        parameters.lfo_bypass_reset = values[16] >= 0.5F;
        const auto auto_depth = static_cast<int>(values[17]);
        parameters.auto_depth = auto_depth == 1
            ? tabletfx::FlangerAutoDepth::Low
            : auto_depth == 2 ? tabletfx::FlangerAutoDepth::Medium
            : auto_depth == 3 ? tabletfx::FlangerAutoDepth::High
                              : tabletfx::FlangerAutoDepth::Off;
        parameters.bass_focus_amount = values[18];
        const float quantize_steps = std::isfinite(values[19]) ? values[19] : 0.0F;
        parameters.lfo_quantize_steps = static_cast<std::uint8_t>(std::clamp(
            std::round(quantize_steps), 0.0F, 16.0F));
        parameters.tempo_sync = values[20] >= 0.5F;
        parameters.tempo_bpm = values[21];
        const float tap_division = std::isfinite(values[22])
            ? std::round(values[22]) : 4.0F;
        parameters.tap_division = tap_division >= 0.0F && tap_division <= 13.0F
            ? static_cast<tabletfx::DelayDivision>(static_cast<int>(tap_division))
            : tabletfx::DelayDivision::quarter;
        parameters.lfo1_sync = values[23] >= 0.5F;
        static_cast<tabletfx::ManualThruZeroFlanger*>(effects_[81].effect.get())
            ->set_parameters(parameters);
    }

    void configure_octobot(const float* values) noexcept {
        if (values == nullptr) return;
        tabletfx::effects::OctobotParameters parameters;
        parameters.direct = values[0];
        parameters.down = values[1];
        parameters.sizzle = values[2];
        static_cast<tabletfx::effects::Octobot*>(effects_[82].effect.get())
            ->configure(parameters);
    }

    void configure_am_ring_mod(float rate_hz, float depth, float mix,
                               float level_db) noexcept {
        tabletfx::effects::AmRingModParameters parameters;
        parameters.rate_hz = rate_hz;
        parameters.depth = depth;
        parameters.mix = mix;
        parameters.level_db = level_db;
        static_cast<tabletfx::effects::AmRingMod*>(effects_[83].effect.get())
            ->set_parameters(parameters);
    }

    void configure_tape_echo(std::uint32_t time_mode, float time_ms,
                             float tempo_bpm, std::uint32_t tap_division,
                             float feedback, float mix, float record_level,
                             float tape_bias, float tape_noise,
                             float wow_flutter, std::uint32_t spillover,
                             std::uint32_t independent_stereo_times,
                             float left_time_ms, float right_time_ms,
                             std::uint32_t left_tap_division,
                             std::uint32_t right_tap_division) noexcept {
        tabletfx::TapeEchoParameters parameters;
        parameters.time_mode = time_mode == 1U
            ? tabletfx::DelayTimeMode::tempo_sync
            : tabletfx::DelayTimeMode::milliseconds;
        parameters.time_ms = time_ms;
        parameters.tempo_bpm = tempo_bpm;
        parameters.tap_division = static_cast<tabletfx::DelayDivision>(tap_division);
        parameters.independent_stereo_times = independent_stereo_times != 0U;
        parameters.left_time_ms = left_time_ms;
        parameters.right_time_ms = right_time_ms;
        parameters.left_tap_division =
            static_cast<tabletfx::DelayDivision>(left_tap_division);
        parameters.right_tap_division =
            static_cast<tabletfx::DelayDivision>(right_tap_division);
        parameters.feedback = feedback;
        parameters.mix = mix;
        parameters.record_level = record_level;
        parameters.tape_bias = tape_bias;
        parameters.tape_noise = tape_noise;
        parameters.wow_flutter = wow_flutter;
        parameters.spillover = spillover != 0U;
        static_cast<tabletfx::TapeEcho*>(effects_[84].effect.get())
            ->configure(parameters);
    }

    void configure_octave_fuzz(float boost, float volume,
                               std::uint32_t octave_switch) noexcept {
        tabletfx::effects::OctaveFuzzParameters parameters;
        parameters.boost = boost;
        parameters.volume = volume;
        parameters.octave_switch = octave_switch != 0U;
        static_cast<tabletfx::effects::OctaveFuzz*>(effects_[85].effect.get())
            ->configure(parameters);
    }

    void configure_rock_box_dist(float drive, float tone, float level_db,
                                 float smoothing_ms) noexcept {
        tabletfx::RockBoxDistortionParameters parameters;
        parameters.drive = drive;
        parameters.tone = tone;
        parameters.level_db = level_db;
        parameters.smoothing_ms = smoothing_ms;
        static_cast<tabletfx::RockBoxDistortion*>(effects_[88U].effect.get())
            ->set_parameters(parameters);
    }

    void configure_rock_box_boost(float boost_db, float level_db,
                                  float smoothing_ms) noexcept {
        tabletfx::RockBoxBoostParameters parameters;
        parameters.boost_db = boost_db;
        parameters.level_db = level_db;
        parameters.smoothing_ms = smoothing_ms;
        static_cast<tabletfx::RockBoxBoost*>(effects_[89U].effect.get())
            ->set_parameters(parameters);
    }

    void configure_mice_distortion(float distortion, float filter,
                                   float volume_db, float mix,
                                   float smoothing_ms) noexcept {
        mice_distortion_parameters_.distortion = distortion;
        mice_distortion_parameters_.filter = filter;
        mice_distortion_parameters_.volume_db = volume_db;
        mice_distortion_parameters_.mix = mix;
        mice_distortion_parameters_.smoothing_ms = smoothing_ms;
        mice_distortion_parameters_ =
            tabletfx::MiceDistortion::sanitize(mice_distortion_parameters_);
        if (mice_distortion_) {
            mice_distortion_->set_parameters(mice_distortion_parameters_);
        }
    }

    void configure_greer_lightspeed(float drive, float freq,
                                    float loudness_db,
                                    float smoothing_ms) noexcept {
        greer_lightspeed_parameters_.drive = drive;
        greer_lightspeed_parameters_.freq = freq;
        greer_lightspeed_parameters_.loudness_db = loudness_db;
        greer_lightspeed_parameters_.smoothing_ms = smoothing_ms;
        if (greer_lightspeed_) {
            greer_lightspeed_->set_parameters(greer_lightspeed_parameters_);
            greer_lightspeed_parameters_ = greer_lightspeed_->parameters();
        }
    }

    void configure_grunt_boost(float gain_db) noexcept {
        grunt_boost_parameters_.gain_db = gain_db;
        if (grunt_boost_) {
            grunt_boost_->set_parameters(grunt_boost_parameters_);
            grunt_boost_parameters_ = grunt_boost_->parameters();
        }
    }

    void configure_treble_booster(std::uint32_t index, float cutoff_hz,
                                  float boost_db, float level_db, float mix,
                                  float smoothing_ms) noexcept {
        if (index != 161U) return;
        treble_booster_parameters_ = {
            cutoff_hz, boost_db, level_db, mix, smoothing_ms,
        };
        if (treble_booster_) {
            treble_booster_->configure(treble_booster_parameters_);
            treble_booster_parameters_ = treble_booster_->parameters();
        }
    }

    void configure_reel_distorted(float saturation, float tape_speed,
                                  float texture, float low_cut_hz,
                                  float high_cut, float level_db) noexcept {
        reel_distorted_parameters_ = {
            saturation, tape_speed, texture, low_cut_hz, high_cut, level_db,
        };
        if (reel_distorted_) {
            reel_distorted_->configure(reel_distorted_parameters_);
            reel_distorted_parameters_ = reel_distorted_->parameters();
        }
    }

    void configure_brit_viceroy(float gain, std::uint32_t diode_mode,
                                float bass_db, float mid_db,
                                float treble_db, float volume,
                                float level_db) noexcept {
        brit_viceroy_parameters_.gain = gain;
        brit_viceroy_parameters_.diodes = diode_mode == 1U
            ? tabletfx::BritViceroyDiodeMode::asymmetric
            : tabletfx::BritViceroyDiodeMode::symmetric;
        brit_viceroy_parameters_.bass_db = bass_db;
        brit_viceroy_parameters_.mid_db = mid_db;
        brit_viceroy_parameters_.treble_db = treble_db;
        brit_viceroy_parameters_.volume = volume;
        brit_viceroy_parameters_.level_db = level_db;
        if (brit_viceroy_) {
            brit_viceroy_->set_parameters(brit_viceroy_parameters_);
            brit_viceroy_parameters_ = brit_viceroy_->parameters();
        }
    }

    void configure_three_band_drive(
        float low_mid_crossover_hz, float mid_high_crossover_hz,
        float mid_drive, float high_drive, float low_level_db,
        float mid_level_db, float high_level_db, std::uint32_t low_mute,
        std::uint32_t mid_mute, std::uint32_t high_mute,
        std::uint32_t low_solo, std::uint32_t mid_solo,
        std::uint32_t high_solo, std::uint32_t mid_character,
        std::uint32_t high_character,
        std::uint32_t oversampling_4x, float post_eq_80_db,
        float post_eq_180_db, float post_eq_400_db, float post_eq_800_db,
        float post_eq_1600_db, float post_eq_3000_db,
        float post_eq_5000_db) noexcept {
        three_band_drive_parameters_.low_mid_crossover_hz =
            low_mid_crossover_hz;
        three_band_drive_parameters_.mid_high_crossover_hz =
            mid_high_crossover_hz;
        three_band_drive_parameters_.mid_drive = mid_drive;
        three_band_drive_parameters_.high_drive = high_drive;
        three_band_drive_parameters_.low_level_db = low_level_db;
        three_band_drive_parameters_.mid_level_db = mid_level_db;
        three_band_drive_parameters_.high_level_db = high_level_db;
        three_band_drive_parameters_.low_mute = low_mute != 0U;
        three_band_drive_parameters_.mid_mute = mid_mute != 0U;
        three_band_drive_parameters_.high_mute = high_mute != 0U;
        three_band_drive_parameters_.low_solo = low_solo != 0U;
        three_band_drive_parameters_.mid_solo = mid_solo != 0U;
        three_band_drive_parameters_.high_solo = high_solo != 0U;
        three_band_drive_parameters_.mid_character =
            mid_character <= static_cast<std::uint32_t>(
                                 tabletfx::ThreeBandDriveCharacter::Fizz)
                ? static_cast<tabletfx::ThreeBandDriveCharacter>(mid_character)
                : tabletfx::ThreeBandDriveCharacter::Soft;
        three_band_drive_parameters_.high_character =
            high_character <= static_cast<std::uint32_t>(
                                  tabletfx::ThreeBandDriveCharacter::Fizz)
                ? static_cast<tabletfx::ThreeBandDriveCharacter>(high_character)
                : tabletfx::ThreeBandDriveCharacter::Soft;
        three_band_drive_parameters_.oversampling_4x = oversampling_4x != 0U;
        three_band_drive_parameters_.post_eq_gain_db = {{
            post_eq_80_db, post_eq_180_db, post_eq_400_db, post_eq_800_db,
            post_eq_1600_db, post_eq_3000_db, post_eq_5000_db}};
        if (three_band_drive_) {
            three_band_drive_->set_parameters(three_band_drive_parameters_);
        }
    }

    [[nodiscard]] bool set_three_band_drive_custom_cabinet_ir(
        const float* coefficients, const std::uint32_t tap_count) noexcept {
        if (coefficients == nullptr || tap_count == 0U || tap_count > 512U ||
            three_band_drive_enabled_ || three_band_drive_custom_ir_loaded_) {
            return false;
        }
        try {
            if (!three_band_drive_) {
                three_band_drive_ = std::make_unique<
                    tabletfx::ThreeBandDrive>(
                        static_cast<float>(sample_rate_), channels_);
                three_band_drive_->set_parameters(
                    three_band_drive_parameters_);
            }
        } catch (...) {
            return false;
        }
        if (!three_band_drive_->set_custom_cabinet_ir(
                std::span<const float>(coefficients, tap_count))) {
            return false;
        }
        three_band_drive_parameters_.custom_cabinet_ir_enabled = true;
        three_band_drive_->set_parameters(three_band_drive_parameters_);
        three_band_drive_custom_ir_loaded_ = true;
        return true;
    }

    [[nodiscard]] bool set_three_band_drive_custom_cabinet_ir_enabled(
        const bool enabled) noexcept {
        if (enabled && !three_band_drive_custom_ir_loaded_) return false;
        three_band_drive_parameters_.custom_cabinet_ir_enabled = enabled;
        if (three_band_drive_) {
            three_band_drive_->set_parameters(three_band_drive_parameters_);
        }
        return true;
    }

    [[nodiscard]] std::uint32_t three_band_drive_latency_frames()
        const noexcept {
        return three_band_drive_ ? static_cast<std::uint32_t>(
                                       three_band_drive_->fixed_latency_frames())
                                 : 0U;
    }

    [[nodiscard]] std::uint32_t three_band_drive_target_latency_frames()
        const noexcept {
        return three_band_drive_ ? static_cast<std::uint32_t>(
                                       three_band_drive_->target_latency_frames())
                                 : 0U;
    }

    void configure_twelve_string_doubler(float wet_level, float delay_ms,
                                         float detune_depth_ms,
                                         float rate_hz) noexcept {
        const auto bounded = [](float value, float fallback, float minimum,
                                float maximum) noexcept {
            return std::isfinite(value) ? std::clamp(value, minimum, maximum)
                                        : fallback;
        };
        twelve_string_doubler_parameters_.wet_level = bounded(
            wet_level, twelve_string_doubler_parameters_.wet_level, 0.0F, 0.5F);
        twelve_string_doubler_parameters_.delay_ms = bounded(
            delay_ms, twelve_string_doubler_parameters_.delay_ms, 6.0F, 20.0F);
        twelve_string_doubler_parameters_.detune_depth_ms = bounded(
            detune_depth_ms, twelve_string_doubler_parameters_.detune_depth_ms,
            0.0F, 2.0F);
        twelve_string_doubler_parameters_.rate_hz = bounded(
            rate_hz, twelve_string_doubler_parameters_.rate_hz, 0.05F, 2.0F);
        if (twelve_string_doubler_) {
            twelve_string_doubler_->set_parameters(
                twelve_string_doubler_parameters_);
        }
    }

    void configure_audio_driven_synth(
        float sensitivity, float attack_ms, float release_ms,
        float cutoff_min_hz, float cutoff_max_hz, float resonance_q,
        float drive_db, float mix, float smoothing_ms) noexcept {
        audio_driven_synth_parameters_.sensitivity = sensitivity;
        audio_driven_synth_parameters_.attack_ms = attack_ms;
        audio_driven_synth_parameters_.release_ms = release_ms;
        audio_driven_synth_parameters_.cutoff_min_hz = cutoff_min_hz;
        audio_driven_synth_parameters_.cutoff_max_hz = cutoff_max_hz;
        audio_driven_synth_parameters_.resonance_q = resonance_q;
        audio_driven_synth_parameters_.drive_db = drive_db;
        audio_driven_synth_parameters_.mix = mix;
        audio_driven_synth_parameters_.smoothing_ms = smoothing_ms;
        if (audio_driven_synth_) {
            audio_driven_synth_->set_parameters(audio_driven_synth_parameters_);
        }
    }

    void configure_tone_master_tube_bias_tremolo(
        float speed_hz, float intensity, float level_db, float tempo_sync,
        float tempo_bpm, float division) noexcept {
        const auto division_index =
            std::isfinite(division) && division >= 0.0F && division <= 13.0F
                ? static_cast<std::uint8_t>(division)
                : static_cast<std::uint8_t>(tabletfx::DelayDivision::quarter);
        tone_master_tube_bias_tremolo_parameters_.speed_hz = speed_hz;
        tone_master_tube_bias_tremolo_parameters_.intensity = intensity;
        tone_master_tube_bias_tremolo_parameters_.level_db = level_db;
        tone_master_tube_bias_tremolo_parameters_.tempo_sync =
            std::isfinite(tempo_sync) && tempo_sync >= 0.5F;
        tone_master_tube_bias_tremolo_parameters_.tempo_bpm = tempo_bpm;
        tone_master_tube_bias_tremolo_parameters_.tap_division =
            static_cast<tabletfx::DelayDivision>(division_index);
        if (tone_master_tube_bias_tremolo_) {
            tone_master_tube_bias_tremolo_->set_parameters(
                tone_master_tube_bias_tremolo_parameters_);
        }
    }

    void configure_spectral_reverb(float decay_seconds, float tone_hz,
                                   float mix, float spectrum,
                                   float pitch_semitones,
                                   std::uint32_t spillover) noexcept {
        spectral_reverb_parameters_.decay_seconds = decay_seconds;
        spectral_reverb_parameters_.tone_hz = tone_hz;
        spectral_reverb_parameters_.mix = mix;
        spectral_reverb_parameters_.spectrum = spectrum;
        spectral_reverb_parameters_.pitch_semitones = pitch_semitones;
        spectral_reverb_parameters_.spillover = spillover != 0U;
        if (spectral_reverb_) {
            spectral_reverb_->configure(spectral_reverb_parameters_);
            spectral_reverb_parameters_ = spectral_reverb_->parameters();
        }
    }

    void configure_chamber_reverb(float mix, float decay_seconds,
                                  float pre_delay_ms, float size,
                                  float diffusion, float early_level,
                                  float damping_hz, float low_cut_hz,
                                  float level_db,
                                  std::uint32_t spillover, float late_level,
                                  float early_decay, float early_diffusion,
                                  float early_diffusion_time_ms,
                                  float late_input_mix,
                                  float stereo_spacing_ms) noexcept {
        chamber_reverb_parameters_.mix = mix;
        chamber_reverb_parameters_.decay_seconds = decay_seconds;
        chamber_reverb_parameters_.pre_delay_ms = pre_delay_ms;
        chamber_reverb_parameters_.size = size;
        chamber_reverb_parameters_.diffusion = diffusion;
        chamber_reverb_parameters_.early_level = early_level;
        chamber_reverb_parameters_.damping_hz = damping_hz;
        chamber_reverb_parameters_.low_cut_hz = low_cut_hz;
        chamber_reverb_parameters_.level_db = level_db;
        chamber_reverb_parameters_.spillover = spillover != 0U;
        chamber_reverb_parameters_.late_level = late_level;
        chamber_reverb_parameters_.early_decay = early_decay;
        chamber_reverb_parameters_.early_diffusion = early_diffusion;
        chamber_reverb_parameters_.early_diffusion_time_ms =
            early_diffusion_time_ms;
        chamber_reverb_parameters_.late_input_mix = late_input_mix;
        chamber_reverb_parameters_.stereo_spacing_ms = stereo_spacing_ms;
        if (chamber_reverb_) {
            chamber_reverb_->configure(chamber_reverb_parameters_);
            chamber_reverb_parameters_ = chamber_reverb_->parameters();
        }
    }

    void configure_dattorro_reverb(
        std::uint32_t mode, float time_seconds, float predelay_ms,
        float color_percent, float mix_percent) noexcept {
        const auto bounded = [](float value, float fallback, float minimum,
                                float maximum) noexcept {
            return std::isfinite(value) ? std::clamp(value, minimum, maximum)
                                        : fallback;
        };
        dattorro_reverb_parameters_.mode =
            mode <= static_cast<std::uint32_t>(
                        tabletfx::DattorroReverbMode::Large)
                ? static_cast<tabletfx::DattorroReverbMode>(mode)
                : tabletfx::DattorroReverbMode::Room;
        dattorro_reverb_parameters_.time_seconds = bounded(
            time_seconds, dattorro_reverb_parameters_.time_seconds, 0.2F, 10.0F);
        dattorro_reverb_parameters_.predelay_ms = bounded(
            predelay_ms, dattorro_reverb_parameters_.predelay_ms, 0.0F, 100.0F);
        dattorro_reverb_parameters_.color_percent = bounded(
            color_percent, dattorro_reverb_parameters_.color_percent, 0.0F, 100.0F);
        dattorro_reverb_parameters_.mix_percent = bounded(
            mix_percent, dattorro_reverb_parameters_.mix_percent, 0.0F, 100.0F);
        if (dattorro_reverb_) {
            dattorro_reverb_->configure(dattorro_reverb_parameters_);
            dattorro_reverb_parameters_ = dattorro_reverb_->parameters();
        }
    }

    void configure_stereo_panner(
        float rate_hz, float width_percent, std::uint32_t waveform,
        std::uint32_t tempo_sync, float tempo_bpm, std::uint32_t division,
        float duty_cycle_percent, float shape_percent, float phase_degrees,
        float pan_center_percent, float ducking_percent, float level_db,
        float balance_percent, float smoothing_ms) noexcept {
        tabletfx::StereoPannerParameters parameters;
        parameters.rate_hz = rate_hz;
        parameters.width_percent = width_percent;
        parameters.waveform = static_cast<tabletfx::StereoPannerWaveform>(waveform);
        parameters.tempo_sync = tempo_sync != 0U;
        parameters.tempo_bpm = tempo_bpm;
        parameters.division = static_cast<tabletfx::AutoPanDivision>(division);
        parameters.duty_cycle_percent = duty_cycle_percent;
        parameters.shape_percent = shape_percent;
        parameters.phase_degrees = phase_degrees;
        parameters.pan_center_percent = pan_center_percent;
        parameters.ducking_percent = ducking_percent;
        parameters.level_db = level_db;
        parameters.balance_percent = balance_percent;
        parameters.smoothing_ms = smoothing_ms;
        static_cast<tabletfx::StereoPanner*>(effects_[90U].effect.get())
            ->set_parameters(parameters);
    }

    void configure_stereo_crossover(const float* values) noexcept {
        if (values == nullptr) return;
        tabletfx::StereoCrossoverParameters parameters;
        parameters.frequency_hz = values[0];
        parameters.frequency_multiplier = values[1] >= 0.5F
            ? tabletfx::CrossoverFrequencyMultiplier::x10
            : tabletfx::CrossoverFrequencyMultiplier::x1;
        parameters.low_level_left_db = values[2];
        parameters.low_level_right_db = values[3];
        parameters.high_level_left_db = values[4];
        parameters.high_level_right_db = values[5];
        parameters.low_pan_left = values[6];
        parameters.high_pan_left = values[7];
        parameters.low_pan_right = values[8];
        parameters.high_pan_right = values[9];
        parameters.level_db = values[10];
        parameters.balance = values[11];
        static_cast<tabletfx::StereoCrossover*>(effects_[86].effect.get())
            ->configure(parameters);
    }

    void configure_convolution_reverb(float mix, float level_db,
                                      float high_pass_hz, float low_pass_hz,
                                      std::uint32_t tails) noexcept {
        tabletfx::ConvolutionReverbParameters parameters;
        parameters.mix = mix;
        parameters.level_db = level_db;
        parameters.high_pass_hz = high_pass_hz;
        parameters.low_pass_hz = low_pass_hz;
        parameters.tails = tails != 0;
        static_cast<tabletfx::ConvolutionReverb*>(effects_[58].effect.get())
            ->configure(parameters);
    }

    void clear_convolution_reverb_ir() noexcept {
        static_cast<tabletfx::ConvolutionReverb*>(effects_[58].effect.get())->clear_impulse_response();
    }

    [[nodiscard]] bool load_convolution_reverb_ir(
        const float* samples, std::uint32_t frames,
        std::uint32_t ir_channels, std::uint32_t ir_sample_rate) noexcept {
        if (samples == nullptr || frames == 0 || ir_channels == 0 ||
            ir_channels > 8 ||
            frames > tabletfx::ConvolutionReverb::maximum_impulse_frames()) {
            return false;
        }
        const std::size_t sample_count = static_cast<std::size_t>(frames) *
                                         static_cast<std::size_t>(ir_channels);
        return static_cast<tabletfx::ConvolutionReverb*>(
                   effects_[58].effect.get())
            ->load_impulse_response(
                std::span<const float>(samples, sample_count),
                static_cast<std::uint16_t>(ir_channels), ir_sample_rate);
    }

    [[nodiscard]] bool load_cabinet_ir(
        const float* samples, std::uint32_t frames,
        std::uint32_t ir_channels, std::uint32_t ir_sample_rate,
        std::uint32_t bits_per_sample) noexcept {
        if (samples == nullptr || frames == 0U ||
            (ir_channels != 1U && ir_channels != 2U) ||
            ir_sample_rate < 8000U || ir_sample_rate > 192000U ||
            frames > ir_sample_rate *
                         tabletfx::CabinetIr::kMaximumSourceSeconds ||
            (bits_per_sample != 16U && bits_per_sample != 24U &&
             bits_per_sample != 32U)) {
            return false;
        }
        const std::size_t sample_count =
            static_cast<std::size_t>(frames) * ir_channels;
        return cabinet_ir_.load_library_impulse_response(
            std::span<const float>(samples, sample_count),
            static_cast<std::uint16_t>(ir_channels), ir_sample_rate);
    }

    void configure_cabinet_ir_filters(
        std::uint32_t hpf_enabled, float hpf_hz,
        std::uint32_t lpf_enabled, float lpf_hz) noexcept {
        tabletfx::CabinetIrFilterParameters parameters;
        parameters.hpf_enabled = hpf_enabled != 0U;
        parameters.hpf_hz = hpf_hz;
        parameters.lpf_enabled = lpf_enabled != 0U;
        parameters.lpf_hz = lpf_hz;
        cabinet_ir_.configure_filters(parameters);
    }

    [[nodiscard]] static constexpr std::uint32_t cabinet_ir_latency_frames() noexcept {
        return static_cast<std::uint32_t>(tabletfx::CabinetIr::kLatencyFrames);
    }

    [[nodiscard]] float cabinet_ir_normalization_gain() const noexcept {
        return cabinet_ir_.normalization_gain();
    }

    void configure_flanger(float rate_hz, float base_delay_ms, float depth_ms,
                           float feedback, std::uint32_t feedback_polarity,
                           float mix, float right_channel_phase_degrees,
                           std::uint32_t tempo_sync, float tempo_bpm,
                           std::uint32_t tap_division, std::uint32_t mode,
                           float color, std::uint32_t global_mix_enabled,
                           float global_mix_offset,
                           std::uint32_t auto_depth,
                           std::uint32_t lfo_quantize_steps,
                           float lfo_high_cut_hz,
                           std::uint32_t lfo_waveform) noexcept {
        tabletfx::FlangerParameters parameters;
        parameters.rate_hz = rate_hz;
        parameters.tempo_sync = tempo_sync != 0U;
        parameters.tempo_bpm = tempo_bpm;
        parameters.tap_division =
            static_cast<tabletfx::DelayDivision>(tap_division);
        parameters.base_delay_ms = base_delay_ms;
        parameters.depth_ms = depth_ms;
        parameters.feedback = feedback;
        parameters.feedback_polarity = feedback_polarity == 1
            ? tabletfx::FlangerFeedbackPolarity::Negative
            : tabletfx::FlangerFeedbackPolarity::Positive;
        parameters.mix = mix;
        parameters.right_channel_phase_degrees = right_channel_phase_degrees;
        parameters.mode = mode == 1U ? tabletfx::FlangerMode::Filter
                                     : tabletfx::FlangerMode::Flanger;
        parameters.color = color;
        parameters.global_mix_enabled = global_mix_enabled != 0U;
        parameters.global_mix_offset = global_mix_offset;
        parameters.auto_depth =
            static_cast<tabletfx::FlangerAutoDepth>(auto_depth);
        parameters.lfo_quantize_steps = static_cast<std::uint8_t>(
            std::min<std::uint32_t>(lfo_quantize_steps, 16U));
        parameters.lfo_high_cut_hz = lfo_high_cut_hz;
        parameters.lfo_waveform = lfo_waveform == 1U
            ? tabletfx::FlangerLfoWaveform::Square
            : lfo_waveform == 2U
                ? tabletfx::FlangerLfoWaveform::Triangle
                : lfo_waveform == 3U
                    ? tabletfx::FlangerLfoWaveform::SawUp
                    : lfo_waveform == 4U
                        ? tabletfx::FlangerLfoWaveform::SawDown
                        : lfo_waveform == 5U
                            ? tabletfx::FlangerLfoWaveform::Random
                            : tabletfx::FlangerLfoWaveform::Sine;
        static_cast<tabletfx::Flanger*>(effects_[17].effect.get())
            ->set_parameters(parameters);
    }

    void configure_phaser(float rate_hz, float minimum_hz, float maximum_hz,
                          float feedback, std::uint32_t stages,
                          float mix, std::uint32_t tempo_sync,
                          float tempo_bpm,
                          std::uint32_t tap_division,
                          std::uint32_t stereo,
                          std::uint32_t global_mix_enabled,
                          float global_mix_offset) noexcept {
        tabletfx::PhaserParameters parameters;
        parameters.rate_hz = rate_hz;
        parameters.tempo_sync = tempo_sync != 0U;
        parameters.tempo_bpm = tempo_bpm;
        parameters.tap_division =
            static_cast<tabletfx::DelayDivision>(tap_division);
        parameters.minimum_hz = minimum_hz;
        parameters.maximum_hz = maximum_hz;
        parameters.feedback = feedback;
        parameters.stages = static_cast<std::uint8_t>(stages);
        parameters.mix = mix;
        parameters.stereo = stereo != 0U;
        parameters.global_mix_enabled = global_mix_enabled != 0U;
        parameters.global_mix_offset = global_mix_offset;
        static_cast<tabletfx::Phaser*>(effects_[18].effect.get())
            ->set_parameters(parameters);
    }

    void configure_vibrato(float rate_hz, float depth_ms, float mix) noexcept {
        tabletfx::VibratoParameters parameters;
        parameters.rate_hz = rate_hz;
        parameters.depth_ms = depth_ms;
        parameters.mix = mix;
        static_cast<tabletfx::Vibrato*>(effects_[19].effect.get())
            ->set_parameters(parameters);
    }

    void configure_optical_compressor(float threshold_db, float ratio, float knee_db,
                                      float attack_ms, float release_ms,
                                      float program_release_ms, float rms_window_ms,
                                      float makeup_db) noexcept {
        tabletfx::OpticalCompressorParameters parameters;
        parameters.threshold_db = threshold_db;
        parameters.ratio = ratio;
        parameters.knee_db = knee_db;
        parameters.attack_ms = attack_ms;
        parameters.release_ms = release_ms;
        parameters.program_release_ms = program_release_ms;
        parameters.rms_window_ms = rms_window_ms;
        parameters.makeup_db = makeup_db;
        static_cast<tabletfx::OpticalCompressor*>(effects_[23].effect.get())
            ->set_parameters(parameters);
    }

    void configure_fet_compressor(float threshold_db, float ratio, float knee_db,
                                  float attack_ms, float release_ms,
                                  float makeup_db) noexcept {
        tabletfx::FetCompressorParameters parameters;
        parameters.threshold_db = threshold_db;
        parameters.ratio = ratio;
        parameters.knee_db = knee_db;
        parameters.attack_ms = attack_ms;
        parameters.release_ms = release_ms;
        parameters.makeup_db = makeup_db;
        static_cast<tabletfx::FetCompressor*>(effects_[24].effect.get())
            ->set_parameters(parameters);
    }

    void configure_guitar_graphic_eq(std::uint32_t layout, float gain_1_db,
                                     float gain_2_db, float gain_3_db,
                                     float gain_4_db, float gain_5_db,
                                     float gain_6_db, float gain_7_db,
                                     float gain_8_db, float gain_9_db,
                                     float gain_10_db, std::uint32_t q_mode,
                                     float master_q,
                                     std::uint32_t outer_band_mode) noexcept {
        auto* eq = static_cast<tabletfx::GuitarGraphicEQ*>(effects_[25].effect.get());
        tabletfx::GuitarGraphicEQParameters parameters;
        parameters.layout = layout == 0U ? tabletfx::GuitarGraphicEQLayout::FiveBand
            : layout == 2U ? tabletfx::GuitarGraphicEQLayout::TenBand
                           : tabletfx::GuitarGraphicEQLayout::SevenBand;
        parameters.bandwidth_mode = q_mode == 1U
            ? tabletfx::GuitarGraphicEQBandwidthMode::VariableQ
            : tabletfx::GuitarGraphicEQBandwidthMode::ConstantQ;
        parameters.outer_band_mode = outer_band_mode == 1U
            ? tabletfx::GuitarGraphicEQOuterBandMode::Shelving
            : tabletfx::GuitarGraphicEQOuterBandMode::Peaking;
        parameters.master_q = master_q;
        parameters.gains_db = {
            gain_1_db, gain_2_db, gain_3_db, gain_4_db,
            gain_5_db, gain_6_db, gain_7_db, gain_8_db, gain_9_db, gain_10_db};
        eq->set_parameters(parameters);
    }

    void configure_bass_graphic_eq(std::uint32_t layout, float gain_1_db,
                                   float gain_2_db, float gain_3_db,
                                   float gain_4_db, float gain_5_db,
                                   float gain_6_db, float gain_7_db) noexcept {
        auto* eq = static_cast<tabletfx::LiveBassGraphicEQ*>(effects_[26].effect.get());
        eq->configure(layout == 0U ? tabletfx::BassGraphicEQLayout::FourBand
                                   : tabletfx::BassGraphicEQLayout::SevenBand,
                      {gain_1_db, gain_2_db, gain_3_db, gain_4_db,
                       gain_5_db, gain_6_db, gain_7_db});
    }

    void configure_shelf_tilt_eq(std::uint32_t mode, float frequency_hz,
                                 float gain_db) noexcept {
        auto* eq = static_cast<tabletfx::LiveShelfTiltEQ*>(effects_[27].effect.get());
        eq->configure(static_cast<tabletfx::ShelfTiltMode>(mode), frequency_hz, gain_db);
    }

    void configure_room_reverb(std::uint32_t size, float decay_seconds,
                               float pre_delay_ms, float damping_hz, float mix,
                               float level_db, std::uint32_t spillover,
                               std::uint32_t tail_mode, float gate_threshold_db,
                               float gate_attenuation_db, float gate_hysteresis_db,
                               float gate_attack_ms, float gate_hold_ms,
                               float gate_release_ms,
                               float diffuse_percent, float low_eq_db,
                               float high_eq_db,
                               std::uint32_t frequency_dependent_decay,
                               float crossover_hz, float low_freq_time_seconds,
                               float high_freq_time_seconds,
                               std::uint32_t dispersion_enabled,
                               float room_size_percent) noexcept {
        auto* reverb = static_cast<tabletfx::RoomReverb*>(effects_[28].effect.get());
        tabletfx::RoomReverbParameters parameters;
        parameters.size = size == 0U ? tabletfx::RoomSize::small
                                     : tabletfx::RoomSize::large;
        parameters.decay_seconds = decay_seconds;
        parameters.pre_delay_ms = pre_delay_ms;
        parameters.damping_hz = damping_hz;
        parameters.diffuse_percent = diffuse_percent;
        parameters.mix = mix;
        parameters.level_db = level_db;
        parameters.spillover = spillover != 0U;
        parameters.tail_mode = tail_mode == 1U
                                   ? tabletfx::RoomReverbTailMode::hold
                                   : tail_mode == 2U
                                         ? tabletfx::RoomReverbTailMode::stack
                                         : tail_mode == 3U
                                               ? tabletfx::RoomReverbTailMode::gated
                                               : tabletfx::RoomReverbTailMode::off;
        parameters.gate_threshold_db = gate_threshold_db;
        parameters.gate_attenuation_db = gate_attenuation_db;
        parameters.gate_hysteresis_db = gate_hysteresis_db;
        parameters.gate_attack_ms = gate_attack_ms;
        parameters.gate_hold_ms = gate_hold_ms;
        parameters.gate_release_ms = gate_release_ms;
        parameters.low_eq_db = low_eq_db;
        parameters.high_eq_db = high_eq_db;
        parameters.frequency_dependent_decay = frequency_dependent_decay != 0U;
        parameters.crossover_hz = crossover_hz;
        parameters.low_freq_time_seconds = low_freq_time_seconds;
        parameters.high_freq_time_seconds = high_freq_time_seconds;
        parameters.dispersion_enabled = dispersion_enabled != 0U;
        parameters.room_size_percent = room_size_percent;
        reverb->configure(parameters);
    }

    void configure_hall_reverb(float decay_seconds, float pre_delay_ms,
                               float damping_hz, float low_cut_hz, float mix,
                               float level_db, std::uint32_t spillover,
                               std::uint32_t global_mix_enabled,
                               float global_mix_offset,
                               std::uint32_t ducking_enabled,
                               float ducking_threshold_db,
                               float ducking_amount_db,
                               float ducking_attack_ms,
                               float ducking_release_ms,
                               float diffuse_percent,
                               float hall_size_percent,
                               float low_eq_db, float high_eq_db,
                               std::uint32_t dispersion_enabled,
                               float modulation_depth_percent) noexcept {
        auto* reverb = static_cast<tabletfx::HallReverb*>(effects_[29].effect.get());
        tabletfx::HallReverbParameters parameters;
        parameters.decay_seconds = decay_seconds;
        parameters.pre_delay_ms = pre_delay_ms;
        parameters.damping_hz = damping_hz;
        parameters.low_cut_hz = low_cut_hz;
        parameters.mix = mix;
        parameters.level_db = level_db;
        parameters.spillover = spillover != 0U;
        parameters.global_mix_enabled = global_mix_enabled != 0U;
        parameters.global_mix_offset = global_mix_offset;
        parameters.ducking_enabled = ducking_enabled != 0U;
        parameters.ducking_threshold_db = ducking_threshold_db;
        parameters.ducking_amount_db = ducking_amount_db;
        parameters.ducking_attack_ms = ducking_attack_ms;
        parameters.ducking_release_ms = ducking_release_ms;
        parameters.diffuse_percent = diffuse_percent;
        parameters.hall_size_percent = hall_size_percent;
        parameters.low_eq_db = low_eq_db;
        parameters.high_eq_db = high_eq_db;
        parameters.dispersion_enabled = dispersion_enabled != 0U;
        parameters.modulation_depth_percent = modulation_depth_percent;
        reverb->configure(parameters);
    }

    void configure_plate_reverb(float decay_seconds, float pre_delay_ms,
                                float damping_hz, float diffusion, float balance,
                                float mix, float level_db,
                                std::uint32_t spillover, float low_tone_db,
                                float high_tone_db, float low_damp_db) noexcept {
        auto* reverb = static_cast<tabletfx::PlateReverb*>(effects_[30].effect.get());
        tabletfx::PlateReverbParameters parameters;
        parameters.decay_seconds = decay_seconds;
        parameters.pre_delay_ms = pre_delay_ms;
        parameters.damping_hz = damping_hz;
        parameters.diffusion = diffusion;
        parameters.balance = balance;
        parameters.mix = mix;
        parameters.level_db = level_db;
        parameters.spillover = spillover != 0U;
        parameters.low_tone_db = low_tone_db;
        parameters.high_tone_db = high_tone_db;
        parameters.low_damp_db = low_damp_db;
        reverb->configure(parameters);
    }

    void configure_spring_reverb(float decay_seconds, float pre_delay_ms,
                                 float damping_hz, float dwell, float mix,
                                 float level_db, std::uint32_t spillover,
                                 std::uint32_t spring_count,
                                 std::uint32_t tank_topology,
                                 float scattering,
                                 float wet_tone_db) noexcept {
        auto* reverb = static_cast<tabletfx::SpringReverb*>(effects_[31].effect.get());
        tabletfx::SpringReverbParameters parameters;
        parameters.decay_seconds = decay_seconds;
        parameters.pre_delay_ms = pre_delay_ms;
        parameters.damping_hz = damping_hz;
        parameters.dwell = dwell;
        parameters.mix = mix;
        parameters.level_db = level_db;
        parameters.spillover = spillover != 0U;
        parameters.spring_count = static_cast<std::uint8_t>(
            std::clamp(spring_count, 1U, 3U));
        parameters.tank_topology = tank_topology == 1U
                                       ? tabletfx::SpringTankTopology::SeriesParallel
                                       : tabletfx::SpringTankTopology::Parallel;
        parameters.scattering = scattering;
        parameters.wet_tone_db = wet_tone_db;
        reverb->configure(parameters);
    }

    void configure_auto_swell(float threshold_db, float attack_ms,
                              float release_ms, float hysteresis_db,
                              std::uint32_t taper, float volume) noexcept {
        auto* swell = static_cast<tabletfx::AutoSwell*>(effects_[32].effect.get());
        tabletfx::AutoSwellParameters parameters;
        parameters.threshold_db = threshold_db;
        parameters.attack_ms = attack_ms;
        parameters.release_ms = release_ms;
        parameters.hysteresis_db = hysteresis_db;
        parameters.taper = static_cast<tabletfx::AutoSwellTaper>(taper);
        parameters.volume = volume;
        swell->configure(static_cast<float>(sample_rate_), parameters);
    }

    void configure_rotary_speaker(
        float rate_hz, std::uint32_t tempo_sync, float tempo_bpm,
        float beats_per_rotation, std::uint32_t speed,
        float slow_speed_multiplier, float drive, float hi_depth,
        float high_level, float low_depth, float rotor_length,
        float low_rate_multi, float low_time_constant_ms,
        float hi_time_constant_ms, float low_mic_spacing,
        float high_mic_spacing, float mic_distance,
        float stereo_spread, float mix, float level, float balance,
        std::uint32_t input_select, float tone_db) noexcept {
        auto* rotary = static_cast<tabletfx::RotarySpeaker*>(effects_[33].effect.get());
        tabletfx::RotarySpeakerParameters parameters;
        parameters.rate_hz = rate_hz;
        parameters.tempo_sync = tempo_sync != 0;
        parameters.tempo_bpm = tempo_bpm;
        parameters.beats_per_rotation = beats_per_rotation;
        parameters.speed = static_cast<tabletfx::RotarySpeed>(speed);
        parameters.slow_speed_multiplier = slow_speed_multiplier;
        parameters.drive = drive;
        parameters.hi_depth = hi_depth;
        parameters.high_level = high_level;
        parameters.low_depth = low_depth;
        parameters.rotor_length = rotor_length;
        parameters.low_rate_multi = low_rate_multi;
        parameters.low_time_constant_ms = low_time_constant_ms;
        parameters.hi_time_constant_ms = hi_time_constant_ms;
        parameters.low_mic_spacing = low_mic_spacing;
        parameters.high_mic_spacing = high_mic_spacing;
        parameters.mic_distance = mic_distance;
        parameters.stereo_spread = stereo_spread;
        parameters.mix = mix;
        parameters.level = level;
        parameters.balance = balance;
        parameters.input_select = static_cast<tabletfx::RotaryInputSelect>(input_select);
        parameters.tone_db = tone_db;
        rotary->set_parameters(parameters);
    }

    void configure_ring_modulator(std::uint32_t type, float frequency_hz,
                                  float frequency_multiplier, float high_cut_hz,
                                  float mix, std::uint32_t pitch_tracking,
                                  std::uint32_t tracking_mode) noexcept {
        auto* ring_modulator =
            static_cast<tabletfx::RingModulator*>(effects_[34].effect.get());
        tabletfx::RingModulatorParameters parameters;
        if (type <= static_cast<std::uint32_t>(tabletfx::RingModulatorType::ssb_lower)) {
            parameters.type = static_cast<tabletfx::RingModulatorType>(type);
        }
        parameters.frequency_hz = frequency_hz;
        parameters.frequency_multiplier = frequency_multiplier;
        parameters.pitch_tracking = pitch_tracking != 0U;
        if (tracking_mode <= static_cast<std::uint32_t>(
                                 tabletfx::RingModulatorTrackingMode::bass)) {
            parameters.tracking_mode =
                static_cast<tabletfx::RingModulatorTrackingMode>(tracking_mode);
        }
        parameters.high_cut_hz = high_cut_hz;
        parameters.mix = mix;
        ring_modulator->set_parameters(parameters);
    }

    void configure_rhythmic_slicer(
        std::uint32_t tempo_sync, float tempo_bpm, std::uint32_t division,
        float rate_hz, float depth, float shape, float attack_ms,
        float release_ms, float phase, const std::array<float, 16>& steps) noexcept {
        auto* slicer = static_cast<tabletfx::RhythmicSlicer*>(
            effects_[35].effect.get());
        const float previous_phase = slicer->parameters().phase;
        slicer->set_tempo_sync(tempo_sync != 0U, tempo_bpm,
                               static_cast<tabletfx::RhythmicDivision>(division));
        slicer->set_rate_hz(rate_hz);
        slicer->set_depth(depth);
        slicer->set_shape(shape);
        slicer->set_edge_times_ms(attack_ms, release_ms);
        slicer->set_steps(steps);
        if (phase != previous_phase) {
            slicer->set_phase(phase);
        }
    }

    void configure_step_filter(
        std::uint32_t tempo_sync, float tempo_bpm, std::uint32_t division,
        float rate_hz, std::uint32_t mode, float minimum_cutoff_hz,
        float maximum_cutoff_hz, float resonance_q, float depth, float shape,
        float smoothing_ms, float mix, float phase,
        const std::array<float, 16>& steps) noexcept {
        auto* step_filter = static_cast<tabletfx::StepFilter*>(
            effects_[36].effect.get());
        const float previous_phase = step_filter->parameters().phase;
        auto parameters = step_filter->parameters();
        parameters.tempo_sync = tempo_sync != 0U;
        parameters.tempo_bpm = tempo_bpm;
        parameters.division =
            static_cast<tabletfx::RhythmicDivision>(division);
        parameters.rate_hz = rate_hz;
        parameters.mode = static_cast<tabletfx::StepFilterMode>(mode);
        parameters.minimum_cutoff_hz = minimum_cutoff_hz;
        parameters.maximum_cutoff_hz = maximum_cutoff_hz;
        parameters.resonance_q = resonance_q;
        parameters.depth = depth;
        parameters.shape = shape;
        parameters.smoothing_ms = smoothing_ms;
        parameters.mix = mix;
        parameters.phase = phase;
        parameters.steps = steps;
        step_filter->set_parameters(parameters);
        if (phase != previous_phase) {
            step_filter->reset();
        }
    }

    void configure_asheville_pattrn(
        std::uint32_t bank, std::uint32_t pattern,
        float band_level_1, float band_level_2, float band_level_3,
        float band_level_4, float band_level_5, float band_level_6,
        float band_level_7, float band_level_8, float drive_db,
        float output_db, float mix, float pattern_rate_hz,
        float resonance_q, float envelope_shape, float smoothing_ms) noexcept {
        auto* pattrn = static_cast<tabletfx::ProjectAshevillePattrn*>(
            effects_[87U].effect.get());
        auto parameters = pattrn->parameters();
        parameters.bank = bank == 1U
                              ? tabletfx::AshevilleFrequencyBank::Mids
                              : tabletfx::AshevilleFrequencyBank::Bass;
        parameters.pattern = static_cast<std::uint8_t>(
            std::min(pattern, 255U));
        parameters.band_level = {band_level_1, band_level_2, band_level_3,
                                 band_level_4, band_level_5, band_level_6,
                                 band_level_7, band_level_8};
        parameters.drive_db = drive_db;
        parameters.output_db = output_db;
        parameters.mix = mix;
        parameters.pattern_rate_hz = pattern_rate_hz;
        parameters.resonance_q = resonance_q;
        parameters.envelope_shape = envelope_shape;
        parameters.smoothing_ms = smoothing_ms;
        pattrn->set_parameters(parameters);
    }

    void configure_notch_filter(float frequency_hz, float q, float mix) noexcept {
        auto* notch_filter = static_cast<tabletfx::NotchFilter*>(
            effects_[37].effect.get());
        notch_filter->set_parameters({frequency_hz, q, mix});
    }

    void configure_formant_filter(float vowel_position, float resonance_q,
                                  float mix, float level_db, float morph_mode,
                                  float start_vowel, float middle_vowel,
                                  float end_vowel, float control_percent,
                                  float balance_percent, float control_source_mode,
                                  float control_lfo_waveform,
                                  float control_lfo_rate_hz,
                                  float control_lfo_min_percent,
                                  float control_lfo_max_percent,
                                  float bypass_mode,
                                  float expression_position) noexcept {
        tabletfx::FormantFilterParameters parameters;
        parameters.vowel_position = vowel_position;
        parameters.resonance_q = resonance_q;
        parameters.mix = mix;
        parameters.level_db = level_db;
        parameters.three_vowel_morph = morph_mode >= 0.5F;
        const auto vowel = [](float value) noexcept {
            if (!std::isfinite(value)) {
                return tabletfx::FormantVowel::aaa;
            }
            const auto index = std::clamp(
                static_cast<int>(std::lround(value)), 0, 9);
            return static_cast<tabletfx::FormantVowel>(index);
        };
        parameters.start_vowel = vowel(start_vowel);
        parameters.middle_vowel = vowel(middle_vowel);
        parameters.end_vowel = vowel(end_vowel);
        parameters.control_percent = control_percent;
        parameters.balance_percent = balance_percent;
        const int control_source = std::isfinite(control_source_mode)
            ? std::clamp(static_cast<int>(std::lround(control_source_mode)),
                         0, 2)
            : 0;
        parameters.control_lfo_enabled = control_source == 1;
        parameters.control_expression_enabled = control_source == 2;
        parameters.control_expression_position = expression_position;
        const int waveform = std::isfinite(control_lfo_waveform)
            ? std::clamp(static_cast<int>(std::lround(control_lfo_waveform)),
                         0, 2)
            : 0;
        parameters.control_lfo_waveform =
            static_cast<tabletfx::FormantControlLfoWaveform>(waveform);
        parameters.control_lfo_rate_hz = control_lfo_rate_hz;
        parameters.control_lfo_min_percent = control_lfo_min_percent;
        parameters.control_lfo_max_percent = control_lfo_max_percent;
        parameters.bypass_mode = bypass_mode >= 0.5F
            ? tabletfx::FormantBypassMode::mute
            : tabletfx::FormantBypassMode::thru;
        static_cast<tabletfx::FormantFilter*>(effects_[43].effect.get())
            ->set_parameters(parameters);
    }

    void configure_harmonic_resonator(float root_frequency_hz,
                                      float decay_seconds, float brightness,
                                      float mix) noexcept {
        tabletfx::HarmonicResonatorParameters parameters;
        parameters.root_frequency_hz = root_frequency_hz;
        parameters.decay_seconds = decay_seconds;
        parameters.brightness = brightness;
        parameters.mix = mix;
        static_cast<tabletfx::HarmonicResonator*>(effects_[44].effect.get())
            ->set_parameters(parameters);
    }

    void configure_multiband_crossover(float low_mid_hz, float mid_high_hz,
                                       std::uint32_t slope,
                                       std::uint32_t auto_attack_release,
                                       float output_level_db,
                                       float balance_percent,
                                       std::uint32_t bypass_mode,
                                       float cross_band_link) noexcept {
        auto* compressor = static_cast<tabletfx::MultibandCompressor*>(
            effects_[45].effect.get());
        auto parameters = compressor->parameters();
        parameters.low_mid_crossover_hz = low_mid_hz;
        parameters.output_level_db = output_level_db;
        parameters.balance_percent = balance_percent;
        parameters.bypass_mode = bypass_mode == 1U
            ? tabletfx::MultibandBypassMode::Mute
            : tabletfx::MultibandBypassMode::Thru;
        parameters.mid_high_crossover_hz = mid_high_hz;
        parameters.crossover_slope =
            static_cast<tabletfx::MultibandCrossoverSlope>(slope);
        parameters.auto_attack_release = auto_attack_release != 0U;
        parameters.cross_band_link = cross_band_link;
        compressor->set_parameters(parameters);
    }

    void configure_multiband_low_band_audio_high_pass(
        std::uint32_t enabled) noexcept {
        auto* compressor = static_cast<tabletfx::MultibandCompressor*>(
            effects_[45].effect.get());
        auto parameters = compressor->parameters();
        parameters.low_band_audio_high_pass = enabled != 0U;
        compressor->set_parameters(parameters);
    }

    void configure_multiband_peak_maximize(std::uint32_t enabled) noexcept {
        auto* compressor = static_cast<tabletfx::MultibandCompressor*>(
            effects_[45].effect.get());
        auto parameters = compressor->parameters();
        parameters.peak_maximize = enabled != 0U;
        compressor->set_parameters(parameters);
    }

    void configure_multiband_mix(float mix) noexcept {
        auto* compressor = static_cast<tabletfx::MultibandCompressor*>(
            effects_[45].effect.get());
        auto parameters = compressor->parameters();
        parameters.mix = mix;
        compressor->set_parameters(parameters);
    }

    void configure_multiband_band(std::uint32_t band, float threshold_db,
                                  float ratio, float knee_db, float attack_ms,
                                  float release_ms, float level_db,
                                  std::uint32_t detector,
                                  std::uint32_t mute) noexcept {
        if (band >= 3U) {
            return;
        }
        auto* compressor = static_cast<tabletfx::MultibandCompressor*>(
            effects_[45].effect.get());
        auto parameters = compressor->parameters();
        auto& band_parameters = parameters.bands[band];
        band_parameters.threshold_db = threshold_db;
        band_parameters.ratio = ratio;
        band_parameters.knee_db = knee_db;
        band_parameters.attack_ms = attack_ms;
        band_parameters.release_ms = release_ms;
        band_parameters.level_db = level_db;
        band_parameters.detector =
            static_cast<tabletfx::MultibandDetector>(detector);
        band_parameters.muted = mute != 0U;
        compressor->set_parameters(parameters);
    }

    void configure_multiband_harmonic_mode(
        std::uint32_t band, std::uint32_t mode) noexcept {
        if (band >= 3U) {
            return;
        }
        auto* compressor = static_cast<tabletfx::MultibandCompressor*>(
            effects_[45].effect.get());
        auto parameters = compressor->parameters();
        parameters.bands[band].harmonic_mode =
            mode <= static_cast<std::uint32_t>(
                        tabletfx::MultibandHarmonicMode::Dist3)
                ? static_cast<tabletfx::MultibandHarmonicMode>(mode)
                : tabletfx::MultibandHarmonicMode::Clean;
        compressor->set_parameters(parameters);
    }

    void configure_bit_crusher(std::uint32_t bit_depth,
                               std::uint32_t sample_rate_divisor,
                               float mix) noexcept {
        auto* crusher = static_cast<tabletfx::BitCrusher*>(
            effects_[46].effect.get());
        auto parameters = crusher->parameters();
        parameters.bit_depth = static_cast<std::uint8_t>(
            std::clamp(bit_depth, 2U, 24U));
        parameters.sample_rate_divisor = static_cast<std::uint16_t>(
            std::clamp(sample_rate_divisor, 1U, 128U));
        parameters.mix = mix;
        crusher->set_parameters(parameters);
    }

    void configure_reverse_delay(float time_ms, float feedback, float mix,
                                 float crossfade_ms, std::uint32_t time_mode,
                                 std::uint32_t division, float tempo_bpm,
                                 float low_cut_hz, float high_cut_hz,
                                 float forward_level, bool spillover) noexcept {
        auto* delay = static_cast<tabletfx::ReverseDelay*>(
            effects_[38].effect.get());
        delay->set_parameters({
            time_ms, feedback, mix, crossfade_ms,
            static_cast<tabletfx::DelayTimeMode>(time_mode),
            static_cast<tabletfx::DelayDivision>(division), tempo_bpm,
            low_cut_hz, high_cut_hz, forward_level, spillover});
    }

    void set_reverse_delay_running(bool running) noexcept {
        static_cast<tabletfx::ReverseDelay*>(effects_[38].effect.get())
            ->set_running(running);
    }

    void trigger_reverse_delay_restart() noexcept {
        static_cast<tabletfx::ReverseDelay*>(effects_[38].effect.get())
            ->trigger_restart();
    }

    void configure_ducking_delay(float time_ms, float feedback, float mix,
                                 float threshold_db, float attenuation_db,
                                 float release_ms,
                                 std::uint32_t spillover,
                                 std::uint32_t time_mode, float tempo_bpm,
                                 std::uint32_t tap_division,
                                 float low_cut_hz, float high_cut_hz,
                                 float mod_rate_hz, float mod_depth_ms,
                                 std::uint32_t modulation_mode) noexcept {
        tabletfx::DuckingDelayParameters parameters;
        parameters.time_ms = time_ms;
        parameters.feedback = feedback;
        parameters.mix = mix;
        parameters.threshold_db = threshold_db;
        parameters.attenuation_db = attenuation_db;
        parameters.release_ms = release_ms;
        parameters.spillover = spillover != 0U;
        parameters.time_mode =
            static_cast<tabletfx::DuckingDelayTimeMode>(time_mode);
        parameters.tempo_bpm = tempo_bpm;
        parameters.tap_division =
            static_cast<tabletfx::DuckingDelayTapDivision>(tap_division);
        parameters.low_cut_hz = low_cut_hz;
        parameters.high_cut_hz = high_cut_hz;
        parameters.mod_rate_hz = mod_rate_hz;
        parameters.mod_depth_ms = mod_depth_ms;
        parameters.modulation_mode =
            static_cast<tabletfx::DuckingDelayModulationMode>(modulation_mode);
        static_cast<tabletfx::DuckingDelay*>(effects_[39].effect.get())->configure(
            parameters);
    }

    void configure_modulated_delay(float time_ms, float feedback, float mix,
                                   float rate_hz, float depth_ms,
                                   std::uint32_t waveform, float spread_degrees,
                                   float trigger_threshold_db) noexcept {
        static_cast<tabletfx::ModulatedDelay*>(effects_[40].effect.get())->configure(
            {time_ms, feedback, mix, rate_hz, depth_ms,
             static_cast<tabletfx::ModulatedDelayWaveform>(waveform),
             spread_degrees, trigger_threshold_db});
    }

    void configure_fender_memory_delay(
        float time_ms, float feedback, float mix, float rate_hz,
        float depth_ms, std::uint32_t waveform, float spread_degrees,
        float trigger_threshold_db, float input_gain_db, float grit_percent,
        std::uint32_t mode, std::uint32_t spillover, float right_time_ms,
        std::uint32_t independent_stereo_times) noexcept {
        auto parameters = fender_memory_delay_->parameters();
        parameters.time_ms = time_ms;
        parameters.right_time_ms = right_time_ms;
        parameters.independent_stereo_times = independent_stereo_times != 0U;
        parameters.feedback = feedback;
        parameters.mix = mix;
        parameters.rate_hz = rate_hz;
        parameters.depth_ms = depth_ms;
        parameters.waveform =
            static_cast<tabletfx::ModulatedDelayWaveform>(waveform);
        parameters.stereo_spread_degrees = spread_degrees;
        parameters.trigger_threshold_db = trigger_threshold_db;
        parameters.input_gain_db = input_gain_db;
        parameters.grit_percent = grit_percent;
        parameters.mode = static_cast<tabletfx::ModulatedDelayMode>(mode);
        parameters.spillover = spillover != 0U;
        fender_memory_delay_->configure(parameters);
    }

    void configure_tone_master_small_hall(const float* values,
                                          std::uint32_t value_count) noexcept {
        if (values == nullptr || value_count < 9U) return;
        auto parameters = tone_master_small_hall_->parameters();
        parameters.level = values[0];
        parameters.decay_seconds = values[1];
        parameters.dwell_db = values[2];
        parameters.diffuse = values[3];
        parameters.rate_hz = values[4];
        parameters.depth = values[5];
        parameters.high_cut_gain_db = values[6];
        parameters.low_cut_gain_db = values[7];
        parameters.spillover = values[8] >= 0.5F;
        tone_master_small_hall_->configure(parameters);
    }

    void configure_tone_master_modulated_large_hall(
        const float* values, std::uint32_t value_count) noexcept {
        if (values == nullptr || value_count < 9U) return;
        auto parameters = tone_master_modulated_large_hall_->parameters();
        parameters.level = values[0];
        parameters.decay_seconds = values[1];
        parameters.dwell = values[2];
        parameters.diffuse = values[3];
        parameters.rate_hz = values[4];
        parameters.depth = values[5];
        parameters.high_cut_gain_db = values[6];
        parameters.low_cut_gain_db = values[7];
        parameters.spillover = values[8] >= 0.5F;
        tone_master_modulated_large_hall_->configure(parameters);
    }

    void configure_pitch_ring_mod(float carrier_ratio, float fallback_pitch_hz,
                                  float tracking_confidence, float mix,
                                  float level_db) noexcept {
        tabletfx::effects::PitchRingModParameters parameters;
        parameters.carrier_ratio = carrier_ratio;
        parameters.fallback_pitch_hz = fallback_pitch_hz;
        parameters.tracking_confidence = tracking_confidence;
        parameters.mix = mix;
        parameters.level_db = level_db;
        pitch_ring_mod_->configure(parameters);
    }

    void configure_resonator(const float* values,
                             std::uint32_t value_count) noexcept {
        // Stable 39-float ABI order: mode, chord, master frequency, manual
        // frequencies[4], chord root, feedback[4], Q[4], level[4], pan[4],
        // filter location[4], input mode, master level/pan/feedback/Q, mix,
        // level dB, balance, input gain dB, Global Mix enabled, offset pp.
        constexpr std::uint32_t kParameterCount = 39U;
        if (values == nullptr || value_count != kParameterCount) {
            return;
        }

        auto parameters = resonator_->parameters();
        std::uint32_t index = 0U;
        const auto enum_value = [&values, &index](std::uint32_t maximum) noexcept {
            const float value = values[index++];
            if (!std::isfinite(value) || value <= 0.0F) return 0U;
            if (value >= static_cast<float>(maximum)) return maximum;
            return static_cast<std::uint32_t>(value + 0.5F);
        };

        parameters.mode = static_cast<tabletfx::ResonatorMode>(enum_value(1U));
        parameters.chord = static_cast<tabletfx::ResonatorChord>(enum_value(8U));
        parameters.master_frequency = values[index++];
        for (float& value : parameters.manual_frequency_hz) value = values[index++];
        parameters.chord_root_frequency_hz = values[index++];
        for (float& value : parameters.feedback) value = values[index++];
        for (float& value : parameters.filter_q) value = values[index++];
        for (float& value : parameters.level) value = values[index++];
        for (float& value : parameters.pan) value = values[index++];
        for (auto& value : parameters.filter_location) {
            value = static_cast<tabletfx::ResonatorFilterLocation>(
                enum_value(1U));
        }
        parameters.input_mode = static_cast<tabletfx::ResonatorInputMode>(
            enum_value(1U));
        parameters.master_level = values[index++];
        parameters.master_pan = values[index++];
        parameters.master_feedback = values[index++];
        parameters.master_q = values[index++];
        parameters.mix = values[index++];
        parameters.level_db = values[index++];
        parameters.balance = values[index++];
        parameters.input_gain_db = values[index++];
        parameters.global_mix_enabled = enum_value(1U) != 0U;
        parameters.global_mix_offset_percentage_points = values[index++];
        resonator_->set_parameters(parameters);
    }

    void configure_studio_pan_delay(float delay_time_ms, float feedback,
                                    float mix, float pan_rate_hz,
                                    float pan_depth,
                                    std::uint32_t pan_mode,
                                    float low_cut_hz,
                                    float high_cut_hz,
                                    std::uint32_t tempo_sync,
                                    float tempo_bpm,
                                    std::uint32_t tap_division,
                                    float mod_rate_hz,
                                    float mod_depth_ms,
                                    std::uint32_t mod_mode,
                                    std::uint32_t spillover) noexcept {
        auto parameters = studio_pan_delay_->parameters();
        parameters.delay_time_ms = delay_time_ms;
        parameters.feedback = feedback;
        parameters.mix = mix;
        parameters.pan_rate_hz = pan_rate_hz;
        parameters.pan_depth = pan_depth;
        parameters.pan_mode = static_cast<tabletfx::StudioDelayPanMode>(
            std::min(pan_mode, 2U));
        parameters.low_cut_hz = low_cut_hz;
        parameters.high_cut_hz = high_cut_hz;
        parameters.tempo_sync = tempo_sync != 0U;
        parameters.tempo_bpm = tempo_bpm;
        parameters.tap_division = static_cast<tabletfx::StudioDelayTapDivision>(
            std::min(tap_division, 15U));
        parameters.mod_rate_hz = mod_rate_hz;
        parameters.mod_depth_ms = mod_depth_ms;
        parameters.mod_mode = static_cast<tabletfx::StudioDelayModMode>(
            std::min(mod_mode, 3U));
        parameters.spillover = spillover != 0U;
        parameters.bypass = !studio_pan_delay_enabled_;
        studio_pan_delay_->configure(parameters);
    }

    void configure_essex_vibe(float rate_hz, float depth, float trem,
                              std::uint32_t stages, float spread,
                              float level, std::uint32_t tempo_sync,
                              float tempo_bpm,
                              float beats_per_cycle) noexcept {
        tabletfx::EssexVibeParameters parameters;
        parameters.rate_hz = rate_hz;
        parameters.tempo_sync = tempo_sync != 0U;
        parameters.tempo_bpm = tempo_bpm;
        parameters.beats_per_cycle = beats_per_cycle;
        parameters.depth = depth;
        parameters.trem = trem;
        parameters.stages = static_cast<std::uint8_t>(stages == 1U ? 1U : 2U);
        parameters.spread = spread;
        parameters.level = level;
        essex_vibe_->configure(essex_vibe_->sample_rate(), parameters);
    }

    void configure_euclidean_delay_filters(float low_cut_hz,
                                           float high_cut_hz,
                                           std::uint32_t trails) noexcept {
        auto parameters = euclidean_delay_parameters_;
        const auto bounded_float = [](float value, float fallback,
                                      float minimum, float maximum) noexcept {
            if (!std::isfinite(value)) return fallback;
            return std::clamp(value, minimum, maximum);
        };
        parameters.low_cut_hz = bounded_float(
            low_cut_hz, parameters.low_cut_hz, 20.0F, 2000.0F);
        parameters.high_cut_hz = bounded_float(
            high_cut_hz, parameters.high_cut_hz, 1000.0F, 20000.0F);
        parameters.trails = trails != 0U;
        euclidean_delay_parameters_ = parameters;
        if (euclidean_delay_) {
            euclidean_delay_->configure(parameters);
            if (!euclidean_delay_enabled_ && !parameters.trails) {
                euclidean_delay_->reset();
            }
        }
    }

    void configure_synth_texture_reverb(
        float mix, float synthesis, float decay_seconds, float damping_hz,
        float level_db, float envelope_release_ms,
        std::uint32_t spillover, std::uint32_t waveform,
        float cutoff_hz, float attack_ms, float pitch_semitones,
        float modulation_depth, float gate, float low_cut_hz,
        float high_cut_hz) noexcept {
        auto parameters = synth_texture_reverb_parameters_;
        parameters.mix = mix;
        parameters.synthesis = synthesis;
        parameters.decay_seconds = decay_seconds;
        parameters.damping_hz = damping_hz;
        parameters.level_db = level_db;
        parameters.envelope_release_ms = envelope_release_ms;
        parameters.spillover = spillover != 0U;
        parameters.waveform = static_cast<
            tabletfx::effects::SynthTextureWaveform>(waveform);
        parameters.cutoff_hz = cutoff_hz;
        parameters.attack_ms = attack_ms;
        parameters.pitch_semitones = pitch_semitones;
        parameters.modulation_depth = modulation_depth;
        parameters.gate = gate;
        parameters.low_cut_hz = low_cut_hz;
        parameters.high_cut_hz = high_cut_hz;
        synth_texture_reverb_parameters_ = parameters;
        if (synth_texture_reverb_) {
            synth_texture_reverb_->configure(parameters);
            if (!synth_texture_reverb_enabled_ && !parameters.spillover) {
                synth_texture_reverb_->reset();
            }
        }
    }

    void configure_prime_drum_machine(
        double tempo_bpm, float mix, float volume, float intensity,
        float groove, float kick_mix, float snare_mix, float cymbal_mix,
        float tom_mix, float eq_db, float timbre, float tuning_semitones,
        float reverb, float drive, std::uint32_t length_bars,
        std::uint32_t style, std::uint32_t auto_tempo,
        std::uint32_t auto_fill, std::uint32_t auto_fill_rate_bars,
        std::uint32_t accent_select, std::uint32_t accent_one_shot,
        std::uint32_t accent_quantize, float accent_volume,
        std::uint32_t fill_select, std::uint32_t fill_enabled_mask,
        std::uint32_t fixed_fill_index,
        std::uint32_t next_pattern_mode) noexcept {
        auto parameters = prime_drum_machine_parameters_;
        parameters.tempo_bpm = tempo_bpm;
        parameters.mix = mix;
        parameters.volume = volume;
        parameters.intensity = intensity;
        parameters.groove = groove;
        parameters.kick_mix = kick_mix;
        parameters.snare_mix = snare_mix;
        parameters.cymbal_mix = cymbal_mix;
        parameters.tom_mix = tom_mix;
        parameters.eq_db = eq_db;
        parameters.timbre = timbre;
        parameters.tuning_semitones = tuning_semitones;
        parameters.reverb = reverb;
        parameters.drive = drive;
        parameters.length_bars = static_cast<std::uint8_t>(length_bars);
        parameters.style = static_cast<tabletfx::effects::DrumMachineStyle>(style);
        parameters.auto_tempo = auto_tempo != 0U;
        parameters.auto_fill = auto_fill != 0U;
        parameters.auto_fill_rate_bars =
            static_cast<std::uint8_t>(auto_fill_rate_bars);
        parameters.accent_select =
            static_cast<tabletfx::effects::DrumMachineAccent>(accent_select);
        parameters.accent_one_shot = accent_one_shot != 0U;
        parameters.accent_quantize = accent_quantize != 0U;
        parameters.accent_volume = accent_volume;
        parameters.fill_select =
            static_cast<tabletfx::effects::DrumMachineFillSelect>(fill_select);
        parameters.fill_enabled_mask =
            static_cast<std::uint8_t>(fill_enabled_mask);
        parameters.fixed_fill_index =
            static_cast<std::uint8_t>(fixed_fill_index);
        parameters.next_pattern_mode = static_cast<
            tabletfx::effects::DrumMachineNextPatternMode>(next_pattern_mode);
        if (prime_drum_machine_) {
            prime_drum_machine_->configure(parameters);
            prime_drum_machine_parameters_ =
                prime_drum_machine_->parameters();
        } else {
            prime_drum_machine_parameters_ = parameters;
        }
    }

    void control_prime_drum_machine(std::uint32_t control,
                                    std::uint32_t value) noexcept {
        if (!prime_drum_machine_) return;
        switch (control) {
        case 0U: prime_drum_machine_->set_running(value != 0U); break;
        case 1U: prime_drum_machine_->set_muted(value != 0U); break;
        case 2U: prime_drum_machine_->set_variation(value != 0U); break;
        case 3U:
            if (value != 0U) {
                prime_drum_machine_->trigger_accent();
            } else {
                prime_drum_machine_->release_accent();
            }
            break;
        case 4U: if (value != 0U) prime_drum_machine_->trigger_fill(); break;
        case 5U: prime_drum_machine_->start_with_count_in(); break;
        case 6U:
            if (value != 0U) prime_drum_machine_->next_pattern_press();
            break;
        case 7U:
            if (value == 0U) prime_drum_machine_->next_pattern_release();
            break;
        case 8U:
            if (value != 0U) prime_drum_machine_->request_outro();
            break;
        default: break;
        }
    }

    void configure_euclidean_delay(float step_time_ms, float steps,
                                   float pulses, float rotation,
                                   float feedback, float mix,
                                   float level_db) noexcept {
        auto parameters = euclidean_delay_parameters_;
        const auto bounded_float = [](float value, float fallback,
                                      float minimum, float maximum) noexcept {
            if (!std::isfinite(value)) return fallback;
            return std::clamp(value, minimum, maximum);
        };
        parameters.step_time_ms = bounded_float(
            step_time_ms, parameters.step_time_ms, 10.0F, 2000.0F);
        const auto bounded_integer = [](float value, std::uint8_t fallback,
                                        std::uint8_t minimum,
                                        std::uint8_t maximum) noexcept {
            if (!std::isfinite(value)) return fallback;
            const float bounded = std::clamp(
                value, static_cast<float>(minimum),
                static_cast<float>(maximum));
            return static_cast<std::uint8_t>(std::lround(bounded));
        };
        parameters.steps = bounded_integer(steps, parameters.steps, 1U, 16U);
        parameters.pulses = bounded_integer(
            pulses, parameters.pulses, 0U, parameters.steps);
        parameters.rotation = bounded_integer(
            rotation, parameters.rotation, 0U,
            static_cast<std::uint8_t>(parameters.steps - 1U));
        parameters.feedback = bounded_float(
            feedback, parameters.feedback, 0.0F, 0.85F);
        parameters.mix = bounded_float(mix, parameters.mix, 0.0F, 1.0F);
        parameters.level_db = bounded_float(
            level_db, parameters.level_db, -24.0F, 12.0F);
        euclidean_delay_parameters_ = parameters;
        if (euclidean_delay_) euclidean_delay_->configure(parameters);
    }

    void configure_filtered_delay(float time_ms, float feedback, float mix,
                                  float low_cut_hz, float high_cut_hz,
                                  std::uint32_t time_mode, float tempo_bpm,
                                  std::uint32_t division) noexcept {
        auto* effect = static_cast<tabletfx::FilteredDelay*>(
            effects_[41].effect.get());
        auto parameters = effect->parameters();
        parameters.time_ms = time_ms;
        parameters.feedback = feedback;
        parameters.mix = mix;
        parameters.low_cut_hz = low_cut_hz;
        parameters.high_cut_hz = high_cut_hz;
        parameters.time_mode = time_mode == 1
            ? tabletfx::DelayTimeMode::tempo_sync
            : tabletfx::DelayTimeMode::milliseconds;
        parameters.tempo_bpm = tempo_bpm;
        parameters.division = division <= static_cast<std::uint32_t>(
            tabletfx::DelayDivision::sixty_fourth)
            ? static_cast<tabletfx::DelayDivision>(division)
            : tabletfx::DelayDivision::quarter;
        effect->configure(parameters);
    }

    void configure_sweep_delay(float time_ms, float feedback, float mix,
                               float start_hz, float stop_hz,
                               float resonance_q, float rate_hz,
                               std::uint32_t waveform,
                               float phase_degrees,
                               std::uint32_t filter_type,
                               std::uint32_t rate_mode,
                               float tempo_bpm,
                               std::uint32_t division) noexcept {
        tabletfx::SweepDelayParameters parameters{
            time_ms, feedback, mix, start_hz, stop_hz, resonance_q, rate_hz,
            static_cast<tabletfx::SweepDelayWaveform>(waveform), phase_degrees};
        parameters.filter_type =
            static_cast<tabletfx::SweepDelayFilterType>(filter_type);
        parameters.sweep_rate_mode =
            static_cast<tabletfx::DelayTimeMode>(rate_mode);
        parameters.sweep_tempo_bpm = tempo_bpm;
        parameters.sweep_tempo_division =
            static_cast<tabletfx::DelayDivision>(division);
        static_cast<tabletfx::SweepDelay*>(effects_[42].effect.get())->configure(
            parameters);
    }

    void configure_limiter(float ceiling_db, float release_ms) noexcept {
        output_limiter_.set_ceiling_db(ceiling_db);
        output_limiter_.set_release_ms(release_ms);
    }

    void configure_octave_divider(float input_gain, float voice1_level,
                                  float voice1_pan, float voice2_level,
                                  float voice2_pan, float mix,
                                  float output_level) noexcept {
        tabletfx::effects::OctaveDividerParameters parameters;
        parameters.input_gain = input_gain;
        parameters.voice1_level = voice1_level;
        parameters.voice1_pan = voice1_pan;
        parameters.voice2_level = voice2_level;
        parameters.voice2_pan = voice2_pan;
        parameters.mix = mix;
        parameters.output_level = output_level;
        octave_divider_.configure(parameters);
    }

    void configure_double_take(std::uint32_t doubles, float slop,
                               float sensitivity, float dry_level,
                               float wet_level, std::uint32_t source) noexcept {
        tabletfx::DoubleTakeParameters parameters;
        parameters.doubles = static_cast<std::uint8_t>(doubles);
        parameters.slop = slop;
        parameters.sensitivity = sensitivity;
        parameters.dry_level = dry_level;
        parameters.wet_level = wet_level;
        parameters.source = static_cast<tabletfx::DoubleTakeSource>(source);
        double_take_.set_parameters(parameters);
    }

    void configure_eq5_graphic(float band1_db, float band2_db,
                               float band3_db, float band4_db,
                               float band5_db, float overall_gain_db) noexcept {
        eq5_graphic_.configure(
            {band1_db, band2_db, band3_db, band4_db, band5_db},
            overall_gain_db);
    }

    void configure_xr1_global_eq(const float* values,
                                 std::uint32_t value_count) noexcept {
        if (values == nullptr || value_count != 31U) return;
        tabletfx::XR1GlobalEQParameters parameters = xr1_global_eq_.parameters();
        for (std::size_t band = 0; band < parameters.bands.size(); ++band) {
            const std::size_t offset = band * 6U;
            const auto enum_index = [](float value, std::uint32_t maximum,
                                       std::uint32_t fallback) noexcept {
                if (!std::isfinite(value) || value < 0.0F ||
                    value > static_cast<float>(maximum)) {
                    return fallback;
                }
                return static_cast<std::uint32_t>(std::lround(value));
            };
            auto& destination = parameters.bands[band];
            destination.assign = static_cast<tabletfx::XR1GlobalEQAssign>(
                enum_index(values[offset], 2U, 0U));
            destination.type = static_cast<tabletfx::XR1GlobalEQType>(
                enum_index(values[offset + 1U], 4U, 0U));
            destination.gain_db = values[offset + 2U];
            destination.frequency_hz = values[offset + 3U];
            destination.q = values[offset + 4U];
            destination.bypass = std::isfinite(values[offset + 5U]) &&
                                 values[offset + 5U] >= 0.5F;
        }
        parameters.bypass = std::isfinite(values[30]) && values[30] >= 0.5F;
        xr1_global_eq_.configure(parameters);
    }

    void configure_xr1_global_output_eq(const float* values,
                                        std::uint32_t value_count) noexcept {
        if (values == nullptr || value_count != 31U) return;
        tabletfx::XR1GlobalEQParameters parameters =
            xr1_global_output_eq_.parameters();
        for (std::size_t band = 0; band < parameters.bands.size(); ++band) {
            const std::size_t offset = band * 6U;
            const auto enum_index = [](float value, std::uint32_t maximum,
                                       std::uint32_t fallback) noexcept {
                if (!std::isfinite(value) || value < 0.0F ||
                    value > static_cast<float>(maximum)) {
                    return fallback;
                }
                return static_cast<std::uint32_t>(std::lround(value));
            };
            auto& destination = parameters.bands[band];
            destination.assign = static_cast<tabletfx::XR1GlobalEQAssign>(
                enum_index(values[offset], 2U, 0U));
            destination.type = static_cast<tabletfx::XR1GlobalEQType>(
                enum_index(values[offset + 1U], 4U, 0U));
            destination.gain_db = values[offset + 2U];
            destination.frequency_hz = values[offset + 3U];
            destination.q = values[offset + 4U];
            destination.bypass = std::isfinite(values[offset + 5U]) &&
                                 values[offset + 5U] >= 0.5F;
        }
        parameters.bypass = std::isfinite(values[30]) && values[30] >= 0.5F;
        xr1_global_output_eq_.configure(parameters);
    }

    void configure_stadium_seven_band_peq(
        const float* values, std::uint32_t value_count) noexcept {
        if (values == nullptr || value_count != 42U) return;
        auto parameters = stadium_seven_band_peq_.parameters();
        for (std::size_t band = 0; band < parameters.size(); ++band) {
            const std::size_t offset = band * 6U;
            const float shape_value = values[offset + 1U];
            const auto shape = std::isfinite(shape_value) &&
                                       shape_value >= 0.0F && shape_value <= 2.0F
                                   ? static_cast<tabletfx::SevenBandEQShape>(
                                         std::lround(shape_value))
                                   : tabletfx::SevenBandEQShape::Peaking;
            parameters[band].enabled = std::isfinite(values[offset]) &&
                                       values[offset] >= 0.5F;
            parameters[band].shape = shape;
            parameters[band].frequency_hz = values[offset + 2U];
            parameters[band].gain_db = values[offset + 3U];
            parameters[band].q = values[offset + 4U];
            parameters[band].slope_db_per_octave = values[offset + 5U];
        }
        stadium_seven_band_peq_.configure(parameters);
    }

    void configure_optical_tremolo(
        std::uint32_t variant, float rate_hz, float depth,
        std::uint32_t lfo, std::uint32_t tempo_sync, float tempo_bpm,
        float beats_per_cycle, float duty_cycle_percent, float shape_percent,
        float phase_degrees, float start_phase_degrees,
        std::uint32_t trigger_enabled, float trigger_threshold_dbfs,
        float ducking_percent, float mix, float level_db,
        float balance_percent, std::uint32_t bypass_mode) noexcept {
        tabletfx::OpticalTremoloParameters parameters;
        parameters.variant = variant <= static_cast<std::uint32_t>(
            tabletfx::OpticalTremoloVariant::Neon)
            ? static_cast<tabletfx::OpticalTremoloVariant>(variant)
            : static_cast<tabletfx::OpticalTremoloVariant>(255U);
        parameters.rate_hz = rate_hz;
        parameters.depth = depth;
        parameters.lfo = lfo <= static_cast<std::uint32_t>(
            tabletfx::OpticalTremoloWaveform::Astable)
            ? static_cast<tabletfx::OpticalTremoloWaveform>(lfo)
            : static_cast<tabletfx::OpticalTremoloWaveform>(255U);
        parameters.tempo_sync = tempo_sync != 0U;
        parameters.tempo_bpm = tempo_bpm;
        parameters.beats_per_cycle = beats_per_cycle;
        parameters.duty_cycle_percent = duty_cycle_percent;
        parameters.shape_percent = shape_percent;
        parameters.phase_degrees = phase_degrees;
        parameters.start_phase_degrees = start_phase_degrees;
        parameters.trigger_enabled = trigger_enabled != 0U;
        parameters.trigger_threshold_dbfs = trigger_threshold_dbfs;
        parameters.ducking_percent = ducking_percent;
        parameters.mix = mix;
        parameters.level_db = level_db;
        parameters.balance_percent = balance_percent;
        optical_tremolo_->set_parameters(parameters);
        optical_tremolo_mute_bypass_ = bypass_mode != 0U;
    }

    void configure_fractal_bias_trem(
        float rate_hz, float depth, std::uint32_t waveform,
        std::uint32_t tempo_sync, float tempo_bpm, float beats_per_cycle,
        std::uint32_t trigger_sync, float trigger_threshold_db,
        float ducking, float bias_drive, float mix, float level_db,
        float balance, std::uint32_t bypass) noexcept {
        tabletfx::BiasTremParameters parameters;
        parameters.rate_hz = rate_hz;
        parameters.depth = depth;
        parameters.waveform = waveform <= static_cast<std::uint32_t>(
            tabletfx::BiasTremWaveform::SampleHold)
            ? static_cast<tabletfx::BiasTremWaveform>(waveform)
            : static_cast<tabletfx::BiasTremWaveform>(255U);
        parameters.tempo_sync = tempo_sync != 0U;
        parameters.tempo_bpm = tempo_bpm;
        parameters.beats_per_cycle = beats_per_cycle;
        parameters.trigger_sync = trigger_sync != 0U;
        parameters.trigger_threshold_db = trigger_threshold_db;
        parameters.ducking = ducking;
        parameters.bias_drive = bias_drive;
        parameters.mix = mix;
        parameters.level_db = level_db;
        parameters.balance = balance;
        parameters.bypass = bypass != 0U;
        fractal_bias_trem_.set_parameters(parameters);
    }

    void configure_vibratone(float drive, float tone, float level_db,
                             float fast_speed_hz, float slow_speed_hz,
                             std::uint32_t speed_fast, float ramp_ms,
                             float sensitivity,
                             std::uint32_t dynamics_switch) noexcept {
        tabletfx::VibratoneParameters parameters;
        parameters.drive = drive;
        parameters.tone = tone;
        parameters.level_db = level_db;
        parameters.fast_speed_hz = fast_speed_hz;
        parameters.slow_speed_hz = slow_speed_hz;
        parameters.speed_fast = speed_fast != 0U;
        parameters.ramp_ms = ramp_ms;
        parameters.sensitivity = sensitivity;
        parameters.dynamics_switch = dynamics_switch != 0U;
        vibratone_.set_parameters(parameters);
    }

    [[nodiscard]] std::uint32_t memory_bytes() const noexcept {
        std::size_t bytes = sizeof(*this) + effects_.capacity() * sizeof(EffectEntry);
        bytes += input_.capacity() * sizeof(float) + dry_.capacity() * sizeof(float);
        bytes += work_.capacity() * sizeof(float) + output_.capacity() * sizeof(float);
        bytes += compressor_external_detector_.capacity() * sizeof(float);
        bytes += output_gain_.memory_bytes();
        bytes += output_limiter_.memory_bytes();
        bytes += output_dsp_memory_bytes();
        bytes += fender_memory_delay_->memory_bytes();
        bytes += tone_master_small_hall_->memory_bytes();
        bytes += tone_master_modulated_large_hall_->memory_bytes();
        bytes += pitch_ring_mod_->memory_bytes();
        bytes += resonator_->memory_bytes();
        if (ladder_filter_) bytes += ladder_filter_->memory_bytes();
        if (stereo_harmonic_tremolo_) {
            bytes += stereo_harmonic_tremolo_->memory_bytes();
        }
        if (ratchet_) bytes += ratchet_->memory_bytes();
        if (nonlinear_reverb_) bytes += nonlinear_reverb_->memory_bytes();
        if (heliosphere_delay_) bytes += heliosphere_delay_->memory_bytes();
        if (dynamic_bloom_) bytes += dynamic_bloom_->memory_bytes();
        if (crystal_echoes_) bytes += crystal_echoes_->memory_bytes();
        if (crisscross_delay_) bytes += crisscross_delay_->memory_bytes();
        if (tesselator_delay_) bytes += tesselator_delay_->memory_bytes();
        if (acoustic_simulator_) bytes += acoustic_simulator_->memory_bytes();
        if (bass_attack_softener_) {
            bytes += bass_attack_softener_->memory_bytes();
        }
        if (porta_box424_) bytes += porta_box424_->memory_bytes();
        if (prime_eleven_reverb_) bytes += prime_eleven_reverb_->memory_bytes();
        if (prime_bbd_delay_) bytes += prime_bbd_delay_->memory_bytes();
        if (feedbacker_) bytes += feedbacker_->memory_bytes();
        if (shimmer_verb_) bytes += shimmer_verb_->memory_bytes();
        if (xr1_wow_flutter_) bytes += xr1_wow_flutter_->memory_bytes();
        if (mice_distortion_) bytes += mice_distortion_->memory_bytes();
        if (twelve_string_doubler_) {
            bytes += twelve_string_doubler_->memory_bytes();
        }
        if (audio_driven_synth_) {
            bytes += audio_driven_synth_->memory_bytes();
        }
        if (tone_master_tube_bias_tremolo_) {
            bytes += tone_master_tube_bias_tremolo_->memory_bytes();
        }
        if (spectral_reverb_) bytes += spectral_reverb_->memory_bytes();
        if (chamber_reverb_) bytes += chamber_reverb_->memory_bytes();
        if (greer_lightspeed_) bytes += greer_lightspeed_->memory_bytes();
        if (grunt_boost_) bytes += grunt_boost_->memory_bytes();
        if (treble_booster_) bytes += treble_booster_->memory_bytes();
        if (dattorro_reverb_) bytes += dattorro_reverb_->memory_bytes();
        if (three_band_drive_) bytes += three_band_drive_->memory_bytes();
        if (reel_distorted_) bytes += reel_distorted_->memory_bytes();
        if (gate_expander_) bytes += gate_expander_->memory_bytes();
        if (adaptive_noise_reducer_) {
            bytes += adaptive_noise_reducer_->memory_bytes();
        }
        if (reverse_reverb_) bytes += reverse_reverb_->memory_bytes();
        if (barber_pole_phaser_) bytes += barber_pole_phaser_->memory_bytes();
        if (fractal_custom_shifter_) bytes += fractal_custom_shifter_->memory_bytes();
        bytes += studio_pan_delay_->memory_bytes();
        bytes += essex_vibe_->memory_bytes();
        if (euclidean_delay_) bytes += euclidean_delay_->memory_bytes();
        if (prime_drum_machine_) bytes += prime_drum_machine_->memory_bytes();
        bytes += fast_hard_gate_->memory_bytes();
        if (plex_verb_) bytes += plex_verb_->memory_bytes();
        bytes += stereo_filter_->memory_bytes();
        bytes += step_tremolo_->memory_bytes();
        bytes += deluxe_looper_->memory_bytes();
        bytes += chromatic_pitch_delay_->memory_bytes();
        bytes += cabinet_ir_.memory_bytes();
        bytes += octave_divider_.memory_bytes();
        bytes += double_take_.memory_bytes();
        bytes += eq5_graphic_.memory_bytes();
        bytes += xr1_global_eq_.memory_bytes();
        bytes += xr1_global_output_eq_.memory_bytes();
        bytes += prime_rig_width_.memory_bytes();
        bytes += stadium_seven_band_peq_.memory_bytes();
        bytes += optical_tremolo_->memory_bytes();
        bytes += fractal_bias_trem_.memory_bytes();
        bytes += vibratone_.memory_bytes();
        bytes += uni_verse_vibe_.memory_bytes();
        bytes += four_osc_generator_.memory_bytes();
        bytes += poly_detune_.memory_bytes();
        bytes += pedal_detune_.memory_bytes();
        if (fractal_chromatic_pitch_) {
            bytes += fractal_chromatic_pitch_->memory_bytes();
        }
        if (fractal_diatonic_harmonizer_) {
            bytes += fractal_diatonic_harmonizer_->memory_bytes();
        }
        for (const EffectEntry& entry : effects_) {
            bytes += entry.effect->memory_bytes();
        }
        for (const NamSlot& slot : nam_slots_) {
            if (slot.model != nullptr) bytes += slot.model->memory_bytes();
        }
        return bytes > std::numeric_limits<std::uint32_t>::max()
                   ? std::numeric_limits<std::uint32_t>::max()
                   : static_cast<std::uint32_t>(bytes);
    }

    [[nodiscard]] std::uint32_t effect_memory_bytes(std::uint32_t index) const noexcept {
        if (index == effects_.size()) {
            return static_cast<std::uint32_t>(output_gain_.memory_bytes());
        }
        if (index == effects_.size() + 1) {
            return static_cast<std::uint32_t>(output_limiter_.memory_bytes());
        }
        if (index == 96U) {
            const std::size_t bytes = stereo_filter_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 97U) {
            const std::size_t bytes = step_tremolo_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 98U) {
            const std::size_t bytes = deluxe_looper_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 99U) {
            const std::size_t bytes = chromatic_pitch_delay_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 100U) {
            const std::size_t bytes = cabinet_ir_.memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 101U) {
            return static_cast<std::uint32_t>(octave_divider_.memory_bytes());
        }
        if (index == 102U) {
            const std::size_t bytes = double_take_.memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 103U) {
            return static_cast<std::uint32_t>(eq5_graphic_.memory_bytes());
        }
        if (index == 104U) {
            return static_cast<std::uint32_t>(optical_tremolo_->memory_bytes());
        }
        if (index == 105U) {
            return static_cast<std::uint32_t>(fractal_bias_trem_.memory_bytes());
        }
        if (index == 106U) {
            const std::size_t bytes = vibratone_.memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 107U) {
            const std::size_t bytes = uni_verse_vibe_.memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 108U) {
            const std::size_t bytes = four_osc_generator_.memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 109U) {
            const std::size_t bytes = poly_detune_.memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 110U) {
            const std::size_t bytes = pedal_detune_.memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 111U) {
            const std::size_t bytes = mutant_filter_.memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 112U) {
            if (!fractal_chromatic_pitch_) return 0;
            const std::size_t bytes = fractal_chromatic_pitch_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 113U) {
            const std::size_t bytes = xr1_global_eq_.memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 114U) {
            return static_cast<std::uint32_t>(
                stadium_seven_band_peq_.memory_bytes());
        }
        if (index == 115U) {
            if (!fractal_diatonic_harmonizer_) return 0;
            const std::size_t bytes = fractal_diatonic_harmonizer_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 116U) {
            const std::size_t bytes = tone_master_pro_3d_chorus_.memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 117U) {
            const std::size_t bytes = fractal_surround_delay_.memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 118U) {
            const std::size_t bytes = fender_memory_delay_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 119U) {
            const std::size_t bytes = tone_master_small_hall_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 120U) {
            const std::size_t bytes =
                tone_master_modulated_large_hall_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 121U) {
            return static_cast<std::uint32_t>(pitch_ring_mod_->memory_bytes());
        }
        if (index == 122U) {
            const std::size_t bytes = resonator_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 123U) {
            const std::size_t bytes = studio_pan_delay_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 124U) {
            const std::size_t bytes = essex_vibe_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 125U) {
            if (!euclidean_delay_) return 0U;
            const std::size_t bytes = euclidean_delay_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 126U) {
            if (!synth_texture_reverb_) return 0U;
            const std::size_t bytes = synth_texture_reverb_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 127U) {
            if (!prime_drum_machine_) return 0U;
            const std::size_t bytes = prime_drum_machine_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 128U) {
            const std::size_t bytes = fast_hard_gate_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 129U && plex_verb_) {
            const std::size_t bytes = plex_verb_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 130U && muff_fuzz_) {
            const std::size_t bytes = muff_fuzz_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 131U && glooper_) {
            const std::size_t bytes = glooper_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 132U && ladder_filter_) {
            const std::size_t bytes = ladder_filter_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 133U && stereo_harmonic_tremolo_) {
            const std::size_t bytes =
                stereo_harmonic_tremolo_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 134U && ratchet_) {
            const std::size_t bytes = ratchet_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 135U && nonlinear_reverb_) {
            const std::size_t bytes = nonlinear_reverb_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 136U && heliosphere_delay_) {
            const std::size_t bytes = heliosphere_delay_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                        ? std::numeric_limits<std::uint32_t>::max()
                        : static_cast<std::uint32_t>(bytes);
        }
        if (index == 137U && dynamic_bloom_) {
            const std::size_t bytes = dynamic_bloom_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                        ? std::numeric_limits<std::uint32_t>::max()
                        : static_cast<std::uint32_t>(bytes);
        }
        if (index == 138U && crystal_echoes_) {
            const std::size_t bytes = crystal_echoes_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                         ? std::numeric_limits<std::uint32_t>::max()
                         : static_cast<std::uint32_t>(bytes);
        }
        if (index == 139U && crisscross_delay_) {
            const std::size_t bytes = crisscross_delay_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                         ? std::numeric_limits<std::uint32_t>::max()
                         : static_cast<std::uint32_t>(bytes);
        }
        if (index == 140U && tesselator_delay_) {
            const std::size_t bytes = tesselator_delay_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                         ? std::numeric_limits<std::uint32_t>::max()
                         : static_cast<std::uint32_t>(bytes);
        }
        if (index == 141U && acoustic_simulator_) {
            const std::size_t bytes = acoustic_simulator_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                         ? std::numeric_limits<std::uint32_t>::max()
                         : static_cast<std::uint32_t>(bytes);
        }
        if (index == kBassAttackSoftenerIndex && bass_attack_softener_) {
            const std::size_t bytes = bass_attack_softener_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == kPickBurstIndex && pick_burst_) {
            const std::size_t bytes = pick_burst_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 142U && porta_box424_) {
            const std::size_t bytes = porta_box424_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                         ? std::numeric_limits<std::uint32_t>::max()
                         : static_cast<std::uint32_t>(bytes);
        }
        if (index == 143U && prime_eleven_reverb_) {
            const std::size_t bytes = prime_eleven_reverb_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                         ? std::numeric_limits<std::uint32_t>::max()
                         : static_cast<std::uint32_t>(bytes);
        }
        if (index == 144U && reverse_reverb_) {
            const std::size_t bytes = reverse_reverb_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                         ? std::numeric_limits<std::uint32_t>::max()
                         : static_cast<std::uint32_t>(bytes);
        }
        if (index == 145U && barber_pole_phaser_) {
            const std::size_t bytes = barber_pole_phaser_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                         ? std::numeric_limits<std::uint32_t>::max()
                         : static_cast<std::uint32_t>(bytes);
        }
        if (index == 146U && fractal_custom_shifter_) {
            const std::size_t bytes = fractal_custom_shifter_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                         ? std::numeric_limits<std::uint32_t>::max()
                         : static_cast<std::uint32_t>(bytes);
        }
        if (index == 147U && prime_bbd_delay_) {
            const std::size_t bytes = prime_bbd_delay_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                         ? std::numeric_limits<std::uint32_t>::max()
                         : static_cast<std::uint32_t>(bytes);
        }
        if (index == 148U && feedbacker_) {
            const std::size_t bytes = feedbacker_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                         ? std::numeric_limits<std::uint32_t>::max()
                         : static_cast<std::uint32_t>(bytes);
        }
        if (index == 149U && shimmer_verb_) {
            const std::size_t bytes = shimmer_verb_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                          ? std::numeric_limits<std::uint32_t>::max()
                          : static_cast<std::uint32_t>(bytes);
        }
        if (index == 150U && xr1_wow_flutter_) {
            const std::size_t bytes = xr1_wow_flutter_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                          ? std::numeric_limits<std::uint32_t>::max()
                          : static_cast<std::uint32_t>(bytes);
        }
        if (index == 151U && mice_distortion_) {
            const std::size_t bytes = mice_distortion_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                          ? std::numeric_limits<std::uint32_t>::max()
                          : static_cast<std::uint32_t>(bytes);
        }
        if (index == 152U && twelve_string_doubler_) {
            const std::size_t bytes = twelve_string_doubler_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                          ? std::numeric_limits<std::uint32_t>::max()
                          : static_cast<std::uint32_t>(bytes);
        }
        if (index == 153U && audio_driven_synth_) {
            const std::size_t bytes = audio_driven_synth_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                          ? std::numeric_limits<std::uint32_t>::max()
                          : static_cast<std::uint32_t>(bytes);
        }
        if (index == 154U && tone_master_tube_bias_tremolo_) {
            const std::size_t bytes =
                tone_master_tube_bias_tremolo_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                          ? std::numeric_limits<std::uint32_t>::max()
                          : static_cast<std::uint32_t>(bytes);
        }
        if (index == 155U && spectral_reverb_) {
            const std::size_t bytes = spectral_reverb_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 156U && chamber_reverb_) {
            const std::size_t bytes = chamber_reverb_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 157U && greer_lightspeed_) {
            const std::size_t bytes = greer_lightspeed_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 158U && gate_expander_) {
            const std::size_t bytes = gate_expander_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 159U && adaptive_noise_reducer_) {
            const std::size_t bytes = adaptive_noise_reducer_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 160U && grunt_boost_) {
            const std::size_t bytes = grunt_boost_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == 161U && treble_booster_) {
            const std::size_t bytes = treble_booster_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                          ? std::numeric_limits<std::uint32_t>::max()
                          : static_cast<std::uint32_t>(bytes);
        }
        if (index == kDattorroReverbIndex && dattorro_reverb_) {
            const std::size_t bytes = dattorro_reverb_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                          ? std::numeric_limits<std::uint32_t>::max()
                          : static_cast<std::uint32_t>(bytes);
        }
        if (index == kThreeBandDriveIndex && three_band_drive_) {
            const std::size_t bytes = three_band_drive_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == kReelDistortedIndex && reel_distorted_) {
            const std::size_t bytes = reel_distorted_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index == kBritViceroyIndex && brit_viceroy_) {
            const std::size_t bytes = brit_viceroy_->memory_bytes();
            return bytes > std::numeric_limits<std::uint32_t>::max()
                       ? std::numeric_limits<std::uint32_t>::max()
                       : static_cast<std::uint32_t>(bytes);
        }
        if (index >= effects_.size()) {
            return 0;
        }
        const std::size_t bytes = effects_[index].effect->memory_bytes();
        return bytes > std::numeric_limits<std::uint32_t>::max()
                   ? std::numeric_limits<std::uint32_t>::max()
                   : static_cast<std::uint32_t>(bytes);
    }

private:
    [[nodiscard]] bool phase_inverted(std::uint32_t index) const noexcept {
        const std::size_t word = static_cast<std::size_t>(index / 64U);
        const std::uint64_t bit = std::uint64_t{1} << (index % 64U);
        return (phase_invert_flags_[word] & bit) != 0U;
    }

    [[nodiscard]] bool stage_enabled(std::uint32_t index) const noexcept {
        if (index < effects_.size()) return effects_[index].enabled;
        if (index == effects_.size()) return output_gain_enabled_;
        if (index == effects_.size() + 1U) return output_limiter_enabled_;
        switch (index) {
        case 96U: return stereo_filter_enabled_;
        case 97U: return step_tremolo_enabled_;
        case 98U: return deluxe_looper_enabled_;
        case 99U: return chromatic_pitch_delay_enabled_;
        case 100U: return cabinet_ir_enabled_;
        case 101U: return octave_divider_enabled_;
        case 102U: return double_take_enabled_;
        case 103U: return eq5_graphic_enabled_;
        case 104U: return optical_tremolo_enabled_;
        case 105U: return fractal_bias_trem_enabled_;
        case 106U: return vibratone_enabled_;
        case 107U: return uni_verse_vibe_enabled_;
        case 108U: return four_osc_generator_enabled_;
        case 109U: return poly_detune_enabled_;
        case 110U: return pedal_detune_enabled_;
        case 111U: return mutant_filter_enabled_;
        case 112U: return fractal_chromatic_pitch_enabled_;
        case 113U: return xr1_global_eq_enabled_;
        case 114U: return stadium_seven_band_peq_enabled_;
        case 115U: return fractal_diatonic_harmonizer_enabled_;
        case 116U: return tone_master_pro_3d_chorus_enabled_;
        case 117U: return fractal_surround_delay_enabled_;
        case 118U: return fender_memory_delay_enabled_;
        case 119U: return tone_master_small_hall_enabled_;
        case 120U: return tone_master_modulated_large_hall_enabled_;
        case 121U: return pitch_ring_mod_enabled_;
        case 122U: return resonator_enabled_;
        case 123U: return studio_pan_delay_enabled_;
        case 124U: return essex_vibe_enabled_;
        case 125U: return euclidean_delay_enabled_ && euclidean_delay_ != nullptr;
        case 126U: return synth_texture_reverb_enabled_ && synth_texture_reverb_ != nullptr;
        case 127U: return prime_drum_machine_enabled_ && prime_drum_machine_ != nullptr;
        case 128U: return fast_hard_gate_enabled_;
        case 129U: return plex_verb_enabled_ && plex_verb_ != nullptr;
        case 130U: return muff_fuzz_enabled_ && muff_fuzz_ != nullptr;
        case 131U: return glooper_enabled_ && glooper_ != nullptr;
        case 132U: return ladder_filter_enabled_ && ladder_filter_ != nullptr;
        case 133U: return stereo_harmonic_tremolo_enabled_ &&
                          stereo_harmonic_tremolo_ != nullptr;
        case 134U: return ratchet_ != nullptr && ratchet_->enabled();
        case 135U: return nonlinear_reverb_enabled_ && nonlinear_reverb_ != nullptr;
        case 136U: return heliosphere_delay_enabled_ && heliosphere_delay_ != nullptr;
        case 137U: return dynamic_bloom_enabled_ && dynamic_bloom_ != nullptr;
        case 138U: return crystal_echoes_enabled_ && crystal_echoes_ != nullptr;
        case 139U: return crisscross_delay_enabled_ && crisscross_delay_ != nullptr;
        case 140U: return tesselator_delay_ != nullptr && tesselator_delay_->enabled();
        case 141U: return acoustic_simulator_ != nullptr && acoustic_simulator_enabled_;
        case 142U: return porta_box424_ != nullptr && porta_box424_enabled_;
        case 143U: return prime_eleven_reverb_ != nullptr && prime_eleven_reverb_enabled_;
        case 144U: return reverse_reverb_ != nullptr && reverse_reverb_enabled_;
        case 145U: return barber_pole_phaser_ != nullptr && barber_pole_phaser_enabled_;
        case 146U: return fractal_custom_shifter_ != nullptr &&
                          fractal_custom_shifter_enabled_;
        case 147U: return prime_bbd_delay_ != nullptr && prime_bbd_delay_enabled_;
        case 148U: return feedbacker_ != nullptr && feedbacker_enabled_;
        case 149U: return shimmer_verb_ != nullptr && shimmer_verb_enabled_;
        case 150U: return xr1_wow_flutter_ != nullptr && xr1_wow_flutter_enabled_;
        case 151U: return mice_distortion_ != nullptr && mice_distortion_enabled_;
        case 152U: return twelve_string_doubler_ != nullptr &&
                          twelve_string_doubler_enabled_;
        case 153U: return audio_driven_synth_ != nullptr &&
                          audio_driven_synth_enabled_;
        case 154U: return tone_master_tube_bias_tremolo_ != nullptr &&
                          tone_master_tube_bias_tremolo_enabled_;
        case 155U: return spectral_reverb_ != nullptr && spectral_reverb_enabled_;
        case 156U: return chamber_reverb_ != nullptr && chamber_reverb_enabled_;
        case 157U: return greer_lightspeed_ != nullptr && greer_lightspeed_enabled_;
        case 158U: return gate_expander_ != nullptr && gate_expander_enabled_;
        case 159U: return adaptive_noise_reducer_ != nullptr &&
                          adaptive_noise_reducer_enabled_;
        case 160U: return grunt_boost_ != nullptr && grunt_boost_enabled_;
        case 161U: return treble_booster_ != nullptr && treble_booster_enabled_;
        case kDattorroReverbIndex:
            return dattorro_reverb_ != nullptr && dattorro_reverb_enabled_;
        case kThreeBandDriveIndex:
            return three_band_drive_ != nullptr && three_band_drive_enabled_;
        case kReelDistortedIndex:
            return reel_distorted_ != nullptr && reel_distorted_enabled_;
        case kBritViceroyIndex:
            return brit_viceroy_ != nullptr && brit_viceroy_enabled_;
        case kBassAttackSoftenerIndex:
            return bass_attack_softener_ != nullptr &&
                   bass_attack_softener_enabled_;
        case kPickBurstIndex:
            return pick_burst_ != nullptr && pick_burst_enabled_;
        default: return false;
        }
    }

public:
    void configure_glooper(const float* values) noexcept {
        if (values == nullptr) return;
        std::copy_n(values, glooper_parameters_.size(),
                    glooper_parameters_.data());
        if (!glooper_) return;
        for (std::size_t lane = 0U;
             lane < tabletfx::effects::Glooper::kLaneCount; ++lane) {
            const std::size_t offset = lane * 5U;
            glooper_->set_time_seconds(lane, values[10U + lane]);
            glooper_->set_playback_rate(lane, values[offset]);
            glooper_->set_level(lane, values[offset + 1U]);
            glooper_->set_reverse(lane, values[offset + 2U] != 0.0F);
            glooper_->set_frozen(lane, values[offset + 3U] != 0.0F);
            glooper_->set_overdub(lane, values[offset + 4U] != 0.0F);
        }
        glooper_->set_pitch_shift_semitones(values[12U]);
    }

    void configure_ladder_filter(const float* values) noexcept {
        if (values == nullptr) return;
        std::copy_n(values, ladder_filter_parameters_.size(),
                    ladder_filter_parameters_.data());
        auto choice = [](float value, int maximum) noexcept {
            if (!std::isfinite(value)) return 0;
            return static_cast<int>(std::lround(
                std::clamp(value, 0.0F, static_cast<float>(maximum))));
        };
        tabletfx::LadderFilterParameters parameters;
        parameters.mode = choice(values[0], 1) == 0
                              ? tabletfx::LadderFilterMode::LowPass
                              : tabletfx::LadderFilterMode::BandPass;
        parameters.order = choice(values[1], 1) == 0
                               ? tabletfx::LadderFilterOrder::TwoPole
                               : tabletfx::LadderFilterOrder::FourPole;
        parameters.cutoff_control = static_cast<tabletfx::LadderCutoffControl>(
            choice(values[2], 2));
        parameters.lfo_waveform = static_cast<tabletfx::LadderLfoWaveform>(
            choice(values[3], 2));
        parameters.cutoff_hz = values[4];
        parameters.start_frequency_hz = values[5];
        parameters.stop_frequency_hz = values[6];
        parameters.resonance = values[7];
        parameters.drive_db = values[8];
        parameters.bass_compensation = values[9];
        parameters.mix = values[10];
        parameters.lfo_rate_hz = values[11];
        parameters.lfo_phase = values[12];
        parameters.lfo_duty_percent = values[13];
        parameters.touch_sensitivity = values[14];
        parameters.touch_attack_ms = values[15];
        parameters.touch_release_ms = values[16];
        parameters.touch_emphasis = values[17];
        parameters.sweep_shape = values[18];
        parameters.smoothing_ms = values[19];
        ladder_filter_current_parameters_ = parameters;
        if (ladder_filter_) {
            ladder_filter_->configure(
                static_cast<float>(sample_rate_), parameters);
        }
    }

    void configure_stereo_harmonic_tremolo(const float* values) noexcept {
        if (values == nullptr) return;
        std::copy_n(values, stereo_harmonic_tremolo_parameters_.size(),
                    stereo_harmonic_tremolo_parameters_.data());
        if (!stereo_harmonic_tremolo_) return;
        stereo_harmonic_tremolo_->set_smoothing_ms(values[5]);
        stereo_harmonic_tremolo_->set_rate_hz(values[0]);
        stereo_harmonic_tremolo_->set_depth(values[1]);
        stereo_harmonic_tremolo_->set_crossover_hz(values[2]);
        stereo_harmonic_tremolo_->set_stereo_width(values[3]);
        stereo_harmonic_tremolo_->set_mix(values[4]);
    }

    void configure_ratchet(const float* values) noexcept {
        if (values == nullptr) return;
        std::copy_n(values, ratchet_parameters_.size(), ratchet_parameters_.data());
        if (!ratchet_) return;
        // The time setter re-arms capture. Level and mode edits must keep the loop.
        if (values[0] != ratchet_->parameters().time_seconds &&
            !ratchet_->set_time_seconds(values[0])) return;
        ratchet_->set_fx_level(values[1]);
        ratchet_->set_level(values[2]);
        const float operation = std::isfinite(values[3])
                                    ? std::round(values[3])
                                    : 0.0F;
        ratchet_->set_operation(static_cast<tabletfx::effects::RatchetOperation>(
            std::clamp(operation, 0.0F, 2.0F)));
    }

    void configure_nonlinear_reverb(const float* values) noexcept {
        if (values == nullptr) return;
        std::copy_n(values, nonlinear_reverb_parameters_.size(),
                    nonlinear_reverb_parameters_.data());
        if (!nonlinear_reverb_) return;
        tabletfx::effects::NonlinearReverbParameters parameters;
        parameters.decay_seconds = values[0];
        parameters.predelay_ms = values[1];
        const float shape = std::isfinite(values[2])
                                ? std::round(values[2])
                                : 3.0F;
        parameters.shape = static_cast<
            tabletfx::effects::NonlinearReverbShape>(
                std::clamp(shape, 0.0F, 7.0F));
        parameters.late_dry = values[3];
        parameters.mix = values[4];
        parameters.level_db = values[5];
        parameters.diffusion = values[6];
        parameters.low_cut_hz = values[7];
        parameters.high_cut_hz = values[8];
        parameters.mod = values[9];
        parameters.rate_hz = values[10];
        parameters.spread = values[11];
        parameters.trails = values[12] != 0.0F;
        nonlinear_reverb_->configure(parameters);
    }

    void configure_heliosphere_delay(const float* values) noexcept {
        if (values == nullptr) return;
        std::copy_n(values, heliosphere_delay_parameters_.size(),
                    heliosphere_delay_parameters_.data());
        if (!heliosphere_delay_) return;
        tabletfx::effects::HeliosphereDelayParameters parameters;
        parameters.time_ms = values[0];
        parameters.feedback = values[1];
        parameters.rate_hz = values[2];
        parameters.depth_ms = values[3];
        parameters.mix = values[4];
        parameters.level_db = values[5];
        parameters.scale = values[6];
        parameters.reverb_mix = values[7];
        parameters.reverb_decay_seconds = values[8];
        parameters.headroom_db = values[9];
        parameters.trails = values[10] != 0.0F;
        heliosphere_delay_->configure(parameters);
    }

    void configure_dynamic_bloom(const float* values) noexcept {
        if (values == nullptr) return;
        std::copy_n(values, dynamic_bloom_parameters_.size(),
                    dynamic_bloom_parameters_.data());
        if (!dynamic_bloom_) return;
        tabletfx::effects::DynamicBloomParameters parameters;
        parameters.decay_seconds = values[0];
        parameters.infinite_decay = values[1] != 0.0F;
        parameters.rise_time = static_cast<tabletfx::effects::DynamicBloomRiseTime>(
            std::clamp(static_cast<int>(values[2]), 0, 2));
        parameters.duck_amount = values[3];
        parameters.duck_threshold_db = values[4];
        parameters.duck_attack_ms = values[5];
        parameters.duck_release_ms = values[6];
        parameters.predelay_ms = values[7];
        parameters.damping_hz = values[8];
        parameters.mot_rate_hz = values[9];
        parameters.low_freq_hz = values[10];
        parameters.low_gain_db = values[11];
        parameters.low_cut_hz = values[12];
        parameters.high_cut_hz = values[13];
        parameters.diffusion = values[14];
        parameters.mix = values[15];
        parameters.level_db = values[16];
        parameters.trails = values[17] != 0.0F;
        dynamic_bloom_->configure(parameters);
    }

    void configure_crystal_echoes(const float* values) noexcept {
        if (values == nullptr) return;
        std::copy_n(values, crystal_echoes_parameters_.size(),
                    crystal_echoes_parameters_.data());
        if (!crystal_echoes_) return;
        tabletfx::CrystalEchoesParameters parameters;
        parameters.shift_semitones = {values[0], values[1]};
        parameters.detune_cents = {values[2], values[3]};
        parameters.delay_ms = {values[4], values[5]};
        parameters.splice_time_ms = {values[6], values[7]};
        parameters.delay_beats = {values[8], values[9]};
        parameters.splice_beats = {values[10], values[11]};
        parameters.feedback = {values[12], values[13]};
        parameters.voice_level = {values[14], values[15]};
        parameters.pan = {values[16], values[17]};
        parameters.delay_tempo_sync = {values[18] != 0.0F,
                                        values[19] != 0.0F};
        parameters.splice_tempo_sync = {values[20] != 0.0F,
                                        values[21] != 0.0F};
        parameters.tempo_bpm = values[22];
        parameters.crossfade_time_ms = values[23];
        parameters.diffusion = values[24];
        parameters.diffusion_time_ms = values[25];
        parameters.mix = values[26];
        parameters.output_level = values[27];
        parameters.feedback_mode = static_cast<tabletfx::CrystalFeedbackMode>(
            std::clamp(static_cast<int>(values[28]), 0, 2));
        parameters.direction = static_cast<tabletfx::CrystalDirection>(
            std::clamp(static_cast<int>(values[29]), 0, 1));
        crystal_echoes_->set_parameters(parameters);
    }

    void configure_crisscross_delay(const float* values) noexcept {
        if (values == nullptr) return;
        std::copy_n(values, crisscross_delay_parameters_.size(),
                    crisscross_delay_parameters_.data());
        if (!crisscross_delay_) return;
        tabletfx::CrisscrossDelayParameters parameters;
        parameters.time_a_ms = values[0];
        parameters.time_b_ms = values[1];
        parameters.feedback_a = values[2];
        parameters.feedback_b = values[3];
        parameters.pan_a = values[4];
        parameters.pan_b = values[5];
        parameters.crossfeed = values[6];
        parameters.headroom_db = values[7];
        parameters.mod_rate_hz = values[8];
        parameters.mod_depth_ms = values[9];
        parameters.shape = static_cast<tabletfx::CrisscrossWaveform>(
            std::clamp(static_cast<int>(values[10]), 0, 1));
        parameters.phase_degrees = values[11];
        parameters.bit_depth = static_cast<std::uint8_t>(
            std::clamp(static_cast<int>(values[12]), 4, 24));
        parameters.sample_rate_hz = values[13];
        parameters.low_cut_hz = values[14];
        parameters.high_cut_hz = values[15];
        parameters.level_db = values[16];
        parameters.mix_percent = values[17];
        parameters.trails = values[18] != 0.0F;
        crisscross_delay_->set_parameters(parameters);
    }

    void configure_acoustic_simulator(const float* values) noexcept {
        if (values == nullptr) return;
        std::copy_n(values, acoustic_simulator_parameters_.size(),
                    acoustic_simulator_parameters_.data());
        if (!acoustic_simulator_) return;

        tabletfx::AcousticSimulatorParameters parameters;
        const float character = std::isfinite(values[0])
                                    ? std::clamp(values[0], 0.0F, 3.0F)
                                    : 0.0F;
        parameters.character = static_cast<tabletfx::AcousticCharacter>(
            static_cast<std::uint8_t>(character));
        parameters.body_db = values[1];
        parameters.hollow_db = values[2];
        parameters.attack_db = values[3];
        parameters.mix = values[4];
        parameters.level_db = values[5];
        parameters.smoothing_ms = values[6];
        acoustic_simulator_->set_parameters(parameters);
    }

    void configure_bass_attack_softener(const float* values) noexcept {
        if (values == nullptr) return;
        std::copy_n(values, bass_attack_softener_parameters_.size(),
                    bass_attack_softener_parameters_.data());
        if (!bass_attack_softener_) return;

        tabletfx::BassAttackSoftenerParameters parameters;
        parameters.sensitivity = values[0];
        parameters.softening = values[1];
        parameters.tone_hz = values[2];
        parameters.mix = values[3];
        parameters.level_db = values[4];
        parameters.smoothing_ms = values[5];
        bass_attack_softener_->set_parameters(parameters);
    }

    void configure_pick_burst(const float* values) noexcept {
        if (values == nullptr) return;
        std::copy_n(values, pick_burst_parameters_.size(),
                    pick_burst_parameters_.data());
        if (!pick_burst_) return;
        tabletfx::PickBurstParameters parameters;
        parameters.threshold_db = values[0];
        parameters.decay_ms = values[1];
        parameters.power = values[2];
        parameters.tone_hz = values[3];
        parameters.mix = values[4];
        parameters.level_db = values[5];
        pick_burst_->set_parameters(parameters);
    }

    void configure_tesselator_delay(const float* values) noexcept {
        if (values == nullptr) return;
        std::copy_n(values, tesselator_delay_parameters_.size(),
                    tesselator_delay_parameters_.data());
        if (!tesselator_delay_) return;
        tabletfx::TesselatorParameters parameters;
        parameters.first_ms = values[0];
        parameters.last_ms = values[1];
        parameters.steps = static_cast<std::uint32_t>(
            std::clamp(static_cast<int>(values[2]), 1, 50));
        parameters.direction = static_cast<tabletfx::TesselatorDirection>(
            std::clamp(static_cast<int>(values[3]), 0, 2));
        parameters.boomerang = values[4] != 0.0F;
        parameters.ramp = static_cast<tabletfx::TesselatorRamp>(
            std::clamp(static_cast<int>(values[5]), 0, 1));
        parameters.speed_percent = values[6];
        parameters.pitch_semitones = values[7];
        parameters.hp_filter_hz = values[8];
        parameters.lp_filter_hz = values[9];
        parameters.fx_level_db = values[10];
        parameters.level_db = values[11];
        parameters.operation = static_cast<tabletfx::TesselatorOperation>(
            std::clamp(static_cast<int>(values[12]), 0, 2));
        parameters.transition_ms = values[13];
        tesselator_delay_->configure(parameters);
    }

    void configure_porta_box424(const float* values) noexcept {
        if (values == nullptr || !porta_box424_) return;
        tabletfx::PortaBox424Parameters parameters;
        parameters.gain1_db = values[0];
        parameters.gain2_db = values[1];
        parameters.bass_db = values[2];
        parameters.treble_db = values[3];
        parameters.level_db = values[4];
        porta_box424_->set_parameters(parameters);
    }

    void configure_prime_eleven_reverb(const float* values) noexcept {
        if (values == nullptr || !prime_eleven_reverb_) return;
        std::copy_n(values, prime_eleven_reverb_parameters_.size(),
                    prime_eleven_reverb_parameters_.data());
        tabletfx::PrimeElevenReverbParameters parameters;
        parameters.decay_seconds = values[0];
        parameters.tone = values[1];
        parameters.pre_delay_ms = values[2];
        parameters.mix = values[3];
        parameters.tails = values[4] != 0.0F;
        prime_eleven_reverb_->configure(parameters);
    }

    void configure_prime_bbd_delay(const float* values) noexcept {
        if (values == nullptr || !prime_bbd_delay_) return;
        tabletfx::PrimeBbdDelayParameters parameters;
        parameters.mode = values[0] >= 0.5F
            ? tabletfx::PrimeBbdDelayMode::mod
            : tabletfx::PrimeBbdDelayMode::classic;
        parameters.delay_ms = values[1];
        parameters.feedback = values[2];
        parameters.mix = values[3];
        prime_bbd_delay_->configure(parameters);
    }

    void configure_reverse_reverb(const float* values) noexcept {
        if (values == nullptr || !reverse_reverb_) return;
        tabletfx::effects::ReverseReverbParameters parameters;
        parameters.mix = values[0];
        parameters.size_seconds = values[1];
        parameters.diffuse = values[2];
        parameters.pitch_cents = values[3];
        parameters.pitch_decay = values[4];
        const float response = std::isfinite(values[5])
            ? std::clamp(values[5], 2.0F, 8.0F) : 4.0F;
        parameters.response = static_cast<std::uint8_t>(std::lround(response));
        parameters.mod_rate_hz = values[6];
        parameters.mod_depth = values[7];
        parameters.high_cut_hz = values[8];
        parameters.low_cut_hz = values[9];
        parameters.spillover = values[10] >= 0.5F;
        reverse_reverb_->configure(parameters);
    }

    void configure_barber_pole_phaser(const float* values) noexcept {
        if (values == nullptr || !barber_pole_phaser_) return;
        tabletfx::BarberPolePhaserParameters parameters;
        parameters.rate_hz = values[0];
        parameters.tempo_sync = values[1] >= 0.5F;
        parameters.tempo_bpm = values[2];
        parameters.depth = values[3];
        parameters.feedback = values[4];
        parameters.manual = values[5];
        parameters.filter_q = values[6];
        parameters.sweep_direction = values[7] >= 0.5F
            ? tabletfx::BarberPoleSweepDirection::Down
            : tabletfx::BarberPoleSweepDirection::Up;
        barber_pole_phaser_->set_parameters(parameters);
    }

    [[nodiscard]] bool glooper_command(std::uint32_t lane,
                                       std::uint32_t command) noexcept {
        if (!glooper_ || lane >= tabletfx::effects::Glooper::kLaneCount) {
            return false;
        }
        switch (command) {
        case 0U: return glooper_->record(lane);
        case 1U: return glooper_->stop_recording(lane);
        case 2U: return glooper_->play(lane);
        case 3U:
            glooper_->stop(lane);
            return true;
        case 4U: return glooper_->clear(lane);
        default: return false;
        }
    }

private:
    void clear_nam_error() noexcept {
        nam_last_error_[0] = '\0';
    }

    void set_nam_error(std::string_view message) noexcept {
        const std::size_t count = std::min(message.size(), nam_last_error_.size() - 1U);
        if (count != 0U) {
            std::copy_n(message.data(), count, nam_last_error_.data());
        }
        nam_last_error_[count] = '\0';
    }

    [[nodiscard]] static bool valid_output_dsp_voice(
        const float rate, const float depth, const float level) noexcept {
        return std::isfinite(rate) && rate >= 0.05F && rate <= 10.0F &&
            std::isfinite(depth) && depth >= 0.0F && depth <= 100.0F &&
            std::isfinite(level) && level >= 0.0F && level <= 100.0F;
    }

    [[nodiscard]] static const tabletfx::audio::OutputModulationVoiceSettings&
    selected_output_dsp_voice(
        const tabletfx::audio::OutputDspSettings& settings) noexcept {
        return settings.modulation.voices[
            tabletfx::audio::output_modulation_index(settings.modulation.type)];
    }

    void configure_output_dsp_modulation(
        const tabletfx::audio::OutputModulationType type,
        const tabletfx::audio::OutputModulationVoiceSettings& voice) noexcept {
        switch (type) {
        case tabletfx::audio::OutputModulationType::Chorus: {
            tabletfx::ChorusParameters parameters;
            parameters.rate_hz = voice.rate_hz;
            parameters.minimum_delay_ms = 8.0F;
            parameters.delay_range_ms = std::clamp(
                voice.depth_percent * 0.4F, 1.0F, 40.0F);
            parameters.mix = 0.30F;
            output_dsp_chorus_->set_parameters(parameters);
            break;
        }
        case tabletfx::audio::OutputModulationType::Tremolo: {
            tabletfx::TremoloParameters parameters;
            parameters.rate_hz = voice.rate_hz;
            parameters.depth = voice.depth_percent * 0.01F;
            output_dsp_tremolo_->configure(static_cast<float>(sample_rate_),
                                           parameters);
            break;
        }
        case tabletfx::audio::OutputModulationType::Phaser: {
            tabletfx::PhaserParameters parameters;
            parameters.rate_hz = voice.rate_hz;
            const float center_hz = std::sqrt(250.0F * 1600.0F);
            const float full_range_ratio = std::pow(
                1600.0F / 250.0F, 100.0F / 55.0F);
            const float half_span = std::sqrt(std::pow(
                full_range_ratio, voice.depth_percent * 0.01F));
            parameters.minimum_hz = center_hz / half_span;
            parameters.maximum_hz = center_hz * half_span;
            parameters.feedback = 0.20F;
            parameters.stages = 4U;
            parameters.mix = 0.50F;
            output_dsp_phaser_->set_parameters(parameters);
            break;
        }
        case tabletfx::audio::OutputModulationType::Flanger: {
            tabletfx::FlangerParameters parameters;
            parameters.rate_hz = voice.rate_hz;
            parameters.base_delay_ms = 2.0F;
            parameters.depth_ms = voice.depth_percent * 0.045F;
            parameters.feedback = 0.35F;
            parameters.mix = 0.35F;
            output_dsp_flanger_->set_parameters(parameters);
            break;
        }
        }
    }

    void process_output_dsp_modulation(
        const tabletfx::audio::OutputModulationType type,
        std::span<float> audio) noexcept {
        switch (type) {
        case tabletfx::audio::OutputModulationType::Chorus:
            output_dsp_chorus_->process(audio, channels_);
            break;
        case tabletfx::audio::OutputModulationType::Tremolo:
            output_dsp_tremolo_->process(audio, channels_);
            break;
        case tabletfx::audio::OutputModulationType::Phaser:
            output_dsp_phaser_->process(audio, channels_);
            break;
        case tabletfx::audio::OutputModulationType::Flanger:
            output_dsp_flanger_->process(audio, channels_);
            break;
        }
    }

    static void apply_output_dsp_level(
        std::span<float> audio, const float level_percent) noexcept {
        const float gain = level_percent * 0.01F;
        if (gain == 1.0F) return;
        for (float& sample : audio) sample *= gain;
    }

    std::uint32_t sample_rate_;
    tabletfx::audio::Lfo1Controller lfo1_controller_;
    tabletfx::Lfo1Block lfo1_block_{};
    std::uint16_t channels_;
    std::uint32_t max_frames_;
    std::uint32_t frames_ = 0;
    bool block_active_ = false;
    bool block_finished_ = false;
    bool nam_processed_this_block_ = false;
    std::array<NamSlot, kNamSlotCount> nam_slots_{};
    std::array<char, kNamErrorCapacity> nam_last_error_{};
    bool compressor_pre_effect_detector_ = false;
    bool compressor_external_sidechain_ = false;
    bool pedal_compressor_external_sidechain_ = false;
    bool optical_compressor_external_sidechain_ = false;
    bool fet_compressor_external_sidechain_ = false;
    bool multiband_compressor_external_sidechain_ = false;
    bool noise_gate_external_sidechain_ = false;
    bool auto_swell_external_sidechain_ = false;
    bool fast_hard_gate_external_sidechain_ = false;
    bool gate_expander_external_sidechain_ = false;
    bool fractal_diatonic_external_guide_ = false;
    std::array<float, 3U> multiband_compressor_band_gain_reduction_snapshot_{};
    std::vector<EffectEntry> effects_;
    std::vector<float> input_;
    std::vector<float> dry_;
    std::vector<float> work_;
    std::vector<float> output_;
    std::vector<float> compressor_external_detector_;
    std::array<std::uint8_t, kEffectSlotCapacity> block_mix_percentages_{};
    std::array<tabletfx::audio::EffectSwitchTransition, 192U>
        effect_switch_transitions_{};
    std::unique_ptr<tabletfx::StereoFilter> stereo_filter_;
    std::unique_ptr<tabletfx::StepTremolo> step_tremolo_;
    std::unique_ptr<tabletfx::DeluxeLooper> deluxe_looper_;
    std::unique_ptr<tabletfx::ChromaticPitchDelay> chromatic_pitch_delay_;
    std::unique_ptr<tabletfx::FastHardGate> fast_hard_gate_;
    std::unique_ptr<tabletfx::PlexVerb> plex_verb_;
    std::unique_ptr<tabletfx::MuffFuzz> muff_fuzz_;
    tabletfx::Gain output_gain_;
    tabletfx::PeakLimiter output_limiter_;
    std::unique_ptr<tabletfx::Chorus> output_dsp_chorus_;
    std::unique_ptr<tabletfx::Tremolo> output_dsp_tremolo_;
    std::unique_ptr<tabletfx::Phaser> output_dsp_phaser_;
    std::unique_ptr<tabletfx::Flanger> output_dsp_flanger_;
    std::unique_ptr<tabletfx::Delay> output_dsp_delay_;
    std::unique_ptr<tabletfx::DattorroReverb> output_dsp_reverb_;
    std::unique_ptr<tabletfx::SpringReverb> output_dsp_spring_reverb_;
    std::unique_ptr<tabletfx::Enhancer> output_dsp_spread_;
    tabletfx::audio::OutputDspSettings output_dsp_settings_{};
    tabletfx::audio::OutputDspSettings output_dsp_transition_from_{};
    std::size_t output_dsp_transition_remaining_ = 0U;
    tabletfx::audio::EffectSwitchTransition output_dsp_delay_transition_{};
    bool output_dsp_delay_was_enabled_ = false;
    tabletfx::audio::EffectSwitchTransition output_dsp_reverb_transition_{};
    tabletfx::audio::OutputReverbMode output_dsp_reverb_route_from_mode_ =
        tabletfx::audio::OutputReverbMode::Room;
    std::size_t output_dsp_reverb_route_transition_remaining_ = 0U;
    bool output_dsp_reverb_was_enabled_ = false;
    tabletfx::audio::EffectSwitchTransition output_dsp_spread_transition_{};
    bool output_dsp_spread_was_enabled_ = false;
    tabletfx::effects::PrimeGlobalEq prime_global_eq_;
    tabletfx::SignalControls signal_controls_;
    tabletfx::PrePedalPitchEngine pre_pedal_pitch_engine_;
    tabletfx::ChromaticTuner tuner_;
    tabletfx::LevelMeter input_meter_;
    tabletfx::LevelMeter output_meter_;
    bool global_input_gate_enabled_ = false;
    bool global_input_gate_open_ = false;
    float global_input_gate_threshold_db_ = kGlobalInputGateDefaultDb;
    float global_input_gate_open_threshold_ = 0.0F;
    float global_input_gate_close_threshold_ = 0.0F;
    float global_input_gate_detector_envelope_ = 0.0F;
    float global_input_gate_gain_ = 1.0F;
    float input_gate_detector_release_coefficient_ = 0.0F;
    float input_gate_attack_coefficient_ = 0.0F;
    float input_gate_release_coefficient_ = 0.0F;
    std::size_t input_gate_hold_duration_samples_ = 0U;
    std::size_t global_input_gate_hold_remaining_samples_ = 0U;
    tabletfx::PhaseInvert phase_invert_;
    std::array<std::uint64_t, kPhaseInvertWordCapacity> phase_invert_flags_{};
    tabletfx::CabinetIr cabinet_ir_;
    tabletfx::effects::OctaveDivider octave_divider_;
    tabletfx::DoubleTake double_take_;
    tabletfx::EQ5Graphic eq5_graphic_;
    tabletfx::XR1GlobalEQ xr1_global_eq_;
    tabletfx::XR1GlobalEQ xr1_global_output_eq_;
    tabletfx::PrimeRigWidth prime_rig_width_;
    tabletfx::StadiumSevenBandParametricEQ stadium_seven_band_peq_;
    std::unique_ptr<tabletfx::OpticalTremolo> optical_tremolo_;
    tabletfx::BiasTrem fractal_bias_trem_;
    tabletfx::Vibratone vibratone_;
    tabletfx::Vibe uni_verse_vibe_;
    tabletfx::effects::FourOscGenerator four_osc_generator_;
    tabletfx::PolyDetune poly_detune_;
    tabletfx::PedalDetune pedal_detune_;
    tabletfx::MutantFilter mutant_filter_;
    tabletfx::ToneMasterPro3DChorus tone_master_pro_3d_chorus_;
    tabletfx::FractalSurroundDelay fractal_surround_delay_;
    std::unique_ptr<tabletfx::ModulatedDelay> fender_memory_delay_;
    std::unique_ptr<tabletfx::ToneMasterSmallHallReverb> tone_master_small_hall_;
    std::unique_ptr<tabletfx::ToneMasterModulatedLargeHallReverb>
        tone_master_modulated_large_hall_;
    std::unique_ptr<tabletfx::effects::PitchRingMod> pitch_ring_mod_;
    std::unique_ptr<tabletfx::Resonator> resonator_;
    std::unique_ptr<tabletfx::StudioPanDelay> studio_pan_delay_;
    std::unique_ptr<tabletfx::EssexVibe> essex_vibe_;
    std::unique_ptr<tabletfx::EuclideanDelay> euclidean_delay_;
    tabletfx::EuclideanDelayParameters euclidean_delay_parameters_{};
    std::unique_ptr<tabletfx::effects::SynthTextureReverb> synth_texture_reverb_;
    tabletfx::effects::SynthTextureReverbParameters synth_texture_reverb_parameters_{};
    bool synth_texture_reverb_enabled_ = false;
    std::unique_ptr<tabletfx::effects::DrumMachine> prime_drum_machine_;
    tabletfx::effects::DrumMachineParameters prime_drum_machine_parameters_{};
    bool prime_drum_machine_enabled_ = false;
    bool fast_hard_gate_enabled_ = false;
    tabletfx::PlexVerbParameters plex_verb_parameters_{};
    bool plex_verb_enabled_ = false;
    tabletfx::MuffFuzzParameters muff_fuzz_parameters_{};
    bool muff_fuzz_enabled_ = false;
    std::unique_ptr<tabletfx::effects::Glooper> glooper_;
    bool glooper_enabled_ = false;
    std::array<float, 13> glooper_parameters_{
        1.0F, 0.5F, 0.0F, 0.0F, 0.0F,
        1.0F, 0.5F, 0.0F, 0.0F, 0.0F, 2.0F, 2.0F, 0.0F};
    std::unique_ptr<tabletfx::LadderFilter> ladder_filter_;
    bool ladder_filter_enabled_ = false;
    tabletfx::LadderFilterParameters ladder_filter_current_parameters_{};
    std::array<float, 20> ladder_filter_parameters_{
        0.0F, 1.0F, 0.0F, 0.0F, 1000.0F, 220.0F, 2400.0F,
        0.20F, 0.0F, 0.0F, 1.0F, 0.5F, 0.0F, 50.0F, 0.5F,
        5.0F, 80.0F, 0.2F, 5.0F, 10.0F};
    std::unique_ptr<tabletfx::StereoHarmonicTremolo>
        stereo_harmonic_tremolo_;
    bool stereo_harmonic_tremolo_enabled_ = false;
    std::array<float, 6> stereo_harmonic_tremolo_parameters_{
        3.0F, 0.55F, 800.0F, 0.7F, 0.65F, 10.0F};
    std::unique_ptr<tabletfx::effects::Ratchet> ratchet_;
    std::array<float, 4> ratchet_parameters_{0.125F, 0.5F, 1.0F, 0.0F};
    std::unique_ptr<tabletfx::effects::NonlinearReverb> nonlinear_reverb_;
    bool nonlinear_reverb_enabled_ = false;
    std::array<float, 13> nonlinear_reverb_parameters_{
        1.2F, 15.0F, 3.0F, 0.0F, 0.35F, 0.0F, 0.55F, 80.0F, 12000.0F,
        0.15F, 0.5F, 0.7F, 1.0F};
    std::unique_ptr<tabletfx::effects::HeliosphereDelay> heliosphere_delay_;
    bool heliosphere_delay_enabled_ = false;
    std::array<float, 11> heliosphere_delay_parameters_{
        380.0F, 0.35F, 0.5F, 1.0F, 0.25F, 0.0F,
        0.7F, 0.3F, 2.4F, 0.0F, 1.0F};
    std::unique_ptr<tabletfx::effects::DynamicBloomReverb> dynamic_bloom_;
    bool dynamic_bloom_enabled_ = false;
    std::array<float, 18> dynamic_bloom_parameters_{
        2.4F, 0.0F, 1.0F, 0.65F, -24.0F, 8.0F, 180.0F, 12.0F, 8000.0F,
        0.35F, 250.0F, 0.0F, 0.0F, 0.0F, 0.75F, 0.25F, 0.0F, 1.0F};
    std::unique_ptr<tabletfx::CrisscrossDelay> crisscross_delay_;
    bool crisscross_delay_enabled_ = false;
    std::array<float, 19> crisscross_delay_parameters_{
        320.0F, 480.0F, 0.35F, 0.35F, -0.75F, 0.75F, 0.20F, 0.0F,
        0.25F, 0.0F, 0.0F, 180.0F, 24.0F, 48000.0F, 20.0F, 20000.0F,
        0.0F, 25.0F, 0.0F};
    std::unique_ptr<tabletfx::TesselatorDelay> tesselator_delay_;
    std::unique_ptr<tabletfx::PortaBox424> porta_box424_;
    std::unique_ptr<tabletfx::PrimeElevenReverb> prime_eleven_reverb_;
    std::unique_ptr<tabletfx::PrimeBbdDelay> prime_bbd_delay_;
    std::unique_ptr<tabletfx::effects::Feedbacker> feedbacker_;
    std::unique_ptr<tabletfx::ShimmerVerb> shimmer_verb_;
    tabletfx::ShimmerVerbParameters shimmer_verb_parameters_{};
    bool shimmer_verb_enabled_ = false;
    std::unique_ptr<tabletfx::Xr1WowFlutter> xr1_wow_flutter_;
    tabletfx::Xr1WowFlutterParameters xr1_wow_flutter_parameters_{};
    bool xr1_wow_flutter_enabled_ = false;
    std::unique_ptr<tabletfx::MiceDistortion> mice_distortion_;
    tabletfx::MiceDistortionParameters mice_distortion_parameters_{};
    bool mice_distortion_enabled_ = false;
    std::unique_ptr<tabletfx::TwelveStringDoubler> twelve_string_doubler_;
    tabletfx::TwelveStringDoublerParameters twelve_string_doubler_parameters_{};
    bool twelve_string_doubler_enabled_ = false;
    std::unique_ptr<tabletfx::AudioDrivenSynth> audio_driven_synth_;
    tabletfx::AudioDrivenSynthParameters audio_driven_synth_parameters_{};
    bool audio_driven_synth_enabled_ = false;
    std::unique_ptr<tabletfx::ToneMasterTubeBiasTremolo>
        tone_master_tube_bias_tremolo_;
    tabletfx::ToneMasterTubeBiasTremoloParameters
        tone_master_tube_bias_tremolo_parameters_{};
    bool tone_master_tube_bias_tremolo_enabled_ = false;
    std::unique_ptr<tabletfx::effects::SpectralReverb> spectral_reverb_;
    tabletfx::effects::SpectralReverbParameters spectral_reverb_parameters_{};
    bool spectral_reverb_enabled_ = false;
    std::unique_ptr<tabletfx::ChamberReverb> chamber_reverb_;
    tabletfx::ChamberReverbParameters chamber_reverb_parameters_{};
    bool chamber_reverb_enabled_ = false;
    std::unique_ptr<tabletfx::GreerLightspeed> greer_lightspeed_;
    tabletfx::GreerLightspeedParameters greer_lightspeed_parameters_{};
    bool greer_lightspeed_enabled_ = false;
    std::unique_ptr<tabletfx::GruntBoost> grunt_boost_;
    tabletfx::GruntBoostParameters grunt_boost_parameters_{};
    bool grunt_boost_enabled_ = false;
    std::unique_ptr<tabletfx::TrebleBooster> treble_booster_;
    tabletfx::TrebleBoosterParameters treble_booster_parameters_{};
    bool treble_booster_enabled_ = false;
    std::unique_ptr<tabletfx::DattorroReverb> dattorro_reverb_;
    tabletfx::DattorroReverbParameters dattorro_reverb_parameters_{};
    bool dattorro_reverb_enabled_ = false;
    std::unique_ptr<tabletfx::ThreeBandDrive> three_band_drive_;
    tabletfx::ThreeBandDriveParameters three_band_drive_parameters_{};
    bool three_band_drive_enabled_ = false;
    bool three_band_drive_custom_ir_loaded_ = false;
    std::unique_ptr<tabletfx::ReelDistorted> reel_distorted_;
    tabletfx::ReelDistortedParameters reel_distorted_parameters_{};
    bool reel_distorted_enabled_ = false;
    std::unique_ptr<tabletfx::BritViceroy> brit_viceroy_;
    tabletfx::BritViceroyParameters brit_viceroy_parameters_{};
    bool brit_viceroy_enabled_ = false;
    std::unique_ptr<tabletfx::GateExpander> gate_expander_;
    tabletfx::GateExpanderParameters gate_expander_parameters_{};
    bool gate_expander_enabled_ = false;
    std::unique_ptr<tabletfx::AdaptiveNoiseReducer> adaptive_noise_reducer_;
    tabletfx::AdaptiveNoiseReducerParameters
        adaptive_noise_reducer_parameters_{};
    bool adaptive_noise_reducer_enabled_ = false;
    std::unique_ptr<tabletfx::effects::ReverseReverb> reverse_reverb_;
    std::unique_ptr<tabletfx::BarberPolePhaser> barber_pole_phaser_;
    std::array<float, 5> prime_eleven_reverb_parameters_{
        3.0F, 0.55F, 20.0F, 0.25F, 1.0F};
    std::array<float, 14> tesselator_delay_parameters_{
        250.0F, 250.0F, 1.0F, 0.0F, 0.0F, 0.0F, 100.0F,
        0.0F, 20.0F, 20000.0F, 0.0F, 0.0F, 0.0F, 5.0F};
    std::unique_ptr<tabletfx::AcousticSimulator> acoustic_simulator_;
    std::array<float, 7> acoustic_simulator_parameters_{
        0.0F, 2.0F, -3.0F, 2.0F, 0.75F, 0.0F, 10.0F};
    std::unique_ptr<tabletfx::BassAttackSoftener> bass_attack_softener_;
    std::array<float, 6> bass_attack_softener_parameters_{
        1.5F, 0.45F, 4500.0F, 0.5F, 0.0F, 10.0F};
    std::unique_ptr<tabletfx::PickBurst> pick_burst_;
    std::array<float, 6> pick_burst_parameters_{
        -24.0F, 260.0F, 0.35F, 3000.0F, 0.2F, -6.0F};
    std::unique_ptr<tabletfx::CrystalEchoes> crystal_echoes_;
    bool crystal_echoes_enabled_ = false;
    std::array<float, 30> crystal_echoes_parameters_{
        12.0F, 7.0F, 0.0F, 0.0F, 350.0F, 525.0F, 80.0F, 80.0F,
        1.0F, 1.5F, 0.5F, 0.5F, 0.28F, 0.24F, 0.55F, 0.55F,
        -0.65F, 0.65F, 0.0F, 0.0F, 0.0F, 0.0F, 120.0F, 20.0F,
        0.0F, 8.0F, 0.30F, 1.0F, 0.0F, 0.0F};
    std::unique_ptr<tabletfx::FractalChromaticPitch> fractal_chromatic_pitch_;
    std::unique_ptr<tabletfx::effects::FractalDiatonicHarmonizer>
        fractal_diatonic_harmonizer_;
    tabletfx::effects::FractalDiatonicHarmonizerConfig
        fractal_diatonic_harmonizer_config_{};
    std::unique_ptr<tabletfx::effects::FractalCustomShifter>
        fractal_custom_shifter_;
    tabletfx::effects::FractalCustomShifterConfig
        fractal_custom_shifter_config_{};
    std::array<float, 56> fractal_chromatic_pitch_parameters_{};
    bool fractal_chromatic_pitch_parameters_valid_ = false;
    bool output_gain_enabled_ = true;
    bool output_limiter_enabled_ = true;
    std::uint32_t prime_global_eq_output_bus_ = 1U;
    bool stereo_filter_enabled_ = false;
    bool step_tremolo_enabled_ = false;
    bool deluxe_looper_enabled_ = false;
    bool chromatic_pitch_delay_enabled_ = false;
    bool tone_master_modulated_large_hall_enabled_ = false;
    bool cabinet_ir_enabled_ = false;
    bool octave_divider_enabled_ = false;
    bool double_take_enabled_ = false;
    bool eq5_graphic_enabled_ = false;
    bool optical_tremolo_enabled_ = false;
    bool optical_tremolo_mute_bypass_ = false;
    bool fractal_bias_trem_enabled_ = false;
    bool vibratone_enabled_ = false;
    bool uni_verse_vibe_enabled_ = false;
    bool four_osc_generator_enabled_ = false;
    bool poly_detune_enabled_ = false;
    bool pedal_detune_enabled_ = false;
    bool mutant_filter_enabled_ = false;
    bool tone_master_pro_3d_chorus_enabled_ = false;
    bool fractal_surround_delay_enabled_ = false;
    bool fender_memory_delay_enabled_ = false;
    bool tone_master_small_hall_enabled_ = false;
    bool pitch_ring_mod_enabled_ = false;
    bool resonator_enabled_ = false;
    bool studio_pan_delay_enabled_ = false;
    bool essex_vibe_enabled_ = false;
    bool euclidean_delay_enabled_ = false;
    bool fractal_chromatic_pitch_enabled_ = false;
    bool fractal_diatonic_harmonizer_enabled_ = false;
    bool xr1_global_eq_enabled_ = false;
    bool stadium_seven_band_peq_enabled_ = false;
};

WasmChain* as_chain(void* opaque) noexcept {
    return static_cast<WasmChain*>(opaque);
}

} // namespace

extern "C" {

TABLETFX_WASM_EXPORT std::uint32_t tf_convert_channels(
    const float* input, std::uint32_t input_samples, std::uint16_t input_channels,
    float* output, std::uint32_t output_capacity, std::uint16_t output_channels,
    std::uint32_t sum_policy) noexcept {
    if ((input_samples != 0 && input == nullptr) ||
        (output_capacity != 0 && output == nullptr)) {
        return static_cast<std::uint32_t>(tabletfx::ChannelConversionStatus::InvalidInputLength);
    }
    if (sum_policy > static_cast<std::uint32_t>(tabletfx::MonoSumPolicy::EqualPower)) {
        return static_cast<std::uint32_t>(tabletfx::ChannelConversionStatus::InvalidSummingPolicy);
    }
    const auto result = tabletfx::convert_channels(
        std::span<const float>(input, input_samples), input_channels,
        std::span<float>(output, output_capacity), output_channels,
        static_cast<tabletfx::MonoSumPolicy>(sum_policy));
    return static_cast<std::uint32_t>(result.status);
}

TABLETFX_WASM_EXPORT std::uint32_t tf_channel_conversion_self_test() noexcept {
    std::array<float, 2> mono{0.5F, -0.25F};
    std::array<float, 4> stereo{};
    std::array<float, 2> mixed{};
    const auto upmix = tf_convert_channels(mono.data(), 2, 1, stereo.data(), 4, 2, 0);
    if (upmix != static_cast<std::uint32_t>(tabletfx::ChannelConversionStatus::Success) ||
        stereo != std::array<float, 4>{0.5F, 0.5F, -0.25F, -0.25F}) {
        return 1;
    }
    const auto downmix = tf_convert_channels(stereo.data(), 4, 2, mixed.data(), 2, 1, 0);
    if (downmix != static_cast<std::uint32_t>(tabletfx::ChannelConversionStatus::Success) ||
        mixed != mono) {
        return 2;
    }
    return 0;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_parallel_mixer_self_test() noexcept {
    const std::array<float, 1> dry{0.1F};
    const std::array<float, 1> branch_a{0.2F};
    const std::array<float, 1> branch_b{0.3F};
    const std::array<float, 1> input{0.25F};
    std::array<float, 1> split_a{};
    std::array<float, 1> split_b{};
    std::array<float, 1> output{};
    const auto split = tabletfx::split_to_parallel(input, split_a, split_b, 1);
    if (!split.succeeded() || split_a != input || split_b != input) return 1;

    tabletfx::ParallelMixer mixer(48000.0F, 0.0F);
    tabletfx::ParallelMixParameters parameters;
    parameters.dry_gain = 0.5F;
    parameters.branch_a_gain = 0.5F;
    parameters.branch_b_gain = 0.5F;
    parameters.branch_b_inverted = true;
    mixer.set_parameters_immediate(parameters);
    const auto mixed = mixer.process(dry, branch_a, branch_b, output, 1);
    if (!mixed.succeeded() || std::abs(output[0]) > 1.0e-7F) return 2;
    return 0;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_mbc_profile_count() noexcept {
    return static_cast<std::uint32_t>(
        tabletfx::multiband_compressor_profiles::profiles().size());
}

TABLETFX_WASM_EXPORT const char* tf_mbc_profile_id(
    std::uint32_t index) noexcept {
    const auto profile = tabletfx::multiband_compressor_profiles::profile_at(index);
    return profile.has_value() ? profile->id.data() : nullptr;
}

TABLETFX_WASM_EXPORT const char* tf_mbc_profile_name(
    std::uint32_t index) noexcept {
    const auto profile = tabletfx::multiband_compressor_profiles::profile_at(index);
    return profile.has_value() ? profile->name.data() : nullptr;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_mbc_profile_copy(
    std::uint32_t index, float* output, std::uint32_t output_capacity) noexcept {
    constexpr auto kValueCount =
        tabletfx::multiband_compressor_profiles::kBrowserParameterValueCount;
    if (output == nullptr || output_capacity < kValueCount) return 0U;
    const auto profile = tabletfx::multiband_compressor_profiles::profile_at(index);
    if (!profile.has_value()) return 0U;
    const auto values =
        tabletfx::multiband_compressor_profiles::browser_parameter_values(
            profile->parameters);
    std::copy(values.begin(), values.end(), output);
    return static_cast<std::uint32_t>(values.size());
}

TABLETFX_WASM_EXPORT void* tf_chain_create(std::uint32_t sample_rate,
                                         std::uint32_t channels,
                                         std::uint32_t max_frames) noexcept {
    if (sample_rate < 8000 || sample_rate > 192000 || channels == 0 || channels > 2 ||
        max_frames == 0 || max_frames > 8192) {
        return nullptr;
    }
    try {
        return new WasmChain(sample_rate, static_cast<std::uint16_t>(channels), max_frames);
    } catch (...) {
        return nullptr;
    }
}

TABLETFX_WASM_EXPORT void tf_chain_destroy(void* opaque) noexcept {
    delete as_chain(opaque);
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_effect_count(void* opaque) noexcept {
    return opaque == nullptr ? 0U : static_cast<std::uint32_t>(as_chain(opaque)->effect_count());
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_index_capacity_self_test(
    void* opaque) noexcept {
    return opaque == nullptr ? 1U : as_chain(opaque)->index_capacity_self_test();
}

TABLETFX_WASM_EXPORT std::uintptr_t tf_chain_input_buffer(void* opaque) noexcept {
    return opaque == nullptr ? 0U : reinterpret_cast<std::uintptr_t>(as_chain(opaque)->input_data());
}

TABLETFX_WASM_EXPORT std::uintptr_t tf_chain_work_buffer(void* opaque) noexcept {
    return opaque == nullptr ? 0U : reinterpret_cast<std::uintptr_t>(as_chain(opaque)->work_data());
}

TABLETFX_WASM_EXPORT std::uintptr_t tf_chain_output_buffer(void* opaque) noexcept {
    return opaque == nullptr ? 0U : reinterpret_cast<std::uintptr_t>(as_chain(opaque)->output_data());
}

TABLETFX_WASM_EXPORT void tf_chain_process_tuner(void* opaque) noexcept {
    if (opaque != nullptr) as_chain(opaque)->process_tuner();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_memory_bytes(void* opaque) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->memory_bytes();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_output_dsp_memory_bytes(
    void* opaque) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->output_dsp_memory_bytes();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_effect_memory_bytes(void* opaque,
                                                               std::uint32_t index) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->effect_memory_bytes(index);
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_enabled(void* opaque, std::uint32_t index,
                                                       std::uint32_t enabled) noexcept {
    return opaque != nullptr && as_chain(opaque)->set_enabled(index, enabled != 0) ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_phase_invert(
    void* opaque, std::uint32_t index, std::uint32_t enabled) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->set_phase_invert(index, enabled != 0)
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_block_mix_percent(
    void* opaque, std::uint32_t index, std::uint32_t wet_percent) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->set_block_mix_percent(index, wet_percent)
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT void tf_chain_set_mix(void* opaque, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->set_mix(mix);
    }
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_lfo1_rate_hz(
    void* opaque, float rate_hz) noexcept {
    return opaque != nullptr && as_chain(opaque)->set_lfo1_rate_hz(rate_hz)
        ? 1U : 0U;
}

TABLETFX_WASM_EXPORT void tf_chain_set_global_bypass(void* opaque,
                                                      std::uint32_t bypassed) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->set_global_bypass(bypassed != 0);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_input_mute(void* opaque,
                                                  std::uint32_t muted) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->set_input_muted(muted != 0);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_panic_mute(void* opaque,
                                                   std::uint32_t muted) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->set_panic_muted(muted != 0);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_input_gain(void* opaque, float gain_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_input_gain(gain_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_output_gain(void* opaque, float gain_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_output_gain(gain_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_prime_global_eq_bus(
    void* opaque, std::uint32_t output_bus, std::uint32_t eq_on,
    float level_db, std::uint32_t low_band_mode,
    std::uint32_t high_band_mode, float frequency_0, float gain_0,
    float quality_0, float frequency_1, float gain_1, float quality_1,
    float frequency_2, float gain_2, float quality_2, float frequency_3,
    float gain_3, float quality_3) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_prime_global_eq_bus(
            output_bus, eq_on, level_db, low_band_mode, high_band_mode,
            frequency_0, gain_0, quality_0, frequency_1, gain_1, quality_1,
            frequency_2, gain_2, quality_2, frequency_3, gain_3, quality_3);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_prime_global_eq_output_bus(
    void* opaque, std::uint32_t output_bus) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->set_prime_global_eq_output_bus(output_bus);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_ramp_input_gain(void* opaque, float gain_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->ramp_input_gain(gain_db);
    }
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_input_gate_enabled(
    void* opaque, std::uint32_t enabled) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->set_input_gate_enabled(enabled != 0U)
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_input_gate_threshold_db(
    void* opaque, float threshold_db) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->set_input_gate_threshold_db(threshold_db)
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT void tf_chain_ramp_output_gain(void* opaque, float gain_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->ramp_output_gain(gain_db);
    }
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_begin(void* opaque,
                                                 std::uint32_t frames) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->begin(frames);
}

TABLETFX_WASM_EXPORT void tf_chain_process_effect(void* opaque,
                                                std::uint32_t index) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->process_effect(index);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_finish(void* opaque, std::uint32_t frames) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->finish(frames);
    }
}

// Control-path import. Invoke only with playback stopped; the chain rejects
// calls during an active begin()/finish() block and failed imports keep the
// current model and enable state intact.
TABLETFX_WASM_EXPORT std::uint32_t tf_chain_load_nam_document(
    void* opaque, const char* document, std::uint32_t length) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->load_nam_document(document, length)
        ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_load_nam_document_with_post_processing(
    void* opaque, const char* document, std::uint32_t length,
    const float* values, std::uint32_t value_count,
    std::uint32_t model_quality, const char* expected_model_file_sha256,
    std::uint32_t expected_model_file_sha256_length) noexcept {
    if (opaque == nullptr || values == nullptr ||
        value_count != kNamPostProcessingValueCount ||
        (expected_model_file_sha256 == nullptr &&
         expected_model_file_sha256_length != 0U) ||
        expected_model_file_sha256_length > 64U) {
        return 0U;
    }
    tabletfx::nam::PostProcessingOptions options;
    if (!parse_nam_post_processing_values(
            std::span<const float>(values, value_count), options)) {
        return 0U;
    }
    const auto quality = model_quality == 1U
        ? tabletfx::nam::ModelQuality::Lite
        : static_cast<tabletfx::nam::ModelQuality>(model_quality);
    const std::string_view expected_hash =
        expected_model_file_sha256_length == 0U
            ? std::string_view{}
            : std::string_view(expected_model_file_sha256,
                               expected_model_file_sha256_length);
    return as_chain(opaque)->load_nam_document(
               document, length, options, quality, expected_hash)
        ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_load_nam_slot_document_with_post_processing(
    void* opaque, std::uint32_t slot_index, const char* document,
    std::uint32_t length, const float* values, std::uint32_t value_count,
    std::uint32_t model_quality, const char* expected_model_file_sha256,
    std::uint32_t expected_model_file_sha256_length) noexcept {
    if (opaque == nullptr || values == nullptr ||
        value_count != kNamPostProcessingValueCount ||
        (expected_model_file_sha256 == nullptr &&
         expected_model_file_sha256_length != 0U) ||
        expected_model_file_sha256_length > 64U) {
        return 0U;
    }
    tabletfx::nam::PostProcessingOptions options;
    if (!parse_nam_post_processing_values(
            std::span<const float>(values, value_count), options)) {
        return 0U;
    }
    const auto quality = model_quality == 1U
        ? tabletfx::nam::ModelQuality::Lite
        : static_cast<tabletfx::nam::ModelQuality>(model_quality);
    const std::string_view expected_hash =
        expected_model_file_sha256_length == 0U
            ? std::string_view{}
            : std::string_view(expected_model_file_sha256,
                               expected_model_file_sha256_length);
    return as_chain(opaque)->load_nam_slot_document(
               slot_index, document, length, options, quality, expected_hash)
        ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_nam_enabled(
    void* opaque, std::uint32_t enabled) noexcept {
    return opaque != nullptr && as_chain(opaque)->set_nam_enabled(enabled)
        ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_nam_slot_enabled(
    void* opaque, std::uint32_t slot_index, std::uint32_t enabled) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->set_nam_slot_enabled(slot_index, enabled)
        ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_nam_input_compensation_db(
    void* opaque, float value) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->set_nam_input_compensation_db(value)
        ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_set_nam_slot_input_compensation_db(
    void* opaque, std::uint32_t slot_index, float value) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->set_nam_slot_input_compensation_db(
                       slot_index, value)
        ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_nam_tone_tilt_gain_db(
    void* opaque, float value) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->set_nam_tone_tilt_gain_db(value)
        ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_set_nam_slot_tone_tilt_gain_db(
    void* opaque, std::uint32_t slot_index, float value) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->set_nam_slot_tone_tilt_gain_db(
                       slot_index, value)
        ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_nam_post_processing(
    void* opaque, const float* values,
    std::uint32_t value_count) noexcept {
    if (opaque == nullptr || values == nullptr ||
        value_count != kNamPostProcessingValueCount) {
        return 0U;
    }
    tabletfx::nam::PostProcessingOptions options;
    if (!parse_nam_post_processing_values(
            std::span<const float>(values, value_count), options)) {
        return 0U;
    }
    return as_chain(opaque)->set_nam_post_processing(options) ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_nam_slot_post_processing(
    void* opaque, std::uint32_t slot_index, const float* values,
    std::uint32_t value_count) noexcept {
    if (opaque == nullptr || values == nullptr ||
        value_count != kNamPostProcessingValueCount) {
        return 0U;
    }
    tabletfx::nam::PostProcessingOptions options;
    if (!parse_nam_post_processing_values(
            std::span<const float>(values, value_count), options)) {
        return 0U;
    }
    return as_chain(opaque)->set_nam_slot_post_processing(
        slot_index, options) ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_nam_post_processing_transition_frames(void* opaque) noexcept {
    return opaque == nullptr
        ? 0U
        : as_chain(opaque)->nam_post_processing_transition_frames();
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_nam_slot_post_processing_transition_frames(
    void* opaque, std::uint32_t slot_index) noexcept {
    return opaque == nullptr ? 0U :
        as_chain(opaque)->nam_slot_post_processing_transition_frames(slot_index);
}

// Call after tf_chain_finish() and all pedal stages, before output DSP, once
// for each completed block. This touches only the chain's existing float32
// output buffer and never converts to or from endpoint PCM.
TABLETFX_WASM_EXPORT void tf_chain_process_nam(void* opaque) noexcept {
    if (opaque != nullptr) as_chain(opaque)->process_nam();
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_nam_memory_lower_bound_bytes(void* opaque) noexcept {
    return opaque == nullptr ? 0U
                             : as_chain(opaque)->nam_memory_lower_bound_bytes();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_nam_slot_memory_lower_bound_bytes(
    void* opaque, std::uint32_t slot_index) noexcept {
    return opaque == nullptr ? 0U :
        as_chain(opaque)->nam_slot_memory_lower_bound_bytes(slot_index);
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_nam_slimmable_quality_applied(void* opaque) noexcept {
    return opaque == nullptr
        ? 0U
        : as_chain(opaque)->nam_slimmable_quality_applied();
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_nam_slot_slimmable_quality_applied(
    void* opaque, std::uint32_t slot_index) noexcept {
    return opaque == nullptr ? 0U :
        as_chain(opaque)->nam_slot_slimmable_quality_applied(slot_index);
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_active_nam_slot_count(
    void* opaque) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->active_nam_slot_count();
}

TABLETFX_WASM_EXPORT const char* tf_chain_nam_last_error_message(
    void* opaque) noexcept {
    return opaque == nullptr ? "Invalid NAM chain handle."
                             : as_chain(opaque)->nam_last_error_message();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_nam_is_loaded(
    void* opaque) noexcept {
    return opaque != nullptr && as_chain(opaque)->nam_is_loaded() ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_nam_is_enabled(
    void* opaque) noexcept {
    return opaque != nullptr && as_chain(opaque)->nam_is_enabled() ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_nam_slot_is_loaded(
    void* opaque, std::uint32_t slot_index) noexcept {
    return opaque != nullptr && as_chain(opaque)->nam_slot_is_loaded(slot_index)
        ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_nam_slot_is_enabled(
    void* opaque, std::uint32_t slot_index) noexcept {
    return opaque != nullptr && as_chain(opaque)->nam_slot_is_enabled(slot_index)
        ? 1U : 0U;
}

TABLETFX_WASM_EXPORT void tf_chain_process_output_gain(void* opaque) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->process_output_gain();
    }
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_output_dsp(
    void* opaque, std::uint32_t modulation_enabled,
    std::uint32_t modulation_type, float chorus_rate, float chorus_depth,
    float chorus_level, float tremolo_rate, float tremolo_depth,
    float tremolo_level, float phaser_rate, float phaser_depth,
    float phaser_level, float flanger_rate, float flanger_depth,
    float flanger_level, std::uint32_t delay_enabled, float delay_time_ms,
    float delay_feedback_percent, float delay_mix_percent,
    std::uint32_t reverb_enabled, std::uint32_t reverb_mode,
    float reverb_time_seconds, float reverb_predelay_ms,
    float reverb_color_percent, float reverb_mix_percent,
    std::uint32_t spread_enabled, float spread_offset_ms,
    float spread_wobble_percent, float spread_crossover_hz,
    float spread_mix_percent, std::uint32_t spread_wobble_enabled,
    std::uint32_t spread_crossover_enabled,
    std::uint32_t spread_diffuse_enabled) noexcept {
    if (opaque == nullptr) return 0U;
    return as_chain(opaque)->configure_output_dsp(
        modulation_enabled, modulation_type, chorus_rate, chorus_depth,
        chorus_level, tremolo_rate, tremolo_depth, tremolo_level, phaser_rate,
        phaser_depth, phaser_level, flanger_rate, flanger_depth, flanger_level,
        delay_enabled, delay_time_ms, delay_feedback_percent, delay_mix_percent,
        reverb_enabled, reverb_mode, reverb_time_seconds, reverb_predelay_ms,
        reverb_color_percent, reverb_mix_percent, spread_enabled,
        spread_offset_ms, spread_wobble_percent, spread_crossover_hz,
        spread_mix_percent, spread_wobble_enabled,
        spread_crossover_enabled, spread_diffuse_enabled);
}

TABLETFX_WASM_EXPORT void tf_chain_process_output_dsp(void* opaque) noexcept {
    if (opaque != nullptr) as_chain(opaque)->process_output_dsp();
}

TABLETFX_WASM_EXPORT void tf_chain_process_prime_global_eq(void* opaque) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->process_prime_global_eq();
    }
}

TABLETFX_WASM_EXPORT void tf_chain_process_xr1_global_output_eq(
    void* opaque) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->process_xr1_global_output_eq();
    }
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_xr1_global_output_eq_memory_bytes(
    void* opaque) noexcept {
    return opaque == nullptr
               ? 0U
               : as_chain(opaque)->xr1_global_output_eq_memory_bytes();
}

TABLETFX_WASM_EXPORT void tf_chain_process_prime_rig_width(
    void* opaque) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->process_prime_rig_width();
    }
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_prime_rig_width_memory_bytes(
    void* opaque) noexcept {
    return opaque == nullptr
               ? 0U
               : as_chain(opaque)->prime_rig_width_memory_bytes();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_prime_rig_width_self_test(
    void* opaque) noexcept {
    return opaque == nullptr
               ? 1U
               : as_chain(opaque)->prime_rig_width_self_test();
}

TABLETFX_WASM_EXPORT void tf_chain_process_output_limiter(void* opaque) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->process_output_limiter();
    }
}

TABLETFX_WASM_EXPORT float tf_chain_meter_peak(void* opaque,
                                               std::uint32_t index) noexcept {
    return opaque == nullptr ? 0.0F : as_chain(opaque)->meter_peak(index);
}

TABLETFX_WASM_EXPORT float tf_chain_meter_rms(void* opaque,
                                              std::uint32_t index) noexcept {
    return opaque == nullptr ? 0.0F : as_chain(opaque)->meter_rms(index);
}

TABLETFX_WASM_EXPORT float tf_chain_meter_correlation(
    void* opaque, std::uint32_t index) noexcept {
    return opaque == nullptr ? 1.0F
                             : as_chain(opaque)->meter_correlation(index);
}

TABLETFX_WASM_EXPORT float tf_chain_compressor_gain_reduction_db(
    void* opaque, std::uint32_t index) noexcept {
    return opaque == nullptr
               ? 0.0F
               : as_chain(opaque)->compressor_gain_reduction_db(index);
}

TABLETFX_WASM_EXPORT std::uintptr_t
tf_chain_multiband_compressor_band_gain_reduction_buffer(
    void* opaque) noexcept {
    return opaque == nullptr
               ? 0U
               : as_chain(opaque)->multiband_compressor_band_gain_reduction_buffer();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_meter_flags(
    void* opaque, std::uint32_t index) noexcept {
    if (opaque == nullptr) {
        return 0;
    }
    return as_chain(opaque)->meter_flags(index);
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_meter_invalid_samples(
    void* opaque, std::uint32_t index) noexcept {
    return opaque == nullptr
               ? 0U
               : as_chain(opaque)->meter_invalid_samples(index);
}

TABLETFX_WASM_EXPORT void tf_chain_clear_meter_clip(void* opaque,
                                                    std::uint32_t index) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->clear_meter_clip(index);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_tuner_reference(void* opaque,
                                                       float frequency_hz) noexcept {
    if (opaque != nullptr) as_chain(opaque)->set_tuner_reference(frequency_hz);
}

TABLETFX_WASM_EXPORT void tf_chain_set_tuner_muted(void* opaque,
                                                   std::uint32_t muted) noexcept {
    if (opaque != nullptr) as_chain(opaque)->set_tuner_muted(muted != 0);
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_tuner_generation(void* opaque) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->tuner_reading().generation;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_tuner_memory_bytes(void* opaque) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->tuner_memory_bytes();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_tuner_valid(void* opaque) noexcept {
    return opaque != nullptr && as_chain(opaque)->tuner_reading().valid ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::int32_t tf_chain_tuner_note(void* opaque) noexcept {
    return opaque == nullptr ? -1 : as_chain(opaque)->tuner_reading().midi_note;
}

TABLETFX_WASM_EXPORT float tf_chain_tuner_frequency(void* opaque) noexcept {
    return opaque == nullptr ? 0.0F : as_chain(opaque)->tuner_reading().frequency_hz;
}

TABLETFX_WASM_EXPORT float tf_chain_tuner_cents(void* opaque) noexcept {
    return opaque == nullptr ? 0.0F : as_chain(opaque)->tuner_reading().cents;
}

TABLETFX_WASM_EXPORT float tf_chain_tuner_confidence(void* opaque) noexcept {
    return opaque == nullptr ? 0.0F : as_chain(opaque)->tuner_reading().confidence;
}

TABLETFX_WASM_EXPORT void tf_chain_reset(void* opaque) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->reset();
    }
}

TABLETFX_WASM_EXPORT void tf_chain_reset_modulation_phase(void* opaque) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->reset_modulation_phase();
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_compressor(
    void* opaque, float threshold_db, float ratio, float knee_db, float attack_ms,
    float release_ms, float makeup_db, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_compressor(threshold_db, ratio, knee_db, attack_ms,
                                               release_ms, makeup_db, mix);
    }
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_compressor_sidechain_source(
    void* opaque, std::uint32_t source) noexcept {
    return opaque != nullptr &&
            as_chain(opaque)->set_compressor_sidechain_source(source)
        ? 1U
        : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_set_pedal_compressor_sidechain_source(
    void* opaque, std::uint32_t source) noexcept {
    return opaque != nullptr &&
            as_chain(opaque)->set_pedal_compressor_sidechain_source(source)
        ? 1U
        : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_set_optical_compressor_sidechain_source(
    void* opaque, std::uint32_t source) noexcept {
    return opaque != nullptr &&
            as_chain(opaque)->set_optical_compressor_sidechain_source(source)
        ? 1U
        : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_set_fet_compressor_sidechain_source(
    void* opaque, std::uint32_t source) noexcept {
    return opaque != nullptr &&
            as_chain(opaque)->set_fet_compressor_sidechain_source(source)
        ? 1U
        : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_set_multiband_compressor_sidechain_source(
    void* opaque, std::uint32_t source) noexcept {
    return opaque != nullptr &&
            as_chain(opaque)->set_multiband_compressor_sidechain_source(source)
        ? 1U
        : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_set_fast_hard_gate_sidechain_source(
    void* opaque, std::uint32_t source) noexcept {
    return opaque != nullptr &&
            as_chain(opaque)->set_fast_hard_gate_sidechain_source(source)
        ? 1U
        : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_noise_gate_sidechain_source(
    void* opaque, std::uint32_t source) noexcept {
    return opaque != nullptr &&
            as_chain(opaque)->set_noise_gate_sidechain_source(source)
        ? 1U
        : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_auto_swell_sidechain_source(
    void* opaque, std::uint32_t source) noexcept {
    return opaque != nullptr &&
            as_chain(opaque)->set_auto_swell_sidechain_source(source)
        ? 1U
        : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_gate_expander_sidechain_source(
    void* opaque, std::uint32_t source) noexcept {
    return opaque != nullptr &&
            as_chain(opaque)->set_gate_expander_sidechain_source(source)
        ? 1U
        : 0U;
}

TABLETFX_WASM_EXPORT void tf_chain_set_optical_compressor(
    void* opaque, float threshold_db, float ratio, float knee_db,
    float attack_ms, float release_ms, float program_release_ms,
    float rms_window_ms, float makeup_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_optical_compressor(
            threshold_db, ratio, knee_db, attack_ms, release_ms,
            program_release_ms, rms_window_ms, makeup_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_fet_compressor(
    void* opaque, float threshold_db, float ratio, float knee_db,
    float attack_ms, float release_ms, float makeup_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_fet_compressor(
            threshold_db, ratio, knee_db, attack_ms, release_ms, makeup_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_guitar_graphic_eq(
    void* opaque, std::uint32_t layout, float gain_1_db, float gain_2_db,
    float gain_3_db, float gain_4_db, float gain_5_db, float gain_6_db,
    float gain_7_db, float gain_8_db, float gain_9_db, float gain_10_db,
    std::uint32_t q_mode, float master_q,
    std::uint32_t outer_band_mode) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_guitar_graphic_eq(
            layout, gain_1_db, gain_2_db, gain_3_db, gain_4_db, gain_5_db,
            gain_6_db, gain_7_db, gain_8_db, gain_9_db, gain_10_db,
            q_mode, master_q, outer_band_mode);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_bass_graphic_eq(
    void* opaque, std::uint32_t layout, float gain_1_db, float gain_2_db,
    float gain_3_db, float gain_4_db, float gain_5_db, float gain_6_db,
    float gain_7_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_bass_graphic_eq(
            layout, gain_1_db, gain_2_db, gain_3_db, gain_4_db, gain_5_db,
            gain_6_db, gain_7_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_shelf_tilt_eq(
    void* opaque, std::uint32_t mode, float frequency_hz, float gain_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_shelf_tilt_eq(mode, frequency_hz, gain_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_room_reverb(
    void* opaque, std::uint32_t size, float decay_seconds, float pre_delay_ms,
    float damping_hz, float mix, float level_db,
    std::uint32_t spillover, std::uint32_t tail_mode, float gate_threshold_db,
    float gate_attenuation_db, float gate_hysteresis_db, float gate_attack_ms,
    float gate_hold_ms, float gate_release_ms,
    float diffuse_percent, float low_eq_db, float high_eq_db,
    std::uint32_t frequency_dependent_decay, float crossover_hz,
    float low_freq_time_seconds, float high_freq_time_seconds,
    std::uint32_t dispersion_enabled, float room_size_percent) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_room_reverb(
            size, decay_seconds, pre_delay_ms, damping_hz, mix, level_db,
            spillover, tail_mode, gate_threshold_db, gate_attenuation_db,
            gate_hysteresis_db, gate_attack_ms, gate_hold_ms, gate_release_ms,
            diffuse_percent, low_eq_db, high_eq_db,
            frequency_dependent_decay, crossover_hz,
            low_freq_time_seconds, high_freq_time_seconds,
            dispersion_enabled, room_size_percent);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_hall_reverb(
    void* opaque, float decay_seconds, float pre_delay_ms, float damping_hz,
    float low_cut_hz, float mix, float level_db,
    std::uint32_t spillover, std::uint32_t global_mix_enabled,
    float global_mix_offset, std::uint32_t ducking_enabled,
    float ducking_threshold_db, float ducking_amount_db,
    float ducking_attack_ms, float ducking_release_ms,
    float diffuse_percent, float hall_size_percent,
    float low_eq_db, float high_eq_db,
    std::uint32_t dispersion_enabled,
    float modulation_depth_percent) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_hall_reverb(
            decay_seconds, pre_delay_ms, damping_hz, low_cut_hz, mix, level_db,
            spillover, global_mix_enabled, global_mix_offset, ducking_enabled,
            ducking_threshold_db, ducking_amount_db, ducking_attack_ms,
            ducking_release_ms, diffuse_percent, hall_size_percent,
            low_eq_db, high_eq_db, dispersion_enabled,
            modulation_depth_percent);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_plate_reverb(
    void* opaque, float decay_seconds, float pre_delay_ms, float damping_hz,
    float diffusion, float balance, float mix, float level_db,
    std::uint32_t spillover, float low_tone_db, float high_tone_db,
    float low_damp_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_plate_reverb(
            decay_seconds, pre_delay_ms, damping_hz, diffusion, balance, mix,
            level_db, spillover, low_tone_db, high_tone_db, low_damp_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_spring_reverb(
    void* opaque, float decay_seconds, float pre_delay_ms, float damping_hz,
    float dwell, float mix, float level_db,
    std::uint32_t spillover, std::uint32_t spring_count,
    std::uint32_t tank_topology, float scattering,
    float wet_tone_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_spring_reverb(
            decay_seconds, pre_delay_ms, damping_hz, dwell, mix, level_db,
            spillover, spring_count, tank_topology, scattering, wet_tone_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_auto_swell(
    void* opaque, float threshold_db, float attack_ms, float release_ms,
    float hysteresis_db, std::uint32_t taper, float volume) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_auto_swell(
            threshold_db, attack_ms, release_ms, hysteresis_db, taper, volume);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_rotary_speaker(
    void* opaque, float rate_hz, std::uint32_t tempo_sync, float tempo_bpm,
    float beats_per_rotation, std::uint32_t speed, float slow_speed_multiplier,
    float drive, float hi_depth, float high_level, float low_depth,
    float rotor_length, float low_rate_multi, float low_time_constant_ms,
    float hi_time_constant_ms, float low_mic_spacing,
    float high_mic_spacing, float mic_distance,
    float stereo_spread, float mix, float level, float balance,
    std::uint32_t input_select, float tone_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_rotary_speaker(
            rate_hz, tempo_sync, tempo_bpm, beats_per_rotation, speed,
            slow_speed_multiplier, drive, hi_depth, high_level, low_depth,
            rotor_length, low_rate_multi, low_time_constant_ms,
            hi_time_constant_ms, low_mic_spacing, high_mic_spacing,
            mic_distance, stereo_spread,
            mix, level, balance, input_select, tone_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_ring_modulator(
    void* opaque, std::uint32_t type, float frequency_hz,
    float frequency_multiplier, float high_cut_hz, float mix,
    std::uint32_t pitch_tracking, std::uint32_t tracking_mode) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_ring_modulator(
            type, frequency_hz, frequency_multiplier, high_cut_hz, mix,
            pitch_tracking, tracking_mode);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_rhythmic_slicer(
    void* opaque, std::uint32_t tempo_sync, float tempo_bpm,
    std::uint32_t division, float rate_hz, float depth, float shape,
    float attack_ms, float release_ms, float phase,
    float step_1, float step_2, float step_3, float step_4,
    float step_5, float step_6, float step_7, float step_8,
    float step_9, float step_10, float step_11, float step_12,
    float step_13, float step_14, float step_15, float step_16) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_rhythmic_slicer(
            tempo_sync, tempo_bpm, division, rate_hz, depth, shape,
            attack_ms, release_ms, phase,
            {step_1, step_2, step_3, step_4, step_5, step_6, step_7, step_8,
             step_9, step_10, step_11, step_12, step_13, step_14, step_15,
             step_16});
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_step_filter(
    void* opaque, std::uint32_t tempo_sync, float tempo_bpm,
    std::uint32_t division, float rate_hz, std::uint32_t mode,
    float minimum_cutoff_hz, float maximum_cutoff_hz, float resonance_q,
    float depth, float shape, float smoothing_ms, float mix, float phase,
    float step_1, float step_2, float step_3, float step_4,
    float step_5, float step_6, float step_7, float step_8,
    float step_9, float step_10, float step_11, float step_12,
    float step_13, float step_14, float step_15, float step_16) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_step_filter(
            tempo_sync, tempo_bpm, division, rate_hz, mode,
            minimum_cutoff_hz, maximum_cutoff_hz, resonance_q, depth, shape,
            smoothing_ms, mix, phase,
            {step_1, step_2, step_3, step_4, step_5, step_6, step_7, step_8,
             step_9, step_10, step_11, step_12, step_13, step_14, step_15,
             step_16});
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_asheville_pattrn(
    void* opaque, std::uint32_t bank, std::uint32_t pattern,
    float band_level_1, float band_level_2, float band_level_3,
    float band_level_4, float band_level_5, float band_level_6,
    float band_level_7, float band_level_8, float drive_db,
    float output_db, float mix, float pattern_rate_hz,
    float resonance_q, float envelope_shape, float smoothing_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_asheville_pattrn(
            bank, pattern, band_level_1, band_level_2, band_level_3,
            band_level_4, band_level_5, band_level_6, band_level_7,
            band_level_8, drive_db, output_db, mix, pattern_rate_hz,
            resonance_q, envelope_shape, smoothing_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_filters(void* opaque, float high_pass_hz,
                                              float low_pass_hz) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_filters(high_pass_hz, low_pass_hz);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_pedal_compressor(
    void* opaque, float sensitivity, float sustain, float attack,
    float level_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_pedal_compressor(sensitivity, sustain, attack,
                                                     level_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_noise_gate(
    void* opaque, float threshold_db, float attenuation_db,
    float hysteresis_db, float attack_ms, float hold_ms,
    float release_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_noise_gate(threshold_db, attenuation_db,
                                              hysteresis_db, attack_ms,
                                              hold_ms, release_ms);
    }
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_pre_pedal_pitch(
    void* opaque, std::uint32_t mode, std::int32_t semitones,
    float dry_percent, float down_percent, float up_percent) noexcept {
    return opaque != nullptr &&
            as_chain(opaque)->configure_pre_pedal_pitch(
                mode, semitones, dry_percent, down_percent, up_percent)
        ? 1U
        : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_pre_pedal_pitch_memory_bytes(
    void* opaque) noexcept {
    return opaque != nullptr
        ? static_cast<std::uint32_t>(
              as_chain(opaque)->pre_pedal_pitch_memory_bytes())
        : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_pre_pedal_pitch_latency_samples(
    void* opaque) noexcept {
    return opaque != nullptr
        ? as_chain(opaque)->pre_pedal_pitch_latency_samples()
        : 0U;
}

TABLETFX_WASM_EXPORT void tf_chain_set_fast_hard_gate(
    void* opaque, float threshold_db, float floor_db, float hysteresis_db,
    float attack_ms, float hold_ms, float release_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_fast_hard_gate(
            threshold_db, floor_db, hysteresis_db, attack_ms, hold_ms,
            release_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_gate_expander(
    void* opaque, float mode, float threshold_db, float ratio,
    float attenuation_db, float attack_ms, float release_ms, float hold_ms,
    float knee_db, float detector, float sidechain, float low_cut_hz,
    float high_cut_hz) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_gate_expander(
            mode, threshold_db, ratio, attenuation_db, attack_ms, release_ms,
            hold_ms, knee_db, detector, sidechain, low_cut_hz, high_cut_hz);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_adaptive_noise_reducer(
    void* opaque, float line_frequency, float strength_percent,
    float learn_below_dbfs, float quiet_hold_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_adaptive_noise_reducer(
            line_frequency, strength_percent, learn_below_dbfs,
            quiet_hold_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_plex_verb(
    void* opaque, float reverb_size, float decay_seconds,
    float mix_percent, float spillover) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_plex_verb(
            reverb_size, decay_seconds, mix_percent, spillover);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_shimmer_verb(
    void* opaque, float size, float decay_seconds, float intensity,
    float direction, float mix_percent, float pitch_shift,
    float spillover) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_project_shimmer_verb(
            size, decay_seconds, intensity, direction, mix_percent,
            pitch_shift, spillover);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_xr1_wow_flutter(
    void* opaque, float wow_rate_hz, float wow_depth_ms,
    float flutter_rate_hz, float flutter_depth_ms,
    float mix_percent) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_project_xr1_wow_flutter(
            wow_rate_hz, wow_depth_ms, flutter_rate_hz,
            flutter_depth_ms, mix_percent);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_muff_fuzz(
    void* opaque, float sustain, float level_db, float tone,
    float clean_blend, float mids) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_muff_fuzz(
            sustain, level_db, tone, clean_blend, mids);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_glooper(
    void* opaque,
    float lane0_rate, float lane0_level, float lane0_reverse,
    float lane0_frozen, float lane0_overdub,
    float lane1_rate, float lane1_level, float lane1_reverse,
    float lane1_frozen, float lane1_overdub,
    float lane0_time_seconds, float lane1_time_seconds,
    float pitch_shift_semitones) noexcept {
    if (opaque != nullptr) {
        const std::array<float, 13> values{
            lane0_rate, lane0_level, lane0_reverse, lane0_frozen,
            lane0_overdub, lane1_rate, lane1_level, lane1_reverse,
            lane1_frozen, lane1_overdub,
            lane0_time_seconds, lane1_time_seconds, pitch_shift_semitones};
        as_chain(opaque)->configure_glooper(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_ladder_filter(
    void* opaque, float mode, float order, float cutoff_control,
    float lfo_waveform, float cutoff_hz, float start_frequency_hz,
    float stop_frequency_hz, float resonance, float drive_db,
    float bass_compensation, float mix, float lfo_rate_hz,
    float lfo_phase, float lfo_duty_percent, float touch_sensitivity,
    float touch_attack_ms, float touch_release_ms, float touch_emphasis,
    float touch_sweep_shape, float smoothing_ms) noexcept {
    if (opaque != nullptr) {
        const std::array<float, 20> values{
            mode, order, cutoff_control, lfo_waveform, cutoff_hz,
            start_frequency_hz, stop_frequency_hz, resonance, drive_db,
            bass_compensation, mix, lfo_rate_hz, lfo_phase, lfo_duty_percent,
            touch_sensitivity, touch_attack_ms, touch_release_ms,
            touch_emphasis, touch_sweep_shape, smoothing_ms};
        as_chain(opaque)->configure_ladder_filter(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_stereo_harmonic_tremolo(
    void* opaque, float rate_hz, float depth, float crossover_hz,
    float stereo_width, float mix, float smoothing_ms) noexcept {
    if (opaque != nullptr) {
        const std::array<float, 6> values{
            rate_hz, depth, crossover_hz, stereo_width, mix, smoothing_ms};
        as_chain(opaque)->configure_stereo_harmonic_tremolo(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_ratchet(
    void* opaque, float time_seconds, float fx_level, float level,
    float operation) noexcept {
    if (opaque != nullptr) {
        const std::array<float, 4> values{
            time_seconds, fx_level, level, operation};
        as_chain(opaque)->configure_ratchet(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_nonlinear_reverb(
    void* opaque, float decay_seconds, float predelay_ms, float shape,
    float late_dry, float mix, float level_db, float diffusion,
    float low_cut_hz, float high_cut_hz, float mod, float rate_hz,
    float spread, float trails) noexcept {
    if (opaque != nullptr) {
        const std::array<float, 13> values{
            decay_seconds, predelay_ms, shape, late_dry, mix, level_db,
            diffusion, low_cut_hz, high_cut_hz, mod, rate_hz, spread, trails};
        as_chain(opaque)->configure_nonlinear_reverb(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_heliosphere_delay(
    void* opaque, float time_ms, float feedback, float rate_hz,
    float depth_ms, float mix, float level_db, float scale,
    float reverb_mix, float reverb_decay_seconds, float headroom_db,
    float trails) noexcept {
    if (opaque != nullptr) {
        const std::array<float, 11> values{
            time_ms, feedback, rate_hz, depth_ms, mix, level_db, scale,
            reverb_mix, reverb_decay_seconds, headroom_db, trails};
        as_chain(opaque)->configure_heliosphere_delay(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_dynamic_bloom(
    void* opaque, float decay_seconds, float infinite_decay, float rise_time,
    float duck_amount, float duck_threshold_db, float duck_attack_ms,
    float duck_release_ms, float predelay_ms, float damping_hz,
    float mot_rate_hz, float low_freq_hz, float low_gain_db,
    float low_cut_hz, float high_cut_hz, float diffusion, float mix,
    float level_db, float trails) noexcept {
    if (opaque != nullptr) {
        const std::array<float, 18> values{
            decay_seconds, infinite_decay, rise_time, duck_amount,
            duck_threshold_db, duck_attack_ms, duck_release_ms, predelay_ms,
            damping_hz, mot_rate_hz, low_freq_hz, low_gain_db, low_cut_hz,
            high_cut_hz, diffusion, mix, level_db, trails};
        as_chain(opaque)->configure_dynamic_bloom(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_crystal_echoes(
    void* opaque,
    float shift_1, float shift_2, float detune_1, float detune_2,
    float delay_1_ms, float delay_2_ms, float splice_1_ms, float splice_2_ms,
    float delay_1_beats, float delay_2_beats,
    float splice_1_beats, float splice_2_beats,
    float feedback_1, float feedback_2,
    float level_1, float level_2, float pan_1, float pan_2,
    float delay_1_sync, float delay_2_sync,
    float splice_1_sync, float splice_2_sync,
    float tempo_bpm, float crossfade_ms, float diffusion,
    float diffusion_time_ms, float mix, float output_level,
    float feedback_mode, float direction) {
    if (opaque != nullptr) {
        const std::array<float, 30> values{
            shift_1, shift_2, detune_1, detune_2,
            delay_1_ms, delay_2_ms, splice_1_ms, splice_2_ms,
            delay_1_beats, delay_2_beats, splice_1_beats, splice_2_beats,
            feedback_1, feedback_2, level_1, level_2, pan_1, pan_2,
            delay_1_sync, delay_2_sync, splice_1_sync, splice_2_sync,
            tempo_bpm, crossfade_ms, diffusion, diffusion_time_ms, mix,
            output_level, feedback_mode, direction};
        as_chain(opaque)->configure_crystal_echoes(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_crisscross_delay(
    void* opaque, float time_a_ms, float time_b_ms,
    float feedback_a, float feedback_b, float pan_a, float pan_b,
    float crossfeed, float headroom_db, float mod_rate_hz,
    float mod_depth_ms, float shape, float phase_degrees,
    float bit_depth, float sample_rate_hz, float low_cut_hz,
    float high_cut_hz, float level_db, float mix_percent, float trails) {
    if (opaque != nullptr) {
        const std::array<float, 19> values{
            time_a_ms, time_b_ms, feedback_a, feedback_b, pan_a, pan_b,
            crossfeed, headroom_db, mod_rate_hz, mod_depth_ms, shape,
            phase_degrees, bit_depth, sample_rate_hz, low_cut_hz,
            high_cut_hz, level_db, mix_percent, trails};
        as_chain(opaque)->configure_crisscross_delay(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_tesselator_delay(
    void* opaque, float first_ms, float last_ms, float steps,
    float direction, float boomerang, float ramp, float speed_percent,
    float pitch_semitones, float hp_filter_hz, float lp_filter_hz,
    float fx_level_db, float level_db, float operation,
    float transition_ms) {
    if (opaque != nullptr) {
        const std::array<float, 14> values{
            first_ms, last_ms, steps, direction, boomerang, ramp,
            speed_percent, pitch_semitones, hp_filter_hz, lp_filter_hz,
            fx_level_db, level_db, operation, transition_ms};
        as_chain(opaque)->configure_tesselator_delay(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_acoustic_simulator(
    void* opaque, float character, float body_db, float hollow_db,
    float attack_db, float mix, float level_db, float smoothing_ms) {
    if (opaque != nullptr) {
        const std::array<float, 7> values{
            character, body_db, hollow_db, attack_db, mix, level_db,
            smoothing_ms};
        as_chain(opaque)->configure_acoustic_simulator(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_bass_attack_softener(
    void* opaque, float sensitivity, float softening, float tone_hz,
    float mix, float level_db, float smoothing_ms) {
    if (opaque != nullptr) {
        const std::array<float, 6> values{
            sensitivity, softening, tone_hz, mix, level_db, smoothing_ms};
        as_chain(opaque)->configure_bass_attack_softener(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_pick_burst(
    void* opaque, float threshold_db, float decay_ms, float power,
    float tone_hz, float mix, float level_db) {
    if (opaque != nullptr) {
        const std::array<float, 6> values{
            threshold_db, decay_ms, power, tone_hz, mix, level_db};
        as_chain(opaque)->configure_pick_burst(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_porta_box424(
    void* opaque, float gain1_db, float gain2_db, float bass_db,
    float treble_db, float level_db) {
    if (opaque != nullptr) {
        const std::array<float, 5> values{
            gain1_db, gain2_db, bass_db, treble_db, level_db};
        as_chain(opaque)->configure_porta_box424(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_prime_eleven_reverb(
    void* opaque, float decay_seconds, float tone, float pre_delay_ms,
    float mix, float tails) {
    if (opaque != nullptr) {
        const std::array<float, 5> values{
            decay_seconds, tone, pre_delay_ms, mix, tails};
        as_chain(opaque)->configure_prime_eleven_reverb(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_prime_bbd_delay(
    void* opaque, float mode, float delay_ms, float feedback, float mix) {
    if (opaque != nullptr) {
        const std::array<float, 4> values{mode, delay_ms, feedback, mix};
        as_chain(opaque)->configure_prime_bbd_delay(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_reverse_reverb(
    void* opaque, float mix, float size_seconds, float diffuse,
    float pitch_cents, float pitch_decay, float response,
    float mod_rate_hz, float mod_depth, float high_cut_hz,
    float low_cut_hz, float spillover) {
    if (opaque != nullptr) {
        const std::array<float, 11> values{
            mix, size_seconds, diffuse, pitch_cents, pitch_decay, response,
            mod_rate_hz, mod_depth, high_cut_hz, low_cut_hz, spillover};
        as_chain(opaque)->configure_reverse_reverb(values.data());
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_barber_pole_phaser(
    void* opaque, float rate_hz, float tempo_sync, float tempo_bpm,
    float depth, float feedback, float manual, float filter_q,
    float sweep_direction) {
    if (opaque != nullptr) {
        const std::array<float, 8> values{
            rate_hz, tempo_sync, tempo_bpm, depth, feedback, manual,
            filter_q, sweep_direction};
        as_chain(opaque)->configure_barber_pole_phaser(values.data());
    }
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_glooper_command(
    void* opaque, std::uint32_t lane, std::uint32_t command) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->glooper_command(lane, command)
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT void tf_chain_set_volume_pedal(
    void* opaque, float position, float minimum_db, float maximum_db,
    std::uint32_t taper) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_volume_pedal(position, minimum_db,
                                                 maximum_db, taper);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_limiter(
    void* opaque, float ceiling_db, float release_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_limiter(ceiling_db, release_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_notch_filter(
    void* opaque, float frequency_hz, float q, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_notch_filter(frequency_hz, q, mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_formant_filter(
    void* opaque, float vowel_position, float resonance_q, float mix,
    float level_db, float morph_mode, float start_vowel, float middle_vowel,
    float end_vowel, float control_percent, float balance_percent,
    float control_source_mode, float control_lfo_waveform,
    float control_lfo_rate_hz, float control_lfo_min_percent,
    float control_lfo_max_percent, float bypass_mode,
    float expression_position) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_formant_filter(
            vowel_position, resonance_q, mix, level_db, morph_mode, start_vowel,
            middle_vowel, end_vowel, control_percent, balance_percent,
            control_source_mode, control_lfo_waveform, control_lfo_rate_hz,
            control_lfo_min_percent, control_lfo_max_percent, bypass_mode,
            expression_position);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_harmonic_resonator(
    void* opaque, float root_frequency_hz, float decay_seconds,
    float brightness, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_harmonic_resonator(
            root_frequency_hz, decay_seconds, brightness, mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multiband_crossover(
    void* opaque, float low_mid_hz, float mid_high_hz,
    std::uint32_t slope, std::uint32_t auto_attack_release,
    float output_level_db, float balance_percent,
    std::uint32_t bypass_mode, float cross_band_link) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multiband_crossover(
            low_mid_hz, mid_high_hz, slope, auto_attack_release,
            output_level_db, balance_percent, bypass_mode,
            cross_band_link);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multiband_low_band_audio_high_pass(
    void* opaque, std::uint32_t enabled) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multiband_low_band_audio_high_pass(
            enabled);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multiband_peak_maximize(
    void* opaque, std::uint32_t enabled) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multiband_peak_maximize(enabled);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multiband_mix(
    void* opaque, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multiband_mix(mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multiband_band(
    void* opaque, std::uint32_t band, float threshold_db, float ratio,
    float knee_db, float attack_ms, float release_ms, float level_db,
    std::uint32_t detector, std::uint32_t mute) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multiband_band(
            band, threshold_db, ratio, knee_db, attack_ms, release_ms,
            level_db, detector, mute);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multiband_harmonic_mode(
    void* opaque, std::uint32_t band, std::uint32_t mode) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multiband_harmonic_mode(band, mode);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_bit_crusher(
    void* opaque, std::uint32_t bit_depth,
    std::uint32_t sample_rate_divisor, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_bit_crusher(
            bit_depth, sample_rate_divisor, mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_reverse_delay(
    void* opaque, float time_ms, float feedback, float mix,
    float crossfade_ms, std::uint32_t time_mode, std::uint32_t division,
    float tempo_bpm, float low_cut_hz, float high_cut_hz,
    float forward_level, std::uint32_t spillover) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_reverse_delay(time_ms, feedback, mix,
            crossfade_ms, time_mode, division, tempo_bpm, low_cut_hz,
            high_cut_hz, forward_level, spillover != 0U);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_reverse_delay_run(
    void* opaque, std::uint32_t running) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->set_reverse_delay_running(running != 0U);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_restart_reverse_delay(void* opaque) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->trigger_reverse_delay_restart();
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_ducking_delay(
    void* opaque, float time_ms, float feedback, float mix,
    float threshold_db, float attenuation_db, float release_ms,
    std::uint32_t spillover, std::uint32_t time_mode, float tempo_bpm,
    std::uint32_t tap_division, float low_cut_hz, float high_cut_hz,
    float mod_rate_hz, float mod_depth_ms,
    std::uint32_t modulation_mode) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_ducking_delay(
            time_ms, feedback, mix, threshold_db, attenuation_db, release_ms,
            spillover, time_mode, tempo_bpm, tap_division, low_cut_hz,
            high_cut_hz, mod_rate_hz, mod_depth_ms, modulation_mode);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_modulated_delay(
    void* opaque, float time_ms, float feedback, float mix,
    float rate_hz, float depth_ms, std::uint32_t waveform,
    float spread_degrees, float trigger_threshold_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_modulated_delay(
            time_ms, feedback, mix, rate_hz, depth_ms, waveform,
            spread_degrees, trigger_threshold_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_fender_memory_delay(
    void* opaque, float time_ms, float feedback, float mix, float rate_hz,
    float depth_ms, std::uint32_t waveform, float spread_degrees,
    float trigger_threshold_db, float input_gain_db, float grit_percent,
    std::uint32_t mode, std::uint32_t spillover, float right_time_ms,
    std::uint32_t independent_stereo_times) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_fender_memory_delay(
            time_ms, feedback, mix, rate_hz, depth_ms, waveform,
            spread_degrees, trigger_threshold_db, input_gain_db,
            grit_percent, mode, spillover, right_time_ms,
            independent_stereo_times);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_filtered_delay(
    void* opaque, float time_ms, float feedback, float mix,
    float low_cut_hz, float high_cut_hz, std::uint32_t time_mode,
    float tempo_bpm, std::uint32_t division) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_filtered_delay(
            time_ms, feedback, mix, low_cut_hz, high_cut_hz, time_mode,
            tempo_bpm, division);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_sweep_delay(
    void* opaque, float time_ms, float feedback, float mix,
    float start_hz, float stop_hz, float resonance_q, float rate_hz,
    std::uint32_t waveform, float phase_degrees,
    std::uint32_t filter_type, std::uint32_t rate_mode,
    float tempo_bpm, std::uint32_t division) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_sweep_delay(
            time_ms, feedback, mix, start_hz, stop_hz, resonance_q,
            rate_hz, waveform, phase_degrees, filter_type, rate_mode,
            tempo_bpm, division);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_wah(
    void* opaque, float position, float minimum_hz, float maximum_hz,
    float resonance_q, float level_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_wah(position, minimum_hz, maximum_hz,
                                        resonance_q, level_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_envelope_wah(
    void* opaque, float sensitivity, float minimum_hz, float maximum_hz,
    float resonance_q, float level_db, float attack_ms, float release_ms,
    float smoothing_ms, std::uint32_t direction, std::uint32_t filter_mode,
    std::uint32_t voicing) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_envelope_wah(
            sensitivity, minimum_hz, maximum_hz, resonance_q, level_db,
            attack_ms, release_ms, smoothing_ms, direction, filter_mode,
            voicing);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_tremolo(
    void* opaque, float rate_hz, float depth, std::uint32_t waveform,
    std::uint32_t tempo_sync, float tempo_bpm, float beats_per_cycle,
    float lfo_clip_percent, float duty_cycle_percent,
    float ducking_amount, float start_phase_degrees,
    std::uint32_t start_phase_on_engage, float shape_percent) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_tremolo(rate_hz, depth, waveform,
                                            tempo_sync, tempo_bpm,
                                            beats_per_cycle, lfo_clip_percent,
                                            duty_cycle_percent,
                                            ducking_amount,
                                            start_phase_degrees,
                                            start_phase_on_engage,
                                            shape_percent);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_harmonic_tremolo(
    void* opaque, float rate_hz, float depth, float crossover_hz,
    std::uint32_t waveform, std::uint32_t tempo_sync, float tempo_bpm,
    float beats_per_cycle, std::uint32_t stereo_alternation,
    float smoothing_ms, std::uint32_t mode) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_harmonic_tremolo(
            rate_hz, depth, crossover_hz, waveform, tempo_sync, tempo_bpm,
            beats_per_cycle, stereo_alternation, smoothing_ms, mode);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_auto_swell_delay(
    void* opaque, float time_ms, float feedback, float mix,
    std::uint32_t time_mode, std::uint32_t tap_division, float tempo_bpm,
    float swell_ms, float mod, float tone, float sense_db,
    std::uint32_t taper, std::uint32_t dry, std::uint32_t spillover) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_auto_swell_delay(
            time_ms, feedback, mix, time_mode, tap_division, tempo_bpm,
            swell_ms, mod, tone, sense_db, taper, dry, spillover);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_chorus(
    void* opaque, float rate_hz, float base_delay_ms,
    float depth_ms, float mix, std::uint32_t tempo_sync,
    float tempo_bpm, std::uint32_t number_of_voices, float low_cut_hz,
    float high_cut_hz, float stereo_width,
    std::uint32_t phase_reverse,
    std::uint32_t global_mix_enabled, float global_mix_offset) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_chorus(rate_hz, base_delay_ms, depth_ms,
                                           mix, tempo_sync, tempo_bpm,
                                           number_of_voices, low_cut_hz,
                                           high_cut_hz, stereo_width,
                                           phase_reverse,
                                           global_mix_enabled, global_mix_offset);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_chorus_min_range(
    void* opaque, float rate_hz, float minimum_delay_ms,
    float delay_range_ms, float mix, std::uint32_t tempo_sync,
    float tempo_bpm, std::uint32_t number_of_voices, float low_cut_hz,
    float high_cut_hz, float stereo_width,
    std::uint32_t phase_reverse,
    std::uint32_t global_mix_enabled, float global_mix_offset) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_chorus_min_range(
            rate_hz, minimum_delay_ms, delay_range_ms, mix, tempo_sync,
            tempo_bpm, number_of_voices, low_cut_hz, high_cut_hz,
            stereo_width, phase_reverse, global_mix_enabled,
            global_mix_offset);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_chorus_lfo1_sync(
    void* opaque, std::uint32_t enabled) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_chorus_lfo1_sync(enabled);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_chorus_lfo_phase(
    void* opaque, float phase_degrees) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_chorus_lfo_phase(phase_degrees);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_chorus_right_delay_width(
    void* opaque, float width_percent) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_chorus_right_delay_width(width_percent);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_dimension_chorus(
    void* opaque, std::uint32_t version, std::uint32_t mode,
    float mix, float level_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_dimension_chorus(version, mode, mix, level_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_tone_master_pro_3d_chorus(
    void* opaque, std::uint32_t mode) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_tone_master_pro_3d_chorus(mode);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_fractal_surround_delay(
    void* opaque, float time_ms, float master_time_percent,
    float right_time_ratio_percent, float feedback_left_percent,
    float feedback_right_percent, float master_feedback_percent,
    float rotation_percent, float width_percent, float mix_percent,
    float level_db, std::uint32_t global_mix_enabled,
    float global_mix_offset) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_fractal_surround_delay(
            time_ms, master_time_percent, right_time_ratio_percent,
            feedback_left_percent, feedback_right_percent,
            master_feedback_percent, rotation_percent, width_percent,
            mix_percent, level_db, global_mix_enabled, global_mix_offset);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_triple_double_chorus(
    void* opaque, std::uint32_t preset_switch, std::uint32_t manual_switch,
    float rate_hz, float left_depth_ms, float center_depth_ms,
    float right_depth_ms, float feedback, float sparkle,
    std::uint32_t stereo_switch) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_triple_double_chorus(
            preset_switch, manual_switch, rate_hz, left_depth_ms,
            center_depth_ms, right_depth_ms, feedback, sparkle,
            stereo_switch);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_four_band_resonator(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_four_band_resonator(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_diatonic_harmonizer(
    void* opaque, float mix, float pitch_interval, std::uint32_t key,
    std::uint32_t scale, float tone_hz, float delay_ms, float feedback,
    std::uint32_t tap_division, float tempo_bpm) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_diatonic_harmonizer(
            mix, pitch_interval, key, scale, tone_hz, delay_ms, feedback,
            tap_division, tempo_bpm);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_diatonic_custom_scale(
    void* opaque, std::uint32_t note_count, std::uint32_t note_0,
    std::uint32_t note_1, std::uint32_t note_2, std::uint32_t note_3,
    std::uint32_t note_4, std::uint32_t note_5, std::uint32_t note_6,
    std::uint32_t note_7) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_diatonic_custom_scale(
            note_count, note_0, note_1, note_2, note_3, note_4, note_5, note_6,
            note_7);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_pitch_arpeggiator(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_pitch_arpeggiator(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_mono_guitar_synth(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_mono_guitar_synth(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_note_generator(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_note_generator(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_four_osc_generator(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_four_osc_generator(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_poly_detune(
    void* opaque, std::uint32_t voice_count, float rate_hz, float depth_ms,
    float width, float mix, float level_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_poly_detune(
            voice_count, rate_hz, depth_ms, width, mix, level_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_pedal_detune(
    void* opaque, std::uint32_t mode, float position) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_pedal_detune(mode, position);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_mutant_filter(
    void* opaque, std::uint32_t mode, float sensitivity,
    float minimum_hz, float maximum_hz, float resonance_q,
    float level_db, float attack_ms, float release_ms,
    float smoothing_ms, std::uint32_t direction) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_mutant_filter(
            mode, sensitivity, minimum_hz, maximum_hz, resonance_q,
            level_db, attack_ms, release_ms, smoothing_ms, direction);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_fractal_chromatic_pitch(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_fractal_chromatic_pitch(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_fractal_diatonic(
    void* opaque, int voice_count, int key, int scale, float mix,
    float glide_ms, int learn, int pitch_quantize_mode) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_fractal_diatonic(
            voice_count, key, scale, mix, glide_ms, learn,
            pitch_quantize_mode);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_fractal_diatonic_external_guide(
    void* opaque, int enabled) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->set_fractal_diatonic_external_guide(enabled != 0);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_fractal_diatonic_custom_scale(
    void* opaque, int note_count, int n0, int n1, int n2, int n3,
    int n4, int n5, int n6, int n7) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_fractal_diatonic_custom_scale(
            note_count, n0, n1, n2, n3, n4, n5, n6, n7);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_fractal_diatonic_voice(
    void* opaque, int voice, int harmony_steps, float detune_cents,
    float level, float pan, float delay_ms, float feedback) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_fractal_diatonic_voice(
            voice, harmony_steps, detune_cents, level, pan, delay_ms,
            feedback);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_fractal_custom_shifter(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_fractal_custom_shifter(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_fractal_three_voice_synth(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_fractal_three_voice_synth(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_enhancer(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_enhancer(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_resonant_delay(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_resonant_delay(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_grain_delay(
    void* opaque, float time_ms, float feedback, float mix,
    float grain_size_ms, std::uint32_t overlap, float pitch_semitones,
    float spray_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_grain_delay(
            time_ms, feedback, mix, grain_size_ms, overlap,
            pitch_semitones, spray_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_pitch_feedback_delay(
    void* opaque, float time_ms, float feedback, float mix,
    float pitch_semitones) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_pitch_feedback_delay(
            time_ms, feedback, mix, pitch_semitones);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_feedback_generator(
    void* opaque, std::uint32_t type, float gain, float attack_ms,
    float release_ms, std::uint32_t dry_kill, float dry_level,
    float silence_threshold_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_feedback_generator(
            type, gain, attack_ms, release_ms, dry_kill, dry_level,
            silence_threshold_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_feedbacker(
    void* opaque, float type, float gain, float attack_ms, float release_ms,
    float dry_kill, float dry_level, float silence_threshold_db,
    float onset_threshold_db, float offset_threshold_db,
    float trails_on_bypass) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_feedbacker(
            type, gain, attack_ms, release_ms, dry_kill, dry_level,
            silence_threshold_db, onset_threshold_db, offset_threshold_db,
            trails_on_bypass);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_retrigger_feedbacker(void* opaque) noexcept {
    if (opaque != nullptr) as_chain(opaque)->retrigger_feedbacker();
}

TABLETFX_WASM_EXPORT void tf_chain_set_shimmer_reverb(
    void* opaque, const float* values) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_shimmer_reverb(values);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_celestial_reverb(
    void* opaque, const float* values) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_celestial_reverb(values);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_cloud_reverb(
    void* opaque, const float* values) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_cloud_reverb(values);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_mercator_dist(
    void* opaque, const float* values) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_mercator_distortion(values);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_manual_thru_zero_flanger(
    void* opaque, const float* values) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_manual_thru_zero_flanger(values);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_octobot(
    void* opaque, const float* values) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_octobot(values);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_am_ring_mod(
    void* opaque, float rate_hz, float depth, float mix,
    float level_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_am_ring_mod(rate_hz, depth, mix, level_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_tape_echo(
    void* opaque, std::uint32_t time_mode, float time_ms,
    float tempo_bpm, std::uint32_t tap_division, float feedback,
    float mix, float record_level, float tape_bias, float tape_noise,
    float wow_flutter, std::uint32_t spillover,
    std::uint32_t independent_stereo_times,
    float left_time_ms, float right_time_ms,
    std::uint32_t left_tap_division,
    std::uint32_t right_tap_division) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_tape_echo(
            time_mode, time_ms, tempo_bpm, tap_division, feedback, mix,
            record_level, tape_bias, tape_noise, wow_flutter, spillover,
            independent_stereo_times, left_time_ms, right_time_ms,
            left_tap_division, right_tap_division);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_octave_fuzz(
    void* opaque, float boost, float volume,
    std::uint32_t octave_switch) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_octave_fuzz(boost, volume, octave_switch);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_rock_box_dist(
    void* opaque, float drive, float tone, float level_db,
    float smoothing_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_rock_box_dist(
            drive, tone, level_db, smoothing_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_rock_box_boost(
    void* opaque, float boost_db, float level_db,
    float smoothing_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_rock_box_boost(
            boost_db, level_db, smoothing_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_mice_distortion(
    void* opaque, float distortion, float filter, float volume_db,
    float mix, float smoothing_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_mice_distortion(
            distortion, filter, volume_db, mix, smoothing_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_greer_lightspeed(
    void* opaque, float drive, float freq, float loudness_db,
    float smoothing_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_greer_lightspeed(
            drive, freq, loudness_db, smoothing_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_grunt_boost(
    void* opaque, float gain_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_grunt_boost(gain_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_treble_booster(
    void* opaque, std::uint32_t index, float cutoff_hz, float boost_db,
    float level_db, float mix, float smoothing_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_treble_booster(
            index, cutoff_hz, boost_db, level_db, mix, smoothing_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_reel_distorted(
    void* opaque, float saturation, float tape_speed, float texture,
    float low_cut_hz, float high_cut, float level_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_reel_distorted(
            saturation, tape_speed, texture, low_cut_hz, high_cut, level_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_brit_viceroy(
    void* opaque, float gain, std::uint32_t diode_mode,
    float bass_db, float mid_db, float treble_db,
    float volume, float level_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_brit_viceroy(
            gain, diode_mode, bass_db, mid_db, treble_db, volume, level_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_twelve_string_doubler(
    void* opaque, float wet_level, float delay_ms,
    float detune_depth_ms, float rate_hz) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_twelve_string_doubler(
            wet_level, delay_ms, detune_depth_ms, rate_hz);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_audio_driven_synth(
    void* opaque, float sensitivity, float attack_ms, float release_ms,
    float cutoff_min_hz, float cutoff_max_hz, float resonance_q,
    float drive_db, float mix, float smoothing_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_audio_driven_synth(
            sensitivity, attack_ms, release_ms, cutoff_min_hz, cutoff_max_hz,
            resonance_q, drive_db, mix, smoothing_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_tone_master_tube_bias_tremolo(
    void* opaque, float speed_hz, float intensity, float level_db,
    float tempo_sync, float tempo_bpm, float division) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_tone_master_tube_bias_tremolo(
            speed_hz, intensity, level_db, tempo_sync, tempo_bpm, division);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_spectral_reverb(
    void* opaque, float decay_seconds, float tone_hz, float mix,
    float spectrum, float pitch_semitones, std::uint32_t spillover) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_spectral_reverb(
            decay_seconds, tone_hz, mix, spectrum, pitch_semitones, spillover);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_chamber_reverb(
    void* opaque, float mix, float decay_seconds, float pre_delay_ms,
    float size, float diffusion, float early_level, float damping_hz,
    float low_cut_hz, float level_db,
    std::uint32_t spillover, float late_level, float early_decay,
    float early_diffusion, float early_diffusion_time_ms,
    float late_input_mix, float stereo_spacing_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_chamber_reverb(
            mix, decay_seconds, pre_delay_ms, size, diffusion, early_level,
            damping_hz, low_cut_hz, level_db, spillover, late_level,
            early_decay, early_diffusion, early_diffusion_time_ms,
            late_input_mix, stereo_spacing_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_dattorro_reverb(
    void* opaque, std::uint32_t mode, float time_seconds, float predelay_ms,
    float color_percent, float mix_percent) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_dattorro_reverb(
            mode, time_seconds, predelay_ms, color_percent, mix_percent);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_three_band_drive(
    void* opaque, float low_mid_crossover_hz, float mid_high_crossover_hz,
    float mid_drive, float high_drive, float low_level_db,
    float mid_level_db, float high_level_db, std::uint32_t low_mute,
    std::uint32_t mid_mute, std::uint32_t high_mute,
    std::uint32_t low_solo, std::uint32_t mid_solo,
    std::uint32_t high_solo, std::uint32_t mid_character,
    std::uint32_t high_character,
    std::uint32_t oversampling_4x, float post_eq_80_db,
    float post_eq_180_db, float post_eq_400_db, float post_eq_800_db,
    float post_eq_1600_db, float post_eq_3000_db,
    float post_eq_5000_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_three_band_drive(
            low_mid_crossover_hz, mid_high_crossover_hz, mid_drive,
            high_drive, low_level_db, mid_level_db, high_level_db, low_mute,
            mid_mute, high_mute, low_solo, mid_solo, high_solo,
            mid_character, high_character, oversampling_4x,
            post_eq_80_db, post_eq_180_db, post_eq_400_db, post_eq_800_db,
            post_eq_1600_db, post_eq_3000_db, post_eq_5000_db);
    }
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_set_three_band_drive_custom_cabinet_ir(
    void* opaque, const float* coefficients,
    const std::uint32_t tap_count) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->set_three_band_drive_custom_cabinet_ir(
                       coefficients, tap_count)
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_set_three_band_drive_custom_cabinet_ir_enabled(
    void* opaque, const std::uint32_t enabled) noexcept {
    return opaque != nullptr && enabled <= 1U &&
                   as_chain(opaque)->
                       set_three_band_drive_custom_cabinet_ir_enabled(
                           enabled != 0U)
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_three_band_drive_latency_frames(void* opaque) noexcept {
    return opaque != nullptr
               ? as_chain(opaque)->three_band_drive_latency_frames()
               : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t
tf_chain_three_band_drive_target_latency_frames(void* opaque) noexcept {
    return opaque != nullptr
               ? as_chain(opaque)->three_band_drive_target_latency_frames()
               : 0U;
}

TABLETFX_WASM_EXPORT void tf_chain_set_stereo_panner(
    void* opaque, float rate_hz, float width_percent, std::uint32_t waveform,
    std::uint32_t tempo_sync, float tempo_bpm, std::uint32_t division,
    float duty_cycle_percent, float shape_percent, float phase_degrees,
    float pan_center_percent, float ducking_percent, float level_db,
    float balance_percent, float smoothing_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_stereo_panner(
            rate_hz, width_percent, waveform, tempo_sync, tempo_bpm, division,
            duty_cycle_percent, shape_percent, phase_degrees,
            pan_center_percent, ducking_percent, level_db, balance_percent,
            smoothing_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_stereo_crossover(
    void* opaque, const float* values) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_stereo_crossover(values);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_convolution_reverb(
    void* opaque, float mix, float level_db, float high_pass_hz,
    float low_pass_hz, std::uint32_t tails) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_convolution_reverb(
            mix, level_db, high_pass_hz, low_pass_hz, tails);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_clear_convolution_reverb_ir(void* opaque) noexcept {
    if (opaque) as_chain(opaque)->clear_convolution_reverb_ir();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_load_convolution_reverb_ir(
    void* opaque, const float* samples, std::uint32_t frames,
    std::uint32_t ir_channels, std::uint32_t ir_sample_rate) noexcept {
    if (opaque == nullptr) return 0;
    return as_chain(opaque)->load_convolution_reverb_ir(
               samples, frames, ir_channels, ir_sample_rate)
        ? 1U
        : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_load_cabinet_ir(
    void* opaque, const float* samples, std::uint32_t frames,
    std::uint32_t ir_channels, std::uint32_t ir_sample_rate,
    std::uint32_t bits_per_sample) noexcept {
    if (opaque == nullptr) return 0;
    return as_chain(opaque)->load_cabinet_ir(
               samples, frames, ir_channels, ir_sample_rate, bits_per_sample)
        ? 1U
        : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_cabinet_ir_latency_frames() noexcept {
    return WasmChain::cabinet_ir_latency_frames();
}

TABLETFX_WASM_EXPORT float tf_chain_cabinet_ir_normalization_gain(
    void* opaque) noexcept {
    if (opaque == nullptr) return 1.0F;
    return as_chain(opaque)->cabinet_ir_normalization_gain();
}

TABLETFX_WASM_EXPORT void tf_chain_set_cabinet_ir_filters(
    void* opaque, std::uint32_t hpf_enabled, float hpf_hz,
    std::uint32_t lpf_enabled, float lpf_hz) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_cabinet_ir_filters(
            hpf_enabled, hpf_hz, lpf_enabled, lpf_hz);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_octave_divider(
    void* opaque, float input_gain, float voice1_level, float voice1_pan,
    float voice2_level, float voice2_pan, float mix, float output_level) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_octave_divider(
            input_gain, voice1_level, voice1_pan, voice2_level, voice2_pan,
            mix, output_level);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_double_take(
    void* opaque, std::uint32_t doubles, float slop, float sensitivity,
    float dry_level, float wet_level, std::uint32_t source) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_double_take(
            doubles, slop, sensitivity, dry_level, wet_level, source);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_eq5_graphic(
    void* opaque, float band1_db, float band2_db, float band3_db,
    float band4_db, float band5_db, float overall_gain_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_eq5_graphic(
            band1_db, band2_db, band3_db, band4_db, band5_db,
            overall_gain_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_xr1_global_eq(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_xr1_global_eq(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_xr1_global_output_eq(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_xr1_global_output_eq(values, value_count);
    }
}

TABLETFX_WASM_EXPORT int tf_chain_set_prime_rig_width(
    void* opaque, float width_percent) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->set_prime_rig_width(width_percent)
               ? 1
               : 0;
}

TABLETFX_WASM_EXPORT void tf_chain_set_stadium_seven_band_peq(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_stadium_seven_band_peq(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_optical_tremolo(
    void* opaque, std::uint32_t variant, float rate_hz, float depth,
    std::uint32_t lfo, std::uint32_t tempo_sync, float tempo_bpm,
    float beats_per_cycle, float duty_cycle_percent, float shape_percent,
    float phase_degrees, float start_phase_degrees,
    std::uint32_t trigger_enabled, float trigger_threshold_dbfs,
    float ducking_percent, float mix, float level_db,
    float balance_percent, std::uint32_t bypass_mode) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_optical_tremolo(
            variant, rate_hz, depth, lfo, tempo_sync, tempo_bpm,
            beats_per_cycle, duty_cycle_percent, shape_percent,
            phase_degrees, start_phase_degrees, trigger_enabled,
            trigger_threshold_dbfs, ducking_percent, mix, level_db,
            balance_percent, bypass_mode);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_fractal_bias_trem(
    void* opaque, float rate_hz, float depth, std::uint32_t waveform,
    std::uint32_t tempo_sync, float tempo_bpm, float beats_per_cycle,
    std::uint32_t trigger_sync, float trigger_threshold_db,
    float ducking, float bias_drive, float mix, float level_db,
    float balance, std::uint32_t bypass) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_fractal_bias_trem(
            rate_hz, depth, waveform, tempo_sync, tempo_bpm, beats_per_cycle,
            trigger_sync, trigger_threshold_db, ducking, bias_drive, mix,
            level_db, balance, bypass);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_vibratone(
    void* opaque, float drive, float tone, float level_db,
    float fast_speed_hz, float slow_speed_hz, std::uint32_t speed_fast,
    float ramp_ms, float sensitivity, std::uint32_t dynamics_switch) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_vibratone(
            drive, tone, level_db, fast_speed_hz, slow_speed_hz, speed_fast,
            ramp_ms, sensitivity, dynamics_switch);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_flanger(
    void* opaque, float rate_hz, float base_delay_ms, float depth_ms,
    float feedback, std::uint32_t feedback_polarity, float mix,
    float right_channel_phase_degrees, std::uint32_t tempo_sync,
    float tempo_bpm, std::uint32_t tap_division, std::uint32_t mode,
    float color, std::uint32_t global_mix_enabled,
    float global_mix_offset, std::uint32_t auto_depth,
    std::uint32_t lfo_quantize_steps,
    float lfo_high_cut_hz, std::uint32_t lfo_waveform) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_flanger(rate_hz, base_delay_ms, depth_ms,
                                            feedback, feedback_polarity, mix,
                                            right_channel_phase_degrees,
                                            tempo_sync, tempo_bpm, tap_division,
                                            mode, color, global_mix_enabled,
                                            global_mix_offset, auto_depth,
                                            lfo_quantize_steps,
                                            lfo_high_cut_hz,
                                            lfo_waveform);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_phaser(
    void* opaque, float rate_hz, float minimum_hz, float maximum_hz,
    float feedback, std::uint32_t stages, float mix,
    std::uint32_t tempo_sync, float tempo_bpm,
    std::uint32_t tap_division, std::uint32_t stereo,
    std::uint32_t global_mix_enabled, float global_mix_offset) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_phaser(rate_hz, minimum_hz, maximum_hz,
                                           feedback, stages, mix, tempo_sync,
                                           tempo_bpm, tap_division, stereo,
                                           global_mix_enabled, global_mix_offset);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_vibrato(
    void* opaque, float rate_hz, float depth_ms, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_vibrato(rate_hz, depth_ms, mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_overdrive(
    void* opaque, float drive, float level_db, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_overdrive(drive, level_db, mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_mid_overdrive(
    void* opaque, float drive, float boost_db, float level_db, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_mid_overdrive(drive, boost_db, level_db, mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_high_gain_distortion(
    void* opaque, float drive, float pre_low_cut_hz, float pre_high_cut_hz,
    float post_tone_hz, float level_db, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_high_gain_distortion(
            drive, pre_low_cut_hz, pre_high_cut_hz, post_tone_hz, level_db, mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_round_fuzz(
    void* opaque, float fuzz, float level_db, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_round_fuzz(fuzz, level_db, mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_edit_drive(void* opaque, float drive) noexcept {
    if (opaque != nullptr) as_chain(opaque)->edit_drive(drive);
}

TABLETFX_WASM_EXPORT void tf_chain_set_drive(void* opaque, float drive) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_drive(drive);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_clean_boost(void* opaque,
                                                  float gain_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_clean_boost(gain_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_eq(
    void* opaque, float f1, float g1, float q1, float f2, float g2, float q2,
    float f3, float g3, float q3) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_eq(f1, g1, q1, f2, g2, q2, f3, g3, q3);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_five_band_eq(
    void* opaque,
    float f1, float g1, float q1, std::uint32_t shape1, float slope1,
    float f2, float g2, float q2, std::uint32_t shape2, float slope2,
    float f3, float g3, float q3, std::uint32_t shape3, float slope3,
    float f4, float g4, float q4, std::uint32_t shape4, float slope4,
    float f5, float g5, float q5, std::uint32_t shape5, float slope5,
    std::uint32_t solo_band) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_five_band_eq(
            f1, g1, q1, shape1, slope1, f2, g2, q2, shape2, slope2,
            f3, g3, q3, shape3, slope3, f4, g4, q4, shape4, slope4,
            f5, g5, q5, shape5, slope5, solo_band);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_five_band_eq_band_enabled(
    void* opaque, std::uint32_t band, std::uint32_t enabled) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->set_five_band_eq_band_enabled(band, enabled != 0U);
    }
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_command(
    void* opaque, std::uint32_t command) noexcept {
    return opaque != nullptr && as_chain(opaque)->looper_command(command) ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_cut(
    void* opaque, std::uint32_t keep_percent) noexcept {
    return opaque != nullptr && as_chain(opaque)->looper_cut(keep_percent) ? 1U : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_cut_at_playhead(
    void* opaque) noexcept {
    return opaque != nullptr && as_chain(opaque)->looper_cut_at_playhead()
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT void tf_chain_set_looper_options(
    void* opaque, std::uint32_t reverse, std::uint32_t half_speed,
    std::uint32_t double_speed,
    float overdub_level, float doubler_level_gain, float playback_level_db,
    float low_cut_hz, float high_cut_hz,
    std::uint32_t auto_record_enabled,
    float auto_record_threshold_db, std::uint32_t quantization_enabled,
    double quantization_bpm, std::uint32_t quantization_subdivision,
    double quantization_sample_rate_hz,
    std::uint32_t speed_change_tempo_sync_enabled,
    std::uint32_t speed_change_quantization_enabled) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_looper(reverse != 0U, half_speed != 0U,
                                           double_speed != 0U,
                                           overdub_level,
                                           doubler_level_gain,
                                           playback_level_db,
                                           low_cut_hz,
                                           high_cut_hz,
                                           auto_record_enabled != 0U,
                                           auto_record_threshold_db,
                                           quantization_enabled != 0U,
                                           quantization_bpm,
                                           quantization_subdivision,
                                           quantization_sample_rate_hz,
                                           speed_change_tempo_sync_enabled != 0U,
                                           speed_change_quantization_enabled != 0U);
    }
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_state(void* opaque) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->looper_state();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_frames(void* opaque) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->looper_frames();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_channels(
    void* opaque) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->looper_channels();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_copy_samples(
    void* opaque, float* destination, std::uint32_t capacity) noexcept {
    return opaque == nullptr
               ? 0U
               : as_chain(opaque)->looper_copy_samples(destination, capacity);
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_load_samples(
    void* opaque, const float* samples, std::uint32_t sample_count) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->looper_load_samples(samples, sample_count)
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT float* tf_chain_looper_begin_saved_file_layer(
    void* opaque, std::uint32_t slot, std::uint32_t frames,
    std::uint32_t channels, std::uint32_t sample_rate_hz) noexcept {
    return opaque == nullptr
               ? nullptr
               : as_chain(opaque)->looper_begin_saved_file_layer(
                     slot, frames, channels, sample_rate_hz);
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_advance_saved_file_layer(
    void* opaque, std::uint32_t slot, std::uint32_t sample_count) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->looper_advance_saved_file_layer(
                       slot, sample_count)
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_finish_saved_file_layer(
    void* opaque, std::uint32_t slot) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->looper_finish_saved_file_layer(slot)
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_remove_saved_file_layer(
    void* opaque, std::uint32_t slot) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->looper_remove_saved_file_layer(slot)
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_saved_file_layer_count(
    void* opaque) noexcept {
    return opaque == nullptr
               ? 0U
               : as_chain(opaque)->looper_saved_file_layer_count();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_half_speed(
    void* opaque) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->looper_half_speed();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_double_speed(
    void* opaque) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->looper_double_speed();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_speed_change_pending(
    void* opaque) noexcept {
    return opaque == nullptr
               ? 0U
               : as_chain(opaque)->looper_speed_change_pending();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_looper_double_pending(
    void* opaque) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->looper_double_pending();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_deluxe_looper_command(
    void* opaque, std::uint32_t command) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->deluxe_looper_command(command)
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT void tf_chain_set_deluxe_looper_options(
    void* opaque, std::uint32_t reverse, std::uint32_t half_speed,
    float playback_level, float overdub_decay_db,
    float low_cut_hz, float high_cut_hz) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_deluxe_looper(
            reverse != 0U, half_speed != 0U, playback_level,
            overdub_decay_db, low_cut_hz, high_cut_hz);
    }
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_deluxe_looper_state(
    void* opaque) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->deluxe_looper_state();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_deluxe_looper_frames(
    void* opaque) noexcept {
    return opaque == nullptr ? 0U : as_chain(opaque)->deluxe_looper_frames();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_shuffling_looper_command(
    void* opaque, std::uint32_t command) noexcept {
    return opaque != nullptr &&
                   as_chain(opaque)->shuffling_looper_command(command)
               ? 1U
               : 0U;
}

TABLETFX_WASM_EXPORT void tf_chain_set_shuffling_looper_options(
    void* opaque, std::uint32_t slices, std::uint32_t sequence_length,
    float shuffle, float pitch_probability, float reverse_probability,
    float repeat_probability, float smoothing, float sequence_drift,
    float playback, float low_cut_hz, float high_cut_hz,
    std::int32_t interval1_semitones,
    std::int32_t interval2_semitones,
    std::uint32_t quantize_recording, float tempo_bpm) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_shuffling_looper(
            slices, sequence_length, shuffle, pitch_probability,
            reverse_probability, repeat_probability, smoothing,
            sequence_drift, playback, low_cut_hz, high_cut_hz,
            interval1_semitones, interval2_semitones,
            quantize_recording, tempo_bpm);
    }
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_set_shuffling_looper_capacity(
    void* opaque, const float requested_seconds) noexcept {
    return opaque == nullptr
               ? static_cast<std::uint32_t>(
                     tabletfx::effects::ShufflingLooperCapacityStatus::RejectedInvalidRequest)
               : as_chain(opaque)->configure_shuffling_looper_capacity(
                     requested_seconds);
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_shuffling_looper_state(
    void* opaque) noexcept {
    return opaque == nullptr ? 0U
                             : as_chain(opaque)->shuffling_looper_state();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_shuffling_looper_frames(
    void* opaque) noexcept {
    return opaque == nullptr ? 0U
                             : as_chain(opaque)->shuffling_looper_frames();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_shuffling_looper_steps(
    void* opaque) noexcept {
    return opaque == nullptr ? 0U
                             : as_chain(opaque)->shuffling_looper_steps();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_shuffling_looper_capacity_status(
    void* opaque) noexcept {
    return opaque == nullptr
               ? static_cast<std::uint32_t>(
                     tabletfx::effects::ShufflingLooperCapacityStatus::RejectedInvalidRequest)
               : as_chain(opaque)->shuffling_looper_capacity_status();
}

TABLETFX_WASM_EXPORT float tf_chain_shuffling_looper_capacity_seconds(
    void* opaque) noexcept {
    return opaque == nullptr
               ? 0.0F
               : as_chain(opaque)->shuffling_looper_capacity_seconds();
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_shuffling_looper_capacity_bytes(
    void* opaque) noexcept {
    return opaque == nullptr
               ? 0U
               : as_chain(opaque)->shuffling_looper_capacity_bytes();
}

TABLETFX_WASM_EXPORT void tf_chain_set_ten_tap_delay_options(
    void* opaque, std::uint32_t tap_count, float delay_time_ms, float tempo_bpm,
    std::uint32_t division, float decay_percent, float shuffle_percent,
    float spread_percent, float ratio_percent, std::uint32_t pan_shape,
    float pan_alpha_percent, float low_cut_hz, float high_cut_hz, float mix,
    float level_db, std::uint32_t mono,
    std::uint32_t global_mix_enabled, float global_mix_offset) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_ten_tap_delay(
            tap_count, delay_time_ms, tempo_bpm, division, decay_percent,
            shuffle_percent, spread_percent, ratio_percent, pan_shape,
            pan_alpha_percent, low_cut_hz, high_cut_hz, mix, level_db, mono,
            global_mix_enabled, global_mix_offset);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_ten_tap_delay_level(
    void* opaque, std::uint32_t tap, float level_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_ten_tap_delay_level(tap, level_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_rhythm_tap_delay(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_rhythm_tap_delay(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_plex_delay_global(
    void* opaque, std::uint32_t active_lines, float tempo_bpm,
    float master_time, float master_level, float master_pan,
    float decay_seconds, float diffusion, float low_cut_hz,
    float high_cut_hz, float pre_delay_ms, std::uint32_t stack_mode,
    float input_gain_db, float mix, float level_db, float balance,
    std::uint32_t input_select, float input_diffusion_mix,
    float input_diffusion_time_ms, std::uint32_t kill_dry,
    std::uint32_t global_mix_enabled,
    float global_mix_offset_percentage_points,
    std::uint32_t bypass_mode) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_plex_delay_global(
            active_lines, tempo_bpm, master_time, master_level, master_pan,
            decay_seconds, diffusion, low_cut_hz, high_cut_hz,
            pre_delay_ms, stack_mode, input_gain_db, mix, level_db, balance,
            input_select, input_diffusion_mix, input_diffusion_time_ms,
            kill_dry, global_mix_enabled, global_mix_offset_percentage_points,
            bypass_mode);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_plex_delay_advanced(
    void* opaque, std::uint32_t filter_type, float filter_frequency_hz,
    float filter_q, float filter_gain_db, std::uint32_t filter_lfo_enabled,
    std::uint32_t filter_lfo_type, float filter_lfo_rate_hz,
    float filter_mod_frequency_hz, std::uint32_t envelope_enabled,
    float envelope_threshold_db, float envelope_attack_ms,
    float envelope_release_ms, float ducker_attenuation_db,
    float ducker_threshold_db, float ducker_release_ms,
    float stereo_spread, std::uint32_t delay_lfo_enabled,
    float delay_lfo_rate_hz, float delay_lfo_depth_ms,
    std::uint32_t delay_lfo_tempo_sync,
    std::uint32_t delay_lfo_division) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_plex_delay_advanced(
            filter_type, filter_frequency_hz, filter_q, filter_gain_db,
            filter_lfo_enabled, filter_lfo_type, filter_lfo_rate_hz,
            filter_mod_frequency_hz, envelope_enabled,
            envelope_threshold_db, envelope_attack_ms, envelope_release_ms,
            ducker_attenuation_db, ducker_threshold_db, ducker_release_ms,
            stereo_spread, delay_lfo_enabled, delay_lfo_rate_hz,
            delay_lfo_depth_ms, delay_lfo_tempo_sync,
            delay_lfo_division);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_plex_delay_line(
    void* opaque, std::uint32_t line, float time_ms,
    std::uint32_t time_mode, std::uint32_t division,
    float level, float pan) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_plex_delay_line(
            line, time_ms, time_mode, division, level, pan);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_plex_shift(
    void* opaque, std::uint32_t enabled, float master_pitch,
    float master_detune, std::uint32_t direction,
    float granule_length_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_plex_shift(
            enabled, master_pitch, master_detune, direction,
            granule_length_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_plex_shift_line(
    void* opaque, std::uint32_t line, float semitones,
    float detune_cents) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_plex_shift_line(
            line, semitones, detune_cents);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_auto_pan(
    void* opaque, float rate_hz, float depth, std::uint32_t waveform,
    std::uint32_t tempo_sync, float tempo_bpm,
    std::uint32_t division) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_auto_pan(rate_hz, depth, waveform,
                                             tempo_sync, tempo_bpm, division);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_megatap_delay(
    void* opaque, float delay_time_ms, std::uint32_t tap_count,
    float time_alpha, float time_randomize_percent,
    std::uint32_t amplitude_shape, float amplitude_alpha,
    float amplitude_randomize_percent, std::uint32_t pan_shape,
    float pan_alpha_percent, float stereo_spread_percent, float predelay_ms,
    float feedback, std::uint32_t feedback_tap, float low_cut_hz,
    float high_cut_hz, float diffusion_mix, float diffusion_time_ms,
    float diffusion_lfo_rate_hz, float diffusion_lfo_depth_ms,
    float envelope_threshold_db, float envelope_attack_ms,
    float envelope_release_ms, float input_gain_db, float mix, float level_db,
    std::uint32_t input_select, std::uint32_t envelope_enabled,
    std::uint32_t megatap_global_mix_enabled,
    float megatap_global_mix_offset) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_megatap_delay(
            delay_time_ms, tap_count, time_alpha, time_randomize_percent,
            amplitude_shape, amplitude_alpha, amplitude_randomize_percent,
            pan_shape, pan_alpha_percent, stereo_spread_percent, predelay_ms,
            feedback, feedback_tap, low_cut_hz, high_cut_hz, diffusion_mix,
            diffusion_time_ms, diffusion_lfo_rate_hz, diffusion_lfo_depth_ms,
            envelope_threshold_db, envelope_attack_ms, envelope_release_ms,
            input_gain_db, mix, level_db, input_select, envelope_enabled,
            megatap_global_mix_enabled, megatap_global_mix_offset);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_de_esser(
    void* opaque, float detector_frequency_hz, float detector_q,
    float threshold_dbfs, float max_reduction_db, float attack_ms,
    float release_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_de_esser(
            detector_frequency_hz, detector_q, threshold_dbfs,
            max_reduction_db, attack_ms, release_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_dual_engine_distortion(
    void* opaque, float gain_a, float tone_a, float gain_b, float tone_b,
    float blend, std::uint32_t mode, std::uint32_t bass_boost,
    float level_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_dual_engine_distortion(
            gain_a, tone_a, gain_b, tone_b, blend, mode, bass_boost, level_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_vibe(
    void* opaque, float rate_hz, float depth, float trem,
    std::uint32_t stages, float spread, float level,
    std::uint32_t rate_mode, std::uint32_t note_division,
    float tempo_bpm) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_vibe(rate_hz, depth, trem,
                                         stages, spread, level,
                                         rate_mode, note_division, tempo_bpm);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_uni_verse_vibe(
    void* opaque, float speed_hz, float intensity, float volume,
    std::uint32_t rate_mode, std::uint32_t note_division,
    float tempo_bpm, std::uint32_t tone_mode,
    std::uint32_t modulation_mode) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_uni_verse_vibe(
            speed_hz, intensity, volume, rate_mode, note_division,
            tempo_bpm, tone_mode, modulation_mode);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_line(
    void* opaque, std::uint32_t line, float time_ms, std::uint32_t time_mode,
    std::uint32_t division, float feedback, float cross_feedback,
    float level, float pan) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_line(
            line, time_ms, time_mode, division, feedback, cross_feedback,
            level, pan);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_global(
    void* opaque, float tempo_bpm, float low_cut_hz, float high_cut_hz,
    std::uint32_t low_cut_slope_db_per_octave,
    std::uint32_t high_cut_slope_db_per_octave,
    float input_gain_db, float mix, float level_db,
    std::uint32_t global_mix_enabled, float global_mix_offset,
    std::uint32_t kill_dry) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_global(
            tempo_bpm, low_cut_hz, high_cut_hz,
            low_cut_slope_db_per_octave, high_cut_slope_db_per_octave,
            input_gain_db, mix, level_db, global_mix_enabled,
            global_mix_offset, kill_dry);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_input_select(
    void* opaque, std::uint32_t input_select) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_input_select(input_select);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_topology(
    void* opaque, std::uint32_t topology, float series_feedback,
    std::uint32_t feedback_send, std::uint32_t feedback_return,
    float master_time, float master_feedback, float motor_speed) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_topology(
            topology, series_feedback, feedback_send, feedback_return,
            master_time, master_feedback, motor_speed);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_time_lfo(
    void* opaque, std::uint32_t lfo_index, std::uint32_t waveform,
    float phase_degrees, float rate_hz, std::uint32_t tempo_sync,
    std::uint32_t division, float depth_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_time_lfo(
            lfo_index, waveform, phase_degrees, rate_hz, tempo_sync,
            division, depth_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_chorus_lfo(
    void* opaque, std::uint32_t line, float rate_hz, float depth_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_chorus_lfo(
            line, rate_hz, depth_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_chorus_master(
    void* opaque, float rate_scale, float depth_scale) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_chorus_master(
            rate_scale, depth_scale);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_bandpass(
    void* opaque,
    float frequency_1_hz, float frequency_2_hz,
    float frequency_3_hz, float frequency_4_hz,
    float q_1, float q_2, float q_3, float q_4,
    float master_frequency_scale, float master_q_scale) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_bandpass(
            frequency_1_hz, frequency_2_hz, frequency_3_hz, frequency_4_hz,
            q_1, q_2, q_3, q_4, master_frequency_scale, master_q_scale);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_filter_lfo(
    void* opaque, std::uint32_t waveform, float phase_degrees,
    float rate_hz, std::uint32_t tempo_sync, std::uint32_t division,
    float depth_octaves) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_filter_lfo(
            waveform, phase_degrees, rate_hz, tempo_sync, division,
            depth_octaves);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_comb(
    void* opaque, std::uint32_t type,
    float time_1_ms, float time_2_ms, float time_3_ms, float time_4_ms,
    float feedback_1, float feedback_2, float feedback_3, float feedback_4,
    float master_time_scale, float master_depth) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_comb(
            type, time_1_ms, time_2_ms, time_3_ms, time_4_ms,
            feedback_1, feedback_2, feedback_3, feedback_4,
            master_time_scale, master_depth);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_ducker(
    void* opaque, float threshold_db, float attenuation_db,
    float release_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_ducker(
            threshold_db, attenuation_db, release_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_diffusor_filters(
    void* opaque, float frequency_left_hz, float frequency_right_hz,
    float q_left, float q_right, float master_frequency_scale,
    float master_q_scale, float stereo_spread) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_diffusor_filters(
            frequency_left_hz, frequency_right_hz, q_left, q_right,
            master_frequency_scale, master_q_scale, stereo_spread);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_diffusor_filter_lfo(
    void* opaque, std::uint32_t waveform, float phase_degrees,
    float rate_hz, std::uint32_t tempo_sync, std::uint32_t division,
    float depth_octaves) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_diffusor_filter_lfo(
            waveform, phase_degrees, rate_hz, tempo_sync, division,
            depth_octaves);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_diffusor_envelope(
    void* opaque, std::uint32_t enabled, float threshold_db,
    float attack_ms, float release_ms) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_diffusor_envelope(
            enabled, threshold_db, attack_ms, release_ms);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_echo_drive(
    void* opaque, std::uint32_t enabled, float drive_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_echo_drive(enabled, drive_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_multi_delay_ring_mod(
    void* opaque,
    float frequency_1_hz, float frequency_2_hz,
    float frequency_3_hz, float frequency_4_hz,
    float mix_1, float mix_2, float mix_3, float mix_4,
    float master_frequency_scale, float master_mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_multi_delay_ring_mod(
            frequency_1_hz, frequency_2_hz, frequency_3_hz, frequency_4_hz,
            mix_1, mix_2, mix_3, mix_4,
            master_frequency_scale, master_mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_porta_preamp(
    void* opaque, float gain_1_db, float gain_2_db,
    float bass_db, float treble_db, float level_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_porta_preamp(
            gain_1_db, gain_2_db, bass_db, treble_db, level_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_pitch_sequence(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_pitch_sequence(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_poly_sustain(
    void* opaque, float interval_semitones, float attack_ms, float decay_ms,
    float fx_level, float level_db, std::uint32_t operation) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_poly_sustain(
            interval_semitones, attack_ms, decay_ms, fx_level, level_db,
            operation);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_step_filter_delay(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_step_filter_delay(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_volume_pan(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_volume_pan(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_stereo_filter(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_stereo_filter(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_step_tremolo(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_step_tremolo(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay(void* opaque, float delay_ms,
                                             float feedback, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay(delay_ms, feedback, mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay_stereo_wet_width(
    void* opaque, float width) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay_stereo_wet_width(width);
    }
}

TABLETFX_WASM_EXPORT float tf_chain_delay_stereo_wet_width(
    void* opaque) noexcept {
    return opaque != nullptr
        ? as_chain(opaque)->delay_stereo_wet_width() : 1.0F;
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay_repeat_filters(
    void* opaque, std::uint32_t enabled, float low_cut_hz,
    float high_cut_hz) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay_repeat_filters(
            enabled != 0U, low_cut_hz, high_cut_hz);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay_global_mix(
    void* opaque, std::uint32_t enabled, float offset) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay_global_mix(enabled != 0U, offset);
    }
}

TABLETFX_WASM_EXPORT float tf_chain_delay_time_ms(void* opaque) noexcept {
    return opaque != nullptr ? as_chain(opaque)->delay_time_ms() : 0.0F;
}

TABLETFX_WASM_EXPORT float tf_chain_delay_storage_peak(void* opaque) noexcept {
    return opaque != nullptr ? as_chain(opaque)->delay_storage_peak() : 0.0F;
}

TABLETFX_WASM_EXPORT float tf_chain_delay_tap_sample(
    void* opaque, std::uint32_t channel) noexcept {
    return opaque != nullptr && channel <= 65535U
        ? as_chain(opaque)->delay_tap_sample(static_cast<std::uint16_t>(channel))
        : 0.0F;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_delay_write_frame(void* opaque) noexcept {
    return opaque != nullptr ? as_chain(opaque)->delay_write_frame() : 0U;
}

TABLETFX_WASM_EXPORT std::uint32_t tf_chain_effect_enabled(
    void* opaque, std::uint32_t index) noexcept {
    return opaque != nullptr && as_chain(opaque)->effect_enabled(index) ? 1U : 0U;
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay_trails_on_bypass(
    void* opaque, std::uint32_t enabled) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay_trails_on_bypass(enabled != 0U);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay_bbd_style(
    void* opaque, std::uint32_t enabled) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay_bbd_style(enabled != 0U);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay_bbd_mode(
    void* opaque, std::uint32_t mod) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay_bbd_mode(mod != 0U);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay_tape_echo(
    void* opaque, std::uint32_t enabled, float saturation, float wow_depth_ms,
    float wow_rate_hz, float flutter_depth_ms, float flutter_rate_hz) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay_tape_echo(
            enabled != 0U, saturation, wow_depth_ms, wow_rate_hz,
            flutter_depth_ms, flutter_rate_hz);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay_tempo(void* opaque, float bpm,
                                                   std::uint32_t division,
                                                   float feedback, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay_tempo(bpm, division, feedback, mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay_ping_pong(void* opaque,
                                                        std::uint32_t enabled) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay_ping_pong(enabled != 0U);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay_dual(
    void* opaque, float delay_a_ms, float feedback_a, float mix_a,
    float delay_b_ms, float feedback_b, float mix_b) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay_dual(delay_a_ms, feedback_a, mix_a,
                                                delay_b_ms, feedback_b, mix_b);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay_multitap(
    void* opaque, std::uint32_t enabled, float feedback, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay_multitap(enabled != 0U, feedback, mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay_multitap_tap(
    void* opaque, std::uint32_t tap, float delay_ms, float level, float pan) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay_multitap_tap(tap, delay_ms, level, pan);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_delay_tape_heads(
    void* opaque, std::uint32_t enabled, float spacing_ms,
    std::uint32_t selected_heads) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_delay_tape_heads(enabled != 0U, spacing_ms,
                                                     selected_heads);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_pitch(void* opaque, float semitones) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_pitch(semitones);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_pitch_mix(void* opaque, float mix) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_pitch_mix(mix);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_pitch_level(
    void* opaque, float level_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_pitch_level(level_db);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_pitch_global_mix(
    void* opaque, std::uint32_t enabled, float offset_percentage_points) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_pitch_global_mix(
            enabled, offset_percentage_points);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_pitch_expression(
    void* opaque, float target_semitones, float position) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_pitch_expression(target_semitones, position);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_chromatic_pitch_delay(
    void* opaque, float pitch_semitones, float time_ms, float feedback,
    float tone, float mix, std::uint32_t time_mode, float tempo_bpm,
    std::uint32_t tap_division, std::uint32_t spillover) noexcept {
    if (opaque == nullptr) return;
    tabletfx::ChromaticPitchDelayParameters parameters;
    parameters.pitch_semitones = pitch_semitones;
    parameters.time_ms = time_ms;
    parameters.feedback = feedback;
    parameters.tone = tone;
    parameters.mix = mix;
    parameters.time_mode =
        static_cast<tabletfx::ChromaticPitchDelayTimeMode>(time_mode);
    parameters.tempo_bpm = tempo_bpm;
    parameters.tap_division =
        static_cast<tabletfx::ChromaticPitchDelayTapDivision>(tap_division);
    parameters.spillover = spillover != 0U;
    as_chain(opaque)->configure_chromatic_pitch_delay(parameters);
}

TABLETFX_WASM_EXPORT void tf_chain_set_tone_master_small_hall(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_tone_master_small_hall(values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_tone_master_modulated_large_hall(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_tone_master_modulated_large_hall(
            values, value_count);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_pitch_ring_mod(
    void* opaque, float carrier_ratio, float fallback_pitch_hz,
    float tracking_confidence, float mix, float level_db) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_pitch_ring_mod(
            carrier_ratio, fallback_pitch_hz, tracking_confidence, mix,
            level_db);
    }
}
TABLETFX_WASM_EXPORT void tf_chain_set_resonator(
    void* opaque, const float* values, std::uint32_t value_count) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_resonator(values, value_count);
    }
}
TABLETFX_WASM_EXPORT void tf_chain_set_studio_pan_delay(
    void* opaque, float delay_time_ms, float feedback, float mix,
    float pan_rate_hz, float pan_depth, std::uint32_t pan_mode,
    float low_cut_hz, float high_cut_hz, std::uint32_t tempo_sync,
    float tempo_bpm, std::uint32_t tap_division, float mod_rate_hz,
    float mod_depth_ms, std::uint32_t mod_mode,
    std::uint32_t spillover) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_studio_pan_delay(
            delay_time_ms, feedback, mix, pan_rate_hz, pan_depth, pan_mode,
            low_cut_hz, high_cut_hz, tempo_sync, tempo_bpm, tap_division,
            mod_rate_hz, mod_depth_ms, mod_mode, spillover);
    }
}
TABLETFX_WASM_EXPORT void tf_chain_set_essex_vibe(
    void* opaque, float rate_hz, float depth, float trem,
    std::uint32_t stages, float spread, float level,
    std::uint32_t tempo_sync, float tempo_bpm,
    float beats_per_cycle) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_essex_vibe(
            rate_hz, depth, trem, stages, spread, level, tempo_sync,
            tempo_bpm, beats_per_cycle);
    }
}

TABLETFX_WASM_EXPORT void tf_chain_set_euclidean_delay(
    void* opaque, float step_time_ms, float steps, float pulses,
    float rotation, float feedback, float mix, float level_db,
    float low_cut_hz, float high_cut_hz, std::uint32_t trails) noexcept {
    if (opaque != nullptr) {
        auto* chain = as_chain(opaque);
        chain->configure_euclidean_delay(
            step_time_ms, steps, pulses, rotation, feedback, mix, level_db);
        chain->configure_euclidean_delay_filters(
            low_cut_hz, high_cut_hz, trails);
    }
}
TABLETFX_WASM_EXPORT void tf_chain_set_synth_texture_reverb(
    void* opaque, float mix, float synthesis, float decay_seconds,
    float damping_hz, float level_db, float envelope_release_ms,
    std::uint32_t spillover, std::uint32_t waveform,
    float cutoff_hz, float attack_ms, float pitch_semitones,
    float modulation_depth, float gate, float low_cut_hz,
    float high_cut_hz) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_synth_texture_reverb(
            mix, synthesis, decay_seconds, damping_hz, level_db,
            envelope_release_ms, spillover, waveform, cutoff_hz, attack_ms,
            pitch_semitones, modulation_depth, gate, low_cut_hz, high_cut_hz);
    }
}
TABLETFX_WASM_EXPORT void tf_chain_set_prime_drum_machine(
    void* opaque, double tempo_bpm, float mix, float volume, float intensity,
    float groove, float kick_mix, float snare_mix, float cymbal_mix,
    float tom_mix, float eq_db, float timbre, float tuning_semitones,
    float reverb, float drive, std::uint32_t length_bars,
    std::uint32_t style, std::uint32_t auto_tempo,
    std::uint32_t auto_fill, std::uint32_t auto_fill_rate_bars,
    std::uint32_t accent_select, std::uint32_t accent_one_shot,
    std::uint32_t accent_quantize, float accent_volume,
    std::uint32_t fill_select, std::uint32_t fill_enabled_mask,
    std::uint32_t fixed_fill_index,
    std::uint32_t next_pattern_mode) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->configure_prime_drum_machine(
            tempo_bpm, mix, volume, intensity, groove, kick_mix, snare_mix,
            cymbal_mix, tom_mix, eq_db, timbre, tuning_semitones, reverb,
            drive, length_bars, style, auto_tempo, auto_fill,
            auto_fill_rate_bars, accent_select, accent_one_shot,
            accent_quantize, accent_volume, fill_select,
            fill_enabled_mask, fixed_fill_index, next_pattern_mode);
    }
}
TABLETFX_WASM_EXPORT void tf_chain_prime_drum_machine_control(
    void* opaque, std::uint32_t control, std::uint32_t value) noexcept {
    if (opaque != nullptr) {
        as_chain(opaque)->control_prime_drum_machine(control, value);
    }
}
} // extern "C"
