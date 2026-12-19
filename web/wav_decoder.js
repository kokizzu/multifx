export function decodePcmWave(audioContext, bytes, options = {}) {
  const maxSourceChannels = options.maxSourceChannels ?? 2;
  const maxOutputChannels = options.maxOutputChannels ?? maxSourceChannels;
  const withMetadata = options.withMetadata ?? false;
  if (!Number.isInteger(maxSourceChannels) || maxSourceChannels < 1 ||
      maxSourceChannels > 8 || !Number.isInteger(maxOutputChannels) ||
      maxOutputChannels < 1 || maxOutputChannels > maxSourceChannels) {
    return null;
  }
  const view = new DataView(bytes);
  if (view.byteLength < 44 || view.getUint32(0, false) !== 0x52494646 ||
      view.getUint32(8, false) !== 0x57415645) {
    return null;
  }

  let format = 0;
  let channels = 0;
  let sampleRate = 0;
  let bitsPerSample = 0;
  let dataOffset = -1;
  let dataLength = 0;
  for (let offset = 12; offset + 8 <= view.byteLength;) {
    const id = view.getUint32(offset, false);
    const length = view.getUint32(offset + 4, true);
    const body = offset + 8;
    if (body + length > view.byteLength) return null;
    if (id === 0x666d7420 && length >= 16) {
      format = view.getUint16(body, true);
      channels = view.getUint16(body + 2, true);
      sampleRate = view.getUint32(body + 4, true);
      bitsPerSample = view.getUint16(body + 14, true);
    } else if (id === 0x64617461) {
      dataOffset = body;
      dataLength = length;
    }
    offset = body + length + (length & 1);
  }

  const bytesPerSample = bitsPerSample / 8;
  if ((format !== 1 && format !== 3) || channels < 1 ||
      channels > maxSourceChannels ||
      sampleRate < 8000 || sampleRate > 192000 ||
      ![8, 16, 24, 32].includes(bitsPerSample) ||
      (format === 3 && bitsPerSample !== 32) || dataOffset < 0 ||
      dataLength % (channels * bytesPerSample) !== 0) {
    return null;
  }

  const frames = dataLength / (channels * bytesPerSample);
  const outputChannels = Math.min(channels, maxOutputChannels);
  const audio = audioContext.createBuffer(outputChannels, frames, sampleRate);
  for (let channel = 0; channel < outputChannels; channel += 1) {
    const output = audio.getChannelData(channel);
    for (let frame = 0; frame < frames; frame += 1) {
      const sampleOffset = dataOffset + (frame * channels + channel) * bytesPerSample;
      let sample;
      if (format === 3) {
        sample = view.getFloat32(sampleOffset, true);
      } else if (bitsPerSample === 8) {
        sample = (view.getUint8(sampleOffset) - 128) / 128;
      } else if (bitsPerSample === 16) {
        sample = view.getInt16(sampleOffset, true) / 32768;
      } else if (bitsPerSample === 24) {
        let integer = view.getUint8(sampleOffset) |
          (view.getUint8(sampleOffset + 1) << 8) |
          (view.getUint8(sampleOffset + 2) << 16);
        if (integer & 0x800000) integer |= 0xff000000;
        sample = integer / 8388608;
      } else {
        sample = view.getInt32(sampleOffset, true) / 2147483648;
      }
      output[frame] = Number.isFinite(sample) ? sample : 0;
    }
  }
  return withMetadata ? { audio, sourceChannels: channels } : audio;
}

export function decodeAiff(audioContext, bytes, options = {}) {
  const maxSourceChannels = options.maxSourceChannels ?? 2;
  const maxOutputChannels = options.maxOutputChannels ?? maxSourceChannels;
  const withMetadata = options.withMetadata ?? false;
  if (!Number.isInteger(maxSourceChannels) || maxSourceChannels < 1 ||
      maxSourceChannels > 8 || !Number.isInteger(maxOutputChannels) ||
      maxOutputChannels < 1 || maxOutputChannels > maxSourceChannels) {
    return null;
  }

  const view = new DataView(bytes);
  if (view.byteLength < 12 || view.getUint32(0, false) !== 0x464f524d ||
      view.getUint32(8, false) !== 0x41494646) {
    return null;
  }
  const formEnd = view.getUint32(4, false) + 8;
  if (formEnd < 12 || formEnd > view.byteLength) return null;

  let channels = 0;
  let frames = 0;
  let bitsPerSample = 0;
  let sampleRate = 0;
  let dataOffset = -1;
  let dataLength = 0;
  let foundCommon = false;
  let foundSound = false;
  for (let offset = 12; offset < formEnd;) {
    if (offset + 8 > formEnd) return null;
    const id = view.getUint32(offset, false);
    const length = view.getUint32(offset + 4, false);
    const body = offset + 8;
    const end = body + length;
    const next = end + (length & 1);
    if (end > formEnd || next > formEnd) return null;
    if (id === 0x434f4d4d) {
      if (foundCommon || length < 18) return null;
      channels = view.getUint16(body, false);
      frames = view.getUint32(body + 2, false);
      bitsPerSample = view.getUint16(body + 6, false);
      const signAndExponent = view.getUint16(body + 8, false);
      const exponent = signAndExponent & 0x7fff;
      const mantissaHigh = view.getUint32(body + 10, false);
      const mantissaLow = view.getUint32(body + 14, false);
      if ((signAndExponent & 0x8000) !== 0 || exponent === 0x7fff ||
          (mantissaHigh & 0x80000000) === 0) {
        return null;
      }
      const mantissa = mantissaHigh / 2147483648 +
        mantissaLow / 9223372036854776000;
      const rate = mantissa * (2 ** (exponent - 16383));
      const roundedRate = Math.round(rate);
      if (!Number.isFinite(rate) || Math.abs(rate - roundedRate) > 0.001) return null;
      sampleRate = roundedRate;
      foundCommon = true;
    } else if (id === 0x53534e44) {
      if (foundSound || length < 8) return null;
      const soundOffset = view.getUint32(body, false);
      if (soundOffset > length - 8) return null;
      dataOffset = body + 8 + soundOffset;
      dataLength = length - 8 - soundOffset;
      foundSound = true;
    }
    offset = next;
  }

  if (!foundCommon || !foundSound || channels < 1 ||
      channels > maxSourceChannels || frames < 1 ||
      sampleRate < 8000 || sampleRate > 192000 ||
      frames > sampleRate * 10 ||
      ![8, 16, 24, 32].includes(bitsPerSample)) {
    return null;
  }
  const bytesPerSample = bitsPerSample / 8;
  if (dataLength < frames * channels * bytesPerSample) return null;

  const outputChannels = Math.min(channels, maxOutputChannels);
  const audio = audioContext.createBuffer(outputChannels, frames, sampleRate);
  for (let channel = 0; channel < outputChannels; channel += 1) {
    const output = audio.getChannelData(channel);
    for (let frame = 0; frame < frames; frame += 1) {
      const sampleOffset = dataOffset +
        (frame * channels + channel) * bytesPerSample;
      let sample;
      if (bitsPerSample === 8) {
        sample = view.getInt8(sampleOffset) / 128;
      } else if (bitsPerSample === 16) {
        sample = view.getInt16(sampleOffset, false) / 32768;
      } else if (bitsPerSample === 24) {
        let integer = (view.getUint8(sampleOffset) << 16) |
          (view.getUint8(sampleOffset + 1) << 8) |
          view.getUint8(sampleOffset + 2);
        if (integer & 0x800000) integer -= 0x1000000;
        sample = integer / 8388608;
      } else {
        sample = view.getInt32(sampleOffset, false) / 2147483648;
      }
      output[frame] = Number.isFinite(sample) ? sample : 0;
    }
  }
  return withMetadata ? { audio, sourceChannels: channels } : audio;
}

export function decodeCabinetIrWave(bytes) {
  const maxBytes = 16 * 1024 * 1024;
  if (bytes.byteLength > maxBytes) {
    throw new Error(`Cabinet IR WAV exceeds the ${maxBytes}-byte source limit.`);
  }
  const view = new DataView(bytes);
  if (view.byteLength < 12 || view.getUint32(0, false) !== 0x52494646 ||
      view.getUint32(8, false) !== 0x57415645) {
    throw new Error("Cabinet IR must be a RIFF/WAVE file.");
  }

  const riffEnd = view.getUint32(4, true) + 8;
  if (riffEnd < 12 || riffEnd > view.byteLength) {
    throw new Error("Cabinet IR WAV has a truncated or invalid RIFF length.");
  }

  let format = null;
  let dataOffset = -1;
  let dataLength = 0;
  for (let offset = 12; offset < riffEnd;) {
    if (offset + 8 > riffEnd) {
      throw new Error("Cabinet IR WAV contains a truncated RIFF chunk header.");
    }
    const id = view.getUint32(offset, false);
    const length = view.getUint32(offset + 4, true);
    const body = offset + 8;
    const end = body + length;
    if (end > riffEnd) {
      throw new Error("Cabinet IR WAV contains a truncated RIFF chunk.");
    }
    if (id === 0x666d7420) {
      if (format || length < 16) {
        throw new Error("Cabinet IR WAV must contain one valid PCM format chunk.");
      }
      format = {
        encoding: view.getUint16(body, true),
        channels: view.getUint16(body + 2, true),
        sampleRate: view.getUint32(body + 4, true),
        byteRate: view.getUint32(body + 8, true),
        blockAlign: view.getUint16(body + 12, true),
        bitsPerSample: view.getUint16(body + 14, true),
      };
    } else if (id === 0x64617461) {
      if (dataOffset >= 0) {
        throw new Error("Cabinet IR WAV must contain one audio data chunk.");
      }
      dataOffset = body;
      dataLength = length;
    }
    offset = end + (length & 1);
    if (offset > riffEnd) {
      throw new Error("Cabinet IR WAV has an invalid RIFF chunk padding byte.");
    }
  }

  if (!format || dataOffset < 0) {
    throw new Error("Cabinet IR WAV must contain PCM format and audio data chunks.");
  }
  if (format.encoding !== 1 && format.encoding !== 3) {
    throw new Error("Cabinet IR WAV must use PCM or IEEE float encoding.");
  }
  if (format.channels !== 1 && format.channels !== 2) {
    throw new Error(`Cabinet IR must be mono or stereo; this file has ${format.channels} channels.`);
  }
  if (![16, 24, 32].includes(format.bitsPerSample) ||
      (format.encoding === 3 && format.bitsPerSample !== 32)) {
    throw new Error("Cabinet IR WAV must use PCM16/24/32 or IEEE Float32 samples.");
  }
  if (format.sampleRate < 8000 || format.sampleRate > 192000) {
    throw new Error(`Cabinet IR sample rate must be 8–192 kHz; this file is ${format.sampleRate} Hz.`);
  }
  const bytesPerSample = format.bitsPerSample / 8;
  const expectedBlockAlign = format.channels * bytesPerSample;
  if (format.blockAlign !== expectedBlockAlign ||
      format.byteRate !== format.sampleRate * expectedBlockAlign) {
    throw new Error("Cabinet IR WAV has inconsistent sample or channel alignment.");
  }
  if (dataLength % format.blockAlign !== 0) {
    throw new Error("Cabinet IR WAV data is not aligned to complete PCM frames.");
  }

  const frames = dataLength / format.blockAlign;
  if (frames < 1 || frames > format.sampleRate * 2) {
    throw new Error("Cabinet IR WAV must contain between one sample and two seconds of audio.");
  }

  const samples = new Float32Array(frames * format.channels);
  for (let sampleIndex = 0; sampleIndex < samples.length; sampleIndex += 1) {
    const sampleOffset = dataOffset + sampleIndex * bytesPerSample;
    let value;
    if (format.encoding === 3) {
      value = view.getFloat32(sampleOffset, true);
    } else if (format.bitsPerSample === 16) {
      value = view.getInt16(sampleOffset, true) / 32768;
    } else if (format.bitsPerSample === 24) {
      let integer = view.getUint8(sampleOffset) |
        (view.getUint8(sampleOffset + 1) << 8) |
        (view.getUint8(sampleOffset + 2) << 16);
      if (integer & 0x800000) integer |= 0xff000000;
      value = integer / 8388608;
    } else {
      value = view.getInt32(sampleOffset, true) / 2147483648;
    }
    samples[sampleIndex] = value;
  }

  return {
    samples,
    frames,
    channels: format.channels,
    sampleRate: format.sampleRate,
    bitsPerSample: format.bitsPerSample,
    encoding: format.encoding === 3 ? "float32" : "pcm",
  };
}
