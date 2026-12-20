#include "tabletfx/nam/model_runtime.hpp"

#include "get_dsp.h"
#include "json.hpp"
#include "container.h"
#include "slimmable.h"
#include "wavenet/a2_fast.h"
#include "wavenet/slimmable.h"

#include <algorithm>
#include <atomic>
#include <bit>
#include <cmath>
#include <fstream>
#include <limits>
#include <system_error>
#include <utility>
#include <vector>

namespace tabletfx::nam {

static_assert(std::atomic<std::uint32_t>::is_always_lock_free,
              "NAM audio-thread control values require lock-free 32-bit atomics");
static_assert(sizeof(float) == sizeof(std::uint32_t),
              "NAM audio-thread float controls require 32-bit float values");
namespace {

[[nodiscard]] std::string read_bounded_document(
    const std::filesystem::path& path, const InspectionLimits& limits) {
    constexpr std::uintmax_t hard_file_limit = 64U * 1024U * 1024U;
    const std::uintmax_t file_limit = std::min(
        static_cast<std::uintmax_t>(limits.max_file_bytes), hard_file_limit);
    std::error_code file_size_error;
    const std::uintmax_t file_size = std::filesystem::file_size(path, file_size_error);
    if (file_size_error) {
        throw ModelRuntimeError(ModelRuntimeErrorCode::IoFailure,
                                "NAM model file size could not be read");
    }
    if (file_size == 0U || file_size > file_limit ||
        file_size > static_cast<std::uintmax_t>(
                        std::numeric_limits<std::streamsize>::max())) {
        throw InspectionError(file_size == 0U ? InspectionErrorCode::MalformedJson
                                               : InspectionErrorCode::FileTooLarge,
                              "NAM model file is empty or exceeds the configured byte limit");
    }
    std::ifstream input(path, std::ios::binary);
    if (!input.is_open()) {
        throw ModelRuntimeError(ModelRuntimeErrorCode::IoFailure,
                                "NAM model file could not be opened");
    }
    std::string document(static_cast<std::size_t>(file_size), '\0');
    input.read(document.data(), static_cast<std::streamsize>(document.size()));
    if (input.gcount() != static_cast<std::streamsize>(document.size())) {
        throw ModelRuntimeError(ModelRuntimeErrorCode::IoFailure,
                                "NAM model file changed or ended during reading");
    }
    if (input.peek() != std::char_traits<char>::eof()) {
        throw InspectionError(InspectionErrorCode::FileTooLarge,
                              "NAM model file grew beyond the configured byte limit");
    }
    if (input.bad()) {
        throw ModelRuntimeError(ModelRuntimeErrorCode::IoFailure,
                                "NAM model file could not be read completely");
    }
    return document;
}

[[nodiscard]] bool is_a2_wavenet(const nlohmann::json& model) {
    if (!model.is_object() || !model.contains("architecture") ||
        model["architecture"] != "WaveNet" || !model.contains("config") ||
        !model["config"].is_object()) {
        return false;
    }
    int channels = 0;
    return ::nam::wavenet::a2_fast::is_a2_shape(model["config"], &channels) &&
           (channels == 3 || channels == 8);
}

[[nodiscard]] bool supports_a2_runtime(const nlohmann::json& model) {
    if (!model.is_object() || !model.contains("architecture") ||
        !model["architecture"].is_string()) {
        return false;
    }
    if (model["architecture"] == "WaveNet") {
        return is_a2_wavenet(model);
    }
    if (model["architecture"] != "SlimmableContainer" ||
        !model.contains("config") || !model["config"].is_object() ||
        !model["config"].contains("submodels") ||
        !model["config"]["submodels"].is_array()) {
        return false;
    }
    const auto& submodels = model["config"]["submodels"];
    if (submodels.empty() || submodels.size() > 2U) {
        return false;
    }
    double previous_maximum = -1.0;
    for (const auto& submodel : submodels) {
        if (!submodel.is_object() || !submodel.contains("max_value") ||
            !submodel["max_value"].is_number() || !submodel.contains("model")) {
            return false;
        }
        const double maximum = submodel["max_value"].get<double>();
        if (!std::isfinite(maximum) || maximum <= previous_maximum ||
            maximum > 1.0 || !is_a2_wavenet(submodel["model"])) {
            return false;
        }
        previous_maximum = maximum;
    }
    return true;
}

[[nodiscard]] bool is_slimmable_wavenet_config(
    const nlohmann::json& config) {
    if (!config.is_object() || !config.contains("layers") ||
        !config["layers"].is_array()) {
        return false;
    }
    for (const auto& layer : config["layers"]) {
        if (!layer.is_object() || !layer.contains("slimmable") ||
            !layer["slimmable"].is_object()) {
            continue;
        }
        const auto& slimmable = layer["slimmable"];
        if (slimmable.value("method", std::string{}) ==
            "slice_channels_uniform") {
            return true;
        }
    }
    return false;
}

[[nodiscard]] ::nam::SlimmableModel* slimmable_model_for(
    ::nam::DSP* dsp, const nlohmann::json& model) {
    if (dsp == nullptr || !model.is_object() ||
        !model.contains("architecture") ||
        !model["architecture"].is_string()) {
        return nullptr;
    }
    if (model["architecture"] == "SlimmableContainer") {
        return static_cast<::nam::container::ContainerModel*>(dsp);
    }
    if (model["architecture"] == "WaveNet" && model.contains("config") &&
        is_slimmable_wavenet_config(model["config"])) {
        return static_cast<::nam::slimmable_wavenet::SlimmableWavenet*>(dsp);
    }
    return nullptr;
}

[[nodiscard]] bool same_post_processing_options(
    const PostProcessingOptions& left,
    const PostProcessingOptions& right) noexcept {
    const AmpEqSettings& a = left.amp_eq;
    const AmpEqSettings& b = right.amp_eq;
    return left.normalization_enabled == right.normalization_enabled &&
        left.normalization_trim_db == right.normalization_trim_db &&
        a.enabled == b.enabled && a.bass_db == b.bass_db &&
        a.mid_db == b.mid_db && a.treble_db == b.treble_db &&
        a.low_cut_enabled == b.low_cut_enabled &&
        a.high_cut_enabled == b.high_cut_enabled &&
        a.low_cut_hz == b.low_cut_hz && a.high_cut_hz == b.high_cut_hz &&
        a.low_mid_hz == b.low_mid_hz && a.low_mid_db == b.low_mid_db &&
        a.low_mid_q == b.low_mid_q && a.presence_hz == b.presence_hz &&
        a.presence_db == b.presence_db && a.presence_q == b.presence_q &&
        a.depth_db == b.depth_db && a.depth_hz == b.depth_hz &&
        left.tone_tilt_gain_db == right.tone_tilt_gain_db;
}

[[nodiscard]] bool valid_file_sha256(const std::string& value) noexcept {
    return value.size() == 64U &&
        std::all_of(value.begin(), value.end(), [](const unsigned char digit) {
            return (digit >= '0' && digit <= '9') ||
                   (digit >= 'a' && digit <= 'f');
        });
}

void validate_runtime_options(const ModelRuntimeOptions& options) {
    if (!std::isfinite(options.sample_rate_hz) ||
        options.sample_rate_hz < 8000.0 || options.sample_rate_hz > 384000.0 ||
        options.max_block_frames == 0U || options.max_block_frames > 4096U ||
        options.max_block_frames > static_cast<std::size_t>(
                                       std::numeric_limits<int>::max()) ||
        options.inspection_limits.max_file_bytes == 0U ||
        (options.model_quality != ModelQuality::Full &&
         options.model_quality != ModelQuality::Lite) ||
        (options.expected_model_file_sha256.has_value() &&
         !valid_file_sha256(*options.expected_model_file_sha256)) ||
        (options.model_quality == ModelQuality::Lite &&
         !options.expected_model_file_sha256.has_value()) ||
        !std::isfinite(options.input_compensation_db) ||
        options.input_compensation_db < -24.0F ||
        options.input_compensation_db > 24.0F ||
        (options.input_calibration_reference_db_u.has_value() &&
         (!std::isfinite(*options.input_calibration_reference_db_u) ||
          *options.input_calibration_reference_db_u < -20.0 ||
          *options.input_calibration_reference_db_u > 40.0)) ||
        !valid_post_processing_options(options.post_processing)) {
        throw ModelRuntimeError(ModelRuntimeErrorCode::InvalidOptions,
                                "NAM runtime options are outside the supported bounds");
    }
}

} // namespace

ModelRuntimeError::ModelRuntimeError(ModelRuntimeErrorCode code,
                                     std::string message)
    : std::runtime_error(std::move(message)), code_(code) {}

ModelRuntimeErrorCode ModelRuntimeError::code() const noexcept {
    return code_;
}

struct NamAmpModel::Impl {
    Inspection inspection;
    std::unique_ptr<::nam::DSP> dsp;
    PostProcessor post_processors[2]{};
    std::vector<float> input_scratch;
    std::vector<float> output_scratch;
    std::atomic<std::uint32_t> input_compensation_db_bits{
        std::bit_cast<std::uint32_t>(0.0F)};
    std::atomic<std::uint32_t> input_compensation_target_gain_bits{
        std::bit_cast<std::uint32_t>(1.0F)};
    std::atomic<std::uint32_t> tone_tilt_gain_db_bits{
        std::bit_cast<std::uint32_t>(0.0F)};
    std::atomic<std::uint32_t> tone_tilt_target_gain_bits{
        std::bit_cast<std::uint32_t>(1.0F)};
    std::atomic<std::uint32_t> post_processing_active_index{0U};
    std::atomic<bool> post_processing_transition_active{false};
    std::atomic<std::uint32_t> post_processing_transition_remaining{0U};
    float input_calibration_adjustment_db = 0.0F;
    float input_compensation_gain = 1.0F;
    float input_compensation_ramp_target_gain = 1.0F;
    float input_compensation_gain_step = 0.0F;
    std::uint16_t input_compensation_ramp_remaining = 0U;
    float tone_tilt_ramp_target_gain = 1.0F;
    double sample_rate_hz = 48000.0;
    PostProcessingOptions post_processing_options{};
    std::uint32_t post_processing_transition_target_index = 1U;
    std::uint32_t post_processing_transition_total = 0U;
    std::uint32_t post_processing_transition_position = 0U;
    std::size_t max_block_frames = 0U;
    std::size_t weight_payload_bytes = 0U;
    bool weights_hash_verified = false;
    ModelQuality model_quality = ModelQuality::Full;
    bool slimmable_quality_applied = false;
    std::atomic<bool> processing_failed{false};
};

NamAmpModel::NamAmpModel(std::unique_ptr<Impl> impl) noexcept
    : impl_(std::move(impl)) {}

NamAmpModel::~NamAmpModel() = default;
NamAmpModel::NamAmpModel(NamAmpModel&& other) noexcept = default;
NamAmpModel& NamAmpModel::operator=(NamAmpModel&& other) noexcept = default;

NamAmpModel NamAmpModel::load_file(const std::filesystem::path& path,
                                   const ModelRuntimeOptions& options) {
    validate_runtime_options(options);
    std::string document = read_bounded_document(
        path, options.inspection_limits);
    return load_document(std::move(document), options);
}

NamAmpModel NamAmpModel::load_document(
    std::string document, const ModelRuntimeOptions& options) {
    validate_runtime_options(options);
    constexpr std::uintmax_t hard_file_limit = 64U * 1024U * 1024U;
    const std::uintmax_t document_bytes =
        static_cast<std::uintmax_t>(document.size());
    const std::uintmax_t document_limit = std::min(
        static_cast<std::uintmax_t>(options.inspection_limits.max_file_bytes),
        hard_file_limit);
    if (document.empty() || document_bytes > document_limit) {
        throw InspectionError(document.empty() ? InspectionErrorCode::MalformedJson
                                                : InspectionErrorCode::FileTooLarge,
                              "NAM document is empty or exceeds the configured byte limit");
    }

    Inspection inspection = inspect_nam_document(
        document, options.inspection_limits);
    if (options.expected_model_file_sha256.has_value() &&
        inspection.file_sha256 != *options.expected_model_file_sha256) {
        throw ModelRuntimeError(ModelRuntimeErrorCode::ModelIdentityMismatch,
                                "NAM model file SHA-256 does not match the saved quality preference identity");
    }
    PostProcessor post_processors[2]{};
    for (PostProcessor& post_processor : post_processors) {
        if (!post_processor.prepare(options.sample_rate_hz,
                                    inspection.metadata.loudness_db,
                                    options.post_processing)) {
            throw ModelRuntimeError(ModelRuntimeErrorCode::InvalidOptions,
                                    "NAM post-processing settings are outside the supported bounds");
        }
    }

    bool hash_verified = false;
    if (inspection.claimed_weights_hash.has_value()) {
        const std::string computed = calculate_nam_weights_hash(
            document, options.inspection_limits);
        if (computed != *inspection.claimed_weights_hash) {
            throw ModelRuntimeError(ModelRuntimeErrorCode::WeightsHashMismatch,
                                    "NAM weights_hash does not match the model weights");
        }
        hash_verified = true;
    }

    nlohmann::json model = nlohmann::json::parse(document.begin(), document.end());
    std::string{}.swap(document);

    if (!supports_a2_runtime(model)) {
        throw ModelRuntimeError(ModelRuntimeErrorCode::UnsupportedArchitecture,
                                "Only A2-shaped WaveNet and SlimmableContainer models are currently supported");
    }
    if (!model.contains("sample_rate") && inspection.sample_rate_assumed) {
        // NAM Core treats an absent rate as unknown. Set the documented format
        // default in the parsed copy so Reset sees the explicit 48 kHz value.
        model["sample_rate"] = inspection.sample_rate_hz;
    }
    if (std::abs(inspection.sample_rate_hz - options.sample_rate_hz) > 1.0e-6) {
        throw ModelRuntimeError(ModelRuntimeErrorCode::UnsupportedSampleRate,
                                "NAM model and host sample rates must match until device-rate adaptation is integrated");
    }

    std::unique_ptr<::nam::DSP> dsp;
    bool slimmable_quality_applied = false;
    try {
        ::nam::dspData config;
        config.version = model.at("version").get<std::string>();
        config.architecture = model.at("architecture").get<std::string>();
        config.config = model.at("config");
        config.metadata = model.value("metadata", nlohmann::json());
        config.weights = model.at("weights").get<std::vector<float>>();
        config.expected_sample_rate = inspection.sample_rate_hz;

        ::nam::DspLoadOptions load_options;
        load_options.prewarm = false;
        dsp = ::nam::get_dsp(config, load_options);
        auto* const slimmable = slimmable_model_for(dsp.get(), model);
        slimmable_quality_applied = slimmable != nullptr;
        // Release the parsed envelope and nested serialized weights before the
        // model state is reset and prewarmed. The Core owns the active DSP data.
        model = nullptr;
        config.config = nullptr;
        config.metadata = nullptr;
        std::vector<float>{}.swap(config.weights);
        if (!dsp || dsp->NumInputChannels() != 1 || dsp->NumOutputChannels() != 1) {
            throw ModelRuntimeError(ModelRuntimeErrorCode::InvalidChannels,
                                    "NAM A2 runtime requires a mono-in/mono-out model");
        }
        dsp->SetPrewarmOnReset(false);
        dsp->Reset(options.sample_rate_hz,
                   static_cast<int>(options.max_block_frames));
        if (slimmable != nullptr) {
            // Core implementations select/reset their target model here. This
            // remains on the control thread and precedes the first prewarm and
            // publication; ordinary A2 WaveNets do not implement this API.
            slimmable->SetSlimmableSize(
                options.model_quality == ModelQuality::Lite ? 0.0 : 1.0);
        }
        dsp->prewarm();
    } catch (const ModelRuntimeError&) {
        throw;
    } catch (const std::exception& error) {
        throw ModelRuntimeError(ModelRuntimeErrorCode::CoreLoadFailure,
                                std::string("NAM Core failed to construct or prewarm the model: ") +
                                    error.what());
    }

    auto impl = std::make_unique<Impl>();
    impl->inspection = std::move(inspection);
    impl->dsp = std::move(dsp);
    impl->post_processors[0] = std::move(post_processors[0]);
    impl->post_processors[1] = std::move(post_processors[1]);
    impl->sample_rate_hz = options.sample_rate_hz;
    impl->post_processing_options = options.post_processing;
    impl->input_scratch.resize(options.max_block_frames);
    impl->output_scratch.resize(options.max_block_frames);
    impl->input_compensation_db_bits.store(
        std::bit_cast<std::uint32_t>(options.input_compensation_db),
        std::memory_order_relaxed);
    if (options.input_calibration_reference_db_u.has_value() &&
        impl->inspection.metadata.input_level_dbu.has_value() &&
        calibration_metadata_status(impl->inspection.metadata) !=
            CalibrationMetadataStatus::Invalid) {
        const double adjustment_db =
            *options.input_calibration_reference_db_u -
            *impl->inspection.metadata.input_level_dbu;
        if (std::isfinite(adjustment_db) &&
            std::isfinite(static_cast<float>(adjustment_db))) {
            impl->input_calibration_adjustment_db =
                static_cast<float>(adjustment_db);
        }
    }
    impl->input_compensation_gain = std::pow(
        10.0F, (options.input_compensation_db +
                impl->input_calibration_adjustment_db) / 20.0F);
    impl->input_compensation_target_gain_bits.store(
        std::bit_cast<std::uint32_t>(impl->input_compensation_gain),
        std::memory_order_relaxed);
    impl->input_compensation_ramp_target_gain = impl->input_compensation_gain;
    const float tone_tilt_gain_db = options.post_processing.tone_tilt_gain_db;
    const float tone_tilt_gain = std::pow(10.0F, tone_tilt_gain_db / 20.0F);
    impl->tone_tilt_gain_db_bits.store(
        std::bit_cast<std::uint32_t>(tone_tilt_gain_db),
        std::memory_order_relaxed);
    impl->tone_tilt_target_gain_bits.store(
        std::bit_cast<std::uint32_t>(tone_tilt_gain),
        std::memory_order_relaxed);
    impl->tone_tilt_ramp_target_gain = tone_tilt_gain;
    impl->max_block_frames = options.max_block_frames;
    impl->weights_hash_verified = hash_verified;
    impl->model_quality = options.model_quality;
    impl->slimmable_quality_applied = slimmable_quality_applied;
    impl->weight_payload_bytes = impl->inspection.weight_count * sizeof(float);
    return NamAmpModel(std::move(impl));
}

std::size_t NamAmpModel::memory_bytes() const noexcept {
    if (!impl_) {
        return sizeof(*this);
    }
    // The Core API does not expose all internal activation/history buffers.
    // This reports a lower bound: wrapper, preallocated scratch and model
    // parameter payload, not allocator metadata or the full Core state.
    return sizeof(*this) + sizeof(Impl) + scratch_bytes() +
           model_weight_payload_bytes();
}

const Inspection& NamAmpModel::inspection() const noexcept {
    static const Inspection empty{};
    return impl_ ? impl_->inspection : empty;
}

bool NamAmpModel::weights_hash_verified() const noexcept {
    return impl_ && impl_->weights_hash_verified;
}

ModelQuality NamAmpModel::model_quality() const noexcept {
    return impl_ ? impl_->model_quality : ModelQuality::Full;
}

bool NamAmpModel::slimmable_quality_applied() const noexcept {
    return impl_ && impl_->slimmable_quality_applied;
}

bool NamAmpModel::processing_failed() const noexcept {
    return !impl_ || impl_->processing_failed.load(std::memory_order_acquire);
}

std::size_t NamAmpModel::scratch_bytes() const noexcept {
    return impl_ ? (impl_->input_scratch.capacity() +
                    impl_->output_scratch.capacity()) * sizeof(float) : 0U;
}

std::size_t NamAmpModel::model_weight_payload_bytes() const noexcept {
    return impl_ ? impl_->weight_payload_bytes : 0U;
}

float NamAmpModel::input_compensation_db() const noexcept {
    return impl_
        ? std::bit_cast<float>(impl_->input_compensation_db_bits.load(
              std::memory_order_relaxed))
        : 0.0F;
}

float NamAmpModel::input_calibration_adjustment_db() const noexcept {
    return impl_ ? impl_->input_calibration_adjustment_db : 0.0F;
}

bool NamAmpModel::set_input_compensation_db(const float value) noexcept {
    if (!impl_ || !std::isfinite(value) || value < -24.0F || value > 24.0F) {
        return false;
    }
    const float gain = std::pow(
        10.0F, (value + impl_->input_calibration_adjustment_db) / 20.0F);
    if (!std::isfinite(gain) || gain <= 0.0F) return false;
    impl_->input_compensation_db_bits.store(
        std::bit_cast<std::uint32_t>(value), std::memory_order_relaxed);
    impl_->input_compensation_target_gain_bits.store(
        std::bit_cast<std::uint32_t>(gain), std::memory_order_release);
    return true;
}

float NamAmpModel::tone_tilt_gain_db() const noexcept {
    return impl_
        ? std::bit_cast<float>(impl_->tone_tilt_gain_db_bits.load(
              std::memory_order_relaxed))
        : 0.0F;
}

bool NamAmpModel::set_tone_tilt_gain_db(const float value) noexcept {
    if (!impl_ || !std::isfinite(value) || value < -6.0F || value > 6.0F) {
        return false;
    }
    const float gain = std::pow(10.0F, value / 20.0F);
    if (!std::isfinite(gain) || gain <= 0.0F) return false;
    impl_->post_processing_options.tone_tilt_gain_db = value;
    impl_->tone_tilt_gain_db_bits.store(
        std::bit_cast<std::uint32_t>(value), std::memory_order_relaxed);
    impl_->tone_tilt_target_gain_bits.store(
        std::bit_cast<std::uint32_t>(gain), std::memory_order_release);
    return true;
}

bool NamAmpModel::set_post_processing_options(
    const PostProcessingOptions& options) noexcept {
    if (!impl_ || !valid_post_processing_options(options) ||
        impl_->post_processing_transition_active.load(
            std::memory_order_acquire)) {
        return false;
    }
    if (same_post_processing_options(options,
                                    impl_->post_processing_options)) {
        return true;
    }

    PostProcessor candidate;
    if (!candidate.prepare(impl_->sample_rate_hz,
                           impl_->inspection.metadata.loudness_db,
                           options)) {
        return false;
    }
    const std::uint32_t active = impl_->post_processing_active_index.load(
        std::memory_order_acquire);
    const std::uint32_t target = active == 0U ? 1U : 0U;
    impl_->post_processors[target] = std::move(candidate);
    impl_->post_processing_options = options;
    const float tone_tilt_gain = std::pow(
        10.0F, options.tone_tilt_gain_db / 20.0F);
    impl_->tone_tilt_gain_db_bits.store(
        std::bit_cast<std::uint32_t>(options.tone_tilt_gain_db),
        std::memory_order_relaxed);
    impl_->tone_tilt_target_gain_bits.store(
        std::bit_cast<std::uint32_t>(tone_tilt_gain),
        std::memory_order_release);
    impl_->post_processing_transition_target_index = target;
    impl_->post_processing_transition_total = static_cast<std::uint32_t>(
        std::ceil(impl_->sample_rate_hz * PostProcessor::kSmoothingSeconds));
    impl_->post_processing_transition_position = 0U;
    impl_->post_processing_transition_remaining.store(
        impl_->post_processing_transition_total, std::memory_order_relaxed);
    impl_->post_processing_transition_active.store(
        true, std::memory_order_release);
    return true;
}

std::size_t NamAmpModel::post_processing_transition_frames() const noexcept {
    return impl_ ? impl_->post_processing_transition_remaining.load(
                       std::memory_order_acquire)
                 : 0U;
}

std::size_t NamAmpModel::post_processing_memory_bytes() const noexcept {
    return impl_ ? 2U * sizeof(PostProcessor) : 0U;
}

float NamAmpModel::normalization_adjustment_db() const noexcept {
    if (!impl_) return 0.0F;
    const std::uint32_t active = impl_->post_processing_active_index.load(
        std::memory_order_acquire);
    return impl_->post_processors[active].normalization_adjustment_db();
}

void NamAmpModel::process(std::span<float> interleaved,
                          std::uint16_t channels) noexcept {
    process_impl(interleaved, channels, true);
}

void NamAmpModel::process_bypassed(std::span<float> interleaved,
                                   std::uint16_t channels) noexcept {
    // Keep the recurrent model state current while its output is crossfaded
    // out. It uses the same preallocated float32 scratch as active processing.
    process_impl(interleaved, channels, false);
}

void NamAmpModel::process_impl(std::span<float> interleaved,
                               std::uint16_t channels,
                               bool audible) noexcept {
    if (!impl_ || processing_failed() ||
        (channels != 1U && channels != 2U) ||
        interleaved.size() % channels != 0U) {
        return;
    }
    const std::size_t total_frames = interleaved.size() / channels;
    for (std::size_t block_start = 0U; block_start < total_frames;) {
        const std::size_t block_frames = std::min(
            impl_->max_block_frames, total_frames - block_start);
        const float requested_gain = std::bit_cast<float>(
            impl_->input_compensation_target_gain_bits.load(
                std::memory_order_acquire));
        if (requested_gain != impl_->input_compensation_ramp_target_gain) {
            impl_->input_compensation_ramp_target_gain = requested_gain;
            constexpr std::uint16_t kCompensationRampFrames = 256U;
            impl_->input_compensation_gain_step =
                (requested_gain - impl_->input_compensation_gain) /
                static_cast<float>(kCompensationRampFrames);
            impl_->input_compensation_ramp_remaining = kCompensationRampFrames;
        }
        bool finite_input = true;
        if (impl_->input_compensation_ramp_remaining > 0U) {
            for (std::size_t frame = 0U; frame < block_frames; ++frame) {
                const std::size_t sample_index = (block_start + frame) * channels;
                const float sample = interleaved[sample_index];
                if (!std::isfinite(sample)) {
                    finite_input = false;
                    break;
                }
                impl_->input_compensation_gain +=
                    impl_->input_compensation_gain_step;
                --impl_->input_compensation_ramp_remaining;
                if (impl_->input_compensation_ramp_remaining == 0U) {
                    impl_->input_compensation_gain =
                        impl_->input_compensation_ramp_target_gain;
                }
                const float compensated =
                    sample * impl_->input_compensation_gain;
                if (!std::isfinite(compensated)) {
                    finite_input = false;
                    break;
                }
                impl_->input_scratch[frame] = compensated;
            }
        } else if (impl_->input_compensation_gain == 1.0F) {
            for (std::size_t frame = 0U; frame < block_frames; ++frame) {
                const std::size_t sample_index = (block_start + frame) * channels;
                const float sample = interleaved[sample_index];
                if (!std::isfinite(sample)) {
                    finite_input = false;
                    break;
                }
                impl_->input_scratch[frame] = sample;
            }
        } else {
            for (std::size_t frame = 0U; frame < block_frames; ++frame) {
                const std::size_t sample_index = (block_start + frame) * channels;
                const float sample = interleaved[sample_index];
                if (!std::isfinite(sample)) {
                    finite_input = false;
                    break;
                }
                const float compensated =
                    sample * impl_->input_compensation_gain;
                if (!std::isfinite(compensated)) {
                    finite_input = false;
                    break;
                }
                impl_->input_scratch[frame] = compensated;
            }
        }
        if (!finite_input) {
            return;
        }
        float* input_channels[]{impl_->input_scratch.data()};
        float* output_channels[]{impl_->output_scratch.data()};
        try {
            impl_->dsp->process(input_channels, output_channels,
                                static_cast<int>(block_frames));
        } catch (...) {
            impl_->processing_failed.store(true, std::memory_order_release);
            return;
        }
        for (std::size_t frame = 0U; frame < block_frames; ++frame) {
            if (!std::isfinite(impl_->output_scratch[frame])) {
                impl_->processing_failed.store(true, std::memory_order_release);
                return;
            }
        }
        const float requested_tone_tilt_gain = std::bit_cast<float>(
            impl_->tone_tilt_target_gain_bits.load(std::memory_order_acquire));
        if (requested_tone_tilt_gain != impl_->tone_tilt_ramp_target_gain) {
            impl_->tone_tilt_ramp_target_gain = requested_tone_tilt_gain;
            for (PostProcessor& processor : impl_->post_processors) {
                processor.set_tone_tilt_target_gain(requested_tone_tilt_gain);
            }
        }
        std::span<float> output(
            impl_->output_scratch.data(), block_frames);
        std::size_t output_frame = 0U;
        while (output_frame < output.size()) {
            if (!impl_->post_processing_transition_active.load(
                    std::memory_order_acquire)) {
                const std::uint32_t active =
                    impl_->post_processing_active_index.load(
                        std::memory_order_acquire);
                impl_->post_processors[active].process(
                    output.subspan(output_frame));
                break;
            }

            const std::uint32_t active =
                impl_->post_processing_active_index.load(
                    std::memory_order_acquire);
            const std::uint32_t target =
                impl_->post_processing_transition_target_index;
            const std::uint32_t total =
                impl_->post_processing_transition_total;
            std::uint32_t& position =
                impl_->post_processing_transition_position;
            for (; output_frame < output.size() && position < total;
                 ++output_frame) {
                const float input = output[output_frame];
                const float previous =
                    impl_->post_processors[active].process_sample(input);
                const float next =
                    impl_->post_processors[target].process_sample(input);
                const float mix = static_cast<float>(position + 1U) /
                    static_cast<float>(total);
                output[output_frame] = previous + (next - previous) * mix;
                ++position;
            }
            if (position >= total) {
                impl_->post_processing_active_index.store(
                    target, std::memory_order_release);
                impl_->post_processing_transition_remaining.store(
                    0U, std::memory_order_relaxed);
                impl_->post_processing_transition_active.store(
                    false, std::memory_order_release);
            } else {
                impl_->post_processing_transition_remaining.store(
                    total - position, std::memory_order_release);
            }
        }
        for (std::size_t frame = 0U; frame < block_frames; ++frame) {
            if (!std::isfinite(impl_->output_scratch[frame])) {
                impl_->processing_failed.store(true, std::memory_order_release);
                return;
            }
        }
        if (audible) {
            for (std::size_t frame = 0U; frame < block_frames; ++frame) {
                const std::size_t sample_index = (block_start + frame) * channels;
                const float sample = impl_->output_scratch[frame];
                interleaved[sample_index] = sample;
                if (channels == 2U) {
                    interleaved[sample_index + 1U] = sample;
                }
            }
        }
        block_start += block_frames;
    }
}

} // namespace tabletfx::nam
