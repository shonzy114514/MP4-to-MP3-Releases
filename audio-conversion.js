const FORMATS = Object.freeze({
  mp3: Object.freeze({
    extension: 'mp3',
    mimeType: 'audio/mpeg',
    codec: 'libmp3lame',
    codecArgs: Object.freeze(['-q:a', '2'])
  }),
  wav: Object.freeze({
    extension: 'wav',
    mimeType: 'audio/wav',
    codec: 'pcm_s16le',
    codecArgs: Object.freeze([])
  }),
  flac: Object.freeze({
    extension: 'flac',
    mimeType: 'audio/flac',
    codec: 'flac',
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

export function buildAudioConversionArgs({ input, output, format, startTime = '', endTime = '' }) {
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
  args.push('-map', '0:a:0', '-vn', '-codec:a', config.codec, ...config.codecArgs, output);
  return args;
}

export function buildOutputFileName(inputName, format) {
  const config = getAudioOutputConfig(format);
  const base = String(inputName || 'audio').replace(/\.[^.]+$/, '') || 'audio';
  return base + '.' + config.extension;
}
