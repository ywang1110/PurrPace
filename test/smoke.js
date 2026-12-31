// Starts a packaged PurrPace and checks that the pet really runs: node test/smoke.js path/to/executable [screenshot folder]
// On Windows it also moves the real mouse (as input events, because setting the position alone does not reach a click-through window), to check that the pet reacts and that empty pixels let clicks through.
const {spawn, execFileSync} = require('child_process'), assert = require('assert'), fs = require('fs'), os = require('os'), path = require('path');
const [exe, shots = 'shots', ...flags] = process.argv.slice(2), wait = ms => new Promise(r => setTimeout(r, ms));
const home = fs.mkdtempSync(path.join(os.tmpdir(), 'purrpace-')), port = 9333;
fs.mkdirSync(shots, {recursive: true});
const app = spawn(exe, [`--remote-debugging-port=${port}`, `--user-data-dir=${home}`, ...flags], {stdio: 'inherit'});
const evaluate = async (page, expression) => {
  const t = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.url.endsWith(page)); assert(t, page + ' is not open');
  const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r, x) => { ws.onopen = r; ws.onerror = x; });
  const m = await new Promise(r => { ws.onmessage = e => r(JSON.parse(e.data)); ws.send(JSON.stringify({id: 1, method: 'Runtime.evaluate', params: {expression, returnByValue: true, awaitPromise: true}})); });
  ws.close(); assert(!m.result.exceptionDetails, JSON.stringify(m.result.exceptionDetails)); return m.result.result.value;
};
const until = async (what, f, s = 30) => { let e; for (let i = 0; i < s * 4; i++) { try { if (await f()) return console.log('ok  ', what); } catch (x) { e = x; } await wait(250); } throw new Error(`${what} ${e || ''}`); };
const ps = code => execFileSync('powershell', ['-NoProfile', '-Command', `Add-Type -AssemblyName System.Windows.Forms,System.Drawing; Add-Type 'using System.Runtime.InteropServices; public class M { [DllImport("user32.dll")] static extern int GetSystemMetrics(int n); public static void To(int x, int y) { mouse_event(0x8001, (uint)((x * 65536 + 32768) / GetSystemMetrics(0)), (uint)((y * 65536 + 32768) / GetSystemMetrics(1)), 0, 0); } [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint x, uint y, uint d, int e); }'; ${code}`]);
function shot(name) {
  const f = path.resolve(shots, name + '.png');
  try {
    if (process.platform === 'darwin') execFileSync('screencapture', ['-x', f]);
    if (process.platform === 'win32') ps(`$s=[Windows.Forms.Screen]::PrimaryScreen.Bounds; $b=New-Object Drawing.Bitmap $s.Width,$s.Height; [Drawing.Graphics]::FromImage($b).CopyFromScreen(0,0,0,0,$b.Size); $b.Save('${f}')`);
  } catch (e) { console.log('no screenshot', e.message); }
}
(async () => {
  await until('the pet is drawn', () => evaluate('pet.html', 'rest.naturalWidth > 0'));
  await until('all clips are there', () => evaluate('pet.html', 'Object.keys(clips).length === 16 && Object.values(clips).every(v => v.videoWidth > 0 && !v.error)'));
  await until('all sounds decode', () => evaluate('pet.html', 'Object.keys(sounds).length === 9'));
  await until('it waves', () => evaluate('pet.html', 'if (still()) play("wave"); now === clips.wave && now.currentTime > .3 && now.style.visibility === "visible"'));
  shot('wave');
  await until('the first bubble', () => evaluate('bubble.html', 'document.getElementById("s").textContent.length > 0'));
  shot('bubble');
  if (process.platform === 'win32') {
    const p = await evaluate('pet.html', '({x: screenX, y: screenY, w: innerWidth, h: innerHeight, k: devicePixelRatio})'), at = (u, v) => `[M]::To(${Math.round((p.x + p.w * u) * p.k)},${Math.round((p.y + p.h * v) * p.k)}); Start-Sleep -m 150;`; console.log(p);
    ps(at(.03, .05) + at(.5, .6) + at(.51, .61)); await until('it notices the mouse', () => evaluate('pet.html', 'hit === true'), 5); shot('comb');
    ps(at(.5, .6) + at(.03, .05) + at(.04, .06)); await until('clicks pass through empty pixels', () => evaluate('pet.html', 'hit === false'), 5);
    await until('it sits still', () => evaluate('pet.html', 'still()'));
    ps(at(.5, .6) + at(.51, .61) + '[M]::mouse_event(2,0,0,0,0); Start-Sleep -m 60; [M]::mouse_event(4,0,0,0,0);'); await until('it answers a click', () => evaluate('pet.html', '!still()'), 5);
    ps(at(.5, .6) + '[M]::mouse_event(2,0,0,0,0);' + at(.45, .55) + at(.3, .4) + '[M]::mouse_event(4,0,0,0,0);');
    await until('it can be carried and keeps its size', async () => { const q = await evaluate('pet.html', '({x: screenX, w: innerWidth, h: innerHeight})'); return q.x < p.x - 20 && q.w === p.w && q.h === p.h; }, 5);
    const q = await evaluate('pet.html', '({x: screenX, y: screenY})'); p.x = q.x; p.y = q.y;
    const [u, v] = await evaluate('pet.html', '(() => { for (let v = .9; v > .3; v -= .03) for (let u = .4; u < .6; u += .02) if ([-.02, 0, .02].every(d => onCat({clientX: innerWidth * (u + d), clientY: innerHeight * v}))) return [u, v]; })()'); // it may be lying down by now
    ps(at(.03, .05) + at(u, v) + at(u + .01, v) + 'Start-Sleep -m 300; [M]::mouse_event(8,0,0,0,0); [M]::mouse_event(16,0,0,0,0); Start-Sleep -m 900;'); shot('menu');
    ps('[M]::To(60,300); [M]::mouse_event(2,0,0,0,0); [M]::mouse_event(4,0,0,0,0); Start-Sleep -m 700;'); shot('menu-closed');
  }
  await evaluate('pet.html', 'pet.send("timer", "go")');
  await until('the timer runs', () => evaluate('pet.html', 'quiet'));
  const hover = () => evaluate('pet.html', 'pet.send("hit", true)'); // as if the pointer came by; the clock leaves by itself
  await until('the clock counts', async () => { await hover(); return evaluate('clock.html', '/^00:(0[2-9]|[1-9])/.test($("time").textContent) && !$("stop").disabled'); }); shot('clock');
  await evaluate('clock.html', '$("go").click()'); await until('the clock pauses', async () => { await hover(); return evaluate('clock.html', 'document.body.classList.contains("held")'); });
  await evaluate('clock.html', '$("go").click()'); await until('the clock goes on', async () => { await hover(); return evaluate('clock.html', '!document.body.classList.contains("held")'); });
  await until('it reads along', () => evaluate('pet.html', 'now === clips.read && now.currentTime > .5')); shot('read');
  for (const [l, later] of [['ja', 'あとで'], ['fr', 'Plus tard'], ['auto', null]]) {
    await evaluate('bubble.html', `pet.send("edit", {what: "lang", value: "${l}"})`);
    if (later) await until('it switches to ' + l, () => evaluate('bubble.html', `pet.t("later") === "${later}" && document.documentElement.lang === "${l}"`));
  }
  await evaluate('bubble.html', 'pet.send("answer", false)');
  await evaluate('bubble.html', 'pet.send("edit", {what: "start", value: ""})'); // starting nothing opens the panel
  await until('the panel shows the time on its glass', () => evaluate('panel.html', `document.documentElement.dataset.glass === "${process.platform === 'darwin' ? 'mac' : 'win'}" && /\\d:\\d\\d/.test(sum.textContent)`)); shot('panel');
  await until('the time is saved', () => fs.existsSync(path.join(home, 'time.json')));
  assert.strictEqual(app.exitCode, null);
  console.log('all good'); app.kill(); process.exit(0);
})().catch(e => { shot('failed'); console.error('FAILED', e.message); app.kill(); process.exit(1); });
