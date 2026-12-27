// Captures every app screenshot on the site from a local SeedHost 1.1.7+ checkout (npm run build first).
// Usage: SEEDHOST_REPO=/path/to/seedhost node studio/capture.mjs, then python studio/shots.py to write the .webp files.
import { readFileSync, writeFileSync, mkdirSync, mkdtempSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import path from 'node:path';

const studioDir = path.dirname(fileURLToPath(import.meta.url));
const webRoot = path.dirname(studioDir);
const appRoot = path.resolve(process.env.SEEDHOST_REPO || path.join(webRoot, '..', 'seedhost'));
const outDir = path.join(studioDir, 'out');
mkdirSync(outDir, { recursive: true });
const profileRoot = mkdtempSync(path.join(tmpdir(), 'seedhost-capture-'));

const appRequire = createRequire(path.join(appRoot, 'package.json'));
const { _electron: electron } = appRequire('playwright');
const { context, openTab } = await import(pathToFileURL(path.join(appRoot, 'tools/desktop-feature-qa-check.mjs')));
const base = readFileSync(path.join(appRoot, 'tools/redesign-baseline.mjs'), 'utf8');
const helpers = base.slice(base.indexOf('const PIN ='), base.indexOf('const sharingGroup ='));
const { keepOnline, keepStatus, running } = new Function('openTab', helpers + '\nreturn {keepOnline,keepStatus,running}')(openTab);

const { version: appVersion } = JSON.parse(readFileSync(path.join(appRoot, 'package.json'), 'utf8'));
const env = { ...process.env };
delete env.ELECTRON_RUN_AS_NODE;
const app = await electron.launch({
  executablePath: appRequire('electron'),
  args: [path.join(appRoot, 'tools/dashboard-fixture-main.cjs'), '--profile-root=' + path.join(profileRoot, 'profile'), '--mute-audio'],
  env,
  cwd: appRoot,
});
const page = await app.firstWindow();
page.setDefaultTimeout(12000);
const errors = [];
page.on('pageerror', e => errors.push(e.message));
await page.waitForLoadState('domcontentloaded');
await page.waitForFunction(() => document.querySelector('#splash')?.hidden === true, null, { timeout: 15000 });
const size = [1180, 800];
const q = context({ app, page, root: profileRoot, theme: 'dark', size });

const mods = JSON.parse(readFileSync(path.join(studioDir, 'details.json'), 'utf8'));
for (const m of mods) {
  await page.route(m.iconUrl, route => route.fulfill({ path: path.join(studioDir, 'icons', m.slug), contentType: m.type }));
}

const addr = 'mossy-hollow.example';

function scene(who, phase) {
  return f => {
    const live = phase === 'running';
    const away = phase === 'away';
    const other = who === 'Maya' ? 'Theo' : 'Maya';
    keepOnline('member', keepStatus({ mode: 'address', keptBy: 'Always-on device', youOwn: false, address: addr, addressState: 'reachable' }), { hosting: away ? 'bob' : null })(f);
    f.state.version = appVersion;
    f.accountStatus.username = who;
    f.accountFriends = [{ username: other, since: 1720000000000 }];
    f.accountProfiles = { [who]: { username: who, color: who === 'Maya' ? 'sprout' : 'ocean' }, [other]: { username: other, color: who === 'Theo' ? 'sprout' : 'ocean' } };
    f.accountFriendRequests = [];
    f.accountInvitations = [];
    f.friends.members[1].name = other;
    f.state.servers = f.state.servers.slice(0, 1);
    f.state.server.playerPort = 25570;
    f.state.server.icon = null;
    f.state.servers[0].icon = null;
    if (away) {
      f.relayStatus.ownerName = other; f.friends.holder = other;
      f.responses.groupHostingOverview.value[0].holderName = other;
      Object.assign(f.responses.groupHostStats.value, { holderName: other, endpoint: { address: addr }, hostingForMs: who === 'Maya' ? 120000 : 5400000 });
      f.state.server.ownerName = other; f.state.servers[0].ownerName = other;
      f.responses.groupHostStats.value.stats.playersOnline = who === 'Maya' ? 2 : 1;
    }
    if (live || phase === 'starting' || phase === 'stopping') {
      running(f, phase);
      f.state.server.ownership = { state: 'owned', owner: f.state.deviceId };
      f.friends.custody = 'held'; f.friends.holder = 'You';
      Object.assign(f.relayStatus, { owner: f.state.deviceId, state: 'transferred', ownerName: 'You', hosting: true });
      f.responses.groupHostingOverview.value = [{ serverId: 'alpha', hosting: true, holder: f.state.deviceId, holderName: 'You', holderIsThisPc: true }];
      if (live) {
        f.dashboard.alpha.players = { online: who === 'Maya' ? 1 : 2, max: 20, sample: (who === 'Maya' ? [who] : ['Theo', 'Jules']).map((name, i) => ({ name, id: String(i + 1) })), error: null };
        if (who === 'Theo') f.dashboard.alpha.performance.uptimeSeconds = 120;
      }
    }
    f.publicStatus = { state: live || away ? 'reachable' : 'off', shared: true, address: addr, reservedAddress: addr, joinAddress: addr, readiness: 'verified', detail: '', approveUrl: null };
    f.state.server.publicJoinAddress = f.state.servers[0].publicJoinAddress = { address: addr, source: 'playit', shared: true, reachability: 'verified', targetServerId: 'alpha' };
    if (phase === 'offline') f.state.server.groupCopy = who === 'Theo' ? 'behind' : 'latest';
    f.state.logs = f.dashboard.alpha.logs = [
      '[19:42:11] [Server thread/INFO]: Theo joined the game',
      '[19:42:17] [Server thread/INFO]: <Maya> I have to go. Can you host?',
      '[19:42:23] [Server thread/INFO]: <Theo> Yeah, I’ve got it.',
    ];
    const srv = f.state.server, d = f.dashboard.alpha;
    srv.optimized = { active: true, canUndo: true, versionChanged: false, summary: 'Optimized for this PC.' };
    const stats = { serverCpuPercent: 12.4, cpuPercent: 23.7, serverMemoryMiB: 3112, serverMemoryMaxMiB: 6144, memoryUsedMiB: 9600, memoryTotalMiB: 16384, uptimeSeconds: who === 'Theo' ? (away ? 5400 : 120) : (away ? 120 : 5400), playersOnline: 2, playersMax: 20, tps: 20, mspt: 14.6 };
    if (away) Object.assign(f.responses.groupHostStats.value, { stats });
    if (live) f.responses.getServerPerformance = { value: { state: 'running', serverId: 'alpha', sampledAt: Date.now(), stats } };
    d.overview = { ...d.overview, lastBackupAt: Date.now() - (away && who === 'Maya' ? 125000 : 5400000), worldBytes: 283975168 };
    srv.mods = { server: [], client: [] };
    for (const m of mods) srv.mods[m.kind].push({ name: m.name, size: m.size, source: { ...m } });
    f.responses.describeInstalledMods = { value: { serverId: 'alpha', mods } };
    const HOUR = 3600000;
    const backups = [['3f9a1c07be42', 2, 'stop'], ['b81d5e60a9f7', 4, 'live'], ['07c4e2d98b15', 23, 'manual'], ['e65f0b3a71cd', 26, 'live'], ['9d20a7f4c83e', 81, 'manual']].map(([id, hours, kind], i) => ({ id, current: i === 0, parentId: null, bytes: 283975168 - i * 9147890, fileCount: 1290 - i * 42, pinned: i === 2, manual: kind === 'manual', live: kind === 'live', savedAt: Date.now() - hours * HOUR, note: null, deleteBlock: i === 0 ? 'current' : null }));
    f.responses.listSnapshots = { value: backups };
    srv.snapshotId = backups[0].id;
    d.hostingPrefs = { ...d.hostingPrefs, pinnedSnapshots: [backups[2].id], manualSnapshots: backups.filter(s => s.manual).map(s => s.id), backupRetentionCount: 5 };
    // Server extras of 1.1.7: both switches on, as in the pictures of the world
    Object.assign(srv, { voice: { supported: true, reason: null, enabled: true, mods: ['Simple Voice Chat'], live: live ? { state: 'ready', address: addr } : null },
      terrain: { supported: true, reason: null, enabled: true, mods: ['Distant Horizons', 'Distant Horizons SeedGen'] } });
    for (const key of ['state', 'dashboard', 'responses']) f[key] = JSON.parse(JSON.stringify(f[key]).replaceAll('1.21.1', '26.3'));
    f.serverMap.alpha = f.state.server;
    f.simulateLifecycle = true;
    f.holdCalls = ['stopServer', 'startServer', 'startGroup'];
    f.responses.startGroup = { value: { started: true } };
  };
}

// The Home, setup and settings pictures use a bigger window and worlds that belong to no group.
function library(f) {
  scene('Maya', 'offline')(f);
  const names = ['Mossy Hollow', 'Sky Islands', 'Copper Canyon'];
  const base = f.state.servers[0];
  f.state.servers = names.map((name, i) => ({ ...base, id: ['alpha', 'bravo', 'charlie'][i], name, active: i === 0, group: null,
    publicJoinAddress: { address: name.toLowerCase().replace(' ', '-') + '.example', source: 'playit', reachability: 'unverified', targetServerId: ['alpha', 'bravo', 'charlie'][i] } }));
  f.state.server.group = null;
}
function fresh(f) {
  f.state.version = appVersion;
  f.state.server = null; f.state.servers = []; f.serverMap = {};
  f.state.onboarding = { ...f.state.onboarding, step: 'server', dismissed: true };
  f.responses = { ...f.responses, listServerVersions: { value: { latest: '26.4', versions: [{ id: '26.4' }] } } };
}

const shots = [
  ['home', library, null, 'home', [1440, 900]],
  ['setup', fresh, null, 'setup', [1440, 900]],
  ['now-setup', fresh, null, 'setup', [1180, 760]],
  ['now-run', 'Maya', 'running', 'overview', [1180, 760]],
  ['now-watch', 'Maya', 'running', 'overview', [960, 660]],
  ['now-mods', 'Maya', 'running', 'mods', [1180, 760]],
  ['appearance', library, null, 'appearance', [1440, 900]],
  ['backups', 'Maya', 'offline', 'backups', [1440, 900]],
  ['app0', 'Maya', 'offline', 'backups'],
  ['app1', 'Maya', 'offline', 'mods'],
  ['app2', 'Maya', 'away', 'overview'],
  ['shot-group', 'Maya', 'offline', 'peers'],
  ['shot-console', 'Maya', 'running', 'console'],
  ['shot-library', 'Maya', 'running', 'home'],
  ['shot-waiting', 'Theo', 'away', 'overview'],
  ['shot-sending', 'Maya', 'stopping', 'publishing'],
];

try {
  const client = await page.context().newCDPSession(page);
  await page.addInitScript(() => {
    window.addEventListener('seedhost-host-stats', function bootstrap(e) {
      if (!e.detail?.snapshot?.reply?.stats || window.__seedStatsSeeded) return;
      window.__seedStatsSeeded = true;
      const reply = e.detail.snapshot.reply;
      for (let i = 0; i < 91; i++) {
        const stats = { ...reply.stats, serverCpuPercent: Math.round((14 + 5 * Math.sin(0.44 * i) + 3 * Math.sin(i * 2.3) + 11 * Math.pow(Math.sin(i * 0.19), 10)) * 10) / 10, serverMemoryMiB: 2450 + (i % 24) * 36 };
        window.dispatchEvent(new CustomEvent('seedhost-host-stats', { detail: { serverId: 'alpha', snapshot: { reply: { ...reply, stats, statsAgeMs: 0 }, fetchedAt: Date.now() - 2000 * (91 - i) } } }));
      }
    }, true);
  });
  for (const [key, who, phase, op, [width, height] = [1180, 800]] of shots) {
    if (process.env.ONLY && !process.env.ONLY.split(',').includes(key)) continue;
    size.splice(0, 2, width, height); // the test context reads this array
    await client.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 2, mobile: false });
    await q.reset(typeof who === 'function' ? who : scene(who, phase));
    await page.evaluate(() => { window.__seedStatsSeeded = false; });
    await page.mouse.move(30, 10);
    if (!['home', 'setup', 'appearance'].includes(op)) await q.open();
    if (op === 'setup') { await page.locator('#nav-setup').click(); await page.waitForTimeout(400); await page.locator('[data-setup-step="server"]').click(); await page.waitForTimeout(500); if (await page.locator('#setup-create-form').isVisible()) await page.locator('#setup-back').click(); }
    if (op === 'appearance') await q.tab('settings-tab');
    if (op === 'publishing') await page.evaluate(() => { const f = window.dashboardFixture.read(); f.state.busy = 'stopServer: publishing'; window.dashboardFixture.set({ state: f.state }); document.dispatchEvent(new Event('visibilitychange')); });
    if (op === 'mods') { await q.tab('mods-tab'); await page.locator('#installed-mods-toggle').click(); await page.waitForFunction(n => document.querySelectorAll('.mod-card-icon.has-image').length >= n, mods.length, { timeout: 3000 }).catch(() => {}); }
    else if (op === 'backups') { await q.tab('backups-tab'); await page.locator('#refresh-snapshots').evaluate(b => b.click()).catch(() => {}); }
    else if (op === 'console') await q.tab('console-tab');
    else if (op === 'players') await q.tab('players-tab');
    else if (op === 'peers') { await q.tab('peers-tab'); await page.locator('#keep-online-card').scrollIntoViewIfNeeded({ timeout: 1400 }).catch(() => {}); }
    await page.mouse.move(20, 15);
    await page.waitForTimeout(700);
    const { data } = await client.send('Page.captureScreenshot', { format: 'png', fromSurface: true });
    writeFileSync(path.join(outDir, `${key}.png`), Buffer.from(data, 'base64'));
    console.log('Captured', key);
  }
} finally {
  console.log('errors:', errors);
  await app.close();
}
