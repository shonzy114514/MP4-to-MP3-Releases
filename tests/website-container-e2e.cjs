const { chromium } = require('playwright');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');

(async () => {
  const baseUrl = process.env.WEBSITE_BASE_URL || 'http://127.0.0.1:4175/';
  const fixtures = [
    { path: process.env.WEBM_FIXTURE, label: 'WebM VP9/Opus' },
    { path: process.env.MKV_FIXTURE, label: 'MKV H.264/AAC' },
    { path: process.env.MOV_FIXTURE, label: 'MOV H.264/AAC' }
  ];
  if (fixtures.some(item => !item.path || !fs.existsSync(item.path))) {
    throw new Error('One or more generated container fixtures are missing.');
  }
  const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
  try {
    for (const fixture of fixtures) {
      const page = await browser.newPage({ acceptDownloads: true });
      page.setDefaultTimeout(120000);
      const modes = [];
      let validated = false;
      const pageErrors = [];
      const consoleErrors = [];
      page.on('pageerror', error => pageErrors.push(error.message));
      page.on('console', message => {
        if (message.type() === 'error') consoleErrors.push(message.text());
        const text = message.text();
        const match = text.match(/\[VAE\] plan=(stream-copy|transcode)/);
        if (match) modes.push(match[1]);
        if (text.includes('[VAE] output validated')) validated = true;
      });
      try {
        const url = new URL(baseUrl);
        url.searchParams.set('debugFFmpeg', '1');
        await page.goto(url.toString(), { waitUntil: 'domcontentloaded' });
        await page.locator('#file').setInputFiles(fixture.path);
        await page.locator('#clip-start').fill('00:00:01');
        await page.locator('#clip-end').fill('00:00:03');
        await page.locator('#output-format').selectOption('mp3');
        await page.locator('#convert').click();
        try {
          await page.waitForFunction(
            () => document.querySelector('#status')?.textContent?.startsWith('转换完成！'),
            null,
            { timeout: 120000 }
          );
        } catch (error) {
          const currentStatus = await page.locator('#status').textContent().catch(() => '<unavailable>');
          throw new Error(fixture.label + ': conversion did not complete; status=' + currentStatus +
            '; VAE modes=' + modes.join(',') + '; pageErrors=' + pageErrors.join(' | ') +
            '; consoleErrors=' + consoleErrors.join(' | ') + '; wait=' + error.message);
        }
        if (!modes.includes('transcode') || !validated) {
          const currentStatus = await page.locator('#status').textContent().catch(() => '<unavailable>');
          throw new Error(fixture.label + ': VAE transcode/output validation missing; status=' + currentStatus +
            '; VAE modes=' + modes.join(',') + '; pageErrors=' + pageErrors.join(' | ') +
            '; consoleErrors=' + consoleErrors.join(' | '));
        }
        const [download] = await Promise.all([
          page.waitForEvent('download'),
          page.locator('#download').click()
        ]);
        const output = '/tmp/container-' + fixture.label.toLowerCase().replace(/[^a-z0-9]+/g, '-') + '.mp3';
        await download.saveAs(output);
        const probe = JSON.parse(execFileSync('ffprobe', [
          '-v', 'error', '-show_entries', 'format=duration:stream=codec_name,codec_type',
          '-of', 'json', output
        ], { encoding: 'utf8' }));
        const duration = Number(probe.format?.duration);
        if (!probe.streams?.some(stream => stream.codec_type === 'audio' && stream.codec_name === 'mp3')) {
          throw new Error(fixture.label + ': output does not contain an MP3 audio stream.');
        }
        if (!Number.isFinite(duration) || duration < 1.7 || duration > 2.4) {
          throw new Error(fixture.label + ': expected ~2s clipped output, got ' + duration);
        }
        if (pageErrors.length) throw new Error(fixture.label + ': page errors: ' + pageErrors.join('; '));
        console.log('PASS: browser ' + fixture.label + ' input produced validated ' + duration.toFixed(2) + 's MP3 through VAE transcode.');
      } finally {
        await page.close();
      }
    }
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
