// PurrPace desktop pet: a transparent always-on-top window that plays pre-rendered clips.
const {app, BrowserWindow, Menu, Tray, ipcMain, nativeImage, powerMonitor, screen, session} = require('electron');
const fs = require('fs'), path = require('path');
const {Tracker} = require('./tracker.js');
const mac = process.platform === 'darwin';
const VOLUME = {正常: .5, 轻一点: .2, 关: 0};
const SIZES = {小: 160, 中: 240, 大: 340};
const saveFile = () => path.join(app.getPath('userData'), 'state.json');
let ended = null, win, tray, bubble, panel, tracker, drag = null, locked = false, napping = false, away = false, state = {size: '中', sound: '正常', toy: '自动', name: ''};

const TOYS = {自动: 'auto', 逗猫棒: 'wand', 梳子: 'comb', 普通鼠标: 'none'};
const nextTag = () => tracker.settings.tags.includes(state.lastTag) ? state.lastTag : tracker.settings.tags[0]; // what "start" will record
const has = clip => fs.existsSync(path.join(__dirname, clip + '.webm'));
const petName = () => state.name || '它';
// The first versions kept their data in a folder named after the first pet.
function migrate() {
  const old = path.join(app.getPath('appData'), '瞧瞧'), now = app.getPath('userData');
  if (fs.existsSync(path.join(now, 'time.json')) || !fs.existsSync(path.join(old, 'time.json'))) return;
  fs.mkdirSync(now, {recursive: true});
  for (const f of ['time.json', 'state.json']) if (fs.existsSync(path.join(old, f))) fs.copyFileSync(path.join(old, f), path.join(now, f));
  let s = {}; try { s = JSON.parse(fs.readFileSync(saveFile(), 'utf8')); } catch {}
  fs.writeFileSync(saveFile(), JSON.stringify({...s, name: s.name || '瞧瞧'}));
}
const load = () => { try { Object.assign(state, JSON.parse(fs.readFileSync(saveFile(), 'utf8'))); } catch {} if (!SIZES[state.size]) state.size = '中'; if (!(state.sound in VOLUME)) state.sound = '正常'; if (!(state.toy in TOYS)) state.toy = '自动'; };
// The window is a little wider than the pet, so that it has room to lie down. Everything on screen is placed by the pet itself.
const pad = w => Math.round(w / 6);
const widen = b => ({...b, x: b.x - pad(b.width), width: b.width + 2 * pad(b.width)});
const petBounds = () => { const b = win.getBounds(), w = SIZES[state.size]; return {...b, x: b.x + Math.round((b.width - w) / 2), width: w}; };
const save = () => { const b = petBounds(); Object.assign(state, {x: b.x, y: b.y}); fs.writeFileSync(saveFile(), JSON.stringify(state)); };

// Keep the whole cat on whichever display the given bounds are nearest to.
function clamp(b) {
  const a = screen.getDisplayMatching(b).workArea;
  return {...b, x: Math.round(Math.min(Math.max(b.x, a.x), a.x + a.width - b.width)), y: Math.round(Math.min(Math.max(b.y, a.y), a.y + a.height - b.height))};
}
function setSize(name) {
  drag = null; // a drag left open by the menu must not restore the old size
  const o = petBounds(), w = SIZES[name], h = w * 1.25;
  state.size = name;
  win.setBounds(widen(clamp({x: o.x + (o.width - w) / 2, y: o.y + o.height - h, width: w, height: h}))); // feet stay put
  save();
}

// ---- time log ----
const logFile = () => path.join(app.getPath('userData'), 'time.json');
function loadLog() {
  let data = {};
  try { data = JSON.parse(fs.readFileSync(logFile(), 'utf8')); }
  catch (e) { if (e.code !== 'ENOENT') try { fs.renameSync(logFile(), logFile() + '.broken-' + Date.now()); } catch {} } // never overwrite a log we could not read
  tracker = new Tracker(data);
}
function saveLog() { const f = logFile(); fs.writeFileSync(f + '.tmp', JSON.stringify(tracker)); fs.renameSync(f + '.tmp', f); }
const clock = s => { // 05:09, then 1:05:09 from one hour on
  const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, p = n => String(n).padStart(2, '0');
  return (h ? `${h}:${p(m)}` : p(m)) + ':' + p(Math.floor(s) % 60);
};
const hm = ms => { const d = new Date(ms); return `${d.getHours()}:${String(d.getMinutes()).padStart(2, '0')}`; };
function refresh() {
  const s = tracker.summary(Date.now()), old = s.log.at(-1), stopped = old ? `■ ${clock(old.sec)}` : ''; // the last stopped stretch stays next to the running one
  if (tray) { tray.setTitle(s.seg ? `${stopped && stopped + '  '}${s.held ? '⏸︎' : s.running ? '🐱' : '💤'} ${clock(s.seg.sec)}` : `🐱 ${stopped}`.trim(), {fontType: 'monospacedDigit'}); tray.setToolTip(`${state.name || 'PurrPace'}：${s.tag ? (s.held ? '已暂停 ' : '正在记录 ') + s.tag : '没有在计时'}`); }
  if (win && !win.isDestroyed()) win.webContents.send('timer', {on: !!s.seg, held: s.held, text: s.seg ? clock(s.seg.sec) : `开始 ${nextTag() || ''}`});
  if (panel && !panel.isDestroyed()) panel.webContents.send('data', {...s, next: nextTag(), name: state.name, login: app.getLoginItemSettings().openAtLogin});
}
// Time is recorded only between start and end. start() also switches from one tag to another.
function start(name) { if (!name) return openPanel(); tracker.setTag(name, Date.now()); state.tag = tracker.tag; if (state.tag) state.lastTag = state.tag; ended = null; save(); saveLog(); hideBubble(); refresh(); }
function end() { tracker.setTag(null, Date.now()); state.tag = null; save(); saveLog(); refresh(); }
function hold(on) { tracker.hold(on, Date.now()); saveLog(); refresh(); }
function tick() {
  const before = tracker.tag, e = tracker.tick(Date.now(), powerMonitor.getSystemIdleTime(), locked);
  if (e === 'dismiss') hideBubble();
  else if (e) remind(e);
  if (before && !tracker.tag) { ended = before; state.tag = null; save(); saveLog(); } // away for 5 minutes
  if (ended && !bubbleKind && !locked) showBubble('ended');
  refresh();
  const {seg, held, running} = tracker.summary(Date.now());
  if (running === away && !locked) { away = !running; nap(away); } // dozes off when you leave and wakes when you are back
  const shown = seg && running && !held ? seg.sec : 0;
  setTimeout(tick, Math.max(200, 1010 - shown % 1 * 1000)); // wake just after the shown second changes, so none is skipped
}

// ---- speech bubble ----
const SAY = {
  name: () => ({text: '你好呀！给我起个名字吧', yes: '起名字', no: '以后再说'}),
  stand: () => ({text: `${tracker.seg ? '这一段已经' : '已经连续用电脑'} ${Math.round((tracker.seg ? tracker.seg.sec : tracker.sat) / 60)} 分钟啦，站起来陪我伸个懒腰吧`, yes: '站起来了', no: '10 分钟后'}),
  water: () => ({text: '该喝水啦，喝一口再继续', yes: '喝了', no: '10 分钟后'}),
  ended: () => ({text: `5 分钟没有动静，我先帮你结束了“${ended.length > 12 ? ended.slice(0, 12) + '…' : ended}”。要再开一段吗？`, yes: '再开一段', no: '先不用'}),
  hello: () => ({text: '今天想先做什么？我帮你记时间', yes: '选一个', no: '先不用'}),
};
const BW = 250, BH = 128;
let bubbleKind = null;
function placeBubble() {
  if (!bubble || !bubbleKind) return;
  const c = petBounds(), a = screen.getDisplayMatching(c).workArea;
  let x = c.x + c.width * .42 - BW / 2, y = c.y + c.height * .1 - BH, side = 'below'; // tail points down at the head
  if (y < a.y) { y = c.y + c.height * .2; const left = c.x - BW >= a.x; x = left ? c.x - BW + 10 : c.x + c.width - 10; side = left ? 'right' : 'left'; }
  x = Math.min(Math.max(x, a.x + 4), a.x + a.width - BW - 4);
  bubble.setBounds({x: Math.round(x), y: Math.round(y), width: BW, height: BH});
  bubble.webContents.send('place', {side, at: Math.round(c.x + c.width * .42 - x)});
}
function showBubble(kind) { bubbleKind = kind; bubble.webContents.send('say', {kind, ...SAY[kind]()}); placeBubble(); bubble.showInactive(); }
function hideBubble(kind) { if (!bubbleKind || (kind && kind !== bubbleKind)) return; bubbleKind = null; bubble.hide(); }
function remind(kind) { showBubble(kind); play(kind === 'water' ? 'drink' : 'wave', kind === 'water' ? undefined : 'call'); } // no meowing about water

function openPanel(focus) {
  const ready = () => { panel.show(); app.focus({steal: true}); if (focus === 'name') panel.webContents.send('focus', 'name'); };
  if (panel && !panel.isDestroyed()) return ready();
  panel = new BrowserWindow({width: 380, height: 640, title: 'PurrPace', resizable: true, minWidth: 340, minHeight: 420, fullscreenable: false, show: false,
    backgroundColor: '#fbf8fd', webPreferences: {preload: path.join(__dirname, 'preload.js'), sandbox: false, spellcheck: false}});
  panel.setMenuBarVisibility(false);
  panel.loadFile(path.join(__dirname, 'panel.html'));
  panel.webContents.once('did-finish-load', () => { refresh(); ready(); });
}

const play = (name, sound) => win.webContents.send('play', {name, sound});
const nap = on => { napping = on; win.webContents.send('nap', on); };
function setSound(name) { state.sound = name; win.webContents.send('volume', VOLUME[name]); save(); }
function past() { // today's finished stretches, newest first
  const log = tracker.summary(Date.now()).log.slice(-8).reverse(); if (!log.length) return [];
  return [{type: 'separator'}, {label: '今天停掉的', enabled: false}, ...log.map(s => ({label: `■ ${clock(s.sec)}  ${s.tag}  ${hm(s.start)}–${hm(s.end)}`, click: () => openPanel()})), {type: 'separator'}];
}
const menu = () => Menu.buildFromTemplate([
  ...(tracker.tag ? [tracker.held ? {label: '▶ 继续', click: () => hold(false)} : {label: '⏸︎ 暂停', click: () => hold(true)}] : []),
  tracker.tag ? {label: `■ 结束 ${tracker.tag}`, click: end} : {label: `▶ 开始 ${nextTag() || ''}`, click: () => start(nextTag())},
  {label: tracker.tag ? '换成' : '开始别的', submenu: tracker.settings.tags.filter(n => n !== (tracker.tag || nextTag())).map(n => ({label: n, click: () => start(n)}))},
  ...past(),
  {label: '今天的时间和设置…', click: () => openPanel()},
  {label: state.name ? '改名字…' : '起名字…', click: () => openPanel('name')},
  {type: 'separator'},
  {label: '招手', click: () => play('wave', 'meow')},
  {label: '舔爪子', click: () => play('lick')},
  ...(has('drink') ? [{label: '喝水', click: () => play('drink')}] : []),
  ...(has('ball') ? [{label: '躺着玩球', click: () => play('ball')}] : []),
  ...(has('doze') ? [{label: '睡一会儿', click: () => nap(true)}] : []),
  {type: 'separator'},
  {label: '大小', submenu: Object.keys(SIZES).map(n => ({label: n, type: 'radio', checked: state.size === n, click: () => setSize(n)}))},
  {label: '鼠标变成', submenu: Object.keys(TOYS).map(n => ({label: n, type: 'radio', checked: state.toy === n, click: () => { state.toy = n; save(); win.webContents.send('toy', TOYS[n]); }}))},
  {label: '声音', submenu: Object.keys(VOLUME).map(n => ({label: n, type: 'radio', checked: state.sound === n, click: () => setSound(n)}))},
  {type: 'separator'},
  {label: `让${petName()}休息（退出）`, click: () => app.quit()},
]);

function create() {
  load();
  const a = screen.getPrimaryDisplay().workArea, w = SIZES[state.size], h = w * 1.25;
  const b = clamp({x: state.x ?? a.x + a.width - w - 40, y: state.y ?? a.y + a.height - h, width: w, height: h});
  win = new BrowserWindow({...widen(b), transparent: true, frame: false, hasShadow: false, resizable: false, alwaysOnTop: true, skipTaskbar: true,
    fullscreenable: false, focusable: false, show: false, webPreferences: {preload: path.join(__dirname, 'preload.js'), sandbox: false, spellcheck: false, autoplayPolicy: 'no-user-gesture-required'}});
  win.webContents.once('did-finish-load', () => { win.webContents.send('volume', VOLUME[state.sound]); win.webContents.send('toy', TOYS[state.toy]); });
  if (mac) win.setVisibleOnAllWorkspaces(true, {visibleOnFullScreen: false, skipTransformProcessType: true});
  win.loadFile(path.join(__dirname, 'pet.html'));
  win.once('ready-to-show', () => win.showInactive());
  win.on('move', placeBubble); win.on('resize', placeBubble);
  bubble = new BrowserWindow({width: BW, height: BH, transparent: true, frame: false, hasShadow: false, resizable: false, alwaysOnTop: true, skipTaskbar: true,
    fullscreenable: false, focusable: false, show: false, webPreferences: {preload: path.join(__dirname, 'preload.js'), sandbox: false, spellcheck: false}});
  if (mac) bubble.setVisibleOnAllWorkspaces(true, {visibleOnFullScreen: false, skipTransformProcessType: true});
  bubble.loadFile(path.join(__dirname, 'bubble.html'));
  bubble.webContents.once('did-finish-load', () => setTimeout(() => { if (bubbleKind) return; if (!state.name) showBubble('name'); else if (!tracker.tag) showBubble('hello'); }, 6000));
}

ipcMain.on('hit', (e, on) => { if (mac) win.setIgnoreMouseEvents(!on, {forward: true}); }); // empty pixels let clicks through
ipcMain.on('woke', () => { napping = false; });
ipcMain.on('drag-start', () => { const c = screen.getCursorScreenPoint(), b = win.getBounds(); drag = {dx: c.x - b.x, dy: c.y - b.y}; });
ipcMain.on('drag-move', () => { if (!drag) return; const c = screen.getCursorScreenPoint(); win.setPosition(c.x - drag.dx, c.y - drag.dy); });
ipcMain.on('drag-end', () => { if (!drag) return; drag = null; win.setBounds(widen(clamp(petBounds()))); save(); });
ipcMain.on('timer', (e, what) => what === 'end' ? end() : tracker.tag ? hold(!tracker.held) : start(nextTag()));
ipcMain.on('menu', () => { drag = null; menu().popup({window: win}); });
ipcMain.on('answer', (e, yes) => {
  const k = bubbleKind; hideBubble();
  if (k === 'hello' || k === 'name') { if (yes) openPanel(k); }
  else if (k === 'ended') { const t = ended; ended = null; if (yes) start(t); }
  else if (k) { tracker.answer(Date.now(), k, yes); const water = k === 'water'; if (yes) play(water ? 'drink' : 'lick', water ? undefined : 'meow'); saveLog(); refresh(); }
});
const EDIT = {
  start: v => start(v), end, hold: v => hold(!!v),
  next: v => { state.lastTag = String(v); save(); },
  name: v => { state.name = String(v).trim().slice(0, 20); save(); hideBubble('name'); },
  addTag: v => { if (tracker.addTag(v) && !tracker.tag) { state.lastTag = String(v).trim().slice(0, 40); save(); } },
  removeTag: v => { tracker.removeTag(v); state.tag = tracker.tag; save(); },
  reminder: v => { tracker.setReminder(v.kind, v.on, v.min); if (tracker.asking === v.kind && !v.on) { tracker.asking = null; hideBubble(v.kind); } },
  drink: () => { tracker.answer(Date.now(), 'water', true); hideBubble('water'); },
  login: v => app.setLoginItemSettings({openAtLogin: !!v}),
};
ipcMain.on('edit', (e, {what, value}) => { if (!Object.hasOwn(EDIT, what)) return; EDIT[what](value); saveLog(); refresh(); });

app.commandLine.appendSwitch('disable-component-update'); // the app never needs the network
if (!app.requestSingleInstanceLock()) app.quit();
else app.whenReady().then(() => {
  if (mac) app.dock.hide();
  session.defaultSession.setSpellCheckerLanguages([]); session.defaultSession.setSpellCheckerEnabled(false); // otherwise Chromium may download dictionaries
  migrate(); loadLog();
  create();
  tracker.resume(state.tag && Date.now() - (state.quitAt || 0) < 300000); // a quick restart carries on
  state.lastTag = tracker.tag || state.lastTag;
  if (mac) { tray = new Tray(nativeImage.createEmpty()); tray.setTitle('🐱'); tray.setToolTip('PurrPace'); tray.on('click', () => tray.popUpContextMenu(menu())); }
  const rest = on => () => { locked = on; win.webContents.send('sleep', on); };
  tick(); setInterval(saveLog, 60000); refresh();
  powerMonitor.on('lock-screen', rest(true)); powerMonitor.on('suspend', rest(true));
  powerMonitor.on('unlock-screen', rest(false)); powerMonitor.on('resume', rest(false));
  screen.on('display-removed', () => win.setBounds(widen(clamp(petBounds()))));
});
app.on('before-quit', () => { if (!tracker) return; saveLog(); state.quitAt = Date.now(); if (win && !win.isDestroyed()) save(); });
app.on('window-all-closed', () => app.quit());
