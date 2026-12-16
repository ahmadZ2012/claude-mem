const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  for (const [o, w, h] of [['h',1920,1080],['v',1080,1920]]) {
    const p = await b.newPage({ viewport:{width:w,height:h} });
    await p.goto('file://' + process.cwd() + '/cover.html#' + o); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(1200);
    await p.screenshot({ path:`cover_${o === 'h' ? '16x9' : '9x16'}.jpg`, type:'jpeg', quality:93 });
  }
  await b.close();
})();
