import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fetchJsonFromSources, isHttpsUrl, isValidUpdateHost } from '../update-routing.js';

const websiteHtml = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
assert.ok(websiteHtml.includes('网络连接提示：更新下载可能受到 VPN、代理或网络线路影响。若下载失败或速度异常，可尝试切换网络，或调整 VPN/代理设置后重试；关闭 VPN 并不保证一定能解决问题。'), 'Web page must contain the exact VPN/proxy/network update guidance.');

const domestic = 'https://mirror.example/latest.json';
const github = 'https://raw.githubusercontent.com/example/project/main/latest.json';
const trusted = value => {
  try {
    const url = new URL(value);
    return isHttpsUrl(value) &&
      (url.hostname === 'mirror.example' || url.hostname === 'raw.githubusercontent.com');
  } catch {
    return false;
  }
};
const validMetadata = value => Boolean(value.versionName && value.apkUrl);

function response(url, value, options = {}) {
  return {
    ok: options.ok ?? true,
    status: options.status ?? 200,
    url: options.finalUrl ?? url,
    async json() { return value; }
  };
}

// URL and host policy is shared with the production website module.
{
  assert.equal(isHttpsUrl('https://mirror.example/latest.json'), true);
  assert.equal(isHttpsUrl('https://mirror.example:443/latest.json'), true);
  assert.equal(isHttpsUrl('https://mirror.example:8443/latest.json'), false);
  assert.equal(isHttpsUrl('http://mirror.example/latest.json'), false);
  assert.equal(isHttpsUrl('https://user:pass@mirror.example/latest.json'), false);
  assert.equal(isValidUpdateHost('cdn.example.net'), true);
  assert.equal(isValidUpdateHost('cdn.example.net:8443'), false);
  assert.equal(isValidUpdateHost('cdn.example.net/path'), false);
  assert.equal(isValidUpdateHost('-invalid.example'), false);
}

// A stale but otherwise valid domestic manifest must not mask a newer GitHub release.
{
  const calls = [];
  const selected = await fetchJsonFromSources(
    [domestic, github],
    validMetadata,
    trusted,
    async url => {
      calls.push(url);
      return response(url, {
        versionCode: url === domestic ? 12 : 13,
        versionName: url === domestic ? '1.6.0' : '1.6.1',
        apkUrl: 'https://raw.githubusercontent.com/example/project/apk'
      });
    }
  );
  assert.equal(selected.versionCode, 13);
  assert.deepEqual(calls, [domestic, github]);
}

// Equal versions preserve source priority, so the domestic mirror remains preferred.
{
  const selected = await fetchJsonFromSources(
    [domestic, github],
    validMetadata,
    trusted,
    async url => response(url, {
      versionCode: 13,
      versionName: url === domestic ? 'domestic' : 'github',
      apkUrl: 'https://raw.githubusercontent.com/example/project/apk'
    })
  );
  assert.equal(selected.versionName, 'domestic');
}

// An untrusted redirect is rejected and retried; a valid backup source is still usable.
{
  const attempts = new Map();
  const selected = await fetchJsonFromSources(
    [domestic, github],
    validMetadata,
    trusted,
    async url => {
      attempts.set(url, (attempts.get(url) || 0) + 1);
      if (url === domestic) {
        return response(url, {}, { finalUrl: 'https://attacker.example/latest.json' });
      }
      return response(url, {
        versionCode: 14,
        versionName: '1.6.2',
        apkUrl: 'https://raw.githubusercontent.com/example/project/apk'
      });
    }
  );
  assert.equal(selected.versionCode, 14);
  assert.equal(attempts.get(domestic), 2);
  assert.equal(attempts.get(github), 1);
}

// Invalid or missing version codes are never accepted.
{
  await assert.rejects(
    fetchJsonFromSources(
      [domestic],
      validMetadata,
      trusted,
      async url => response(url, {
        versionCode: 'not-a-number',
        versionName: 'invalid',
        apkUrl: 'https://raw.githubusercontent.com/example/project/apk'
      })
    ),
    /所有更新清单源均不可用或内容无效/
  );
}

// Non-standard HTTPS ports are not trusted even when the hostname is otherwise allowed.
{
  const attempts = new Map();
  const selected = await fetchJsonFromSources(
    [domestic, github],
    validMetadata,
    trusted,
    async url => {
      attempts.set(url, (attempts.get(url) || 0) + 1);
      if (url === domestic) {
        return response(url, {}, { finalUrl: 'https://mirror.example:8443/latest.json' });
      }
      return response(url, {
        versionCode: 15,
        versionName: '1.6.3',
        apkUrl: 'https://raw.githubusercontent.com/example/project/apk'
      });
    }
  );
  assert.equal(selected.versionCode, 15);
  assert.equal(attempts.get(domestic), 2);
  assert.equal(attempts.get(github), 1);
}

console.log('PASS: 6 website update-source routing tests and exact network guidance check.');
