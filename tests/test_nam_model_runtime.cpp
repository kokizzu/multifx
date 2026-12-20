#include "tabletfx/nam/model_runtime.hpp"

#include "tabletfx/audio/realtime_effect_graph_switcher.hpp"
#include "tabletfx/wav.hpp"
#include "../third_party/NeuralAmpModelerCore/Dependencies/nlohmann/json.hpp"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <limits>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const char* message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

std::filesystem::path write_temp_model(std::string_view document) {
    const auto suffix = std::chrono::steady_clock::now().time_since_epoch().count();
    const auto path = std::filesystem::temp_directory_path() /
        ("tabletfx-nam-runtime-" + std::to_string(suffix) + ".nam");
    std::ofstream output(path, std::ios::binary);
    require(static_cast<bool>(output), "temporary NAM model could not be created");
    output.write(document.data(), static_cast<std::streamsize>(document.size()));
    require(static_cast<bool>(output), "temporary NAM model could not be written");
    return path;
}

void test_nam_weights_hash_vectors_and_structure() {
    const std::string leaf =
        R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[1,2,0]})";
    require(tabletfx::nam::calculate_nam_weights_hash(leaf) ==
                "nam-content-v1:9fbc5cf74b19f1471f76735db8faafd858e56f003a4c084b0b5e8f6eee355e02",
            "NAM leaf weight hash differs from the official float32 vector");

    const std::string negative_zero =
        R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[1,2,-0.0]})";
    require(tabletfx::nam::calculate_nam_weights_hash(negative_zero) ==
                tabletfx::nam::calculate_nam_weights_hash(leaf),
            "NAM content hash did not normalize negative zero");

    const std::string sequential =
        R"({"version":"0.7.0","architecture":"Sequential","config":{"models":[{"version":"0.7.0","architecture":"Linear","config":{},"weights":[1]},{"version":"0.7.0","architecture":"Linear","config":{},"weights":[2]}]},"weights":[]})";
    const std::string reversed =
        R"({"version":"0.7.0","architecture":"Sequential","config":{"models":[{"version":"0.7.0","architecture":"Linear","config":{},"weights":[2]},{"version":"0.7.0","architecture":"Linear","config":{},"weights":[1]}]},"weights":[]})";
    require(tabletfx::nam::calculate_nam_weights_hash(sequential) !=
                tabletfx::nam::calculate_nam_weights_hash(reversed),
            "NAM Sequential hash ignored model order");

    const std::string slimmable =
        R"({"version":"0.7.0","architecture":"SlimmableContainer","config":{"submodels":[{"max_value":1,"model":{"version":"0.7.0","architecture":"Linear","config":{},"weights":[2]}},{"max_value":0.5,"model":{"version":"0.7.0","architecture":"Linear","config":{},"weights":[1]}}]},"weights":[]})";
    const std::string slimmable_sorted =
        R"({"version":"0.7.0","architecture":"SlimmableContainer","config":{"submodels":[{"max_value":0.5,"model":{"version":"0.7.0","architecture":"Linear","config":{},"weights":[1]}},{"max_value":1,"model":{"version":"0.7.0","architecture":"Linear","config":{},"weights":[2]}}]},"weights":[]})";
    require(tabletfx::nam::calculate_nam_weights_hash(slimmable) ==
                tabletfx::nam::calculate_nam_weights_hash(slimmable_sorted),
            "NAM SlimmableContainer hash did not sort submodels by max_value");
}

void test_hash_claim_mismatch_is_rejected_before_architecture_loading() {
    const std::string mismatched =
        R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[1,2,0],"weights_hash":"nam-content-v1:0000000000000000000000000000000000000000000000000000000000000000"})";
    const auto path = write_temp_model(mismatched);
    try {
        bool rejected = false;
        try {
            (void)tabletfx::nam::NamAmpModel::load_file(path);
        } catch (const tabletfx::nam::ModelRuntimeError& error) {
            rejected = error.code() ==
                tabletfx::nam::ModelRuntimeErrorCode::WeightsHashMismatch;
        }
        require(rejected, "a false NAM weights_hash claim was not rejected");
    } catch (...) {
        std::error_code ignored;
        std::filesystem::remove(path, ignored);
        throw;
    }
    std::error_code ignored;
    std::filesystem::remove(path, ignored);

    bool memory_hash_rejected = false;
    try {
        (void)tabletfx::nam::NamAmpModel::load_document(mismatched);
    } catch (const tabletfx::nam::ModelRuntimeError& error) {
        memory_hash_rejected = error.code() ==
            tabletfx::nam::ModelRuntimeErrorCode::WeightsHashMismatch;
    }
    require(memory_hash_rejected,
            "in-memory NAM loading accepted a false weights_hash claim");

    const std::string valid_claim =
        R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[1,2,0],"weights_hash":"nam-content-v1:9fbc5cf74b19f1471f76735db8faafd858e56f003a4c084b0b5e8f6eee355e02"})";
    const auto valid_path = write_temp_model(valid_claim);
    try {
        bool hash_accepted = false;
        try {
            (void)tabletfx::nam::NamAmpModel::load_file(valid_path);
        } catch (const tabletfx::nam::ModelRuntimeError& error) {
            hash_accepted = error.code() ==
                tabletfx::nam::ModelRuntimeErrorCode::UnsupportedArchitecture;
        }
        require(hash_accepted,
                "valid NAM weight hash was rejected as a mismatch");
    } catch (...) {
        std::error_code ignored_valid;
        std::filesystem::remove(valid_path, ignored_valid);
        throw;
    }
    std::error_code ignored_valid;
    std::filesystem::remove(valid_path, ignored_valid);

    bool memory_hash_accepted = false;
    try {
        (void)tabletfx::nam::NamAmpModel::load_document(valid_claim);
    } catch (const tabletfx::nam::ModelRuntimeError& error) {
        memory_hash_accepted = error.code() ==
            tabletfx::nam::ModelRuntimeErrorCode::UnsupportedArchitecture;
    }
    require(memory_hash_accepted,
            "in-memory NAM loading rejected a valid hash before checking architecture");
}

void test_a2_runtime_on_local_prerecorded_guitar() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_path = root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";

    const tabletfx::AudioBuffer guitar = tabletfx::read_wav(guitar_path);
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() > 512U,
            "local Guitar-TECHS DI fixture is not 48 kHz stereo prerecorded guitar");

    tabletfx::nam::ModelRuntimeOptions options;
    options.max_block_frames = 128U;
    auto model = tabletfx::nam::NamAmpModel::load_file(model_path, options);
    require(model.inspection().architecture_id ==
                tabletfx::nam::ArchitectureId::SlimmableContainer,
            "A2 example was not inspected as a SlimmableContainer");
    require(!model.inspection().claimed_weights_hash.has_value() &&
                !model.weights_hash_verified(),
            "A2 sample's absent hash claim was incorrectly reported as verified");
    require(model.scratch_bytes() == 128U * 2U * sizeof(float),
            "NAM scratch storage differs from the fixed 128-frame mono buffers");
    require(model.model_weight_payload_bytes() ==
                model.inspection().weight_count * sizeof(float) &&
                model.memory_bytes() >= model.scratch_bytes() +
                                        model.model_weight_payload_bytes(),
            "NAM memory accounting omitted scratch or the weight payload lower bound");

    constexpr std::size_t frames = 257U;
    std::vector<float> processed(guitar.interleaved.begin(),
                                 guitar.interleaved.begin() +
                                     static_cast<std::ptrdiff_t>(frames * 2U));
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    model.process(processed, 2U);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "first multi-block NAM process call allocated on the audio path");
    require(!model.processing_failed(), "NAM A2 processing reported a runtime fault");
    bool audible = false;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float left = processed[frame * 2U];
        const float right = processed[frame * 2U + 1U];
        require(std::isfinite(left) && left == right,
                "NAM stereo output is non-finite or not the duplicated mono result");
        audible = audible || std::abs(left) > 1.0e-5F;
    }
    require(audible, "NAM A2 model produced no audible samples from the guitar fixture");

    std::vector<float> bypassed(guitar.interleaved.begin(),
                                guitar.interleaved.begin() + 256);
    const std::vector<float> dry = bypassed;
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    model.process_bypassed(bypassed, 2U);
    for (int block = 0; block < 32; ++block) {
        model.process(processed, 2U);
    }
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "NAM process or bypass-state advancement allocated on the audio path");
    require(bypassed == dry, "NAM bypass advancement changed the dry samples");
    require(!model.processing_failed(), "NAM model failed during repeated processing");
}

void test_in_memory_a2_load_matches_file_runtime() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_path = root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    std::ifstream model_file(model_path, std::ios::binary);
    require(static_cast<bool>(model_file), "A2 example model could not be opened");
    std::string document{std::istreambuf_iterator<char>(model_file),
                         std::istreambuf_iterator<char>()};
    require(!document.empty(), "A2 example model document is empty");

    const tabletfx::AudioBuffer guitar = tabletfx::read_wav(guitar_path);
    constexpr std::size_t frames = 4096U;
    std::vector<float> from_file(guitar.interleaved.begin(),
        guitar.interleaved.begin() + static_cast<std::ptrdiff_t>(frames * 2U));
    std::vector<float> from_memory = from_file;
    tabletfx::nam::ModelRuntimeOptions options;
    options.max_block_frames = 128U;
    auto file_model = tabletfx::nam::NamAmpModel::load_file(model_path, options);
    auto memory_model = tabletfx::nam::NamAmpModel::load_document(
        std::move(document), options);
    file_model.process(from_file, 2U);
    memory_model.process(from_memory, 2U);

    require(from_memory == from_file,
            "in-memory A2 loading changed output versus file-backed loading");
    require(!memory_model.processing_failed(),
            "in-memory A2 runtime reported a processing failure");
    require(memory_model.inspection().architecture_id ==
                file_model.inspection().architecture_id &&
                memory_model.model_weight_payload_bytes() ==
                    file_model.model_weight_payload_bytes(),
            "in-memory A2 load changed architecture or weight accounting");

    tabletfx::nam::ModelRuntimeOptions bounded_options;
    bounded_options.inspection_limits.max_file_bytes = 16U;
    bool oversized_rejected = false;
    try {
        (void)tabletfx::nam::NamAmpModel::load_document(
            std::string(17U, ' '), bounded_options);
    } catch (const tabletfx::nam::InspectionError& error) {
        oversized_rejected = error.code() ==
            tabletfx::nam::InspectionErrorCode::FileTooLarge;
    }
    require(oversized_rejected,
            "in-memory NAM loading ignored its serialized document size bound");
}

void test_slimmable_model_quality_is_identity_bound_and_defaults_to_full() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_path = root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto identity = tabletfx::nam::inspect_nam_file(model_path).file_sha256;
    const auto guitar = tabletfx::read_wav(guitar_path);

    tabletfx::nam::ModelRuntimeOptions full_options;
    auto full = tabletfx::nam::NamAmpModel::load_file(model_path, full_options);
    require(full.model_quality() == tabletfx::nam::ModelQuality::Full &&
                full.slimmable_quality_applied(),
            "A2 defaults to Full and applies its SlimmableModel selection before prewarm");

    tabletfx::nam::ModelRuntimeOptions lite_options;
    lite_options.model_quality = tabletfx::nam::ModelQuality::Lite;
    lite_options.expected_model_file_sha256 = identity;
    auto lite = tabletfx::nam::NamAmpModel::load_file(model_path, lite_options);
    require(lite.model_quality() == tabletfx::nam::ModelQuality::Lite &&
                lite.slimmable_quality_applied(),
            "Lite is applied to the exact identified SlimmableContainer model");

    constexpr std::size_t frames = 2048U;
    std::vector<float> full_audio(guitar.interleaved.begin(),
        guitar.interleaved.begin() + static_cast<std::ptrdiff_t>(frames * 2U));
    std::vector<float> lite_audio = full_audio;
    full.process(full_audio, 2U);
    lite.process(lite_audio, 2U);
    require(!full.processing_failed() && !lite.processing_failed() &&
                std::all_of(lite_audio.begin(), lite_audio.end(),
                            [](float value) { return std::isfinite(value); }) &&
                full_audio != lite_audio,
            "Lite A2 selection produces finite output that differs from Full");

    tabletfx::nam::ModelRuntimeOptions unbound_lite;
    unbound_lite.model_quality = tabletfx::nam::ModelQuality::Lite;
    bool missing_identity_rejected = false;
    try {
        (void)tabletfx::nam::NamAmpModel::load_file(model_path, unbound_lite);
    } catch (const tabletfx::nam::ModelRuntimeError& error) {
        missing_identity_rejected = error.code() ==
            tabletfx::nam::ModelRuntimeErrorCode::InvalidOptions;
    }
    require(missing_identity_rejected,
            "Lite preference without an exact model identity is rejected");

    auto mismatched_lite = lite_options;
    mismatched_lite.expected_model_file_sha256 = std::string(64U, '0');
    bool mismatched_identity_rejected = false;
    try {
        (void)tabletfx::nam::NamAmpModel::load_file(model_path, mismatched_lite);
    } catch (const tabletfx::nam::ModelRuntimeError& error) {
        mismatched_identity_rejected = error.code() ==
            tabletfx::nam::ModelRuntimeErrorCode::ModelIdentityMismatch;
    }
    require(mismatched_identity_rejected,
            "Lite preference for a different file is rejected before Core loading");

    // The native A2 container's Full child is itself a valid non-slimmable A2
    // WaveNet. A Lite request for that exact file must not alter the model.
    std::ifstream source(model_path, std::ios::binary);
    require(static_cast<bool>(source), "A2 container model can be reopened");
    nlohmann::json container = nlohmann::json::parse(
        std::istreambuf_iterator<char>(source),
        std::istreambuf_iterator<char>());
    nlohmann::json non_slimmable = container.at("config").at("submodels")
        .back().at("model");
    non_slimmable["sample_rate"] = 48000;
    std::string non_slimmable_document = non_slimmable.dump();
    tabletfx::nam::Inspection non_slimmable_inspection =
        tabletfx::nam::inspect_nam_document(non_slimmable_document);
    tabletfx::nam::ModelRuntimeOptions non_slimmable_lite_options;
    non_slimmable_lite_options.model_quality =
        tabletfx::nam::ModelQuality::Lite;
    non_slimmable_lite_options.expected_model_file_sha256 =
        non_slimmable_inspection.file_sha256;
    auto non_slimmable_lite = tabletfx::nam::NamAmpModel::load_document(
        non_slimmable_document, non_slimmable_lite_options);
    tabletfx::nam::ModelRuntimeOptions non_slimmable_full_options;
    auto non_slimmable_full = tabletfx::nam::NamAmpModel::load_document(
        std::move(non_slimmable_document), non_slimmable_full_options);
    require(!non_slimmable_lite.slimmable_quality_applied() &&
                !non_slimmable_full.slimmable_quality_applied(),
            "A2 WaveNet models without nam::SlimmableModel remain unmodified");
    std::vector<float> non_slimmable_lite_audio(guitar.interleaved.begin(),
        guitar.interleaved.begin() + static_cast<std::ptrdiff_t>(frames * 2U));
    std::vector<float> non_slimmable_full_audio = non_slimmable_lite_audio;
    non_slimmable_lite.process(non_slimmable_lite_audio, 2U);
    non_slimmable_full.process(non_slimmable_full_audio, 2U);
    require(non_slimmable_lite_audio == non_slimmable_full_audio,
            "a Lite preference does not change non-slimmable A2 audio");
}

void test_nam_metadata_drives_post_model_processing() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_path = root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const tabletfx::AudioBuffer guitar = tabletfx::read_wav(guitar_path);

    auto raw = tabletfx::nam::NamAmpModel::load_file(model_path);
    tabletfx::nam::ModelRuntimeOptions options;
    options.post_processing.normalization_enabled = true;
    options.post_processing.normalization_trim_db = 0.5F;
    options.post_processing.amp_eq.enabled = true;
    options.post_processing.amp_eq.bass_db = 3.0F;
    options.post_processing.amp_eq.low_cut_enabled = true;
    options.post_processing.amp_eq.low_cut_hz = 80.0F;
    auto processed = tabletfx::nam::NamAmpModel::load_file(model_path, options);

    require(processed.inspection().metadata.loudness_db.has_value(),
            "pinned A2 example is missing its loudness metadata test vector");
    const double loudness = *processed.inspection().metadata.loudness_db;
    const float expected_db = static_cast<float>(std::clamp(
        -18.0 - loudness, -12.0, 12.0)) + 0.5F;
    require(std::abs(processed.normalization_adjustment_db() - expected_db) < 1e-5F,
            "NAM runtime did not apply the inspected model loudness and trim");
    require(processed.post_processing_memory_bytes() ==
                2U * sizeof(tabletfx::nam::PostProcessor) &&
                processed.memory_bytes() >= processed.post_processing_memory_bytes(),
            "NAM runtime omitted embedded post-processing state from its memory lower bound");

    constexpr std::size_t frames = 4096U;
    std::vector<float> raw_audio(guitar.interleaved.begin(),
        guitar.interleaved.begin() + static_cast<std::ptrdiff_t>(frames * 2U));
    std::vector<float> processed_audio = raw_audio;
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    raw.process(raw_audio, 2U);
    processed.process(processed_audio, 2U);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "integrated NAM model and post-processing allocated on the audio path");
    bool differs = false;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        require(std::isfinite(processed_audio[frame * 2U]) &&
                    processed_audio[frame * 2U] == processed_audio[frame * 2U + 1U],
                "integrated NAM post-processing produced invalid stereo output");
        differs = differs || std::abs(processed_audio[frame * 2U] -
                                      raw_audio[frame * 2U]) > 1e-6F;
    }
    require(differs,
            "NAM metadata normalization and model-attached EQ did not affect model output");

    std::vector<float> bypassed(guitar.interleaved.begin(),
                                guitar.interleaved.begin() + 256);
    const auto dry = bypassed;
    processed.process_bypassed(bypassed, 2U);
    require(bypassed == dry,
            "NAM model bypass applied normalization or EQ to the dry signal");
    require(!processed.processing_failed(),
            "NAM model failed while processing with post-model DSP enabled");
}

void test_model_input_compensation_is_pre_model_and_bounded() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_path = root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const tabletfx::AudioBuffer guitar = tabletfx::read_wav(guitar_path);

    auto neutral = tabletfx::nam::NamAmpModel::load_file(model_path);
    tabletfx::nam::ModelRuntimeOptions compensated_options;
    compensated_options.input_compensation_db = 6.0F;
    auto compensated = tabletfx::nam::NamAmpModel::load_file(
        model_path, compensated_options);
    require(neutral.input_compensation_db() == 0.0F &&
                compensated.input_compensation_db() == 6.0F,
            "NAM model input compensation did not retain its neutral/configured value");
    require(compensated.memory_bytes() == neutral.memory_bytes(),
            "NAM input compensation allocated a per-sample buffer");

    auto live = tabletfx::nam::NamAmpModel::load_file(model_path);
    auto live_reference = tabletfx::nam::NamAmpModel::load_file(model_path);
    const std::size_t live_memory_before = live.memory_bytes();
    require(live.set_input_compensation_db(6.0F) &&
                live.input_compensation_db() == 6.0F,
            "live NAM compensation did not accept a bounded target");
    require(!live.set_input_compensation_db(24.01F) &&
                !live.set_input_compensation_db(
                    std::numeric_limits<float>::quiet_NaN()) &&
                live.input_compensation_db() == 6.0F,
            "invalid live NAM compensation changed the accepted target");
    require(live.memory_bytes() == live_memory_before,
            "live NAM compensation allocated or resized model state");

    constexpr std::size_t live_frames = 4096U;
    constexpr std::size_t live_block_frames = 128U;
    std::vector<float> live_audio(
        guitar.interleaved.begin(),
        guitar.interleaved.begin() +
            static_cast<std::ptrdiff_t>(live_frames * 2U));
    std::vector<float> reference_audio = live_audio;
    bool live_output_differs = false;
    double live_output_square_sum = 0.0;
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t first_frame = 0U; first_frame < live_frames;
         first_frame += live_block_frames) {
        if (first_frame == 1024U) {
            require(live.set_input_compensation_db(-6.0F),
                    "live NAM compensation ramp could not change target");
        }
        const auto offset = first_frame * 2U;
        const auto count = live_block_frames * 2U;
        live.process(std::span<float>(live_audio.data() + offset, count), 2U);
        live_reference.process(
            std::span<float>(reference_audio.data() + offset, count), 2U);
        for (std::size_t sample = 0U; sample < count; sample += 2U) {
            const float left = live_audio[offset + sample];
            const float right = live_audio[offset + sample + 1U];
            require(std::isfinite(left) && left == right,
                    "live-compensated NAM output is invalid or not duplicated mono");
            live_output_square_sum += static_cast<double>(left) * left;
            if (first_frame >= 2048U) {
                live_output_differs = live_output_differs ||
                    std::abs(left - reference_audio[offset + sample]) > 1.0e-7F;
            }
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "live NAM compensation allocated in the audio processing path");
    require(live_output_square_sum > 1.0e-8 && live_output_differs,
            "live NAM compensation failed to change audible guitar processing");

    constexpr std::array<float, 2U> compensation_endpoints{-24.0F, 24.0F};
    for (const float endpoint : compensation_endpoints) {
        tabletfx::nam::ModelRuntimeOptions endpoint_options;
        endpoint_options.input_compensation_db = endpoint;
        auto endpoint_model = tabletfx::nam::NamAmpModel::load_file(
            model_path, endpoint_options);
        require(endpoint_model.input_compensation_db() == endpoint,
                "NAM loader rejected or changed an input compensation endpoint");
    }

    constexpr std::size_t frames = 4096U;
    std::vector<float> neutral_audio(guitar.interleaved.begin(),
        guitar.interleaved.begin() + static_cast<std::ptrdiff_t>(frames * 2U));
    std::vector<float> compensated_audio = neutral_audio;
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    neutral.process(neutral_audio, 2U);
    compensated.process(compensated_audio, 2U);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "pre-model input compensation allocated on the audio path");
    bool differs = false;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float left = compensated_audio[frame * 2U];
        require(std::isfinite(left) && left == compensated_audio[frame * 2U + 1U],
                "compensated NAM output is non-finite or not duplicated mono");
        differs = differs || std::abs(left - neutral_audio[frame * 2U]) > 1.0e-7F;
    }
    require(differs,
            "pre-model input compensation did not change the model response");

    std::vector<float> bypassed(guitar.interleaved.begin(),
        guitar.interleaved.begin() + static_cast<std::ptrdiff_t>(frames * 2U));
    const auto dry = bypassed;
    compensated.process_bypassed(bypassed, 2U);
    require(bypassed == dry,
            "NAM input compensation changed dry bypass audio");
    require(!neutral.processing_failed() && !compensated.processing_failed(),
            "NAM input compensation caused a runtime failure");

    tabletfx::nam::ModelRuntimeOptions invalid_options;
    invalid_options.input_compensation_db = 24.01F;
    bool out_of_range_rejected = false;
    try {
        (void)tabletfx::nam::NamAmpModel::load_file(model_path, invalid_options);
    } catch (const tabletfx::nam::ModelRuntimeError& error) {
        out_of_range_rejected = error.code() ==
            tabletfx::nam::ModelRuntimeErrorCode::InvalidOptions;
    }
    require(out_of_range_rejected,
            "NAM loader accepted model input compensation above +24 dB");

    invalid_options.input_compensation_db =
        std::numeric_limits<float>::quiet_NaN();
    bool non_finite_rejected = false;
    try {
        (void)tabletfx::nam::NamAmpModel::load_file(model_path, invalid_options);
    } catch (const tabletfx::nam::ModelRuntimeError& error) {
        non_finite_rejected = error.code() ==
            tabletfx::nam::ModelRuntimeErrorCode::InvalidOptions;
    }
    require(non_finite_rejected,
            "NAM loader accepted non-finite model input compensation");
}

void test_per_nam_tone_tilt_live_edit_is_smoothed_and_allocation_free() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_path = root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const tabletfx::AudioBuffer guitar = tabletfx::read_wav(guitar_path);

    tabletfx::nam::ModelRuntimeOptions options;
    options.max_block_frames = 128U;
    auto live = tabletfx::nam::NamAmpModel::load_file(model_path, options);
    auto reference = tabletfx::nam::NamAmpModel::load_file(model_path, options);
    require(live.tone_tilt_gain_db() == 0.0F &&
                live.memory_bytes() == reference.memory_bytes(),
            "per-NAM Tone Tilt default or fixed-state accounting changed");

    constexpr std::size_t frames = 4096U;
    constexpr std::size_t block_frames = 128U;
    std::vector<float> live_audio(
        guitar.interleaved.begin(),
        guitar.interleaved.begin() + static_cast<std::ptrdiff_t>(frames * 2U));
    std::vector<float> reference_audio = live_audio;
    const std::size_t original_memory = live.memory_bytes();
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t first_frame = 0U; first_frame < frames;
         first_frame += block_frames) {
        if (first_frame == 1024U) {
            require(live.set_tone_tilt_gain_db(6.0F),
                    "live per-NAM Tone Tilt rejected the +6 dB endpoint");
        } else if (first_frame == 2048U) {
            require(live.set_tone_tilt_gain_db(-6.0F),
                    "live per-NAM Tone Tilt rejected the -6 dB endpoint");
        } else if (first_frame == 3072U) {
            require(live.set_tone_tilt_gain_db(0.0F),
                    "live per-NAM Tone Tilt rejected its neutral target");
        }
        const std::size_t offset = first_frame * 2U;
        const std::size_t count = block_frames * 2U;
        live.process(std::span<float>(live_audio.data() + offset, count), 2U);
        reference.process(
            std::span<float>(reference_audio.data() + offset, count), 2U);
        double block_energy = 0.0;
        for (std::size_t frame = first_frame;
             frame < first_frame + block_frames; ++frame) {
            const double sample = live_audio[frame * 2U];
            block_energy += sample * sample;
        }
        require(block_energy > 1.0e-12,
                "live NAM output processing introduced a silent guitar block");
    }
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "live per-NAM Tone Tilt allocated while editing or processing");
    require(live.memory_bytes() == original_memory,
            "live per-NAM Tone Tilt resized or reloaded the NAM model");
    require(live.tone_tilt_gain_db() == 0.0F,
            "live per-NAM Tone Tilt did not retain its latest target");

    double positive_difference = 0.0;
    double negative_difference = 0.0;
    double neutral_difference = 0.0;
    float largest_control_step = 0.0F;
    float previous_difference = 0.0F;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float output = live_audio[frame * 2U];
        require(std::isfinite(output) && output == live_audio[frame * 2U + 1U],
                "live per-NAM Tone Tilt produced invalid or non-mono output");
        const float difference = output - reference_audio[frame * 2U];
        if (frame >= 1984U && frame < 2048U) {
            positive_difference += std::abs(difference);
        } else if (frame >= 3008U && frame < 3072U) {
            negative_difference += std::abs(difference);
        } else if (frame >= 4032U) {
            neutral_difference += std::abs(difference);
        }
        if (frame == 1024U || frame == 2048U || frame == 3072U) {
            previous_difference = difference;
        } else if (frame > 1024U) {
            if (frame == 1025U || frame == 2049U || frame == 3073U) {
                largest_control_step = std::max(
                    largest_control_step,
                    std::abs(difference - previous_difference));
            }
            if (frame == 1024U || frame == 2048U || frame == 3072U) {
                previous_difference = difference;
            }
        }
    }
    require(positive_difference > 1.0e-4 && negative_difference > 1.0e-4,
            "live ±6 dB Tone Tilt changes did not affect prerecorded guitar");
    require(neutral_difference < 1.0e-5,
            "20 ms Tone Tilt return did not reach the neutral response");
    require(largest_control_step < 1.0e-2F,
            "live Tone Tilt target caused an abrupt control discontinuity");
    require(!live.processing_failed() && !reference.processing_failed(),
            "live per-NAM Tone Tilt caused a NAM runtime fault");

    require(!live.set_tone_tilt_gain_db(6.01F) &&
                !live.set_tone_tilt_gain_db(-6.01F) &&
                !live.set_tone_tilt_gain_db(
                    std::numeric_limits<float>::quiet_NaN()) &&
                live.tone_tilt_gain_db() == 0.0F,
            "invalid live per-NAM Tone Tilt target was accepted");
}

void test_live_nam_output_processing_switch_is_gapless_and_allocation_free() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_path = root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const tabletfx::AudioBuffer guitar = tabletfx::read_wav(guitar_path);

    auto live = tabletfx::nam::NamAmpModel::load_file(model_path);
    auto reference = tabletfx::nam::NamAmpModel::load_file(model_path);
    constexpr std::size_t frames = 6144U;
    constexpr std::size_t block_frames = 128U;
    require(guitar.frames() >= frames,
            "the local guitar fixture is too short for output processing coverage");
    std::vector<float> live_audio(
        guitar.interleaved.begin(),
        guitar.interleaved.begin() + static_cast<std::ptrdiff_t>(frames * 2U));
    std::vector<float> reference_audio = live_audio;
    const std::size_t original_memory = live.memory_bytes();
    require(live.post_processing_transition_frames() == 0U &&
                live.post_processing_memory_bytes() ==
                    2U * sizeof(tabletfx::nam::PostProcessor),
            "NAM output processors were not initialized as two fixed transition banks");

    tabletfx::nam::PostProcessingOptions target;
    target.normalization_enabled = true;
    target.normalization_trim_db = 1.0F;
    target.amp_eq.enabled = true;
    target.amp_eq.bass_db = 3.0F;
    target.amp_eq.mid_db = -2.0F;
    target.amp_eq.low_cut_enabled = true;
    target.amp_eq.low_cut_hz = 80.0F;

    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t first_frame = 0U; first_frame < frames;
         first_frame += block_frames) {
        if (first_frame == 1024U) {
            require(live.set_post_processing_options(target),
                    "live NAM Amp EQ and normalization rejected valid settings");
            require(live.post_processing_transition_frames() == 1200U,
                    "NAM output processing did not start its 25 ms transition");
        } else if (first_frame == 1152U) {
            auto overlapping = target;
            overlapping.amp_eq.bass_db = 4.0F;
            require(!live.set_post_processing_options(overlapping),
                    "a second NAM output update replaced an in-flight transition");
        }
        const std::size_t offset = first_frame * 2U;
        const std::size_t count = block_frames * 2U;
        live.process(std::span<float>(live_audio.data() + offset, count), 2U);
        reference.process(
            std::span<float>(reference_audio.data() + offset, count), 2U);
    }
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "NAM output processing update or callback allocated memory");
    require(live.memory_bytes() == original_memory,
            "NAM output processing update changed the model's fixed memory");
    require(live.post_processing_transition_frames() == 0U,
            "NAM output processing transition did not complete");

    double steady_difference = 0.0;
    float largest_difference_step = 0.0F;
    float previous_difference = 0.0F;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float output = live_audio[frame * 2U];
        require(std::isfinite(output) &&
                    output == live_audio[frame * 2U + 1U],
                "NAM output processing transition produced invalid stereo output");
        const float difference = output - reference_audio[frame * 2U];
        if (frame >= 4096U) steady_difference += std::abs(difference);
        if (frame >= 1024U && frame < 2304U) {
            largest_difference_step = std::max(
                largest_difference_step,
                std::abs(difference - previous_difference));
        }
        previous_difference = difference;
    }
    require(steady_difference > 1.0e-3,
            "live NAM normalization/Amp EQ did not change prerecorded guitar output");
    require(largest_difference_step < 0.05F,
            "live NAM output processing caused a discontinuous sample step");

    auto invalid = target;
    invalid.amp_eq.bass_db = 12.01F;
    require(!live.set_post_processing_options(invalid) &&
                live.post_processing_transition_frames() == 0U,
            "invalid NAM output processing settings were accepted");
    require(!live.processing_failed() && !reference.processing_failed(),
            "live NAM output processing caused a runtime failure");
}

void test_interface_calibration_is_metadata_aware_and_composes_once() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_path = root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const tabletfx::AudioBuffer guitar = tabletfx::read_wav(guitar_path);

    auto reference_options = tabletfx::nam::ModelRuntimeOptions{};
    reference_options.input_calibration_reference_db_u = 20.76;
    auto calibrated = tabletfx::nam::NamAmpModel::load_file(
        model_path, reference_options);
    require(calibrated.inspection().metadata.input_level_dbu.has_value() &&
                std::abs(*calibrated.inspection().metadata.input_level_dbu - 14.76) <
                    1.0e-9,
            "local Guitar-TECHS A2 fixture no longer has the expected input calibration metadata");
    require(calibrated.input_compensation_db() == 0.0F &&
                std::abs(calibrated.input_calibration_adjustment_db() - 6.0F) <
                    1.0e-5F,
            "interface calibration was not derived from full-scale reference minus model input level");

    auto explicit_options = tabletfx::nam::ModelRuntimeOptions{};
    explicit_options.input_compensation_db = 6.0F;
    auto explicit_gain = tabletfx::nam::NamAmpModel::load_file(
        model_path, explicit_options);
    auto combined_options = reference_options;
    combined_options.input_compensation_db = 6.0F;
    combined_options.input_calibration_reference_db_u = 20.76;
    auto combined = tabletfx::nam::NamAmpModel::load_file(
        model_path, combined_options);
    require(std::abs(combined.input_calibration_adjustment_db() - 6.0F) <
                1.0e-5F && combined.input_compensation_db() == 6.0F,
            "calibration metadata and the separate user compensation were not retained independently");

    constexpr std::size_t frames = 1024U;
    std::vector<float> calibrated_audio(
        guitar.interleaved.begin(), guitar.interleaved.begin() +
            static_cast<std::ptrdiff_t>(frames * 2U));
    std::vector<float> explicit_audio = calibrated_audio;
    const auto calibration_scratch = calibrated.scratch_bytes();
    const auto explicit_scratch = explicit_gain.scratch_bytes();
    require(calibration_scratch == explicit_scratch,
            "interface calibration allocated additional sample buffers");
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    calibrated.process(calibrated_audio, 2U);
    explicit_gain.process(explicit_audio, 2U);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "per-model interface calibration allocated during audio processing");
    require(calibrated_audio == explicit_audio,
            "calibrated input did not match the equivalent single pre-model gain");

    std::vector<float> combined_audio(
        guitar.interleaved.begin(), guitar.interleaved.begin() +
            static_cast<std::ptrdiff_t>(frames * 2U));
    std::vector<float> twelve_db_audio = combined_audio;
    auto twelve_db_options = tabletfx::nam::ModelRuntimeOptions{};
    twelve_db_options.input_compensation_db = 12.0F;
    auto twelve_db = tabletfx::nam::NamAmpModel::load_file(
        model_path, twelve_db_options);
    combined.process(combined_audio, 2U);
    twelve_db.process(twelve_db_audio, 2U);
    require(combined_audio == twelve_db_audio,
            "electrical calibration was not composed exactly once with user compensation");

    auto no_reference_model = tabletfx::nam::NamAmpModel::load_file(model_path);
    require(no_reference_model.input_calibration_adjustment_db() == 0.0F,
            "absent endpoint calibration did not keep NAM input at its neutral default");
    require(tabletfx::nam::calibration_metadata_status(
                no_reference_model.inspection().metadata) ==
                tabletfx::nam::CalibrationMetadataStatus::Partial,
            "partial model-level calibration status was not preserved by runtime inspection");

    std::ifstream input(model_path, std::ios::binary);
    require(static_cast<bool>(input), "NAM fixture could not be reopened for metadata check");
    std::string document((std::istreambuf_iterator<char>(input)),
                         std::istreambuf_iterator<char>());
    const auto metadata_key = document.find("\"input_level_dbu\"");
    require(metadata_key != std::string::npos,
            "NAM fixture input calibration metadata could not be located");
    const auto metadata_comma = document.rfind(',', metadata_key);
    const auto metadata_line_end = document.find('\n', metadata_key);
    require(metadata_comma != std::string::npos &&
                metadata_line_end != std::string::npos,
            "NAM fixture input calibration metadata could not be isolated");
    std::string out_of_policy_document = document;
    const auto calibration_value = out_of_policy_document.find("14.76", metadata_key);
    require(calibration_value != std::string::npos,
            "NAM fixture calibration value could not be located for the range regression");
    out_of_policy_document.replace(calibration_value, 5U, "60.01");
    auto out_of_policy_model = tabletfx::nam::NamAmpModel::load_document(
        std::move(out_of_policy_document), reference_options);
    require(tabletfx::nam::calibration_metadata_status(
                out_of_policy_model.inspection().metadata) ==
                tabletfx::nam::CalibrationMetadataStatus::Invalid &&
                out_of_policy_model.input_calibration_adjustment_db() == 0.0F,
            "out-of-policy embedded level did not leave automatic calibration neutral");
    auto neutral_reference_model = tabletfx::nam::NamAmpModel::load_file(model_path);
    std::vector<float> out_of_policy_audio(
        guitar.interleaved.begin(), guitar.interleaved.begin() +
            static_cast<std::ptrdiff_t>(frames * 2U));
    std::vector<float> neutral_reference_audio = out_of_policy_audio;
    out_of_policy_model.process(out_of_policy_audio, 2U);
    neutral_reference_model.process(neutral_reference_audio, 2U);
    require(out_of_policy_audio == neutral_reference_audio,
            "invalid calibration metadata changed model audio instead of staying neutral");

    document.erase(metadata_comma, metadata_line_end - metadata_comma);
    auto missing_metadata = tabletfx::nam::NamAmpModel::load_document(
        std::move(document), reference_options);
    require(!missing_metadata.inspection().metadata.input_level_dbu.has_value() &&
                missing_metadata.input_calibration_adjustment_db() == 0.0F,
            "missing NAM input level metadata did not leave calibration neutral");

    auto invalid_options = reference_options;
    invalid_options.input_calibration_reference_db_u = 40.01;
    bool invalid_reference_rejected = false;
    try {
        (void)tabletfx::nam::NamAmpModel::load_file(model_path, invalid_options);
    } catch (const tabletfx::nam::ModelRuntimeError& error) {
        invalid_reference_rejected = error.code() ==
            tabletfx::nam::ModelRuntimeErrorCode::InvalidOptions;
    }
    require(invalid_reference_rejected,
            "out-of-range electrical calibration reference was accepted");
}

void test_prepared_nam_graph_switch_has_no_silent_gap() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_path = root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const tabletfx::AudioBuffer guitar = tabletfx::read_wav(guitar_path);

    auto old_model = tabletfx::nam::NamAmpModel::load_file(model_path);
    tabletfx::nam::ModelRuntimeOptions replacement_options;
    replacement_options.post_processing.normalization_enabled = true;
    replacement_options.post_processing.amp_eq.enabled = true;
    replacement_options.post_processing.amp_eq.mid_db = 2.0F;
    replacement_options.input_calibration_reference_db_u = 20.76;
    auto replacement_model = tabletfx::nam::NamAmpModel::load_file(
        model_path, replacement_options);
    tabletfx::audio::RealtimeEffectChain old_graph;
    tabletfx::audio::RealtimeEffectChain replacement_graph;
    require(old_graph.add(old_model, true) &&
                replacement_graph.add(replacement_model, true),
            "prepared NAM graph rejected its single model stage");

    tabletfx::audio::RealtimeEffectGraphSwitcher switcher;
    require(switcher.set_initial_graph(old_graph) &&
                switcher.request_graph(replacement_graph),
            "prepared NAM graph handoff was not accepted");

    constexpr std::size_t frames = 64U;
    constexpr std::size_t samples = frames * 2U;
    std::array<float, samples> input{};
    std::array<float, samples> output{};
    std::array<float, samples> active_audio{};
    std::array<float, samples> old_dry_scratch{};
    std::array<float, samples> replacement_dry_scratch{};
    bool non_silent = true;
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 4U; ++block) {
        const std::size_t start_frame = 2048U + block * frames;
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            const std::size_t source = (start_frame + frame) * 2U;
            input[frame * 2U] = guitar.interleaved[source];
            input[frame * 2U + 1U] = guitar.interleaved[source + 1U];
        }
        require(switcher.process(input, output, 2U, active_audio,
                                 old_dry_scratch, replacement_dry_scratch),
                "prepared NAM graph failed during its 256-frame handoff");
        float peak = 0.0F;
        for (float sample : output) {
            require(std::isfinite(sample),
                    "prepared NAM graph handoff produced non-finite output");
            peak = std::max(peak, std::abs(sample));
        }
        non_silent = non_silent && peak > 1e-7F;
    }
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "prepared NAM graph handoff allocated on the audio callback");
    require(non_silent,
            "prepared NAM model swap introduced a silent callback block");
    require(switcher.state() ==
                tabletfx::audio::RealtimeEffectGraphSwitcher::State::Retired &&
                switcher.take_retired_graph() == &old_graph,
            "old NAM graph was not retained through its final callback use");
    require(switcher.current_graph() == &replacement_graph,
            "replacement NAM graph was not retained after the handoff");
}

void test_rate_and_architecture_limits() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_path = root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    tabletfx::nam::ModelRuntimeOptions wrong_rate;
    wrong_rate.sample_rate_hz = 44100.0;
    bool rate_rejected = false;
    try {
        (void)tabletfx::nam::NamAmpModel::load_file(model_path, wrong_rate);
    } catch (const tabletfx::nam::ModelRuntimeError& error) {
        rate_rejected = error.code() ==
            tabletfx::nam::ModelRuntimeErrorCode::UnsupportedSampleRate;
    }
    require(rate_rejected,
            "runtime accepted an unadapted 44.1 kHz host for a 48 kHz NAM model");

    tabletfx::nam::ModelRuntimeOptions invalid_post_processing;
    invalid_post_processing.post_processing.amp_eq.enabled = true;
    invalid_post_processing.post_processing.amp_eq.low_cut_hz = 19.0F;
    bool post_processing_rejected = false;
    try {
        (void)tabletfx::nam::NamAmpModel::load_file(
            model_path, invalid_post_processing);
    } catch (const tabletfx::nam::ModelRuntimeError& error) {
        post_processing_rejected = error.code() ==
            tabletfx::nam::ModelRuntimeErrorCode::InvalidOptions;
    }
    require(post_processing_rejected,
            "NAM loader accepted Amp EQ controls outside documented bounds");

    const auto linear_path = write_temp_model(
        R"({"version":"0.7.0","architecture":"Linear","config":{},"weights":[0]})");
    try {
        bool architecture_rejected = false;
        try {
            (void)tabletfx::nam::NamAmpModel::load_file(linear_path);
        } catch (const tabletfx::nam::ModelRuntimeError& error) {
            architecture_rejected = error.code() ==
                tabletfx::nam::ModelRuntimeErrorCode::UnsupportedArchitecture;
        }
        require(architecture_rejected,
                "runtime inferred A2 support for an unverified architecture");
    } catch (...) {
        std::error_code ignored;
        std::filesystem::remove(linear_path, ignored);
        throw;
    }
    std::error_code ignored;
    std::filesystem::remove(linear_path, ignored);

    const auto a1_path = root /
        "third_party/NeuralAmpModelerCore/example_models/wavenet_a1_standard.nam";
    tabletfx::nam::ModelRuntimeOptions a1_lite_options;
    a1_lite_options.model_quality = tabletfx::nam::ModelQuality::Lite;
    a1_lite_options.expected_model_file_sha256 =
        tabletfx::nam::inspect_nam_file(a1_path).file_sha256;
    bool a1_stays_unsupported = false;
    try {
        (void)tabletfx::nam::NamAmpModel::load_file(a1_path, a1_lite_options);
    } catch (const tabletfx::nam::ModelRuntimeError& error) {
        a1_stays_unsupported = error.code() ==
            tabletfx::nam::ModelRuntimeErrorCode::UnsupportedArchitecture;
    }
    require(a1_stays_unsupported,
            "A1 remains outside A2 Full/Lite selection and is not reinterpreted");
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_acquire)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) { return ::operator new(size); }
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_nam_weights_hash_vectors_and_structure();
        test_hash_claim_mismatch_is_rejected_before_architecture_loading();
        test_a2_runtime_on_local_prerecorded_guitar();
        test_in_memory_a2_load_matches_file_runtime();
        test_slimmable_model_quality_is_identity_bound_and_defaults_to_full();
        test_nam_metadata_drives_post_model_processing();
        test_model_input_compensation_is_pre_model_and_bounded();
        test_per_nam_tone_tilt_live_edit_is_smoothed_and_allocation_free();
        test_live_nam_output_processing_switch_is_gapless_and_allocation_free();
        test_interface_calibration_is_metadata_aware_and_composes_once();
        test_prepared_nam_graph_switch_has_no_silent_gap();
        test_rate_and_architecture_limits();
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::cerr << "NAM model runtime test failed: " << error.what() << '\n';
        return 1;
    }
    std::cout << "NAM model runtime tests passed\n";
    return 0;
}
