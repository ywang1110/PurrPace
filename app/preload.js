const {contextBridge, ipcRenderer} = require('electron');
const fs = require('fs'), path = require('path');
contextBridge.exposeInMainWorld('pet', {
  file: name => new Uint8Array(fs.readFileSync(path.join(__dirname, ...name.split('/').map(p => path.basename(p))))),
  has: name => fs.existsSync(path.join(__dirname, path.basename(name))),
  send: (ch, v) => { if (['hit', 'drag-start', 'drag-move', 'drag-end', 'menu', 'answer', 'edit', 'woke', 'timer'].includes(ch)) ipcRenderer.send(ch, v); },
  onPlay: f => ipcRenderer.on('play', (_, n) => f(n)),
  on: (ch, f) => { if (['say', 'place', 'data', 'nap', 'volume', 'toy', 'focus', 'timer'].includes(ch)) ipcRenderer.on(ch, (_, v) => f(v)); },
  onSleep: f => ipcRenderer.on('sleep', (_, v) => f(v)),
});
