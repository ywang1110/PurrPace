// Files are read by the preload and turned into blobs so the canvas hit test is allowed to read their pixels.
const blob = (name, type) => URL.createObjectURL(new Blob([pet.file(name)], {type}));
const pick = a => a[Math.floor(Math.random() * a.length)];
const rest = new Image(); rest.id = 'rest'; rest.src = blob('rest.png', 'image/png'); document.body.append(rest);

// ---- clips ----
// wave, lick and drink start and end in the rest pose. doze leads into the sleep loop; wake leads back to rest.
const clips = {};
for (const name of ['wave', 'lick']) {
  const v = document.createElement('video');
  v.muted = true; v.preload = 'auto'; v.loop = name === 'sleep'; v.src = blob(name + '.webm', 'video/webm');
  v.onended = () => { if (now === v) ended(name); };
  document.body.append(v); clips[name] = v;
}
let now = null, last = 'lick', timer, frozen = false, napping = false, freeze;
const asleep = () => now === clips.doze || now === clips.sleep;
const zzz = on => document.body.classList.toggle('zzz', on);
function schedule() { clearTimeout(timer); if (!frozen && !napping) timer = setTimeout(() => play(), 20000 + Math.random() * 25000); }
function hide(v) { v.style.visibility = 'hidden'; v.pause(); v.currentTime = 0; }
function stop() {
  clearTimeout(freeze); zzz(false);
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
  } else { stop(); if (napping) show('doze'); }
}
function wake() {
  if (!napping) return;
  napping = false; pet.send('woke');
  if (now === clips.sleep) { clearTimeout(freeze); zzz(false); show('wake'); } // while still dozing off, ended() turns to wake
}
function play(name = pick(['wave', 'lick'].filter(n => n !== last)), sound) {
  if (frozen) return;
  if (sound) say(sound);
  if (asleep()) return wake();
  if (now) return;
  last = name; show(name);
}
pet.onPlay(({name, sound}) => play(name, sound));
pet.on('nap', on => { if (!on) return wake(); if (napping || frozen || !clips.doze) return; napping = true; clearTimeout(timer); if (!now) show('doze'); });
pet.onSleep(on => { frozen = on; if (on) { napping = false; pet.send('woke'); } purr(false); stop(); }); // screen locked

// ---- sounds ----
const audio = new AudioContext(), master = audio.createGain(), sounds = {}, groups = {meow: [1, 2, 3, 4, 5, 6].map(i => 'meow' + i), chirp: ['chirp1', 'chirp2', 'chirp3'], call: ['call'], purr: ['purr']};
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
  lastMeow = n; const v = voice = source(n, 1, 1.08 + Math.random() * .14); // a little higher: a small kitten
  v.s.onended = () => { voice = null; rested(); };
}
function purr(on) {
  if (on && !purring && master.gain.value && sounds.purr) { purring = source('purr', 0, 1, true); purring.g.gain.linearRampToValueAtTime(.9, audio.currentTime + .5); }
  else if (!on && purring) {
    const p = purring; purring = null; p.g.gain.cancelScheduledValues(audio.currentTime); p.g.gain.setTargetAtTime(0, audio.currentTime, .25);
    p.s.stop(audio.currentTime + 1.2); p.s.onended = rested;
  }
}
pet.on('volume', v => { master.gain.value = v; if (!v) purr(false); });
audio.suspend();

// ---- mouse ----
const cv = document.createElement('canvas'); cv.width = 96; cv.height = 120;
const g = cv.getContext('2d', {willReadFrequently: true});
function onCat(e) {
  const x = Math.floor(e.clientX / innerWidth * 96), y = Math.floor(e.clientY / innerHeight * 120);
  if (x < 0 || y < 0 || x > 95 || y > 119) return false;
  g.clearRect(0, 0, 96, 120); g.drawImage(now && now.style.visibility === 'visible' ? now : rest, 0, 0, 96, 120);
  return g.getImageData(x, y, 1, 1).data[3] > 150; // the soft floor shadow stays below this
}
let hit = null, down = null, stroke = 0, lastMove = null, petEnd;
const setHit = on => { if (on !== hit) { hit = on; pet.send('hit', on); } };
function petting(e, on) { // stroking her back and forth, without a button, makes her purr
  const t = e.timeStamp, d = lastMove ? t - lastMove.t : 1e4;
  stroke *= Math.exp(-d / 900);
  if (on && d < 300) stroke += Math.hypot(e.screenX - lastMove.x, e.screenY - lastMove.y) / innerWidth; // in cat widths; just passing over is about one
  lastMove = {t, x: e.screenX, y: e.screenY};
  if (stroke > 1.2) { purr(true); clearTimeout(petEnd); petEnd = setTimeout(() => { stroke = 0; purr(false); }, 900); }
}
addEventListener('mousemove', e => {
  if (!down) { const on = onCat(e); petting(e, on); return setHit(on); }
  if (!down.moved && Math.hypot(e.screenX - down.x, e.screenY - down.y) > 4) { down.moved = true; document.body.classList.add('drag'); purr(false); say('chirp'); }
  if (down.moved) pet.send('drag-move');
});
addEventListener('mousedown', e => { if (e.button === 0 && !e.ctrlKey && onCat(e)) { down = {x: e.screenX, y: e.screenY, moved: false}; pet.send('drag-start'); } }); // Control+click opens the menu
function release() { if (!down) return false; const click = !down.moved; down = null; document.body.classList.remove('drag'); pet.send('drag-end'); return click; }
addEventListener('mouseup', () => { if (release()) play(undefined, 'meow'); });
addEventListener('mouseleave', () => { if (!down) setHit(false); });
addEventListener('contextmenu', e => { e.preventDefault(); if (onCat(e)) { release(); pet.send('menu'); } });
rest.onload = () => setHit(false);
setTimeout(() => play('wave'), 1500);
schedule();
