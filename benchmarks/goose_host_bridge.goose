struct FilterState { left: f32, right: f32 }

var filter_state = FilterState { left: 0.0, right: 0.0 };
var processed_blocks: i64 = 0;

export fn bridge_reset() {
    filter_state.left = 0.0;
    filter_state.right = 0.0;
    processed_blocks = 0;
}

export fn bridge_process(data: f32[:], channels: i32) {
    let channel_count = channels as i64;
    if channel_count != 1 && channel_count != 2 { return; }
    if data.len % channel_count != 0 { return; }

    let frames = data.len / channel_count;
    for frame in 0..frames {
        if channel_count == 1 {
            filter_state.left = data[frame] * 0.25 + filter_state.left * 0.75;
            data[frame] = filter_state.left;
        } else {
            let left = frame * 2;
            let right = left + 1;
            filter_state.left = data[left] * 0.25 + filter_state.left * 0.75;
            filter_state.right = data[right] * 0.25 + filter_state.right * 0.75;
            data[left] = filter_state.left;
            data[right] = filter_state.right;
        }
    }
    processed_blocks += 1;
}

export fn bridge_processed_blocks() -> i64 { processed_blocks }

export fn bridge_state_bytes() -> i64 { 8 }
