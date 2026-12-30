// Files are read by the preload and turned into blobs so the canvas hit test is allowed to read their pixels.
const blob = (name, type) => URL.createObjectURL(new Blob([pet.file(name)], {type}));
const pick = a => a[Math.floor(Math.random() * a.length)];
const petW = () => innerHeight * .8; // the window is wider than the pet
const rest = new Image(); rest.id = 'rest'; rest.src = blob('rest.png', 'image/png'); document.body.append(rest);

const button = document.getElementById('timer'); document.body.append(button); // start or end recording, shown while the pointer is on the pet

// ---- clips ----
// Most clips start and end in the rest pose. doze leads into the sleep loop and wake leads back; take leads into reading and put leads back.
// lie leads into playing with a ball on its back and up leads back.
const clips = {};
for (const name of ['wave', 'lick', 'drink', 'bat', 'enjoy', 'idle', 'wag', 'doze', 'sleep', 'wake', 'take', 'read', 'put', 'lie', 'ball', 'up']) {
  if (!pet.has(name + '.webm')) continue; // a pet does not need every clip
  const v = document.createElement('video');
  v.muted = true; v.preload = 'auto'; v.loop = name === 'sleep'; v.src = blob(name + '.webm', 'video/webm');
  if (['lie', 'ball', 'up'].includes(name)) v.className = 'wide';
  v.onended = () => { if (now === v) ended(name); };
  document.body.append(v); clips[name] = v;
}
let now = null, last = 'lick', timer, frozen = false, quiet = false, napping = false, freeze, after = null, rounds = 0; // after: what to do once the book is down or the pet is up again; rounds: of the ball game
const still = () => !now || now === clips.idle || now === clips.wag; // small movements give way to anything else
const asleep = () => now === clips.doze || now === clips.sleep;
const reading = () => now === clips.take || now === clips.read || now === clips.put;
const lying = () => now === clips.lie || now === clips.ball || now === clips.up;
const studious = () => quiet && clips.take && clips.read && clips.put && !frozen && !napping;
const zzz = on => document.body.classList.toggle('zzz', on);
function schedule() {
  clearTimeout(timer);
  if (studious()) timer = setTimeout(() => { if (!now && studious()) show('take'); }, 2500); // back to the book soon after a break
  else if (!frozen && !napping) timer = setTimeout(fidget, quiet ? 6000 + Math.random() * 10000 : 8000 + Math.random() * 8000);
}
function putDown(next) { after = next || after; if (now === clips.read) show('put'); } // take and put finish first
function fidget() { // while you concentrate, only the tail and a little of the head; otherwise a wag, and now and then something bigger
  const small = !quiet && clips.wag ? 'wag' : 'idle';
  if (now) schedule(); else if (!quiet && Math.random() < .25) play(); else if (clips[small]) show(small); else schedule();
}
function hide(v) { v.style.visibility = 'hidden'; v.pause(); v.currentTime = 0; }
function stop() {
  clearTimeout(freeze); zzz(false); after = null;
  if (now) { const v = now; now = null; rest.style.visibility = 'visible'; hide(v); }
  schedule();
}
function show(name) {
  clearTimeout(timer);
  const before = now, v = now = clips[name];
  v.currentTime = 0;
  v.requestVideoFrameCallback(() => {
    if (now === v) { v.style.visibility = 'visible'; rest.style.visibility = 'hidden'; }
    if (before && before !== v) hide(before); // the old clip stays until the new one has a frame
  });
  v.play().catch(stop);
}
function ended(name) {
  if (name === 'doze') {
    if (!napping) return show('wake');
    show('sleep'); zzz(true);
    freeze = setTimeout(() => { if (now === clips.sleep) now.pause(); }, 600000); // save power on long absences
  } else if (name === 'take') show(after || !studious() ? 'put' : 'read');
  else if (name === 'read') { // rests on its last frame between two rounds, to save power
    timer = setTimeout(() => { if (now === clips.read) show('read'); }, 3000 + Math.random() * 5000);
  } else if (name === 'put' || name === 'up') { const next = after; stop(); if (napping) show('doze'); else if (next) show(next); else if (studious()) show('take'); }
  else if (name === 'lie') show(rounds > 0 && !after && !napping ? 'ball' : 'up');
  else if (name === 'ball') show(--rounds > 0 && !after && !napping ? 'ball' : 'up');
  else if (name === 'enjoy' && stroking && !napping) show('enjoy'); // as long as the brushing goes on
  else { stop(); if (napping) show('doze'); }
}
function wake() {
  if (!napping) return;
  napping = false; pet.send('woke');
  if (now === clips.sleep) { clearTimeout(freeze); zzz(false); show('wake'); } // while still dozing off, ended() turns to wake
}
function play(name, sound) {
  const asked = !!name;
  name ||= pick(['wave', 'lick', 'drink', 'ball'].filter(n => n !== last && clips[n] && !(quiet && n === 'ball')));
  if (frozen) return;
  if (sound) say(sound);
  if (asleep()) return wake();
  if (!clips[name]) name = 'wave';
  if (lying()) { if (name !== 'ball' && asked) after = name; return; } // gets up for a reminder or a menu item
  if (!still() && !reading()) return;
  last = name; if (name === 'ball') { name = 'lie'; rounds = 2; }
  if (reading()) putDown(name); else show(name);
}
pet.onPlay(({name, sound}) => play(name, sound));
pet.on('nap', on => { if (!on) return wake(); if (napping || frozen || !clips.doze) return; napping = true; clearTimeout(timer); if (reading()) putDown(); else if (!now) show('doze'); });
pet.on('timer', ({on, held, text}) => {
  const go = document.getElementById('go'); go.textContent = !on ? '▶ ' + text : held ? '▶ ' + pet.t('resume') : '⏸︎ ' + pet.t('pause'); go.title = on ? text : '';
  document.getElementById('end').hidden = !on; button.classList.toggle('run', on && !held);
  const calm = on && !held; if (calm === quiet) return;
  quiet = calm;
  if (reading()) { if (!calm) putDown(); return; }
  if (calm && lying()) rounds = 0; // gets up to read with you
  if (!still()) return; // whatever is playing goes on from here by itself
  if (studious()) show('take'); else if (!now) schedule();
});
pet.onSleep(on => { frozen = on; if (on) { napping = false; pet.send('woke'); } purr(false); stop(); }); // screen locked

// ---- sounds ----
const audio = new AudioContext(), master = audio.createGain(), sounds = {}, groups = {meow: [1, 2, 3, 4, 5, 6].map(i => 'meow' + i), call: ['call'], purr: ['purr']};
master.gain.value = 0; master.connect(audio.destination);
for (const n of Object.values(groups).flat()) audio.decodeAudioData(pet.file(`sounds/${n}.ogg`).slice().buffer).then(b => { sounds[n] = b; });
let voice = null, lastMeow = '', purring = null, idleAudio;
const rested = () => { clearTimeout(idleAudio); idleAudio = setTimeout(() => { if (!voice && !purring) audio.suspend(); }, 3000); }; // no audio thread while quiet
function source(name, gain, rate, loop) {
  clearTimeout(idleAudio); audio.resume();
  const s = audio.createBufferSource(), g = audio.createGain();
  s.buffer = sounds[name]; s.loop = !!loop; s.playbackRate.value = rate; g.gain.value = gain; s.connect(g).connect(master); s.start();
  return {s, g};
}
function say(group) {
  if (!master.gain.value || voice) return;
  const n = pick(groups[group].filter(x => groups[group].length < 2 || x !== lastMeow)); if (!sounds[n]) return;
  lastMeow = n; const v = voice = source(n, 1, .96 + Math.random() * .1);
  v.s.onended = () => { voice = null; rested(); };
}
function purr(on, gain = .9) {
  if (on && !purring && master.gain.value && sounds.purr) { purring = source('purr', 0, 1, true); purring.g.gain.linearRampToValueAtTime(gain, audio.currentTime + .5); }
  else if (!on && purring) {
    const p = purring; purring = null; p.g.gain.cancelScheduledValues(audio.currentTime); p.g.gain.setTargetAtTime(0, audio.currentTime, .25);
    p.s.stop(audio.currentTime + 1.2); p.s.onended = rested;
  }
}
pet.on('volume', v => { master.gain.value = v; if (!v) purr(false); });
audio.suspend();

// ---- toys: a feather wand near the head, a comb on the body ----
const toy = (() => {
  const el = document.createElement('canvas'), c = el.getContext('2d'), img = {};
  el.id = 'toy'; document.body.append(el);
  for (const n of ['comb', 'pom']) { img[n] = new Image(); img[n].src = blob(n + '.png', 'image/png'); }
  const t = {kind: 'none', mode: 'auto'}, hearts = [];
  let x = 0, y = 0, px = 0, a = 0, va = 0, tilt = 0, alpha = 0, seen = 0, frame = 0, before = 0, lastHeart = 0;
  function draw(ms) {
    const dt = Math.min((ms - before) / 1000, .05); before = ms;
    const W = petW(), full = innerWidth, k = devicePixelRatio, vx = (x - px) / W / Math.max(dt, .004); px = x;
    if (el.width !== Math.round(full * k)) { el.width = Math.round(full * k); el.height = Math.round(innerHeight * k); }
    if (!over && ms - seen > 250) t.hide();
    alpha += ((t.kind === 'none' ? 0 : 1) - alpha) * Math.min(dt * 14, 1);
    va += (-95 * a - 5 * va - vx * 9) * dt; a = Math.max(-1.1, Math.min(1.1, a + va * dt)); // the feathers swing behind the pointer
    tilt += (Math.max(-.35, Math.min(.35, vx * .12)) - tilt) * Math.min(dt * 10, 1);
    c.setTransform(k, 0, 0, k, 0, 0); c.clearRect(0, 0, full, innerHeight); c.globalAlpha = alpha;
    if (shown === 'wand') {
      const L = W * .20, tx = x + W * .02, ty = y - W * .24, w = W * .23, h = w * 440 / 260;
      c.lineCap = 'round'; c.strokeStyle = '#b58a62'; c.lineWidth = W * .017; c.beginPath(); c.moveTo(tx, ty); c.lineTo(tx + W * .5, ty - W * .30); c.stroke();
      c.strokeStyle = '#e2bd94'; c.lineWidth = W * .006; c.beginPath(); c.moveTo(tx, ty - 1); c.lineTo(tx + W * .5, ty - W * .30 - 1); c.stroke();
      c.save(); c.translate(tx, ty); c.rotate(a); c.strokeStyle = '#fff'; c.lineWidth = W * .007; c.beginPath(); c.moveTo(0, 0); c.lineTo(0, L * .55); c.stroke();
      c.drawImage(img.pom, -w / 2, L * .55 - h * .18, w, h); c.restore();
    } else if (shown === 'comb') { const w = W * .34; c.save(); c.translate(x, y); c.rotate(tilt); c.drawImage(img.comb, -w / 2, -w * .3, w, w * 220 / 320); c.restore(); }
    for (let i = hearts.length; i--;) {
      const p = hearts[i], u = (ms - p.t) / 1400; if (u >= 1) { hearts.splice(i, 1); continue; }
      const s = W * p.s * Math.min(u * 6, 1), hx = p.x + Math.sin(u * 5 + p.r) * W * .02, hy = p.y - u * W * .24;
      c.globalAlpha = (1 - u) * .95; c.fillStyle = p.c; c.beginPath(); c.moveTo(hx, hy + s * .9); c.bezierCurveTo(hx - s * 1.5, hy - s * .1, hx - s * .7, hy - s, hx, hy - s * .25); c.bezierCurveTo(hx + s * .7, hy - s, hx + s * 1.5, hy - s * .1, hx, hy + s * .9); c.fill();
    }
    if (alpha < .02 && t.kind === 'none' && !hearts.length) { frame = 0; alpha = 0; c.clearRect(0, 0, full, innerHeight); return; } // nothing runs while the pointer is away
    frame = requestAnimationFrame(draw);
  }
  let shown = 'comb', over = false;
  t.move = (e, on) => {
    if (t.mode === 'none') { t.kind = 'none'; return document.body.classList.remove('toy'); }
    if (on) {
      const v = e.clientY / innerHeight; // a little slack, so the toy does not flicker at the border
      t.kind = shown = t.mode !== 'auto' ? t.mode : v < (shown === 'wand' && alpha > .1 ? .50 : .44) ? 'wand' : 'comb';
      seen = performance.now();
    }
    over = on;
    x = e.clientX; y = e.clientY; document.body.classList.toggle('toy', t.kind !== 'none');
    if (t.kind !== 'none' && !frame) { px = x; before = performance.now(); frame = requestAnimationFrame(draw); }
  };
  t.hide = () => { over = false; t.kind = 'none'; document.body.classList.remove('toy'); };
  t.love = () => { const n = performance.now(); if (n - lastHeart < 380) return; lastHeart = n; hearts.push({t: n, x: x + (Math.random() - .5) * petW() * .2, y: y - petW() * .06, s: .022 + Math.random() * .016, r: Math.random() * 6, c: pick(['#f7a8c0', '#d9b3ee', '#ffc9b5'])}); };
  pet.on('toy', m => { t.mode = m; t.hide(); });
  return t;
})();

// ---- mouse ----
const cv = document.createElement('canvas'); cv.width = 128; cv.height = 120;
const g = cv.getContext('2d', {willReadFrequently: true});
function onCat(e) {
  const x = Math.floor((e.clientX - innerWidth / 2) / innerHeight * 120 + 64), y = Math.floor(e.clientY / innerHeight * 120);
  if (x < 0 || y < 0 || x > 127 || y > 119) return false;
  const v = now && now.style.visibility === 'visible' ? now : rest, wide = v.className === 'wide';
  g.clearRect(0, 0, 128, 120); g.drawImage(v, wide ? 0 : 16, 0, wide ? 128 : 96, 120);
  return g.getImageData(x, y, 1, 1).data[3] > 150; // the soft floor shadow stays below this
}
let hit = null, down = null, stroke = 0, lastMove = null, petEnd, stroking = false;
const setHit = on => { if (on !== hit) { hit = on; pet.send('hit', on); } };
function petting(e, on) { // stroking her back and forth, without a button, makes her purr
  const t = e.timeStamp, d = lastMove ? t - lastMove.t : 1e4;
  stroke *= Math.exp(-d / 900);
  if (on && d < 300) stroke += Math.hypot(e.screenX - lastMove.x, e.screenY - lastMove.y) / petW(); // in cat widths; just passing over is about one
  lastMove = {t, x: e.screenX, y: e.screenY};
  if (stroke < 1.2) return;
  if (toy.kind === 'wand') { if (still() || reading()) { stroke = 0; play('bat'); } return; } // a lively wand gets swatted
  stroking = true; purr(true); toy.love(); if (!frozen && !napping && clips.enjoy) { if (still()) show('enjoy'); else if (reading() && !after) putDown('enjoy'); }
  clearTimeout(petEnd); petEnd = setTimeout(() => { stroke = 0; stroking = false; purr(false); }, 900);
}
let hideButton;
function showButton(on) { if (on) { clearTimeout(hideButton); hideButton = null; button.classList.add('show'); } else hideButton ||= setTimeout(() => { hideButton = null; button.classList.remove('show'); }, 700); }
function onButton(e) { const r = button.getBoundingClientRect(); return button.classList.contains('show') && e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom; }
addEventListener('mousemove', e => {
  if (!down && onButton(e)) { toy.hide(); showButton(true); return setHit(true); }
  if (!down) { const on = onCat(e); toy.move(e, on); petting(e, on); showButton(on); return setHit(on); }
  if (!down.moved && Math.hypot(e.screenX - down.x, e.screenY - down.y) > 4) { down.moved = true; document.body.classList.add('drag'); toy.hide(); purr(true, .6); } // being carried is nice
  if (down.moved) pet.send('drag-move');
});
addEventListener('mousedown', e => { if (e.button === 0 && !e.ctrlKey && !onButton(e) && onCat(e)) { down = {x: e.screenX, y: e.screenY, moved: false}; pet.send('drag-start'); } }); // Control+click opens the menu
function release() { if (!down) return false; const click = !down.moved; if (down.moved) purr(false); down = null; document.body.classList.remove('drag'); pet.send('drag-end'); return click; }
addEventListener('mouseup', () => { if (release()) play(toy.kind === 'wand' ? 'bat' : undefined, 'meow'); });
button.onclick = e => { if (e.target !== button) pet.send('timer', e.target.closest('#timer>span').id); };
document.documentElement.addEventListener('mouseleave', () => { toy.hide(); showButton(false); if (!down) setHit(false); }); // Windows sends no moves over empty pixels, only this
addEventListener('contextmenu', e => { e.preventDefault(); if (onCat(e)) { release(); pet.send('menu'); } });
rest.onload = () => setHit(false);
setTimeout(() => { if (!quiet) play('wave'); }, 1500);
schedule();
