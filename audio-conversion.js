const MIB = 1024 * 1024;

/**
 * Select a conservative WORKERFS threshold from browser-reported device
 * capacity. deviceMemory is approximate and optional; unknown values fall
 * back to the previously tested 128 MiB threshold.
 */
export function getWorkerFsThresholdBytes({ deviceMemoryGiB, hardwareConcurrency } = {}) {
  let threshold = 128 * MIB;
  const memory = Number(deviceMemoryGiB);
  if (Number.isFinite(memory) && memory > 0) {
    threshold = Math.min(threshold, Math.max(32 * MIB, Math.floor(memory * 32 * MIB)));
  }
  const cores = Number(hardwareConcurrency);
  if (Number.isFinite(cores) && cores > 0 && cores <= 2) {
    threshold = Math.min(threshold, 64 * MIB);
  }
  return threshold;
}

export function shouldUseWorkerFs(fileSizeBytes, options = {}) {
  if (options.force === true) return true;
  const size = Number(fileSizeBytes);
  return Number.isFinite(size) && size >= getWorkerFsThresholdBytes(options);
}

const FORMATS = Object.freeze({
  mp3: Object.freeze({
    extension: 'mp3',
    mimeType: 'audio/mpeg',
    codec: 'libmp3lame',
    probeCodec: 'mp3',
    codecArgs: Object.freeze(['-q:a', '2'])
  }),
  wav: Object.freeze({
    extension: 'wav',
    mimeType: 'audio/wav',
    codec: 'pcm_s16le',
    probeCodecPrefix: 'pcm_',
    codecArgs: Object.freeze([])
  }),
  flac: Object.freeze({
    extension: 'flac',
    mimeType: 'audio/flac',
    codec: 'flac',
    probeCodec: 'flac',
    codecArgs: Object.freeze([])
  })
});

export function getAudioOutputConfig(format) {
  const config = FORMATS[String(format || '').toLowerCase()];
  if (!config) throw new Error('不支持的音频输出格式。');
  return config;
}

export function parseClipTime(value) {
  if (value === null || value === undefined || value === '') return null;
  if (typeof value !== 'string' || !/^\d{2,3}:\d{2}:\d{2}$/.test(value)) {
    throw new Error('时间必须使用 HH:MM:SS 格式。');
  }
  const [hours, minutes, seconds] = value.split(':').map(Number);
  if (minutes > 59 || seconds > 59) throw new Error('剪辑时间无效。');
  return hours * 3600 + minutes * 60 + seconds;
}

export function buildAudioConversionArgs({ input, output, format, startTime = '', endTime = '', streamCopy = false }) {
  if (typeof input !== 'string' || !input || typeof output !== 'string' || !output) {
    throw new Error('输入或输出文件名无效。');
  }
  const config = getAudioOutputConfig(format);
  const start = parseClipTime(startTime) ?? 0;
  const end = parseClipTime(endTime);
  if (end !== null && end <= start) throw new Error('结束时间必须晚于开始时间。');

  const args = [];
  if (start > 0) args.push('-ss', String(start));
  args.push('-i', input);
  if (end !== null) args.push('-t', String(end - start));
  args.push('-map', '0:a:0', '-vn', '-codec:a', streamCopy ? 'copy' : config.codec);
  if (!streamCopy) args.push(...config.codecArgs);
  args.push(output);
  return args;
}

/**
 * Build a conservative VAE extraction plan from ffprobe's first audio stream.
 * Stream-copy is allowed only when the source codec already matches the
 * requested output container/profile and no clip boundary was requested.
 */
export function planAudioExtraction({
  input,
  output,
  format,
  inputAudioCodec,
  inputDuration = null,
  startTime = '',
  endTime = ''
}) {
  const config = getAudioOutputConfig(format);
  const start = parseClipTime(startTime) ?? 0;
  const end = parseClipTime(endTime);
  if (end !== null && end <= start) throw new Error('结束时间必须晚于开始时间。');

  const sourceCodec = String(inputAudioCodec || '').toLowerCase();
  const noClip = start === 0 && end === null;
  const codecMatches = config.probeCodec
    ? sourceCodec === config.probeCodec
    : Boolean(config.probeCodecPrefix && sourceCodec.startsWith(config.probeCodecPrefix));
  const streamCopy = noClip && codecMatches;
  const duration = Number(inputDuration);
  const expectedDuration = end !== null
    ? end - start
    : Number.isFinite(duration) && duration > start ? duration - start : null;

  return Object.freeze({
    input,
    output,
    format: String(format).toLowerCase(),
    inputAudioCodec: sourceCodec,
    mode: streamCopy ? 'stream-copy' : 'transcode',
    streamCopy,
    expectedDuration,
    args: buildAudioConversionArgs({ input, output, format, startTime, endTime, streamCopy })
  });
}

/**
 * Validate the output's probed audio codec and duration before exposing a
 * download. Returns normalized metadata for logs/tests.
 */
export function validateAudioOutputProbe(probe, plan) {
  if (!probe || !Array.isArray(probe.streams)) throw new Error('无法读取输出音频信息。');
  const audio = probe.streams.find(stream => stream?.codec_type === 'audio');
  if (!audio) throw new Error('输出文件中没有有效音轨。');

  const config = getAudioOutputConfig(plan?.format);
  const codec = String(audio.codec_name || '').toLowerCase();
  const codecValid = config.probeCodec
    ? codec === config.probeCodec
    : Boolean(config.probeCodecPrefix && codec.startsWith(config.probeCodecPrefix));
  if (!codecValid) throw new Error('输出音频编码与所选格式不一致。');

  const duration = Number(probe.format?.duration ?? audio.duration);
  if (!Number.isFinite(duration) || duration <= 0) throw new Error('输出音频时长无效。');
  if (Number.isFinite(plan.expectedDuration) && plan.expectedDuration > 0) {
    const tolerance = Math.max(0.75, plan.expectedDuration * 0.05);
    if (Math.abs(duration - plan.expectedDuration) > tolerance) {
      throw new Error('输出音频时长与预期不符。');
    }
  }
  return Object.freeze({ codec, duration, channels: Number(audio.channels) || null, sampleRate: Number(audio.sample_rate) || null });
}

export function buildOutputFileName(inputName, format) {
  const config = getAudioOutputConfig(format);
  const base = String(inputName || 'audio').replace(/\.[^.]+$/, '') || 'audio';
  return base + '.' + config.extension;
}
