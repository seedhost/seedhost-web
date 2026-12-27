const {chromium}=require('playwright'),fs=require('node:fs'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
// SITE=<base url> runs the same checks against the hosted build (local serve.cjs or https://seedhost.org).
// PW_CHANNEL=chrome runs Google Chrome instead of Playwright's Chromium (needed on Linux, which can't play the H.264 videos).
const SITE=process.env.SITE,home=SITE?SITE+'/':pathToFileURL(__dirname+'/index.html').href,get=SITE?SITE+'/download':pathToFileURL(__dirname+'/download.html').href,DL=SITE?'/download':'download.html',LATEST='https://github.com/seedhost/seedhost/releases/latest',API='https://api.github.com/repos/seedhost/seedhost/releases/latest';
// A made-up future release: the pages must show and link whatever GitHub says is newest, without a new build.
const version='9.8.7', REL=`https://github.com/seedhost/seedhost/releases/download/v${version}/`;
const files=[`SeedHost-${version}-win32-x64-setup.exe`,`SeedHost-${version}-linux-x64.tar.gz`,'SHA256SUMS.txt',`SeedHost-${version}-win32-x64.zip`];
const release={tag_name:'v'+version,draft:false,prerelease:false,assets:files.map((name,i)=>({name,state:'uploaded',size:[118000000,120000000,290,160000000][i]}))};
const MINE={win32:'win',linux:'linux',darwin:'mac'}[process.platform];
const LOCAL=!SITE||/^http:\/\/(127\.0\.0\.1|localhost)(:|\/|$)/.test(SITE),EXT_ANALYTICS=/^https:\/\/(static\.cloudflareinsights\.com|cloudflareinsights\.com|gc\.zgo\.at|[a-z0-9-]+\.goatcounter\.com)\//;
(async()=>{const b=await chromium.launch({args:['--enable-unsafe-swiftshader',...(process.env.PW_ARGS||'').split(' ').filter(Boolean)],...(process.env.PW_CHANNEL?{channel:process.env.PW_CHANNEL}:{})});const err=[];const page=async o=>{const p=await b.newPage(o);p.on('pageerror',e=>err.push(e.message));p.on('response',r=>{if(r.status()>=400&&!(LOCAL&&EXT_ANALYTICS.test(r.url())))err.push(r.status()+' '+r.url())});p.on('requestfailed',r=>{if(!/ERR_ABORTED/.test(r.failure()?.errorText)&&!(LOCAL&&EXT_ANALYTICS.test(r.url())))err.push('failed '+r.url())});await p.route(API,r=>r.fulfill({json:release}));p.setDefaultTimeout(4000);return p};try{
// ---------- Download page ----------
assert.ok(SITE||fs.existsSync(__dirname+'/download.html'),'download.html missing');
{const p=await page({viewport:{width:1440,height:900}});await p.goto(get);
 for(const f of files)await p.locator(`a[href="${REL+f}"]`).first().waitFor({state:'attached'});
 for(const label of await p.locator('[data-version]').all())assert.equal((await label.textContent()).trim(),'v'+version);
 assert.match(await p.locator('#new').innerText(),/v9\.8\.7/i,'the news section names the newest release');
 {const html=SITE?await(await fetch(get)).text():fs.readFileSync(__dirname+'/download.html','utf8');assert.doesNotMatch(html,/New in v?\d|softwareVersion/i,'no version may be typed into the page: it goes stale with the next release')}
 const q=await page({});
 if(SITE){await q.goto(SITE+'/join');for(const f of files.slice(0,2))await q.locator(`a[href="${REL+f}"]`).waitFor({state:'attached'})}
 for(const data of [{...release,prerelease:true},{...release,assets:release.assets.slice(0,1)},{...release,assets:release.assets.slice(1)},{}]){
  await q.route(API,r=>r.fulfill({json:data}));await q.goto(get);await q.waitForLoadState('networkidle');
  for(const link of await q.locator('#win a,#linux a,[data-asset="sums"],[data-asset="zip"]').all())assert.equal(await link.getAttribute('href'),LATEST);
 }await q.close();
 const mac=p.locator('#mac');assert.match(await mac.innerText(),/coming soon/i);assert.equal(await mac.locator(`a[href^="${REL}"]`).count(),0,'macOS must not offer a download');assert.equal(await mac.locator('a[href^="https://github.com/seedhost/seedhost"]').count(),1,'macOS needs a GitHub follow link');
 if(MINE)assert.equal(await p.locator(`#${MINE}.mine`).count(),1,`this computer's system (${MINE}) should be recommended`);
 assert.equal(await p.locator('video').count(),0,'download page uses a still showcase, not the old video');
 assert.equal(await p.locator('#demo, #walk, [data-demo]').count(),0);
 assert.ok(await p.locator('.dl-art .hero-window img').isVisible(),'download showcase missing');
 await p.waitForFunction(()=>[...document.querySelectorAll('.dl-art img')].every(i=>i.naturalWidth>0));
 await p.close();console.log('Download page OK')}
{const p=await page({viewport:{width:1280,height:900},reducedMotion:'reduce'});await p.goto(get);await p.waitForTimeout(400);
 assert.equal(await p.locator('video').count(),0);assert.ok(await p.locator('.dl-art .hero-window img').isVisible());await p.close()}
for(const width of [1440,1024,780,560,390,320]){const p=await page({viewport:{width,height:900}});await p.goto(get);await p.evaluate(()=>document.fonts.ready);
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width,'download overflow '+width);
 assert.ok(await p.locator('h1').isVisible());for(const id of ['#win','#linux','#mac'])assert.ok(await p.locator(id).isVisible(),id+' hidden at '+width);
 assert.ok(await p.locator('.dl-art').isVisible(),'showcase hidden at '+width);
 await p.waitForFunction(()=>[...document.querySelectorAll('.dl-art img')].every(i=>i.naturalWidth>0));
 const fit=await p.evaluate(()=>{const r=document.querySelector('.dl-art').getBoundingClientRect();return {left:r.left,right:r.right}});
 assert.ok(fit.left>=-1&&fit.right<=width+1,`showcase spills sideways at ${width}: ${JSON.stringify(fit)}`);
 assert.ok(await p.evaluate(()=>Array.from(document.images).every(i=>i.naturalWidth>0)));
 await p.close()}
console.log('Download widths OK');
// ---------- Home page ----------
// Scroll to a step of the hand-off the way home.js counts them (0 is the hero, 5.4 the end), then let it settle.
const step=async(p,n)=>{await p.evaluate(n=>{const s=document.querySelector('.scene');window.scrollTo({top:s.offsetTop+n*(s.offsetHeight-innerHeight)/5.85,behavior:'instant'})},n);await p.waitForTimeout(500);
 // Machines without a graphics card draw slowly: go on once nothing has changed for a while.
 const now=()=>p.evaluate(()=>JSON.stringify([...document.querySelectorAll('.hero,.beat,.pc')].map(e=>[e.style.opacity,e.dataset.is,e.matches('.pc')&&e.style.transform])));
 for(let i=0,a,b=await now();i<40&&a!==b;i++){a=b;await p.waitForTimeout(350);b=await now()}};
const seen=(p,sel)=>p.evaluate(sel=>[...document.querySelectorAll(sel)].map((e,i)=>+getComputedStyle(e).opacity>.9&&getComputedStyle(e).visibility==='visible'?i:-1).filter(i=>i>=0),sel);
const STEPS=[[1.3,0,'running','remote'],[2.3,1,'stopping','remote'],[3.4,2,'stopped','ready'],[4.2,2,'stopped','starting'],[5.4,3,'remote','running']];
for(const reducedMotion of ['no-preference','reduce']){const p=await page({reducedMotion});p.setDefaultTimeout(15000);await p.goto(home);
 assert.equal(await p.locator('video').count(),0);
 assert.ok(await p.locator(`a[href="${DL}"]`).count()>=3,'header, hero and footer should link to the download page');
 for(const [width,height] of [[1920,1080],[1366,650],[1024,768],[844,390],[780,1000],[390,844],[320,568]]){
  await p.setViewportSize({width,height});await p.evaluate(()=>window.scrollTo(0,0));await p.reload({waitUntil:'load'});await p.evaluate(()=>document.fonts.ready);await step(p,0);
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width,'overflow '+width);
  assert.deepEqual(await seen(p,'.hero'),[0],'hero hidden at '+width);
  // Headline below the header, both buttons above the fold, nothing on top of each other.
  const box=await p.evaluate(()=>['#bar header','.hero h1','.hero .ctas'].map(s=>document.querySelector(s).getBoundingClientRect()).map(r=>[r.top,r.bottom]));
  assert.ok(box[1][0]>=box[0][1]-6&&box[1][1]<=box[2][0]&&box[2][1]<=height,`hero does not fit ${width}x${height}: ${JSON.stringify(box)}`);
  for(const [n,caption,maya,theo] of STEPS){await step(p,n);assert.deepEqual(await seen(p,'.beat'),[caption],`caption at step ${n}, ${width}`);
   assert.deepEqual(await p.evaluate(()=>['#maya','#theo'].map(s=>document.querySelector(s).dataset.is)),[maya,theo],`app windows at step ${n}`);
   assert.deepEqual(await seen(p,'.hero'),[],'hero must be gone');
   const fit=await p.evaluate(i=>{const r=s=>document.querySelector(s).getBoundingClientRect(),a=r('#maya'),b=r('#theo'),c=document.querySelectorAll('.beat')[i].getBoundingClientRect();return {left:a.left>=0,right:b.right<=innerWidth,apart:a.right<=b.left||a.bottom<=b.top,below:c.bottom<=a.top,bottom:Math.max(a.bottom,b.bottom)<=innerHeight,header:c.top>=r('#bar header').bottom-8}},caption);
   for(const [k,ok] of Object.entries(fit))assert.ok(ok,`step ${n} at ${width}x${height}: ${k}`)}
  const end=await p.evaluate(()=>document.documentElement.scrollHeight);for(let y=0;y<end;y+=height*.6)await p.evaluate(y=>{window.scrollTo({top:y,behavior:'instant'});return new Promise(r=>setTimeout(r,60))},y);await p.waitForTimeout(1000);
  assert.equal(await p.evaluate(()=>[...document.querySelectorAll('.rise')].filter(e=>+getComputedStyle(e).opacity<.9).length),0,'something never appeared at '+width);
  assert.ok(await p.evaluate(()=>[...document.images].every(i=>i.naturalWidth>0)&&[...document.querySelectorAll('a[href^="#"]')].every(a=>document.getElementById(a.hash.slice(1)))),'image or anchor missing at '+width);
  await p.locator('#faq summary').first().click();assert.equal(await p.locator('#faq details[open]').count(),1);
  if(width<=820){await p.click('.menu');assert.ok(await p.locator('#nav a[href="/guides/"]').isVisible(),'menu at '+width);await p.keyboard.press('Escape');assert.ok(!await p.locator('#nav a[href="/guides/"]').isVisible())}
  console.log(reducedMotion,width,'OK')}
 await step(p,0);await p.locator('#get').click();await p.waitForURL(/\/download(\.html)?$/);await p.close()}
{// The world is really drawn, breaks into blocks and comes back; browsers without WebGL2 get the plain pictures in the same places.
 const detail=async(p,s)=>{const r=await p.locator(s).boundingBox();return (await p.screenshot({clip:{x:r.x+8,y:r.y+8,width:r.width-16,height:r.height-16}})).length};
 const p=await page({viewport:{width:1280,height:900}});await p.goto(home);await p.waitForFunction(()=>getComputedStyle(document.querySelector('.day')).visibility==='hidden',null,{timeout:15000});
 await step(p,1.3);assert.ok(await detail(p,'#maya .screen')>90000&&await detail(p,'#theo .screen')<20000,'the world should be on Maya\'s PC');
 await step(p,5.4);assert.ok(await detail(p,'#maya .screen')<20000&&await detail(p,'#theo .screen')>90000,'the world should be on Theo\'s PC');
 // Feature cards: the comparison slider and the castle
 await p.locator('.compare').evaluate(e=>e.closest('.card').scrollIntoView({block:'center',behavior:'instant'}));await p.waitForTimeout(2200);
 const x=()=>p.evaluate(()=>parseFloat(document.querySelector('.compare').style.getPropertyValue('--x')));const middle=await x();await p.locator('.compare input').press('ArrowLeft');assert.ok(await x()<middle,'slider does not move');
 await p.locator('.backup').evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}));const says=s=>p.waitForFunction(s=>document.querySelector('#restore').textContent===s,s,{timeout:15000});
 await says('Blow it up');await p.locator('#restore').evaluate(e=>e.click());await says('Restore backup');assert.equal(await p.evaluate(()=>getComputedStyle(document.querySelector('.wrecked')).visibility),'visible');await p.close();
 const q=await page({viewport:{width:1280,height:900}});await q.addInitScript(()=>{const real=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(k,...a){return k==='webgl2'?null:real.call(this,k,...a)}});
 await q.goto(home);await q.waitForTimeout(800);assert.ok(await q.locator('.day').isVisible(),'no picture without WebGL2');
 await step(q,5.4);assert.ok(!await q.locator('.day').isVisible());const [n,s]=[await q.locator('.night').boundingBox(),await q.locator('#theo .screen').boundingBox()];
 for(const k of ['x','y','width','height'])assert.ok(Math.abs(n[k]-s[k])<1.5,'without WebGL2 the night picture must fill Theo\'s screen: '+JSON.stringify([n,s]));await q.close();console.log('World and feature pictures OK')}
{// The name beside the icon is SeedHost, without an outline, on every kind of page.
 const p=await page();for(const u of SITE?[home,SITE+DL,SITE+'/guides/']:[home]){await p.goto(u);for(const e of await p.locator('.brand-word').all())assert.deepEqual(await e.evaluate(e=>[getComputedStyle(e).stroke,e.closest('a').getAttribute('aria-label'),e.getAttribute('viewBox')]),['none','SeedHost home','0 0 180 32'])}await p.close();console.log('Name OK')}
{// Without JavaScript the whole page is still there to read.
 const c=await b.newContext({javaScriptEnabled:false,viewport:{width:1280,height:900}}),p=await c.newPage();await p.goto(home);
 for(const s of ['.hero h1','.hero .btn','.beat','.pc','.day','.versus td','.intact','.typed','.card h3','.also dt','.finale h2'])for(const e of await p.locator(s).all())assert.ok(await e.evaluate(e=>e.getClientRects().length>0||e.matches('.versus thead td')),s+' needs JavaScript');
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),1280);await c.close();console.log('No-JavaScript page OK')}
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
 // The community website is linked from the footer only (owner's choice), and the top menu never runs into the logo or the buttons.
 for(const u of ['/','/guides/','/download'])for(const width of [901,1041,1181,1440]){const p=await page({viewport:{width,height:800}});await p.goto(SITE+u);await p.evaluate(()=>document.fonts.ready);
  const c='a[href="https://community.seedhost.org"]';assert.equal(await p.locator('header '+c).count(),0,u+' community link in the header');assert.equal(await p.locator('footer '+c).count(),1,u+' community link in the footer');
  const gap=await p.evaluate(()=>{const r=s=>document.querySelector(s).getBoundingClientRect(),n=r('#nav');return Math.min(n.left-r('header .brand').right,r('.actions').left-n.right)});assert.ok(gap>=0,`${u} menu gap ${gap} at ${width}`);await p.close()}
 console.log('Content pages OK:',urls.length,'pages,',links.size,'internal links');
 console.log('Hosting rules OK')}
assert.deepEqual(err,[])}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1})
