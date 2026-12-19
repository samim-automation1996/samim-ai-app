import os
import json
import base64
import urllib.request
import urllib.error

from flask import Flask, request, jsonify, Response

app = Flask(__name__)

GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
SARVAM_KEY = os.getenv("SARVAM_API_KEY")

ALLOWED_ORIGIN = "https://samim-automation1996.github.io"

SPEAKERS = {
    "male": "bimal_bn_suspense",
    "female": "sanchita_hi_romantic"
}

@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"] = ALLOWED_ORIGIN
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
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

    for item in history[-10:]:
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

    system_text = (
        "তুমি Samim AI। সহজ বাংলায় ছোট ও পরিষ্কার উত্তর দেবে। "
        "ব্যবহারকারীকে সবসময় বস বলে সম্বোধন করবে।"
    )

    if memory_text:
        system_text += "\n\nবসের সংরক্ষিত Memory:\n" + memory_text

    if isinstance(knowledge, str) and knowledge:
        system_text += "\n\nAI সম্পর্কিত জ্ঞান:\n" + knowledge[:20000]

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
            "pace": 0.80,
            "pitch": 0.00,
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
