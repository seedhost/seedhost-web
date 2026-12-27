const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];
const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v)),ease=v=>(v=clamp(v),v*v*(3-2*v)),mix=(a,b,u)=>a+(b-a)*u,span=(t,a,b)=>ease((t-a)/(b-a));
const calm=matchMedia('(prefers-reduced-motion:reduce)');

// Menu
const nav=$('#nav'),burger=$('.menu'),menu=on=>{nav.classList.toggle('open',on);burger.setAttribute('aria-expanded',String(on))};
burger.onclick=()=>menu(!nav.classList.contains('open'));
document.addEventListener('click',e=>{if(!e.target.closest('.menu'))menu(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('open')){menu(false);burger.focus()}});

// ---------- The hand-off. t is how many "steps" have been scrolled: 0 is the first screen, END the finished hand-off ----------
const END=5.4,scene=$('.scene'),stage=$('.stage'),hero=$('.hero'),beats=all('.beat'),maya=$('#maya'),theo=$('#theo'),body=maya.querySelector('.pc-body'),kept=$('.kept'),hand=$('.hand'),bar=$('#bar'),worlds=$('.worlds'),day=$('.day'),night=$('.night'),canvas=$('.blocks');
let W=0,H=0,L={},blocks=null,now=0,last=0,busy=false,slow=0;
function layout(){
 W=stage.clientWidth;H=stage.clientHeight;
 const tall=W<=900&&W/H<1.2||W/H<=.95,m=(W-$('#bar .wrap').offsetWidth)/2,text=Math.max(...beats.map(b=>b.offsetHeight))+$('.beats').offsetTop+(H<520?8:tall?14:clamp(H*.035,14,40));
 let gap=tall?clamp(H*.07,40,62):clamp(W*.1,92,168),cw=tall?Math.min(W-28,660):Math.min(760,(W-2*Math.min(m,56)-gap)/2);
 const size=w=>{cw=w;stage.style.setProperty('--cw',w+'px');stage.classList.toggle('narrow',w<560);stage.classList.toggle('wide',w>=670);stage.classList.toggle('tiny',w<=330)};size(cw);body.style.transform=body.style.width='';
 const head=maya.querySelector('.screen').offsetTop,foot=body.offsetHeight,room=tall?(H-text-14-gap)/2:H-text-clamp(H*.04,12,44);
 let sh=Math.min(cw*9/16,room-head-foot);
 if(!tall&&sh<cw/2)size(Math.max(300,sh*2));
 stage.style.setProperty('--sh',sh+'px');
 const ph=head+sh+foot,left=tall?(W-cw)/2:(W-2*cw-gap)/2,top=text+(tall?0:Math.max(0,(room-ph)*.4));
 const a=[left,top],b=tall?[left,top+ph+gap]:[left+cw+gap,top],icon=tall?Math.min(gap-10,46):Math.min(gap-34,112),y=hero.offsetTop+hero.offsetHeight+clamp(H*.035,14,34);
 kept.style.width=tall?'auto':gap-10+'px';
 const middle=tall?[W/2-(icon+10+kept.offsetWidth)/2,top+ph+(gap-icon)/2]:[(W-icon)/2,top+head+sh/2-icon/2-14];
 // On the first screen the bar sits bottom right: the friends stand bottom left.
 const wide=Math.min(cw,cw>=670?670:cw>=560?590:430);
 const press=pc=>{const r=pc.querySelector('.power').getBoundingClientRect(),c=pc.getBoundingClientRect();return [r.left-c.left+r.width*.62,r.top-c.top+r.height*.55]};
 L={wide,a,b,cw,ph,tall,gap,A:[left,top+head,cw,sh],B:[b[0],b[1]+head,cw,sh],G:[...middle,icon,icon],hero:[0,y,W,H-y],
  dock:[tall?0:W-m-wide-a[0],H-foot-(tall?14:clamp(H*.035,14,34))-(top+head+sh)],label:tall?[middle[0]+icon+10,middle[1]+(icon-kept.offsetHeight)/2]:[W/2-(gap-10)/2,middle[1]+icon+12],press:[press(maya),press(theo)]};
}
const move=(el,x,y)=>{el.style.transform=`translate(${x}px,${y}px)`};
const show=(el,v)=>{el.style.opacity=v;el.style.visibility=v>.01?'visible':'hidden'};
const text=(el,s)=>{if(el.textContent!==s)el.textContent=s};
const LED={running:'Running',stopping:'Stopping',stopped:'Stopped',ready:'Ready',starting:'Starting',remote:'Ready'};
// The steps are the app's own, in its order
const STOP=['Saving the world','Safety copy','Sending to the group'],START=['Preflight','Launch JVM','Loading world'];
function set(pc,is,step,screen){
 if(pc.dataset.is!==is){pc.dataset.is=is;text(pc.querySelector('.led em'),LED[is])}
 if(step)text(pc.querySelector('.flow'),step);text(pc.querySelector('.screen p'),screen);
}
// The pointer glides to a button and presses it.
function point(t,pc,at){const v=span(t,at-.45,at-.25)*(1-span(t,at+.16,at+.3));show(hand,v);pc.querySelector('.power').classList.toggle('down',Math.abs(t-at-.02)<.05);
 if(v>.01){const p=pc===maya?L.a:L.b,b=L.press[pc===maya?0:1],u=span(t,at-.45,at);move(hand,mix(p[0]+b[0]+80,p[0]+b[0],u),mix(p[1]+b[1]+90,p[1]+b[1],u))}}
function paint(t){
 const u=span(t,.05,.95);
 show(hero,1-span(t,.04,.36));if(!calm.matches)hero.style.translate=`0 ${-60*span(t,.04,.36)}px`;
 [[.8,1.72],[1.86,3.02],[3.16,4.4],[4.54,9]].forEach(([a,b],i)=>{const v=span(t,a,a+.16)*(1-span(t,b,b+.13));show(beats[i],v);beats[i].style.transform=calm.matches?'':`translateY(${(t<(a+b)/2?16:-16)*(1-v)}px)`});
 // Maya's card is built around the big picture as it shrinks: her server bar is there from the start.
 maya.style.cssText=`visibility:visible;left:${L.a[0]}px;top:${L.a[1]}px`;const edge=span(t,.55,.95);
 for(const e of [maya.querySelector('.pc-bar'),maya.querySelector('.screen')])e.style.opacity=edge;
 body.style.transform=`translate(${mix(L.dock[0],0,u)}px,${mix(L.dock[1],0,u)}px)`;body.style.width=mix(L.wide,L.cw,u)+'px';const r=12*(1-edge);body.style.borderRadius=`${r}px ${r}px 12px 12px`;
 move(theo,mix(W+60,L.b[0],L.tall?1:u),L.tall?mix(H+60,L.b[1],u):L.b[1]);theo.style.visibility=u>.01?'visible':'hidden';
 // What the two apps say
 if(t<1.7)set(maya,'running','','');else if(t<2.95)set(maya,'stopping',STOP[t<1.92?0:t<2.15?1:2],'');else if(t<4.45)set(maya,'stopped','','Sent to the group');else set(maya,'remote','','Theo is hosting this server');
 if(t<2.95)set(theo,'remote','',t<1.7?'Maya is hosting this server':'Maya is stopping the server');else if(t<3.62)set(theo,'ready','','The latest world is ready');else if(t<4.45)set(theo,'starting',START[t<3.8?0:t<4.05?1:2],'');else set(theo,'running','','');
 t<2.6?point(t,maya,1.7):point(t,theo,3.62);
 // The world: the whole first screen, then Maya's PC, then a small copy with the group, then Theo's PC
 const start=L.hero.map((v,i)=>mix(v,L.A[i],u)),back=t<3.4,from=back?start:L.G,to=back?L.G:L.B,raw=back?(t-2.12)/.86:(t-3.66)/.9;
 const go=calm.matches?(raw>.5?1:0):clamp(raw),held=back?span(t,2.85,3):1-span(t,3.62,3.72);show(kept,held);move(kept,...L.label);
 if(blocks)blocks.draw({light:slow>24,width:W,height:H,from,to,move:go,lift:Math.min(90,L.cw*.16),zoom:mix(1.05,1,u),focus:[.42,.32],change:back?0:-1,down:!back});
 else{const [x,y,w,h]=go<.5?from:to,late=!back&&go>=.5;for(const [e,on] of [[day,!late],[night,late]]){e.style.cssText=on?`visibility:visible;transform:translate(${x}px,${y}px);width:${w}px;height:${h}px`:'visibility:hidden'}}
}
const goal=()=>clamp((scrollY-scene.offsetTop)/(scene.offsetHeight-H)*(END+.45),0,END);
function tick(ms){
 if(slow<=24)slow=ms-last>42?slow+1:Math.max(0,slow-1); // a PC that can't keep up gets fewer pixels, not a slower page
 const dt=clamp(ms-last,8,60);last=ms;const g=goal();
 now=calm.matches?g:now+(g-now)*(1-Math.exp(-dt/110));if(Math.abs(g-now)<.0006)now=g;
 if(scene.getBoundingClientRect().bottom>0)paint(now);
 page();
 if(!document.hidden&&now!==g)requestAnimationFrame(tick);else busy=false; // nothing moves unless you do
}
const wake=()=>{if(!busy){busy=true;last=performance.now();requestAnimationFrame(tick)}};

// ---------- The rest of the page ----------
const cards=all('.card'),dawn=$('.dawn'),dawnImage=$('.dawn img');
function page(){
 bar.classList.toggle('solid',scene.getBoundingClientRect().bottom<H-60);
 // A card steps back as the next one slides over it.
 cards.forEach((c,i)=>{const n=cards[i+1];if(!n||calm.matches||innerWidth<=1020){c.style.transform='';return}const a=c.offsetHeight,d=n.getBoundingClientRect().top-c.getBoundingClientRect().top;c.style.transform=`scale(${1-.05*clamp(1-(d-12)/a)})`});
 const r=dawn.getBoundingClientRect();if(r.top<innerHeight&&r.bottom>0&&!calm.matches)dawnImage.style.transform=`translateY(${-r.height*.12*clamp((innerHeight-r.top)/(innerHeight+r.height))}px)`;
}

// Minecraft's own Direct Connection screen: the address is typed one letter at a time.
const typed=$('.typed');
function type(){if(calm.matches)return typed.classList.add('done');const LETTERS=27,FROM=18.8,TO=57.8;let n=0;const id=setInterval(()=>{typed.style.setProperty('--typed',mix(FROM,TO,++n/LETTERS)+'%');if(n>=LETTERS){clearInterval(id);setTimeout(()=>typed.classList.add('done'),350)}},52)}

// Drag between plain Minecraft and the modded view
const compare=$('.compare'),range=$('.compare input'),split=v=>{const r=compare.getBoundingClientRect(),view=compare.parentNode.getBoundingClientRect();compare.style.setProperty('--x',(view.left-r.left+view.width*v/100)/r.width*100+'%')};
let touched=false;range.addEventListener('input',()=>{touched=true;split(+range.value)});
function sweep(){if(calm.matches)return;const from=performance.now();(function f(ms){if(touched)return;const u=ease((ms-from)/1500);range.value=mix(96,50,u);split(mix(96,50,u));if(u<1)requestAnimationFrame(f)})(from)}

// The castle is rebuilt block by block, from the ground up; the button blows it up again.
const intact=$('.intact'),wrecked=$('.wrecked'),blockView=$('.backup canvas'),button=$('#restore');let broken=false,rebuilding=false;
const TILE=48,order=[];for(let y=0,s=5;y<24;y++)for(let x=0;x<31;x++){s=s*16807%2147483647;order.push([x,y,s/2147483647])}
async function rebuild(toBroken,quick){
 if(rebuilding)return;rebuilding=true;const from=toBroken?intact:wrecked,to=toBroken?wrecked:intact;
 const end=()=>{broken=toBroken;wrecked.style.visibility=broken?'visible':'hidden';blockView.style.display='none';button.textContent=broken?'Restore backup':'Blow it up';rebuilding=false};
 try{for(const i of [from,to]){i.loading='eager';await i.decode()}}catch{return end()}
 if(quick||calm.matches)return end();
 const c=blockView.getContext('2d'),k=to.naturalWidth/1488,length=toBroken?650:1500;c.drawImage(from,0,0,1488,1152);blockView.style.display='block';
 const began=performance.now(),left=new Set(order);
 (function f(ms){const t=(ms-began)/length;
  for(const o of left){const [x,y,r]=o,X=x*TILE,Y=y*TILE,late=toBroken?Math.hypot(x-17,y-12)/26*.5+r*.12:(23-y)/23*.62+r*.18,u=clamp((t-late)/.2);if(u<=0)continue;
   const s=TILE*ease(u);c.drawImage(to,(X+(TILE-s)/2)*k,(Y+(TILE-s)/2)*k,s*k,s*k,X+(TILE-s)/2,Y+(TILE-s)/2,s,s);if(u>=1)left.delete(o)}
  left.size?requestAnimationFrame(f):end()})(began);
}
button.onclick=()=>rebuild(!broken);

const jobs=new Map([[typed,type],[compare,sweep],[wrecked.closest('.fill'),()=>{if(!calm.matches)setTimeout(()=>broken&&rebuild(false),500)}]]);
const seen=new IntersectionObserver(list=>list.forEach(e=>{if(!e.isIntersecting)return;seen.unobserve(e.target);jobs.has(e.target)?jobs.get(e.target)():e.target.classList.add('in')}),{rootMargin:'0px 0px -12% 0px'});
all('.rise').forEach(e=>seen.observe(e));
const deep=new IntersectionObserver(list=>list.forEach(e=>{if(!e.isIntersecting)return;deep.unobserve(e.target);jobs.get(e.target)()}),{threshold:.45});
for(const e of jobs.keys())deep.observe(e===typed?typed.closest('.fill'):e);
jobs.set(typed.closest('.fill'),type);
if(!calm.matches){const near=new IntersectionObserver(([e])=>{if(e.isIntersecting){near.disconnect();rebuild(true,true)}},{rootMargin:'900px'});near.observe($('.backup'))}

layout();worlds.classList.add('placed');now=goal();paint(now);page();split(50);
document.fonts.ready.then(()=>{layout();paint(now)});
addEventListener('scroll',wake,{passive:true});addEventListener('resize',()=>{layout();split(+range.value);paint(now);wake()});document.addEventListener('visibilitychange',wake);calm.addEventListener('change',()=>{paint(now);wake()});
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();blocks=null;canvas.remove();paint(now)});
if(window.Blocks)Promise.all([day.decode(),night.decode()]).then(()=>{try{blocks=Blocks(canvas,[day,night])}catch(e){console.error(e)}if(blocks)day.style.visibility=night.style.visibility='hidden';paint(now)}).catch(()=>{});
