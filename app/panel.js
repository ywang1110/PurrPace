const $ = i => document.getElementById(i), edit = (what, value) => pet.send('edit', {what, value});
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const dur = s => { const m = Math.floor(s / 60), h = Math.floor(m / 60); return pet.t('dur', h, m % 60); };
const clock = s => { const h = Math.floor(s / 3600), p = n => String(n).padStart(2, '0'), m = Math.floor(s / 60) % 60; return (h ? `${h}:${p(m)}` : p(m)) + ':' + p(Math.floor(s) % 60); };
let data, editing = false, sig = '', logged = '';
const hm = ms => { const d = new Date(ms); return `${d.getHours()}:${String(d.getMinutes()).padStart(2, '0')}`; };
function draw() {
  const {today, tag, next, settings, week, seg, log, held} = data;
  $('sum').textContent = clock(seg ? seg.sec : today.tagged);
  $('sub').textContent = seg ? pet.t('subRunning', tag, held, clock(today.tagged)) : pet.t('subIdle', dur(today.total));
  const s = JSON.stringify([tag, held, next, settings.tags, editing]); // leave the buttons alone while only numbers change
  if (s !== sig) {
    sig = s; $('tags').classList.toggle('edit', editing); $('add').hidden = !editing && settings.tags.length > 0; $('ed').textContent = pet.t(editing ? 'done' : 'editTags');
    $('chips').replaceChildren(...settings.tags.map(n => { const b = el('button', editing ? '' : n === tag ? 'on' : !tag && n === next ? 'pick' : '', n); b.setAttribute('aria-pressed', n === (tag || next)); b.onclick = () => editing ? edit('removeTag', n) : edit(tag ? 'start' : 'next', n); return b; }));
    $('go').className = tag ? '' : 'on'; $('go').textContent = tag ? `■ ${pet.t('endTag', tag)}` : `▶ ${pet.t('start', next || '')}`; $('go').disabled = !tag && !next;
    $('hold').hidden = !tag; $('hold').className = held ? 'on' : ''; $('hold').textContent = held ? '▶ ' + pet.t('resume') : '⏸︎ ' + pet.t('pause');
  }
  if (document.activeElement !== $('pet')) $('pet').value = data.name;
  const l = JSON.stringify(log);
  if (l !== logged) { logged = l; $('past').hidden = !log.length; $('log').replaceChildren(...[...log].reverse().map(s => { const d = el('div', 'num'); d.append(el('span', 'soft', `${hm(s.start)}–${hm(s.end)}`), el('span', '', s.tag), el('b', '', clock(s.sec))); return d; })); }
  const rows = Object.entries(today.tags).filter(r => r[1] >= 60).sort((a, b) => b[1] - a[1]), max = Math.max(1, ...rows.map(r => r[1]));
  $('bars').replaceChildren(...(rows.length ? rows.map(([n, v]) => { const d = el('div', 'bar'), i = el('i'), b = el('b'); b.style.width = v / max * 100 + '%'; i.append(b); d.append(el('span', '', n), el('span', 'num', dur(v)), i); return d; }) : [el('div', 'soft', pet.t('empty', data.name))]));
  const wm = Math.max(1, ...week.map(d => d.tagged));
  $('week').replaceChildren(...week.map((d, i) => { const c = el('div', i === 6 ? 'now' : ''), h = el('div', 'c'), b = el('b'); b.style.height = d.tagged / wm * 100 + '%'; h.append(b); c.title = dur(d.tagged); const t = new Date(d.day + 'T12:00'); c.append(el('div', 'num', d.tagged < 60 ? '–' : (d.tagged / 3600).toLocaleString(pet.lang(), {minimumFractionDigits: 1, maximumFractionDigits: 1}) + 'h'), h, el('div', 'soft', i === 6 ? pet.t('today') : t.toLocaleDateString(pet.lang(), {weekday: 'short'}))); return c; }));
  for (const k of ['stand', 'water']) { $(k).checked = settings[k].on; if (document.activeElement !== $(k + 'm')) $(k + 'm').value = settings[k].min; }
  $('sc').textContent = pet.t('times', today.stand); $('wc').textContent = pet.t('times', today.water); $('login').checked = data.login;
  if (document.activeElement !== $('lang')) $('lang').value = data.lang;
}
const languages = () => { $('lang').replaceChildren(...Object.entries({auto: pet.t('langAuto'), ...pet.languages}).map(([v, n]) => { const o = el('option', '', n); o.value = v; return o; })); if (data) $('lang').value = data.lang; };
languages(); pet.onLang(() => { sig = ''; languages(); if (data) draw(); });
$('lang').onchange = () => { edit('lang', $('lang').value); $('lang').blur(); };
pet.on('data', d => { data = d; draw(); });
$('ed').onclick = () => { editing = !editing; draw(); };
$('add').onsubmit = e => { e.preventDefault(); if ($('name').value.trim()) edit('addTag', $('name').value); $('name').value = ''; };
for (const k of ['stand', 'water']) for (const i of [k, k + 'm']) $(i).onchange = () => edit('reminder', {kind: k, on: $(k).checked, min: $(k + 'm').value});
$('hold').onclick = () => edit('hold', !data.held);
$('go').onclick = () => data.tag ? edit('end') : edit('start', data.next);
$('drink').onclick = () => edit('drink'); $('login').onchange = () => edit('login', $('login').checked);
$('pet').onchange = () => edit('name', $('pet').value);
$('pet').onkeydown = e => { if (e.key === 'Enter' && !e.isComposing) $('pet').blur(); };
pet.on('focus', () => { $('pet').focus(); $('pet').select(); });
