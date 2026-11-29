"""Face detection helpers to aim crops and zooms at people."""
import cv2, numpy as np, subprocess, json, os

_casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")


def detect(img_bgr, min_frac=0.025, skip_top=0.0):
    h, w = img_bgr.shape[:2]
    s = 900 / max(h, w)
    small = cv2.resize(img_bgr, (int(w * s), int(h * s)))
    g = cv2.equalizeHist(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY))
    mn = int(min(small.shape[:2]) * min_frac)
    fs = _casc.detectMultiScale(g, scaleFactor=1.08, minNeighbors=7, minSize=(mn, mn))
    out = []
    for (x, y, fw, fh) in fs:
        cx, cy = (x + fw / 2) / s / w, (y + fh / 2) / s / h
        if cy < skip_top:
            continue
        out.append((cx, cy, fw / s / w, fh / s / h))
    return out


def video_frame(path, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1",
                          "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True, check=True).stdout
    return cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)


def focus_photo(path):
    img = cv2.imread(path)
    fs = detect(img, skip_top=0.3)
    if not fs:
        return {"fx": 0.5, "fy": 0.45, "fh": 0.06, "faces": 0}
    xs = [f[0] for f in fs]; ys = [f[1] for f in fs]
    return {"fx": float((min(xs) + max(xs)) / 2), "fy": float(np.median(ys)), "fh": float(np.median([f[3] for f in fs])),
            "x0": float(min(xs)), "x1": float(max(xs)), "faces": len(fs)}


def focus_video(path, t0, t1):
    pts = []
    for k in range(5):
        t = t0 + (t1 - t0) * (k + 0.5) / 5
        img = video_frame(path, t)
        fs = detect(img, min_frac=0.03, skip_top=0.08)
        pts += fs
    if not pts:
        return {"fx": 0.5, "fy": 0.4, "fh": 0.08, "faces": 0}
    # speaker: the largest recurring face
    big = sorted(pts, key=lambda f: -f[3])[: max(1, len(pts) // 2)]
    return {"fx": float(np.median([f[0] for f in big])), "fy": float(np.median([f[1] for f in big])),
            "fh": float(np.median([f[3] for f in big])), "faces": len(pts)}
