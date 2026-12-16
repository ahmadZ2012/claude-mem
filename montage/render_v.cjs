const { chromium } = require('playwright'); const { spawn } = require('child_process');
(async () => {
  const fps = 25;
  const b = await chromium.launch(); const p = await b.newPage({ viewport:{width:1080,height:1920} });
  await p.goto('file://' + process.cwd() + '/index_v.html'); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(1500);
  const total = await p.evaluate(() => TOTAL); const N = Math.round(total * fps);
  const ff = spawn('ffmpeg', ['-y','-loglevel','error','-f','image2pipe','-framerate',String(fps),'-c:v','mjpeg','-i','-',
    '-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','main_v.mp4'], { stdio:['pipe','inherit','inherit'] });
  for (let f = 0; f < N; f++) {
    await p.evaluate(t => setT(t), f / fps);
    const buf = await p.screenshot({ type:'jpeg', quality:95 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 500 === 0) console.log(f, '/', N);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
})();
