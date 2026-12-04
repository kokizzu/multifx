import os;

const Frames: i64 = 128;
const Channels: i64 = 2;
const Samples: i64 = Frames * Channels;
const Warmup: i64 = 512;
const Iterations: i64 = 20000;
const BinWidthNs: i64 = 10;
const BinCount: i64 = 32768;
const CallbackBudgetNs: i64 = 2666667;

var input: f32[256] = [0.0; 256];
var samples: f32[256] = [0.0; 256];

struct FilterState { left: f32, right: f32 }
struct DelayState { line: f32[128], cursor: i64 }
struct ChainState { filter: FilterState, delay: DelayState }

fn restore_input() {
    for i in 256 { samples[i] = input[i]; }
}

fn process_drive(data: f32[:]) {
    for i in 0..Samples {
        let x = data[i] * 0.72;
        let magnitude = if x < 0.0 { -x } else { x };
        data[i] = x / (1.0 + magnitude);
    }
}

fn process_noop(data: f32[:]) {}

fn process_filter(data: f32[:], state: FilterState&) {
    for frame in 0..Frames {
        let left = data[frame * 2];
        let right = data[frame * 2 + 1];
        state.left = left * 0.25 + state.left * 0.75;
        state.right = right * 0.25 + state.right * 0.75;
        data[frame * 2] = state.left;
        data[frame * 2 + 1] = state.right;
    }
}

fn process_delay(data: f32[:], state: DelayState&) {
    for frame in 0..Frames {
        let left = state.cursor * 2;
        let right = left + 1;
        let dry_left = data[frame * 2];
        let dry_right = data[frame * 2 + 1];
        let echo_left = state.line[left];
        let echo_right = state.line[right];
        data[frame * 2] = dry_left + echo_left * 0.35;
        data[frame * 2 + 1] = dry_right + echo_right * 0.35;
        state.line[left] = dry_left + echo_left * 0.25;
        state.line[right] = dry_right + echo_right * 0.25;
        state.cursor = (state.cursor + 1) % 64;
    }
}

fn process_chain(data: f32[:], state: ChainState&) {
    process_drive(data);
    process_filter(data, state.filter);
    process_delay(data, state.delay);
}

fn percentile(bins: i64[:], per_mille: i64) -> i64 {
    let target = (Iterations * per_mille + 999) / 1000;
    var seen: i64 = 0;
    for i in 0..BinCount {
        seen += bins[i];
        if seen >= target { return i * BinWidthNs; }
    }
    return (BinCount - 1) * BinWidthNs;
}

fn measure<F>(name: const u8[:], state_bytes: i64) {
    var bins: i64[32768] = [0; 32768];
    var sum_ns: i64 = 0;
    var max_ns: i64 = 0;
    var deadline_misses: i64 = 0;
    var checksum: f64 = 0.0;

    for _ in Warmup {
        restore_input();
        F(samples[..]);
        for sample in samples { checksum += sample as f64; }
    }

    for _ in Iterations {
        restore_input();
        let start = clock_ns();
        F(samples[..]);
        let elapsed = clock_ns() - start;
        var bucket = elapsed / BinWidthNs;
        if bucket >= BinCount { bucket = BinCount - 1; }
        bins[bucket] += 1;
        sum_ns += elapsed;
        if elapsed > max_ns { max_ns = elapsed; }
        if elapsed > CallbackBudgetNs { deadline_misses += 1; }
        for sample in samples { checksum += sample as f64; }
    }

    print("RESULT ", name, " ", percentile(bins, 500), " ", percentile(bins, 950),
          " ", percentile(bins, 990), " ", percentile(bins, 999), " ", max_ns,
          " ", sum_ns / Iterations, " ", deadline_misses, " ", state_bytes,
          " ", checksum);
}

fn main() {
    for i in 256 {
        let value = ((i * 7919 + 104729) % 65536) - 32768;
        input[i] = value / 32768.0;
    }
    measure("noop", 0) { data => process_noop(data); };
    measure("drive", 0) { data => process_drive(data); };

    var filter = FilterState { left: 0.0, right: 0.0 };
    measure("filter", 8) { data => process_filter(data, filter); };

    var delay = DelayState { line: [0.0; 128], cursor: 0 };
    measure("delay", 520) { data => process_delay(data, delay); };

    var chain = ChainState {
        filter: FilterState { left: 0.0, right: 0.0 },
        delay: DelayState { line: [0.0; 128], cursor: 0 },
    };
    measure("chain", 528) { data => process_chain(data, chain); };
}
