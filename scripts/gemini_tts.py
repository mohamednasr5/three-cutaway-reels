"""Gemini TTS (voice: Algieba) -> 24 kHz mono 16-bit PCM, with disk cache.

Needs GEMINI_API_KEY (or GOOGLE_API_KEY). Standard library only.
"""
import array
import base64
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = "gemini-2.5-flash-preview-tts"
DEFAULT_VOICE = "Algieba"
# Style is English on purpose: it is followed more reliably than Arabic instructions
# and is far less likely to be read aloud by the model.
DEFAULT_STYLE = (
    "Speak in Egyptian Arabic colloquial dialect (Cairo street Arabic, never Modern Standard Arabic). "
    "Tone: warm, friendly and fast-paced, like explaining something exciting to a close friend. "
    "Lively and natural, not a formal newsreader. Say"
)
RATE = 24000


def api_key():
    k = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not k:
        raise SystemExit("Set GEMINI_API_KEY (or use --mock for an offline dry run).")
    return k


def mock_pcm(text):
    """Silent placeholder whose length approximates fast Egyptian speech."""
    secs = max(1.6, len(text) / 13.0)
    return bytes(int(secs * RATE) * 2), RATE


def trim(pcm, rate=RATE, thresh=350, pad=0.07):
    """Cut leading/trailing near-silence so timing is tight (keeps `pad` seconds)."""
    a = array.array("h")
    a.frombytes(pcm[: len(pcm) // 2 * 2])
    n = len(a)
    i, j = 0, n - 1
    while i < n and abs(a[i]) < thresh:
        i += 1
    while j > i and abs(a[j]) < thresh:
        j -= 1
    p = int(pad * rate)
    i, j = max(0, i - p), min(n, j + p)
    return a[i:j].tobytes()


def synth(text, voice=DEFAULT_VOICE, model=DEFAULT_MODEL, style=None, cache_dir=None, retries=7):
    style = style or DEFAULT_STYLE
    prompt = f"{style}: {text}"
    h = hashlib.sha1(f"{model}|{voice}|{prompt}".encode("utf-8")).hexdigest()[:20]
    cp = Path(cache_dir) / f"{h}.pcm" if cache_dir else None
    if cp and cp.exists():
        return cp.read_bytes(), RATE
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
        },
    }).encode("utf-8")
    key = api_key()
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(
            API.format(model=model), data=body,
            headers={"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.loads(r.read())
            parts = data["candidates"][0]["content"]["parts"]
            inline = next(p["inlineData"] for p in parts if "inlineData" in p)
            m = re.search(r"rate=(\d+)", inline.get("mimeType", ""))
            rate = int(m.group(1)) if m else RATE
            pcm = base64.b64decode(inline["data"])
            if rate != RATE:
                raise RuntimeError(f"unexpected sample rate {rate}")
            pcm = trim(pcm)
            if cp:
                cp.parent.mkdir(parents=True, exist_ok=True)
                cp.write_bytes(pcm)
            return pcm, rate
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}: {e.read()[:300]!r}"
            if e.code in (400, 401, 403, 404):
                raise SystemExit(f"TTS request rejected -> {last}")
            time.sleep(min(60, 8 * (attempt + 1)))
        except (StopIteration, KeyError, IndexError, RuntimeError, urllib.error.URLError, TimeoutError) as e:
            # Gemini TTS occasionally answers with text instead of audio: just retry.
            last = repr(e)
            time.sleep(2 + 2 * attempt)
    raise SystemExit(f"TTS failed after {retries} attempts: {last}")
