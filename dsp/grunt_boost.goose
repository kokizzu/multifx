// Project-authored Grunt-inspired boost kernel. Fender documents a single-knob
// boost, low-end tightening, and up to +20 dB, but not this filter topology,
// cutoff, coefficient curve, smoothing time, or numeric gain law. The C++ host
// supplies sanitized targets and owns all fixed-size state. This function is
// allocation-free and uses one ABI call per audio block.

const FLOAT_MAX: f32 = 3.4028234663852886e38;

fn is_finite(value: f32) -> bool {
    return value == value && value <= FLOAT_MAX && value >= -FLOAT_MAX;
}

export "tfx_grunt_boost_process" fn grunt_boost_process(
    interleaved: f32[:], channels: i32,
    target_gain: f32, gain_step: f32,
    target_alpha: f32, alpha_step: f32,
    control_state: f32[:], previous_input: f32[:],
    previous_output: f32[:]) -> i32 {
    if channels < 1 || channels > 2 { return 1; }
    if control_state.len < 3 || previous_input.len < channels ||
       previous_output.len < channels { return 2; }
    if !is_finite(target_gain) || target_gain < 1.0 || target_gain > 10.0 ||
       !is_finite(gain_step) || !is_finite(target_alpha) ||
       target_alpha < 0.0 || target_alpha > 1.0 ||
       !is_finite(alpha_step) { return 3; }

    var gain = control_state[0];
    if !is_finite(gain) || gain < 1.0 || gain > 10.0 {
        gain = target_gain;
    }
    var alpha = control_state[1];
    if !is_finite(alpha) || alpha < 0.0 || alpha > 1.0 {
        alpha = target_alpha;
    }
    var remaining = control_state[2];
    if !is_finite(remaining) || remaining < 0.0 || remaining > 1000000.0 {
        remaining = 0.0;
    }

    var offset: i64 = 0;
    while offset < interleaved.len {
        if remaining > 0.0 {
            gain += gain_step;
            alpha += alpha_step;
            remaining -= 1.0;
            if remaining <= 0.0 {
                gain = target_gain;
                alpha = target_alpha;
                remaining = 0.0;
            }
        }

        var channel: i32 = 0;
        while channel < channels && offset + channel < interleaved.len {
            let index = offset + channel;
            var sample = interleaved[index];
            let state_index = channel as i64;
            if !is_finite(sample) {
                interleaved[index] = 0.0;
                previous_input[state_index] = 0.0;
                previous_output[state_index] = 0.0;
            } else if alpha >= 1.0 {
                // Exact project default: no filter and no gain at 0 dB.
                previous_input[state_index] = sample;
                previous_output[state_index] = sample;
                interleaved[index] = sample * gain;
            } else {
                let prior_input = previous_input[state_index];
                let prior_output = previous_output[state_index];
                var filtered = alpha * (prior_output + sample - prior_input);
                if !is_finite(filtered) {
                    filtered = 0.0;
                    previous_input[state_index] = 0.0;
                    previous_output[state_index] = 0.0;
                } else {
                    previous_input[state_index] = sample;
                    previous_output[state_index] = filtered;
                }
                sample = filtered * gain;
                interleaved[index] = if is_finite(sample) { sample } else { 0.0 };
            }
            channel++;
        }
        offset += channels;
    }

    control_state[0] = gain;
    control_state[1] = alpha;
    control_state[2] = remaining;
    return 0;
}
