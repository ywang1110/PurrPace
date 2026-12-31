// node shots.js <electron> <app folder> <out> <langs> <bgs>
const {spawn, execFileSync} = require('child_process'), fs = require('fs'), os = require('os'), path = require('path');
const [exe, appdir, out, langs, bgs] = process.argv.slice(2), wait = ms => new Promise(r => setTimeout(r, ms)); fs.mkdirSync(out, {recursive: true});
const home = fs.mkdtempSync(path.join(os.tmpdir(), 'pp-')), port = 9444, p2 = n => String(n).padStart(2, '0');
const days = {}, now = Date.now(), key = t => `${t.getFullYear()}-${p2(t.getMonth() + 1)}-${p2(t.getDate())}`;
[2.1, 1.1, 1.8, 3.2, 2.6, 3.5].forEach((h, i) => { const t = new Date(now); t.setDate(t.getDate() - 6 + i); days[key(t)] = {total: h * 4000, tags: {LeetCode: h * 3600}, stand: 1, water: 1}; });
const T = (h, m) => +new Date(new Date(now).setHours(h, m, 0, 0));
days[key(new Date(now))] = {total: 11000, tags: {LeetCode: 6000, 'Agentic System Design': 2712}, stand: 2, water: 1, log: [{tag: 'LeetCode', start: T(9, 0), end: T(9, 50), sec: 3000}, {tag: 'LeetCode', start: T(10, 5), end: T(10, 55), sec: 3000}, {tag: 'Agentic System Design', start: T(14, 0), end: T(14, 45), sec: 2712}]};
fs.writeFileSync(path.join(home, 'time.json'), JSON.stringify({settings: {tags: ['LeetCode', 'AI Coding', 'System Design', 'Agentic System Design', 'Behavior Question', 'Case Study', 'English'], stand: {on: true, min: 50}, water: {on: true, min: 60}}, days}));
fs.writeFileSync(path.join(home, 'state.json'), JSON.stringify({name: '瞧瞧', lang: 'zh', lastTag: 'LeetCode', x: 1500, y: 600}));
const bgf = path.join(home, 'bg'); fs.writeFileSync(bgf, bgs.split(',')[0]);
const extra = process.platform === 'linux' ? ['--no-sandbox'] : [];
const bg = spawn(exe, [...extra, path.join(__dirname, 'bg'), bgf], {stdio: 'ignore'});
const call = async (page, fn, params) => { const t = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.url.endsWith(page)); if (!t) throw Error('no ' + page); const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r, x) => { ws.onopen = r; ws.onerror = x; }); const m = await new Promise(r => { ws.onmessage = e => r(JSON.parse(e.data)); ws.send(JSON.stringify({id: 1, method: fn, params})); }); ws.close(); return m.result; };
const ev = async (page, x) => { const r = await call(page, 'Runtime.evaluate', {expression: x, returnByValue: true, awaitPromise: true}); if (r.exceptionDetails) throw Error(JSON.stringify(r.exceptionDetails)); return r.result.value; };
function screen(f) {
  if (process.platform === 'darwin') { execFileSync('screencapture', ['-x', f + '.png']); }
  else if (process.platform === 'win32') execFileSync('powershell', ['-NoProfile', '-Command', `Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $s=[Windows.Forms.Screen]::PrimaryScreen.Bounds; $b=New-Object Drawing.Bitmap $s.Width,$s.Height; [Drawing.Graphics]::FromImage($b).CopyFromScreen(0,0,0,0,$b.Size); $b.Save('${path.resolve(f)}.png')`]);
}
(async () => {
  await wait(4000);
  const app = spawn(exe, [...extra, `--remote-debugging-port=${port}`, `--user-data-dir=${home}`, appdir], {stdio: 'inherit'});
  try {
    for (let i = 0; i < 60; i++) { try { await ev('bubble.html', '1'); break; } catch { await wait(500); } }
    await wait(2000); await ev('bubble.html', 'pet.send("edit", {what: "start", value: ""})'); await wait(3000);
    console.log(JSON.stringify(await ev('panel.html', '({x: screenX, y: screenY, w: innerWidth, h: innerHeight, k: devicePixelRatio, g: document.documentElement.dataset.glass, dark: matchMedia("(prefers-color-scheme:dark)").matches, solid: matchMedia("(prefers-reduced-transparency:reduce)").matches})')));
    for (const l of langs.split(',')) {
      await ev('panel.html', `pet.send("edit", {what: "lang", value: "${l}"})`); await wait(700);
      console.log(l, 'too wide:', await ev('panel.html', '[...document.querySelectorAll("main, main *, .top, .top *")].filter(e => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== "inline").map(e => e.id || e.className || e.tagName).join()'));
      if (process.platform === 'linux') for (const s of [0, 1]) { await ev('panel.html', `document.querySelector("main").scrollTop = ${s * 9999}`); const r = await call('panel.html', 'Page.captureScreenshot', {format: 'png'}); fs.writeFileSync(`${out}/${l}-${s}.png`, Buffer.from(r.data, 'base64')); }
    }
    if (process.platform !== 'linux') for (const b of bgs.split(',')) { fs.writeFileSync(bgf, b); await wait(1500); screen(`${out}/${b}`); }
  } finally { app.kill(); bg.kill(); }
  process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
