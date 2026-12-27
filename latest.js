// Until the entire stable release is ready, every link opens GitHub's latest release page.
(async () => {
  const repo = 'seedhost/seedhost';
  try {
    const response = await fetch(`https://api.github.com/repos/${repo}/releases/latest`, {
      credentials: 'omit', referrerPolicy: 'no-referrer', cache: 'no-cache', signal: AbortSignal.timeout(5000)
    });
    if (!response.ok) return;
    const {tag_name: tag, draft, prerelease, assets} = await response.json();
    if (draft !== false || prerelease !== false || !/^v\d+\.\d+\.\d+$/.test(tag) || !Array.isArray(assets)) return;
    const prefix = `SeedHost-${tag.slice(1)}-`;
    const files = {win: prefix+'win32-x64-setup.exe', zip: prefix+'win32-x64.zip', linux: prefix+'linux-x64.tar.gz', sums: 'SHA256SUMS.txt'};
    const ready = new Map(assets.filter(a => a.state === 'uploaded' && a.size > 0).map(a => [a.name,a.size]));
    if (!Object.values(files).every(name => ready.has(name))) return;
    for (const link of document.querySelectorAll('a[data-asset]')) {
      const name = files[link.dataset.asset];
      link.href = `https://github.com/${repo}/releases/download/${tag}/${name}`;
      const meta = link.closest('.osc')?.querySelector('.meta');
      if (meta) meta.append(` · ${Math.round(ready.get(name)/1048576)} MiB`);
    }
    for (const label of document.querySelectorAll('[data-version]')) label.textContent = tag;
  } catch { /* Blocked or rate-limited API: keep the latest stable release links. */ }
})();
