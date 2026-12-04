// Project-authored SweepDelay kernel matching tabletfx::SweepDelay's control
// surface and default DSP path. The C host owns all slices passed to exports.
// There is no mutable global effect state and process performs no allocation.

extern fn sinf(value: f32) -> f32;
extern fn cosf(value: f32) -> f32;
extern fn floorf(value: f32) -> f32;
extern fn ceil(value: f64) -> f64;
extern fn floor(value: f64) -> f64;

const TWO_PI: f32 = 6.2831853071795864769;
const FLOAT_MAX: f32 = 3.4028234663852886e38;

// State is a flat float slice so its ABI is just { float *, int64_t } and
// requires no compiler-specific C struct packing. Integer counters are exact
// as f32 for the supported <= 384 kHz, <= 6000 ms limits.
const STATE_COUNT: i64 = 51;
const WRITE_FRAME: i64 = 0;
const PHASE: i64 = 1;
const CAPACITY_FRAMES: i64 = 2;
const CHANNELS: i64 = 3;
const SAMPLE_RATE: i64 = 4;
const MAX_DELAY_MS: i64 = 5;
const DELAY_SAMPLES: i64 = 6;
const TRANSITION_FROM: i64 = 7;
const DELAY_TRANSITION_LEFT: i64 = 8;
const DELAY_TRANSITION_TOTAL: i64 = 9;
const DELAY_FEEDBACK: i64 = 10;
const DELAY_FEEDBACK_TARGET: i64 = 11;
const DELAY_FEEDBACK_STEP: i64 = 12;
const DELAY_MIX: i64 = 13;
const DELAY_MIX_TARGET: i64 = 14;
const DELAY_MIX_STEP: i64 = 15;
const DELAY_RAMP_LEFT: i64 = 16;
const DELAY_RAMP_TOTAL: i64 = 17;
const MIX: i64 = 18;
const MIX_TARGET: i64 = 19;
const MIX_STEP: i64 = 20;
const START_HZ: i64 = 21;
const START_TARGET: i64 = 22;
const START_STEP: i64 = 23;
const STOP_HZ: i64 = 24;
const STOP_TARGET: i64 = 25;
const STOP_STEP: i64 = 26;
const Q: i64 = 27;
const Q_TARGET: i64 = 28;
const Q_STEP: i64 = 29;
const RATE_HZ: i64 = 30;
const RATE_TARGET: i64 = 31;
const RATE_STEP: i64 = 32;
const PHASE_DEGREES: i64 = 33;
const PHASE_TARGET: i64 = 34;
const PHASE_STEP: i64 = 35;
const WAVEFORM: i64 = 36;
const FILTER_TYPE: i64 = 37;
const RATE_MODE: i64 = 38;
const TEMPO_BPM: i64 = 39;
const TEMPO_DIVISION: i64 = 40;
const RAMP_LEFT: i64 = 41;
const RAMP_TOTAL: i64 = 42;
const FILTER_STATE: i64 = 43;

fn is_finite(value: f32) -> bool {
    value == value && value <= FLOAT_MAX && value >= -FLOAT_MAX
}

fn bound(value: f32, fallback: f32, low: f32, high: f32) -> f32 {
    if !is_finite(value) { return fallback; }
    if value < low { return low; }
    if value > high { return high; }
    return value;
}

fn bounded_sample(value: f64) -> f32 {
    if value > FLOAT_MAX as f64 { return FLOAT_MAX; }
    if value < -(FLOAT_MAX as f64) { return -FLOAT_MAX; }
    return value as f32;
}

fn beats_for_division(division: i32) -> f32 {
    if division == 0 { return 4.0; }
    if division == 1 { return 3.0; }
    if division == 2 { return 2.0; }
    if division == 3 { return 1.5; }
    if division == 4 { return 1.0; }
    if division == 5 { return 2.0 / 3.0; }
    if division == 6 { return 0.75; }
    if division == 7 { return 0.5; }
    if division == 8 { return 1.0 / 3.0; }
    if division == 9 { return 0.375; }
    if division == 10 { return 0.25; }
    if division == 11 { return 1.0 / 6.0; }
    if division == 12 { return 0.125; }
    if division == 13 { return 0.0625; }
    return 1.0;
}

fn effective_rate(rate: f32, mode: i32, tempo: f32, division: i32) -> f32 {
    if mode == 0 { return rate; }
    return tempo / (60.0 * beats_for_division(division));
}

fn samples_for_ms(sample_rate: f32, capacity: i64, time_ms: f32) -> i64 {
    let maximum = capacity - 1;
    let minimum_float = ceil(sample_rate as f64 / 1000.0);
    var minimum = minimum_float as i64;
    if minimum < 1 { minimum = 1; }
    if minimum > maximum { minimum = maximum; }
    let requested = time_ms as f64 * sample_rate as f64 / 1000.0;
    if requested >= maximum as f64 { return maximum; }
    if requested <= minimum as f64 { return minimum; }
    var rounded = floor(requested + 0.5) as i64;
    if rounded < minimum { rounded = minimum; }
    if rounded > maximum { rounded = maximum; }
    return rounded;
}

fn read_ring(ring: f32[:], write_frame: i64, capacity: i64,
             channels: i64, delay_samples: i64, channel: i64) -> f32 {
    var read_frame = write_frame - delay_samples;
    if read_frame < 0 { read_frame += capacity; }
    return ring[read_frame * channels + channel];
}

fn read_fractional(ring: f32[:], write_frame: i64, capacity: i64,
                   channels: i64, delay_samples: f32, channel: i64) -> f32 {
    let maximum = (capacity - 1) as f64;
    var effective = delay_samples as f64;
    if effective < 1.0 { effective = 1.0; }
    if effective > maximum { effective = maximum; }
    var read_position = write_frame as f64 - effective;
    if read_position < 0.0 { read_position += capacity as f64; }
    let first_frame = floorf(read_position as f32) as i64;
    var second_frame = first_frame + 1;
    if second_frame == capacity { second_frame = 0; }
    let fraction = read_position - first_frame as f64;
    let first = ring[first_frame * channels + channel] as f64;
    let second = ring[second_frame * channels + channel] as f64;
    return (first + (second - first) * fraction) as f32;
}

fn lfo_value(phase: f32, waveform: i32) -> f32 {
    if waveform == 0 { return 0.5 + 0.5 * sinf(TWO_PI * phase); }
    if waveform == 1 {
        if phase < 0.5 { return phase * 2.0; }
        return 2.0 - phase * 2.0;
    }
    if phase < 0.5 { return 0.0; }
    return 1.0;
}

fn filter_sample(input: f32, channel: i64, cutoff_hz: f32,
                 resonance_q: f32, filter_type: i32,
                 sample_rate: f32, state: f32[:]) -> f32 {
    var cutoff = cutoff_hz;
    if cutoff < 20.0 { cutoff = 20.0; }
    var maximum_cutoff: f32 = 18000.0;
    let nyquist_bound = sample_rate * 0.45;
    if nyquist_bound < maximum_cutoff { maximum_cutoff = nyquist_bound; }
    if cutoff > maximum_cutoff { cutoff = maximum_cutoff; }
    let omega = TWO_PI * cutoff / sample_rate;
    let sine = sinf(omega);
    let cosine = cosf(omega);
    let alpha = sine / (2.0 * resonance_q);
    let inverse_a0 = 1.0 / (1.0 + alpha);
    var b0 = 0.0;
    var b1 = 0.0;
    var b2 = 0.0;
    if filter_type == 0 {
        let one_minus_cosine = 1.0 - cosine;
        b0 = 0.5 * one_minus_cosine * inverse_a0;
        b1 = one_minus_cosine * inverse_a0;
        b2 = b0;
    } else if filter_type == 1 {
        b0 = alpha * inverse_a0;
        b2 = -b0;
    } else {
        let one_plus_cosine = 1.0 + cosine;
        b0 = 0.5 * one_plus_cosine * inverse_a0;
        b1 = -one_plus_cosine * inverse_a0;
        b2 = b0;
    }
    let a1 = -2.0 * cosine * inverse_a0;
    let a2 = (1.0 - alpha) * inverse_a0;
    let base = FILTER_STATE + channel * 4;
    let x1 = state[base];
    let x2 = state[base + 1];
    let y1 = state[base + 2];
    let y2 = state[base + 3];
    let output = b0 as f64 * input as f64 +
        b1 as f64 * x1 as f64 + b2 as f64 * x2 as f64 -
        a1 as f64 * y1 as f64 - a2 as f64 * y2 as f64;
    let result = bounded_sample(output);
    state[base] = input;
    state[base + 1] = x1;
    state[base + 2] = result;
    state[base + 3] = y1;
    return result;
}

fn reset_runtime(ring: f32[:], state: f32[:]) -> i32 {
    if state.len < STATE_COUNT { return 1; }
    let capacity = state[CAPACITY_FRAMES] as i64;
    let channels = state[CHANNELS] as i64;
    if ring.len != capacity * channels { return 2; }
    for i in 0 .. ring.len { ring[i] = 0.0; }
    state[WRITE_FRAME] = 0.0;
    state[PHASE] = 0.0;
    state[TRANSITION_FROM] = state[DELAY_SAMPLES];
    state[DELAY_TRANSITION_LEFT] = 0.0;
    state[DELAY_FEEDBACK] = state[DELAY_FEEDBACK_TARGET];
    state[DELAY_FEEDBACK_STEP] = 0.0;
    state[DELAY_MIX] = state[DELAY_MIX_TARGET];
    state[DELAY_MIX_STEP] = 0.0;
    state[DELAY_RAMP_LEFT] = 0.0;
    state[MIX] = state[MIX_TARGET];
    state[MIX_STEP] = 0.0;
    state[START_HZ] = state[START_TARGET];
    state[START_STEP] = 0.0;
    state[STOP_HZ] = state[STOP_TARGET];
    state[STOP_STEP] = 0.0;
    state[Q] = state[Q_TARGET];
    state[Q_STEP] = 0.0;
    state[RATE_HZ] = state[RATE_TARGET];
    state[RATE_STEP] = 0.0;
    state[PHASE_DEGREES] = state[PHASE_TARGET];
    state[PHASE_STEP] = 0.0;
    state[RAMP_LEFT] = 0.0;
    for i in FILTER_STATE .. STATE_COUNT { state[i] = 0.0; }
    return 0;
}

fn normalized_waveform(value: i32) -> i32 {
    if value >= 0 && value <= 2 { return value; }
    return 0;
}

fn normalized_filter(value: i32) -> i32 {
    if value >= 0 && value <= 2 { return value; }
    return 1;
}

fn normalized_rate_mode(value: i32) -> i32 {
    if value == 1 { return 1; }
    return 0;
}

fn normalized_division(value: i32) -> i32 {
    if value >= 0 && value <= 13 { return value; }
    return 4;
}

fn set_targets(state: f32[:], time_ms: f32, feedback: f32, mix: f32,
               start_hz: f32, stop_hz: f32, q: f32, rate_hz: f32,
               waveform: i32, phase_degrees: f32, filter_type: i32,
               rate_mode: i32, tempo_bpm: f32, division: i32,
               initialize: bool) -> i32 {
    if state.len < STATE_COUNT { return 1; }
    let sample_rate = state[SAMPLE_RATE];
    let maximum_time = if state[MAX_DELAY_MS] < 2000.0 {
        state[MAX_DELAY_MS]
    } else { 2000.0 };
    var maximum_cutoff: f32 = 18000.0;
    let nyquist_bound = sample_rate * 0.45;
    if nyquist_bound < maximum_cutoff { maximum_cutoff = nyquist_bound; }
    let bounded_time = bound(time_ms, 350.0, 1.0, maximum_time);
    let bounded_feedback = bound(feedback, 0.25, 0.0, 0.95);
    let bounded_mix = bound(mix, 0.25, 0.0, 1.0);
    let bounded_start = bound(start_hz, 250.0, 20.0, maximum_cutoff);
    let bounded_stop = bound(stop_hz, 6000.0, 20.0, maximum_cutoff);
    let bounded_q = bound(q, 1.2, 0.5, 12.0);
    let bounded_rate = bound(rate_hz, 0.5, 0.05, 10.0);
    let bounded_tempo = bound(tempo_bpm, 120.0, 20.0, 300.0);
    let bounded_phase = bound(phase_degrees, 90.0, 0.0, 360.0);
    let waveform_value = normalized_waveform(waveform);
    let filter_value = normalized_filter(filter_type);
    let mode_value = normalized_rate_mode(rate_mode);
    let division_value = normalized_division(division);

    if !initialize && state[FILTER_TYPE] != filter_value as f32 {
        for i in FILTER_STATE .. STATE_COUNT { state[i] = 0.0; }
    }
    let capacity = state[CAPACITY_FRAMES] as i64;
    let new_delay_samples = samples_for_ms(sample_rate, capacity, bounded_time);
    let old_delay_samples = state[DELAY_SAMPLES] as i64;
    if new_delay_samples != old_delay_samples {
        let remaining = state[DELAY_TRANSITION_LEFT] as i64;
        let total = state[DELAY_TRANSITION_TOTAL] as i64;
        if remaining > 0 {
            let progress = (total - remaining) as f32 / total as f32;
            state[TRANSITION_FROM] +=
                (old_delay_samples as f32 - state[TRANSITION_FROM]) * progress;
        } else {
            state[TRANSITION_FROM] = old_delay_samples as f32;
        }
        state[DELAY_SAMPLES] = new_delay_samples as f32;
        state[DELAY_TRANSITION_LEFT] = state[DELAY_TRANSITION_TOTAL];
    }
    state[DELAY_FEEDBACK_TARGET] = bounded_feedback;
    state[DELAY_MIX_TARGET] = 1.0;
    state[DELAY_RAMP_LEFT] = state[DELAY_RAMP_TOTAL];
    let delay_count = state[DELAY_RAMP_TOTAL];
    state[DELAY_FEEDBACK_STEP] =
        (state[DELAY_FEEDBACK_TARGET] - state[DELAY_FEEDBACK]) / delay_count;
    state[DELAY_MIX_STEP] = (state[DELAY_MIX_TARGET] - state[DELAY_MIX]) / delay_count;

    state[MIX_TARGET] = bounded_mix;
    state[START_TARGET] = bounded_start;
    state[STOP_TARGET] = bounded_stop;
    state[Q_TARGET] = bounded_q;
    state[RATE_TARGET] = effective_rate(bounded_rate, mode_value,
                                        bounded_tempo, division_value);
    state[PHASE_TARGET] = bounded_phase;
    state[WAVEFORM] = waveform_value as f32;
    state[FILTER_TYPE] = filter_value as f32;
    state[RATE_MODE] = mode_value as f32;
    state[TEMPO_BPM] = bounded_tempo;
    state[TEMPO_DIVISION] = division_value as f32;
    if initialize {
        state[MIX] = bounded_mix;
        state[START_HZ] = bounded_start;
        state[STOP_HZ] = bounded_stop;
        state[Q] = bounded_q;
        state[RATE_HZ] = state[RATE_TARGET];
        state[PHASE_DEGREES] = bounded_phase;
        state[DELAY_FEEDBACK] = bounded_feedback;
        state[DELAY_MIX] = 1.0;
        state[DELAY_TRANSITION_LEFT] = 0.0;
        state[DELAY_RAMP_LEFT] = 0.0;
        state[RAMP_LEFT] = 0.0;
        state[TRANSITION_FROM] = state[DELAY_SAMPLES];
        state[MIX_STEP] = 0.0;
        state[START_STEP] = 0.0;
        state[STOP_STEP] = 0.0;
        state[Q_STEP] = 0.0;
        state[RATE_STEP] = 0.0;
        state[PHASE_STEP] = 0.0;
        state[DELAY_FEEDBACK_STEP] = 0.0;
        state[DELAY_MIX_STEP] = 0.0;
        return 0;
    }
    let total = state[RAMP_TOTAL];
    state[MIX_STEP] = (state[MIX_TARGET] - state[MIX]) / total;
    state[START_STEP] = (state[START_TARGET] - state[START_HZ]) / total;
    state[STOP_STEP] = (state[STOP_TARGET] - state[STOP_HZ]) / total;
    state[Q_STEP] = (state[Q_TARGET] - state[Q]) / total;
    state[RATE_STEP] = (state[RATE_TARGET] - state[RATE_HZ]) / total;
    state[PHASE_STEP] = (state[PHASE_TARGET] - state[PHASE_DEGREES]) / total;
    state[RAMP_LEFT] = total;
    return 0;
}

export "tfx_sweep_delay_init" fn sweep_delay_init(
    ring: f32[:], state: f32[:], sample_rate: f32, channels: i32,
    max_delay_ms: f32, time_ms: f32, feedback: f32, mix: f32,
    start_hz: f32, stop_hz: f32, q: f32, rate_hz: f32,
    waveform: i32, phase_degrees: f32, filter_type: i32,
    rate_mode: i32, tempo_bpm: f32, division: i32) -> i32 {
    if state.len < STATE_COUNT { return 1; }
    if !is_finite(sample_rate) || sample_rate < 8.0 || sample_rate > 384000.0 {
        return 2;
    }
    if channels < 1 || channels > 2 { return 3; }
    if !is_finite(max_delay_ms) || max_delay_ms < 1.0 || max_delay_ms > 6000.0 {
        return 4;
    }
    let capacity_f = ceil(sample_rate as f64 * max_delay_ms as f64 / 1000.0);
    let capacity = capacity_f as i64 + 1;
    if ring.len != capacity * channels as i64 { return 5; }
    for i in 0 .. STATE_COUNT { state[i] = 0.0; }
    state[CAPACITY_FRAMES] = capacity as f32;
    state[CHANNELS] = channels as f32;
    state[SAMPLE_RATE] = sample_rate;
    state[MAX_DELAY_MS] = max_delay_ms;
    let ramp_total = ceil(sample_rate as f64 * 0.010) as i64;
    var safe_ramp = ramp_total;
    if safe_ramp < 1 { safe_ramp = 1; }
    state[DELAY_TRANSITION_TOTAL] = safe_ramp as f32;
    state[DELAY_RAMP_TOTAL] = safe_ramp as f32;
    state[RAMP_TOTAL] = safe_ramp as f32;
    state[DELAY_SAMPLES] = samples_for_ms(sample_rate, capacity, 350.0) as f32;
    state[DELAY_MIX_TARGET] = 1.0;
    state[DELAY_MIX] = 1.0;
    let configured = set_targets(state, time_ms, feedback, mix, start_hz,
                                 stop_hz, q, rate_hz, waveform,
                                 phase_degrees, filter_type, rate_mode,
                                 tempo_bpm, division, true);
    if configured != 0 { return configured; }
    return reset_runtime(ring, state);
}

export "tfx_sweep_delay_configure" fn sweep_delay_configure(
    state: f32[:], time_ms: f32, feedback: f32, mix: f32,
    start_hz: f32, stop_hz: f32, q: f32, rate_hz: f32,
    waveform: i32, phase_degrees: f32, filter_type: i32,
    rate_mode: i32, tempo_bpm: f32, division: i32) -> i32 {
    return set_targets(state, time_ms, feedback, mix, start_hz, stop_hz,
                       q, rate_hz, waveform, phase_degrees, filter_type,
                       rate_mode, tempo_bpm, division, false);
}

export "tfx_sweep_delay_reset" fn sweep_delay_reset(
    ring: f32[:], state: f32[:]) -> i32 {
    return reset_runtime(ring, state);
}

export "tfx_sweep_delay_process" fn sweep_delay_process(
    audio: f32[:], ring: f32[:], state: f32[:]) -> i32 {
    if state.len < STATE_COUNT { return 1; }
    let channels = state[CHANNELS] as i64;
    let capacity = state[CAPACITY_FRAMES] as i64;
    if channels < 1 || channels > 2 || audio.len % channels != 0 {
        return 2;
    }
    if ring.len != capacity * channels { return 3; }
    let frames = audio.len / channels;
    var write_frame = state[WRITE_FRAME] as i64;
    var phase = state[PHASE];
    var frame = 0;
    while frame < frames {
        let offset = frame * channels;
        let transition_total = state[DELAY_TRANSITION_TOTAL] as i64;
        let transition_left = state[DELAY_TRANSITION_LEFT] as i64;
        var transition_progress: f32 = 1.0;
        if transition_left > 0 {
            transition_progress =
                (transition_total - transition_left) as f32 / transition_total as f32;
        }
        var channel = 0;
        while channel < channels {
            let input_index = offset + channel;
            var input = audio[input_index];
            if !is_finite(input) { input = 0.0; }
            let delay_samples = state[DELAY_SAMPLES] as i64;
            let new_delay = read_ring(ring, write_frame, capacity,
                                      channels, delay_samples, channel);
            var delayed = new_delay;
            if transition_left > 0 {
                let old_delay = read_fractional(
                    ring, write_frame, capacity, channels,
                    state[TRANSITION_FROM], channel);
                delayed = old_delay + (new_delay - old_delay) * transition_progress;
            }
            let delay_mix = state[DELAY_MIX];
            let delayed_output = bounded_sample(
                input as f64 * (1.0 - delay_mix as f64) +
                delayed as f64 * delay_mix as f64);
            let feedback = bounded_sample(
                input as f64 + delayed as f64 * state[DELAY_FEEDBACK] as f64);
            ring[write_frame * channels + channel] = feedback;

            var filter_phase = phase;
            if channel == 1 {
                filter_phase += state[PHASE_DEGREES] / 360.0;
                filter_phase -= floorf(filter_phase);
            }
            let sweep = lfo_value(filter_phase, state[WAVEFORM] as i32);
            let cutoff = state[START_HZ] +
                (state[STOP_HZ] - state[START_HZ]) * sweep;
            let filtered = filter_sample(delayed_output, channel, cutoff,
                state[Q], state[FILTER_TYPE] as i32,
                state[SAMPLE_RATE], state);
            audio[input_index] = bounded_sample(
                input as f64 * (1.0 - state[MIX] as f64) +
                filtered as f64 * state[MIX] as f64);
            channel++;
        }

        write_frame++;
        if write_frame == capacity { write_frame = 0; }
        if state[DELAY_RAMP_LEFT] > 0.0 {
            state[DELAY_FEEDBACK] += state[DELAY_FEEDBACK_STEP];
            state[DELAY_MIX] += state[DELAY_MIX_STEP];
            state[DELAY_RAMP_LEFT] -= 1.0;
            if state[DELAY_RAMP_LEFT] <= 0.0 {
                state[DELAY_FEEDBACK] = state[DELAY_FEEDBACK_TARGET];
                state[DELAY_MIX] = state[DELAY_MIX_TARGET];
                state[DELAY_FEEDBACK_STEP] = 0.0;
                state[DELAY_MIX_STEP] = 0.0;
                state[DELAY_RAMP_LEFT] = 0.0;
            }
        }
        if state[DELAY_TRANSITION_LEFT] > 0.0 {
            state[DELAY_TRANSITION_LEFT] -= 1.0;
            if state[DELAY_TRANSITION_LEFT] == 0.0 {
                state[TRANSITION_FROM] = state[DELAY_SAMPLES];
            }
        }
        phase += state[RATE_HZ] / state[SAMPLE_RATE];
        phase -= floorf(phase);
        state[PHASE] = phase;
        if state[RAMP_LEFT] > 0.0 {
            if state[RAMP_LEFT] == 1.0 {
                state[MIX] = state[MIX_TARGET];
                state[START_HZ] = state[START_TARGET];
                state[STOP_HZ] = state[STOP_TARGET];
                state[Q] = state[Q_TARGET];
                state[RATE_HZ] = state[RATE_TARGET];
                state[PHASE_DEGREES] = state[PHASE_TARGET];
                state[MIX_STEP] = 0.0;
                state[START_STEP] = 0.0;
                state[STOP_STEP] = 0.0;
                state[Q_STEP] = 0.0;
                state[RATE_STEP] = 0.0;
                state[PHASE_STEP] = 0.0;
                state[RAMP_LEFT] = 0.0;
            } else {
                state[MIX] += state[MIX_STEP];
                state[START_HZ] += state[START_STEP];
                state[STOP_HZ] += state[STOP_STEP];
                state[Q] += state[Q_STEP];
                state[RATE_HZ] += state[RATE_STEP];
                state[PHASE_DEGREES] += state[PHASE_STEP];
                state[RAMP_LEFT] -= 1.0;
            }
        }
        frame++;
    }
    state[WRITE_FRAME] = write_frame as f32;
    return 0;
}
