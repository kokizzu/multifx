// Independent Goose reference kernel for the project-authored Dattorro-style
// reverb. Host code owns all slices and allocates the ring before entering the
// kernel. The exported C ABI has no runtime state and does not allocate.

extern fn expf(value: f32) -> f32;
extern fn powf(base: f32, exponent: f32) -> f32;
extern fn sinf(value: f32) -> f32;
extern fn ceil(value: f64) -> f64;
extern fn floor(value: f64) -> f64;

const REFERENCE_RATE: f32 = 29761.0;
const TWO_PI: f32 = 6.28318530718;
const MODULATION_HZ: f32 = 0.7;
const MODULATION_EXCURSION: f32 = 8.0;
const MAX_SAMPLE: f32 = 32.0;
const MAX_OUTPUT: f32 = 16.0;
const FLOAT_MAX: f32 = 3.4028234663852886e38;

const SAMPLE_RATE: i64 = 0;
const CHANNELS: i64 = 1;
const RING_LENGTH: i64 = 2;
const RAMP_REMAINING: i64 = 3;
const RAMP_TOTAL: i64 = 4;
const INPUT_COLOR_STATE: i64 = 5;
const LFO_LEFT: i64 = 6;
const LFO_RIGHT: i64 = 7;
const PREDELAY: i64 = 8;
const PREDELAY_TARGET: i64 = 9;
const PREDELAY_STEP: i64 = 10;
const INPUT_ALPHA: i64 = 11;
const INPUT_ALPHA_TARGET: i64 = 12;
const INPUT_ALPHA_STEP: i64 = 13;
const DAMPING_ALPHA: i64 = 14;
const DAMPING_ALPHA_TARGET: i64 = 15;
const DAMPING_ALPHA_STEP: i64 = 16;
const FEEDBACK_GAIN: i64 = 17;
const FEEDBACK_TARGET: i64 = 18;
const FEEDBACK_STEP: i64 = 19;
const MIX: i64 = 20;
const MIX_TARGET: i64 = 21;
const MIX_STEP: i64 = 22;
const MODE: i64 = 23;
const TIME_SECONDS: i64 = 24;
const PREDELAY_MS: i64 = 25;
const COLOR_PERCENT: i64 = 26;
const MIX_PERCENT: i64 = 27;
const DAMPING_STATE_LEFT: i64 = 28;
const DAMPING_STATE_RIGHT: i64 = 29;
const RETURN_LEFT: i64 = 30;
const RETURN_RIGHT: i64 = 31;
const LINE_BASE: i64 = 32;
const COEFFICIENT_BASE: i64 = 84;
const STATE_COUNT: i64 = 108;

fn line_state(line: i64) -> i64 {
    return LINE_BASE + line * 4;
}

fn coefficient_state(diffuser: i64) -> i64 {
    return COEFFICIENT_BASE + diffuser * 3;
}

fn is_finite(value: f32) -> bool {
    return value == value && value <= FLOAT_MAX && value >= -FLOAT_MAX;
}

fn bounded(value: f32, fallback: f32, low: f32, high: f32) -> f32 {
    if !is_finite(value) { return fallback; }
    if value < low { return low; }
    if value > high { return high; }
    return value;
}

fn safe_sample(value: f32, maximum: f32) -> f32 {
    if !is_finite(value) { return 0.0; }
    if value > maximum { return maximum; }
    if value < -maximum { return -maximum; }
    return value;
}

fn allocate_line(state: f32[:], line: i64, offset: i64,
                 reference_samples: f32, extra_samples: f32) -> i64 {
    let scale = state[SAMPLE_RATE] / REFERENCE_RATE;
    let base = reference_samples * scale;
    var safe_base = base;
    if safe_base < 1.0 { safe_base = 1.0; }
    var extent = (reference_samples + extra_samples) * scale;
    if extent < 1.0 { extent = 1.0; }
    let capacity = ceil(extent) as i64 + 2;
    let meta = line_state(line);
    state[meta] = offset;
    state[meta + 1] = capacity;
    state[meta + 2] = 0.0;
    state[meta + 3] = safe_base;
    return offset + capacity;
}

fn read_delay(ring: f32[:], state: f32[:], line: i64,
              delay_samples: f32) -> f32 {
    let meta = line_state(line);
    let offset = state[meta] as i64;
    let capacity = state[meta + 1] as i64;
    let write_index = state[meta + 2] as i64;
    let maximum_delay = (capacity - 2) as f32;
    var delay = delay_samples;
    if delay < 0.0 { delay = 0.0; }
    if delay > maximum_delay { delay = maximum_delay; }
    var position = write_index - delay;
    if position < 0.0 { position += capacity; }
    let first = floor(position) as i64;
    var second = first + 1;
    if second == capacity { second = 0; }
    let fraction = position - first;
    let a = ring[offset + first];
    let b = ring[offset + second];
    return a + (b - a) * fraction;
}

fn write_delay(ring: f32[:], state: f32[:], line: i64,
               sample: f32) {
    let meta = line_state(line);
    let offset = state[meta] as i64;
    let capacity = state[meta + 1] as i64;
    let write_index = state[meta + 2] as i64;
    ring[offset + write_index] = safe_sample(sample, MAX_SAMPLE);
    var next = write_index + 1;
    if next == capacity { next = 0; }
    state[meta + 2] = next;
}

fn process_diffuser(ring: f32[:], state: f32[:], line: i64,
                    diffuser: i64, input: f32,
                    delay_samples: f32) -> f32 {
    let coefficients = coefficient_state(diffuser);
    let coefficient = state[coefficients];
    let delayed = read_delay(ring, state, line, delay_samples);
    let output = safe_sample(delayed - coefficient * input, MAX_SAMPLE);
    write_delay(ring, state, line, input + coefficient * output);
    return output;
}

fn process_tank(ring: f32[:], state: f32[:], side: i64,
                input: f32, modulation_samples: f32) {
    var line_base: i64 = 5;
    var first_coefficient: i64 = 4;
    var second_coefficient: i64 = 5;
    var damping_state_index = DAMPING_STATE_LEFT;
    var return_index = RETURN_LEFT;
    if side == 1 {
        line_base = 9;
        first_coefficient = 6;
        second_coefficient = 7;
        damping_state_index = DAMPING_STATE_RIGHT;
        return_index = RETURN_RIGHT;
    }
    let first_line = line_base;
    let first_meta = line_state(first_line);
    let first_delay = state[first_meta + 3] + modulation_samples;
    let first = process_diffuser(ring, state, first_line,
                                 first_coefficient, input, first_delay);
    let long_line = line_base + 1;
    let long_meta = line_state(long_line);
    let long_delay = state[long_meta + 3];
    let delayed = read_delay(ring, state, long_line, long_delay);
    write_delay(ring, state, long_line, first);
    var damping_state = state[damping_state_index];
    damping_state += (1.0 - state[DAMPING_ALPHA]) *
        (delayed - damping_state);
    damping_state = safe_sample(damping_state, MAX_SAMPLE);
    state[damping_state_index] = damping_state;

    let second_line = line_base + 2;
    let second_meta = line_state(second_line);
    let second_delay = state[second_meta + 3];
    let second = process_diffuser(ring, state, second_line,
                                  second_coefficient, damping_state,
                                  second_delay);
    let output_line = line_base + 3;
    let output_meta = line_state(output_line);
    let output_delay = state[output_meta + 3];
    let returned = read_delay(ring, state, output_line, output_delay);
    write_delay(ring, state, output_line, second);
    state[return_index] = safe_sample(returned, MAX_SAMPLE);
}

fn tank_tap(ring: f32[:], state: f32[:], line: i64,
            reference_samples: f32) -> f32 {
    let delay = (reference_samples + 1.0) *
        state[SAMPLE_RATE] / REFERENCE_RATE;
    return read_delay(ring, state, line, delay);
}

fn mode_values(mode: i32, state: f32[:]) {
    var input_1: f32 = 0.58;
    var input_2: f32 = 0.45;
    var tank_1: f32 = 0.54;
    var tank_2: f32 = 0.38;
    var input_scale: f32 = 0.78;
    var tank_scale: f32 = 0.65;
    if mode == 1 {
        input_1 = 0.75;
        input_2 = 0.625;
        tank_1 = 0.70;
        tank_2 = 0.50;
        input_scale = 1.0;
        tank_scale = 0.90;
    } else if mode == 2 {
        input_1 = 0.82;
        input_2 = 0.68;
        tank_1 = 0.78;
        tank_2 = 0.62;
        input_scale = 0.86;
        tank_scale = 0.74;
    }

    let ramp_float = state[SAMPLE_RATE] * 0.020;
    var ramp = floor(ramp_float as f64 + 0.5) as i64;
    if ramp < 1 { ramp = 1; }
    state[RAMP_TOTAL] = ramp;
    state[RAMP_REMAINING] = ramp;
    let ramp_denominator = ramp as f32;

    var diffuser = 0;
    while diffuser < 4 {
        let coefficients = coefficient_state(diffuser);
        var target = input_1;
        if diffuser >= 2 { target = input_2; }
        state[coefficients + 1] = target;
        state[coefficients + 2] =
            (target - state[coefficients]) / ramp_denominator;
        diffuser++;
    }
    let first_coeff = coefficient_state(4);
    let second_coeff = coefficient_state(5);
    let third_coeff = coefficient_state(6);
    let fourth_coeff = coefficient_state(7);
    state[first_coeff + 1] = tank_1;
    state[first_coeff + 2] =
        (tank_1 - state[first_coeff]) / ramp_denominator;
    state[third_coeff + 1] = tank_1;
    state[third_coeff + 2] =
        (tank_1 - state[third_coeff]) / ramp_denominator;
    state[second_coeff + 1] = tank_2;
    state[second_coeff + 2] =
        (tank_2 - state[second_coeff]) / ramp_denominator;
    state[fourth_coeff + 1] = tank_2;
    state[fourth_coeff + 2] =
        (tank_2 - state[fourth_coeff]) / ramp_denominator;
    state[MODE] = mode;
}

fn set_parameters(state: f32[:], mode_input: i32, time_input: f32,
                  predelay_input: f32, color_input: f32, mix_input: f32,
                  initialize: i32) -> i32 {
    if state.len < STATE_COUNT { return 1; }
    var mode = mode_input;
    if mode < 0 || mode > 2 { mode = 0; }
    let time = bounded(time_input, 1.5, 0.2, 10.0);
    let predelay = bounded(predelay_input, 12.0, 0.0, 100.0);
    let color = bounded(color_input, 40.0, 0.0, 100.0);
    let mix_percent = bounded(mix_input, 15.0, 0.0, 100.0);
    mode_values(mode, state);

    let base_cutoff = 700.0 + color * 173.0;
    var input_scale: f32 = 0.78;
    var tank_scale: f32 = 0.65;
    if mode == 1 {
        input_scale = 1.0;
        tank_scale = 0.90;
    } else if mode == 2 {
        input_scale = 0.86;
        tank_scale = 0.74;
    }
    let sample_rate = state[SAMPLE_RATE];
    var input_cutoff = base_cutoff * input_scale;
    var tank_cutoff = base_cutoff * tank_scale;
    let maximum_cutoff = sample_rate * 0.45;
    if input_cutoff < 20.0 { input_cutoff = 20.0; }
    if tank_cutoff < 20.0 { tank_cutoff = 20.0; }
    if input_cutoff > maximum_cutoff { input_cutoff = maximum_cutoff; }
    if tank_cutoff > maximum_cutoff { tank_cutoff = maximum_cutoff; }
    let input_alpha_target = expf(-TWO_PI * input_cutoff / sample_rate);
    let damping_alpha_target = expf(-TWO_PI * tank_cutoff / sample_rate);
    let ramp = state[RAMP_TOTAL];
    state[INPUT_ALPHA_TARGET] = input_alpha_target;
    state[INPUT_ALPHA_STEP] =
        (input_alpha_target - state[INPUT_ALPHA]) / ramp;
    state[DAMPING_ALPHA_TARGET] = damping_alpha_target;
    state[DAMPING_ALPHA_STEP] =
        (damping_alpha_target - state[DAMPING_ALPHA]) / ramp;

    let predelay_samples = predelay * sample_rate / 1000.0;
    let predelay_meta = line_state(0);
    let maximum_predelay = state[predelay_meta + 1] - 2.0;
    var bounded_predelay = predelay_samples;
    if bounded_predelay > maximum_predelay { bounded_predelay = maximum_predelay; }
    state[PREDELAY_TARGET] = bounded_predelay;
    state[PREDELAY_STEP] =
        (bounded_predelay - state[PREDELAY]) / ramp;
    state[MIX_TARGET] = mix_percent / 100.0;
    state[MIX_STEP] = (state[MIX_TARGET] - state[MIX]) / ramp;

    let left_first = state[line_state(5) + 3];
    let left_long = state[line_state(6) + 3];
    let left_second = state[line_state(7) + 3];
    let left_output = state[line_state(8) + 3];
    let right_first = state[line_state(9) + 3];
    let right_long = state[line_state(10) + 3];
    let right_second = state[line_state(11) + 3];
    let right_output = state[line_state(12) + 3];
    let left_loop = (left_first + left_long + left_second + left_output) /
        sample_rate;
    let right_loop = (right_first + right_long + right_second + right_output) /
        sample_rate;
    var effective_time = time;
    if mode == 2 { effective_time *= 1.2; }
    let feedback_target = powf(0.001, 0.5 * (left_loop + right_loop) / effective_time);
    state[FEEDBACK_TARGET] = feedback_target;
    state[FEEDBACK_STEP] =
        (feedback_target - state[FEEDBACK_GAIN]) / ramp;
    state[TIME_SECONDS] = time;
    state[PREDELAY_MS] = predelay;
    state[COLOR_PERCENT] = color;
    state[MIX_PERCENT] = mix_percent;

    if initialize != 0 {
        var coefficient_index = 0;
        while coefficient_index < 8 {
            let coefficients = coefficient_state(coefficient_index);
            state[coefficients] = state[coefficients + 1];
            state[coefficients + 2] = 0.0;
            coefficient_index++;
        }
        state[INPUT_ALPHA] = input_alpha_target;
        state[DAMPING_ALPHA] = damping_alpha_target;
        state[PREDELAY] = bounded_predelay;
        state[MIX] = state[MIX_TARGET];
        state[FEEDBACK_GAIN] = feedback_target;
        state[INPUT_ALPHA_STEP] = 0.0;
        state[DAMPING_ALPHA_STEP] = 0.0;
        state[PREDELAY_STEP] = 0.0;
        state[MIX_STEP] = 0.0;
        state[FEEDBACK_STEP] = 0.0;
        state[RAMP_REMAINING] = 0.0;
    }
    return 0;
}

export "tfx_dattorro_reverb_init" fn dattorro_reverb_init(
    ring: f32[:], state: f32[:], sample_rate: f32, channels: i32,
    mode: i32, time_seconds: f32, predelay_ms: f32,
    color_percent: f32, mix_percent: f32) -> i32 {
    if state.len < STATE_COUNT { return 1; }
    if !is_finite(sample_rate) || sample_rate < 8000.0 ||
        sample_rate > 384000.0 { return 2; }
    if channels < 1 || channels > 2 { return 3; }
    for index in 0 .. state.len { state[index] = 0.0; }
    state[SAMPLE_RATE] = sample_rate;
    state[CHANNELS] = channels;

    var offset: i64 = 0;
    offset = allocate_line(state, 0, offset, 2976.1, 0.0);
    offset = allocate_line(state, 1, offset, 142.0, 0.0);
    offset = allocate_line(state, 2, offset, 107.0, 0.0);
    offset = allocate_line(state, 3, offset, 379.0, 0.0);
    offset = allocate_line(state, 4, offset, 277.0, 0.0);
    offset = allocate_line(state, 5, offset, 672.0, MODULATION_EXCURSION);
    offset = allocate_line(state, 6, offset, 4453.0, 0.0);
    offset = allocate_line(state, 7, offset, 1800.0, 0.0);
    offset = allocate_line(state, 8, offset, 3720.0, 0.0);
    offset = allocate_line(state, 9, offset, 908.0, MODULATION_EXCURSION);
    offset = allocate_line(state, 10, offset, 4217.0, 0.0);
    offset = allocate_line(state, 11, offset, 2656.0, 0.0);
    offset = allocate_line(state, 12, offset, 3163.0, 0.0);
    if ring.len != offset { return 4; }
    for index in 0 .. ring.len { ring[index] = 0.0; }
    state[RING_LENGTH] = ring.len;
    state[LFO_LEFT] = 0.0;
    state[LFO_RIGHT] = 0.5;
    state[RAMP_TOTAL] = floor(sample_rate as f64 * 0.020 + 0.5) as f32;
    if state[RAMP_TOTAL] < 1.0 { state[RAMP_TOTAL] = 1.0; }
    return set_parameters(state, mode, time_seconds, predelay_ms,
                          color_percent, mix_percent, 1);
}

export "tfx_dattorro_reverb_configure" fn dattorro_reverb_configure(
    state: f32[:], mode: i32, time_seconds: f32, predelay_ms: f32,
    color_percent: f32, mix_percent: f32) -> i32 {
    return set_parameters(state, mode, time_seconds, predelay_ms,
                          color_percent, mix_percent, 0);
}

export "tfx_dattorro_reverb_reset" fn dattorro_reverb_reset(
    ring: f32[:], state: f32[:]) -> i32 {
    if state.len < STATE_COUNT { return 1; }
    if ring.len != state[RING_LENGTH] as i64 { return 2; }
    for index in 0 .. ring.len { ring[index] = 0.0; }
    for line in 0 .. 13 {
        let meta = line_state(line);
        state[meta + 2] = 0.0;
    }
    state[INPUT_COLOR_STATE] = 0.0;
    state[DAMPING_STATE_LEFT] = 0.0;
    state[DAMPING_STATE_RIGHT] = 0.0;
    state[RETURN_LEFT] = 0.0;
    state[RETURN_RIGHT] = 0.0;
    state[LFO_LEFT] = 0.0;
    state[LFO_RIGHT] = 0.5;
    return 0;
}

export "tfx_dattorro_reverb_process" fn dattorro_reverb_process(
    audio: f32[:], ring: f32[:], state: f32[:]) -> i32 {
    if state.len < STATE_COUNT { return 1; }
    let channels = state[CHANNELS] as i64;
    if channels < 1 || channels > 2 || audio.len % channels != 0 { return 2; }
    if ring.len != state[RING_LENGTH] as i64 { return 3; }
    let sample_rate = state[SAMPLE_RATE];
    let frames = audio.len / channels;
    let modulation_excursion = MODULATION_EXCURSION * sample_rate / REFERENCE_RATE;
    let phase_step = MODULATION_HZ / sample_rate;
    for frame in 0 .. frames {
        if state[RAMP_REMAINING] > 0.0 {
            state[PREDELAY] += state[PREDELAY_STEP];
            state[INPUT_ALPHA] += state[INPUT_ALPHA_STEP];
            state[DAMPING_ALPHA] += state[DAMPING_ALPHA_STEP];
            state[FEEDBACK_GAIN] += state[FEEDBACK_STEP];
            state[MIX] += state[MIX_STEP];
            for diffuser in 0 .. 8 {
                let coefficients = coefficient_state(diffuser);
                state[coefficients] += state[coefficients + 2];
            }
            state[RAMP_REMAINING] -= 1.0;
            if state[RAMP_REMAINING] == 0.0 {
                state[PREDELAY] = state[PREDELAY_TARGET];
                state[INPUT_ALPHA] = state[INPUT_ALPHA_TARGET];
                state[DAMPING_ALPHA] = state[DAMPING_ALPHA_TARGET];
                state[FEEDBACK_GAIN] = state[FEEDBACK_TARGET];
                state[MIX] = state[MIX_TARGET];
                for diffuser in 0 .. 8 {
                    let coefficients = coefficient_state(diffuser);
                    state[coefficients] = state[coefficients + 1];
                    state[coefficients + 2] = 0.0;
                }
                state[PREDELAY_STEP] = 0.0;
                state[INPUT_ALPHA_STEP] = 0.0;
                state[DAMPING_ALPHA_STEP] = 0.0;
                state[FEEDBACK_STEP] = 0.0;
                state[MIX_STEP] = 0.0;
                state[RAMP_REMAINING] = 0.0;
            }
        }

        let offset = frame * channels;
        var passthrough_left = audio[offset];
        if !is_finite(passthrough_left) { passthrough_left = 0.0; }
        var passthrough_right = passthrough_left;
        if channels == 2 {
            passthrough_right = audio[offset + 1];
            if !is_finite(passthrough_right) { passthrough_right = 0.0; }
        }
        let dry_left = safe_sample(passthrough_left, 8.0);
        let dry_right = safe_sample(passthrough_right, 8.0);
        var mono_input = dry_left;
        if channels == 2 { mono_input = 0.5 * (dry_left + dry_right); }

        let predelay_meta = line_state(0);
        let predelay_offset = state[predelay_meta] as i64;
        let predelay_capacity = state[predelay_meta + 1] as i64;
        let predelay_write = state[predelay_meta + 2] as i64;
        ring[predelay_offset + predelay_write] = mono_input;
        var wet_input = read_delay(ring, state, 0, state[PREDELAY]);
        var predelay_next = predelay_write + 1;
        if predelay_next == predelay_capacity { predelay_next = 0; }
        state[predelay_meta + 2] = predelay_next;
        state[INPUT_COLOR_STATE] += (1.0 - state[INPUT_ALPHA]) *
            (wet_input - state[INPUT_COLOR_STATE]);
        state[INPUT_COLOR_STATE] = safe_sample(state[INPUT_COLOR_STATE], MAX_SAMPLE);
        wet_input = state[INPUT_COLOR_STATE];
        for diffuser in 0 .. 4 {
            let line = diffuser + 1;
            let meta = line_state(line);
            wet_input = process_diffuser(ring, state, line, diffuser,
                                         wet_input, state[meta + 3]);
        }

        let previous_left = state[RETURN_LEFT];
        let previous_right = state[RETURN_RIGHT];
        let left_input = safe_sample(
            wet_input + state[FEEDBACK_GAIN] * previous_right, MAX_SAMPLE);
        let right_input = safe_sample(
            wet_input + state[FEEDBACK_GAIN] * previous_left, MAX_SAMPLE);
        let left_modulation = sinf(TWO_PI * state[LFO_LEFT]) * modulation_excursion;
        let right_modulation = sinf(TWO_PI * state[LFO_RIGHT]) * modulation_excursion;
        process_tank(ring, state, 0, left_input, left_modulation);
        process_tank(ring, state, 1, right_input, right_modulation);
        state[LFO_LEFT] += phase_step;
        state[LFO_RIGHT] += phase_step;
        if state[LFO_LEFT] >= 1.0 { state[LFO_LEFT] -= 1.0; }
        if state[LFO_RIGHT] >= 1.0 { state[LFO_RIGHT] -= 1.0; }

        let left_taps =
            tank_tap(ring, state, 10, 266.0) +
            tank_tap(ring, state, 10, 2974.0) -
            tank_tap(ring, state, 11, 1913.0) +
            tank_tap(ring, state, 12, 1996.0) -
            tank_tap(ring, state, 6, 1990.0) -
            tank_tap(ring, state, 7, 187.0) -
            tank_tap(ring, state, 8, 1066.0);
        let right_taps =
            tank_tap(ring, state, 6, 353.0) +
            tank_tap(ring, state, 6, 3627.0) -
            tank_tap(ring, state, 7, 1228.0) +
            tank_tap(ring, state, 8, 2673.0) -
            tank_tap(ring, state, 10, 2111.0) -
            tank_tap(ring, state, 11, 335.0) -
            tank_tap(ring, state, 12, 121.0);
        let wet_left = safe_sample(0.6 * left_taps, MAX_OUTPUT);
        let wet_right = safe_sample(0.6 * right_taps, MAX_OUTPUT);
        audio[offset] = safe_sample(
            dry_left * (1.0 - state[MIX]) + wet_left * state[MIX], MAX_OUTPUT);
        if channels == 2 {
            audio[offset + 1] = safe_sample(
                dry_right * (1.0 - state[MIX]) + wet_right * state[MIX], MAX_OUTPUT);
        }
    }
    return 0;
}
