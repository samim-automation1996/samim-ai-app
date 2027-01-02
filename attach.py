js='''let picked=null;
function box(){let o=document.getElementById("officeOut");
if(!o){o=document.createElement("div");o.id="officeOut";
o.style.cssText="margin-top:10px;padding:12px;border:1px solid #22e6ff;border-radius:16px;white-space:pre-wrap";
page.appendChild(o);}return o;}
async function photo(f,q){if(meet)return;meet=true;const o=box();
await say("ছবি রোবট ফটোটা দেখছে।","#ff4fd8");o.textContent="দেখছি...";
const d=get("image");d.n++;
try{const m=await createImageBitmap(f),k=Math.min(1,1280/Math.max(m.width,m.height));
const c=document.createElement("canvas");c.width=m.width*k;c.height=m.height*k;
c.getContext("2d").drawImage(m,0,0,c.width,c.height);
const r=await fetch("https://samim-ai-app.onrender.com/image/analyze",{method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({image:c.toDataURL("image/jpeg",0.85).split(",")[1],question:q||"ছবিতে কী আছে?"})});
const j=await r.json();if(!j.answer)throw 0;
d.err=false;o.textContent=j.answer;
const b=document.createElement("button");b.type="button";b.textContent="📋 Copy";
b.style.display="block";b.onclick=()=>navigator.clipboard.writeText(j.answer);o.appendChild(b);
save();await say("বস, রেডি হয়ে গেছে।","#ff4fd8");}
catch(e){d.err=true;d.bad++;save();o.textContent="ফটোর কাজটা হয়নি।";
await say("বস, কাজটা হয়নি।","#ff4fd8");}
bub.style.display="none";meet=false;}
function video(f){const t2=new DataTransfer();t2.items.add(f);openWork(2);
setTimeout(()=>{const x=document.getElementById("videoFile");
x.files=t2.files;x.dispatchEvent(new Event("change",{bubbles:true}));},900);}
function send(q){const f=picked;if(!f)return order(q);picked=null;
document.getElementById("clip").textContent="📎";
if(f.type.startsWith("image/"))photo(f,q);else video(f);}
function clip(){const p=document.createElement("label");p.id="clip";p.textContent="📎";
p.style.cssText="padding:10px 14px;border:1px solid #22e6ff;border-radius:20px";
const i=document.createElement("input");i.type="file";i.accept="image/*,video/*";i.hidden=true;
i.onchange=()=>{picked=i.files[0];p.firstChild.textContent="✅";};
p.appendChild(i);return p;}
'''
s=open("index.html",encoding="utf-8").read()
x="function addTask(){"
y='order(x.value);x.value="";'
z="page.insertBefore(w,room);}"
if s.count(x)==1 and s.count(y)==1 and s.count(z)==1:
    s=s.replace(y,'send(x.value);x.value="";')
    s=s.replace(z,"w.prepend(clip());"+z)
    s=s.replace('document.getElementById("clip").textContent="📎";',
                'document.getElementById("clip").firstChild.textContent="📎";')
    s=s.replace(x,js.replace('document.getElementById("clip").textContent="📎";',
                'document.getElementById("clip").firstChild.textContent="📎";')+x)
    open("index.html","w",encoding="utf-8").write(s)
    print("OK")
else:
    print("মেলেনি")
