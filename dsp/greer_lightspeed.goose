// Project-authored low-cost overdrive kernel guided by the Greer Lightspeed
// control roles. All numeric mappings, clipping, and filter behavior are
// project choices and do not claim Greer, Fender, circuit, or sound parity.
// The host owns the audio, four control-state floats, and two channel filter
// states. Control order is Drive gain, high-band gain, Loudness gain, and the
// Freq low-pass coefficient. The kernel has no mutable global effect state
// and performs no allocation.

const FLOAT_MAX: f32 = 3.4028234663852886e38;

fn is_finite(value: f32) -> bool {
    return value == value && value <= FLOAT_MAX && value >= -FLOAT_MAX;
}

fn soft_clip(value: f32) -> f32 {
    let magnitude = if value < 0.0 { -value } else { value };
    if magnitude >= 3.0 {
        if value < 0.0 { return -1.0; }
        return 1.0;
    }
    let squared = value * value;
    return value * (27.0 + squared) / (27.0 + 9.0 * squared);
}

fn bounded_output(value: f32) -> f32 {
    if value < -8.0 { return -8.0; }
    if value > 8.0 { return 8.0; }
    return value;
}

export "tfx_lightspeed_process" fn lightspeed_process(
    interleaved: f32[:], channels: i32, drive_target: f32,
    tone_alpha_target: f32, high_gain_target: f32, level_gain_target: f32,
    smoothing_alpha: f32, control_state: f32[:],
    channel_low_state: f32[:]) -> i32 {
    if channels < 1 || channels > 2 { return 1; }
    if control_state.len < 4 { return 2; }
    if channel_low_state.len < channels as i64 { return 2; }

    // The C++ owner clamps all project controls before dispatch. Reject an
    // invalid ABI call before touching samples, keeping the sample loop lean.
    if !is_finite(drive_target) || drive_target < 1.0 || drive_target > 12.0 {
        return 3;
    }
    if !is_finite(tone_alpha_target) || tone_alpha_target < 0.0 ||
       tone_alpha_target > 1.0 {
        return 3;
    }
    if !is_finite(high_gain_target) || high_gain_target < 0.5 ||
       high_gain_target > 2.0 {
        return 3;
    }
    if !is_finite(level_gain_target) || level_gain_target < 0.0 ||
       level_gain_target > 4.0 {
        return 3;
    }
    if !is_finite(smoothing_alpha) || smoothing_alpha < 0.0 ||
       smoothing_alpha > 1.0 {
        return 3;
    }

    // Repair damaged control state once per block. The caller passes the
    // target values, not pre-ramped samples, so this kernel updates controls
    // exactly once per frame while keeping one FFI call per audio block.
    var drive = control_state[0];
    if !is_finite(drive) || drive < 1.0 || drive > 12.0 {
        drive = drive_target;
    }
    var high_gain = control_state[1];
    if !is_finite(high_gain) || high_gain < 0.5 || high_gain > 2.0 {
        high_gain = high_gain_target;
    }
    var level_gain = control_state[2];
    if !is_finite(level_gain) || level_gain < 0.0 || level_gain > 4.0 {
        level_gain = level_gain_target;
    }
    var tone_alpha = control_state[3];
    if !is_finite(tone_alpha) || tone_alpha < 0.0 || tone_alpha > 1.0 {
        tone_alpha = tone_alpha_target;
    }

    let complete_samples = interleaved.len - interleaved.len % channels as i64;
    var offset: i64 = 0;
    while offset < complete_samples {
        drive += (drive_target - drive) * smoothing_alpha;
        tone_alpha += (tone_alpha_target - tone_alpha) * smoothing_alpha;
        high_gain += (high_gain_target - high_gain) * smoothing_alpha;
        level_gain += (level_gain_target - level_gain) * smoothing_alpha;
        var channel: i32 = 0;
        while channel < channels {
            let index = offset + channel as i64;
            var input = interleaved[index];
            if !is_finite(input) {
                interleaved[index] = 0.0;
                channel_low_state[channel as i64] = 0.0;
            } else {
                if input < -16.0 { input = -16.0; }
                if input > 16.0 { input = 16.0; }
                let saturated = soft_clip(input * drive);
                // Drive gain is 1 + 11*Drive. Blending by that normalized
                // amount makes Drive=0 exactly transparent while retaining
                // the touch-responsive rational saturation at higher Drive.
                let drive_amount = (drive - 1.0) / 11.0;
                let driven = input + drive_amount * (saturated - input);
                var low = channel_low_state[channel as i64];
                if !is_finite(low) { low = 0.0; }
                low += tone_alpha * (driven - low);
                channel_low_state[channel as i64] = low;

                // A complementary first-order tilt: high_gain 1.0 is exactly
                // flat, values below 1 darken, and values above 1 brighten.
                let high = driven - low;
                interleaved[index] = bounded_output(
                    (low + high * high_gain) * level_gain);
            }
            channel++;
        }
        offset += channels as i64;
    }
    control_state[0] = drive;
    control_state[1] = high_gain;
    control_state[2] = level_gain;
    control_state[3] = tone_alpha;
    return 0;
}
