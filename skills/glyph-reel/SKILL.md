---
name: glyph-reel
description: 用独立 GlyphReelKit 在 Windows 本地制作简体中文字幕、逐字高亮、配音和动态文字短片。Use for local captions and kinetic type.
---

在用户指定的 GlyphReelKit 项目根目录操作。若不在根目录，使用 reel.cmd 的绝对路径；请勿猜测安装位置。素材始终本地处理。运行 .\reel.cmd doctor，确认需要的依赖；不要自行上传素材或安装付费服务。

1. 先区分任务：保留画面加字幕用 make --burn；全新横屏动效用 make --motion；只导出字幕用 make；只做可编辑场景用 make --project。每次使用新的输出目录。已有硬字幕不要再压一层。
2. 无口播时先写简体中文短句，一行一句，建议 6–14 字。仅在用户明确选择本地 Qwen 配音并提供有权使用的参考 WAV 及同名 TXT 时使用 voice。否则用已有口播或直接用 SRT 做无声样片。
3. .\reel.cmd make "素材" --hint "专名" -o output\draft。对照原稿校对 subtitles.srt，保留同目录 timing.json。词内按字均分，不宣称强制对齐。
4. .\reel.cmd make "原素材" --srt output\draft\subtitles.srt --burn -o output\final。制作动效改用 --motion --theme mint；不传媒体时必须提供 SRT。
5. 用 FFmpeg 完整解码，抽查片头、中段、片尾的断行、高亮、音画同步。交付 MP4、SRT 和 ASS，保留源工程；区分通过的实测与未验证环节。不要发布模型、音色、个人路径或用户工程。

6. ViMax Classic：执行 .\reel.cmd vimax "项目目录或 storyboard.json" -o output\board，核对 shots.json 的估时镜头和未提取台词，保留静默。--motion 做文字预览，--burn 只用于镜头齐全且按原顺序拼接的 final_video.mp4。镜内时间是估算，不替代语音识别。

## 从创意到分镜

先用一句话写清受众、冲突和结尾，再给每镜一个明确的动作。按 examples/storyboard.json 写 Classic 分镜，idx 从 0 连续递增，只有末镜 is_last 为真。用同一份角色表核对姓名、衣着、道具和镜头方向；下一镜开场应承接上一镜结束时的状态。在 visual_desc 中用 <角色名>，在 audio_desc 中用 [Speaker] 姓名: 台词、[Narration] 旁白或 [Sound Effect] 音效。核对 shots.json 的 speakers 与台词，尤其是没有提取到对白的镜头。先用文字预演确认节奏，不把预演当作生成剧情视频，不自动调用付费服务。
