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


FRAMED_RECT = {"x": 60, "y": 40, "w": 1000, "h": 1000}
CENTER_RECT = {"x": 460, "y": 40, "w": 1000, "h": 1000}


def set_orientation(cfg):
    """Media rectangles for landscape (16:9) or vertical (9:16) output."""
    global FRAMED_RECT, CENTER_RECT
    if cfg["height"] > cfg["width"]:
        FRAMED_RECT = {"x": 60, "y": 190, "w": 960, "h": 1280}
        CENTER_RECT = {"x": 0, "y": 0, "w": cfg["width"], "h": cfg["height"]}


def video_crop(w, h, focus, speech, zoom, rect):
    """Crop (in source pixels, with the rect's aspect) aimed at the faces, plus zoom origin inside it."""
    ar = rect["w"] / rect["h"]
    base = min(w, h)
    side = int(max(400, min(base, focus["fh"] * h * 4.6))) if speech else base
    cw, ch = side, side / ar
    if ch > h:
        ch = h; cw = ch * ar
    if cw > w:
        cw = w; ch = cw / ar
    cw, ch = int(cw) // 2 * 2, int(ch) // 2 * 2
    cx = focus["fx"] * w
    cy = focus["fy"] * h + (0.12 * ch if speech else 0)
    x0 = int(max(0, min(w - cw, cx - cw / 2)))
    y0 = int(max(0, min(h - ch, cy - ch / 2)))
    ox = max(0.0, min(1.0, (focus["fx"] * w - x0) / cw))
    oy = max(0.0, min(1.0, (focus["fy"] * h - y0) / ch))
    return {"cw": cw, "ch": ch, "x0": x0, "y0": y0, "ox": ox, "oy": oy, "zoom": zoom}


def build_timeline(cfg):
    import faces
    T, TR = cfg["transition_seconds"], cfg["recap_transition_seconds"]
    rnd = random.Random(7)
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
    pool = []  # media for the recap

    def add_media(path, sec, it, ii, n, recap=False):
        nonlocal cur, uid
        uid += 1
        is_video = path.lower().endswith((".mp4", ".mov", ".m4v", ".webm", ".mkv", ".3gp"))
        base = {"id": f"m{uid}", "start": cur, "index": ii, "count": n, "file": path, "recap": recap,
                "kicker": it.get("caption_kicker", sec.get("caption_kicker", "")),
                "ctitle": it.get("caption_title", sec.get("caption_title", "")),
                "csub": it.get("caption_sub", sec.get("caption_sub", ""))}
        if is_video:
            w, h = probe_size(path)
            dur = it["out"] - it["in"]
            focus = it.get("focus_resolved") or dict(faces.focus_video(path, it["in"], it["out"]), **it.get("focus", {}))
            focus.setdefault("fh", 0.08)
            it["focus_resolved"] = focus
            speech = it.get("speech", False)
            zoom = 0.2 if recap else (0.16 if speech else 0.1)
            box = CENTER_RECT if recap else FRAMED_RECT
            if it.get("no_zoom"):
                # whole frame, no crop and no zoom, fitted inside the media box
                s = min(box["w"] / w, box["h"] / h)
                rw, rh = int(w * s) // 2 * 2, int(h * s) // 2 * 2
                rect = {"x": box["x"] + (box["w"] - rw) // 2, "y": box["y"] + (box["h"] - rh) // 2, "w": rw, "h": rh}
                crop = {"cw": w // 2 * 2, "ch": h // 2 * 2, "x0": 0, "y0": 0, "ox": 0.5, "oy": 0.5, "zoom": 0.0}
            else:
                rect, crop = box, video_crop(w, h, focus, speech, zoom, box)
            base.update({"kind": "video", "dur": dur, "in": it["in"], "out": it["out"],
                         "volume": it.get("volume", 1.0), "speech": speech,
                         "layout": "framed", "rect": rect, "crop": crop})
        else:
            with Image.open(path) as im:
                w, h = im.size
            dur = it["seconds"]
            focus = it.get("focus_resolved") or dict(faces.focus_photo(path), **it.get("focus", {}))
            it["focus_resolved"] = focus
            vertical = cfg["height"] > cfg["width"]
            layout = "full" if (recap or (w / h > 1.15 and not vertical)) else "framed"
            base.update({"kind": "photo", "dur": dur, "src": "../" + os.path.relpath(path, ROOT),
                         "fx": focus["fx"], "fy": focus["fy"], "layout": layout,
                         "zoom": 0.22 if recap else 0.14, "zoomIn": not (uid % 4 == 0 and not recap)})
            if layout == "framed":
                base["rect"] = FRAMED_RECT
        items.append(base)
        cur += dur
        return base

    for sec in cfg["sections"]:
        if sec.get("recap"):
            cuts.append({"t": cur, "d": T})
            items.append({"kind": "card", "start": cur, "dur": cfg["card_seconds"],
                          "title": sec["title"], "subtitle": sec.get("subtitle", "")})
            cur += cfg["card_seconds"]
            d = sec.get("item_seconds", 1.9)
            for k, (p, s, it) in enumerate(pool):
                cuts.append({"t": cur, "d": T if k == 0 else TR})
                if "in" in it:
                    span = it["out"] - it["in"]
                    st = it["in"] + max(0.0, min(span - d, span * 0.35))
                    rit = dict(it, **{"in": st, "out": st + d, "volume": 0.0, "speech": it.get("speech", False)})
                else:
                    rit = dict(it, seconds=d)
                add_media(p, s, rit, k, len(pool), recap=True)
                it["focus_resolved"] = rit.get("focus_resolved")
            continue
        if sec.get("card", True):
            cuts.append({"t": cur, "d": T})
            items.append({"kind": "card", "start": cur, "dur": cfg["card_seconds"],
                          "title": sec["title"], "subtitle": sec.get("subtitle", "")})
            cur += cfg["card_seconds"]
        n = len(sec["items"])
        for ii, it in enumerate(sec["items"]):
            cuts.append({"t": cur, "d": T})
            path = os.path.join(ROOT, it["file"])
            add_media(path, sec, it, ii, n)
            pool.append((path, sec, it))
    cuts.append({"t": cur, "d": T})
    items.append({"kind": "ending", "start": cur, "dur": cfg["ending_seconds"]})
    total = cur + cfg["ending_seconds"]
    return {"fps": cfg["fps"], "width": cfg["width"], "height": cfg["height"], "total": total, "intro": intro, "items": items, "cuts": cuts,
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


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x) ** 2)) + 1e-12)


def reference_levels(tl):
    """Levels of the first cut (synth music at 0.5, synth clicks at 0.16), used as the 100% reference."""
    rnd = random.Random(11)
    ref_music = rms(synth_music(32.0, rnd) * 0.5)
    n = int(SR * 8)
    kb = np.zeros(n)
    t0 = tl["intro"]["l1"]["times"][0]
    for line in (tl["intro"]["l1"], tl["intro"]["l2"]):
        for ch, ts in zip(line["text"], line["times"]):
            c = key_click(rnd, ch == " ") * 0.16
            s = int((ts - t0) * SR)
            if s + len(c) < n:
                kb[s:s + len(c)] += c
    end = int((tl["intro"]["l2"]["times"][-1] - t0) * SR)
    ref_kb = rms(kb[:end])
    return ref_music, ref_kb


def build_audio(cfg, tl, out_wav):
    total = tl["total"]
    n = int(total * SR) + SR
    mix = np.zeros((n, 2))
    rnd = random.Random(11)
    # 100% reference = levels measured in the first delivered montage (RMS, dBFS)
    ref_music, ref_kb = 10 ** (-16.1 / 20), 10 ** (-19.9 / 20)

    # ---- music (looped with crossfade), level = reference x music_gain
    mpath = os.path.join(ROOT, cfg["music_file"])
    if os.path.exists(mpath):
        src = load_audio(mpath)
        xf = int(3.0 * SR)
        mus = src.copy()
        while len(mus) < n:
            ramp = np.linspace(0, 1, xf)[:, None]
            mus[-xf:] = mus[-xf:] * (1 - ramp) + src[:xf] * ramp
            mus = np.concatenate([mus, src[xf:]])
        mus = mus[:n]
    else:
        mus = synth_music(n / SR, rnd)
    mus *= ref_music / rms(mus[: int(min(len(mus), 60 * SR))]) * cfg["music_gain"]
    duck = []
    for it in tl["items"]:
        if it["kind"] == "video" and it["volume"] > 0:
            duck.append((it["start"], it["start"] + it["dur"],
                         cfg["music_duck_speech"] if it["speech"] else cfg["music_duck_video"]))
    env = ramp_env(n, duck, 1.0, 0.6)
    tt = np.arange(n) / SR
    env *= np.clip(tt / 1.5, 0, 1)
    env *= np.clip(1 - (tt - (total - 3.0)) / 3.0, 0, 1)
    mix += mus * env[:, None]

    # ---- keyboard: the supplied typing recording, played while each line is typed
    kpath = os.path.join(ROOT, cfg["keyboard_file"])
    kb_layer = np.zeros((n, 2))
    if os.path.exists(kpath):
        kb = load_audio(kpath)
        off = 0
        for line in (tl["intro"]["l1"], tl["intro"]["l2"]):
            s0, s1 = line["times"][0], line["times"][-1] + 0.12
            ln = int((s1 - s0) * SR)
            seg = kb[off:off + ln] if off + ln <= len(kb) else np.resize(kb, (ln, 2))
            off = (off + ln) % max(1, len(kb) - ln)
            f = int(0.06 * SR)
            g = np.ones(len(seg)); g[:f] = np.linspace(0, 1, f); g[-f:] = np.linspace(1, 0, f)
            s = int(s0 * SR)
            kb_layer[s:s + len(seg)] += seg * g[:, None]
        typing = kb_layer[int(tl["intro"]["l1"]["times"][0] * SR):int(tl["intro"]["l2"]["times"][-1] * SR)]
        kb_layer *= ref_kb / rms(typing[np.abs(typing).sum(1) > 0]) * cfg["keyboard_gain"]
    mix += kb_layer

    # ---- whooshes on every logo transition
    for cut in tl["cuts"]:
        w = whoosh(rnd, dur=0.75 if cut["d"] >= 0.9 else 0.5, peak=0.48 if cut["d"] >= 0.9 else 0.3)
        w *= cfg["whoosh_volume"] * (1.0 if cut["d"] >= 0.9 else 0.55)
        s = int((cut["t"] - (0.48 if cut["d"] >= 0.9 else 0.3)) * SR)
        if s < 0:
            continue
        mix[s:s + len(w)] += w[: max(0, min(len(w), n - s))]

    # ---- clip audio
    for it in tl["items"]:
        if it["kind"] != "video" or it["volume"] <= 0:
            continue
        a = load_audio(it["file"], it["in"], it["dur"])
        fl = int(0.15 * SR)
        g = np.ones(len(a)); g[:fl] = np.linspace(0, 1, fl); g[-fl:] = np.linspace(1, 0, fl)
        a = a * g[:, None]
        if it["speech"]:
            a *= min(8.0, 10 ** (-16.3 / 20) / rms(a))
        a *= it["volume"]
        s = int(it["start"] * SR)
        e = min(n, s + len(a))
        mix[s:e] += a[: e - s]

    mix = mix[: int(total * SR)]
    # protect against clipping only; never raise the level (keeps the 50% reductions)
    k = 0.8  # soft knee: samples below k are untouched, peaks above are compressed under 0.97
    over = np.abs(mix) > k
    mix[over] = np.sign(mix[over]) * (k + 0.17 * np.tanh((np.abs(mix[over]) - k) / 0.17))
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
        r, c = v["rect"], v["crop"]
        Rw, Rh = r["w"], r["h"]
        D = max(v["dur"], 0.1)
        z = f"(1+{c['zoom']}*min(t/{D:.3f},1))"
        fl.append(f"[{i}:v]fps={fps},setpts=PTS-STARTPTS,crop={c['cw']}:{c['ch']}:{c['x0']}:{c['y0']},"
                  f"scale=w='2*trunc({Rw}*{z}/2)':h='2*trunc({Rh}*{z}/2)':eval=frame:flags=bicubic,"
                  f"crop={Rw}:{Rh}:x='(iw-{Rw})*{c['ox']:.3f}':y='(ih-{Rh})*{c['oy']:.3f}',"
                  f"setsar=1,format=yuv420p,eq=contrast=1.04:saturation=1.06,"
                  f"setpts=PTS+{v['start']:.3f}/TB[v{i}]")
        fl.append(f"{last}[v{i}]overlay=x={r['x']}:y={r['y']}:eof_action=pass:"
                  f"enable='between(t,{v['start']:.3f},{v['start'] + v['dur']:.3f})'[b{i}]")
        last = f"[b{i}]"
    if not vids:
        fl.append("[0:v]null[b0]"); last = "[b0]"
    graph = os.path.join(BUILD, "base_graph.txt")
    open(graph, "w").write(";".join(fl))
    cmd += ["-filter_complex_script", graph, "-map", last, "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
            "-pix_fmt", "yuv420p", "-r", str(fps), out_mp4]
    sh(cmd)


def main():
    args = sys.argv[1:]
    workers = int(args[args.index("--workers") + 1]) if "--workers" in args else 3
    global BUILD
    cfg = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
    if "--config" in args:
        over = json.load(open(os.path.join(ROOT, args[args.index("--config") + 1]), encoding="utf-8"))
        cfg.update(over)
    BUILD = os.path.join(ROOT, cfg.get("build_dir", "build"))
    set_orientation(cfg)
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
        procs.append(subprocess.Popen(["node", os.path.join(ROOT, "renderer", "render.js"), str(a), str(b), part, BUILD]))
    for p in procs:
        if p.wait() != 0:
            sys.exit("render worker failed")
    lst = os.path.join(BUILD, "parts.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    out_dir = os.path.join(ROOT, "output")
    os.makedirs(out_dir, exist_ok=True)
    final = os.path.join(out_dir, cfg.get("output", "montage.mp4"))
    sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest",
        "-movflags", "+faststart", final])
    print("done:", final)


if __name__ == "__main__":
    main()
