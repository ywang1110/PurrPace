const {spawn, execFileSync} = require('child_process'), fs = require('fs'), os = require('os'), path = require('path');
const [exe, appdir, out] = process.argv.slice(2), wait = ms => new Promise(r => setTimeout(r, ms)), linux = process.platform === 'linux'; fs.mkdirSync(out, {recursive: true});
const home = fs.mkdtempSync(path.join(os.tmpdir(), 'pp-')), port = 9445, bgf = path.join(home, 'bg'), px = process.platform === 'win32' ? 420 : 900;
fs.writeFileSync(path.join(home, 'time.json'), JSON.stringify({settings: {tags: ['LeetCode', 'AI Coding', 'System Design', 'English']}, days: {}}));
fs.writeFileSync(path.join(home, 'state.json'), JSON.stringify({name: '瞧瞧', lang: 'zh', x: px, y: 320})); fs.writeFileSync(bgf, 'grey');
const X = linux ? ['--no-sandbox'] : [], bg = spawn(exe, [...X, path.join(__dirname, 'bg'), bgf], {stdio: 'ignore'});
const call = async (page, fn, params) => { const t = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.url.endsWith(page)); const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r, x) => { ws.onopen = r; ws.onerror = x; }); const m = await new Promise(r => { ws.onmessage = e => r(JSON.parse(e.data)); ws.send(JSON.stringify({id: 1, method: fn, params})); }); ws.close(); return m.result; };
const ev = async (page, x) => { const r = await call(page, 'Runtime.evaluate', {expression: x, returnByValue: true, awaitPromise: true}); if (r.exceptionDetails) throw Error(JSON.stringify(r.exceptionDetails)); return r.result.value; };
async function shot(n) { const f = path.resolve(out, n + '.png');
  if (linux) return fs.writeFileSync(f, Buffer.from((await call('bubble.html', 'Page.captureScreenshot', {format: 'png'})).data, 'base64'));
  if (process.platform === 'darwin') execFileSync('screencapture', ['-x', f]);
  else execFileSync('powershell', ['-NoProfile', '-Command', `Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $s=[Windows.Forms.Screen]::PrimaryScreen.Bounds; $b=New-Object Drawing.Bitmap $s.Width,$s.Height; [Drawing.Graphics]::FromImage($b).CopyFromScreen(0,0,0,0,$b.Size); $b.Save('${f}')`]); }
const edit = (what, value) => ev('bubble.html', `pet.send("edit", ${JSON.stringify({what, value})})`);
(async () => { await wait(2500); const app = spawn(exe, [...X, `--remote-debugging-port=${port}`, `--user-data-dir=${home}`, appdir], {stdio: 'ignore'});
  try { for (let i = 0; i < 60; i++) { try { await ev('bubble.html', '1'); break; } catch { await wait(500); } } await wait(7000);
    for (const l of ['zh']) { await edit('lang', l); await wait(300);
      for (const k of ['name', 'hello', 'stand', 'water', 'ended']) { await edit('say', k); await wait(350);
        const o = await ev('bubble.html', '[innerWidth, innerHeight, b.offsetHeight, Math.max(n.scrollWidth - n.clientWidth, y.scrollWidth - y.clientWidth), n.offsetHeight, y.offsetHeight].join()'); console.log('FIT', l, k, 'w,h,card h,btn overflow,btn heights', o);
        if (l === 'zh' || k === 'ended') await shot(`${l}-${k}`); } }
    for (const b of ['black', 'white', 'color', 'code']) { fs.writeFileSync(bgf, b); await wait(700); if (!linux) await shot('zh-ended-' + b); }
    fs.writeFileSync(bgf, 'grey'); for (const z of ['小', '大', '中']) { await edit('size', z); await edit('say', 'stand'); await wait(500); await shot('size-' + z.codePointAt(0)); }
    fs.writeFileSync(bgf, 'code'); for (const [n, x, y] of [['right', 100, 30], ['left', px, 30]]) { await edit('move', [x, y]); await edit('say', 'stand'); await wait(600); await shot('zh-side-' + n); }
    if (!linux) { ev('pet.html', 'pet.send("menu")').catch(() => {}); await wait(1500); await shot('menu'); }
  } finally { app.kill('SIGKILL'); bg.kill('SIGKILL'); } process.exit(0); })().catch(e => { console.error(e); process.exit(1); });
