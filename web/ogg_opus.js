const MAX_OGG_OPUS_IR_BYTES = 8 * 1024 * 1024;
const MAX_OGG_OPUS_IR_FRAMES = 480000;
const OPUS_GRANULE_RATE = 48000n;
const OGG_CAPTURE = [0x4f, 0x67, 0x67, 0x53];
const OGG_CHECKSUM_OFFSET = 22;
const OGG_CHECKSUM_LENGTH = 4;
const OGG_CRC_TABLE = (() => {
  const table = new Uint32Array(256);
  for (let index = 0; index < table.length; index += 1) {
    let value = index << 24;
    for (let bit = 0; bit < 8; bit += 1) {
      value = (value & 0x80000000) !== 0
        ? ((value << 1) ^ 0x04c11db7) >>> 0
        : (value << 1) >>> 0;
    }
    table[index] = value;
  }
  return table;
})();

function readUint32LE(bytes, offset) {
  return (bytes[offset] | (bytes[offset + 1] << 8) |
    (bytes[offset + 2] << 16) | (bytes[offset + 3] << 24)) >>> 0;
}

function readUint64LE(bytes, offset) {
  return (BigInt(readUint32LE(bytes, offset + 4)) << 32n) |
    BigInt(readUint32LE(bytes, offset));
}

function pageChecksum(bytes, offset, pageLength) {
  let crc = 0;
  for (let index = 0; index < pageLength; index += 1) {
    const checksumIndex = index - OGG_CHECKSUM_OFFSET;
    const byte = checksumIndex >= 0 && checksumIndex < OGG_CHECKSUM_LENGTH
      ? 0
      : bytes[offset + index];
    crc = ((crc << 8) ^ OGG_CRC_TABLE[((crc >>> 24) ^ byte) & 0xff]) >>> 0;
  }
  return crc;
}

function parseOpusHead(packet, packetLength) {
  if (packetLength < 19 || packetLength > packet.length ||
      packet[0] !== 0x4f || packet[1] !== 0x70 || packet[2] !== 0x75 ||
      packet[3] !== 0x73 || packet[4] !== 0x48 || packet[5] !== 0x65 ||
      packet[6] !== 0x61 || packet[7] !== 0x64) {
    throw new Error("Ogg input is missing a valid OpusHead packet.");
  }
  const version = packet[8];
  const channels = packet[9];
  const preSkip = packet[10] | (packet[11] << 8);
  const mappingFamily = packet[18];
  if (version !== 1) {
    throw new Error(`Unsupported Ogg Opus identification-header version ${version}.`);
  }
  if (channels < 1 || channels > 8) {
    throw new Error(`Ogg Opus IRs must have 1–8 source channels; this file has ${channels}.`);
  }
  if (mappingFamily === 0) {
    if (channels > 2 || packetLength !== 19) {
      throw new Error("Invalid Ogg Opus mapping-family-0 channel header.");
    }
  } else if (mappingFamily === 1) {
    if (packetLength !== 21 + channels) {
      throw new Error("Invalid Ogg Opus mapping-family-1 channel header.");
    }
    const streamCount = packet[19];
    const coupledCount = packet[20];
    if (streamCount < 1 || coupledCount > streamCount ||
        streamCount + coupledCount > 255) {
      throw new Error("Invalid Ogg Opus stream or coupled-channel counts.");
    }
    for (let channel = 0; channel < channels; channel += 1) {
      const mapped = packet[21 + channel];
      if (mapped !== 255 && mapped >= streamCount + coupledCount) {
        throw new Error("Invalid Ogg Opus channel mapping table.");
      }
    }
  } else {
    throw new Error(`Ogg Opus channel mapping family ${mappingFamily} is unsupported; use family 0 or 1.`);
  }
  return { channels, preSkip, mappingFamily };
}

// Validate the complete Ogg framing and Opus duration before invoking the
// browser decoder, which allocates decoded PCM for every source channel.
export function inspectOggOpusIR(input) {
  const bytes = input instanceof Uint8Array ? input : new Uint8Array(input);
  if (bytes.byteLength > MAX_OGG_OPUS_IR_BYTES) {
    throw new Error(`Ogg Opus IR file exceeds the ${MAX_OGG_OPUS_IR_BYTES}-byte import bound.`);
  }
  if (bytes.byteLength < 27) {
    throw new Error("Ogg Opus IR file is too short to contain an Ogg page.");
  }

  let offset = 0;
  let pageIndex = 0;
  let expectedSequence = 0;
  let streamSerial = null;
  let packetIndex = 0;
  let packetContinues = false;
  let packetLength = 0;
  let firstPacket = new Uint8Array(300);
  let firstPacketLength = 0;
  let tagPrefix = new Uint8Array(8);
  let tagPrefixLength = 0;
  let opusHead = null;
  let opusTagsSeen = false;
  let audioPacketSeen = false;
  let previousGranule = null;
  let finalGranule = null;
  let sawEos = false;

  while (offset < bytes.byteLength) {
    if (sawEos) throw new Error("Chained or trailing Ogg streams are unsupported for convolution IRs.");
    if (bytes.byteLength - offset < 27) {
      throw new Error("Ogg Opus IR has a truncated page header.");
    }
    for (let index = 0; index < OGG_CAPTURE.length; index += 1) {
      if (bytes[offset + index] !== OGG_CAPTURE[index]) {
        throw new Error("Convolution IR must be WAV, uncompressed AIFF/AIF, or Ogg Opus.");
      }
    }
    if (bytes[offset + 4] !== 0) throw new Error("Unsupported Ogg page version.");
    const flags = bytes[offset + 5];
    if ((flags & ~0x07) !== 0) throw new Error("Ogg page has reserved header flags set.");
    const continued = (flags & 0x01) !== 0;
    const bos = (flags & 0x02) !== 0;
    const eos = (flags & 0x04) !== 0;
    if (continued !== packetContinues) {
      throw new Error("Ogg Opus page continuation flags do not match packet framing.");
    }
    if (pageIndex === 0) {
      if (!bos || continued) throw new Error("Ogg Opus stream must begin with a complete BOS page.");
      streamSerial = readUint32LE(bytes, offset + 14);
    } else if (bos || readUint32LE(bytes, offset + 14) !== streamSerial) {
      throw new Error("Multiplexed or chained Ogg streams are unsupported for convolution IRs.");
    }
    const sequence = readUint32LE(bytes, offset + 18);
    if (sequence !== expectedSequence) throw new Error("Ogg page sequence is discontinuous.");
    expectedSequence = (expectedSequence + 1) >>> 0;

    const segmentCount = bytes[offset + 26];
    const headerLength = 27 + segmentCount;
    if (bytes.byteLength - offset < headerLength) {
      throw new Error("Ogg Opus IR has a truncated segment table.");
    }
    let bodyLength = 0;
    for (let segment = 0; segment < segmentCount; segment += 1) {
      bodyLength += bytes[offset + 27 + segment];
    }
    const pageLength = headerLength + bodyLength;
    if (bytes.byteLength - offset < pageLength) {
      throw new Error("Ogg Opus IR has a truncated page body.");
    }
    const expectedChecksum = readUint32LE(bytes, offset + OGG_CHECKSUM_OFFSET);
    if (pageChecksum(bytes, offset, pageLength) !== expectedChecksum) {
      throw new Error("Ogg Opus IR page checksum is invalid.");
    }

    let bodyOffset = offset + headerLength;
    for (let segment = 0; segment < segmentCount; segment += 1) {
      const segmentLength = bytes[offset + 27 + segment];
      if (packetIndex === 0) {
        if (firstPacketLength + segmentLength > firstPacket.byteLength) {
          throw new Error("Ogg Opus identification header is too large.");
        }
        firstPacket.set(bytes.subarray(bodyOffset, bodyOffset + segmentLength), firstPacketLength);
        firstPacketLength += segmentLength;
      } else if (packetIndex === 1 && tagPrefixLength < tagPrefix.byteLength) {
        const prefixCount = Math.min(segmentLength, tagPrefix.byteLength - tagPrefixLength);
        tagPrefix.set(bytes.subarray(bodyOffset, bodyOffset + prefixCount), tagPrefixLength);
        tagPrefixLength += prefixCount;
      }
      packetLength += segmentLength;
      bodyOffset += segmentLength;
      packetContinues = segmentLength === 255;
      if (!packetContinues) {
        if (packetIndex === 0) {
          opusHead = parseOpusHead(firstPacket, packetLength);
        } else if (packetIndex === 1) {
          if (packetLength < 8 || tagPrefix[0] !== 0x4f || tagPrefix[1] !== 0x70 ||
              tagPrefix[2] !== 0x75 || tagPrefix[3] !== 0x73 ||
              tagPrefix[4] !== 0x54 || tagPrefix[5] !== 0x61 ||
              tagPrefix[6] !== 0x67 || tagPrefix[7] !== 0x73) {
            throw new Error("Ogg Opus stream is missing its OpusTags header packet.");
          }
          opusTagsSeen = true;
        } else {
          audioPacketSeen = true;
        }
        packetIndex += 1;
        packetLength = 0;
      }
    }

    const granule = readUint64LE(bytes, offset + 6);
    const unsetGranule = 0xffffffffffffffffn;
    if (granule !== unsetGranule) {
      if (previousGranule !== null && granule < previousGranule) {
        throw new Error("Ogg Opus granule positions go backwards.");
      }
      previousGranule = granule;
      finalGranule = granule;
    }
    offset += pageLength;
    pageIndex += 1;
    if (eos) {
      if (offset !== bytes.byteLength) {
        throw new Error("Chained or trailing Ogg streams are unsupported for convolution IRs.");
      }
      sawEos = true;
    }
  }

  if (!sawEos || packetContinues || !opusHead || !opusTagsSeen || !audioPacketSeen ||
      finalGranule === null) {
    throw new Error("Ogg Opus IR is incomplete or has no decodable audio packets.");
  }
  const playableFrames = finalGranule - BigInt(opusHead.preSkip);
  if (playableFrames <= 0n || playableFrames > BigInt(MAX_OGG_OPUS_IR_FRAMES)) {
    throw new Error("Ogg Opus IR must decode to more than zero and at most 10 seconds.");
  }
  return {
    sourceChannels: opusHead.channels,
    preSkip: opusHead.preSkip,
    mappingFamily: opusHead.mappingFamily,
    framesAt48000Hz: Number(playableFrames),
    durationSeconds: Number(playableFrames) / Number(OPUS_GRANULE_RATE),
  };
}

export const OGG_OPUS_IR_LIMITS = Object.freeze({
  maxBytes: MAX_OGG_OPUS_IR_BYTES,
  maxFramesAt48000Hz: MAX_OGG_OPUS_IR_FRAMES,
  maxChannels: 8,
});
