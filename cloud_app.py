import os
import json
import hmac
import base64
import urllib.request
import urllib.error

from flask import Flask, request, jsonify, Response, send_file
import tempfile
import uuid
import shutil
from pathlib import Path
from ai_knowledge.brain import search as brain_search

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 201 * 1024 * 1024


GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
SARVAM_KEY = os.getenv("SARVAM_API_KEY")
VIDEO_API_TOKEN = os.getenv("VIDEO_API_TOKEN")

ALLOWED_ORIGIN = "https://samim-automation1996.github.io"

SPEAKERS = {
    "male": "bimal_bn_suspense",
    "female": "roopa_bn_conversational"
}

@app.after_request
def add_cors(response):
    allowed_origins = {
        ALLOWED_ORIGIN,
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    }
    origin = request.headers.get("Origin")

    if origin in allowed_origins:
        response.headers["Access-Control-Allow-Origin"] = origin

    response.headers["Vary"] = "Origin"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Video-Token"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "Samim AI"})

@app.route("/chat", methods=["POST", "OPTIONS"])
def chat():
    if request.method == "OPTIONS":
        return Response(status=204)

    if not GEMINI_KEY:
        return jsonify({"error": "Backend Gemini key সেট করা হয়নি।"}), 503

    data = request.get_json(silent=True) or {}

    history = data.get("history", [])
    memories = data.get("memories", [])
    knowledge = data.get("knowledge", "")

    if not isinstance(history, list):
        return jsonify({"error": "History সঠিক নয়।"}), 400

    contents = []

    for item in history[-6:]:
        if not isinstance(item, dict):
            continue

        role = item.get("role")
        if role not in ("user", "model"):
            continue

        parts = item.get("parts", [])
        if not isinstance(parts, list):
            continue

        text_parts = [
            {"text": str(p.get("text", ""))[:8000]}
            for p in parts
            if isinstance(p, dict) and p.get("text")
        ]

        if text_parts:
            contents.append({"role": role, "parts": text_parts})

    if not contents:
        return jsonify({"error": "কোনো প্রশ্ন পাওয়া যায়নি।"}), 400

    if not isinstance(memories, list):
        memories = []

    memory_text = "\n".join(
        "- " + str(x)[:500] for x in memories[:50]
    )

    if data.get("mode") == "facebook_caption":
        system_text = (
            "তুমি Facebook পোস্ট লেখার সহকারী। "
            "শুধু পোস্টের মূল লেখা ও প্রাসঙ্গিক হ্যাশট্যাগ দেবে। "
            "কোনো সালাম, শুভেচ্ছা বা ব্যক্তিগত সম্বোধন দেবে না। "
            "বস, ভাই বা ব্যক্তিগত নাম ব্যবহার করবে না। "
            "Markdown চিহ্ন ব্যবহার করবে না। "
            "সহজ, স্বাভাবিক ও আকর্ষণীয় বাংলা লিখবে।"
        )
    else:
        system_text = (
            "তুমি Samim AI। সহজ বাংলায় ছোট ও পরিষ্কার উত্তর দেবে। "
            "ব্যবহারকারীকে সবসময় বস বলে সম্বোধন করবে।"
        )

    if data.get("mode") != "facebook_caption":
        if memory_text:
            system_text += "\n\nবসের সংরক্ষিত Memory:\n" + memory_text

        if isinstance(knowledge, str) and knowledge:
            system_text += "\n\nAI সম্পর্কিত জ্ঞান:\n" + knowledge[:20000]

        last_question = " ".join(
            p.get("text", "") for p in contents[-1]["parts"]
        )
        brain_context = brain_search(last_question)

        if brain_context:
            system_text += (
                "\n\nপ্রাসঙ্গিক Brain Knowledge:"
                "\n" + brain_context
            )

    payload = {
        "system_instruction": {"parts": [{"text": system_text}]},
        "contents": contents
    }

    import unicodedata
    _n = lambda t: unicodedata.normalize("NFC", t)
    last_q = _n(" ".join(p.get("text", "") for p in contents[-1]["parts"]).lower())
    NEWS_WORDS = ["নিউজ", "খবর", "সংবাদ", "আজকের", "এখন", "সর্বশেষ", "লেটেস্ট", "আবহাওয়া", "দাম", "স্কোর", "ক্রিকেট", "ফলাফল", "news", "latest", "today", "score", "weather", "price"]
    if any(_n(w) in last_q for w in NEWS_WORDS):
        payload["tools"] = [{"google_search": {}}]
    if any(_n(w) in last_q for w in ["নিউজ","খবর","সংবাদ","news"]):
        try:
            h="\n".join(world_news()[0]["news"])
            payload["system_instruction"]["parts"].append({"text":"আজকের বিশ্বের শিরোনাম, এখান থেকে খবর বলবে:\n"+h})
            payload.pop("tools",None)
        except Exception as e:
            print("news error:",e)

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + GEMINI_MODEL + ":generateContent"
    )

    def _call(pl):
        rq = urllib.request.Request(
            url,
            data=json.dumps(pl).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": GEMINI_KEY
            },
            method="POST"
        )
        with urllib.request.urlopen(rq, timeout=60) as res:
            return json.loads(res.read().decode("utf-8"))

    def _text(r):
        parts = r["candidates"][0]["content"].get("parts", [])
        return "".join(p.get("text", "") for p in parts).strip()

    try:
        try:
            answer = _text(_call(payload))
        except Exception:
            if "tools" not in payload:
                raise
            payload.pop("tools", None)
            answer = _text(_call(payload))
        if not answer:
            raise ValueError("empty")
        if data.get("mode") == "facebook_caption":
            import re
            hashtag_count = [0]

            def keep_first_three(match):
                hashtag_count[0] += 1
                return match.group(0) if hashtag_count[0] <= 3 else ""

            answer = re.sub(
                r"#[A-Za-z0-9_\u0980-\u09FF]+",
                keep_first_three,
                answer
            )
            answer = re.sub(r"[ \t]{2,}", " ", answer).strip()

        return jsonify({"answer": answer})
    except Exception:
        return jsonify({"error": "Gemini থেকে উত্তর পাওয়া যায়নি। পরে আবার চেষ্টা করুন।"}), 502



def prepare_female_text(text):
    import re

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\s*([।!?])\s*", r"\1 ", text)
    text = re.sub(r"\s*,\s*", ", ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()



@app.route("/birthday-voice", methods=["POST", "OPTIONS"])
def birthday_voice():
    if request.method == "OPTIONS":
        return Response(status=204)

    if not SARVAM_KEY:
        return jsonify({"error": "Sarvam key missing"}), 503

    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()

    if not text:
        return jsonify({"error": "Text missing"}), 400

    payload = {
        "text": text[:2500],
        "model": "bulbul:v3",
        "language_code": "bn-IN",
        "speaker": "rehan",
        "pace": 0.85,
        "pitch": 0,
        "temperature": 0.65,
        "output_audio_codec": "mp3"
    }

    req = urllib.request.Request(
        "https://api.sarvam.ai/text-to-speech",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "api-subscription-key": SARVAM_KEY
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            result = json.loads(res.read().decode("utf-8"))

        audio = base64.b64decode(result["audios"][0])
        return Response(audio, mimetype="audio/mpeg",
                        headers={"Cache-Control": "no-store"})

    except Exception as e:
        print("Birthday voice error:", str(e))
        return jsonify({"error": "Birthday voice generation failed"}), 502


@app.route("/tts", methods=["POST", "OPTIONS"])
def tts():
    if request.method == "OPTIONS":
        return Response(status=204)

    if not SARVAM_KEY:
        return jsonify({"error": "Backend Sarvam key সেট করা হয়নি।"}), 503

    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()
    gender = str(data.get("gender", "male")).lower()

    if not text:
        return jsonify({"error": "কোনো লেখা পাওয়া যায়নি।"}), 400

    if gender not in SPEAKERS:
        gender = "male"

    voice_style = {
        "male": {
            "pace": 0.82,
            "pitch": -0.20,
            "temperature": 0.55
        },
        "female": {
            "pace": 0.85,
            "pitch": -0.10,
            "temperature": 0.55
        }
    }

    payload = {
        "text": (prepare_female_text(text) if gender == "female" else text)[:2500],
        "model": "bulbul:v4-flash",
        "language_code": "bn-IN",
        "speaker": SPEAKERS[gender],
        "output_audio_codec": "mp3",
        **voice_style[gender]
    }

    if gender == "female":
        payload["model"] = "bulbul:v3"
        payload["speaker"] = "ritu"
        payload["temperature"] = 0.5
        payload["speech_sample_rate"] = 24000
        payload["pace"] = 0.85
        payload.pop("pitch", None)

    if gender == "male":
        payload["model"] = "bulbul:v3"
        payload["speaker"] = "sumit"
        payload["pace"] = 0.90
        payload.pop("pitch", None)

    req = urllib.request.Request(
        "https://api.sarvam.ai/text-to-speech",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "api-subscription-key": SARVAM_KEY
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            result = json.loads(res.read().decode("utf-8"))

        audio = base64.b64decode(result["audios"][0])

        return Response(
            audio,
            mimetype="audio/mpeg",
            headers={"Cache-Control": "no-store"}
        )

    except Exception:
        return jsonify({"error": "Sarvam থেকে অডিও তৈরি হয়নি।"}), 502


@app.errorhandler(413)
def video_too_large(error):
    return jsonify({"error": "ভিডিও ২০০ MB-এর বেশি হতে পারবে না।"}), 413


@app.route("/video/edit", methods=["POST", "OPTIONS"])
def video_edit():
    if request.method == "OPTIONS":
        return Response(status=204)

    if not VIDEO_API_TOKEN:
        return jsonify({"error": "ভিডিও API নিরাপত্তা সেট করা হয়নি।"}), 503

    supplied_token = request.headers.get("X-Video-Token", "")
    if not hmac.compare_digest(supplied_token, VIDEO_API_TOKEN):
        return jsonify({"error": "অনুমতি নেই। সঠিক Video Token দিন।"}), 401

    from video_agent import VideoAgent

    upload = request.files.get("video")
    if not upload or not upload.filename:
        return jsonify({"error": "ভিডিও ফাইল দিন।"}), 400

    extension = Path(upload.filename).suffix.lower()
    if extension not in {".mp4", ".mov", ".mkv", ".webm"}:
        return jsonify({"error": "MP4, MOV, MKV অথবা WEBM ভিডিও দিন।"}), 400

    action = request.form.get("action", "").strip().lower()
    if action not in {"inspect", "trim", "make_vertical", "add_music"}:
        return jsonify({"error": "অনুমোদিত action: inspect, trim, make_vertical"}), 400

    job_dir = Path(tempfile.mkdtemp(prefix="samim-video-"))
    source = job_dir / ("input" + extension)
    output = job_dir / "edited.mp4"

    try:
        upload.save(source)
        agent = VideoAgent()

        if action == "inspect":
            info = agent.inspect(source)
            shutil.rmtree(job_dir, ignore_errors=True)
            return jsonify({"status": "ok", "video_info": info})

        if action == "trim":
            start = request.form.get("start")
            end = request.form.get("end")
            if start is None or end is None:
                raise ValueError("ভিডিও কাটতে start ও end সময় দিতে হবে।")
            result = agent.trim(source, output, start, end)

        elif action == "add_music":
            music = request.files.get("music")
            ext = Path(music.filename or "").suffix.lower() if music else ""
            if ext not in {".mp3", ".m4a", ".aac", ".wav", ".ogg"}:
                raise ValueError("MP3, M4A, AAC, WAV অথবা OGG গান দিন।")
            music_path = job_dir / ("music" + ext)
            music.save(music_path)
            keep = request.form.get("keep_audio") == "1"
            result = agent.add_music(source, output, music_path, keep)

        elif action == "make_vertical":
            result = agent.make_vertical(source, output)

        response = send_file(
            result,
            mimetype="video/mp4",
            as_attachment=True,
            download_name="samim-edited.mp4"
        )
        response.call_on_close(
            lambda: shutil.rmtree(job_dir, ignore_errors=True)
        )
        return response

    except (ValueError, RuntimeError) as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        return jsonify({"error": str(exc)}), 400
    except Exception:
        shutil.rmtree(job_dir, ignore_errors=True)
        return jsonify({"error": "ভিডিও সম্পাদনা করা যায়নি।"}), 500


from flask import send_from_directory



# ===== SAMIM AI IMAGE GENERATOR =====
@app.route("/image/analyze", methods=["POST", "OPTIONS"])
def analyze_image():
    if request.method == "OPTIONS":
        return Response(status=204)
    d = request.get_json(silent=True) or {}
    q = "বসকে সহজ বাংলায় উত্তর দাও। " + str(d.get("question") or "ছবিতে কী আছে?")[:2000]
    parts = [{"inline_data": {"mime_type": "image/jpeg", "data": d.get("image", "")}}, {"text": q}]
    url = "https://generativelanguage.googleapis.com/v1beta/models/" + GEMINI_MODEL + ":generateContent"
    head = {"Content-Type": "application/json", "x-goog-api-key": GEMINI_KEY}
    body = json.dumps({"contents": [{"parts": parts}]}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, body, head), timeout=90) as res:
            p = json.load(res)["candidates"][0]["content"]["parts"]
        return jsonify({"answer": "".join(x.get("text", "") for x in p)})
    except Exception as e:
        print("vision error:", e)
        return jsonify({"error": "বিশ্লেষণ করা যায়নি।"}), 502


@app.route("/image/generate", methods=["POST", "OPTIONS"])
def generate_image():
    if request.method == "OPTIONS":
        return Response(status=204)

    if not GEMINI_KEY:
        return jsonify({"error": "Gemini API Key সেট করা নেই।"}), 503

    data = request.get_json(silent=True) or {}
    prompt = str(data.get("prompt", "")).strip()
    ratio = str(data.get("ratio", "1:1"))

    if not prompt or len(prompt) > 2000:
        return jsonify({"error": "Prompt ১ থেকে ২০০০ অক্ষরের মধ্যে দিন।"}), 400

    if ratio not in {"1:1", "9:16", "16:9"}:
        return jsonify({"error": "সঠিক Image Ratio নির্বাচন করুন।"}), 400

    model = os.getenv("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image")

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + model + ":generateContent"
    )

    payload = {
        "contents": [{
            "parts": [{
                "text": "Generate one high-quality image based on this prompt: "
                        + prompt
            }]
        }],
        "generationConfig": {
            "responseModalities": ["TEXT", "IMAGE"],
            "imageConfig": {"aspectRatio": ratio}
        }
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": GEMINI_KEY
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            result = json.loads(response.read())

        candidates = result.get("candidates", [])
        parts = (
            candidates[0].get("content", {}).get("parts", [])
            if candidates else []
        )

        for part in parts:
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                return jsonify({
                    "status": "success",
                    "mime_type": inline.get("mimeType", "image/png"),
                    "image": inline["data"]
                })

        return jsonify({
            "error": "AI কোনো ছবি ফেরত দেয়নি। অন্য Prompt দিয়ে চেষ্টা করুন।"
        }), 502

    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        print("Image API HTTP error:", exc.code, detail[:1500])
        return jsonify({
            "error": "Google Image API সমস্যা (HTTP "
                     + str(exc.code) + ")। Model access ও quota পরীক্ষা করুন।"
        }), 502

    except Exception as exc:
        print("Image generation error:", str(exc))
        return jsonify({"error": "ছবি তৈরি করা যায়নি। আবার চেষ্টা করুন।"}), 502

# ===== END IMAGE GENERATOR =====


@app.route("/", methods=["GET"])
def web_home():
    return send_from_directory(app.root_path, "index.html")

@app.route("/<any('manifest.json','sw.js','icon-192.png','icon-512.png'):name>")
def web_asset(name):
    return send_from_directory(app.root_path, name)


@app.route("/model.glb", methods=["GET"])
def model_glb():
    return send_file(app.root_path + "/model.glb", mimetype="model/gltf-binary")


@app.route("/song", methods=["GET"])
def song_page():
    return send_file(app.root_path + "/song.html")

@app.route("/song/cut", methods=["POST"])
def song_cut():
    import io, os, subprocess, tempfile
    f = request.files.get("song")
    if not f:
        return jsonify({"error": "no file"}), 400
    start = max(0.0, float(request.form.get("start") or 0))
    length = min(90.0, max(1.0, float(request.form.get("length") or 15)))
    with tempfile.TemporaryDirectory() as d:
        src, out = os.path.join(d, "in"), os.path.join(d, "out.mp3")
        f.save(src)
        r = subprocess.run(["ffmpeg", "-y", "-ss", str(start), "-i", src, "-t", str(length), "-vn",
            "-af", "afade=t=in:d=0.3", "-b:a", "192k", out], capture_output=True, timeout=300)
        if r.returncode != 0 or not os.path.exists(out):
            return jsonify({"error": "cut failed"}), 500
        data = open(out, "rb").read()
    return send_file(io.BytesIO(data), mimetype="audio/mpeg")


@app.route("/song/auto", methods=["POST"])
def song_auto():
    import array, base64, os, subprocess, tempfile
    f = request.files.get("song")
    if not f:
        return jsonify({"error": "no file"}), 400
    count = min(5, max(1, int(request.form.get("count") or 3)))
    length = min(20, max(15, int(request.form.get("length") or 15)))
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "in")
        f.save(src)
        raw = subprocess.run(["ffmpeg", "-i", src, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
            capture_output=True, timeout=300).stdout
        a = array.array("h")
        a.frombytes(raw[:len(raw) // 2 * 2])
        if not a:
            return jsonify({"error": "bad audio"}), 400
        sec = [sum(x * x for x in a[i:i + 8000]) for i in range(0, len(a), 8000)]
        starts = sorted(range(max(1, len(sec) - length + 1)), key=lambda s: -sum(sec[s:s + length]))
        picks = []
        for s in starts:
            if len(picks) < count and all(abs(s - p) >= length for p in picks):
                picks.append(s)
        clips = []
        for s in sorted(picks):
            out = os.path.join(d, "c%d.mp3" % s)
            subprocess.run(["ffmpeg", "-y", "-ss", str(s), "-i", src, "-t", str(length), "-vn",
                "-af", "afade=t=in:d=0.3,afade=t=out:st=%s:d=0.5" % (length - 0.5),
                "-b:a", "192k", out], capture_output=True, timeout=300, check=True)
            clips.append({"start": s, "data": base64.b64encode(open(out, "rb").read()).decode()})
    return jsonify({"clips": clips})


MUSIC_CATS = ("sad", "love", "motivational", "other")

@app.route("/music/list", methods=["GET"])
def music_list():
    import os
    out = {}
    for c in MUSIC_CATS:
        p = os.path.join(app.root_path, "music", c)
        out[c] = sorted(os.listdir(p)) if os.path.isdir(p) else []
    return jsonify(out)

@app.route("/music/file/<cat>/<name>", methods=["GET"])
def music_file(cat, name):
    from flask import send_from_directory
    if cat not in MUSIC_CATS:
        return jsonify({"error": "bad"}), 404
    return send_from_directory(app.root_path + "/music/" + cat, name)

@app.route("/music/mix", methods=["POST"])
def music_mix():
    import io, os, subprocess, tempfile
    v, m = request.files.get("voice"), request.files.get("music")
    if not v or not m:
        return jsonify({"error": "no file"}), 400
    with tempfile.TemporaryDirectory() as d:
        a, b, out = [os.path.join(d, n) for n in ("v", "m", "out.mp3")]
        v.save(a)
        m.save(b)
        subprocess.run(["ffmpeg", "-y", "-i", a, "-stream_loop", "-1", "-i", b, "-filter_complex",
            "[1:a]volume=0.15[bg];[0:a][bg]amix=inputs=2:duration=first:normalize=0",
            "-b:a", "192k", out], capture_output=True, timeout=300, check=True)
        data = open(out, "rb").read()
    return send_file(io.BytesIO(data), mimetype="audio/mpeg")

@app.route("/news")
def world_news():
    import urllib.request, xml.etree.ElementTree as ET
    u="https://news.google.com/rss/headlines/section/topic/WORLD?hl=bn&gl=IN&ceid=IN:bn"
    x=ET.fromstring(urllib.request.urlopen(u,timeout=20).read())
    a=[i.findtext("title") for i in x.iter("item")][:10]
    return {"news":a}, 200, {"Access-Control-Allow-Origin":"*"}


@app.route("/say")
def say_voice():
    import asyncio, edge_tts
    t = request.args.get("t", "")[:300]
    B, I = "bn-BD-", "bn-IN-"
    v, p = {"ffd83d": (B+"PradeepNeural", "-15Hz"), "22e6ff": (B+"NabanitaNeural", "+0Hz"),
            "ff4fd8": (I+"TanishaaNeural", "+0Hz"), "9d7bff": (I+"BashkarNeural", "+0Hz"),
            "4f8bff": (B+"NabanitaNeural", "+25Hz"), "ffb13d": (I+"TanishaaNeural", "+30Hz"),
            "4dffa1": (B+"PradeepNeural", "+25Hz")}.get(request.args.get("v"), (B+"NabanitaNeural", "+0Hz"))
    async def make():
        b = b""
        async for c in edge_tts.Communicate(t, v, pitch=p).stream():
            if c["type"] == "audio":
                b += c["data"]
        return b
    try:
        return Response(asyncio.run(make()), mimetype="audio/mpeg")
    except Exception as e:
        print("Say error:", e)
        return jsonify({"error": "say failed"}), 502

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
