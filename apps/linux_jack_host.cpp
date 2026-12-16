#include "tabletfx/audio/linux_jack_bridge.hpp"

#include <jack/jack.h>

#include <algorithm>
#include <array>
#include <atomic>
#include <charconv>
#include <chrono>
#include <csignal>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <memory>
#include <string>
#include <string_view>
#include <thread>
#include <type_traits>
#include <utility>
#include <vector>

namespace {

static_assert(std::is_same_v<jack_default_audio_sample_t, float>);
static_assert(std::atomic<bool>::is_always_lock_free);
static_assert(std::atomic<unsigned>::is_always_lock_free);
static_assert(std::atomic<jack_nframes_t>::is_always_lock_free);

using tabletfx::audio::LinuxJackAudioBridge;
using tabletfx::audio::WasapiLiveEffectId;
using tabletfx::audio::parse_wasapi_live_effect_id;
using tabletfx::audio::wasapi_live_effect_id;

volatile std::sig_atomic_t stop_requested = 0;

void signal_stop(int) noexcept {
    stop_requested = 1;
}

struct Options {
    WasapiLiveEffectId effect = WasapiLiveEffectId::clean_boost;
    unsigned channels = 1U;
    std::string client_name = "Multifx";
    std::vector<std::string> capture_ports;
    std::vector<std::string> playback_ports;
    bool manual_routing = false;
    bool list_ports = false;
    bool list_effects = false;
};

void print_usage(const char* program) {
    std::cout
        << "Usage: " << program << " [options]\n"
        << "  --effect ID            Effect ID (default: clean-boost)\n"
        << "  --channels 1|2         Matching input/output channels (default: 1)\n"
        << "  --capture-port NAME    JACK capture port; repeat for stereo\n"
        << "  --playback-port NAME   JACK playback port; repeat for stereo\n"
        << "  --manual-routing       Register ports without auto-connecting\n"
        << "  --client NAME          JACK client name (default: Multifx)\n"
        << "  --list-ports           Print the current server's audio ports and exit\n"
        << "  --list-effects         Print effect IDs and exit\n"
        << "  --help                 Show this help\n";
}

bool parse_unsigned(std::string_view text, unsigned& value) noexcept {
    if (text.empty()) return false;
    unsigned parsed = 0U;
    const auto result = std::from_chars(text.data(), text.data() + text.size(),
                                        parsed);
    if (result.ec != std::errc{} || result.ptr != text.data() + text.size()) {
        return false;
    }
    value = parsed;
    return true;
}

bool parse_options(int argc, char** argv, Options& options,
                   std::string& error) {
    for (int index = 1; index < argc; ++index) {
        const std::string_view argument(argv[index]);
        auto next_value = [&](const char* option) -> std::string_view {
            if (index + 1 >= argc) {
                error = std::string("missing value after ") + option;
                return {};
            }
            ++index;
            return argv[index];
        };

        if (argument == "--help") {
            print_usage(argv[0]);
            std::exit(0);
        }
        if (argument == "--list-ports") {
            options.list_ports = true;
            continue;
        }
        if (argument == "--list-effects") {
            options.list_effects = true;
            continue;
        }
        if (argument == "--manual-routing") {
            options.manual_routing = true;
            continue;
        }
        if (argument == "--effect") {
            const auto value = next_value("--effect");
            if (!error.empty()) return false;
            if (!parse_wasapi_live_effect_id(value, options.effect)) {
                error = "unknown effect ID: " + std::string(value);
                return false;
            }
            continue;
        }
        if (argument == "--channels") {
            const auto value = next_value("--channels");
            if (!error.empty()) return false;
            if (!parse_unsigned(value, options.channels) ||
                (options.channels != 1U && options.channels != 2U)) {
                error = "--channels must be 1 or 2";
                return false;
            }
            continue;
        }
        if (argument == "--client") {
            const auto value = next_value("--client");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--client must not be empty";
                return false;
            }
            options.client_name.assign(value);
            continue;
        }
        if (argument == "--capture-port") {
            const auto value = next_value("--capture-port");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--capture-port must not be empty";
                return false;
            }
            options.capture_ports.emplace_back(value);
            continue;
        }
        if (argument == "--playback-port") {
            const auto value = next_value("--playback-port");
            if (!error.empty()) return false;
            if (value.empty()) {
                error = "--playback-port must not be empty";
                return false;
            }
            options.playback_ports.emplace_back(value);
            continue;
        }
        error = "unknown option: " + std::string(argument);
        return false;
    }

    const auto valid_port_count = [&](const auto& ports) {
        return ports.empty() || ports.size() == options.channels;
    };
    if (!valid_port_count(options.capture_ports) ||
        !valid_port_count(options.playback_ports)) {
        error = "provide either no explicit ports or one port per channel";
        return false;
    }
    if (options.manual_routing &&
        (!options.capture_ports.empty() || !options.playback_ports.empty())) {
        error = "--manual-routing cannot be combined with explicit port targets";
        return false;
    }
    return true;
}

void print_effects() {
    for (unsigned raw = 0U;
         raw <= static_cast<unsigned>(WasapiLiveEffectId::nam_amp); ++raw) {
        const auto effect = static_cast<WasapiLiveEffectId>(raw);
        const auto id = wasapi_live_effect_id(effect);
        if (!id.empty()) std::cout << id << '\n';
    }
}

void print_server_ports(jack_client_t* client) {
    const char** ports = jack_get_ports(client, nullptr,
                                        JACK_DEFAULT_AUDIO_TYPE, 0UL);
    if (ports == nullptr) {
        std::cout << "No JACK audio ports are currently registered.\n";
        return;
    }
    for (std::size_t index = 0U; ports[index] != nullptr; ++index) {
        const auto* port = jack_port_by_name(client, ports[index]);
        if (port == nullptr) continue;
        const auto flags = jack_port_flags(port);
        const bool input = (flags & JackPortIsInput) != 0U;
        const bool output = (flags & JackPortIsOutput) != 0U;
        const bool physical = (flags & JackPortIsPhysical) != 0U;
        std::cout << ports[index] << "  direction="
                  << (input ? "input" : output ? "output" : "unknown")
                  << "  physical=" << (physical ? "yes" : "no")
                  << "  connected=" << jack_port_connected(port) << '\n';
    }
    jack_free(ports);
}

std::vector<std::string> collect_physical_ports(jack_client_t* client,
                                                const unsigned long flags,
                                                const unsigned channels) {
    std::vector<std::string> selected;
    const char** ports = jack_get_ports(client, nullptr,
                                        JACK_DEFAULT_AUDIO_TYPE, flags);
    if (ports == nullptr) return selected;
    for (std::size_t index = 0U;
         ports[index] != nullptr && selected.size() < channels; ++index) {
        selected.emplace_back(ports[index]);
    }
    jack_free(ports);
    return selected;
}

struct Session {
    jack_client_t* client = nullptr;
    std::array<jack_port_t*, 2U> input_ports{};
    std::array<jack_port_t*, 2U> output_ports{};
    std::array<std::string, 2U> capture_targets{};
    std::array<std::string, 2U> playback_targets{};
    std::array<std::string, 2U> last_capture_wait{};
    std::array<std::string, 2U> last_playback_wait{};
    std::unique_ptr<LinuxJackAudioBridge> bridge;
    std::chrono::steady_clock::time_point last_auto_route_scan{};
    unsigned channels = 1U;
    bool auto_capture = false;
    bool auto_playback = false;
    std::atomic<bool> server_shutdown{false};
    std::atomic<bool> reconfigure{false};
    std::atomic<bool> route_changed{false};
    std::atomic<bool> all_routes_connected{false};
    bool route_status_initialized = false;
    std::atomic<unsigned> xruns{0U};
    std::atomic<jack_nframes_t> changed_buffer_size{0U};
    std::atomic<jack_nframes_t> changed_sample_rate{0U};
};

int process_callback(const jack_nframes_t frames, void* argument) noexcept {
    auto& session = *static_cast<Session*>(argument);
    std::array<const float*, 2U> input_planes{};
    std::array<float*, 2U> output_planes{};
    for (unsigned channel = 0U; channel < session.channels; ++channel) {
        input_planes[channel] = static_cast<const float*>(
            jack_port_get_buffer(session.input_ports[channel], frames));
        output_planes[channel] = static_cast<float*>(
            jack_port_get_buffer(session.output_ports[channel], frames));
    }

    if (session.reconfigure.load(std::memory_order_acquire) ||
        session.route_changed.load(std::memory_order_relaxed) ||
        !session.all_routes_connected.load(std::memory_order_relaxed) ||
        session.bridge == nullptr) {
        for (unsigned channel = 0U; channel < session.channels; ++channel) {
            if (output_planes[channel] != nullptr) {
                std::fill_n(output_planes[channel], frames, 0.0F);
            }
        }
        return 0;
    }

    session.bridge->process(input_planes, output_planes,
                            static_cast<std::uint32_t>(frames));
    if (session.bridge->callback_failed()) {
        session.reconfigure.store(true, std::memory_order_release);
    }
    return 0;
}

int buffer_size_callback(const jack_nframes_t frames, void* argument) noexcept {
    auto& session = *static_cast<Session*>(argument);
    session.changed_buffer_size.store(frames, std::memory_order_relaxed);
    session.reconfigure.store(true, std::memory_order_release);
    return 0;
}

int sample_rate_callback(const jack_nframes_t rate, void* argument) noexcept {
    auto& session = *static_cast<Session*>(argument);
    session.changed_sample_rate.store(rate, std::memory_order_relaxed);
    session.reconfigure.store(true, std::memory_order_release);
    return 0;
}

int xrun_callback(void* argument) noexcept {
    auto& session = *static_cast<Session*>(argument);
    session.xruns.fetch_add(1U, std::memory_order_relaxed);
    return 0;
}

void port_connect_callback(jack_port_id_t, jack_port_id_t, int,
                           void* argument) noexcept {
    auto& session = *static_cast<Session*>(argument);
    session.route_changed.store(true, std::memory_order_relaxed);
}

void shutdown_callback(void* argument) noexcept {
    auto& session = *static_cast<Session*>(argument);
    session.server_shutdown.store(true, std::memory_order_release);
    session.reconfigure.store(true, std::memory_order_release);
}

bool external_port_valid(jack_client_t* client, const std::string& name,
                         const bool expected_output, std::string& reason) {
    if (name.empty()) return false;
    auto* port = jack_port_by_name(client, name.c_str());
    if (port == nullptr) {
        reason = "port not present: " + name;
        return false;
    }
    const auto flags = jack_port_flags(port);
    const auto* type = jack_port_type(port);
    if (type == nullptr || std::string_view(type) != JACK_DEFAULT_AUDIO_TYPE) {
        reason = "port is not JACK float audio: " + name;
        return false;
    }
    const bool has_expected_direction = expected_output
        ? (flags & JackPortIsOutput) != 0U
        : (flags & JackPortIsInput) != 0U;
    if (!has_expected_direction) {
        reason = "port has the wrong direction: " + name;
        return false;
    }
    return true;
}

void try_connect_targets(Session& session) {
    const auto now = std::chrono::steady_clock::now();
    if ((session.auto_capture || session.auto_playback) &&
        now - session.last_auto_route_scan >= std::chrono::seconds(1)) {
        if (session.auto_capture) {
            const auto discovered = collect_physical_ports(
                session.client, JackPortIsOutput | JackPortIsPhysical,
                session.channels);
            for (unsigned channel = 0U; channel < session.channels; ++channel) {
                const bool current_missing =
                    session.capture_targets[channel].empty() ||
                    jack_port_by_name(session.client,
                                      session.capture_targets[channel].c_str()) == nullptr;
                if (current_missing) {
                    session.capture_targets[channel] = channel < discovered.size()
                        ? discovered[channel] : std::string{};
                }
            }
        }
        if (session.auto_playback) {
            const auto discovered = collect_physical_ports(
                session.client, JackPortIsInput | JackPortIsPhysical,
                session.channels);
            for (unsigned channel = 0U; channel < session.channels; ++channel) {
                const bool current_missing =
                    session.playback_targets[channel].empty() ||
                    jack_port_by_name(session.client,
                                      session.playback_targets[channel].c_str()) == nullptr;
                if (current_missing) {
                    session.playback_targets[channel] = channel < discovered.size()
                        ? discovered[channel] : std::string{};
                }
            }
        }
        session.last_auto_route_scan = now;
    }

    for (unsigned channel = 0U; channel < session.channels; ++channel) {
        const auto connect_one = [&](const std::string& target,
                                     jack_port_t* own_port,
                                     const bool expected_output,
                                     std::string& last_wait) {
            if (target.empty() || own_port == nullptr ||
                jack_port_connected(own_port) > 0) {
                last_wait.clear();
                return;
            }
            std::string reason;
            if (!external_port_valid(session.client, target, expected_output,
                                     reason)) {
                if (reason != last_wait) {
                    std::cerr << "JACK route waiting: " << reason << '\n';
                    last_wait = std::move(reason);
                }
                return;
            }
            const auto* own_name = jack_port_name(own_port);
            const int result = expected_output
                ? jack_connect(session.client, target.c_str(), own_name)
                : jack_connect(session.client, own_name, target.c_str());
            if (result == 0) {
                std::cout << "Connected " << (expected_output ? "capture " : "playback ")
                          << target << " to " << own_name << '\n';
                last_wait.clear();
            } else {
                const auto reason_text = "connection rejected: " + target;
                if (reason_text != last_wait) {
                    std::cerr << "JACK route waiting: " << reason_text << '\n';
                    last_wait = reason_text;
                }
            }
        };
        connect_one(session.capture_targets[channel],
                    session.input_ports[channel], true,
                    session.last_capture_wait[channel]);
        connect_one(session.playback_targets[channel],
                    session.output_ports[channel], false,
                    session.last_playback_wait[channel]);
    }

    bool connected = true;
    for (unsigned channel = 0U; channel < session.channels; ++channel) {
        connected = connected && session.input_ports[channel] != nullptr &&
                    session.output_ports[channel] != nullptr &&
                    jack_port_connected(session.input_ports[channel]) > 0 &&
                    jack_port_connected(session.output_ports[channel]) > 0;
    }
    const bool was_connected = session.all_routes_connected.exchange(
        connected, std::memory_order_relaxed);
    if (!session.route_status_initialized || connected != was_connected) {
        if (connected) {
            std::cout << "JACK routes connected; processing enabled.\n";
        } else if (session.route_status_initialized) {
            std::cout << "JACK route lost; output muted until routes recover.\n";
        } else {
            std::cout << "JACK routing pending; connect each Multifx input and output port.\n";
        }
        session.route_status_initialized = true;
    }
}

enum class SessionResult {
    reconnect,
    reconfigure,
    failed,
    stopped,
};

SessionResult run_session(const Options& options, bool& open_failure_reported,
                          std::size_t& preferred_capacity_frames) {
    jack_status_t status = static_cast<jack_status_t>(0);
    jack_client_t* client = jack_client_open(
        options.client_name.c_str(), JackNoStartServer, &status);
    if (client == nullptr) {
        if (!open_failure_reported) {
            std::cerr << "JACK server unavailable (status 0x" << std::hex
                      << static_cast<unsigned>(status) << std::dec
                      << "); retrying without starting a server.\n";
            open_failure_reported = true;
        }
        return SessionResult::reconnect;
    }
    open_failure_reported = false;

    if (options.list_ports) {
        print_server_ports(client);
        jack_client_close(client);
        return SessionResult::stopped;
    }

    Session session;
    session.client = client;
    session.channels = options.channels;
    session.bridge = std::make_unique<LinuxJackAudioBridge>();
    const auto sample_rate = jack_get_sample_rate(client);
    const auto quantum = jack_get_buffer_size(client);
    const auto capacity = std::max<std::size_t>(
        std::max<std::size_t>(quantum, 128U), preferred_capacity_frames);
    if (capacity > LinuxJackAudioBridge::kMaximumCallbackFrames ||
        !session.bridge->prepare(options.effect, sample_rate,
                                 static_cast<std::uint16_t>(options.channels),
                                 capacity)) {
        std::cerr << "Could not prepare effect " << wasapi_live_effect_id(options.effect)
                  << " for JACK at " << sample_rate << " Hz / quantum "
                  << quantum << ". The effect may need additional configuration, "
                     "or its supported rate/channel range may not match.\n";
        jack_client_close(client);
        return SessionResult::failed;
    }

    for (unsigned channel = 0U; channel < options.channels; ++channel) {
        const auto suffix = std::to_string(channel + 1U);
        session.input_ports[channel] = jack_port_register(
            client, ("input_" + suffix).c_str(), JACK_DEFAULT_AUDIO_TYPE,
            JackPortIsInput, 0UL);
        session.output_ports[channel] = jack_port_register(
            client, ("output_" + suffix).c_str(), JACK_DEFAULT_AUDIO_TYPE,
            JackPortIsOutput, 0UL);
        if (session.input_ports[channel] == nullptr ||
            session.output_ports[channel] == nullptr) {
            std::cerr << "Could not register JACK audio ports.\n";
            jack_client_close(client);
            return SessionResult::failed;
        }
    }

    auto capture_targets = options.capture_ports;
    auto playback_targets = options.playback_ports;
    session.auto_capture = !options.manual_routing && capture_targets.empty();
    session.auto_playback = !options.manual_routing && playback_targets.empty();
    if (session.auto_capture) {
        capture_targets = collect_physical_ports(
            client, JackPortIsOutput | JackPortIsPhysical, options.channels);
    }
    if (session.auto_playback) {
        playback_targets = collect_physical_ports(
            client, JackPortIsInput | JackPortIsPhysical, options.channels);
    }
    for (unsigned channel = 0U; channel < options.channels; ++channel) {
        if (channel < capture_targets.size()) {
            session.capture_targets[channel] = capture_targets[channel];
        }
        if (channel < playback_targets.size()) {
            session.playback_targets[channel] = playback_targets[channel];
        }
    }

    const bool callbacks_ready =
        jack_set_process_callback(client, process_callback, &session) == 0 &&
        jack_set_buffer_size_callback(client, buffer_size_callback, &session) == 0 &&
        jack_set_sample_rate_callback(client, sample_rate_callback, &session) == 0 &&
        jack_set_xrun_callback(client, xrun_callback, &session) == 0 &&
        jack_set_port_connect_callback(client, port_connect_callback, &session) == 0;
    if (!callbacks_ready) {
        std::cerr << "Could not register required JACK callbacks.\n";
        jack_client_close(client);
        return SessionResult::failed;
    }
    jack_on_shutdown(client, shutdown_callback, &session);

    if (jack_activate(client) != 0) {
        std::cerr << "Could not activate the JACK client.\n";
        jack_client_close(client);
        return SessionResult::reconnect;
    }

    std::cout << "JACK host active: client=" << jack_get_client_name(client)
              << " effect=" << wasapi_live_effect_id(options.effect)
              << " rate=" << sample_rate << " Hz quantum=" << quantum
              << " frames channels=" << options.channels
              << " (processor chunks <= 128 frames)\n"
              << "Float32 workspace=" << session.bridge->workspace_bytes()
              << " B; processor object="
              << session.bridge->processor_object_bytes() << " B; ";
    std::size_t selected_effect_state_bytes = 0U;
    if (session.bridge->selected_effect_state_bytes(
            selected_effect_state_bytes)) {
        std::cout << "selected effect dynamic state="
                  << selected_effect_state_bytes << " B\n";
    } else {
        std::cout << "selected effect dynamic state is not exposed by the processor API\n";
    }
    for (unsigned channel = 0U; channel < options.channels; ++channel) {
        std::cout << "Ports: " << jack_port_name(session.input_ports[channel])
                  << " -> " << jack_port_name(session.output_ports[channel])
                  << '\n';
    }

    unsigned last_xruns = 0U;
    auto last_xrun_report = std::chrono::steady_clock::now();
    while (stop_requested == 0 &&
           !session.server_shutdown.load(std::memory_order_acquire) &&
           !session.reconfigure.load(std::memory_order_acquire)) {
        try_connect_targets(session);
        session.route_changed.store(false, std::memory_order_relaxed);

        const auto now = std::chrono::steady_clock::now();
        if (now - last_xrun_report >= std::chrono::seconds(1)) {
            const auto xruns = session.xruns.load(std::memory_order_relaxed);
            if (xruns != last_xruns) {
                std::cout << "JACK xruns since startup: " << xruns << '\n';
                last_xruns = xruns;
            }
            last_xrun_report = now;
        }
        const auto requested = session.bridge->requested_capacity_frames();
        if (requested > session.bridge->capacity_frames()) {
            std::cerr << "JACK callback block grew to " << requested
                      << " frames; pausing audio and rebuilding the workspace.\n";
            session.changed_buffer_size.store(requested,
                                              std::memory_order_relaxed);
            session.reconfigure.store(true, std::memory_order_release);
            break;
        }
        if (session.bridge->callback_failed()) {
            std::cerr << "JACK DSP callback reported an invalid processor block.\n";
            session.reconfigure.store(true, std::memory_order_release);
            break;
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(250));
    }

    const bool server_shutdown =
        session.server_shutdown.load(std::memory_order_acquire);
    const bool reconfigure =
        session.reconfigure.load(std::memory_order_acquire);
    const auto changed_rate =
        session.changed_sample_rate.load(std::memory_order_relaxed);
    const auto changed_quantum =
        session.changed_buffer_size.load(std::memory_order_relaxed);
    const auto requested_capacity = session.bridge->requested_capacity_frames();
    const bool callback_failed = session.bridge->callback_failed();

    if (server_shutdown) {
        std::cerr << "JACK server stopped; waiting to reconnect.\n";
    } else if (changed_rate != 0U) {
        std::cout << "JACK sample rate changed to " << changed_rate
                  << " Hz; rebuilding the DSP off the callback.\n";
    } else if (changed_quantum != 0U) {
        std::cout << "JACK quantum changed to " << changed_quantum
                  << " frames; rebuilding the audio workspace off the callback.\n";
    }
    jack_deactivate(client);
    jack_client_close(client);

    if (stop_requested != 0) return SessionResult::stopped;
    if (changed_quantum > LinuxJackAudioBridge::kMaximumCallbackFrames) {
        std::cerr << "JACK quantum exceeds the bounded host limit of "
                  << LinuxJackAudioBridge::kMaximumCallbackFrames << " frames.\n";
        return SessionResult::failed;
    }
    if (callback_failed) return SessionResult::failed;
    if (changed_quantum != 0U) {
        preferred_capacity_frames = changed_quantum;
    } else if (requested_capacity != 0U) {
        preferred_capacity_frames = requested_capacity;
    } else if (server_shutdown || changed_rate != 0U) {
        preferred_capacity_frames = 0U;
    }
    if (server_shutdown || reconfigure) return SessionResult::reconfigure;
    return SessionResult::reconnect;
}

} // namespace

int main(int argc, char** argv) {
    Options options;
    std::string error;
    if (!parse_options(argc, argv, options, error)) {
        std::cerr << "Invalid options: " << error << '\n';
        print_usage(argv[0]);
        return 2;
    }
    if (options.list_effects) {
        print_effects();
        return 0;
    }

    std::signal(SIGINT, signal_stop);
    std::signal(SIGTERM, signal_stop);
    bool open_failure_reported = false;
    std::size_t preferred_capacity_frames = 0U;
    while (stop_requested == 0) {
        const auto result = run_session(options, open_failure_reported,
                                        preferred_capacity_frames);
        if (result == SessionResult::stopped) return 0;
        if (result == SessionResult::failed) return 1;
        std::this_thread::sleep_for(std::chrono::milliseconds(250));
    }
    return 0;
}
