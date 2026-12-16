#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_live_host_options.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <new>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

std::filesystem::path source_path(std::string_view suffix) {
    return std::filesystem::path(TABLETFX_SOURCE_DIR) / suffix;
}

void test_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    const std::string model_path = source_path(
        "third_party/NeuralAmpModelerCore/example_models/A2.nam").string();
    const std::array<std::string_view, 6U> valid{
        "--effect", "nam-amp", "--nam-model", model_path,
        "--nam-input-compensation-db", "6"};
    WasapiLiveHostOptions options;
    std::string error;
    require(parse_wasapi_live_host_options(valid, options, error),
            "parse NAM effect and user model path");
    require(options.selected_effect == WasapiLiveEffectId::nam_amp &&
                options.nam_model_path == model_path &&
                options.nam_input_compensation_db == 6.0F,
            "retain NAM selection, model path, and per-model input compensation");

    const std::array<std::string_view, 4U> neutral_default{
        "--effect", "nam-amp", "--nam-model", model_path};
    require(parse_wasapi_live_host_options(neutral_default, options, error) &&
                options.nam_input_compensation_db == 0.0F,
            "default per-model input compensation to neutral 0 dB");

    const std::array<std::string_view, 2U> missing_path{
        "--effect", "nam-amp"};
    require(!parse_wasapi_live_host_options(missing_path, options, error),
            "reject NAM effect without a model path");

    const std::array<std::string_view, 4U> wrong_effect{
        "--effect", "clean-boost", "--nam-model", model_path};
    require(!parse_wasapi_live_host_options(wrong_effect, options, error),
            "reject a model path attached to another effect");

    const std::array<std::string_view, 6U> duplicate_path{
        "--effect", "nam-amp", "--nam-model", model_path,
        "--nam-model", model_path};
    require(!parse_wasapi_live_host_options(duplicate_path, options, error),
            "reject duplicate model paths");

    const std::array<std::string_view, 6U> out_of_range_compensation{
        "--effect", "nam-amp", "--nam-model", model_path,
        "--nam-input-compensation-db", "24.1"};
    require(!parse_wasapi_live_host_options(
                out_of_range_compensation, options, error),
            "reject per-model compensation above +24 dB");

    const std::array<std::string_view, 8U> duplicate_compensation{
        "--effect", "nam-amp", "--nam-model", model_path,
        "--nam-input-compensation-db", "3",
        "--nam-input-compensation-db", "6"};
    require(!parse_wasapi_live_host_options(
                duplicate_compensation, options, error),
            "reject duplicate per-model compensation values");

    const std::array<std::string_view, 4U> wrong_effect_compensation{
        "--effect", "clean-boost", "--nam-input-compensation-db", "6"};
    require(!parse_wasapi_live_host_options(
                wrong_effect_compensation, options, error),
            "reject NAM input compensation on another selected effect");

    WasapiLiveEffectId parsed = WasapiLiveEffectId::peak_limiter;
    require(tabletfx::audio::parse_wasapi_live_effect_id("nam-amp", parsed) &&
                parsed == WasapiLiveEffectId::nam_amp &&
                tabletfx::audio::wasapi_live_effect_id(parsed) == "nam-amp",
            "NAM effect ID round trip");
}

void test_prerecorded_guitar_callback_route() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    const auto guitar = tabletfx::read_wav(source_path(
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav"));
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() > 8U * WasapiLiveEffectProcessor::kMaxCallbackFrames,
            "load local 48 kHz stereo Guitar-TECHS DI fixture");

    const auto model_path = source_path(
        "third_party/NeuralAmpModelerCore/example_models/A2.nam");
    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::nam_amp);
    require(processor.supported(), "NAM live processor is supported");
    require(!processor.set_nam_model_enabled(false),
            "reject NAM toggle before its runtime is ready");
    require(processor.configure_nam_model_path(model_path.string(), 6.0F),
            "configure user-supplied NAM model and input compensation before runtime");

    constexpr std::uint32_t frames = WasapiLiveEffectProcessor::kMaxCallbackFrames;
    constexpr std::size_t samples = frames * 2U;
    std::array<float, samples> input{};
    std::array<float, samples> output{};
    std::copy_n(guitar.interleaved.data(), samples, input.data());
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, frames);
    count_allocations.store(false, std::memory_order_release);
    require(std::equal(input.begin(), input.end(), output.begin()) &&
                !processor.callback_failed() &&
                allocation_count.load(std::memory_order_relaxed) == 0U,
            "keep endpoint audio in float passthrough while NAM prepares");
    const float previous_input_left = input[samples - 2U];
    const float previous_output_left = output[samples - 2U];

    const WasapiRuntimeInfo runtime{48000U, frames, 2U, 2U};
    require(processor.configure_runtime(runtime),
            "load and prewarm the model off the audio callback");
    require(processor.ready() && processor.nam_model_memory_bytes() > 0U,
            "publish a prepared model and its reported memory lower bound");

    float maximum_difference = 0.0F;
    float maximum_output = 0.0F;
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    const std::size_t source_frames = guitar.frames() - frames;
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, frames);
    const float startup_boundary_error = std::abs(
        (output[0] - previous_output_left) -
        (input[0] - previous_input_left));
    require(startup_boundary_error < 1.0e-4F,
            "fade from startup passthrough without a sample-boundary gap");
    for (std::size_t index = 0U; index < samples; ++index) {
        maximum_difference = std::max(
            maximum_difference, std::abs(output[index] - input[index]));
        maximum_output = std::max(maximum_output, std::abs(output[index]));
        require(std::isfinite(output[index]), "finite NAM startup output");
    }
    for (std::size_t block = 1U; block < 8U; ++block) {
        const std::size_t frame = (block * frames) % source_frames;
        const std::size_t offset = frame * guitar.channels;
        std::copy_n(guitar.interleaved.data() + offset, samples, input.data());
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, frames);
        for (std::size_t index = 0U; index < samples; ++index) {
            maximum_difference = std::max(
                maximum_difference, std::abs(output[index] - input[index]));
            maximum_output = std::max(maximum_output, std::abs(output[index]));
            require(std::isfinite(output[index]), "finite NAM host output");
        }
    }
    count_allocations.store(false, std::memory_order_release);

    require(!processor.callback_failed(), "NAM callback route stays healthy");
    require(maximum_difference > 1.0e-5F,
            "the NAM stage changes the prerecorded guitar signal");
    require(maximum_output > 1.0e-5F, "the NAM output remains audible");

    const float bypass_previous_input_left = input[samples - 2U];
    float bypass_previous_output_left = output[samples - 2U];
    require(processor.set_nam_model_enabled(false),
            "queue a live NAM bypass transition");
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, frames);
    const float bypass_boundary_error = std::abs(
        (output[0] - bypass_previous_output_left) -
        (input[0] - bypass_previous_input_left));
    float bypass_block_peak = 0.0F;
    for (const float sample : output) {
        bypass_block_peak = std::max(bypass_block_peak, std::abs(sample));
    }
    require(std::isfinite(output[0]) && bypass_boundary_error < 1.0e-4F,
            "NAM bypass preserves the sample boundary with the 256-frame fade");
    require(bypass_block_peak > 1.0e-5F,
            "NAM bypass transition keeps the output block audible");
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, frames);
    require(std::isfinite(output.back()) &&
                std::abs(output[samples - 2U]) > 1.0e-6F,
            "NAM bypass finishes without a silent callback");
    bypass_previous_output_left = output[samples - 2U];

    require(processor.set_nam_model_enabled(true),
            "queue a live NAM re-enable transition");
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, frames);
    const float enable_boundary_error = std::abs(
        (output[0] - bypass_previous_output_left) -
        (input[0] - bypass_previous_input_left));
    require(std::isfinite(output[0]) && enable_boundary_error < 1.0e-4F,
            "NAM re-enable preserves the sample boundary with the 256-frame fade");
    require(std::abs(output[samples - 2U]) > 1.0e-6F,
            "NAM re-enable keeps the output audible");
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "NAM processing and bypass switches perform no callback allocations");
}

void test_model_rate_mismatch_fails_before_ready() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::nam_amp);
    const auto model_path = source_path(
        "third_party/NeuralAmpModelerCore/example_models/A2.nam");
    require(processor.configure_nam_model_path(model_path.string()),
            "configure NAM sample-rate mismatch case");
    const WasapiRuntimeInfo runtime{44100U, 128U, 2U, 2U};
    require(!processor.configure_runtime(runtime),
            "reject model and host sample-rate mismatch");
    require(!processor.ready(), "do not publish an incompatible runtime");
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_option_parser();
        test_prerecorded_guitar_callback_route();
        test_model_rate_mismatch_fails_before_ready();
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::cerr << "WASAPI NAM route test failed: " << error.what() << '\n';
        return 1;
    }
    std::cout << "WASAPI NAM model route tests passed\n";
    return 0;
}
