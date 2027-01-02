route='''
@app.route("/boss")
def boss_order():
    q = request.args.get("q", "")[:500]
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           + GEMINI_MODEL + ":generateContent")
    head = {"Content-Type": "application/json", "x-goog-api-key": GEMINI_KEY}
    def ai(p):
        b = {"contents": [{"parts": [{"text": p}]}],
             "generationConfig": {"responseMimeType": "application/json"}}
        r = urllib.request.Request(url, json.dumps(b).encode(), head)
        with urllib.request.urlopen(r, timeout=60) as x:
            d = json.loads(x.read())
        return json.loads(d["candidates"][0]["content"]["parts"][0]["text"])
    try:
        out = ai("You manage workers: voice (read text aloud), image, video, "
                 "fb (write a post), bday (birthday wish), song, none. "
                 "Reply JSON {agent, body, post}. body: text to read, image "
                 "description, birthday name, or topic. post: only for fb, a "
                 "short Bengali post that follows the order. Order: " + q)
        if out.get("agent") == "fb":
            c = ai("Check this Bengali post for spelling, grammar, made-up facts "
                   "and whether it follows the order. Fix it. Reply JSON "
                   "{post, note}; note: one Bengali line on what you fixed. "
                   "Order: " + q + " Post: " + str(out.get("post")))
            out.update(c)
        code = 200
    except Exception as e:
        print("Boss error:", e)
        out, code = {"error": str(e)[:100]}, 502
    res = jsonify(out)
    res.headers["Access-Control-Allow-Origin"] = "*"
    return res, code
'''
js='''const WHO=["voice","image","video","fb","bday","song"];
async function order(q){q=q.trim();if(meet||!q)return;meet=true;
await say("জি বস, কাজটা বুঝে নিচ্ছি।","#ffd83d");
let j;try{const r=await fetch("https://samim-ai-app.onrender.com/boss?q="+encodeURIComponent(q));
j=await r.json();if(!r.ok)throw 0;}
catch(e){await say("বস, এখন কাজ বুঝতে পারলাম না। একটু পরে দিন।","#ffd83d");bub.style.display="none";meet=false;return;}
const i=WHO.indexOf(j.agent);
if(i<0){await say("বস, এই কাজের রোবট আমাদের নেই।","#ffd83d");}
else{await say("এটা "+A[i][1]+" রোবটের কাজ।","#ffd83d");
if(i===3){const d=get("fb");d.n++;d.err=false;save();
let out=document.getElementById("officeOut");
if(!out){out=document.createElement("div");out.id="officeOut";
out.style.cssText="margin-top:10px;padding:12px;border:1px solid #22e6ff;border-radius:16px;white-space:pre-wrap";page.appendChild(out);}
const post=String(j.post||"");out.textContent=post;
const c=document.createElement("button");c.type="button";c.textContent="📋 Copy";
c.style.display="block";c.onclick=()=>navigator.clipboard.writeText(post);out.appendChild(c);
await say("বস, যাচাই করে পোস্ট রেডি করেছি। "+(j.note||""),"#ffd83d");}
else{meet=false;await work(A[i][1]+": "+(j.body||q));return;}}
bub.style.display="none";meet=false;}
'''
a=open("cloud_app.py",encoding="utf-8").read()
s=open("index.html",encoding="utf-8").read()
x="function addTask(){"
y="work(x.value);"
if s.count(x)==1 and s.count(y)==1 and "boss_order" not in a:
    s=s.replace(y,"order(x.value);").replace(x,js+x)
    s=s.replace("যেমন: জন্মদিন: রহিম","বস, কী কাজ করতে হবে লিখুন")
    open("cloud_app.py","a",encoding="utf-8").write(route)
    open("index.html","w",encoding="utf-8").write(s)
    print("OK")
else:
    print("মেলেনি")
