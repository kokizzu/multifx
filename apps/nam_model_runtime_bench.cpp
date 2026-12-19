#include "tabletfx/nam/model_runtime.hpp"

#include "tabletfx/audio/realtime_effect_graph_switcher.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <charconv>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <optional>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#if defined(__linux__)
#include <unistd.h>
#endif

namespace {

constexpr std::size_t kBlockFrames = 128U;
constexpr std::size_t kWarmupBlocks = 1000U;
constexpr std::size_t kMeasuredBlocks = 5000U;
constexpr double kSampleRate = 48000.0;
constexpr double kBlockDeadlineMs =
    1000.0 * static_cast<double>(kBlockFrames) / kSampleRate;

[[nodiscard]] std::uint64_t resident_bytes() {
#if defined(__linux__)
    std::ifstream status("/proc/self/statm");
    std::uint64_t total_pages = 0U;
    std::uint64_t resident_pages = 0U;
    if (!(status >> total_pages >> resident_pages)) {
        return 0U;
    }
    (void)total_pages;
    const long page_size = sysconf(_SC_PAGESIZE);
    return page_size > 0
        ? resident_pages * static_cast<std::uint64_t>(page_size)
        : 0U;
#else
    return 0U;
#endif
}

[[nodiscard]] double percentile(std::vector<double>& sorted,
                                double fraction) {
    const std::size_t index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(sorted.size()))) - 1U;
    return sorted[std::min(index, sorted.size() - 1U)];
}

void benchmark_post_stage(
    std::string_view name,
    const tabletfx::nam::PostProcessingOptions& options,
    std::optional<double> loudness_db,
    const std::array<float, kBlockFrames>& source,
    std::optional<float> tone_tilt_ramp_gain = std::nullopt) {
    tabletfx::nam::PostProcessor processor;
    if (!processor.prepare(kSampleRate, loudness_db, options)) {
        throw std::runtime_error("NAM post-processing benchmark options were rejected");
    }
    std::array<float, kBlockFrames> block{};
    const auto process_block = [&]() {
        if (tone_tilt_ramp_gain.has_value()) {
            if (!processor.prepare(kSampleRate, loudness_db, options)) {
                throw std::runtime_error(
                    "NAM post-processing ramp benchmark options were rejected");
            }
            processor.set_tone_tilt_target_gain(*tone_tilt_ramp_gain);
        }
        block = source;
        const auto start = std::chrono::steady_clock::now();
        processor.process(block);
        const auto end = std::chrono::steady_clock::now();
        return std::chrono::duration<double, std::milli>(end - start).count();
    };
    for (std::size_t index = 0U; index < kWarmupBlocks; ++index) {
        (void)process_block();
    }
    std::vector<double> durations;
    durations.reserve(kMeasuredBlocks);
    for (std::size_t index = 0U; index < kMeasuredBlocks; ++index) {
        durations.push_back(process_block());
    }
    std::sort(durations.begin(), durations.end());
    const std::size_t misses = static_cast<std::size_t>(std::count_if(
        durations.begin(), durations.end(), [](double milliseconds) {
            return milliseconds >= kBlockDeadlineMs;
        }));
    const auto percent = [&](double fraction) {
        return 100.0 * percentile(durations, fraction) / kBlockDeadlineMs;
    };
    std::cout << "post_stage=" << name << '\n'
              << "post_stage_state_bytes=" << processor.memory_bytes() << '\n'
              << "post_stage_fixed_latency_samples="
              << processor.fixed_latency_samples() << '\n'
              << "post_stage_use_percent_p50=" << percent(0.50) << '\n'
              << "post_stage_use_percent_p95=" << percent(0.95) << '\n'
              << "post_stage_use_percent_p99=" << percent(0.99) << '\n'
              << "post_stage_use_percent_p999=" << percent(0.999) << '\n'
              << "post_stage_use_percent_max=" << percent(1.0) << '\n'
              << "post_stage_deadline_misses=" << misses << '\n';
}

void benchmark_live_post_processing(
    tabletfx::nam::NamAmpModel& model,
    const tabletfx::AudioBuffer& guitar,
    const tabletfx::nam::PostProcessingOptions& target) {
    const tabletfx::nam::PostProcessingOptions neutral{};
    std::array<float, kBlockFrames * 2U> block{};
    const std::size_t source_frames = guitar.frames() - kBlockFrames;
    const auto process_block = [&](std::size_t block_index) {
        const std::size_t frame = (block_index * kBlockFrames) % source_frames;
        const std::size_t offset = frame * guitar.channels;
        std::copy_n(guitar.interleaved.data() + offset,
                    block.size(), block.data());
        const auto start = std::chrono::steady_clock::now();
        model.process(block, 2U);
        const auto end = std::chrono::steady_clock::now();
        if (model.processing_failed()) {
            throw std::runtime_error(
                "NAM output-processing benchmark reported a model failure");
        }
        return std::chrono::duration<double, std::milli>(end - start).count();
    };
    const auto process_transition = [&](const auto& record_block,
                                        std::size_t first_block) {
        if (!model.set_post_processing_options(target)) {
            throw std::runtime_error(
                "NAM output-processing benchmark rejected its target settings");
        }
        const std::size_t transition_frames =
            model.post_processing_transition_frames();
        if (transition_frames == 0U) {
            throw std::runtime_error(
                "NAM output-processing benchmark started no transition");
        }
        const std::size_t transition_blocks =
            (transition_frames + kBlockFrames - 1U) / kBlockFrames;
        for (std::size_t index = 0U; index < transition_blocks; ++index) {
            record_block(first_block + index);
        }
        if (model.post_processing_transition_frames() != 0U) {
            throw std::runtime_error(
                "NAM output-processing benchmark transition did not finish");
        }
        return std::pair{transition_frames, transition_blocks};
    };

    (void)process_transition(
        [&](std::size_t index) { (void)process_block(index); }, 0U);
    for (std::size_t index = 0U; index < kWarmupBlocks; ++index) {
        (void)process_block(index);
    }
    std::vector<double> steady_durations;
    steady_durations.reserve(kMeasuredBlocks);
    for (std::size_t index = 0U; index < kMeasuredBlocks; ++index) {
        steady_durations.push_back(process_block(kWarmupBlocks + index));
    }
    std::sort(steady_durations.begin(), steady_durations.end());

    if (!model.set_post_processing_options(neutral)) {
        throw std::runtime_error(
            "NAM output-processing benchmark rejected neutral settings");
    }
    const std::size_t neutral_transition_frames =
        model.post_processing_transition_frames();
    if (neutral_transition_frames == 0U) {
        throw std::runtime_error(
            "NAM output-processing benchmark started no neutral transition");
    }
    const std::size_t transition_blocks =
        (neutral_transition_frames + kBlockFrames - 1U) / kBlockFrames;
    std::size_t sequence_block = 0U;
    for (std::size_t index = 0U; index < transition_blocks; ++index) {
        (void)process_block(sequence_block++);
    }
    for (std::size_t index = 0U; index < kWarmupBlocks; ++index) {
        (void)process_block(sequence_block++);
    }

    constexpr std::size_t kMeasuredTransitions = 250U;
    std::vector<double> transition_durations;
    transition_durations.reserve(kMeasuredTransitions *
                                 transition_blocks * 2U);
    std::size_t transition_frames = neutral_transition_frames;
    for (std::size_t cycle = 0U; cycle < kMeasuredTransitions; ++cycle) {
        const auto target_measurement = process_transition(
            [&](std::size_t index) {
                transition_durations.push_back(process_block(index));
            }, sequence_block);
        transition_frames = target_measurement.first;
        sequence_block += target_measurement.second;

        if (!model.set_post_processing_options(neutral)) {
            throw std::runtime_error(
                "NAM output-processing benchmark rejected neutral settings");
        }
        const std::size_t frames = model.post_processing_transition_frames();
        if (frames != transition_frames) {
            throw std::runtime_error(
                "NAM output-processing transition duration changed between banks");
        }
        const std::size_t blocks = (frames + kBlockFrames - 1U) / kBlockFrames;
        for (std::size_t index = 0U; index < blocks; ++index) {
            transition_durations.push_back(process_block(sequence_block++));
        }
        if (model.post_processing_transition_frames() != 0U) {
            throw std::runtime_error(
                "NAM output-processing benchmark neutral fade did not finish");
        }
    }
    std::sort(transition_durations.begin(), transition_durations.end());
    const auto misses = [](const std::vector<double>& durations) {
        return static_cast<std::size_t>(std::count_if(
            durations.begin(), durations.end(), [](double milliseconds) {
                return milliseconds >= kBlockDeadlineMs;
            }));
    };
    const auto percent = [](std::vector<double>& durations, double fraction) {
        return 100.0 * percentile(durations, fraction) / kBlockDeadlineMs;
    };
    tabletfx::nam::PostProcessor processor;
    std::cout << "nam_post_processing_state_bytes="
              << model.post_processing_memory_bytes() << '\n'
              << "nam_post_processing_transition_extra_state_bytes="
              << sizeof(tabletfx::nam::PostProcessor) << '\n'
              << "nam_post_processing_fixed_latency_samples="
              << processor.fixed_latency_samples() << '\n'
              << "nam_post_processing_live_transition_frames="
              << transition_frames << '\n'
              << "nam_post_processing_live_transition_blocks="
              << transition_blocks << '\n'
              << "nam_post_processing_steady_use_percent_p50="
              << percent(steady_durations, 0.50) << '\n'
              << "nam_post_processing_steady_use_percent_p95="
              << percent(steady_durations, 0.95) << '\n'
              << "nam_post_processing_steady_use_percent_max="
              << percent(steady_durations, 1.0) << '\n'
              << "nam_post_processing_steady_deadline_misses="
              << misses(steady_durations) << '\n'
              << "nam_post_processing_transition_use_percent_p50="
              << percent(transition_durations, 0.50) << '\n'
              << "nam_post_processing_transition_use_percent_p95="
              << percent(transition_durations, 0.95) << '\n'
              << "nam_post_processing_transition_use_percent_p99="
              << percent(transition_durations, 0.99) << '\n'
              << "nam_post_processing_transition_use_percent_p999="
              << percent(transition_durations, 0.999) << '\n'
              << "nam_post_processing_transition_use_percent_max="
              << percent(transition_durations, 1.0) << '\n'
              << "nam_post_processing_transition_deadline_misses="
              << misses(transition_durations) << '\n';
}

void benchmark_prepared_model_swap(
    tabletfx::nam::NamAmpModel& current_model,
    const std::filesystem::path& model_path,
    const tabletfx::nam::ModelRuntimeOptions& replacement_options,
    const tabletfx::AudioBuffer& guitar,
    std::uint64_t& rss_after_overlap) {
    const auto prepare_start = std::chrono::steady_clock::now();
    auto replacement_model = tabletfx::nam::NamAmpModel::load_file(
        model_path, replacement_options);
    const auto prepare_end = std::chrono::steady_clock::now();
    rss_after_overlap = resident_bytes();

    tabletfx::audio::RealtimeEffectChain current_graph;
    tabletfx::audio::RealtimeEffectChain replacement_graph;
    if (!current_graph.add(current_model, true) ||
        !replacement_graph.add(replacement_model, true)) {
        throw std::runtime_error("prepared NAM model graph could not be assembled");
    }
    tabletfx::audio::RealtimeEffectGraphSwitcher switcher;
    if (!switcher.set_initial_graph(current_graph)) {
        throw std::runtime_error("NAM graph switcher rejected its initial graph");
    }

    std::array<float, kBlockFrames * 2U> input{};
    std::array<float, kBlockFrames * 2U> output{};
    std::array<float, kBlockFrames * 2U> active_audio{};
    std::array<float, kBlockFrames * 2U> current_dry_scratch{};
    std::array<float, kBlockFrames * 2U> replacement_dry_scratch{};
    constexpr std::size_t warmup_swaps = 16U;
    constexpr std::size_t measured_swaps = 256U;
    std::vector<double> durations;
    durations.reserve(measured_swaps * 2U);
    const std::size_t source_frames = guitar.frames() - kBlockFrames;
    tabletfx::audio::RealtimeEffectChain* active_graph = &current_graph;

    for (std::size_t swap = 0U; swap < warmup_swaps + measured_swaps; ++swap) {
        tabletfx::audio::RealtimeEffectChain* const next_graph =
            active_graph == &current_graph ? &replacement_graph : &current_graph;
        if (!switcher.request_graph(*next_graph)) {
            throw std::runtime_error("NAM graph switch request was rejected");
        }
        for (std::size_t block = 0U; block < 2U; ++block) {
            const std::size_t sequence = swap * 2U + block;
            const std::size_t frame =
                (sequence * kBlockFrames) % source_frames;
            const std::size_t offset = frame * guitar.channels;
            std::copy_n(guitar.interleaved.data() + offset,
                        input.size(), input.data());
            const auto start = std::chrono::steady_clock::now();
            const bool processed = switcher.process(
                input, output, 2U, active_audio, current_dry_scratch,
                replacement_dry_scratch);
            const auto end = std::chrono::steady_clock::now();
            if (!processed) {
                throw std::runtime_error("NAM prepared graph swap processing failed");
            }
            if (swap >= warmup_swaps) {
                durations.push_back(std::chrono::duration<double, std::milli>(
                    end - start).count());
            }
        }
        if (switcher.take_retired_graph() != active_graph) {
            throw std::runtime_error("NAM graph swap retired the wrong graph");
        }
        active_graph = next_graph;
    }

    std::sort(durations.begin(), durations.end());
    const std::size_t misses = static_cast<std::size_t>(std::count_if(
        durations.begin(), durations.end(), [](double milliseconds) {
            return milliseconds >= kBlockDeadlineMs;
        }));
    const auto percent = [&](double fraction) {
        return 100.0 * percentile(durations, fraction) / kBlockDeadlineMs;
    };
    const std::size_t overlap_processor_bytes =
        current_graph.processor_bytes() + replacement_graph.processor_bytes();
    const std::size_t workspace_bytes =
        tabletfx::audio::RealtimeEffectGraphSwitcher::workspace_bytes(input.size());
    std::cout << "model_swap_preparation_ms="
              << std::chrono::duration<double, std::milli>(
                     prepare_end - prepare_start).count() << '\n'
              << "model_swap_overlap_processor_memory_lower_bound_bytes="
              << overlap_processor_bytes << '\n'
              << "model_swap_workspace_bytes=" << workspace_bytes << '\n'
              << "model_swap_switcher_storage_bytes=" << switcher.storage_bytes() << '\n'
              << "model_swap_crossfade_frames="
              << tabletfx::audio::RealtimeEffectGraphSwitcher::kCrossfadeFrames << '\n'
              << "model_swap_overlap_use_percent_p50=" << percent(0.50) << '\n'
              << "model_swap_overlap_use_percent_p95=" << percent(0.95) << '\n'
              << "model_swap_overlap_use_percent_p99=" << percent(0.99) << '\n'
              << "model_swap_overlap_use_percent_p999=" << percent(0.999) << '\n'
              << "model_swap_overlap_use_percent_max=" << percent(1.0) << '\n'
              << "model_swap_overlap_deadline_misses=" << misses << '\n';
}

} // namespace

int main(int argc, char** argv) {
    if (argc < 3) {
        std::cerr << "usage: tabletfx_nam_model_runtime_bench <model.nam> "
                     "<guitar-di.wav> [input-compensation-db] "
                     "[--input-compensation-db value] "
                     "[--input-calibration-reference-dbu value] "
                     "[--model-quality full|lite] "
                     "[--model-file-sha256 hex] [--quality-only]\n";
        return 2;
    }

    try {
        float input_compensation_db = 0.0F;
        std::optional<double> input_calibration_reference_db_u;
        tabletfx::nam::ModelQuality model_quality =
            tabletfx::nam::ModelQuality::Full;
        std::optional<std::string> expected_model_file_sha256;
        bool quality_only = false;
        bool legacy_compensation_value =
            argc == 4 && !std::string_view(argv[3]).starts_with("--");
        if (legacy_compensation_value) {
            const std::string_view text(argv[3]);
            const auto parsed = std::from_chars(text.data(),
                text.data() + text.size(), input_compensation_db);
            if (text.empty() || parsed.ec != std::errc{} ||
                parsed.ptr != text.data() + text.size()) {
                throw std::runtime_error("invalid legacy input compensation value");
            }
        }
        for (int index = legacy_compensation_value ? argc : 3;
             index < argc;) {
            const std::string_view option(argv[index++]);
            if (option == "--quality-only") {
                quality_only = true;
                continue;
            }
            if (index >= argc) {
                throw std::runtime_error("NAM benchmark option is missing its value");
            }
            const std::string_view text(argv[index++]);
            if (option == "--input-compensation-db") {
                const auto parsed = std::from_chars(
                    text.data(), text.data() + text.size(), input_compensation_db);
                if (text.empty() || parsed.ec != std::errc{} ||
                    parsed.ptr != text.data() + text.size()) {
                    throw std::runtime_error("invalid input compensation value");
                }
            } else if (option == "--input-calibration-reference-dbu") {
                double value = 0.0;
                const auto parsed = std::from_chars(
                    text.data(), text.data() + text.size(), value);
                if (text.empty() || parsed.ec != std::errc{} ||
                    parsed.ptr != text.data() + text.size()) {
                    throw std::runtime_error("invalid input calibration reference");
                }
                input_calibration_reference_db_u = value;
            } else if (option == "--model-quality") {
                if (text == "full") {
                    model_quality = tabletfx::nam::ModelQuality::Full;
                } else if (text == "lite") {
                    model_quality = tabletfx::nam::ModelQuality::Lite;
                } else {
                    throw std::runtime_error(
                        "model quality must be full or lite");
                }
            } else if (option == "--model-file-sha256") {
                expected_model_file_sha256 = std::string(text);
            } else {
                throw std::runtime_error("unknown NAM benchmark option");
            }
        }
        if (!std::isfinite(input_compensation_db) ||
            input_compensation_db < -24.0F || input_compensation_db > 24.0F) {
            throw std::runtime_error("input compensation must be within -24..24 dB");
        }
        const auto rss_before = resident_bytes();
        const auto load_start = std::chrono::steady_clock::now();
        tabletfx::nam::ModelRuntimeOptions options;
        options.sample_rate_hz = kSampleRate;
        options.max_block_frames = kBlockFrames;
        options.input_compensation_db = input_compensation_db;
        options.input_calibration_reference_db_u =
            input_calibration_reference_db_u;
        options.model_quality = model_quality;
        options.expected_model_file_sha256 = expected_model_file_sha256;
        auto amp = tabletfx::nam::NamAmpModel::load_file(argv[1], options);
        const auto load_end = std::chrono::steady_clock::now();
        const auto rss_after_model = resident_bytes();
        const auto model_load_ms = std::chrono::duration<double, std::milli>(
            load_end - load_start).count();

        const auto guitar = tabletfx::read_wav(argv[2]);
        if (guitar.sample_rate != static_cast<std::uint32_t>(kSampleRate) ||
            guitar.channels != 2U || guitar.frames() <= kBlockFrames) {
            throw std::runtime_error(
                "benchmark fixture must be 48 kHz stereo prerecorded guitar DI");
        }
        const auto rss_after_audio = resident_bytes();

        std::array<float, kBlockFrames * 2U> block{};
        const std::size_t source_frames = guitar.frames() - kBlockFrames;
        const auto process_block = [&](std::size_t block_index) {
            const std::size_t frame = (block_index * kBlockFrames) % source_frames;
            const std::size_t offset = frame * guitar.channels;
            std::copy_n(guitar.interleaved.data() + offset,
                        block.size(), block.data());
            const auto start = std::chrono::steady_clock::now();
            amp.process(block, 2U);
            const auto end = std::chrono::steady_clock::now();
            if (amp.processing_failed()) {
                throw std::runtime_error("NAM model reported a processing failure");
            }
            return std::chrono::duration<double, std::milli>(end - start).count();
        };

        for (std::size_t index = 0U; index < kWarmupBlocks; ++index) {
            (void)process_block(index);
        }
        std::vector<double> durations;
        durations.reserve(kMeasuredBlocks);
        for (std::size_t index = 0U; index < kMeasuredBlocks; ++index) {
            durations.push_back(process_block(kWarmupBlocks + index));
        }
        std::sort(durations.begin(), durations.end());
        std::array<float, kBlockFrames> nam_output{};
        for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
            nam_output[frame] = block[frame * 2U];
        }
        const std::size_t deadline_misses = static_cast<std::size_t>(
            std::count_if(durations.begin(), durations.end(),
                          [](double milliseconds) {
                              return milliseconds >= kBlockDeadlineMs;
                          }));
        const double mean_ms = std::accumulate(
            durations.begin(), durations.end(), 0.0) /
            static_cast<double>(durations.size());

        std::cout << std::fixed << std::setprecision(4)
                  << "model=" << argv[1] << '\n'
                  << "model_architecture=" << amp.inspection().architecture_name << '\n'
                  << "model_quality_requested="
                  << (amp.model_quality() == tabletfx::nam::ModelQuality::Lite
                          ? "lite" : "full") << '\n'
                  << "slimmable_quality_applied="
                  << (amp.slimmable_quality_applied() ? "true" : "false") << '\n'
                  << "model_file_sha256=" << amp.inspection().file_sha256 << '\n'
                  << "sample_rate_hz=" << kSampleRate << '\n'
                  << "block_frames=" << kBlockFrames << '\n'
                  << "input_compensation_db=" << amp.input_compensation_db() << '\n'
                  << "input_calibration_reference_available="
                  << (input_calibration_reference_db_u.has_value()
                          ? "true" : "false") << '\n'
                  << "input_calibration_reference_db_u="
                  << (input_calibration_reference_db_u.has_value()
                          ? *input_calibration_reference_db_u : 0.0) << '\n'
                  << "input_calibration_adjustment_db="
                  << amp.input_calibration_adjustment_db() << '\n'
                  << "deadline_ms=" << kBlockDeadlineMs << '\n'
                  << "warmup_blocks=" << kWarmupBlocks << '\n'
                  << "measured_blocks=" << kMeasuredBlocks << '\n'
                  << "model_load_and_prewarm_ms=" << model_load_ms << '\n'
                  << "weight_count=" << amp.inspection().weight_count << '\n'
                  << "weight_payload_lower_bound_bytes="
                  << amp.model_weight_payload_bytes() << '\n'
                  << "wrapper_scratch_bytes=" << amp.scratch_bytes() << '\n'
                  << "reported_memory_lower_bound_bytes=" << amp.memory_bytes() << '\n'
                  << "process_rss_before_bytes=" << rss_before << '\n'
                  << "process_rss_after_model_load_bytes=" << rss_after_model << '\n'
                  << "process_rss_after_audio_load_bytes=" << rss_after_audio << '\n'
                  << "input_fixture=" << argv[2] << '\n'
                  << "weights_hash_verified="
                  << (amp.weights_hash_verified() ? "true" : "false") << '\n'
                  << "processing_use_percent_p50="
                  << 100.0 * percentile(durations, 0.50) / kBlockDeadlineMs << '\n'
                  << "processing_use_percent_p95="
                  << 100.0 * percentile(durations, 0.95) / kBlockDeadlineMs << '\n'
                  << "processing_use_percent_p99="
                  << 100.0 * percentile(durations, 0.99) / kBlockDeadlineMs << '\n'
                  << "processing_use_percent_p999="
                  << 100.0 * percentile(durations, 0.999) / kBlockDeadlineMs << '\n'
                  << "processing_use_percent_max="
                  << 100.0 * durations.back() / kBlockDeadlineMs << '\n'
                  << "mean_callback_ms=" << mean_ms << '\n'
                  << "deadline_misses=" << deadline_misses << '\n';

        if (quality_only) return 0;

        tabletfx::nam::PostProcessingOptions normalization;
        normalization.normalization_enabled = true;
        benchmark_post_stage("metadata-normalization", normalization,
                             amp.inspection().metadata.loudness_db, nam_output);

        tabletfx::nam::PostProcessingOptions amp_eq;
        amp_eq.amp_eq.enabled = true;
        amp_eq.amp_eq.bass_db = 3.0F;
        amp_eq.amp_eq.mid_db = -2.0F;
        amp_eq.amp_eq.treble_db = 1.0F;
        amp_eq.amp_eq.low_cut_enabled = true;
        amp_eq.amp_eq.low_cut_hz = 80.0F;
        amp_eq.amp_eq.high_cut_enabled = true;
        amp_eq.amp_eq.high_cut_hz = 16000.0F;
        amp_eq.amp_eq.low_mid_hz = 250.0F;
        amp_eq.amp_eq.low_mid_db = 2.0F;
        amp_eq.amp_eq.low_mid_q = 1.0F;
        amp_eq.amp_eq.presence_hz = 3000.0F;
        amp_eq.amp_eq.presence_db = -1.0F;
        amp_eq.amp_eq.presence_q = 1.0F;
        amp_eq.amp_eq.depth_db = 1.0F;
        amp_eq.amp_eq.depth_hz = 100.0F;
        benchmark_post_stage("amp-eq", amp_eq,
                             amp.inspection().metadata.loudness_db, nam_output);

        tabletfx::nam::PostProcessingOptions combined = normalization;
        combined.amp_eq = amp_eq.amp_eq;
        benchmark_post_stage("normalization-plus-amp-eq", combined,
                             amp.inspection().metadata.loudness_db, nam_output);
        benchmark_live_post_processing(amp, guitar, combined);

        tabletfx::nam::PostProcessingOptions tone_tilt_neutral;
        benchmark_post_stage("per-nam-tone-tilt-neutral-warm",
                             tone_tilt_neutral, std::nullopt, nam_output);
        tabletfx::nam::PostProcessingOptions tone_tilt_active;
        tone_tilt_active.tone_tilt_gain_db = 6.0F;
        benchmark_post_stage("per-nam-tone-tilt-plus-6db",
                             tone_tilt_active, std::nullopt, nam_output);
        benchmark_post_stage("per-nam-tone-tilt-plus-6db-ramp",
                             tone_tilt_neutral, std::nullopt, nam_output,
                             std::pow(10.0F, 6.0F / 20.0F));

        tabletfx::nam::ModelRuntimeOptions replacement_options;
        replacement_options.sample_rate_hz = kSampleRate;
        replacement_options.max_block_frames = kBlockFrames;
        replacement_options.input_compensation_db = input_compensation_db;
        replacement_options.input_calibration_reference_db_u =
            input_calibration_reference_db_u;
        replacement_options.post_processing = combined;
        std::uint64_t rss_after_overlap = 0U;
        benchmark_prepared_model_swap(amp, argv[1], replacement_options,
                                      guitar, rss_after_overlap);
        if (rss_before == 0U || rss_after_model == 0U || rss_after_audio == 0U) {
            std::cout << "process_rss_note=unavailable on this platform\n";
        } else {
            std::cout << "process_rss_model_delta_bytes="
                      << (rss_after_model > rss_before
                              ? rss_after_model - rss_before : 0U) << '\n';
            std::cout << "process_rss_after_prepared_swap_models_bytes="
                      << rss_after_overlap << '\n'
                      << "process_rss_second_model_delta_bytes="
                      << (rss_after_overlap > rss_after_audio
                              ? rss_after_overlap - rss_after_audio : 0U) << '\n';
        }
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "NAM runtime benchmark failed: " << error.what() << '\n';
        return 1;
    }
}
