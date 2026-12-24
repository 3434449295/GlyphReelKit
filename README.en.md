# GlyphReelKit · 字映

Turn speech into editable Simplified Chinese captions, or an SRT into a kinetic typography film. Local CLI and Windows drag-and-drop. No agent host or paid API required.

[中文](README.md) · [Silent demo](docs/demo.mp4) · [Voice setup](docs/voice.md) · [Agent skill](skills/glyph-reel/SKILL.md)

[![Animated typography on warm paper](docs/cover.jpg)](docs/demo.mp4)

## Start without a model

Windows x64, Python 3.11/3.12, Node.js 22.19+ with npm, Edge or Chrome and Microsoft YaHei. Run from a writable checkout in PowerShell. The first installation needs network access.

~~~powershell
.\install.cmd --skip-model
.\reel.cmd doctor
.\reel.cmd demo -o output\hello
.\reel.cmd make --srt examples\demo.srt --theme mint --motion -o output\mint
~~~

Open motion.mp4. The ink layout features a spinning record; mint uses centered type. Both render 1080p30. Decorative bars are not a waveform. Use a fresh output directory per run.

## Captions

Run **.\reel.cmd fetch** once for Whisper Small (about 485 MB). Double-clicking install.cmd instead installs dependencies and downloads the model in one pass. Transcription uses local CPU int8. Drop one file on **Drop.cmd** for SRT, ASS, timing.json and, for videos, a captioned MP4 next to the input. Avoid re-burning existing captions.

~~~powershell
.\reel.cmd make private\clip.mp4 --hint "字映" -o output\draft
.\reel.cmd make private\clip.mp4 --srt output\draft\subtitles.srt --burn -o output\final
.\reel.cmd make private\voice.wav --motion -o output\film
~~~

Edit the UTF-8 SRT next to timing.json. Drop the original media and SRT together to skip recognition. Unchanged cue boundaries and character counts preserve timing; changed lines use even spacing. ASR reports words, not forced character alignment. Check names, punctuation and line breaks. Use non-overlapping numbered cues separated by blank lines. Aim for 6–14 characters per animated line, maximum 30.

**--burn** keeps the picture. **--motion** replaces it with kinetic type and normalizes the first audio track. **--project** writes a local editable HyperFrames scene without rendering. Optional Qwen voice generation requires a separate CUDA environment, an authorized WAV and transcript. No voice samples are shipped.

Override paths with REEL_WHISPER (model directory), REEL_BROWSER and REEL_FFMPEG (executables). Run **python -X utf8 -m unittest discover -s tests -v** for model-free tests. [MIT](LICENSE) for original code and templates only. See [third-party terms](THIRD_PARTY.md) before redistribution.

## ViMax Classic

Run `.\reel.cmd vimax examples\storyboard.json --motion -o output\preview` or pass a Classic project folder. Reads tagged [Speaker] name: text and [Narration] lines in audio_desc, skipping sound effects. Review shots.json, script.txt, SRT, ASS and timing.json. Clip lengths come from shots/{idx}/video.mp4 or --shot-seconds (default 3); within-shot timing is approximate. --burn needs all clips and final_video.mp4 within 250 ms of their combined length. No ViMax installation or generation service is needed. Run python bundle.py to replace GlyphReelKit-source.zip after verification.
