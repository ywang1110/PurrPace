// Every language says everything, and no page or script has text of its own left.
const A = require('assert'), fs = require('fs'), path = require('path'), {TEXT, NAMES, choose, say} = require('../app/i18n.js');
const kinds = o => Object.fromEntries(Object.keys(o).sort().map(k => [k, typeof o[k]]));
A.deepEqual(Object.keys(NAMES), Object.keys(TEXT));
for (const [l, x] of Object.entries(TEXT)) { A.deepEqual(kinds(x), kinds(TEXT.zh), l); A.deepEqual(Object.keys(x.names), Object.keys(TEXT.zh.names), l); A.equal(x.tags.length, 4); }
for (const f of ['pet.html', 'bubble.html', 'panel.html', 'panel.js', 'pet.js']) {
  const s = fs.readFileSync(path.join(__dirname, '../app', f), 'utf8'); A(!/[\u4e00-\u9fff]/.test(s), f + ' has Chinese text');
  for (const m of s.matchAll(/data-(?:t|placeholder|label)="(\w+)"/g)) A(TEXT.zh[m[1]], `${f}: ${m[1]}`);
}
for (const m of fs.readFileSync(path.join(__dirname, '../app/main.js'), 'utf8').matchAll(/\bt\('(\w+)'/g)) A(TEXT.zh[m[1]], m[1]);
A.equal(choose(['zh-Hans-US', 'en-US']), 'zh'); A.equal(choose(['en-US', 'zh-Hans']), 'en'); A.equal(choose(['ja-JP']), 'ja'); A.equal(choose(['fr_CA']), 'fr'); A.equal(choose(['de-DE', 'fr-FR']), 'fr'); A.equal(choose(['ko-KR']), 'en'); A.equal(choose([]), 'en');
A.equal(say('fr', 'dur', 0, 5), '5 min');
console.log('languages ok');
