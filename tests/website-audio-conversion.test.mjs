import assert from 'node:assert/strict';
import {
  buildAudioConversionArgs,
  buildOutputFileName,
  getAudioOutputConfig,
  getWorkerFsThresholdBytes,
  parseClipTime,
  planAudioExtraction,
  validateAudioOutputProbe,
  shouldUseWorkerFs
} from '../audio-conversion.js';

assert.equal(parseClipTime('00:00:00'), 0);

const MiB = 1024 * 1024;
assert.equal(getWorkerFsThresholdBytes({ deviceMemoryGiB: 4, hardwareConcurrency: 8 }), 128 * MiB);
assert.equal(getWorkerFsThresholdBytes({ deviceMemoryGiB: 2, hardwareConcurrency: 4 }), 64 * MiB);
assert.equal(getWorkerFsThresholdBytes({ deviceMemoryGiB: 1, hardwareConcurrency: 2 }), 32 * MiB);
assert.equal(getWorkerFsThresholdBytes({ hardwareConcurrency: 8 }), 128 * MiB);
assert.equal(shouldUseWorkerFs(64 * MiB, { deviceMemoryGiB: 2, hardwareConcurrency: 4 }), true);
assert.equal(shouldUseWorkerFs(64 * MiB - 1, { deviceMemoryGiB: 2, hardwareConcurrency: 4 }), false);
assert.equal(shouldUseWorkerFs(1, { force: true }), true);

assert.equal(parseClipTime('01:02:03'), 3723);
assert.equal(parseClipTime(''), null);

assert.equal(getAudioOutputConfig('mp3').mimeType, 'audio/mpeg');
assert.equal(getAudioOutputConfig('wav').codec, 'pcm_s16le');
assert.equal(getAudioOutputConfig('flac').codec, 'flac');

const mp3 = buildAudioConversionArgs({
  input: 'input_video.mp4',
  output: 'output.mp3',
  format: 'mp3'
});
assert.deepEqual(mp3, ['-i', 'input_video.mp4', '-map', '0:a:0', '-vn', '-codec:a', 'libmp3lame', '-q:a', '2', 'output.mp3']);

const wav = buildAudioConversionArgs({
  input: 'input_video.mov',
  output: 'output.wav',
  format: 'wav',
  startTime: '00:00:10',
  endTime: '00:00:40'
});
assert.deepEqual(wav, ['-ss', '10', '-i', 'input_video.mov', '-t', '30', '-map', '0:a:0', '-vn', '-codec:a', 'pcm_s16le', 'output.wav']);

const flac = buildAudioConversionArgs({
  input: 'input_video.mkv',
  output: 'output.flac',
  format: 'flac',
  startTime: '00:01:00'
});
assert.deepEqual(flac, ['-ss', '60', '-i', 'input_video.mkv', '-map', '0:a:0', '-vn', '-codec:a', 'flac', 'output.flac']);


const copyMp3 = planAudioExtraction({
  input: 'source.mp3', output: 'copy.mp3', format: 'mp3',
  inputAudioCodec: 'mp3', inputDuration: 12.5
});
assert.equal(copyMp3.mode, 'stream-copy');
assert.deepEqual(copyMp3.args, ['-i', 'source.mp3', '-map', '0:a:0', '-vn', '-codec:a', 'copy', 'copy.mp3']);
assert.equal(copyMp3.expectedDuration, 12.5);

const copyWav = planAudioExtraction({
  input: 'source.wav', output: 'copy.wav', format: 'wav',
  inputAudioCodec: 'pcm_s24le', inputDuration: 8
});
assert.equal(copyWav.mode, 'stream-copy');

const transcodeAac = planAudioExtraction({
  input: 'source.mp4', output: 'audio.mp3', format: 'mp3',
  inputAudioCodec: 'aac', inputDuration: 10
});
assert.equal(transcodeAac.mode, 'transcode');
assert.equal(transcodeAac.args.includes('libmp3lame'), true);

const clippedMp3 = planAudioExtraction({
  input: 'source.mp3', output: 'clip.mp3', format: 'mp3',
  inputAudioCodec: 'mp3', inputDuration: 12.5,
  startTime: '00:00:02', endTime: '00:00:07'
});
assert.equal(clippedMp3.mode, 'transcode');
assert.equal(clippedMp3.expectedDuration, 5);

const validated = validateAudioOutputProbe({
  format: { duration: '5.02' },
  streams: [{ codec_type: 'audio', codec_name: 'mp3', channels: 1, sample_rate: '44100' }]
}, clippedMp3);
assert.equal(validated.codec, 'mp3');
assert.equal(validated.channels, 1);
assert.equal(validated.sampleRate, 44100);
assert.throws(() => validateAudioOutputProbe({
  format: { duration: '5.02' },
  streams: [{ codec_type: 'audio', codec_name: 'aac' }]
}, clippedMp3), /编码与所选格式不一致/);
assert.throws(() => validateAudioOutputProbe({
  format: { duration: '20' },
  streams: [{ codec_type: 'audio', codec_name: 'mp3' }]
}, clippedMp3), /时长与预期不符/);

assert.equal(buildOutputFileName('concert.final.mp4', 'flac'), 'concert.final.flac');
assert.throws(() => parseClipTime('99:99:99'), /剪辑时间无效/);
assert.throws(() => parseClipTime('not-a-time'), /HH:MM:SS/);
assert.throws(() => getAudioOutputConfig('aac'), /不支持/);
assert.throws(() => buildAudioConversionArgs({
  input: 'in.mp4', output: 'out.mp3', format: 'mp3',
  startTime: '00:00:30', endTime: '00:00:30'
}), /结束时间必须晚于开始时间/);

console.log('PASS: website audio format and clip-range tests.');
