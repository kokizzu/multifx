#define WIN32_LEAN_AND_MEAN
#define NOMINMAX

#include "tabletfx/audio/wasapi_backend.hpp"
#include "tabletfx/audio/wasapi_live_effect_processor.hpp"

#include <chrono>
#include <csignal>
#include <cstdint>
#include <iostream>
#include <string>
#include <string_view>
#include <thread>

namespace {

volatile std::sig_atomic_t stop_requested = 0;

void request_stop(int) noexcept {
    stop_requested = 1;
}

void print_usage(const char* executable) {
    std::cout << "Usage: " << executable
              << " [--effect clean-boost|peak-limiter|audio-driven-synth|"
                 "prime-drum-machine|prime-drum-machine-count-in]\n"
              << "Opens the default WASAPI capture/render endpoints in shared mode.\n"
              << "Default: peak-limiter (-1 dBFS ceiling, 80 ms release).\n"
              << "clean-boost is fixed at 0 dB and followed by the same safety limiter.\n"
              << "audio-driven-synth uses the default envelope filter/waveshaper, followed by the limiter.\n"
              << "prime-drum-machine adds the project-authored 120 BPM rhythm; "
                 "prime-drum-machine-count-in plays one bar before the pattern.\n"
              << "Press Ctrl+C to stop.\n";
}

} // namespace

int main(int argc, char** argv) {
    using tabletfx::audio::WasapiBackend;
    using tabletfx::audio::WasapiConfig;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId selected_effect = WasapiLiveEffectId::peak_limiter;
    if (argc == 2 && std::string_view(argv[1]) == "--help") {
        print_usage(argv[0]);
        return 0;
    }
    if (argc == 3 && std::string_view(argv[1]) == "--effect") {
        if (!parse_wasapi_live_effect_id(argv[2], selected_effect)) {
            std::cerr << "Unsupported stable effect ID: " << argv[2] << '\n';
            print_usage(argv[0]);
            return 2;
        }
    } else if (argc != 1) {
        print_usage(argv[0]);
        return 2;
    }

    WasapiLiveEffectProcessor processor(selected_effect);
    if (!processor.supported()) {
        std::cerr << "Could not prepare effect ID: "
                  << wasapi_live_effect_id(selected_effect) << '\n';
        return 1;
    }

    std::signal(SIGINT, request_stop);
    std::signal(SIGTERM, request_stop);

    WasapiBackend backend;
    WasapiConfig config;
    config.max_block_frames = WasapiLiveEffectProcessor::kMaxCallbackFrames;
    if (!backend.start(config, &WasapiLiveEffectProcessor::process_callback,
                       &processor)) {
        const std::string error = backend.error_message();
        std::cerr << "Could not start WASAPI: "
                  << (error.empty() ? "unknown backend error" : error) << '\n';
        return 1;
    }

    const auto runtime = backend.runtime_info();
    if (!processor.configure_runtime(runtime)) {
        backend.stop();
        std::cerr << "Unsupported WASAPI route. This host requires an 8–192 kHz "
                     "sample rate, mono or stereo endpoints, and callback blocks "
                     "of at most 128 frames.\n";
        return 1;
    }

    std::cout << "WASAPI live host running: effect="
              << wasapi_live_effect_id(selected_effect)
              << ", rate=" << runtime.sample_rate_hz
              << " Hz, input=" << runtime.input_channels
              << " ch, output=" << runtime.output_channels
              << " ch, block-cap=" << runtime.max_block_frames
              << " frames. Press Ctrl+C to stop.\n";

    while (stop_requested == 0 && backend.running() &&
           !processor.callback_failed()) {
        std::this_thread::sleep_for(std::chrono::milliseconds(25));
    }

    backend.stop();
    if (processor.callback_failed()) {
        std::cerr << "WASAPI callback stopped after an unsupported runtime layout.\n";
        return 1;
    }
    const std::string error = backend.error_message();
    if (!error.empty()) {
        std::cerr << "WASAPI stopped: " << error << '\n';
        return 1;
    }
    std::cout << "WASAPI live host stopped.\n";
    return 0;
}
