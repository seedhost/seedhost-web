// Renders og.jpg, the 1200x630 card shown when someone shares a link. Usage: node studio/og.cjs
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..'), b64 = f => fs.readFileSync(path.join(root, f)).toString('base64');
const icons = fs.readFileSync(path.join(root, 'icons.svg'), 'utf8');
const html = `<style>@font-face{font-family:Manrope;src:url(data:font/woff2;base64,${b64('manrope.woff2')});font-weight:200 800}
svg{--accent-text:#67e8ac}*{box-sizing:border-box;margin:0}body{width:1200px;height:630px;overflow:hidden;font-family:Manrope;color:#fff;background:linear-gradient(90deg,#050c09f0 0%,#06100cc8 34%,#07100c55 54%,transparent 70%),url(data:image/webp;base64,${b64('hero-scene.webp')}) 86% 50%/auto 100%}
main{padding:62px 66px;height:630px;display:flex;flex-direction:column}.b{display:flex;align-items:center;gap:18px}.b img{width:74px;height:74px;image-rendering:pixelated}.b svg{width:264px;height:39px}
h1{margin-top:auto;font-size:86px;line-height:1;letter-spacing:-.05em;font-weight:800;text-shadow:0 5px 26px #020805b0}h1 span{display:block;color:#67e8ac}p{margin:24px 0 auto;font-size:27px;line-height:1.4;font-weight:600;color:#dce8e2;max-width:520px;text-shadow:0 2px 14px #020805}small{font-size:22px;font-weight:600;color:#c2d4cc}</style>
<div hidden>${icons}</div><main><div class="b"><img src="data:image/png;base64,${b64('seed.png')}"><svg viewBox="0 0 244 36"><use href="#seed-wordmark"/></svg></div>
<h1>One world.<span>Multiple hosts.</span></h1><p>Run a Minecraft server on your PC and take turns hosting it with friends.</p><small>seedhost.org</small></main>`;
(async () => {
  const browser = await chromium.launch(), page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  await page.setContent(html); await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(root, 'og.jpg'), type: 'jpeg', quality: 90 }); await browser.close();
})();
