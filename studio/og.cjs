// Renders og.jpg, the 1200x630 card shown when someone shares a link. Usage: node studio/og.cjs
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..'), b64 = f => fs.readFileSync(path.join(root, f)).toString('base64');
const icons = fs.readFileSync(path.join(root, 'icons.svg'), 'utf8');
const html = `<style>@font-face{font-family:Funnel;src:url(data:font/woff2;base64,${b64('funnel.woff2')});font-weight:300 800}
svg{--accent-text:#67e8ac}*{box-sizing:border-box;margin:0}body{width:1200px;height:630px;overflow:hidden;position:relative;color:#f6f3ef;background:#16151f}
.b{position:absolute;left:52px;top:36px;display:flex;align-items:center;gap:13px}.b img{width:50px;height:50px;image-rendering:pixelated}.b svg{width:189px;height:34px}
h1{position:absolute;left:52px;top:112px;font:650 56px/1.1 Funnel;letter-spacing:-.022em;white-space:nowrap}
.w{position:absolute;left:0;top:262px;width:1200px;height:368px;object-fit:cover;object-position:50% 45%}</style>
<div hidden>${icons}</div><img class="w" src="data:image/webp;base64,${b64('world-dusk.webp')}"><div class="b"><img src="data:image/png;base64,${b64('seed.png')}"><svg viewBox="0 0 180 32"><use href="#seed-wordmark"/></svg></div>
<h1>Run a Minecraft server on your PC.<br>When you log off, a friend takes over.</h1>`;
(async () => {
  const browser = await chromium.launch(), page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  await page.setContent(html); await page.evaluate(() => Promise.all([document.fonts.ready, ...[...document.images].map(i => i.decode())])); await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(root, 'og.jpg'), type: 'jpeg', quality: 90 }); await browser.close();
})();
