"""Free offline narration with Piper (en_US lessac). Swap in ElevenLabs later by replacing synth()."""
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


def synth(text: str, out: Path) -> float:
    """Write a wav for text, return its length in seconds."""
    global _voice
    from piper import PiperVoice
    if _voice is None:
        _voice = PiperVoice.load(str(MODEL))
    with wave.open(str(out), "wb") as wf:
        from piper import SynthesisConfig
        _voice.synthesize_wav(clean(text), wf, syn_config=SynthesisConfig(length_scale=0.82))
    with wave.open(str(out), "rb") as r:
        return r.getnframes() / r.getframerate()
