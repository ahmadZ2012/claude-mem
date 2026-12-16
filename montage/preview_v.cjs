const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport:{width:1080,height:1920} });
  await p.goto('file://' + process.cwd() + '/index_v.html'); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(1500);
  const ts = await p.evaluate(() => { const a=[0,0.8,1.3,2.6]; for(const s of S) a.push(s.start+s.dur-0.8); a.push(TOTAL-0.7); return a; });
  for (let i=0;i<ts.length;i++){ await p.evaluate(t=>setT(t), ts[i]); await p.screenshot({path:`prev/s${String(i).padStart(2,'0')}.jpg`, quality:70}); }
  await b.close();
})();
