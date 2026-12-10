"""Reel renderer: carousel draft -> 1080x1920 mp4 with lines that pop in one by one and a synthesized beat."""
import subprocess
from pathlib import Path

from PIL import Image

from bot import render

RW, RH = 1080, 1920
FPS = 30
STEP = 0.9     # seconds per reveal stage
HOLD = 1.2     # extra hold on the last stage of each slide
FADE = 0.2


def _stages(slide, idx, total):
    """Return a list of bodies to render for one slide, each showing more lines."""
    lines = [l for l in slide["body"].split("\n") if l.strip()]
    if idx == 0 or len(lines) <= 1:
        return [slide["body"]]
    if idx == total - 1:                       # verdict: BUY card first, then SKIP
        return ["\n".join(lines[:1]), "\n".join(lines)]
    return ["\n".join(lines[:k]) for k in range(1, len(lines) + 1)]


def _canvas(src: Path, dst: Path):
    im = Image.open(src).convert("RGB")
    c = Image.new("RGB", (RW, RH), "#000000")
    c.paste(im, (0, (RH - im.height) // 2))     # sits inside Instagram's safe zone
    c.save(dst, "PNG")


def render_reel(draft: dict, item_id: str, brand: str, out_dir: Path) -> str:
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = draft.get("meta")
    slides = draft["slides"]
    stills = []                                  # (png path, duration)
    render.REEL = True
    try:
        for i, s in enumerate(slides):
            bodies = _stages(s, i, len(slides))
            for k, body in enumerate(bodies):
                raw = out_dir / f"{item_id}_s{i}_{k}.png"
                render.render_slide(s["title"], body, i, len(slides), brand, raw, meta)
                cv = out_dir / f"{item_id}_s{i}_{k}_cv.png"
                _canvas(raw, cv)
                last = k == len(bodies) - 1
                stills.append((cv, STEP + (HOLD if last else 0), i))
    finally:
        render.REEL = False

    n = len(stills)
    inputs = []
    for f, dur, _ in stills:
        inputs += ["-framerate", str(FPS), "-loop", "1", "-t", f"{dur + FADE}", "-i", str(f)]
    filt, last, acc = [], "0:v", stills[0][1]
    for i in range(1, n):
        new_slide = stills[i][2] != stills[i - 1][2]
        tr = "slideleft" if new_slide else "fade"
        filt.append(f"[{last}][{i}:v]xfade=transition={tr}:duration={FADE}:offset={round(acc, 2)}[x{i}]")
        last = f"x{i}"
        acc += stills[i][1]
    total = round(acc + FADE, 2)
    beat = ("aevalsrc='0.55*sin(2*PI*52*t)*exp(-14*mod(t,0.5))"
            "+0.10*(random(0)-0.5)*exp(-45*mod(t+0.25,0.5))':s=44100:d=" + str(total))
    out = out_dir / f"{item_id}.mp4"
    cmd = ["ffmpeg", "-y", *inputs, "-f", "lavfi", "-i", beat,
           "-filter_complex", ";".join(filt),
           "-map", f"[{last}]", "-map", f"{n}:a", "-af", "volume=0.6,afade=t=out:st=%s:d=0.8" % round(total - 0.8, 2),
           "-t", str(total), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "128k",
           "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True, capture_output=True)
    return out.name


# ---- motion b-roll version ------------------------------------------------

def render_reel_motion(draft: dict, item_id: str, brand: str, out_dir: Path) -> str:
    """Same reveal timing as render_reel, with an animated original background behind the slides."""
    import numpy as np
    from bot.motion import MotionBg

    out_dir.mkdir(parents=True, exist_ok=True)
    meta = draft.get("meta") or {}
    slides = draft["slides"]
    stages = []  # (rgb layer as float array placed on the full canvas, start time, slide idx)
    render.REEL = True
    t = 0.0
    try:
        for i, s in enumerate(slides):
            bodies = _stages(s, i, len(slides))
            for k, body in enumerate(bodies):
                raw = out_dir / f"{item_id}_m{i}_{k}.png"
                render.render_slide(s["title"], body, i, len(slides), brand, raw, meta)
                im = Image.open(raw).convert("RGB")
                layer = np.zeros((RH, RW, 3), dtype=np.float32)
                y0 = (RH - im.height) // 2
                layer[y0:y0 + im.height] = np.asarray(im, dtype=np.float32)
                last = k == len(bodies) - 1
                dur = STEP + (HOLD if last else 0)
                stages.append((layer, t, dur))
                t += dur
    finally:
        render.REEL = False
    total = round(t + 0.6, 2)
    accent = render.ACCENTS.get(meta.get("category"), "#0A8CFF")
    bg = MotionBg(accent)
    beat = ("aevalsrc='0.55*sin(2*PI*52*t)*exp(-14*mod(t,0.5))"
            "+0.10*(random(0)-0.5)*exp(-45*mod(t+0.25,0.5))':s=44100:d=" + str(total))
    out = out_dir / f"{item_id}.mp4"
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{RW}x{RH}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", beat, "-af", "volume=0.6,afade=t=out:st=%s:d=0.8" % round(total - 0.8, 2),
           "-t", str(total), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    fade = 0.18
    nfr = int(total * FPS)
    for n in range(nfr):
        tt = n / FPS
        idx = max(j for j, (_, st, _) in enumerate(stages) if st <= tt) if tt >= stages[0][1] else 0
        layer, st, _ = stages[idx]
        if idx > 0 and tt - st < fade:
            a = (tt - st) / fade
            prev = stages[idx - 1][0]
            layer = prev * (1 - a) + layer * a
        base = bg.frame(tt)
        alpha = np.clip(layer.max(axis=2, keepdims=True) / 30.0, 0, 1)
        frame = base * (1 - alpha) + layer
        p.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close()
    p.wait()
    return out.name


# ---- motion b-roll + narration ---------------------------------------------

def _narration(slide, idx, total, k, bodies):
    lines = [l for l in slide["body"].split("\n") if l.strip()]
    if idx == 0:
        t = slide["title"].rstrip(".")
        name, _, price = slide["body"].partition("\n")
        price = price.replace(" on Amazon", "")
        if not price.strip():
            return f"{t}. {name}."
        return f"{t}. {name}, {price} on Amazon."
    if idx == total - 1:
        return lines[min(k, len(lines) - 1)]
    line = lines[min(k, len(lines) - 1)]
    return f"{slide['title']}. {line}" if k == 0 else line


def render_reel_vo(draft: dict, item_id: str, brand: str, out_dir: Path) -> str:
    """Motion background, line-by-line reveals timed to a spoken narration, soft beat underneath."""
    import wave
    import numpy as np
    from bot.motion import MotionBg
    from bot import voice

    out_dir.mkdir(parents=True, exist_ok=True)
    meta = draft.get("meta") or {}
    slides = draft["slides"]
    plan = []                                   # (slide idx, stage idx, body, narration text)
    slides = [dict(s, body="\n".join([l for l in s["body"].split("\n") if l.strip()][:2]))
              if 0 < n < len(draft["slides"]) - 1 else s for n, s in enumerate(slides)]
    for i, s in enumerate(slides):
        bodies = _stages(s, i, len(slides))
        for k, body in enumerate(bodies):
            plan.append((i, k, body, _narration(s, i, len(slides), k, bodies), len(bodies)))
    stages, t, pcm, SR = [], 0.0, [], 22050
    render.REEL = True
    try:
        for n, (i, k, body, text, nb) in enumerate(plan):
            wav = out_dir / f"{item_id}_v{n}.wav"
            alen = voice.synth(text, wav)
            dur = max(1.1, alen + 0.2) + (0.5 if k == nb - 1 else 0.0)
            raw = out_dir / f"{item_id}_m{i}_{k}.png"
            render.render_slide(slides[i]["title"], body, i, len(slides), brand, raw, meta)
            im = Image.open(raw).convert("RGB")
            layer = np.zeros((RH, RW, 3), dtype=np.float32)
            y0 = (RH - im.height) // 2
            layer[y0:y0 + im.height] = np.asarray(im, dtype=np.float32)
            stages.append((layer, t, dur))
            with wave.open(str(wav), "rb") as r:
                a = np.frombuffer(r.readframes(r.getnframes()), dtype=np.int16)
                SR = r.getframerate()
            seg = np.zeros(int(dur * SR), dtype=np.int16)
            seg[:min(len(a), len(seg))] = a[:len(seg)]
            pcm.append(seg)
            t += dur
    finally:
        render.REEL = False
    total = round(t + 0.5, 2)
    vo = out_dir / f"{item_id}_voice.wav"
    with wave.open(str(vo), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.concatenate(pcm).tobytes())
    accent = render.ACCENTS.get(meta.get("category"), "#0A8CFF")
    bg = MotionBg(accent)
    beat = ("aevalsrc='0.55*sin(2*PI*52*t)*exp(-14*mod(t,0.5))"
            "+0.10*(random(0)-0.5)*exp(-45*mod(t+0.25,0.5))':s=44100:d=" + str(total))
    out = out_dir / f"{item_id}.mp4"
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{RW}x{RH}", "-r", str(FPS), "-i", "-",
           "-i", str(vo), "-f", "lavfi", "-i", beat,
           "-filter_complex", "[2:a]volume=0.22[b];[1:a]volume=1.6[v];[v][b]amix=inputs=2:duration=longest:normalize=0,"
           f"afade=t=out:st={round(total - 0.6, 2)}:d=0.6[a]",
           "-map", "0:v", "-map", "[a]", "-t", str(total), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    fade, nfr = 0.18, int(total * FPS)
    for n in range(nfr):
        tt = n / FPS
        idx = max(j for j, (_, st, _) in enumerate(stages) if st <= tt)
        layer, st, _ = stages[idx]
        if idx > 0 and tt - st < fade:
            a = (tt - st) / fade
            layer = stages[idx - 1][0] * (1 - a) + layer * a
        base = bg.frame(tt)
        alpha = np.clip(layer.max(axis=2, keepdims=True) / 30.0, 0, 1)
        p.stdin.write(np.clip(base * (1 - alpha) + layer, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close()
    p.wait()
    return out.name
