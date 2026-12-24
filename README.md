# 字映 · GlyphReelKit

**给一段口播加跟读字幕，或把一份 SRT 变成动画短片。** 在 Windows 本地运行，可拖放，也可由 AI 助手调用。无需安装 DSH 或绑定模型服务商。

[English](README.en.md) · [7 秒无声样片](docs/demo.mp4) · [可选配音](docs/voice.md) · [Agent Skill](skills/glyph-reel/SKILL.md) · [第三方说明](THIRD_PARTY.md)

[![浅色唱片模板，文字随时间逐字点亮](docs/cover.jpg)](docs/demo.mp4)

## 视频链接 + 一句想法

告诉助手「参考这个链接，做一条关于春天的短片」。按 [Skill](skills/glyph-reel/SKILL.md) 先看开场和分镜，再写原创短稿、套用参考节奏与配色、输出横屏或竖屏动效、字幕及可编辑工程。默认无声，不复用原声和画面。可用 --art 指定逐句原创插图（01.jpg、02.png 等）。

独立命令不调用编剧模型，短主题用固定句式展开，分句文案直接上屏；也可加 --script 指定 UTF-8 文案：

~~~powershell
.\reel.cmd remix "https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4" "春天没看日历，第一朵花开了，它就来了"
~~~

默认写入 output 下的新目录。支持 yt-dlp 可读的公开视频（最多下载 200 MiB）或本地视频，取前 60 秒静音画面交给 Popost 本地拆片。不登录、不付费解析；平台限制时改传本地视频。分析目录含参考帧，不要公开。旧版本请先运行 install.cmd --skip-model 更新依赖。

**同一条参考片，改稿不必重新下载。** 首次用 --analyze-only 只拆片，再把分析目录作为输入。第二步可离线重复，每次换一个新输出目录：

~~~powershell
.\reel.cmd remix "https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4" "春天" --analyze-only -o output\spring-ref
.\reel.cmd remix output\spring-ref "春天" --script examples\script.txt -o output\spring-film
~~~

分析目录里的 reference.json 记录画幅、镜头时长和配色。成片目录里的 story.json 记录实际切句时间；为保证可读性，切句不一定逐帧复刻原片。交付 motion.mp4、subtitles.srt 和 follow.ass，不要把分析目录一起发出。

## 先做一支片

准备 **Windows x64、Python 3.11/3.12、Node.js 22.19+（含 npm）、Edge 或 Chrome、微软雅黑**。把源码解压到可写目录，打开 PowerShell。首次安装需联网；仅试用样片无需下载语音模型。

~~~powershell
.\install.cmd --skip-model
.\reel.cmd demo -o output\hello
~~~

打开 output\hello\motion.mp4。把 examples\demo.srt 复制一份，改成自己的句子，再试试另一套排版：

~~~powershell
.\reel.cmd make --srt examples\demo.srt --theme mint --motion -o output\mint
~~~

默认 **ink** 是暖白唱片和左对齐文字，**mint** 是深绿底居中文字。两者都以 1920×1080、30 fps 输出，装饰条不是音频分析图。每次用全新的输出目录，程序不会覆盖旧工程。

## 给原片加字幕

双击 **install.cmd** 会创建独立 .venv、安装 npm 依赖并下载 Whisper Small（约 485 MB）。已用 --skip-model 安装则只需执行一次 **.\reel.cmd fetch**。模型准备好后，转写和渲染不需要云端 API。

把一个素材拖到 **Drop.cmd**。旁边会新建带时间戳的文件夹。视频自动压字幕；音频只生成字幕文件。已有硬字幕的片子请用命令行，去掉 --burn。

| 文件 | 用途 |
|---|---|
| subtitles.srt | UTF-8 简体字幕，用记事本改字 |
| timing.json | 毫秒时间轴，与 SRT 放在一起 |
| follow.ass | 逐字变色字幕，可外挂 |
| captioned.mp4 | --burn：保留原画面并压制字幕 |
| scene/index.html | --project 或 --motion：可编辑 HyperFrames 场景 |
| motion.mp4 | --motion：取原片人声，重新制作横屏文字动画，不保留原画面 |

~~~powershell
.\reel.cmd make private\clip.mp4 --hint "字映，动态字幕。" -o output\draft
# 校对 draft 中的 SRT，然后执行：
.\reel.cmd make private\clip.mp4 --srt output\draft\subtitles.srt --burn -o output\final
~~~

也可以将**原片与改好的 SRT 一起拖入**，跳过识别。字幕请用标准编号、毫秒时间码、空行分段，无重叠。相同起止和字数复用时间轴，否则句内按字均分。语音识别按词计时，多字词内部是估算，不是逐音素对齐。注意同音字、专业词、标点和断句，动效建议每句 6–14 字，上限 30 字。

## 从文案做成片

1. 写分镜和台词，可让助手参考 [Skill](skills/glyph-reel/SKILL.md)，也可直接修改 [示例台词](examples/script.txt)。工具本身不内置大模型编剧服务。
2. 使用已有口播，或按 [配音指南](docs/voice.md) 单独配置 NVIDIA CUDA + Qwen3-TTS Base；HachiMic 加速可选。主安装不含配音模型。
3. 执行以下命令。仅要生成场景时将 --motion 换成 --project。场景内包含本地配音副本与 GSAP，不要直接公开整个工程。

~~~powershell
.\reel.cmd make private\voice.wav --motion --theme mint -o output\story
~~~

## 维护与排错

- **.\reel.cmd doctor**：检查 renderReady 和 Whisper 状态。HyperFrames 内置 whisper.cpp、Kokoro、Docker 不是本项目必需项。字幕 CPU int8，不要求显卡。
- 可通过环境变量 **REEL_BROWSER**、**REEL_FFMPEG** 指定可执行文件，**REEL_WHISPER** 指向本地 CTranslate2 模型文件夹。默认用 imageio-ffmpeg、npm ffprobe 和 models/whisper-small。
- Windows 路径带空格请加双引号。首次安装下载慢，可用已验证的 pip/npm 缓存。只使用可信来源。若输出目录已有部分文件，换目录重试。
- 单测：**python -X utf8 -m unittest discover -s tests -v**。纯字幕逻辑无需安装模型。发布前对两种排版、横竖屏、中文路径和整片解码做人工复核。
- [MIT](LICENSE) 仅覆盖原创代码和模板，依赖与素材按各自许可。发布请使用源码清单，不要上传整个安装目录。

## 导入 ViMax Classic 分镜

无需安装 ViMax。指定 [分镜样例](examples/storyboard.json) 或含 storyboard.json 的项目目录：

~~~powershell
.\reel.cmd vimax examples\storyboard.json --shot-seconds 3 --motion -o output\board-preview
.\reel.cmd vimax private\ViMaxProject --burn -o output\captioned
~~~

按数组顺序读取 [ViMax 分镜](https://github.com/HKUDS/ViMax/blob/46b5b9e406e0e1aeb8d3bc31797ed9a4e333b779/interfaces/shot_description.py)。只提取 audio_desc 中的显式台词，如 `[Speaker] 林：你好`、`[Narration] 天亮了`、`[旁白] 天亮了`。无对白镜头保留时长。自由描述不自动猜词，请对照 shots.json 校对 script.txt 与 SRT。另输出逐字 ASS、timing.json。--project 仅生成可编辑场景。

优先测量 shots/{idx}/video.mp4；缺片时默认每镜 3 秒。镜内按字数分时，不是语音对齐。--burn 要求所有镜头及 final_video.mp4 齐全，总时长偏差不超过 250 毫秒。已剪辑重排的影片请改用 make 识别。纯分镜动效不生成音频或原场景画面。

维护：在原目录更新，用 python bundle.py 校验并替换唯一的 GlyphReelKit-source.zip。用户输出目录不会被覆盖。
