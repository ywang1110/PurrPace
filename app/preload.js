const {contextBridge, ipcRenderer} = require('electron');
const fs = require('fs'), path = require('path'), i18n = require('./i18n.js');
let lang = (process.argv.find(a => a.startsWith('--purr-lang=')) || '=en').split('=')[1];
const translate = () => { // data-t, data-placeholder and data-label name the text of an element
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : lang;
  for (const [k, set] of [['t', (e, v) => { e.textContent = v; }], ['placeholder', (e, v) => { e.placeholder = v; }], ['label', (e, v) => e.setAttribute('aria-label', v)]])
    for (const e of document.querySelectorAll(`[data-${k}]`)) set(e, i18n.say(lang, e.dataset[k]));
};
const glass = (process.argv.find(a => a.startsWith('--purr-glass=')) || '=').split('=')[1]; // what the panel or the bubble is made of
addEventListener('DOMContentLoaded', () => { document.documentElement.dataset.glass = glass; translate(); });
let onLang = () => {};
ipcRenderer.on('lang', (_, l) => { lang = l; translate(); onLang(); }); // changed in the menu or the panel, while the page is open
contextBridge.exposeInMainWorld('pet', {
  lang: () => lang, languages: i18n.NAMES, onLang: f => { onLang = f; }, t: (key, ...args) => i18n.say(lang, key, ...args),
  file: name => new Uint8Array(fs.readFileSync(path.join(__dirname, ...name.split('/').map(p => path.basename(p))))),
  has: name => fs.existsSync(path.join(__dirname, path.basename(name))),
  send: (ch, v) => { if (['hit', 'drag-start', 'drag-move', 'drag-end', 'menu', 'answer', 'edit', 'woke', 'timer', 'fit', 'shape'].includes(ch)) ipcRenderer.send(ch, v); },
  onPlay: f => ipcRenderer.on('play', (_, n) => f(n)),
  on: (ch, f) => { if (['say', 'place', 'data', 'nap', 'volume', 'toy', 'focus', 'timer', 'clock'].includes(ch)) ipcRenderer.on(ch, (_, v) => f(v)); },
  onSleep: f => ipcRenderer.on('sleep', (_, v) => f(v)),
});
