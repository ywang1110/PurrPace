# Development

Tested on an Intel Mac with macOS 14. `install.sh` also downloads the Apple silicon build of Electron on those Macs; that path has not been tested.

```bash
npm install
npm start     # run without installing
npm test      # time tracking and reminder rules
```

| Path | What it is |
| --- | --- |
| `app/main.js` | Windows, menus, reminders, saving |
| `app/tracker.js` | Time and reminder rules, independent of Electron |
| `app/pet.*`, `app/bubble.html`, `app/panel.*` | The kitten and her sounds, her speech bubble, the panel |
| `render/` | The Blender (Cycles) scene, written in Python, that renders her clips |

The kitten is not drawn live. Each action is a short transparent video that starts and ends in the same pose, which keeps CPU use low.

To render a clip again, install `render/requirements.txt` with Python 3.13 and run `bash render/render.sh lick`. It takes about 40 minutes on 4 CPU cores. The included clips also took face markings from a reference photo that is not in this repository, so a new render looks slightly different unless you pass your own with `REF=photo.png`, framed as `cat.py` expects.

## Sounds

The mews are recordings by Joseph Sardin from [BigSoundBank](https://bigsoundbank.com/), released under CC0, taken from [spank-kitten-sounds](https://github.com/aurthur/spank-kitten-sounds). The purr is synthesised.
