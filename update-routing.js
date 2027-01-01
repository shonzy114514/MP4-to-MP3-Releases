export function isHttpsUrl(value) {
  try {
    const url = new URL(value);
    return url.protocol === 'https:' &&
      url.username === '' && url.password === '' &&
      (url.port === '' || url.port === '443');
  } catch {
    return false;
  }
}

export function isValidUpdateHost(value) {
  if (typeof value !== 'string') return false;
  const host = value.trim().toLowerCase();
  return host.length <= 253 &&
    /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(?:\.(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?))*$/.test(host);
}

export async function fetchJsonFromSources(urls, validate, isTrustedUpdateUrl, fetchImpl = fetch) {
  const failures = [];
  const valid = [];

  for (const url of urls) {
    for (let attempt = 1; attempt <= 2; attempt++) {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 15000);
      try {
        const response = await fetchImpl(url, {
          cache: 'no-store',
          signal: controller.signal
        });
        if (!response.ok) throw new Error('HTTP ' + response.status);
        if (!isTrustedUpdateUrl(response.url)) {
          throw new Error('Update manifest redirected to an untrusted host');
        }

        const value = await response.json();
        if (!Number.isSafeInteger(value?.versionCode) || value.versionCode < 0) {
          throw new Error('Manifest versionCode is missing or invalid');
        }
        if (!validate(value)) {
          throw new Error('Metadata is incomplete or contains an untrusted URL');
        }

        valid.push(value);
        break;
      } catch (error) {
        failures.push(url + ' (' + attempt + '): ' + (error?.message || String(error)));
      } finally {
        clearTimeout(timer);
      }
    }
  }

  if (valid.length === 0) {
    throw new Error('所有更新清单源均不可用或内容无效：' + failures.join('；'));
  }

  // Keep source priority on ties, but never let a stale mirror hide a newer release.
  return valid.reduce((best, candidate) =>
    candidate.versionCode > best.versionCode ? candidate : best
  );
}
