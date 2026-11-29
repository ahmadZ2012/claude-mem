#!/usr/bin/env python3
"""Build the consulate medical-insurance montage.

Steps: timeline -> audio (music, keyboard typing, whooshes, clip audio) ->
base video layer (video clips placed in their frames) -> motion graphics
rendered frame by frame in Chromium and composited on top -> final MP4.

Usage: python3 build.py [--preview] [--workers N] [--only-audio]
"""
import json, os, random, subprocess, sys, shutil, math
import numpy as np
from PIL import Image
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

ROOT = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(ROOT, "build")
SR = 48000


def sh(cmd, **kw):
    print("+", " ".join(cmd) if isinstance(cmd, list) else cmd, flush=True)
    subprocess.run(cmd, check=True, **kw)


def probe_size(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:stream_side_data=rotation", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    w, h = s["width"], s["height"]
    rot = 0
    for sd in s.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    if abs(rot) % 180 == 90:
        w, h = h, w
    return w, h


def fit_rect(w, h, cfg):
    """Rectangle for 'framed' media on the emblem side of the frame."""
    W, H = cfg["width"], cfg["height"]
    box_h, box_w = 860, 860
    cx = int(W * 0.30)
    s = min(box_w / w, box_h / h)
    rw, rh = int(round(w * s / 2) * 2), int(round(h * s / 2) * 2)
    return {"x": cx - rw // 2, "y": (H - rh) // 2, "w": rw, "h": rh}


def build_timeline(cfg):
    T = cfg["transition_seconds"]
    rnd = random.Random(7)
    # --- intro typing schedule
    l1, l2 = cfg["title_line1"], cfg["title_line2"]
    t = 3.0
    times1 = []
    for ch in l1:
        times1.append(round(t, 3))
        t += 0.085 + rnd.uniform(-0.02, 0.03) + (0.06 if ch == " " else 0)
    t += 0.45
    times2 = []
    for ch in l2:
        times2.append(round(t, 3))
        t += 0.05 + rnd.uniform(-0.012, 0.02) + (0.04 if ch == " " else 0)
    intro_dur = max(cfg["intro_seconds"], t + 1.6)
    intro = {"dur": intro_dur, "l1": {"text": l1, "times": times1}, "l2": {"text": l2, "times": times2}}

    logo = os.path.join(ROOT, cfg["logo"])
    logo_rel = "../" + cfg["logo"] if os.path.exists(logo) else "../assets/logo_placeholder.svg"

    items, cuts = [], []
    cur = intro_dur
    uid = 0
    for si, sec in enumerate(cfg["sections"]):
        cuts.append(cur)
        items.append({"kind": "card", "start": cur, "dur": cfg["card_seconds"], "number": sec["number"],
                      "title": sec["title"], "subtitle": sec["subtitle"]})
        cur += cfg["card_seconds"]
        n = len(sec["items"])
        for ii, it in enumerate(sec["items"]):
            cuts.append(cur)
            path = os.path.join(ROOT, it["file"])
            is_video = path.lower().endswith((".mp4", ".mov", ".m4v", ".webm", ".mkv", ".3gp"))
            uid += 1
            base = {"id": f"m{uid}", "start": cur, "index": ii, "count": n,
                    "kicker": sec["caption_kicker"], "ctitle": sec["caption_title"], "csub": sec["caption_sub"],
                    "file": path}
            if is_video:
                w, h = probe_size(path)
                dur = it["out"] - it["in"]
                base.update({"kind": "video", "dur": dur, "in": it["in"], "out": it["out"],
                             "volume": it.get("volume", 1.0), "speech": it.get("speech", False)})
            else:
                with Image.open(path) as im:
                    w, h = im.size
                dur = it["seconds"]
                base.update({"kind": "photo", "dur": dur, "src": "../" + it["file"],
                             "zoomIn": uid % 2 == 1, "panX": 1 if uid % 3 == 0 else (-1 if uid % 3 == 1 else 0)})
            aspect = w / h
            if base["kind"] == "photo" and aspect > 1.15:
                base["layout"] = "full"
            else:
                base["layout"] = "framed"
                base["rect"] = fit_rect(w, h, cfg)
            items.append(base)
            cur += dur
    cuts.append(cur)
    items.append({"kind": "ending", "start": cur, "dur": cfg["ending_seconds"]})
    total = cur + cfg["ending_seconds"]
    return {"fps": cfg["fps"], "total": total, "transition": T, "intro": intro, "items": items, "cuts": cuts,
            "logo": logo_rel, "background": "../media/background.png", "consulate_name": cfg["consulate_name"],
            "ending": {"line1": cfg["ending_line1"], "line2": cfg["ending_line2"]}}


# ---------------------------------------------------------------- audio
def bandpass(x, lo, hi):
    sos = butter(2, [lo, hi], btype="band", fs=SR, output="sos")
    return sosfilt(sos, x)


def lowpass(x, f, order=2):
    return sosfilt(butter(order, f, btype="low", fs=SR, output="sos"), x)


def key_click(rnd, space=False):
    n = int(SR * (0.09 if space else 0.06))
    t = np.arange(n) / SR
    noise = np.array([rnd.uniform(-1, 1) for _ in range(n)])
    click = bandpass(noise, 2500, 9000) * np.exp(-t / 0.0035) * 1.4
    body = bandpass(noise, 300 if space else 600, 2200) * np.exp(-t / (0.018 if space else 0.010)) * 0.9
    f0 = (120 if space else 210) * rnd.uniform(0.9, 1.1)
    thock = np.sin(2 * np.pi * f0 * t) * np.exp(-t / 0.012) * 0.5
    # second, softer release click
    rel = np.zeros(n)
    d = int(SR * rnd.uniform(0.028, 0.04))
    m = n - d
    rel[d:] = bandpass(noise[:m], 3000, 8000) * np.exp(-t[:m] / 0.002) * 0.35
    return (click + body + thock + rel) * rnd.uniform(0.75, 1.0)


def whoosh(rnd, dur=0.75, peak=0.48):
    n = int(SR * dur)
    t = np.arange(n) / SR
    noise = np.random.default_rng(rnd.randint(0, 10 ** 6)).uniform(-1, 1, n)
    env = np.where(t < peak, (t / peak) ** 2.2, np.exp(-(t - peak) / 0.12))
    # sweep: blend low-passed and band-passed noise along the envelope
    lo = lowpass(noise, 700)
    hi = bandpass(noise, 1500, 7000)
    x = lo * (1 - env * 0.6) + hi * env * 0.8
    x *= env
    boom = np.zeros(n)
    k = int(peak * SR)
    tb = t[: n - k]
    boom[k:] = np.sin(2 * np.pi * 55 * tb) * np.exp(-tb / 0.25) * 0.8
    pan = np.clip(t / dur, 0, 1)
    L = x * (1 - 0.5 * pan) + boom
    R = x * (0.5 + 0.5 * pan) + boom
    return np.stack([L, R], 1) * 0.6


def synth_music(total, rnd):
    """Calm, ceremonial ambient pad with soft arpeggio (fallback when no music file)."""
    n = int(SR * total)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    bar = 4.0
    # Am - F - C - G | Am - F - G - E  (midi)
    prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62], [57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 56, 59]]
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    rng = np.random.default_rng(3)
    nb = int(math.ceil(total / bar)) + 1
    for b in range(nb):
        ch = prog[b % len(prog)]
        s0 = int(b * bar * SR)
        L = int((bar + 2.5) * SR)
        if s0 >= n:
            break
        seg = np.arange(L) / SR
        env = np.minimum(1, seg / 1.4) * np.where(seg > bar, np.exp(-(seg - bar) / 0.9), 1)
        pad = np.zeros((L, 2))
        for m in ch + [ch[0] - 12]:
            f = hz(m)
            for det, side in ((-0.004, 0), (0.004, 1)):
                ph = rng.uniform(0, 6.28)
                v = np.sin(2 * np.pi * f * (1 + det) * seg + ph) + 0.25 * np.sin(2 * np.pi * 2 * f * (1 + det) * seg + ph)
                pad[:, side] += v * (0.5 if m < 50 else 0.32)
        pad *= env[:, None] * 0.16
        # bass
        bass = np.sin(2 * np.pi * hz(ch[0] - 24) * seg) * env * 0.22
        pad += bass[:, None]
        e = min(n, s0 + L)
        out[s0:e] += pad[: e - s0]
        # arpeggio: eighth notes, soft bell
        step = bar / 8
        arp = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 12, ch[0] + 24, ch[2] + 12, ch[1] + 12, ch[2] + 12]
        for k, m in enumerate(arp):
            st = int((b * bar + k * step) * SR)
            if st >= n:
                break
            ln = int(1.2 * SR)
            tt = np.arange(ln) / SR
            f = hz(m)
            bell = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2.01 * f * tt) * np.exp(-tt / 0.15)) * np.exp(-tt / 0.35)
            bell *= 0.06 * (0.8 + 0.2 * (k % 2 == 0))
            pan = 0.5 + 0.3 * math.sin(k * 1.3 + b)
            e2 = min(n, st + ln)
            out[st:e2, 0] += bell[: e2 - st] * (1 - pan) * 2
            out[st:e2, 1] += bell[: e2 - st] * pan * 2
    # simple reverb
    ir_n = int(2.8 * SR)
    ir_t = np.arange(ir_n) / SR
    for c in range(2):
        ir = rng.uniform(-1, 1, ir_n) * np.exp(-ir_t / 0.75)
        ir = lowpass(ir, 5000)
        ir[0] = 0
        wet = fftconvolve(out[:, c], ir)[:n]
        wet *= 0.9 * np.max(np.abs(out[:, c])) / (np.max(np.abs(wet)) + 1e-9)
        out[:, c] = out[:, c] * 0.75 + wet * 0.45
    return out / (np.max(np.abs(out)) + 1e-9) * 0.8


def load_audio(path, start=None, dur=None):
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", path]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def ramp_env(n, ranges, base, ramp=0.4):
    """Envelope at `base`, moving to level within each (start, end, level) range with smooth ramps."""
    env = np.full(n, base, dtype=np.float64)
    r = int(ramp * SR)
    for s, e, lvl in ranges:
        a, b = int(s * SR), int(e * SR)
        env[max(0, a):min(n, b)] = lvl
        if a - r > 0:
            env[a - r:a] = np.minimum(env[a - r:a], np.linspace(base, lvl, r)) if lvl < base else np.linspace(base, lvl, r)
        if b + r < n:
            env[b:b + r] = np.minimum(env[b:b + r], np.linspace(lvl, base, r)) if lvl < base else np.linspace(lvl, base, r)
    return env


def build_audio(cfg, tl, out_wav):
    total = tl["total"]
    n = int(total * SR) + SR
    mix = np.zeros((n, 2))
    rnd = random.Random(11)

    # music
    mpath = os.path.join(ROOT, cfg["music_file"])
    if os.path.exists(mpath):
        mus = load_audio(mpath)
        reps = int(math.ceil(n / len(mus)))
        mus = np.tile(mus, (reps, 1))[:n]
        mus /= (np.max(np.abs(mus)) + 1e-9)
    else:
        mus = synth_music(n / SR, rnd)
    duck = []
    for it in tl["items"]:
        if it["kind"] == "video":
            duck.append((it["start"], it["start"] + it["dur"],
                         cfg["music_duck_speech"] if it["speech"] else cfg["music_duck_video"]))
    env = ramp_env(n, duck, 1.0, 0.5)
    tt = np.arange(n) / SR
    env *= np.clip(tt / 1.5, 0, 1)
    end_fade_start = total - 3.0
    env *= np.clip(1 - (tt - end_fade_start) / 3.0, 0, 1)
    mix += mus * env[:, None] * cfg["music_volume"]

    # keyboard typing
    kv = cfg["keyboard_volume"]
    for line in (tl["intro"]["l1"], tl["intro"]["l2"]):
        for ch, ts in zip(line["text"], line["times"]):
            c = key_click(rnd, ch == " ") * kv
            s = int(ts * SR)
            pan = rnd.uniform(0.4, 0.6)
            mix[s:s + len(c), 0] += c * (1 - pan) * 2
            mix[s:s + len(c), 1] += c * pan * 2

    # whooshes on every logo transition
    for cut in tl["cuts"]:
        w = whoosh(rnd) * cfg["whoosh_volume"]
        s = int((cut - 0.48) * SR)
        if s < 0:
            continue
        mix[s:s + len(w)] += w[: max(0, min(len(w), n - s))]

    # clip audio
    for it in tl["items"]:
        if it["kind"] != "video":
            continue
        a = load_audio(it["file"], it["in"], it["dur"])
        fl = int(0.12 * SR)
        g = np.ones(len(a))
        g[:fl] = np.linspace(0, 1, fl)
        g[-fl:] = np.linspace(1, 0, fl)
        a = a * g[:, None]
        if it["speech"]:
            # normalise speech level
            rms = np.sqrt(np.mean(a ** 2)) + 1e-9
            a *= min(6.0, 0.12 / rms)
        a *= it["volume"]
        s = int(it["start"] * SR)
        e = min(n, s + len(a))
        mix[s:e] += a[: e - s]

    mix = mix[: int(total * SR)]
    # soft limiter
    peak = np.max(np.abs(mix))
    mix = np.tanh(mix * 1.1) / np.tanh(1.1) if peak > 0.9 else mix
    mix *= 0.93 / (np.max(np.abs(mix)) + 1e-9)
    wavfile.write(out_wav, SR, (mix * 32767).astype(np.int16))


# ---------------------------------------------------------------- video
def build_base(cfg, tl, out_mp4):
    W, H, fps = cfg["width"], cfg["height"], cfg["fps"]
    vids = [it for it in tl["items"] if it["kind"] == "video"]
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={fps}:d={tl['total']:.3f}"]
    for v in vids:
        cmd += ["-ss", f"{v['in']:.3f}", "-t", f"{v['dur'] + 0.2:.3f}", "-i", v["file"]]
    fl, last = [], "[0:v]"
    for i, v in enumerate(vids, 1):
        r = v["rect"]
        fl.append(f"[{i}:v]fps={fps},scale={r['w']}:{r['h']}:flags=lanczos,setsar=1,format=yuv420p,"
                  f"eq=contrast=1.04:saturation=1.06,setpts=PTS-STARTPTS+{v['start']:.3f}/TB[v{i}]")
        fl.append(f"{last}[v{i}]overlay=x={r['x']}:y={r['y']}:eof_action=pass:"
                  f"enable='between(t,{v['start']:.3f},{v['start'] + v['dur']:.3f})'[b{i}]")
        last = f"[b{i}]"
    if not vids:
        fl.append("[0:v]null[b0]"); last = "[b0]"
    cmd += ["-filter_complex", ";".join(fl), "-map", last, "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
            "-pix_fmt", "yuv420p", "-r", str(fps), out_mp4]
    sh(cmd)


def main():
    args = sys.argv[1:]
    workers = int(args[args.index("--workers") + 1]) if "--workers" in args else 3
    cfg = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
    os.makedirs(BUILD, exist_ok=True)
    tl = build_timeline(cfg)
    json.dump(tl, open(os.path.join(BUILD, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"timeline: {tl['total']:.1f}s, {len(tl['items'])} items, {len(tl['cuts'])} logo transitions")

    wav = os.path.join(BUILD, "audio.wav")
    build_audio(cfg, tl, wav)
    if "--only-audio" in args:
        return
    base = os.path.join(BUILD, "base.mp4")
    build_base(cfg, tl, base)

    frames = int(round(tl["total"] * cfg["fps"]))
    if "--preview" in args:
        frames = min(frames, int(args[args.index("--preview") + 1]) * cfg["fps"]) if len(args) > args.index("--preview") + 1 and args[args.index("--preview") + 1].isdigit() else frames
    chunk = int(math.ceil(frames / workers))
    procs, parts = [], []
    for w in range(workers):
        a, b = w * chunk, min(frames, (w + 1) * chunk)
        if a >= b:
            break
        part = os.path.join(BUILD, f"part{w}.mp4")
        parts.append(part)
        procs.append(subprocess.Popen(["node", os.path.join(ROOT, "renderer", "render.js"), str(a), str(b), part]))
    for p in procs:
        if p.wait() != 0:
            sys.exit("render worker failed")
    lst = os.path.join(BUILD, "parts.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    out_dir = os.path.join(ROOT, "output")
    os.makedirs(out_dir, exist_ok=True)
    final = os.path.join(out_dir, "montage.mp4")
    sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest",
        "-movflags", "+faststart", final])
    print("done:", final)


if __name__ == "__main__":
    main()
