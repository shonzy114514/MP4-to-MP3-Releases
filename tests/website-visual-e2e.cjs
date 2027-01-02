const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');

(async () => {
  const baseUrl = process.env.WEBSITE_BASE_URL || 'http://127.0.0.1:4173/';
  const outputDir = process.env.WEBSITE_SCREENSHOT_DIR || '/tmp/website-visual';
  fs.mkdirSync(outputDir, { recursive: true });

  const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
  const page = await browser.newPage({ viewport: { width: 1365, height: 900 }, deviceScaleFactor: 1 });
  page.setDefaultTimeout(30000);
  const pageErrors = [];
  page.on('pageerror', error => pageErrors.push(error.message));

  try {
    await page.goto(baseUrl, { waitUntil: 'domcontentloaded' });
    await page.evaluate(() => document.fonts.ready);
    const inspect = () => {
      const rect = selector => {
        const element = document.querySelector(selector);
        if (!element) return null;
        const box = element.getBoundingClientRect();
        return { x: Math.round(box.x), y: Math.round(box.y), width: Math.round(box.width), height: Math.round(box.height) };
      };
      return {
        title: document.title,
        viewport: window.innerWidth,
        documentWidth: document.documentElement.scrollWidth,
        brand: document.querySelector('.brand')?.textContent?.trim() || null,
        converter: rect('#converter'),
        androidDownloads: rect('#android-downloads'),
        windowsDownloads: rect('#windows-downloads'),
        drop: rect('.drop'),
        controls: [...document.querySelectorAll('.export-options select,.export-options input')].map(element => Math.round(element.getBoundingClientRect().height)),
        networkNoticeCount: [...document.querySelectorAll('.downloads .version')].filter(element => element.textContent.includes('网络连接提示：更新下载可能受到 VPN、代理或网络线路影响。')).length,
        favicon: document.querySelector('link[rel="icon"]')?.href || '',
        reducedMotion: getComputedStyle(document.querySelector('.actions button')).transitionDuration
      };
    };

    const desktop = await page.evaluate(inspect);
    if (desktop.documentWidth > desktop.viewport + 1) throw new Error('Desktop horizontal overflow: ' + JSON.stringify(desktop));
    if (!desktop.converter || !desktop.androidDownloads || !desktop.windowsDownloads ||
        desktop.brand !== 'VIDEO AUDIO EXTRACTOR · WEB' || !desktop.favicon.startsWith('data:image/svg+xml')) {
      throw new Error('Desktop page is missing a required converter/download/branding element: ' + JSON.stringify(desktop));
    }
    await page.screenshot({ path: path.join(outputDir, 'website-desktop.png'), fullPage: true });

    await page.setViewportSize({ width: 400, height: 744 });
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.waitForTimeout(150);
    const mobile = await page.evaluate(inspect);
    if (mobile.documentWidth > mobile.viewport + 1 || !mobile.converter || mobile.converter.width > mobile.viewport) {
      throw new Error('Mobile horizontal overflow or converter sizing issue: ' + JSON.stringify(mobile));
    }
    if (!mobile.drop || mobile.drop.height < 96 || mobile.controls.some(height => height < 44)) {
      throw new Error('Mobile touch targets are too small: ' + JSON.stringify(mobile));
    }
    if (mobile.networkNoticeCount !== 2) {
      throw new Error('Expected network guidance in both client download cards: ' + JSON.stringify(mobile));
    }
    if (mobile.reducedMotion !== '0s') {
      throw new Error('Reduced-motion preference is not respected: ' + mobile.reducedMotion);
    }
    await page.screenshot({ path: path.join(outputDir, 'website-mobile.png'), fullPage: true });

    if (pageErrors.length) throw new Error('Page errors: ' + pageErrors.join('; '));
    console.log('PASS: rendered desktop/mobile layouts, converter, client downloads, touch targets, network guidance, favicon and reduced-motion behavior.');
    console.log(JSON.stringify({ desktop, mobile }, null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
