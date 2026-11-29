// node renderer/stills.js outdir t1 t2 ...  -> PNG snapshots of the graphics layer over a checker of base
const { chromium } = require("playwright");
const path = require("path"); const fs = require("fs");
const ROOT = path.resolve(__dirname, "..");
const tl = JSON.parse(fs.readFileSync(path.join(process.env.BUILD_DIR || path.join(ROOT, "build"), "timeline.json"), "utf8"));
(async () => {
  const [outdir, ...ts] = process.argv.slice(2);
  fs.mkdirSync(outdir, { recursive: true });
  const b = await chromium.launch({ args: ["--allow-file-access-from-files"] });
  const p = await b.newPage({ viewport: { width: tl.width || 1920, height: tl.height || 1080 } });
  p.on("pageerror", (e) => console.error("[pageerror]", e.message));
  await p.goto("file://" + path.join(ROOT, "renderer", "scene.html"));
  await p.evaluate((t) => window.setup(t), tl);
  for (const t of ts) {
    const t0 = Date.now();
    await p.evaluate((x) => window.render(x), parseFloat(t));
    await p.screenshot({ path: path.join(outdir, `t${t}.png`), omitBackground: true });
    console.log(t, Date.now() - t0, "ms");
  }
  await b.close();
})();
