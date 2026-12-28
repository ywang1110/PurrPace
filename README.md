# PurrPace

[中文说明](README.zh-CN.md)

A realistic 3D kitten that lives on your Mac desktop. Her name is Qiaoqiao (瞧瞧, "take a look"). She keeps you company, records how long you really use the computer, and reminds you to stand up and drink water.

![Qiaoqiao waving and licking her paw](docs/demo.gif)

## What she does

- **Plays with you.** Click her and she waves or licks her paw. Drag her anywhere; she remembers the spot. Clicks on the empty area around her go through to whatever is behind.
- **Sounds like a kitten.** Real recordings: a mew when you click, a chirp when you pick her up, a call with each reminder. Stroke her with the pointer and she purrs. Volume and mute are in her menu.
- **Records real time, not a fixed timer.** Pick a tag such as LeetCode or System Design. Time only counts while you use the mouse or keyboard, and stops after 3 minutes without input. Add or remove tags as you like.
- **Reminds you to stand** after 50 minutes of continuous use. Being away for 5 minutes counts as a break.
- **Reminds you to drink water** after every 60 minutes of use. You can change or turn off both reminders.
- **Shows your day**: time per tag, the last 7 days, and how often you stood up and drank.

<img src="docs/panel.png" width="320" alt="The Today panel with sample data">

The menus and the panel are in Chinese for now.

## Install

You need a Mac. It has been run on an Intel Mac with macOS 14. The installer also picks the Apple silicon build, but nobody has tested that yet.

```bash
git clone https://github.com/ywang1110/PurrPace.git
cd PurrPace
bash install.sh
open ~/Applications/瞧瞧.app
```

The script downloads Electron (about 125 MB) from its official GitHub release, checks its checksum, and builds the app in `~/Applications`. To update, run `git pull` and then `bash install.sh` again. Your records are kept.

She has no Dock icon. Right-click her, or click 🐱 in the menu bar, to choose a tag, open the panel, change her size and sound, or quit. The panel also has a "start at login" switch.

## Privacy

Everything stays on your Mac. The app makes no network requests and does not record what you type or which apps you use. It only asks macOS how many seconds have passed since the last input. Records are in `~/Library/Application Support/瞧瞧/time.json`.

## Uninstall

Quit her, then delete `~/Applications/瞧瞧.app` and `~/Library/Application Support/瞧瞧`.

## Development

```bash
npm install
npm start     # run without installing
npm test      # time tracking and reminder rules
```

| Path | What it is |
| --- | --- |
| `app/main.js` | Windows, menus, reminders, saving |
| `app/tracker.js` | Time and reminder rules, independent of Electron |
| `app/pet.*`, `app/bubble.html`, `app/panel.*` | The kitten, her speech bubble, the panel |
| `render/` | The Blender (Cycles) scene, written in Python, that renders her clips |

The kitten is not drawn live. Each action is a 4-second transparent video that starts and ends in the same pose, which keeps CPU use low. To render a clip again, install `render/requirements.txt` with Python 3.13 and run `bash render/render.sh lick`. It takes about 35 minutes on 4 CPU cores. The included clips also took face markings from a reference photo that is not in this repository, so a new render looks slightly different unless you pass your own with `REF=photo.png`; the photo has to be framed as `cat.py` expects.

## Ideas for later

More actions (sleeping, being petted, drinking), more pets that play together, and an English interface.

## Credits

The mews are recordings by Joseph Sardin from [BigSoundBank](https://bigsoundbank.com/), released under CC0, taken from [spank-kitten-sounds](https://github.com/aurthur/spank-kitten-sounds). The purr is synthesised.

## License

[MIT](LICENSE)
