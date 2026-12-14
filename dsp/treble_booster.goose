// Project-authored reference kernel for the Treble Booster language benchmark.
// This code is compiled only by the opt-in benchmark target; production,
// browser/WASM, and Windows paths continue to use the C++ implementation.

const FLOAT_MAX: f32 = 3.4028234663852886e38;
const MIN_NORMAL: f32 = 1.17549435e-38;

fn is_finite(value: f32) -> bool {
    return value == value && value <= FLOAT_MAX && value >= -FLOAT_MAX;
}

export "tfx_treble_booster_process" fn treble_booster_process(
    interleaved: f32[:], channels: i32,
    target: f32[:], steps: f32[:], controls: f32[:],
    previous_input: f32[:], previous_output: f32[:]) -> i32 {
    if channels < 1 || channels > 2 { return 1; }
    if target.len < 4 || steps.len < 4 || controls.len < 5 ||
       previous_input.len < channels || previous_output.len < channels {
        return 2;
    }
    var i: i64 = 0;
    while i < 4 {
        if !is_finite(target[i]) || !is_finite(steps[i]) { return 3; }
        i++;
    }

    var offset: i64 = 0;
    while offset < interleaved.len {
        var remaining = controls[4];
        if !is_finite(remaining) || remaining < 0.0 || remaining > 1000000.0 {
            remaining = 0.0;
        }
        if remaining > 0.0 {
            i = 0;
            while i < 4 {
                controls[i] += steps[i];
                i++;
            }
            remaining -= 1.0;
            if remaining <= 0.0 {
                i = 0;
                while i < 4 {
                    controls[i] = target[i];
                    i++;
                }
                remaining = 0.0;
            }
        }
        controls[4] = remaining;

        var channel: i32 = 0;
        while channel < channels && offset + channel < interleaved.len {
            let index = offset + channel;
            let state_index = channel as i64;
            var sample = interleaved[index];
            if !is_finite(sample) {
                interleaved[index] = 0.0;
                previous_input[state_index] = 0.0;
                previous_output[state_index] = 0.0;
            } else {
                let input = if sample < MIN_NORMAL && sample > -MIN_NORMAL {
                    0.0
                } else {
                    sample
                };
                let filtered = controls[0] *
                    (previous_output[state_index] + input - previous_input[state_index]);
                if !is_finite(filtered) {
                    interleaved[index] = 0.0;
                    previous_input[state_index] = 0.0;
                    previous_output[state_index] = 0.0;
                } else {
                    let normal_filtered = if filtered < MIN_NORMAL &&
                                               filtered > -MIN_NORMAL {
                        0.0
                    } else {
                        filtered
                    };
                    previous_input[state_index] = input;
                    previous_output[state_index] = normal_filtered;
                    let wet = normal_filtered * controls[1];
                    let output = (input + (wet - input) * controls[3]) * controls[2];
                    if is_finite(output) {
                        sample = if output < MIN_NORMAL && output > -MIN_NORMAL {
                            0.0
                        } else {
                            output
                        };
                        interleaved[index] = sample;
                    } else {
                        interleaved[index] = 0.0;
                        previous_input[state_index] = 0.0;
                        previous_output[state_index] = 0.0;
                    }
                }
            }
            channel++;
        }
        offset += channels;
    }
    return 0;
}
