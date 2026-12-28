// Files are read by the preload and turned into blobs so the canvas hit test is allowed to read their pixels.
const blob = (name, type) => URL.createObjectURL(new Blob([pet.file(name)], {type}));
const rest = new Image(); rest.id = 'rest'; rest.src = blob('rest.png', 'image/png'); document.body.append(rest);
const clips = {};
for (const name of ['wave', 'lick']) {
  const v = document.createElement('video');
  v.muted = true; v.preload = 'auto'; v.src = blob(name + '.webm', 'video/webm');
  v.onended = () => stop();
  document.body.append(v); clips[name] = v;
}
let now = null, last = 'lick', timer, asleep = false;
function schedule() { clearTimeout(timer); if (!asleep) timer = setTimeout(() => play(), 20000 + Math.random() * 25000); }
function stop() {
  if (now) { const v = now; now = null; rest.style.visibility = 'visible'; v.style.visibility = 'hidden'; v.pause(); v.currentTime = 0; }
  schedule();
}
function play(name = last === 'wave' ? 'lick' : 'wave') { // every clip starts and ends in the rest pose
  if (now || asleep) return;
  clearTimeout(timer); last = name;
  const v = now = clips[name];
  v.requestVideoFrameCallback(() => { if (now === v) { v.style.visibility = 'visible'; rest.style.visibility = 'hidden'; } });
  v.play().catch(stop);
}
pet.onPlay(play);
pet.onSleep(on => { asleep = on; stop(); });

const cv = document.createElement('canvas'); cv.width = 96; cv.height = 120;
const g = cv.getContext('2d', {willReadFrequently: true});
function onCat(e) {
  const x = Math.floor(e.clientX / innerWidth * 96), y = Math.floor(e.clientY / innerHeight * 120);
  if (x < 0 || y < 0 || x > 95 || y > 119) return false;
  g.clearRect(0, 0, 96, 120); g.drawImage(now && now.style.visibility === 'visible' ? now : rest, 0, 0, 96, 120);
  return g.getImageData(x, y, 1, 1).data[3] > 150; // the soft floor shadow stays below this
}
let hit = null, down = null;
const setHit = on => { if (on !== hit) { hit = on; pet.send('hit', on); } };
addEventListener('mousemove', e => {
  if (!down) return setHit(onCat(e));
  if (!down.moved && Math.hypot(e.screenX - down.x, e.screenY - down.y) > 4) { down.moved = true; document.body.classList.add('drag'); }
  if (down.moved) pet.send('drag-move');
});
addEventListener('mousedown', e => { if (e.button === 0 && onCat(e)) { down = {x: e.screenX, y: e.screenY, moved: false}; pet.send('drag-start'); } });
addEventListener('mouseup', () => { if (!down) return; const m = down.moved; down = null; document.body.classList.remove('drag'); pet.send('drag-end'); if (!m) play(); });
addEventListener('mouseleave', () => { if (!down) setHit(false); });
addEventListener('contextmenu', e => { e.preventDefault(); if (onCat(e)) pet.send('menu'); });
rest.onload = () => setHit(false);
setTimeout(() => play('wave'), 1500);
schedule();
