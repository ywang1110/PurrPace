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
| `app/pet.*`, `app/bubble.html`, `app/panel.*` | The pet and its sounds, the speech bubble, the panel |
| `render/` | The Blender (Cycles) scene, written in Python, that renders the clips |

The pet is not drawn live. Each action is a short transparent video that starts and ends in the same pose (sleeping, reading and playing with the ball are made of three clips each that join up), which keeps CPU use low.

To render a clip again, install `render/requirements.txt` with Python 3.13 and run `bash render/render.sh lick`. A 4-second clip takes about 40 minutes on 4 CPU cores. The included clips also took face markings from a reference photo that is not in this repository, so a new render looks slightly different unless you pass your own with `REF=photo.png`, framed as `cat.py` expects.

The clips that lie down use a second body in `render/lying.py`, and `render/lying_join.py` joins them to the sitting pose. They are 640x600 instead of 480x600, with the same scale and the pet in the same place, so the window is a little wider than the pet. Fade `lie` with `python render/fade.py SRC DST 80`, `ball` without the last number; `up.webm` is `lie` backwards.

## Sounds

All recordings are released under CC0 and were softened and pitched for the app. They come from freesound.org ([peridactyloptrix](https://freesound.org/people/peridactyloptrix/sounds/214759/) and [philsapphire](https://freesound.org/people/philsapphire/sounds/256452/), through the [ESC-50](https://github.com/karolpiczak/ESC-50) collection) and from Joseph Sardin's [BigSoundBank](https://bigsoundbank.com/), through [spank-kitten-sounds](https://github.com/aurthur/spank-kitten-sounds). The purr is synthesised.
