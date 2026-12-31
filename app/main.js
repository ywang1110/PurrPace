// PurrPace desktop pet: a transparent always-on-top window that plays pre-rendered clips.
const {app, BrowserWindow, Menu, Tray, ipcMain, nativeImage, nativeTheme, powerMonitor, screen, session} = require('electron');
const fs = require('fs'), os = require('os'), path = require('path');
const {Tracker} = require('./tracker.js'), i18n = require('./i18n.js');
let lang = 'en';
const t = (key, ...args) => i18n.say(lang, key, ...args), named = id => t('names')[id];
const mac = process.platform === 'darwin', windows = process.platform === 'win32';
const VOLUME = {正常: .5, 轻一点: .2, 关: 0};
const SIZES = {小: 160, 中: 240, 大: 340};
const saveFile = () => path.join(app.getPath('userData'), 'state.json');
let ended = null, win, tray, bubble, dial, panel, tracker, drag = null, locked = false, napping = false, away = false, state = {size: '中', sound: '正常', toy: '自动', name: '', lang: 'auto'};

const TOYS = {自动: 'auto', 逗猫棒: 'wand', 梳子: 'comb', 普通鼠标: 'none'};
const nextTag = () => tracker.settings.tags.includes(state.lastTag) ? state.lastTag : tracker.settings.tags[0]; // what "start" will record
const has = clip => fs.existsSync(path.join(__dirname, clip + '.webm'));
// The first versions kept their data in a folder named after the first pet.
function migrate() {
  const old = path.join(app.getPath('appData'), '瞧瞧'), now = app.getPath('userData');
  if (fs.existsSync(path.join(now, 'time.json')) || !fs.existsSync(path.join(old, 'time.json'))) return;
  fs.mkdirSync(now, {recursive: true});
  for (const f of ['time.json', 'state.json']) if (fs.existsSync(path.join(old, f))) fs.copyFileSync(path.join(old, f), path.join(now, f));
  let s = {}; try { s = JSON.parse(fs.readFileSync(saveFile(), 'utf8')); } catch {}
  fs.writeFileSync(saveFile(), JSON.stringify({...s, name: s.name || '瞧瞧'}));
}
const load = () => { try { Object.assign(state, JSON.parse(fs.readFileSync(saveFile(), 'utf8'))); } catch {} if (!SIZES[state.size]) state.size = '中'; if (!(state.sound in VOLUME)) state.sound = '正常'; if (!(state.toy in TOYS)) state.toy = '自动'; if (!(state.lang in i18n.NAMES)) state.lang = 'auto'; };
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
  tracker = new Tracker(data, t('tags'));
}
function saveLog() { const f = logFile(); fs.writeFileSync(f + '.tmp', JSON.stringify(tracker)); fs.renameSync(f + '.tmp', f); }
const clock = s => { // 05:09, then 1:05:09 from one hour on
  const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, p = n => String(n).padStart(2, '0');
  return (h ? `${h}:${p(m)}` : p(m)) + ':' + p(Math.floor(s) % 60);
};
const hm = ms => { const d = new Date(ms); return `${d.getHours()}:${String(d.getMinutes()).padStart(2, '0')}`; };
function refresh() {
  const s = tracker.summary(Date.now()), old = s.log.at(-1), stopped = old ? `■ ${clock(old.sec)}` : ''; // the last stopped stretch stays next to the running one
  if (tray) { if (mac) tray.setTitle(s.seg ? `${stopped && stopped + '  '}${s.held ? '⏸︎' : s.running ? '🐱' : '💤'} ${clock(s.seg.sec)}` : `🐱 ${stopped}`.trim(), {fontType: 'monospacedDigit'}); tray.setToolTip(`${state.name || 'PurrPace'}${t('colon')}${s.tag ? t(s.held ? 'pausedTag' : 'recording', s.tag) : t('idle')}${!mac && s.seg ? ' ' + clock(s.seg.sec) : ''}`); } // only the Mac menu bar has room for text
  if (win && !win.isDestroyed()) win.webContents.send('timer', {on: !!s.seg, held: s.held});
  if (dialShown) drawDial(s);
  if (panel && !panel.isDestroyed()) panel.webContents.send('data', {...s, next: nextTag(), name: state.name, lang: state.lang, login: app.getLoginItemSettings().openAtLogin});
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

// The panel is frosted glass where the system can blur what is behind a window: every Mac, and Windows 11 from 22H2 on.
const glass = mac ? 'mac' : windows && +os.release().split('.')[2] >= 22621 ? 'win' : 'none';
const GLASS = {
  mac: {titleBarStyle: 'hidden', trafficLightPosition: {x: 18, y: 17}, vibrancy: 'hud', visualEffectState: 'active', backgroundColor: '#00000000'},
  win: {titleBarStyle: 'hidden', titleBarOverlay: {color: '#00000000', symbolColor: '#2c2d32', height: 46}, backgroundMaterial: 'acrylic', backgroundColor: '#00000000'},
  none: {backgroundColor: '#e4e4e5'},
};

// ---- speech bubble ----
const SAY = {
  name: () => ({text: t('sayName'), yes: t('nameYes'), no: t('later')}),
  stand: () => ({text: t('sayStand', Math.round((tracker.seg ? tracker.seg.sec : tracker.sat) / 60), !!tracker.seg), yes: t('standYes'), no: t('snooze')}),
  water: () => ({text: t('sayWater'), yes: t('waterYes'), no: t('snooze')}),
  ended: () => ({text: t('sayEnded', ended), yes: t('endedYes'), no: t('no')}),
  hello: () => ({text: t('sayHello'), yes: t('helloYes'), no: t('no')}),
};
const RIM = 22, TAIL = 15, AIR = 10; // RIM: room around the bubble for its shadow and its tail. AIR: between the tail and the pet
let BW = 0, BH = 100, cut; // the height follows the words
let bubbleKind = null;
let bubbleSide = null;
function placeBubble() {
  bubbleSide = null; if (!bubble || !bubbleKind) return;
  const c = petBounds(), a = screen.getDisplayMatching(c).workArea, w = BW + 2 * RIM, h = BH + 2 * RIM, hx = c.x + c.width * .4;
  let x = hx - RIM - BW * .4, y = c.y + c.height * .11 - AIR - TAIL - BH - RIM, side = 'below'; // over the ears
  if (y < a.y) { // no room above: beside the face, the tail towards the mouth
    y = c.y + c.height * .42 - RIM - BH / 2; const left = c.x + c.width * .1 - AIR - TAIL - BW >= a.x;
    x = left ? c.x + c.width * .1 - AIR - TAIL - BW - RIM : c.x + c.width * .68 + AIR + TAIL - RIM; side = left ? 'right' : 'left';
  }
  x = Math.round(Math.min(Math.max(x, a.x + 6 - RIM), a.x + a.width - BW - RIM - 6)); y = Math.round(Math.max(y, a.y));
  bubble.setBounds({x, y, width: w, height: h});
  bubbleSide = side;
  const at = side === 'below' ? Math.min(Math.max(hx - x, RIM + 48), RIM + BW - 48) : Math.min(Math.max(c.y + c.height * .42 - y, RIM + 46), RIM + BH - 46);
  bubble.webContents.send('place', {side, at: Math.round(at), w: BW, h: BH, rim: RIM});
}
function frost(mask) { // the blur, cut to the outline that the page has drawn; if it cannot load, the page's own light veil is left
  if (!mac || !mask) return;
  try { if (!cut) { const m = {exports: {}}; process.dlopen(m, path.join(__dirname, 'glass.node').replace('app.asar' + path.sep, 'app.asar.unpacked' + path.sep)); cut = m.exports.cut; } cut(bubble.getNativeWindowHandle(), Buffer.from(mask.split(',')[1], 'base64')); }
  catch (e) { console.error('no glass:', e.message); }
}
function showBubble(kind) { bubbleKind = kind; bubble.webContents.send('say', {kind, width: BW, rim: RIM, ...SAY[kind]()}); }
ipcMain.on('fit', (e, h) => { if (!bubbleKind) return; BH = Math.ceil(h); placeBubble(); });
ipcMain.on('shape', (e, mask) => { if (!bubbleKind) return; frost(mask); if (!bubble.isVisible()) bubble.showInactive(); placeDial(); });
function hideBubble(kind) { if (!bubbleKind || (kind && kind !== bubbleKind)) return; bubbleKind = null; bubble.hide(); }
function remind(kind) { showBubble(kind); play(kind === 'water' ? 'drink' : 'wave', kind === 'water' ? undefined : 'call'); } // no meowing about water

// ---- clock ----
// A fluffy paw with the time on it, on the floor beside the pet, there while the pointer is on the pet or on the clock itself.
const DIAL = 88, GAP = 12, LINGER = 900; // LINGER: ms to get from the pet to the clock
let dialShown = false, onPet = false, dialSeen = 0, fading;
const inside = (p, b, m = 0) => p.x >= b.x - m && p.x < b.x + b.width + m && p.y >= b.y - m && p.y < b.y + b.height + m;
function drawDial(s = tracker.summary(Date.now())) {
  dial.webContents.send('clock', {on: !!s.seg, held: s.held, time: clock(s.seg ? s.seg.sec : 0), tag: s.tag || nextTag() || ''});
}
function placeDial() {
  if (!dialShown) return;
  const c = petBounds(), a = screen.getDisplayMatching(c).workArea;
  const spots = {left: c.x - GAP - DIAL, right: c.x + c.width + GAP}, fits = x => x >= a.x && x + DIAL <= a.x + a.width;
  const taken = {left: 'right', right: 'left'}[bubbleSide]; // the side of the pet that a bubble is on, seen from the bubble
  const order = ['right', 'left'].filter(k => fits(spots[k])).sort((p, q) => (p === taken) - (q === taken));
  const x = order.length ? spots[order[0]] : Math.min(Math.max(spots.right, a.x), a.x + a.width - DIAL);
  const y = Math.min(Math.max(c.y + c.height + 2 - DIAL, a.y), a.y + a.height - DIAL);
  dial.setBounds({x: Math.round(x), y: Math.round(y), width: DIAL, height: DIAL});
}
function fade(to, done) { // without steps the clock would pop in
  clearInterval(fading); let o = dial.getOpacity();
  fading = setInterval(() => { o += Math.sign(to - o) * Math.min(.2, Math.abs(to - o)); dial.setOpacity(o); if (Math.abs(to - o) < .01) { clearInterval(fading); if (done) done(); } }, 25);
}
function showDial() {
  dialSeen = Date.now(); if (dialShown || locked || !dial) return;
  dialShown = true; drawDial(); placeDial(); if (!dial.isVisible()) { dial.setOpacity(0); dial.showInactive(); }
  fade(1); watchDial();
}
function hideDial() { if (!dialShown) return; dialShown = false; fade(0, () => { if (!dialShown) dial.hide(); }); }
function watchDial() { // runs only while the clock is shown
  if (!dialShown) return;
  const p = screen.getCursorScreenPoint();
  if (drag || inside(p, dial.getBounds(), 6) || onPet && inside(p, win.getBounds())) dialSeen = Date.now();
  if (locked || Date.now() - dialSeen > LINGER) return hideDial();
  setTimeout(watchDial, 150);
}

function openPanel(focus) {
  const ready = () => { panel.show(); app.focus({steal: true}); if (focus === 'name') panel.webContents.send('focus', 'name'); };
  if (panel && !panel.isDestroyed()) return ready();
  panel = new BrowserWindow({width: 400, height: Math.min(780, screen.getPrimaryDisplay().workArea.height - 40), title: 'PurrPace', resizable: true, minWidth: 360, minHeight: 420, fullscreenable: false, show: false, ...GLASS[glass],
    webPreferences: {preload: path.join(__dirname, 'preload.js'), additionalArguments: ['--purr-lang=' + lang, '--purr-glass=' + glass], sandbox: false, spellcheck: false}});
  panel.setMenuBarVisibility(false);
  panel.loadFile(path.join(__dirname, 'panel.html'));
  panel.webContents.once('did-finish-load', () => { refresh(); ready(); });
}

const play = (name, sound) => win.webContents.send('play', {name, sound});
const nap = on => { napping = on; win.webContents.send('nap', on); };
function setSound(name) { state.sound = name; win.webContents.send('volume', VOLUME[name]); save(); }
// The user's choice, or the language of the system. --lang=fr stands in for the system.
function pickLang() {
  lang = state.lang !== 'auto' ? state.lang : i18n.choose([app.commandLine.getSwitchValue('lang'), ...app.getPreferredSystemLanguages()].filter(Boolean));
  BW = lang === 'zh' ? 268 : 290; // the other languages need longer sentences
}
function setLang(v) {
  const untouched = !tracker.tag && !Object.values(tracker.days).some(d => Object.keys(d.tags).length) && String(tracker.settings.tags) === String(t('tags'));
  state.lang = v in i18n.NAMES ? v : 'auto'; pickLang(); save();
  if (untouched) { tracker.settings.tags = [...t('tags')]; saveLog(); } // the tags it came with, never used
  for (const w of [win, bubble, dial, panel]) if (w && !w.isDestroyed()) w.webContents.send('lang', lang);
  refresh(); if (bubbleKind) showBubble(bubbleKind);
}
function past() { // today's finished stretches, newest first
  const log = tracker.summary(Date.now()).log.slice(-8).reverse(); if (!log.length) return [];
  return [{type: 'separator'}, {label: t('stopped'), enabled: false}, ...log.map(s => ({label: `■ ${clock(s.sec)}  ${s.tag}  ${hm(s.start)}–${hm(s.end)}`, click: () => openPanel()})), {type: 'separator'}];
}
const menu = () => Menu.buildFromTemplate([
  ...(tracker.tag ? [tracker.held ? {label: `▶ ${t('resume')}`, click: () => hold(false)} : {label: `⏸︎ ${t('pause')}`, click: () => hold(true)}] : []),
  tracker.tag ? {label: `■ ${t('endTag', tracker.tag)}`, click: end} : {label: `▶ ${t('start', nextTag() || '')}`, click: () => start(nextTag())},
  {label: t(tracker.tag ? 'switchTo' : 'startOther'), submenu: tracker.settings.tags.filter(n => n !== (tracker.tag || nextTag())).map(n => ({label: n, click: () => start(n)}))},
  ...past(),
  {label: t('openPanel'), click: () => openPanel()},
  {label: t(state.name ? 'rename' : 'giveName'), click: () => openPanel('name')},
  {type: 'separator'},
  {label: t('wave'), click: () => play('wave', 'meow')},
  {label: t('lick'), click: () => play('lick')},
  ...(has('drink') ? [{label: t('drink'), click: () => play('drink')}] : []),
  ...(has('ball') ? [{label: t('ball'), click: () => play('ball')}] : []),
  ...(has('doze') ? [{label: t('nap'), click: () => nap(true)}] : []),
  {type: 'separator'},
  {label: t('language'), submenu: Object.entries({auto: t('langAuto'), ...i18n.NAMES}).map(([v, label]) => ({label, type: 'radio', checked: state.lang === v, click: () => setLang(v)}))},
  {label: t('size'), submenu: Object.keys(SIZES).map(n => ({label: named(n), type: 'radio', checked: state.size === n, click: () => setSize(n)}))},
  {label: t('toy'), submenu: Object.keys(TOYS).map(n => ({label: named(n), type: 'radio', checked: state.toy === n, click: () => { state.toy = n; save(); win.webContents.send('toy', TOYS[n]); }}))},
  {label: t('sound'), submenu: Object.keys(VOLUME).map(n => ({label: named(n), type: 'radio', checked: state.sound === n, click: () => setSound(n)}))},
  {type: 'separator'},
  {label: t('quit', state.name), click: () => app.quit()},
]);

function create() {
  const a = screen.getPrimaryDisplay().workArea, w = SIZES[state.size], h = w * 1.25;
  const b = clamp({x: state.x ?? a.x + a.width - w - 40, y: state.y ?? a.y + a.height - h, width: w, height: h});
  win = new BrowserWindow({...widen(b), transparent: true, frame: false, hasShadow: false, resizable: false, alwaysOnTop: true, skipTaskbar: true,
    fullscreenable: false, focusable: false, show: false, webPreferences: {preload: path.join(__dirname, 'preload.js'), additionalArguments: ['--purr-lang=' + lang], sandbox: false, spellcheck: false, autoplayPolicy: 'no-user-gesture-required'}});
  win.webContents.once('did-finish-load', () => { win.webContents.send('volume', VOLUME[state.sound]); win.webContents.send('toy', TOYS[state.toy]); });
  if (mac) win.setVisibleOnAllWorkspaces(true, {visibleOnFullScreen: false, skipTransformProcessType: true});
  win.loadFile(path.join(__dirname, 'pet.html'));
  win.once('ready-to-show', () => win.showInactive());
  const follow = () => { placeBubble(); placeDial(); }; win.on('move', follow); win.on('resize', follow);
  const float = (width, height, page, glass = '') => { // a small window that never takes focus
    const w = new BrowserWindow({width, height, transparent: true, frame: false, hasShadow: false, resizable: false, alwaysOnTop: true, skipTaskbar: true,
      fullscreenable: false, focusable: false, show: false, webPreferences: {preload: path.join(__dirname, 'preload.js'), additionalArguments: ['--purr-lang=' + lang, '--purr-glass=' + glass], sandbox: false, spellcheck: false}});
    if (mac) w.setVisibleOnAllWorkspaces(true, {visibleOnFullScreen: false, skipTransformProcessType: true});
    w.loadFile(path.join(__dirname, page)); return w;
  };
  bubble = float(BW, BH, 'bubble.html', mac ? 'mac' : ''); dial = float(DIAL, DIAL, 'clock.html');
  bubble.webContents.once('did-finish-load', () => setTimeout(() => { if (bubbleKind) return; if (!state.name) showBubble('name'); else if (!tracker.tag) showBubble('hello'); }, 6000));
}

ipcMain.on('hit', (e, on) => { onPet = on; if (on) showDial(); if (mac || windows) win.setIgnoreMouseEvents(!on, {forward: true}); }); // empty pixels let clicks through
ipcMain.on('woke', () => { napping = false; });
ipcMain.on('drag-start', () => { const c = screen.getCursorScreenPoint(), b = win.getBounds(); drag = {dx: c.x - b.x, dy: c.y - b.y, width: b.width, height: b.height}; });
ipcMain.on('drag-move', () => { if (!drag) return; const c = screen.getCursorScreenPoint(); win.setBounds({x: c.x - drag.dx, y: c.y - drag.dy, width: drag.width, height: drag.height}); }); // with a fixed size: on scaled Windows displays setPosition lets the window grow
ipcMain.on('drag-end', () => { if (!drag) return; drag = null; win.setBounds(widen(clamp(petBounds()))); save(); });
ipcMain.on('timer', (e, what) => what === 'end' ? end() : tracker.tag ? hold(!tracker.held) : start(nextTag()));
ipcMain.on('menu', () => { drag = null; if (windows) tray.popUpContextMenu(menu()); else menu().popup({window: win}); }); // on Windows a menu of a window that never takes focus would not close by itself
ipcMain.on('answer', (e, yes) => {
  const k = bubbleKind; hideBubble();
  if (k === 'hello' || k === 'name') { if (yes) openPanel(k); }
  else if (k === 'ended') { const t = ended; ended = null; if (yes) start(t); }
  else if (k) { tracker.answer(Date.now(), k, yes); const water = k === 'water'; if (yes) play(water ? 'drink' : 'lick', water ? undefined : 'meow'); saveLog(); refresh(); }
});
const EDIT = {
  say: v => { ended = 'Agentic System Design'; showBubble(v); }, size: v => setSize(v), move: ([x, y]) => win.setBounds({...win.getBounds(), x, y}),
  start: v => start(v), end, hold: v => hold(!!v),
  next: v => { state.lastTag = String(v); save(); },
  name: v => { state.name = String(v).trim().slice(0, 20); save(); hideBubble('name'); },
  addTag: v => { if (tracker.addTag(v) && !tracker.tag) { state.lastTag = String(v).trim().slice(0, 40); save(); } },
  removeTag: v => { tracker.removeTag(v); state.tag = tracker.tag; save(); },
  reminder: v => { tracker.setReminder(v.kind, v.on, v.min); if (tracker.asking === v.kind && !v.on) { tracker.asking = null; hideBubble(v.kind); } },
  drink: () => { tracker.answer(Date.now(), 'water', true); hideBubble('water'); },
  lang: v => setLang(v),
  login: v => app.setLoginItemSettings({openAtLogin: !!v}),
};
ipcMain.on('edit', (e, {what, value}) => { if (!Object.hasOwn(EDIT, what)) return; EDIT[what](value); saveLog(); refresh(); });

app.commandLine.appendSwitch('disable-component-update'); // the app never needs the network
if (!app.requestSingleInstanceLock()) app.quit();
else app.whenReady().then(() => {
  if (mac) app.dock.hide();
  nativeTheme.themeSource = 'light'; // the glass, its dark text and the menus stay light, also when the system is dark
  session.defaultSession.setSpellCheckerLanguages([]); session.defaultSession.setSpellCheckerEnabled(false); // otherwise Chromium may download dictionaries
  migrate(); load(); pickLang(); loadLog();
  create();
  tracker.resume(state.tag && Date.now() - (state.quitAt || 0) < 300000); // a quick restart carries on
  state.lastTag = tracker.tag || state.lastTag;
  if (mac || windows) { tray = new Tray(mac ? nativeImage.createEmpty() : path.join(__dirname, 'tray.png')); if (mac) tray.setTitle('🐱'); tray.setToolTip('PurrPace'); tray.on('click', () => tray.popUpContextMenu(menu())); }
  const rest = on => () => { locked = on; win.webContents.send('sleep', on); };
  tick(); setInterval(saveLog, 60000); refresh();
  powerMonitor.on('lock-screen', rest(true)); powerMonitor.on('suspend', rest(true));
  powerMonitor.on('unlock-screen', rest(false)); powerMonitor.on('resume', rest(false));
  screen.on('display-removed', () => win.setBounds(widen(clamp(petBounds()))));
});
app.on('before-quit', () => { if (!tracker) return; saveLog(); state.quitAt = Date.now(); if (win && !win.isDestroyed()) save(); });
app.on('window-all-closed', () => app.quit());
