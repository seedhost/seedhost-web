// Screenshots both pages at five widths into $OUT (default: <temp folder>/sh-view*.png) for a visual review.
const {chromium}=require('playwright'),{pathToFileURL}=require('node:url'),assert=require('node:assert/strict'),path=require('node:path'),os=require('node:os');
const dir=process.env.OUT||path.join(os.tmpdir(),'sh-view');
(async()=>{const b=await chromium.launch(process.env.PW_CHANNEL?{channel:process.env.PW_CHANNEL}:{});try{
 for(const width of [1440,1024,768,390,320]){const p=await b.newPage({viewport:{width,height:900}});p.setDefaultTimeout(4000);p.on('console',m=>console.log(m.type(),m.text().slice(0,100)));
  await p.goto(process.env.SITE?process.env.SITE+'/':pathToFileURL(__dirname+'/index.html').href);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:dir+width+'.png'});
  if(width<=810){await p.click('.menu');await p.click('nav a[href="#features"]');assert.equal(await p.locator('#nav').isVisible(),false)}
  // One picture per step of the hand-off, then a feature card.
  for(const [i,t] of [1.3,2.55,3.45,5.3].entries()){await p.evaluate(t=>{const s=document.querySelector('.scene');window.scrollTo({top:t*(s.offsetHeight-innerHeight)/5.85,behavior:'instant'})},t);await p.waitForTimeout(1200);await p.screenshot({path:dir+'step'+i+'-'+width+'.png'})}
  await p.evaluate(()=>document.querySelector('.card').scrollIntoView({block:'center',behavior:'instant'}));await p.waitForTimeout(900);await p.screenshot({path:dir+'feat'+width+'.png'});
  await p.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));await p.waitForTimeout(700);
  await p.click('#get');await p.waitForURL(/\/download(\.html)?$/);await p.evaluate(()=>document.fonts.ready);
  await p.waitForFunction(()=>document.querySelector('.dl-art img').naturalWidth>0);await p.waitForTimeout(250);await p.screenshot({path:dir+'dl'+width+'.png'});
  await p.screenshot({path:dir+'dlfull'+width+'.png',fullPage:true});
  console.log(width,await p.evaluate(()=>[document.fonts.check('800 24px Manrope'),document.documentElement.scrollWidth-innerWidth,[...document.querySelectorAll('.osc')].map(c=>c.id+(c.classList.contains('mine')?'*':'')).join(' ')]));await p.close()}
}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
