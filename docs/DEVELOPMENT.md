# Development

```bash
npm install
npm start     # run without installing
npm test      # time tracking, reminder rules and languages
```

| Path | What it is |
| --- | --- |
| `app/main.js` | Windows, menus, reminders, saving |
| `app/tracker.js` | Time and reminder rules, independent of Electron |
| `app/pet.*`, `app/bubble.html`, `app/panel.*` | The pet and its sounds, the speech bubble, the panel |
| `app/clock.html` | The glass clock beside the pet. A full round of 25 pearls is the time until the stand reminder |
| `app/glass/` | The Mac's own glass material for that clock: the prebuilt files of [electron-liquid-glass](https://github.com/meridius-labs/electron-liquid-glass) 1.1.1 (MIT), unchanged. Liquid Glass from macOS 26, a blur before that; Windows gets a nearly solid face |
| `app/i18n.js` | Every text, in Chinese, English, Japanese and French. Add a block to add a language |
| `render/` | The Blender (Cycles) scene, written in Python, that renders the clips |

The pet is not drawn live. Each action is a short transparent video that starts and ends in the same pose (sleeping, reading and playing with the ball are made of three clips each that join up), which keeps CPU use low.

To render a clip again, install `render/requirements.txt` with Python 3.13 and run `bash render/render.sh lick`. A 4-second clip takes about 40 minutes on 4 CPU cores. The included clips also took face markings from a reference photo that is not in this repository, so a new render looks slightly different unless you pass your own with `REF=photo.png`, framed as `cat.py` expects.

The clips that lie down use a second body in `render/lying.py`, and `render/lying_join.py` joins them to the sitting pose. They are 640x600 instead of 480x600, with the same scale and the pet in the same place, so the window is a little wider than the pet. Fade `lie` with `python render/fade.py SRC DST 80`, `ball` without the last number; `up.webm` is `lie` backwards.

## Releasing

Raise `version` in `app/package.json` and push to `main`. That is all.

GitHub Actions (`.github/workflows/release.yml`) builds the installers for Intel Macs, Apple silicon and Windows, installs and starts each of them on that kind of machine, and publishes all three on the Releases page only if every one works. The download links in the README always point to the newest release.

The Mac app is signed ad hoc and the Windows installer is not signed, which is why both systems ask for confirmation the first time. `install.sh` still installs straight from a clone on a Mac.

## Sounds

All recordings are released under CC0 and were softened and pitched for the app. They come from freesound.org ([peridactyloptrix](https://freesound.org/people/peridactyloptrix/sounds/214759/) and [philsapphire](https://freesound.org/people/philsapphire/sounds/256452/), through the [ESC-50](https://github.com/karolpiczak/ESC-50) collection) and from Joseph Sardin's [BigSoundBank](https://bigsoundbank.com/), through [spank-kitten-sounds](https://github.com/aurthur/spank-kitten-sounds). The purr is synthesised.
