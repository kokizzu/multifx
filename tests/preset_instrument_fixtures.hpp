#pragma once

#include "tabletfx/audio/preset_document.hpp"

namespace tabletfx::audio::preset::fixtures {

inline Stage mono_guitar_synth_stage() {
    Stage synth;
    synth.id = "stage.mono-synth";
    synth.effect_id = "mono-guitar-synth";
    synth.effect_version = 1U;
    synth.enabled = true;
    synth.parameters = {
        Parameter{"waveform", ParameterType::choice, std::string("pwm")},
        Parameter{"mix", ParameterType::number, 0.4},
        Parameter{"level", ParameterType::number, 0.7},
        Parameter{"gate_threshold_db", ParameterType::number, -36.0},
        Parameter{"attack_ms", ParameterType::number, 3.0},
        Parameter{"release_ms", ParameterType::number, 210.0},
        Parameter{"portamento_ms", ParameterType::number, 24.0},
        Parameter{"arpeggiator_enabled", ParameterType::boolean, true},
        Parameter{"arpeggiator_steps", ParameterType::number, 5.0},
        Parameter{"arpeggiator_division", ParameterType::choice,
                  std::string("free")},
        Parameter{"arpeggiator_tempo_bpm", ParameterType::number, 300.0},
        Parameter{"arpeggiator_gate_percent", ParameterType::number, 55.0},
        Parameter{"arpeggiator_release_ms", ParameterType::number, 12.0},
        Parameter{"arpeggiator_free_step_ms", ParameterType::number, 700.0},
        Parameter{"arp_step_1_semitones", ParameterType::number, -3.0},
        Parameter{"arp_step_2_semitones", ParameterType::number, 5.0},
        Parameter{"arp_step_3_semitones", ParameterType::number, 11.0},
        Parameter{"arp_step_4_semitones", ParameterType::number, 12.0},
        Parameter{"arp_step_5_semitones", ParameterType::number, 0.0},
        Parameter{"arp_step_6_semitones", ParameterType::number, 0.0},
        Parameter{"arp_step_7_semitones", ParameterType::number, 0.0},
        Parameter{"arp_step_8_semitones", ParameterType::number, 0.0},
        Parameter{"arp_step_9_semitones", ParameterType::number, 0.0},
        Parameter{"arp_step_10_semitones", ParameterType::number, 0.0},
        Parameter{"arp_step_11_semitones", ParameterType::number, 0.0},
        Parameter{"arp_step_12_semitones", ParameterType::number, 0.0},
        Parameter{"arp_step_13_semitones", ParameterType::number, 0.0},
        Parameter{"arp_step_14_semitones", ParameterType::number, 0.0},
        Parameter{"arp_step_15_semitones", ParameterType::number, 0.0},
        Parameter{"arp_step_16_semitones", ParameterType::number, 24.0},
    };
    return synth;
}

inline Stage mono_guitar_synth_v3_stage() {
    Stage synth = mono_guitar_synth_stage();
    synth.effect_version = 3U;
    synth.parameters.front().value = std::string("fm-four-operator");
    synth.parameters.insert(synth.parameters.end(), {
        Parameter{"fm_algorithm", ParameterType::choice,
                  std::string("routing-1")},
        Parameter{"fm_index", ParameterType::number, 1.0},
        Parameter{"fm_op1_ratio", ParameterType::number, 1.0},
        Parameter{"fm_op2_ratio", ParameterType::number, 2.0},
        Parameter{"fm_op3_ratio", ParameterType::number, 3.0},
        Parameter{"fm_op4_ratio", ParameterType::number, 4.0},
        Parameter{"fm_op1_level", ParameterType::number, 1.0},
        Parameter{"fm_op2_level", ParameterType::number, 0.75},
        Parameter{"fm_op3_level", ParameterType::number, 0.5},
        Parameter{"fm_op4_level", ParameterType::number, 0.25},
        Parameter{"fm_op1_feedback", ParameterType::number, 0.0},
        Parameter{"fm_op2_feedback", ParameterType::number, 0.0},
        Parameter{"fm_op3_feedback", ParameterType::number, 0.0},
        Parameter{"fm_op4_feedback", ParameterType::number, 0.0},
    });
    return synth;
}

inline Stage bass_attack_softener_stage() {
    Stage result;
    result.id = "stage.bass-softener";
    result.effect_id = "bass-attack-softener";
    result.effect_version = 1U;
    result.enabled = false;
    result.parameters = {
        Parameter{"sensitivity", ParameterType::number, 1.5},
        Parameter{"softening", ParameterType::number, 0.45},
        Parameter{"tone_hz", ParameterType::number, 4500.0},
        Parameter{"mix", ParameterType::number, 0.5},
        Parameter{"level_db", ParameterType::number, 0.0},
        Parameter{"smoothing_ms", ParameterType::number, 10.0},
    };
    return result;
}

inline Stage pick_burst_stage() {
    Stage result;
    result.id = "stage.pick-burst";
    result.effect_id = "pick-burst";
    result.effect_version = 1U;
    result.enabled = false;
    result.parameters = {
        Parameter{"threshold_db", ParameterType::number, -24.0},
        Parameter{"decay_ms", ParameterType::number, 260.0},
        Parameter{"power", ParameterType::number, 0.35},
        Parameter{"tone_hz", ParameterType::number, 3000.0},
        Parameter{"mix", ParameterType::number, 0.2},
        Parameter{"level_db", ParameterType::number, -6.0},
    };
    return result;
}

} // namespace tabletfx::audio::preset::fixtures
