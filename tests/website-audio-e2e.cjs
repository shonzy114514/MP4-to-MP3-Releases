const { chromium } = require('playwright');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');

(async () => {
  const fixture = process.env.WEBSITE_FIXTURE || '/tmp/website-fixture.mp4';
  const baseUrl = process.env.WEBSITE_BASE_URL || 'http://127.0.0.1:4173/';
  if (!fs.existsSync(fixture)) throw new Error('Missing generated media fixture: ' + fixture);

  const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
  const page = await browser.newPage({ acceptDownloads: true });
  page.setDefaultTimeout(120000);
  page.on('pageerror', error => console.error('PAGE ERROR:', error.message));
  page.on('console', message => {
    if (message.type() === 'error') console.error('BROWSER ERROR:', message.text());
  });

  try {
    const testUrl = new URL(baseUrl);
    testUrl.searchParams.set('testWorkerFs', '1');
    let workerFsMounted = false;
    page.on('console', message => {
      if (message.text().includes('WORKERFS input mounted')) workerFsMounted = true;
    });
    await page.goto(testUrl.toString(), { waitUntil: 'domcontentloaded' });
    await page.locator('#file').setInputFiles(fixture);
    await page.locator('#clip-start').fill('00:00:01');
    await page.locator('#clip-end').fill('00:00:03');

    for (const format of ['mp3', 'wav', 'flac']) {
      await page.locator('#output-format').selectOption(format);
      await page.locator('#convert').click();
      await page.waitForFunction(() => document.querySelector('#status')?.textContent?.startsWith('转换完成！'), null, { timeout: 120000 });
      const [download] = await Promise.all([
        page.waitForEvent('download'),
        page.locator('#download').click()
      ]);
      const output = '/tmp/website-e2e.' + format;
      await download.saveAs(output);
      const duration = Number(execFileSync('ffprobe', [
        '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', output
      ], { encoding: 'utf8' }).trim());
      if (!Number.isFinite(duration) || duration < 1.7 || duration > 2.4) {
        throw new Error(format + ' clip duration outside expected ~2 seconds: ' + duration);
      }
      const pcm = execFileSync('ffmpeg', ['-v', 'error', '-i', output, '-f', 'f32le', '-ac', '1', '-ar', '8000', 'pipe:1'], { maxBuffer: 4 * 1024 * 1024 });
      const sampleCount = Math.floor(pcm.length / 4);
      const tonePower = frequency => {
        const k = Math.round(sampleCount * frequency / 8000);
        const omega = 2 * Math.PI * k / sampleCount;
        const coefficient = 2 * Math.cos(omega);
        let previous = 0, previous2 = 0;
        for (let i = 0; i < sampleCount; i++) {
          const current = pcm.readFloatLE(i * 4) + coefficient * previous - previous2;
          previous2 = previous;
          previous = current;
        }
        return previous2 * previous2 + previous * previous - coefficient * previous * previous2;
      };
      const firstTrackPower = tonePower(440);
      const secondTrackPower = tonePower(880);
      if (firstTrackPower < secondTrackPower * 5) {
        throw new Error(format + ' output did not preserve the first 440 Hz audio stream (440 Hz power=' + firstTrackPower + ', 880 Hz power=' + secondTrackPower + ').');
      }
      console.log('PASS: browser ' + format.toUpperCase() + ' conversion produced a ' + duration.toFixed(2) + 's clip and selected the first 440 Hz audio stream.');
      await page.locator('#reset').click();
      await page.locator('#file').setInputFiles(fixture);
      await page.locator('#clip-start').fill('00:00:01');
      await page.locator('#clip-end').fill('00:00:03');
    }

    await page.locator('#clip-start').fill('00:00:03');
    await page.locator('#clip-end').fill('00:00:02');
    await page.locator('#convert').click();
    await page.waitForFunction(() => document.querySelector('#status')?.textContent?.startsWith('转换失败：'));
    const downloadVisible = await page.locator('#download').evaluate(element => getComputedStyle(element).display !== 'none');
    if (downloadVisible) throw new Error('Invalid reversed clip range unexpectedly exposed a download.');
    if (!workerFsMounted) throw new Error('The browser conversion did not exercise the WORKERFS input path.');
    console.log('PASS: large-file input mount (WORKERFS) was exercised in the browser test.');
    console.log('PASS: browser rejects a reversed clip range without exposing an output download.');
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
