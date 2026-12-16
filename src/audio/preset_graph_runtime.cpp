#include "tabletfx/audio/preset_graph_runtime.hpp"

#include "tabletfx/effects.hpp"
#include "tabletfx/effects/clean_boost.hpp"
#include "tabletfx/effects/grunt_boost.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <exception>
#include <limits>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace tabletfx::audio {
namespace {

constexpr float kMinimumDelayMs = 1.0F;
constexpr float kMaximumDelayMs = 2000.0F;
constexpr float kMaximumFeedback = 0.95F;
constexpr std::size_t kMaximumBlockFrames = 8192U;

bool read_number(const preset::Parameter& parameter, double& value) noexcept {
    if (parameter.type != preset::ParameterType::number) return false;
    const auto* number = std::get_if<double>(&parameter.value);
    if (number == nullptr) return false;
    value = *number;
    return std::isfinite(value);
}

bool parameter_value(const preset::Stage& stage, std::string_view key,
                     double default_value, double minimum, double maximum,
                     float& result, std::string& error) {
    result = static_cast<float>(default_value);
    for (const auto& parameter : stage.parameters) {
        if (parameter.id != key) continue;
        double value = 0.0;
        if (!read_number(parameter, value) || value < minimum || value > maximum) {
            error = "parameter '" + parameter.id + "' is not a supported finite value";
            return false;
        }
        result = static_cast<float>(value);
        return true;
    }
    return true;
}

bool only_parameters(const preset::Stage& stage,
                     std::span<const std::string_view> allowed,
                     std::string& error) {
    for (const auto& parameter : stage.parameters) {
        if (std::find(allowed.begin(), allowed.end(), parameter.id) == allowed.end()) {
            error = "unsupported parameter '" + parameter.id +
                    "' on effect '" + stage.effect_id + "'";
            return false;
        }
    }
    return true;
}

bool resolve_scene(const preset::PresetDocument& document,
                   std::string_view scene_id,
                   std::vector<preset::Stage>& stages,
                   std::string& error) {
    stages = document.stages;
    if (scene_id.empty()) return true;
    const auto scene = std::find_if(
        document.scenes.begin(), document.scenes.end(),
        [scene_id](const preset::Scene& item) { return item.id == scene_id; });
    if (scene == document.scenes.end()) {
        error = "requested preset scene does not exist";
        return false;
    }
    for (const auto& override_value : scene->overrides) {
        const auto stage = std::find_if(
            stages.begin(), stages.end(), [&override_value](const preset::Stage& item) {
                return item.id == override_value.stage_id;
            });
        if (stage == stages.end()) {
            error = "scene refers to a stage that is not in the preset";
            return false;
        }
        if (override_value.enabled.has_value()) {
            stage->enabled = *override_value.enabled;
        }
        for (const auto& parameter_override : override_value.parameters) {
            const auto parameter = std::find_if(
                stage->parameters.begin(), stage->parameters.end(),
                [&parameter_override](const preset::Parameter& item) {
                    return item.id == parameter_override.id;
                });
            if (parameter == stage->parameters.end()) {
                error = "scene parameter does not exist on its preset stage";
                return false;
            }
            *parameter = parameter_override;
        }
    }
    return true;
}

} // namespace

struct PresetGraphRuntime::Impl final {
    struct Graph final {
        std::string preset_id;
        std::string scene_id;
        std::size_t enabled_delay_tail_lead_frames = 0U;
        std::array<std::unique_ptr<Effect>, preset::kMaxStages> effects{};
        RealtimeEffectChain chain;

        [[nodiscard]] std::size_t memory_bytes() const noexcept {
            return sizeof(*this) + chain.processor_bytes() +
                   preset_id.capacity() + scene_id.capacity();
        }
    };

    float sample_rate_hz = 0.0F;
    std::uint16_t channels = 0U;
    std::size_t max_block_frames = 0U;
    std::vector<float> active_audio;
    std::vector<float> active_dry_scratch;
    std::vector<float> replacement_dry_scratch;
    std::unique_ptr<Graph> active;
    std::unique_ptr<Graph> pending;
    RealtimeEffectGraphSwitcher switcher;
    bool configured = false;

    [[nodiscard]] std::unique_ptr<Graph> build(
        const preset::PresetDocument& document, std::string_view scene_id,
        std::string& error) const {
        if (!preset::validate(document, error)) return nullptr;
        if (document.routing.input_layout != document.routing.output_layout) {
            error = "preset runtime requires matching input and output layouts";
            return nullptr;
        }
        const preset::ChannelLayout configured_layout = channels == 1U
            ? preset::ChannelLayout::mono : preset::ChannelLayout::stereo;
        if (document.routing.input_layout != configured_layout) {
            error = "preset routing does not match the configured host channels";
            return nullptr;
        }
        if (!document.assets.empty() || !document.controllers.empty()) {
            error = "preset assets and controller assignments are not supported yet";
            return nullptr;
        }
        if (document.tempo.sync ||
            document.quality.profile != preset::QualityProfile::balanced ||
            document.quality.oversampling != 1U) {
            error = "preset tempo sync or quality profile is not supported yet";
            return nullptr;
        }

        std::vector<preset::Stage> stages;
        if (!resolve_scene(document, scene_id, stages, error)) return nullptr;
        if (!switcher.atomics_lock_free()) {
            error = "preset graph handoff atomics are not lock-free on this target";
            return nullptr;
        }

        auto graph = std::make_unique<Graph>();
        graph->preset_id = document.id;
        graph->scene_id = std::string(scene_id);
        if (!graph->chain.configure_lfo1(sample_rate_hz)) {
            error = "could not configure the preset graph modulation clock";
            return nullptr;
        }

        constexpr std::array<std::string_view, 1> clean_boost_parameters{
            "gain_db"};
        constexpr std::array<std::string_view, 1> grunt_boost_parameters{
            "gain_db"};
        constexpr std::array<std::string_view, 3> delay_parameters{
            "time_ms", "feedback", "mix"};
        for (std::size_t index = 0U; index < stages.size(); ++index) {
            const auto& stage = stages[index];
            if (stage.effect_version != 1U) {
                error = "unsupported effect version for '" + stage.effect_id + "'";
                return nullptr;
            }
            std::unique_ptr<Effect> effect;
            if (stage.effect_id == "clean-boost") {
                if (!only_parameters(stage, clean_boost_parameters, error)) return nullptr;
                float gain_db = 0.0F;
                if (!parameter_value(stage, "gain_db", 0.0, 0.0, 24.0,
                                    gain_db, error)) return nullptr;
                effect = std::make_unique<CleanBoost>(gain_db, sample_rate_hz);
            } else if (stage.effect_id == GruntBoost::kStableId) {
                if (!only_parameters(stage, grunt_boost_parameters, error)) {
                    return nullptr;
                }
                float gain_db = 0.0F;
                if (!parameter_value(stage, "gain_db", 0.0, 0.0, 20.0,
                                     gain_db, error)) return nullptr;
                effect = std::make_unique<GruntBoost>(
                    sample_rate_hz, GruntBoostParameters{gain_db});
            } else if (stage.effect_id == "delay") {
                if (!only_parameters(stage, delay_parameters, error)) return nullptr;
                float time_ms = 350.0F;
                float feedback = 0.25F;
                float mix = 0.25F;
                if (!parameter_value(stage, "time_ms", 350.0,
                                    kMinimumDelayMs, kMaximumDelayMs,
                                    time_ms, error) ||
                    !parameter_value(stage, "feedback", 0.25, 0.0,
                                    kMaximumFeedback, feedback, error) ||
                    !parameter_value(stage, "mix", 0.25, 0.0, 1.0,
                                    mix, error)) return nullptr;
                if (stage.enabled) {
                    const double delay_frames = std::ceil(
                        static_cast<double>(sample_rate_hz) *
                        static_cast<double>(time_ms) / 1000.0);
                    if (!std::isfinite(delay_frames) || delay_frames < 1.0 ||
                        delay_frames > static_cast<double>(
                            std::numeric_limits<std::size_t>::max() -
                            graph->enabled_delay_tail_lead_frames)) {
                        error = "enabled delay tail exceeds the supported frame bound";
                        return nullptr;
                    }
                    graph->enabled_delay_tail_lead_frames +=
                        static_cast<std::size_t>(delay_frames);
                }
                // The ring only reserves the saved delay time. A later longer
                // time setting prepares a new graph off callback, avoiding a
                // fixed two-second allocation for short-delay presets.
                effect = std::make_unique<Delay>(
                    sample_rate_hz, channels, time_ms, time_ms, feedback, mix);
            } else {
                error = "unsupported preset effect '" + stage.effect_id + "'";
                return nullptr;
            }
            if (!graph->chain.add(*effect, stage.enabled)) {
                error = "preset exceeds the supported real-time stage capacity";
                return nullptr;
            }
            graph->effects[index] = std::move(effect);
        }
        return graph;
    }

    [[nodiscard]] std::size_t memory_bytes() const noexcept {
        std::size_t bytes = sizeof(*this) +
            (active_audio.capacity() + active_dry_scratch.capacity() +
             replacement_dry_scratch.capacity()) * sizeof(float);
        if (active != nullptr) bytes += active->memory_bytes();
        if (pending != nullptr) bytes += pending->memory_bytes();
        return bytes;
    }
};

PresetGraphRuntime::PresetGraphRuntime() = default;
PresetGraphRuntime::~PresetGraphRuntime() = default;

bool PresetGraphRuntime::configure(float sample_rate_hz,
                                   std::uint16_t channels,
                                   std::size_t max_block_frames,
                                   std::string& error) {
    if (impl_ != nullptr && (impl_->active != nullptr || impl_->pending != nullptr)) {
        error = "cannot reconfigure a preset graph runtime after loading";
        return false;
    }
    if (!std::isfinite(sample_rate_hz) || sample_rate_hz < 8000.0F ||
        sample_rate_hz > 192000.0F || (channels != 1U && channels != 2U) ||
        max_block_frames == 0U || max_block_frames > kMaximumBlockFrames ||
        max_block_frames > std::numeric_limits<std::size_t>::max() / channels) {
        error = "preset graph runtime requires 8–192 kHz, mono/stereo, and blocks up to 8192 frames";
        return false;
    }
    try {
        if (impl_ == nullptr) impl_ = std::make_unique<Impl>();
        const std::size_t samples = max_block_frames * channels;
        impl_->active_audio.assign(samples, 0.0F);
        impl_->active_dry_scratch.assign(samples, 0.0F);
        impl_->replacement_dry_scratch.assign(samples, 0.0F);
        impl_->sample_rate_hz = sample_rate_hz;
        impl_->channels = channels;
        impl_->max_block_frames = max_block_frames;
        impl_->configured = true;
        error.clear();
        return true;
    } catch (const std::exception& exception) {
        error = std::string("could not prepare preset graph workspaces: ") + exception.what();
        return false;
    }
}

bool PresetGraphRuntime::load_initial(const preset::PresetDocument& document,
                                     std::string_view scene_id,
                                     std::string& error) {
    if (impl_ == nullptr || !impl_->configured || impl_->active != nullptr) {
        error = "configure the runtime before loading exactly one initial preset";
        return false;
    }
    try {
        auto graph = impl_->build(document, scene_id, error);
        if (graph == nullptr) return false;
        if (!impl_->switcher.set_initial_graph(graph->chain)) {
            error = "the real-time preset graph switcher rejected its initial graph";
            return false;
        }
        impl_->active = std::move(graph);
        error.clear();
        return true;
    } catch (const std::exception& exception) {
        error = std::string("could not prepare initial preset graph: ") + exception.what();
        return false;
    }
}

bool PresetGraphRuntime::request(const preset::PresetDocument& document,
                                 std::string_view scene_id,
                                 GraphTailPolicy tail_policy,
                                 std::string& error) {
    if (impl_ == nullptr || !impl_->configured || impl_->active == nullptr ||
        impl_->pending != nullptr ||
        impl_->switcher.state() != RealtimeEffectGraphSwitcher::State::Idle) {
        error = "preset runtime is not ready to accept another graph";
        return false;
    }
    try {
        auto graph = impl_->build(document, scene_id, error);
        if (graph == nullptr) return false;
        if (tail_policy.mode == GraphTailPolicy::Mode::Drain) {
            const std::size_t delay_lead =
                impl_->active->enabled_delay_tail_lead_frames;
            const std::size_t ramp_frames =
                RealtimeEffectGraphSwitcher::kTailRampFrames;
            const std::size_t maximum =
                std::numeric_limits<std::size_t>::max();
            if (delay_lead > maximum - delay_lead) {
                error = "outgoing delay repeat window exceeds the supported frame bound";
                return false;
            }
            if (delay_lead > maximum - tail_policy.quiet_frames) {
                error = "outgoing delay quiet window exceeds the supported frame bound";
                return false;
            }
            const std::size_t quiet_after_echo = delay_lead +
                tail_policy.quiet_frames;
            if (delay_lead > maximum - quiet_after_echo ||
                delay_lead + quiet_after_echo > maximum - ramp_frames ||
                tail_policy.maximum_frames < delay_lead +
                    quiet_after_echo + ramp_frames) {
                error = "tail drain frame bound is too short for the outgoing delay repeats";
                return false;
            }
            tail_policy.quiet_frames += delay_lead;
        }
        if (!impl_->switcher.request_graph(graph->chain, tail_policy)) {
            error = "the real-time preset graph switcher rejected the prepared graph";
            return false;
        }
        impl_->pending = std::move(graph);
        error.clear();
        return true;
    } catch (const std::exception& exception) {
        error = std::string("could not prepare replacement preset graph: ") + exception.what();
        return false;
    }
}

bool PresetGraphRuntime::process(std::span<const float> input,
                                 std::span<float> output) noexcept {
    if (impl_ == nullptr || !impl_->configured ||
        impl_->switcher.current_graph() == nullptr ||
        input.empty() || input.size() != output.size() ||
        input.size() % impl_->channels != 0U ||
        input.size() > impl_->active_audio.size() ||
        input.size() / impl_->channels > impl_->max_block_frames) return false;
    return impl_->switcher.process(
        input, output, impl_->channels, impl_->active_audio,
        impl_->active_dry_scratch, impl_->replacement_dry_scratch);
}

bool PresetGraphRuntime::reclaim_retired() noexcept {
    if (impl_ == nullptr || impl_->active == nullptr || impl_->pending == nullptr) {
        return false;
    }
    RealtimeEffectChain* const retired = impl_->switcher.take_retired_graph();
    if (retired == nullptr) return false;
    if (retired != &impl_->active->chain) return false;
    impl_->active.swap(impl_->pending);
    impl_->pending.reset();
    return true;
}

RealtimeEffectGraphSwitcher::State PresetGraphRuntime::state() const noexcept {
    return impl_ == nullptr
        ? RealtimeEffectGraphSwitcher::State::Unconfigured
        : impl_->switcher.state();
}

std::string_view PresetGraphRuntime::active_preset_id() const noexcept {
    if (impl_ == nullptr) return {};
    const auto* const current = impl_->switcher.current_graph();
    if (impl_->pending != nullptr && current == &impl_->pending->chain) {
        return impl_->pending->preset_id;
    }
    return impl_->active == nullptr ? std::string_view{}
                                    : impl_->active->preset_id;
}

std::string_view PresetGraphRuntime::active_scene_id() const noexcept {
    if (impl_ == nullptr) return {};
    const auto* const current = impl_->switcher.current_graph();
    if (impl_->pending != nullptr && current == &impl_->pending->chain) {
        return impl_->pending->scene_id;
    }
    return impl_->active == nullptr ? std::string_view{}
                                    : impl_->active->scene_id;
}

std::size_t PresetGraphRuntime::active_graph_memory_bytes() const noexcept {
    if (impl_ == nullptr) return 0U;
    const auto* const current = impl_->switcher.current_graph();
    if (impl_->pending != nullptr && current == &impl_->pending->chain) {
        return impl_->pending->memory_bytes();
    }
    return impl_->active == nullptr ? 0U : impl_->active->memory_bytes();
}

std::size_t PresetGraphRuntime::pending_graph_memory_bytes() const noexcept {
    if (impl_ == nullptr || impl_->pending == nullptr) return 0U;
    const auto* const current = impl_->switcher.current_graph();
    if (current == &impl_->pending->chain) {
        return impl_->active == nullptr ? 0U : impl_->active->memory_bytes();
    }
    return impl_->pending->memory_bytes();
}

std::size_t PresetGraphRuntime::memory_bytes() const noexcept {
    return impl_ == nullptr ? sizeof(*this) : impl_->memory_bytes();
}

} // namespace tabletfx::audio
