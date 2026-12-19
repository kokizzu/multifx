#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/nam/post_processor.hpp"

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <memory>
#include <optional>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>

namespace tabletfx::nam {

enum class ModelRuntimeErrorCode {
    IoFailure,
    InvalidOptions,
    ModelIdentityMismatch,
    WeightsHashMismatch,
    UnsupportedArchitecture,
    UnsupportedSampleRate,
    InvalidChannels,
    CoreLoadFailure,
};

class ModelRuntimeError final : public std::runtime_error {
public:
    ModelRuntimeError(ModelRuntimeErrorCode code, std::string message);
    [[nodiscard]] ModelRuntimeErrorCode code() const noexcept;

private:
    ModelRuntimeErrorCode code_;
};

// A2 models that implement nam::SlimmableModel can trade network size for CPU
// cost. The Full value is the format default and leaves non-slimmable models
// unchanged.
enum class ModelQuality : std::uint8_t {
    Full,
    Lite,
};

struct ModelRuntimeOptions {
    double sample_rate_hz = 48000.0;
    std::size_t max_block_frames = 128U;
    InspectionLimits inspection_limits{};
    ModelQuality model_quality = ModelQuality::Full;
    // Optional exact whole-file SHA-256 identity for persisted model-specific
    // preferences. Lite requires this identity so a preference cannot silently
    // carry over when a preset's NAM asset changes.
    std::optional<std::string> expected_model_file_sha256;
    // Model-specific pre-inference listening compensation. This is a digital
    // level adjustment, not interface calibration or global Input Trim.
    float input_compensation_db = 0.0F;
    // Exact endpoint/input profile result: analog dBu represented by 0 dBFS.
    // The NAM input_level_dbu metadata derives a per-model correction. Missing
    // profile or metadata leaves this model at its ordinary compensation gain.
    std::optional<double> input_calibration_reference_db_u;
    PostProcessingOptions post_processing{};
};

// Calculates the NAM architecture-aware content hash without building a
// second buffer containing serialized weights. Unknown architectures are
// rejected rather than assigned a guessed hash scheme.
[[nodiscard]] std::string calculate_nam_weights_hash(
    std::string_view document,
    const InspectionLimits& limits = {});

// Off-callback loader and float32 NAM amp stage. The first supported runtime
// is intentionally restricted to A2-shaped WaveNet models so malformed or
// unexpectedly expensive model graphs are not passed into the Core loader.
// For stereo hosts, the model receives the left input and its mono result is
// copied to both channels, matching the audited ToneGrid mono-model routing.
class NamAmpModel final : public Effect {
public:
    [[nodiscard]] static NamAmpModel load_file(
        const std::filesystem::path& path,
        const ModelRuntimeOptions& options = {});
    // Takes ownership of a bounded serialized NAM document so the input JSON
    // and weight envelope can be released before Core model prewarming. This
    // preparation operation must run on a control/worker thread, never an audio
    // callback.
    [[nodiscard]] static NamAmpModel load_document(
        std::string document,
        const ModelRuntimeOptions& options = {});

    ~NamAmpModel() override;
    NamAmpModel(NamAmpModel&& other) noexcept;
    NamAmpModel& operator=(NamAmpModel&& other) noexcept;
    NamAmpModel(const NamAmpModel&) = delete;
    NamAmpModel& operator=(const NamAmpModel&) = delete;

    [[nodiscard]] std::string_view id() const noexcept override { return "nam-amp"; }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] const Inspection& inspection() const noexcept;
    [[nodiscard]] bool weights_hash_verified() const noexcept;
    [[nodiscard]] ModelQuality model_quality() const noexcept;
    [[nodiscard]] bool slimmable_quality_applied() const noexcept;
    [[nodiscard]] bool processing_failed() const noexcept;
    [[nodiscard]] std::size_t scratch_bytes() const noexcept;
    [[nodiscard]] std::size_t model_weight_payload_bytes() const noexcept;
    [[nodiscard]] float input_compensation_db() const noexcept;
    [[nodiscard]] float input_calibration_adjustment_db() const noexcept;
    // Lock-free target update for control threads. The audio thread ramps the
    // pre-inference gain over 256 samples without allocating or resetting NAM.
    [[nodiscard]] bool set_input_compensation_db(float value) noexcept;
    [[nodiscard]] float tone_tilt_gain_db() const noexcept;
    // Lock-free target update for control threads. The linear gain is
    // precomputed here; the audio thread starts the post-inference ramp.
    [[nodiscard]] bool set_tone_tilt_gain_db(float value) noexcept;
    // Control-thread update for model-attached normalization/Amp EQ. It
    // prepares the inactive fixed processor bank, then publishes a 25 ms
    // crossfade for the audio thread. A second update is rejected until that
    // transition completes; no model reload, audio buffer, or callback
    // allocation is required.
    [[nodiscard]] bool set_post_processing_options(
        const PostProcessingOptions& options) noexcept;
    [[nodiscard]] std::size_t post_processing_transition_frames() const noexcept;
    [[nodiscard]] std::size_t post_processing_memory_bytes() const noexcept;
    [[nodiscard]] float normalization_adjustment_db() const noexcept;

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    // Resetting NAM history can allocate. A caller must replace this object
    // with one prepared off the audio callback rather than resetting in place.
    void reset() noexcept override {}

private:
    struct Impl;
    explicit NamAmpModel(std::unique_ptr<Impl> impl) noexcept;
    void process_impl(std::span<float> interleaved, std::uint16_t channels,
                      bool audible) noexcept;

    std::unique_ptr<Impl> impl_;
};

} // namespace tabletfx::nam
