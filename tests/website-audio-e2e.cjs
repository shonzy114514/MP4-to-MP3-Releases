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
  const requireVaeProbe = process.env.REQUIRE_VAE_PROBE === '1';
  const vaeModes = [];
  let vaeOutputValidated = 0;
  const ffmpegLogs = [];
  page.on('pageerror', error => console.error('PAGE ERROR:', error.message));
  page.on('console', message => {
    const text = message.text();
    if (text.startsWith('[FFmpeg]')) {
      ffmpegLogs.push(text);
      console.log(text);
    }
    if (message.type() === 'error') console.error('BROWSER ERROR:', text);
    const match = text.match(/\[VAE\] plan=(stream-copy|transcode)/);
    if (match) vaeModes.push(match[1]);
    if (text.includes('[VAE] output validated')) vaeOutputValidated++;
  });

  try {
    const testUrl = new URL(baseUrl);
    testUrl.searchParams.set('testWorkerFs', '1');
    testUrl.searchParams.set('debugFFmpeg', '1');
    let workerFsMounted = false;
    page.on('console', message => {
      if (message.text().includes('WORKERFS input mounted')) workerFsMounted = true;
    });
    await page.goto(testUrl.toString(), { waitUntil: 'domcontentloaded' });

    // Exercise the responsive layout at the same 400x744 viewport used for manual review.
    await page.setViewportSize({ width: 400, height: 744 });
    const mobileLayout = await page.evaluate(() => ({
      viewport: window.innerWidth,
      document: document.documentElement.scrollWidth,
      card: document.querySelector('#converter')?.getBoundingClientRect().width,
      dropHeight: document.querySelector('.drop')?.getBoundingClientRect().height,
      controls: [...document.querySelectorAll('.export-options select,.export-options input')].map(node => node.getBoundingClientRect().height),
      favicon: document.querySelector('link[rel="icon"]')?.href || ''
    }));
    if (mobileLayout.document > mobileLayout.viewport) {
      throw new Error('Mobile layout has horizontal overflow at 400px: ' + JSON.stringify(mobileLayout));
    }
    if (!mobileLayout.card || mobileLayout.card > mobileLayout.viewport || mobileLayout.dropHeight < 96) {
      throw new Error('Mobile converter card or file drop target is not sized correctly: ' + JSON.stringify(mobileLayout));
    }
    if (mobileLayout.controls.some(height => height < 44)) {
      throw new Error('Mobile form controls are smaller than the 44px touch target: ' + JSON.stringify(mobileLayout));
    }
    if (!mobileLayout.favicon.startsWith('data:image/svg+xml')) {
      throw new Error('The branded SVG favicon is missing or invalid.');
    }
    await page.setViewportSize({ width: 1365, height: 900 });
    const desktopLayout = await page.evaluate(() => ({
      viewport: window.innerWidth,
      document: document.documentElement.scrollWidth,
      card: document.querySelector('#converter')?.getBoundingClientRect().width
    }));
    if (desktopLayout.document > desktopLayout.viewport || !desktopLayout.card) {
      throw new Error('Desktop layout has horizontal overflow or a missing converter: ' + JSON.stringify(desktopLayout));
    }
    await page.setViewportSize({ width: 400, height: 744 });
    console.log('PASS: responsive 400px mobile and 1365px desktop layout, touch targets, and branded favicon.');
    await page.locator('#file').setInputFiles(fixture);
    await page.locator('#clip-start').fill('00:00:01');
    await page.locator('#clip-end').fill('00:00:03');

    for (const format of ['mp3', 'wav', 'flac']) {
      await page.locator('#output-format').selectOption(format);
      await page.locator('#convert').click();
      try {
        await page.waitForFunction(() => document.querySelector('#status')?.textContent?.startsWith('转换完成！'), null, { timeout: 120000 });
      } catch (error) {
        throw new Error('Browser conversion did not complete. Recent FFmpeg log:\n' + ffmpegLogs.slice(-40).join('\n') + '\n' + (error?.message || String(error)));
      }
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

    if (requireVaeProbe && (vaeModes.filter(mode => mode === 'transcode').length < 3 || vaeOutputValidated < 3)) {
      throw new Error('The 0.13 VAE probe/plan/output-validation path did not run for all three output formats.');
    }

    const mp3Fixture = process.env.WEBSITE_MP3_FIXTURE;
    if (mp3Fixture) {
      if (!fs.existsSync(mp3Fixture)) throw new Error('Missing MP3 stream-copy fixture: ' + mp3Fixture);
      const copyPage = await browser.newPage({ acceptDownloads: true });
      let copyMode = null;
      let copyValidated = false;
      copyPage.setDefaultTimeout(120000);
      copyPage.on('console', message => {
        const text = message.text();
        const match = text.match(/\[VAE\] plan=(stream-copy|transcode)/);
        if (match) copyMode = match[1];
        if (text.includes('[VAE] output validated')) copyValidated = true;
        if (message.type() === 'error') console.error('STREAM COPY BROWSER ERROR:', text);
      });
      try {
        const copyUrl = new URL(baseUrl);
        copyUrl.searchParams.set('debugFFmpeg', '1');
        await copyPage.goto(copyUrl.toString(), { waitUntil: 'domcontentloaded' });
        await copyPage.locator('#file').setInputFiles(mp3Fixture);
        await copyPage.locator('#output-format').selectOption('mp3');
        await copyPage.locator('#convert').click();
        await copyPage.waitForFunction(() => document.querySelector('#status')?.textContent?.startsWith('转换完成！'), null, { timeout: 120000 });
        if (requireVaeProbe && (copyMode !== 'stream-copy' || !copyValidated)) {
          throw new Error('The MP3-to-MP3 direct stream-copy plan or output validation did not run.');
        }
        const [copyDownload] = await Promise.all([
          copyPage.waitForEvent('download'),
          copyPage.locator('#download').click()
        ]);
        const copyOutput = '/tmp/website-direct-copy.mp3';
        await copyDownload.saveAs(copyOutput);
        const copyDuration = Number(execFileSync('ffprobe', [
          '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', copyOutput
        ], { encoding: 'utf8' }).trim());
        if (!Number.isFinite(copyDuration) || copyDuration <= 0) throw new Error('Direct-copy output is not a valid MP3 file.');
        console.log('PASS: MP3-to-MP3 ' + (copyMode || 'legacy') + ' path produced a valid ' + copyDuration.toFixed(2) + 's MP3.');
      } finally {
        await copyPage.close();
      }
    } else if (requireVaeProbe) {
      throw new Error('The VAE candidate test requires WEBSITE_MP3_FIXTURE to verify direct stream-copy.');
    }

    await page.locator('#clip-start').fill('00:00:03');
    await page.locator('#clip-end').fill('00:00:02');
    await page.locator('#convert').click();
    await page.waitForFunction(() => document.querySelector('#status')?.textContent?.startsWith('转换失败：'));
    const downloadVisible = await page.locator('#download').evaluate(element => getComputedStyle(element).display !== 'none');
    if (downloadVisible) throw new Error('Invalid reversed clip range unexpectedly exposed a download.');
    if (!workerFsMounted) throw new Error('The forced WORKERFS test path was not exercised.');
    console.log('PASS: the forced WORKERFS mount path works with the small multi-track fixture.');
    console.log('PASS: browser rejects a reversed clip range without exposing an output download.');

    const largeFixture = process.env.WEBSITE_LARGE_FIXTURE;
    if (!largeFixture || !fs.existsSync(largeFixture)) {
      throw new Error('Missing real large-file fixture: set WEBSITE_LARGE_FIXTURE.');
    }
    const largeSize = fs.statSync(largeFixture).size;
    if (largeSize < 128 * 1024 * 1024) {
      throw new Error('Large-file fixture is below the automatic WORKERFS threshold: ' + largeSize);
    }

    const largePage = await browser.newPage({ acceptDownloads: true });
    let largeWorkerFsMounted = false;
    let largeVaeMode = null;
    let largeVaeValidated = false;
    largePage.setDefaultTimeout(120000);
    largePage.on('console', message => {
      const text = message.text();
      if (text.includes('WORKERFS input mounted')) largeWorkerFsMounted = true;
      const match = text.match(/\[VAE\] plan=(stream-copy|transcode)/);
      if (match) largeVaeMode = match[1];
      if (text.includes('[VAE] output validated')) largeVaeValidated = true;
      if (message.type() === 'error') console.error('LARGE FILE BROWSER ERROR:', text);
    });
    try {
      // No testWorkerFs override: the real 128 MiB threshold must select WORKERFS.
      const largeUrl = new URL(baseUrl);
      // Enable diagnostic console messages only; do not force the WORKERFS path.
      // This lets the test observe the automatic threshold decision separately.
      largeUrl.searchParams.set('debugFFmpeg', '1');
      await largePage.goto(largeUrl.toString(), { waitUntil: 'domcontentloaded' });
      await largePage.locator('#file').setInputFiles(largeFixture);
      await largePage.locator('#convert').click();
      await largePage.waitForFunction(
        () => document.querySelector('#status')?.textContent?.startsWith('转换完成！'),
        null,
        { timeout: 120000 }
      );
      const [largeDownload] = await Promise.all([
        largePage.waitForEvent('download'),
        largePage.locator('#download').click()
      ]);
      const largeOutput = '/tmp/website-large-e2e.mp3';
      await largeDownload.saveAs(largeOutput);
      const largeDuration = Number(execFileSync('ffprobe', [
        '-v', 'error', '-show_entries', 'format=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1', largeOutput
      ], { encoding: 'utf8' }).trim());
      if (!Number.isFinite(largeDuration) || largeDuration < 19.5 || largeDuration > 20.5) {
        throw new Error('Large-file output duration outside expected ~20 seconds: ' + largeDuration);
      }
      if (!largeWorkerFsMounted) {
        throw new Error('A real input larger than 128 MiB did not automatically use WORKERFS.');
      }
      if (requireVaeProbe && (largeVaeMode !== 'transcode' || !largeVaeValidated)) {
        throw new Error('The large-file conversion did not pass the VAE probe/plan/output-validation path.');
      }
      console.log('PASS: ' + largeSize + '-byte MP4 automatically used WORKERFS and produced a valid ' + largeDuration.toFixed(2) + 's MP3.');
    } finally {
      await largePage.close();
    }
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
