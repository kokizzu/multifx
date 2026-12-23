#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_session_recorder.hpp"
#include "tabletfx/wav.hpp"

#include "json.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <new>
#include <string>
#include <vector>

#ifndef TABLETFX_SOURCE_DIR
#define TABLETFX_SOURCE_DIR "."
#endif

namespace {
thread_local bool count_allocations = false;
std::atomic<std::size_t> allocations{0U};

bool expect(const bool value, const char* label) {
    if (!value) std::fprintf(stderr, "SESSION_RECORDER_FAIL %s\n", label);
    return value;
}

std::filesystem::path temp_dir(const char* name) {
    const auto stamp = std::chrono::duration_cast<std::chrono::microseconds>(
                           std::chrono::steady_clock::now().time_since_epoch())
                           .count();
    auto path = std::filesystem::temp_directory_path() /
                (std::string("multifx-session-") + std::to_string(stamp) + name);
    std::filesystem::create_directories(path);
    return path;
}

tabletfx::AudioBuffer guitar() {
    return tabletfx::read_wav(
        std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav");
}

using Processor = tabletfx::audio::WasapiLiveEffectProcessor;
using Recorder = tabletfx::audio::WasapiSessionRecorder;
using Callback = tabletfx::audio::WasapiSessionRecordingCallbackContext;
using State = tabletfx::audio::WasapiSessionRecorderState;
using Id = tabletfx::audio::WasapiLiveEffectId;
using Runtime = tabletfx::audio::WasapiRuntimeInfo;
using Json = nlohmann::json;

std::string read_text(const std::filesystem::path& path) {
    std::ifstream file(path, std::ios::binary);
    return std::string(std::istreambuf_iterator<char>(file),
                       std::istreambuf_iterator<char>());
}

bool test_ring_overflow_keeps_equal_prefix() {
    tabletfx::audio::PairedAudioSpscRing ring(4U, 2U, 2U);
    constexpr std::array<float, 12U> dry{
        .1F, .2F, .3F, .4F, .5F, .6F, .7F, .8F, .9F, 1.0F, 1.1F, 1.2F};
    constexpr std::array<float, 12U> wet{
        -.1F, -.2F, -.3F, -.4F, -.5F, -.6F, -.7F, -.8F, -.9F, -1.0F, -1.1F, -1.2F};
    if (!expect(ring.write(dry.data(), wet.data(), 6U) == 4U,
                "overflow accepts only the available prefix")) return false;
    std::array<float, 16U> pair{};
    if (!expect(ring.read(pair.data(), pair.size()) == 4U,
                "ring contains four paired frames")) return false;
    for (std::size_t frame = 0U; frame < 4U; ++frame) {
        const auto source = frame * 2U;
        const auto output = frame * 4U;
        if (!expect(pair[output] == dry[source] &&
                        pair[output + 1U] == dry[source + 1U] &&
                        pair[output + 2U] == wet[source] &&
                        pair[output + 3U] == wet[source + 1U],
                    "overflow never drops old or misaligns frames")) return false;
    }
    return true;
}

bool test_recorder_overflow_exports_shared_prefix() {
    constexpr std::size_t frames = 128U;
    constexpr std::size_t samples = frames * 2U;
    const auto directory = temp_dir("overflow-pair");
    Recorder recorder(2U);
    if (!expect(recorder.configure_route(48000U, 2U, 2U, 512U),
                "configure tiny ring for deterministic recorder overflow")) {
        return false;
    }
    std::string error;
    if (!expect(recorder.start_recording(directory, error),
                "start paired recording for overflow-prefix test")) {
        return false;
    }

    std::array<float, samples> dry_input{};
    std::array<float, samples> processed_output{};
    for (std::size_t sample = 0U; sample < samples; ++sample) {
        dry_input[sample] = static_cast<float>(sample + 1U) / 1024.0F;
        processed_output[sample] = -dry_input[sample];
    }
    recorder.append_block(dry_input.data(), 2U, processed_output.data(), 2U,
                          static_cast<std::uint32_t>(frames));
    const bool completed = recorder.wait_for_completion(std::chrono::seconds(5));
    const auto stats = recorder.stats();
    const auto paths = recorder.output_paths();
    tabletfx::AudioBuffer dry;
    tabletfx::AudioBuffer processed;
    bool wavs_readable = false;
    try {
        dry = tabletfx::read_wav(paths[0]);
        processed = tabletfx::read_wav(paths[1]);
        wavs_readable = true;
    } catch (...) {
        return expect(false, "overflow WAV pair remains readable");
    }
    bool shared_prefix = wavs_readable && dry.sample_rate == 48000U &&
                         processed.sample_rate == 48000U && dry.channels == 2U &&
                         processed.channels == 2U && dry.frames() == 2U &&
                         processed.frames() == 2U && stats.frames == 2U &&
                         stats.dropped_frames == frames - 2U;
    bool manifest_matches = false;
    try {
        const auto manifest = Json::parse(read_text(recorder.manifest_path()));
        manifest_matches = manifest.at("audio").at("frames") == 2U &&
                           manifest.at("capture").at("dropped_frames") == frames - 2U &&
                           manifest.at("capture").at("truncated") == true;
    } catch (...) {
        manifest_matches = false;
    }
    for (std::size_t sample = 0U; sample < 4U && shared_prefix; ++sample) {
        shared_prefix =
            std::abs(dry.interleaved[sample] - dry_input[sample]) <=
                1.1F / 32768.0F &&
            std::abs(processed.interleaved[sample] - processed_output[sample]) <=
                1.1F / 32768.0F;
    }
    const bool recorded =
        expect(completed, "worker completes overflowed paired recording") &&
        expect(shared_prefix,
               "both WAVs contain the same accepted prefix and dropped suffix") &&
        expect(manifest_matches,
               "take manifest records the exact accepted prefix and dropped suffix");
    std::error_code cleanup_error;
    std::filesystem::remove_all(directory, cleanup_error);
    return expect(recorded && !cleanup_error,
                  "overflow recording test cleans up closed temporary files");
}

bool test_recorder_maximum_duration_reports_dropped_tail() {
    const auto directory = temp_dir("maximum-duration");
    Recorder recorder(8U);
    if (!expect(recorder.configure_route(48000U, 1U, 1U, 2U),
                "configure a two-frame recorder duration limit")) return false;
    std::string error;
    if (!expect(recorder.start_recording(directory, error),
                "start recorder for maximum-duration metadata test")) return false;
    constexpr std::array<float, 4U> dry{.1F, .2F, .3F, .4F};
    constexpr std::array<float, 4U> processed{-.1F, -.2F, -.3F, -.4F};
    recorder.append_block(dry.data(), 1U, processed.data(), 1U, 4U);
    const bool completed = recorder.wait_for_completion(std::chrono::seconds(5));
    const auto stats = recorder.stats();
    bool manifest_matches = false;
    try {
        const auto manifest = Json::parse(read_text(recorder.manifest_path()));
        manifest_matches = manifest.at("audio").at("frames") == 2U &&
                           manifest.at("capture").at("dropped_frames") == 2U &&
                           manifest.at("capture").at("truncated") == true;
    } catch (...) {
        manifest_matches = false;
    }
    std::error_code cleanup_error;
    std::filesystem::remove_all(directory, cleanup_error);
    return expect(completed && stats.frames == 2U && stats.dropped_frames == 2U &&
                      manifest_matches && !cleanup_error,
                  "maximum-duration tail is reported in recorder stats and manifest");
}

bool test_planar_capture_preserves_jack_frames_and_sample_rate() {
    constexpr std::size_t frames = 256U;
    const auto directory = temp_dir("jack-planar");
    Recorder recorder(512U);
    if (!expect(recorder.configure_route(44100U, 2U, 2U, 1024U),
                "configure recorder for an ordinary 44.1 kHz JACK route")) {
        std::error_code cleanup_error;
        std::filesystem::remove_all(directory, cleanup_error);
        return false;
    }
    std::string error;
    if (!expect(recorder.start_recording(directory, error),
                "start paired capture for planar JACK buffers")) {
        std::error_code cleanup_error;
        std::filesystem::remove_all(directory, cleanup_error);
        return false;
    }

    std::array<float, frames> dry_left{};
    std::array<float, frames> dry_right{};
    std::array<float, frames> processed_left{};
    std::array<float, frames> processed_right{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        dry_left[frame] = static_cast<float>(frame + 1U) / 512.0F;
        dry_right[frame] = -dry_left[frame];
        processed_left[frame] = dry_left[frame] * 0.5F;
        processed_right[frame] = dry_right[frame] * 0.5F;
    }
    const std::array<const float*, 2U> dry{dry_left.data(), dry_right.data()};
    const std::array<const float*, 2U> processed{
        processed_left.data(), processed_right.data()};
    recorder.append_planar_block(dry.data(), 2U, processed.data(), 2U,
                                 static_cast<std::uint32_t>(frames));
    recorder.audio_stopped();
    const bool completed = recorder.wait_for_completion(std::chrono::seconds(5));
    const auto paths = recorder.output_paths();
    tabletfx::AudioBuffer dry_wav;
    tabletfx::AudioBuffer processed_wav;
    bool readable = false;
    try {
        dry_wav = tabletfx::read_wav(paths[0]);
        processed_wav = tabletfx::read_wav(paths[1]);
        readable = true;
    } catch (...) {
        readable = false;
    }
    bool aligned = readable && dry_wav.sample_rate == 44100U &&
                   processed_wav.sample_rate == 44100U &&
                   dry_wav.channels == 2U && processed_wav.channels == 2U &&
                   dry_wav.frames() == frames && processed_wav.frames() == frames;
    for (std::size_t frame = 0U; frame < frames && aligned; ++frame) {
        const std::size_t sample = frame * 2U;
        aligned = std::abs(dry_wav.interleaved[sample] - dry_left[frame]) <=
                      1.1F / 32768.0F &&
                  std::abs(dry_wav.interleaved[sample + 1U] - dry_right[frame]) <=
                      1.1F / 32768.0F &&
                  std::abs(processed_wav.interleaved[sample] -
                           processed_left[frame]) <= 1.1F / 32768.0F &&
                  std::abs(processed_wav.interleaved[sample + 1U] -
                           processed_right[frame]) <= 1.1F / 32768.0F;
    }
    std::error_code cleanup_error;
    std::filesystem::remove_all(directory, cleanup_error);
    return expect(completed && aligned && !cleanup_error,
                  "planar JACK dry/processed capture preserves stereo frames and route rate");
}

bool test_pair_capture_stop_failure_and_equivalence() {
    constexpr Runtime runtime{48000U, 128U, 2U, 2U};
    constexpr std::size_t blocks = 32U;
    constexpr std::size_t samples = 256U;
    const auto input_audio = guitar();
    if (!expect(input_audio.sample_rate == 48000U &&
                    input_audio.channels == 2U &&
                    input_audio.frames() >= blocks * 128U,
                "local Guitar-TECHS DI is 48 kHz stereo")) return false;

    Processor plain(Id::clean_boost);
    Processor off(Id::clean_boost);
    Processor on(Id::clean_boost);
    if (!expect(plain.configure_runtime(runtime) &&
                    off.configure_runtime(runtime) &&
                    on.configure_runtime(runtime),
                "prepare matched live processors")) return false;

    const auto directory = temp_dir("pair");
    Recorder recorder;
    if (!expect(recorder.configure_route(48000U, 2U, 2U, 8192U),
                "allocate ring and conversion buffers before recording")) return false;
    std::string error;
    if (!expect(recorder.start_recording(directory, error),
                "open paired exclusive WAV partials")) return false;
    Callback off_context{&Processor::process_callback, &off, nullptr};
    Callback on_context{&Processor::process_callback, &on, &recorder};
    std::array<float, samples> input{};
    std::array<float, samples> expected{};
    std::array<float, samples> off_output{};
    std::array<float, samples> on_output{};
    std::vector<float> expected_audio(blocks * samples);

    const auto alloc_before = allocations.load(std::memory_order_relaxed);
    count_allocations = true;
    for (std::size_t block = 0U; block < blocks; ++block) {
        std::copy_n(input_audio.interleaved.data() + block * samples,
                    samples, input.data());
        Processor::process_callback(&plain, input.data(), 2U, expected.data(),
                                    2U, 128U);
        std::copy(expected.begin(), expected.end(),
                  expected_audio.begin() + static_cast<std::ptrdiff_t>(block * samples));
        Callback::process_callback(&off_context, input.data(), 2U,
                                   off_output.data(), 2U, 128U);
        Callback::process_callback(&on_context, input.data(), 2U,
                                   on_output.data(), 2U, 128U);
        for (std::size_t i = 0U; i < samples; ++i) {
            if (expected[i] != off_output[i] || expected[i] != on_output[i]) {
                count_allocations = false;
                return expect(false, "recording on/off preserves graph output");
            }
        }
    }
    count_allocations = false;
    if (!expect(allocations.load(std::memory_order_relaxed) == alloc_before,
                "audio callback performs zero allocations")) return false;
    if (!expect(recorder.request_stop(), "active recording accepts stop")) return false;
    recorder.audio_stopped();
    if (!expect(recorder.wait_for_completion(std::chrono::seconds(5)),
                "worker drains and finalizes after audio stops")) return false;

    const auto paths = recorder.output_paths();
    const auto manifest_path = recorder.manifest_path();
    const auto project_path = recorder.project_path();
    tabletfx::AudioBuffer dry;
    tabletfx::AudioBuffer wet;
    try {
        dry = tabletfx::read_wav(paths[0]);
        wet = tabletfx::read_wav(paths[1]);
    } catch (...) {
        return expect(false, "dry and processed WAV files are readable");
    }
    const auto stats = recorder.stats();
    bool metadata_ok = false;
    try {
        const auto manifest = Json::parse(read_text(manifest_path));
        const auto project = Json::parse(read_text(project_path));
        metadata_ok = manifest.at("format") == "multifx.session-take" &&
                      manifest.at("schema_version") == 2 &&
                      manifest.at("files").at("dry_wav") == paths[0].filename().string() &&
                      manifest.at("files").at("processed_wav") == paths[1].filename().string() &&
                      manifest.at("files").at("tone_snapshot").is_null() &&
                      manifest.at("audio").at("sample_rate_hz") == 48000U &&
                      manifest.at("audio").at("frames") == blocks * 128U &&
                      manifest.at("capture").at("dropped_frames") == 0U &&
                      project.at("format") == "multifx.session-project" &&
                      project.at("schema_version") == 1 &&
                      project.at("sample_rate_hz") == 48000U &&
                      project.at("duration_frames") == blocks * 128U &&
                      project.at("takes").size() == 1U &&
                      project.at("takes")[0].at("manifest_filename") ==
                          manifest_path.filename().string() &&
                      project.at("segments").size() == 1U &&
                      project.at("segments")[0].at("track_id") == "guitar-1" &&
                      project.at("segments")[0].at("frames") == blocks * 128U;
    } catch (...) {
        metadata_ok = false;
    }
    bool quantization_ok = true;
    for (std::size_t i = 0U; i < blocks * samples; ++i) {
        quantization_ok = quantization_ok &&
            std::abs(dry.interleaved[i] - input_audio.interleaved[i]) <=
                1.1F / 32768.0F &&
            std::abs(wet.interleaved[i] - expected_audio[i]) <=
                1.1F / 32768.0F;
    }
    const auto file_bytes = 44U + blocks * 128U * 2U * sizeof(std::int16_t);
    const bool files_ok =
        expect(dry.sample_rate == 48000U && wet.sample_rate == 48000U &&
                   dry.channels == 2U && wet.channels == 2U &&
                   dry.frames() == blocks * 128U &&
                   wet.frames() == blocks * 128U,
               "both outputs have aligned 48 kHz stereo frames") &&
        expect(quantization_ok,
               "files contain input/output samples within PCM16 quantization") &&
        expect(metadata_ok && std::filesystem::is_regular_file(manifest_path) &&
                   std::filesystem::is_regular_file(project_path),
               "version 2 take manifest and version 1 Guitar 1 project match the WAV pair") &&
        expect(std::filesystem::file_size(paths[0]) == file_bytes &&
                   std::filesystem::file_size(paths[1]) == file_bytes,
               "WAV file lengths match PCM16 header plus exact frame payload") &&
        expect(stats.frames == blocks * 128U && stats.dropped_frames == 0U &&
                   stats.ring_memory_bytes == 65536U * 4U * sizeof(float) &&
                   stats.fixed_memory_bytes >=
                       stats.ring_memory_bytes + 24576U + 32768U,
               "fixed ring and worker scratch are preallocated and bounded");
    if (files_ok) {
        std::printf("SESSION_RECORDER_MEMORY ring=%zuB fixed=%zuB "
                    "five_min_pair=%lluB\n",
                    stats.ring_memory_bytes, stats.fixed_memory_bytes,
                    static_cast<unsigned long long>(
                        2ULL * (44ULL + 48000ULL * 300ULL * 2ULL * 2ULL)));
        std::printf("SESSION_RECORDER_WRITE frames=%u dropped=%u "
                    "worker_ms=%.3f pair_bytes=%llu\n",
                    stats.frames, stats.dropped_frames, stats.worker_write_ms,
                    static_cast<unsigned long long>(
                        std::filesystem::file_size(paths[0]) +
                        std::filesystem::file_size(paths[1])));
    }
    std::filesystem::remove_all(directory);

    const auto fail_dir = temp_dir("failure");
    bool did_fail = false;
    {
        Recorder failing(256U);
        if (!expect(failing.configure_route(48000U, 2U, 2U, 512U) &&
                        failing.start_recording(fail_dir, error),
                    "start take for the callback-route failure regression")) return false;
        std::array<float, samples> silence{};
        failing.append_block(silence.data(), 1U, silence.data(), 2U, 128U);
        (void)failing.wait_for_completion(std::chrono::seconds(2));
        did_fail = failing.state() == State::failed &&
                   !failing.error_message().empty();
    }
    std::error_code cleanup_error;
    std::filesystem::remove_all(fail_dir, cleanup_error);
    if (!expect(!cleanup_error,
                "closed partial WAV files can be removed after recorder failure")) {
        return false;
    }
    return expect(files_ok && did_fail,
                  "invalid callback format stops the recorder safely");
}

double percentile(std::vector<double>& values, const double fraction) {
    std::sort(values.begin(), values.end());
    const auto index = static_cast<std::size_t>(
        std::ceil(fraction * static_cast<double>(values.size()))) - 1U;
    return values[std::min(index, values.size() - 1U)];
}

bool benchmark_callback_capture() {
    constexpr Runtime runtime{48000U, 128U, 2U, 2U};
    constexpr std::size_t blocks = 2000U;
    constexpr std::size_t frames = 128U;
    constexpr std::size_t samples = frames * 2U;
    const auto audio = guitar();
    Processor processor(Id::clean_boost);
    if (!processor.configure_runtime(runtime) ||
        audio.interleaved.size() < samples) return false;
    std::array<float, samples> input{};
    std::array<float, samples> output{};
    std::copy_n(audio.interleaved.data(), samples, input.data());
    Callback off{&Processor::process_callback, &processor, nullptr};
    std::vector<double> off_ns;
    std::vector<double> on_ns;
    off_ns.reserve(blocks);
    on_ns.reserve(blocks);
    for (std::size_t i = 0U; i < 128U; ++i) {
        Callback::process_callback(&off, input.data(), 2U, output.data(), 2U, 128U);
    }
    for (std::size_t i = 0U; i < blocks; ++i) {
        const auto begin = std::chrono::steady_clock::now();
        Callback::process_callback(&off, input.data(), 2U, output.data(), 2U, 128U);
        off_ns.push_back(static_cast<double>(
            std::chrono::duration_cast<std::chrono::nanoseconds>(
                std::chrono::steady_clock::now() - begin).count()));
    }

    const auto directory = temp_dir("bench");
    Recorder recorder(1U << 18U);
    std::string error;
    if (!recorder.configure_route(48000U, 2U, 2U, 300000U) ||
        !recorder.start_recording(directory, error)) {
        std::filesystem::remove_all(directory);
        return false;
    }
    Callback on{&Processor::process_callback, &processor, &recorder};
    for (std::size_t i = 0U; i < 32U; ++i) {
        Callback::process_callback(&on, input.data(), 2U, output.data(), 2U, 128U);
    }
    for (std::size_t i = 0U; i < blocks; ++i) {
        const auto begin = std::chrono::steady_clock::now();
        Callback::process_callback(&on, input.data(), 2U, output.data(), 2U, 128U);
        on_ns.push_back(static_cast<double>(
            std::chrono::duration_cast<std::chrono::nanoseconds>(
                std::chrono::steady_clock::now() - begin).count()));
    }
    (void)recorder.request_stop();
    recorder.audio_stopped();
    const bool completed = recorder.wait_for_completion(std::chrono::seconds(10));
    const auto stats = recorder.stats();
    constexpr double budget = 2'666'667.0;
    const double off50 = percentile(off_ns, .50);
    const double off95 = percentile(off_ns, .95);
    const double offmax = *std::max_element(off_ns.begin(), off_ns.end());
    const double on50 = percentile(on_ns, .50);
    const double on95 = percentile(on_ns, .95);
    const double onmax = *std::max_element(on_ns.begin(), on_ns.end());
    std::printf("SESSION_RECORDER_BENCH blocks=%zu budget=2666667ns "
                "off_p50/p95/max=%.0f/%.0f/%.0fns (%.5f/%.5f/%.5f%%) "
                "on_p50/p95/max=%.0f/%.0f/%.0fns (%.5f/%.5f/%.5f%%) "
                "ring=%zuB fixed=%zuB frames=%u dropped=%u worker_ms=%.3f\n",
                blocks, off50, off95, offmax, 100.0 * off50 / budget,
                100.0 * off95 / budget, 100.0 * offmax / budget, on50, on95,
                onmax, 100.0 * on50 / budget, 100.0 * on95 / budget,
                100.0 * onmax / budget, stats.ring_memory_bytes,
                stats.fixed_memory_bytes, stats.frames, stats.dropped_frames,
                stats.worker_write_ms);
    std::filesystem::remove_all(directory);
    return expect(completed && stats.frames == (blocks + 32U) * frames &&
                      stats.dropped_frames == 0U,
                  "matched callback benchmark completes without ring overflow");
}

bool benchmark_planar_capture() {
    constexpr std::size_t blocks = 2000U;
    constexpr std::uint32_t frames = 128U;
    const auto directory = temp_dir("bench-planar");
    Recorder recorder(1U << 18U);
    std::string error;
    if (!recorder.configure_route(48000U, 2U, 2U, 300000U) ||
        !recorder.start_recording(directory, error)) {
        std::error_code cleanup_error;
        std::filesystem::remove_all(directory, cleanup_error);
        return expect(false, "configure planar paired capture benchmark");
    }
    std::array<float, frames> left{};
    std::array<float, frames> right{};
    std::array<float, frames> processed_left{};
    std::array<float, frames> processed_right{};
    const std::array<const float*, 2U> dry{left.data(), right.data()};
    const std::array<const float*, 2U> processed{
        processed_left.data(), processed_right.data()};
    std::vector<double> samples;
    samples.reserve(blocks);
    for (std::size_t index = 0U; index < 32U; ++index) {
        recorder.append_planar_block(dry.data(), 2U, processed.data(), 2U,
                                     frames);
    }
    const auto allocations_before = allocations.load(std::memory_order_relaxed);
    count_allocations = true;
    for (std::size_t index = 0U; index < blocks; ++index) {
        const auto begin = std::chrono::steady_clock::now();
        recorder.append_planar_block(dry.data(), 2U, processed.data(), 2U,
                                     frames);
        samples.push_back(static_cast<double>(
            std::chrono::duration_cast<std::chrono::nanoseconds>(
                std::chrono::steady_clock::now() - begin).count()));
    }
    count_allocations = false;
    const bool zero_allocations =
        allocations.load(std::memory_order_relaxed) == allocations_before;
    (void)recorder.request_stop();
    recorder.audio_stopped();
    const bool completed = recorder.wait_for_completion(std::chrono::seconds(10));
    const auto stats = recorder.stats();
    constexpr double budget_ns = 128.0 / 48000.0 * 1'000'000'000.0;
    const double p95_ns = percentile(samples, .95);
    const double max_ns = *std::max_element(samples.begin(), samples.end());
    std::printf("SESSION_RECORDER_PLANAR blocks=%zu p95/max=%.0f/%.0fns "
                "(%.5f/%.5f%% of 128-frame 48kHz callback) "
                "ring=%zuB fixed=%zuB frames=%u dropped=%u allocations=%s\n",
                blocks, p95_ns, max_ns, 100.0 * p95_ns / budget_ns,
                100.0 * max_ns / budget_ns, stats.ring_memory_bytes,
                stats.fixed_memory_bytes, stats.frames, stats.dropped_frames,
                zero_allocations ? "0" : "nonzero");
    std::error_code cleanup_error;
    std::filesystem::remove_all(directory, cleanup_error);
    return expect(completed && zero_allocations && stats.frames == (blocks + 32U) * frames &&
                      stats.dropped_frames == 0U && !cleanup_error,
                  "planar JACK callback copy is bounded, allocation-free, and complete");
}
} // namespace

void* operator new(const std::size_t size) {
    if (count_allocations) allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}
void* operator new[](const std::size_t size) {
    if (count_allocations) allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    if (!test_ring_overflow_keeps_equal_prefix()) return 1;
    if (!test_recorder_overflow_exports_shared_prefix()) return 1;
    if (!test_recorder_maximum_duration_reports_dropped_tail()) return 1;
    if (!test_planar_capture_preserves_jack_frames_and_sample_rate()) return 1;
    if (!test_pair_capture_stop_failure_and_equivalence()) return 1;
    if (!benchmark_callback_capture()) return 1;
    if (!benchmark_planar_capture()) return 1;
    std::puts("Paired session recorder tests passed.");
    return 0;
}
