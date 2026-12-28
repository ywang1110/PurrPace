# PurrPace

[English](README.md)

一只住在 Mac 桌面上的真实感 3D 小猫，名字叫**瞧瞧**（“瞧一瞧”的瞧）。它陪着你，记录你真正用电脑的时间，也提醒你站起来、喝点水。

![瞧瞧招手和舔爪子](docs/demo.gif)

## 它会做什么

- **陪你玩**：点它一下，它会招手或舔爪子。按住可以拖到任何地方，它会记住位置。点它周围的空白处，会直接点到后面的窗口。
- **会发出小奶猫的声音**：用的是真实录音。点它会喵一声，拎起来会短短叫一下，提醒时会叫你。用鼠标来回摸它，它会打呼噜。音量和静音在菜单里。
- **记录真实时间，不是固定时长的番茄钟**：选一个标签，比如 LeetCode 或 System Design。只有你在用鼠标或键盘时才计时，3 分钟没有操作就停。标签可以自己增删。
- **提醒站立**：连续用电脑 50 分钟后提醒。离开 5 分钟就算休息过。
- **提醒喝水**：每用电脑 60 分钟提醒一次。两种提醒都可以改时间或关掉。
- **看看今天**：各标签的时间、最近 7 天、今天站了几次、喝了几次水。

<img src="docs/panel.png" width="320" alt="“今天”面板，图中是示例数据">

## 安装

需要一台 Mac。目前在 Intel 芯片、macOS 14 上运行过。安装脚本也会自动选择 Apple 芯片的版本，但还没有人测试过。

```bash
git clone https://github.com/ywang1110/PurrPace.git
cd PurrPace
bash install.sh
open ~/Applications/瞧瞧.app
```

脚本会从 Electron 的 GitHub 官方发布页下载约 125 MB，核对校验值，再把应用装到 `~/Applications`。更新时先 `git pull`，再运行一次 `bash install.sh`，你的记录会保留。

瞧瞧不在程序坞里显示。右键点它，或者点菜单栏的 🐱，可以选标签、打开面板、调大小、调声音或退出。面板里也可以打开“开机时自动启动”。

## 隐私

所有数据都留在你的 Mac 上。应用不联网，也不记录你输入了什么、用了哪些软件，只向系统询问距离上次操作过了多少秒。记录保存在 `~/Library/Application Support/瞧瞧/time.json`。

## 卸载

先退出瞧瞧，再删除 `~/Applications/瞧瞧.app` 和 `~/Library/Application Support/瞧瞧`。

## 开发

```bash
npm install
npm start     # 不安装，直接运行
npm test      # 测试计时和提醒规则
```

| 路径 | 内容 |
| --- | --- |
| `app/main.js` | 窗口、菜单、提醒、保存 |
| `app/tracker.js` | 计时和提醒规则，不依赖 Electron |
| `app/pet.*`、`app/bubble.html`、`app/panel.*` | 小猫、气泡、面板 |
| `render/` | 用 Python 写的 Blender（Cycles）场景，用来渲染动作 |

小猫不是实时绘制的。每个动作都是一段 4 秒的透明视频，开头和结尾姿势相同，所以很省 CPU。想重新渲染，用 Python 3.13 安装 `render/requirements.txt`，再运行 `bash render/render.sh lick`，4 核 CPU 大约要 35 分钟。仓库里的动画还参考了一张照片的脸部花纹，照片没有放进来，所以重新渲染的样子会略有不同。也可以用 `REF=照片.png` 传入自己的照片，构图需要符合 `cat.py` 里的位置。

## 以后想做

更多动作（睡觉、被摸、喝水）、多只宠物一起玩、英文界面。

## 致谢

喵叫声来自 [BigSoundBank](https://bigsoundbank.com/)，由 Joseph Sardin 录制，以 CC0 发布，取自 [spank-kitten-sounds](https://github.com/aurthur/spank-kitten-sounds)。呼噜声是合成的。

## 许可

[MIT](LICENSE)
