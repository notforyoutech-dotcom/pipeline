"""Narration: ElevenLabs when ELEVENLABS_API_KEY is set, else offline Piper (en_US lessac)."""
import os
import re
import wave
from pathlib import Path

MODEL = Path(__file__).resolve().parent.parent / "assets" / "voice" / "en_US-lessac-medium.onnx"
_voice = None

_SUBS = [
    (r"(\d)\s?mAh", r"\1 milliamp hours"), (r"(\d)\s?Hz", r"\1 hertz"), (r"(\d)\s?dB", r"\1 decibels"),
    (r"(\d)\s?W\b", r"\1 watts"), (r"(\d)\s?h\b", r"\1 hours"), (r"(\d)\s?%", r"\1 percent"),
    (r"\bANC\b", "A N C"), (r"\bLDAC\b", "L D A C"), (r"\bUSB-C\b", "U S B C"), (r"\bGaN\b", "gan"),
    (r"\bBuy if:", "Buy it if"), (r"\bSkip if:", "Skip it if"),
]


def clean(text: str) -> str:
    for a, b in _SUBS:
        text = re.sub(a, b, text)
    return text.replace("\n", ". ").replace(" - ", ", ")


def available() -> bool:
    return bool(os.environ.get("ELEVENLABS_API_KEY")) or MODEL.exists()


def synth_eleven(text: str, out: Path) -> float:
    import requests
    vid = os.environ.get("ELEVENLABS_VOICE_ID") or "fIZCvZKbNUrjUjDHiI4U"
    r = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=pcm_22050",
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"},
        json={"text": clean(text), "model_id": os.environ.get("ELEVENLABS_MODEL") or "eleven_flash_v2_5",
              "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "speed": 1.05}},
        timeout=60)
    r.raise_for_status()
    pcm = r.content
    with wave.open(str(out), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(22050)
        wf.writeframes(pcm)
    return len(pcm) / 2 / 22050


def synth(text: str, out: Path) -> float:
    """Write a wav for text, return its length in seconds."""
    global _voice
    if os.environ.get("ELEVENLABS_API_KEY"):
        try:
            return synth_eleven(text, out)
        except Exception as e:
            print("elevenlabs failed, falling back:", e)
            if not MODEL.exists():
                raise
    from piper import PiperVoice
    if _voice is None:
        _voice = PiperVoice.load(str(MODEL))
    with wave.open(str(out), "wb") as wf:
        from piper import SynthesisConfig
        _voice.synthesize_wav(clean(text), wf, syn_config=SynthesisConfig(length_scale=0.82))
    with wave.open(str(out), "rb") as r:
        return r.getnframes() / r.getframerate()
