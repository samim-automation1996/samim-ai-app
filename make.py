s=open("index.html",encoding="utf-8").read()
code='''async function make(i,body){
const E=id=>document.getElementById(id),img=i===1;
const inp=E(img?"imagePrompt":"fbTopic");
const run=E(img?"imageRun":"fbGenerate");
const res=E(img?"imagePreview":"fbPreview");
const st=E(img?"imageStatus":"fbStatus");
let out=E("officeOut");
if(!out){out=document.createElement("div");out.id="officeOut";
out.style.cssText="margin-top:10px;padding:12px;border:1px solid #22e6ff;border-radius:16px;white-space:pre-wrap";
page.appendChild(out);}
const d=get(A[i][0]);d.n++;save();
res.hidden=true;
if(img)res.removeAttribute("src");else res.textContent="";
await say("জি বস, কাজ ধরলাম।",A[i][2]);
out.textContent="তৈরি হচ্ছে...";
inp.value=body;run.click();
let ok=false;
for(let k=0;k<90&&!ok;k++){await wait(1000);
ok=!res.hidden&&!!(img?res.getAttribute("src"):res.textContent.trim());
if(!ok&&st.textContent)out.textContent=st.textContent;}
d.err=!ok;if(!ok)d.bad++;save();
if(ok){out.textContent="";
if(img){const p=new Image();p.src=res.src;p.style.width="100%";
const l=document.createElement("a");l.href=res.src;
l.download="samim-ai-image.png";l.textContent="⬇️ ডাউনলোড";
l.style.color="#22e6ff";out.append(p,l);}
else{const t1=res.textContent;
const c=document.createElement("button");c.type="button";
c.textContent="📋 Copy";
c.onclick=()=>navigator.clipboard.writeText(t1);
out.append(t1+"\\n",c);}}
await say(ok?"বস, রেডি হয়ে গেছে।":"বস, কাজটা হয়নি।",A[i][2]);}
'''
a="async function work(q){"
b='else{await say("জি বস, "'
if s.count(a)==1 and s.count(b)==1:
    s=s.replace(b,"else if(i===1||i===3){await make(i,body);}\n"+b)
    s=s.replace(a,code+a)
    open("index.html","w",encoding="utf-8").write(s);print("OK")
else:
    print("মেলেনি")
