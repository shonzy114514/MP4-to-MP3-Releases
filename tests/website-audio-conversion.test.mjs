import assert from 'node:assert/strict';
import {
  buildAudioConversionArgs,
  buildOutputFileName,
  getAudioOutputConfig,
  parseClipTime
} from '../audio-conversion.js';

assert.equal(parseClipTime('00:00:00'), 0);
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

assert.equal(buildOutputFileName('concert.final.mp4', 'flac'), 'concert.final.flac');
assert.throws(() => parseClipTime('99:99:99'), /剪辑时间无效/);
assert.throws(() => parseClipTime('not-a-time'), /HH:MM:SS/);
assert.throws(() => getAudioOutputConfig('aac'), /不支持/);
assert.throws(() => buildAudioConversionArgs({
  input: 'in.mp4', output: 'out.mp3', format: 'mp3',
  startTime: '00:00:30', endTime: '00:00:30'
}), /结束时间必须晚于开始时间/);

console.log('PASS: website audio format and clip-range tests.');
