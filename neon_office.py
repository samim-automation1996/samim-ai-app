import os,re
JS=r'''<script id="office">
(function(){
const A=[["voice","ভয়েস","#22e6ff",/Studio/,/tts/],["image","ছবি","#ff4fd8",/Image/,/image/],
["video","ভিডিও","#9d7bff",/Video/,/video/],["fb","ফেসবুক","#4f8bff",/Facebook/,/fb|facebook/],
["bday","জন্মদিন","#ffb13d",/Birthday/,/birthday/],["song","গান","#4dffa1",/Song/,/song/]];
const desk=[[18,130],[82,130],[18,280],[82,280],[18,430],[82,430]];
const seat=[[34,200],[66,200],[28,300],[72,300],[34,400],[66,400]];
let D={};try{D=JSON.parse(localStorage.getItem("office"))||{};}catch(e){}
const week=Math.floor((Date.now()/86400000+3)/7);
if(D.week!==week)D={week:week};
const busy={},bots=[],pods=[],tags=[];let page,room,boss,bub,meet=false;
const t=document.getElementById("tiles");
const get=k=>D[k]||(D[k]={n:0,bad:0,err:false});
function save(){try{localStorage.setItem("office",JSON.stringify(D));}catch(e){}draw();}
const bot=(c,w)=>'<svg width="'+w+'" viewBox="0 0 60 72" style="filter:drop-shadow(0 0 6px '+c+')"><g fill="#121a3d" stroke="'+c+'" stroke-width="2.5"><path d="M30 10V3"/><rect x="11" y="10" width="38" height="28" rx="12"/><rect x="16" y="41" width="28" height="20" rx="7"/><path d="M16 46L6 56M44 46l10 10M23 61v9M37 61v9"/></g><rect x="17" y="18" width="26" height="11" rx="5" fill="#02040c"/><g fill="'+c+'"><circle cx="24" cy="23.5" r="3"/><circle cx="36" cy="23.5" r="3"/><circle cx="30" cy="51" r="4"/></g></svg>';
function el(h,x,y,css){const d=document.createElement("div");d.innerHTML=h;
d.style.cssText="position:absolute;transform:translateX(-50%);text-align:center;transition:left 1.3s,top 1.3s;left:"+x+"%;top:"+y+"px;"+(css||"");
room.appendChild(d);return d;}
const go=(d,p)=>{d.style.left=p[0]+"%";d.style.top=p[1]+"px";};
const home=i=>[desk[i][0],desk[i][1]-48];
const float=(d,ms)=>{const s=d.firstElementChild;if(s&&s.animate)s.animate([{transform:"translateY(0)"},{transform:"translateY(-6px)"}],{duration:ms,iterations:Infinity,direction:"alternate"});};
function draw(){if(!room)return;
A.forEach((a,i)=>{const d=get(a[0]),b=busy[a[0]];
const c=b?"#ffd83d":d.err?"#ff4d6d":"#4dffa1";
tags[i].innerHTML=a[1]+' <b style="color:'+c+'">●</b><br>'+(b?"কাজ করছে":d.err?"সমস্যা":"ফ্রি")+", ডাক "+d.n;
pods[i].style.boxShadow="0 0 "+(b?28:10)+"px "+(b?c:a[2]);
if(b&&!meet)go(bots[i],home(i));});}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
function say(text,c){bub.textContent=text;bub.style.display="block";
bub.style.borderColor=c;bub.style.boxShadow="0 0 18px "+c;}
async function meeting(){if(meet)return;meet=true;D.met=true;save();
go(boss,[50,130]);bots.forEach((m,i)=>go(m,seat[i]));
await wait(1600);say("ম্যানেজার: সবাই রিপোর্ট দাও।","#ffd83d");await wait(2300);
let n=0,bad=0;
for(let i=0;i<6;i++){const d=get(A[i][0]);n+=d.n;bad+=d.bad;
bots[i].style.scale="1.35";
say(A[i][1]+" রোবট: ডাক "+d.n+", সমস্যা "+d.bad+"।",A[i][2]);
await wait(2600);bots[i].style.scale="1";}
say("ম্যানেজার: বস, মোট ডাক "+n+", সমস্যা "+bad+"। মিটিং শেষ।","#ffd83d");
await wait(3500);bub.style.display="none";meet=false;
go(boss,[50,8]);bots.forEach((m,i)=>go(m,home(i)));}
function openWork(i){history.back();setTimeout(()=>{
const x=[...t.querySelectorAll("button")].find(q=>A[i][3].test(q.textContent));
if(x)x.click();},300);}
function build(){page=spage();page.style.color="#dff8ff";page.style.background="#040614";
const m=document.createElement("button");m.type="button";m.textContent="মিটিং শুরু";
m.style.cssText="margin-left:8px;box-shadow:0 0 12px #22e6ff";m.onclick=meeting;page.appendChild(m);
room=document.createElement("div");
room.style.cssText="position:relative;height:560px;overflow:hidden;border:1px solid #22e6ff;border-radius:22px;background:linear-gradient(#22e6ff22 1px,transparent 1px) 0 0/100% 34px,linear-gradient(90deg,#ff4fd822 1px,transparent 1px) 0 0/34px 100%,radial-gradient(circle at 50% 50%,#1b2260,#070a1f 70%)";
page.appendChild(room);
const ring=el("",50,235,"width:110px;height:110px;border-radius:50%;border:3px dashed #22e6ff;box-shadow:0 0 30px #22e6ff,inset 0 0 30px #9d7bff");
if(ring.animate)ring.animate([{rotate:"0deg"},{rotate:"360deg"}],{duration:12000,iterations:Infinity});
A.forEach((a,i)=>{const p=desk[i];
pods[i]=el("",p[0],p[1]+22,"width:88px;height:16px;border-radius:50%;background:"+a[2]+"33;border:2px solid "+a[2]);
tags[i]=el("",p[0],p[1]+44,"font-size:12px;width:34%;line-height:1.5");
bots[i]=el(bot(a[2],54),...home(i),"z-index:2;width:54px");float(bots[i],700+i*110);
bots[i].onclick=tags[i].onclick=()=>{if(!meet)openWork(i);};});
boss=el(bot("#ffd83d",68),50,8,"z-index:3;width:68px");float(boss,900);
bub=el("",50,488,"display:none;z-index:9;width:84%;padding:10px;border:2px solid;border-radius:14px;background:#0b1030;transition:none");
setInterval(()=>{if(meet||page.style.display==="none")return;
const i=Math.floor(Math.random()*6);if(busy[A[i][0]])return;
go(bots[i],[36+Math.random()*28,110+Math.random()*320]);
setTimeout(()=>{if(!meet)go(bots[i],home(i));},3000);},2000);}
const old=window.fetch;
window.fetch=async function(u,o){
let p="";try{p=new URL(u.url||u,location.href).pathname;}catch(e){}
const a=A.find(x=>x[4].test(p));
if(!a)return old.apply(this,arguments);
const k=a[0];busy[k]=(busy[k]||0)+1;draw();let ok=false;
try{const r=await old.apply(this,arguments);ok=r.ok;return r;}
finally{busy[k]--;const d=get(k);d.err=!ok;if(!ok)d.bad++;save();}};
t.addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;
const a=A.find(x=>x[3].test(b.textContent));if(a){get(a[0]).n++;save();}},true);
const b=document.createElement("button");b.type="button";b.innerHTML="<b>🏢</b>AI<br>Office";
b.onclick=()=>{if(!page)build();draw();sopen(page);
if(new Date().getDay()===5&&!D.met)meeting();};
t.appendChild(b);
})();
</script>
'''
f=os.path.expanduser("~/samim-ai-app/index.html")
s=open(f,encoding="utf-8").read()
s,c=re.subn(r'<script id="office">.*?</script>\n?',lambda m:JS,s,flags=re.S)
if c==1:
    open(f,"w",encoding="utf-8").write(s);print("OK")
else:
    print("মেলেনি",c)
