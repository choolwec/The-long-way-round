// Turns manual.html into package/Manual.pdf: node make.js
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(), p = await b.newPage();
  await p.goto('file://' + __dirname + '/manual.html');
  await p.evaluate(() => document.fonts.ready);
  for (const [i, over] of (await p.$$eval('.p', l => l.map(e => e.scrollHeight - e.clientHeight))).entries()) if (over > 0) console.log('page', i + 1, 'is too long by', over);
  await p.pdf({ path: __dirname + '/../../package/Manual.pdf', preferCSSPageSize: true, printBackground: true });
  await b.close();
})();
