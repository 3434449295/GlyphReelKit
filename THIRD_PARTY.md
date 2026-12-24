# Dependency and media notes / 第三方说明

The MIT grant covers original project code and templates only. This source archive excludes runtime binaries, model weights, fonts, sample voices and installed packages. End users install dependencies separately. The lock file records package versions and integrity hashes, not a license grant.

- [Popost](https://github.com/PopostAI/popost) 4.6.34 — Popost License (Apache 2.0 with additional terms). Installed separately via npm, invoked as a local analysis CLI. Check upstream terms before distribution or hosted use.
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — Python package for public references. Use only media you may access and analyse. Keep analysis frames private.
- [HyperFrames](https://github.com/heygen-com/hyperframes) 0.10.69 — Apache-2.0 per package metadata.
- [GSAP](https://gsap.com/standard-license/) 3.15.1 — Standard "no charge" license, not MIT. The scene generator copies the installed JS into the **local** scene for rendering. Review the license before distributing editable scenes, bundling dependencies or offering a hosted editing tool.
- [FFmpeg](https://ffmpeg.org/legal.html) — licensing depends on build options. The [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) wheel supplies a binary; @ffprobe-installer/win32-x64 5.1.0 declares GPL-3.0. Do not infer the binary license from its wrapper. A binary distribution requires a separate compliance review.
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [Whisper Small conversion](https://huggingface.co/Systran/faster-whisper-small) — see the respective license and model card. [OpenCC Python](https://pypi.org/project/opencc-python-reimplemented/) converts traditional Chinese.
- Optional [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS), [Base model](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base) and local HachiMic accelerator are not redistributed. Check model and voice rights separately. Use only authorized voices. Do not assume an output license also permits redistributing reference audio or selling an impersonation service.
- Microsoft YaHei is a system font; no fonts embedded in the archive. The demo contains only original text and motion graphics, no audio.

源码包只授予本项目原创代码与模板的 MIT 许可。安装目录、生成的场景、参考声音和模型不要直接打包发布。应用商店分发、托管商业服务、音色授权是不同事项。
