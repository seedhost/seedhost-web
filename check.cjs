const {chromium}=require('playwright'),fs=require('node:fs'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
// SITE=<base url> runs the same checks against the hosted build (local serve.cjs or https://seedhost.org).
// PW_CHANNEL=chrome runs Google Chrome instead of Playwright's Chromium (needed on Linux, which can't play the H.264 videos).
const SITE=process.env.SITE,home=SITE?SITE+'/':pathToFileURL(__dirname+'/index.html').href,get=SITE?SITE+'/download':pathToFileURL(__dirname+'/download.html').href,DL=SITE?'/download':'download.html',LATEST='https://github.com/seedhost/seedhost/releases/latest',API='https://api.github.com/repos/seedhost/seedhost/releases/latest';
// A made-up future release: the pages must show and link whatever GitHub says is newest, without a new build.
const version='9.8.7', REL=`https://github.com/seedhost/seedhost/releases/download/v${version}/`;
const files=[`SeedHost-${version}-win32-x64.zip`,`SeedHost-${version}-linux-x64.tar.gz`,'SHA256SUMS.txt'];
const release={tag_name:'v'+version,draft:false,prerelease:false,assets:files.map((name,i)=>({name,state:'uploaded',size:[160000000,120000000,193][i]}))};
const MINE={win32:'win',linux:'linux',darwin:'mac'}[process.platform];
const opened=p=>p.evaluate(()=>Array.from(document.querySelectorAll('.tab')).findIndex(t=>t.getAttribute('aria-expanded')==='true'));
const LOCAL=!SITE||/^http:\/\/(127\.0\.0\.1|localhost)(:|\/|$)/.test(SITE),EXT_ANALYTICS=/^https:\/\/(static\.cloudflareinsights\.com|cloudflareinsights\.com|gc\.zgo\.at|[a-z0-9-]+\.goatcounter\.com)\//;
(async()=>{const b=await chromium.launch(process.env.PW_CHANNEL?{channel:process.env.PW_CHANNEL}:{});const err=[];const page=async o=>{const p=await b.newPage(o);p.on('pageerror',e=>err.push(e.message));p.on('response',r=>{if(r.status()>=400&&!(LOCAL&&EXT_ANALYTICS.test(r.url())))err.push(r.status()+' '+r.url())});p.on('requestfailed',r=>{if(!/ERR_ABORTED/.test(r.failure()?.errorText)&&!(LOCAL&&EXT_ANALYTICS.test(r.url())))err.push('failed '+r.url())});await p.route(API,r=>r.fulfill({json:release}));p.setDefaultTimeout(4000);return p};try{
// ---------- Download page ----------
assert.ok(SITE||fs.existsSync(__dirname+'/download.html'),'download.html missing');
{const p=await page({viewport:{width:1440,height:900}});await p.goto(get);
 for(const f of files)await p.locator(`a[href="${REL+f}"]`).first().waitFor({state:'attached'});
 for(const label of await p.locator('[data-version]').all())assert.equal((await label.textContent()).trim(),'v'+version);
 assert.match(await p.locator('#new').innerText(),/v9\.8\.7/i,'the news section names the newest release');
 {const html=SITE?await(await fetch(get)).text():fs.readFileSync(__dirname+'/download.html','utf8');assert.doesNotMatch(html,/New in v?\d|softwareVersion/i,'no version may be typed into the page: it goes stale with the next release')}
 const q=await page({});
 if(SITE){await q.goto(SITE+'/join');for(const f of files.slice(0,2))await q.locator(`a[href="${REL+f}"]`).waitFor({state:'attached'})}
 for(const data of [{...release,prerelease:true},{...release,assets:release.assets.slice(0,1)},{}]){
  await q.route(API,r=>r.fulfill({json:data}));await q.goto(get);await q.waitForLoadState('networkidle');
  for(const link of await q.locator('#win a,#linux a,[data-asset="sums"]').all())assert.equal(await link.getAttribute('href'),LATEST);
 }await q.close();
 const mac=p.locator('#mac');assert.match(await mac.innerText(),/coming soon/i);assert.equal(await mac.locator(`a[href^="${REL}"]`).count(),0,'macOS must not offer a download');assert.equal(await mac.locator('a[href^="https://github.com/seedhost/seedhost"]').count(),1,'macOS needs a GitHub follow link');
 if(MINE)assert.equal(await p.locator(`#${MINE}.mine`).count(),1,`this computer's system (${MINE}) should be recommended`);
 assert.equal(await p.locator('video').count(),0,'download page uses a still showcase, not the old video');
 assert.equal(await p.locator('#demo, #walk, [data-demo]').count(),0);
 assert.ok(await p.locator('.dl-art img').isVisible(),'download showcase missing');
 await p.waitForFunction(()=>document.querySelector('.dl-art img').naturalWidth>0);
 assert.ok(await p.locator('.dl-chip').isVisible(),'showcase caption missing');
 await p.close();console.log('Download page OK')}
{const p=await page({viewport:{width:1280,height:900},reducedMotion:'reduce'});await p.goto(get);await p.waitForTimeout(400);
 assert.equal(await p.locator('video').count(),0);assert.ok(await p.locator('.dl-art img').isVisible());await p.close()}
for(const width of [1440,1024,780,560,390,320]){const p=await page({viewport:{width,height:900}});await p.goto(get);await p.evaluate(()=>document.fonts.ready);
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width,'download overflow '+width);
 assert.ok(await p.locator('h1').isVisible());for(const id of ['#win','#linux','#mac'])assert.ok(await p.locator(id).isVisible(),id+' hidden at '+width);
 assert.ok(await p.locator('.dl-art').isVisible(),'showcase hidden at '+width);
 await p.waitForFunction(()=>document.querySelector('.dl-art img').naturalWidth>0);
 const fit=await p.evaluate(()=>{const r=document.querySelector('.dl-art').getBoundingClientRect();return {left:r.left,right:r.right}});
 assert.ok(fit.left>=-1&&fit.right<=width+1,`showcase spills sideways at ${width}: ${JSON.stringify(fit)}`);
 assert.ok(await p.evaluate(()=>Array.from(document.images).every(i=>i.naturalWidth>0)));
 await p.close()}
console.log('Download widths OK');
// ---------- Home page ----------
{const p=await page({reducedMotion:'reduce'});await p.goto(home);
 assert.equal(await p.locator('#demo, #walk, #downloads, [data-demo]').count(),0,'video and download dialog moved to download.html');
 assert.equal(await p.locator('video').count(),0);
 assert.ok(await p.locator(`a[href="${DL}"]`).count()>=3,'header, hero and footer should link to the download page');
 for(const width of [1440,1024,780,560,390,320]){
  await p.setViewportSize({width,height:900});await p.evaluate(()=>document.fonts.ready);
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width,'overflow '+width);
  assert.ok(await p.locator('h1').isVisible(),'hero missing');
  const item=p.locator('.tab').first();await item.click();assert.equal(await item.getAttribute('aria-expanded'),'false','open feature must collapse');await item.click();assert.equal(await item.getAttribute('aria-expanded'),'true');
  await p.locator('#faq summary').first().click();assert.ok(await p.locator('#faq details[open]').count());await p.locator('#faq summary').first().click();
  assert.ok(await p.evaluate(()=>Array.from(document.images).every(i=>i.naturalWidth>0)&&Array.from(document.querySelectorAll('a[href^="#"]')).every(a=>document.getElementById(a.hash.slice(1)))));
  console.log(width,'OK');await p.reload()}
 await p.locator('#get').click();await p.waitForURL(/\/download(\.html)?$/);await p.close()}
{// Inside SeedHost cycles on its own, crossfades, pauses while inspected, and stops once the visitor takes over.
 const m=await page({viewport:{width:1280,height:900}});await m.goto(home);
 await m.locator('.tabs').evaluate(l=>l.style.setProperty('--cycle','1200ms'));await m.locator('#features').scrollIntoViewIfNeeded();
 const first=await m.locator('#capture').getAttribute('src');assert.equal(await opened(m),0);
 await m.waitForFunction(()=>document.querySelectorAll('.tab')[1].getAttribute('aria-expanded')==='true');
 await m.waitForFunction(s=>document.querySelector('#capture').getAttribute('src')!==s&&document.querySelector('#capture').alt.startsWith('Setup guide'),first,{timeout:1500});
 assert.ok(await m.locator('.shot .ghost').count(),'crossfade layer missing');
 for(const i of [2,3])await m.waitForFunction(i=>document.querySelectorAll('.tab')[i].getAttribute('aria-expanded')==='true',i);
 await m.waitForFunction(()=>document.querySelectorAll('.tab')[0].getAttribute('aria-expanded')==='true');
 assert.equal(await m.locator('.tabs [id][inert]').count(),3,'closed panels must leave the accessibility tree');
 const box=await m.locator('.shot').boundingBox();await m.mouse.move(box.x+box.width/2,box.y+box.height/2);await m.mouse.move(box.x+box.width/2+5,box.y+box.height/2);
 const held=await opened(m);await m.waitForTimeout(2600);assert.equal(await opened(m),held,'must pause while the screenshot is inspected');
 await m.mouse.move(5,5);await m.waitForFunction(h=>Array.from(document.querySelectorAll('.tab')).findIndex(t=>t.getAttribute('aria-expanded')==='true')!==h,held);
 await m.locator('.tab').nth(2).click();assert.equal(await opened(m),2);await m.waitForTimeout(2600);assert.equal(await opened(m),2,'a visitor click stops the cycle');
 await m.waitForFunction(()=>document.querySelector('#capture').alt.startsWith('Backups tab'));
 await m.close();console.log('Feature cycle OK')}
{// On phones the screenshot sits under the list; cycling must not push it around.
 const m=await page({viewport:{width:390,height:844}});await m.goto(home);await m.evaluate(()=>document.fonts.ready);
 await m.locator('.tabs').evaluate(l=>l.style.setProperty('--cycle','900ms'));await m.locator('#features').scrollIntoViewIfNeeded();
 const tops=new Set(),seen=new Set();const t0=Date.now();while(Date.now()-t0<5400){tops.add(Math.round(await m.locator('#features figure').evaluate(f=>f.getBoundingClientRect().top+scrollY)));seen.add(await opened(m));await m.waitForTimeout(60)}
 assert.equal(seen.size,4,'mobile cycle should reach every feature');assert.equal(tops.size,1,'screenshot moved while cycling: '+[...tops]);
 await m.close();console.log('Mobile cycle steady')}
if(SITE){// Hosting rules: clean URL, redirects, 404 page, cacheable assets, nothing embedded.
 const head=async(u,o)=>fetch(SITE+u,{redirect:'manual',...o});
 for(const [u,to] of [['/download.html','/download'],['/index.html','/']]){const r=await head(u);assert.equal(r.status,301,u);assert.ok(new URL(r.headers.get('location'),SITE).pathname===to,u+' -> '+r.headers.get('location'))}
 const miss=await head('/no-such-page');assert.equal(miss.status,404);assert.match(await miss.text(),/Page not found/);
 for(const u of ['/robots.txt','/sitemap.xml','/favicon.ico'])assert.equal((await head(u)).status,200,u);
 const fav=await head('/favicon.png');assert.equal(fav.status,200);assert.match(fav.headers.get('content-type'),/^image\/png/);
 assert.deepEqual(Buffer.from(await fav.arrayBuffer()),fs.readFileSync(__dirname+'/seed.png'),'search favicon differs from app icon');
 for(const hash of ['f02749246c','5951c5b932']){const old=await head(`/assets/seed.${hash}.png`);assert.equal(old.status,301);assert.equal(new URL(old.headers.get('location'),SITE).pathname,'/favicon.png')}
 for(const u of ['/','/download']){const r=await head(u),html=await r.text();assert.equal(r.status,200,u);assert.ok(!/data:/.test(html),'embedded asset in '+u);assert.ok(html.length<48000,u+' is '+html.length+' bytes');
  assert.match(html,new RegExp(`<link rel="canonical" href="https://seedhost.org${u==='/'?'/':'/download'}">`));assert.match(r.headers.get('cache-control')||'',/no-cache/,u+' cache');
  const assets=[...new Set(html.match(/\/assets\/[a-z0-9.-]+/g))];assert.ok(assets.length>=4,u);
  for(const a of assets){const r=await head(a,{method:'HEAD'});assert.equal(r.status,200,a);assert.match(r.headers.get('cache-control')||'',/max-age=31536000/,a+' cache')}}
 // Every page in the sitemap: canonical, title, description, one h1, valid structured data, working internal links.
 const sm=await (await head('/sitemap.xml')).text(),urls=[...sm.matchAll(/<loc>https:\/\/seedhost\.org([^<]*)<\/loc>/g)].map(m=>m[1]);
 assert.ok(urls.length>=4,'sitemap lists only '+urls.length+' pages');const links=new Set();
 for(const u of urls){const r=await head(u),html=await r.text();assert.equal(r.status,200,u);
  assert.ok(html.includes(`<link rel="canonical" href="https://seedhost.org${u}">`),u+' canonical');
  assert.ok(html.includes('<link rel="icon" href="/favicon.png"'),u+' favicon');
  const title=(html.match(/<title>([^<]*)<\/title>/)||[])[1]||'';assert.ok(title.length>=20&&title.length<=65,u+' title is '+title.length+' chars');
  const desc=(html.match(/<meta name="description" content="([^"]*)"/)||[])[1]||'';assert.ok(desc.length>=100&&desc.length<=170,u+' description is '+desc.length+' chars');
  assert.equal((html.match(/<h1[\s>]/g)||[]).length,1,u+' needs exactly one h1');
  const data=[...html.matchAll(/<script type="application\/ld\+json">(.*?)<\/script>/gs)];assert.ok(data.length,u+' has no structured data');for(const m of data)JSON.parse(m[1]);
  assert.ok(!/data:/.test(html),'embedded asset in '+u);assert.ok(html.length<70000,u+' is '+html.length+' bytes');assert.match(r.headers.get('cache-control')||'',/no-cache/,u+' cache');
  for(const m of html.matchAll(/href="(\/[^"#?]*)/g))links.add(m[1])}
 for(const l of links){const r=await head(l,{method:'HEAD'});assert.equal(r.status,200,'broken link '+l)}
 for(const [u,to] of [['/guides','/guides/'],['/download/','/download'],['/guides/index.html','/guides/'],['/features.html','/features']]){const r=await head(u);assert.equal(r.status,301,u);assert.equal(new URL(r.headers.get('location'),SITE).pathname,to,u)}
 for(const u of ['/llms.txt','/4e78e659520d9471f87377fe65610b67.txt'])assert.equal((await head(u)).status,200,u);
 // Content pages: no sideways scrolling, every image loads, and the phone menu opens.
 for(const u of urls.filter(u=>u!=='/'&&u!=='/download'))for(const width of [1440,390]){const p=await page({viewport:{width,height:900}});await p.goto(SITE+u);await p.evaluate(()=>document.fonts.ready);
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width,u+' overflow at '+width);assert.ok(await p.evaluate(()=>Array.from(document.images).every(i=>i.complete&&i.naturalWidth>0)),u+' images');
  if(width===390){await p.click('.menu');assert.ok(await p.locator('#nav a[href="/guides/"]').isVisible(),u+' menu')}await p.close()}
 console.log('Content pages OK:',urls.length,'pages,',links.size,'internal links');
 console.log('Hosting rules OK')}
assert.deepEqual(err,[])}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1})
