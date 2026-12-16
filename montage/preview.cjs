const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport:{width:1920,height:1080} });
  await p.goto('file://' + process.cwd() + '/index.html'); await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(1500);
  const total = await p.evaluate(() => TOTAL); console.log('total', total);
  const starts = await p.evaluate(() => { let a=[],t=0; for(const s of S){a.push([t,s.dur]); t+=s.dur;} return a; });
  for (let i=0;i<starts.length;i++){ const [s,d]=starts[i]; await p.evaluate(t=>setT(t), s+d-0.8); await p.screenshot({path:`prev/s${String(i).padStart(2,'0')}.jpg`, quality:70}); }
  await b.close();
})();
