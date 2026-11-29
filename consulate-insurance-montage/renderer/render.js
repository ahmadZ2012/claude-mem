// Renders motion-graphics frames [start, end) in Chromium and composites them
// over build/base.mp4, writing an H.264 chunk.
// Usage: node render.js <startFrame> <endFrame> <out.mp4>
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const path = require("path");
const fs = require("fs");

const ROOT = path.resolve(__dirname, "..");
const [start, end, out] = [parseInt(process.argv[2]), parseInt(process.argv[3]), process.argv[4]];
const BUILD = process.argv[5] || path.join(ROOT, "build");
const tl = JSON.parse(fs.readFileSync(path.join(BUILD, "timeline.json"), "utf8"));
const fps = tl.fps;

(async () => {
  const browser = await chromium.launch({ args: ["--allow-file-access-from-files", "--disable-web-security"] });
  const page = await browser.newPage({ viewport: { width: tl.width || 1920, height: tl.height || 1080 }, deviceScaleFactor: 1 });
  page.on("console", (m) => { if (m.type() === "error") console.error("[page]", m.text()); });
  page.on("pageerror", (e) => console.error("[pageerror]", e.message));
  await page.goto("file://" + path.join(ROOT, "renderer", "scene.html"));
  await page.evaluate((t) => window.setup(t), tl);

  const ff = spawn("ffmpeg", [
    "-v", "error", "-y",
    "-ss", (start / fps).toFixed(4), "-i", path.join(BUILD, "base.mp4"),
    "-f", "image2pipe", "-framerate", String(fps), "-c:v", "png", "-i", "-",
    "-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1,format=yuv420p[v]",
    "-map", "[v]", "-frames:v", String(end - start),
    "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-r", String(fps), out,
  ], { stdio: ["pipe", "inherit", "inherit"] });

  const t0 = Date.now();
  for (let f = start; f < end; f++) {
    await page.evaluate((t) => window.render(t), f / fps);
    const buf = await page.screenshot({ omitBackground: true, type: "png" });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
    if ((f - start) % 150 === 0) console.log(`[${path.basename(out)}] frame ${f - start}/${end - start} ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on("close", r));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
