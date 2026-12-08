#include "tabletfx/audio/wasapi_live_host_options.hpp"

#include <cerrno>
#include <cmath>
#include <cstddef>
#include <cstdlib>

namespace tabletfx::audio {
namespace {

bool parse_boolean(std::string_view text, bool& value) noexcept {
    if (text == "on" || text == "active") {
        value = true;
        return true;
    }
    if (text == "off" || text == "bypassed") {
        value = false;
        return true;
    }
    return false;
}

bool parse_bypass(std::string_view text, bool& bypassed) noexcept {
    if (text == "bypassed") {
        bypassed = true;
        return true;
    }
    if (text == "active") {
        bypassed = false;
        return true;
    }
    return false;
}

bool parse_float(std::string_view text, float& value) {
    if (text.empty()) return false;
    const std::string terminated(text);
    char* end = nullptr;
    errno = 0;
    const float parsed = std::strtof(terminated.c_str(), &end);
    if (errno == ERANGE || end == terminated.c_str() || *end != '\0' ||
        static_cast<std::size_t>(end - terminated.c_str()) != terminated.size() ||
        !std::isfinite(parsed)) {
        return false;
    }
    value = parsed;
    return true;
}

bool parse_band_index(std::string_view text, std::size_t& index) noexcept {
    if (text.size() != 1U || text[0] < '1' || text[0] > '5') return false;
    index = static_cast<std::size_t>(text[0] - '1');
    return true;
}

bool parse_type(std::string_view text, XR1GlobalEQType& type) noexcept {
    if (text == "peak") type = XR1GlobalEQType::Peak;
    else if (text == "high-pass") type = XR1GlobalEQType::HighPass;
    else if (text == "low-pass") type = XR1GlobalEQType::LowPass;
    else if (text == "high-shelf") type = XR1GlobalEQType::HighShelf;
    else if (text == "low-shelf") type = XR1GlobalEQType::LowShelf;
    else return false;
    return true;
}

bool parse_assignment(std::string_view text,
                      XR1GlobalEQAssign& assignment) noexcept {
    if (text == "stereo") assignment = XR1GlobalEQAssign::Stereo;
    else if (text == "left") assignment = XR1GlobalEQAssign::Left;
    else if (text == "right") assignment = XR1GlobalEQAssign::Right;
    else return false;
    return true;
}

} // namespace

bool parse_wasapi_live_host_options(
    std::span<const std::string_view> arguments,
    WasapiLiveHostOptions& options,
    std::string& error) {
    WasapiLiveHostOptions parsed;
    bool master_bypass_explicit = false;
    bool has_active_band = false;
    bool arpeggiator_option_seen = false;

    for (std::size_t argument = 0U; argument < arguments.size();) {
        const std::string_view option = arguments[argument++];
        if (option == "--effect") {
            if (argument >= arguments.size() ||
                !parse_wasapi_live_effect_id(arguments[argument++],
                                             parsed.selected_effect)) {
                error = "--effect requires a supported effect ID";
                return false;
            }
            continue;
        }
        if (option == "--mono-guitar-synth-arpeggiator") {
            bool enabled = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], enabled)) {
                error = "--mono-guitar-synth-arpeggiator requires on or off";
                return false;
            }
            parsed.mono_guitar_synth.arpeggiator_enabled = enabled;
            arpeggiator_option_seen = true;
            continue;
        }
        if (option == "--output-eq-bypass") {
            bool bypassed = false;
            if (argument >= arguments.size() ||
                !parse_boolean(arguments[argument++], bypassed)) {
                error = "--output-eq-bypass requires on or off";
                return false;
            }
            parsed.output_eq.bypass = bypassed;
            master_bypass_explicit = true;
            continue;
        }
        if (option == "--output-eq-band") {
            if (arguments.size() - argument < 7U) {
                error = "--output-eq-band requires index, type, assignment, gain, frequency, Q, and bypass";
                return false;
            }

            std::size_t band_index = 0U;
            XR1GlobalEQBand band;
            const bool valid_index =
                parse_band_index(arguments[argument++], band_index);
            const bool valid_filter =
                parse_type(arguments[argument++], band.type);
            const bool valid_assignment_value =
                parse_assignment(arguments[argument++], band.assign);
            const bool valid_gain = parse_float(arguments[argument++], band.gain_db) &&
                band.gain_db >= XR1GlobalEQ::kMinimumGainDb &&
                band.gain_db <= XR1GlobalEQ::kMaximumGainDb;
            const bool valid_frequency =
                parse_float(arguments[argument++], band.frequency_hz) &&
                band.frequency_hz >= XR1GlobalEQ::kMinimumFrequencyHz &&
                band.frequency_hz <= XR1GlobalEQ::kMaximumFrequencyHz;
            const bool valid_q = parse_float(arguments[argument++], band.q) &&
                band.q >= XR1GlobalEQ::kMinimumQ &&
                band.q <= XR1GlobalEQ::kMaximumQ;
            const bool valid_bypass =
                parse_bypass(arguments[argument++], band.bypass);
            if (!valid_index || !valid_filter || !valid_assignment_value ||
                !valid_gain || !valid_frequency || !valid_q || !valid_bypass) {
                error = "invalid output EQ band; check index 1–5, type, assignment, and ranges";
                return false;
            }

            parsed.output_eq.bands[band_index] = band;
            has_active_band = has_active_band || !band.bypass;
            continue;
        }

        error = "unsupported option: " + std::string(option);
        return false;
    }

    if (has_active_band && !master_bypass_explicit) {
        parsed.output_eq.bypass = false;
    }
    if (arpeggiator_option_seen &&
        parsed.selected_effect != WasapiLiveEffectId::mono_guitar_synth) {
        error = "--mono-guitar-synth-arpeggiator requires --effect mono-guitar-synth";
        return false;
    }
    options = parsed;
    error.clear();
    return true;
}

} // namespace tabletfx::audio
