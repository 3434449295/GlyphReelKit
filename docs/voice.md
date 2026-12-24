# 可选配音 / Optional voice worker

Use existing audio for the shortest path. This optional adapter targets an existing NVIDIA CUDA + Qwen3-TTS Base setup, not the default CPU caption environment. No voice samples are included. Use a speaker's recording only with permission.

已有 Qwen 环境可直接设置下方变量。新建时先安装与显卡匹配的 [PyTorch CUDA](https://pytorch.org/get-started/locally/) 和 [SoX](https://sourceforge.net/projects/sox/files/sox/)。以下为 Windows PowerShell，使用 Python 3.12。首次下载需联网；硬件不同请替换 torch 安装命令。

~~~powershell
python -m venv .venv-voice
$env:REEL_TTS_PYTHON = (Resolve-Path .\.venv-voice\Scripts\python.exe).Path
& $env:REEL_TTS_PYTHON -m pip install torch==2.10.0 torchaudio==2.10.0 --index-url https://download.pytorch.org/whl/cu128
& $env:REEL_TTS_PYTHON -m pip install qwen-tts==0.1.1 soundfile
& $env:REEL_TTS_PYTHON -c "from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen3-TTS-12Hz-0.6B-Base',local_dir='models/qwen-base')"
$env:REEL_QWEN = (Resolve-Path .\models\qwen-base).Path
~~~

可选：仅当已有可信且与该 API 兼容的 HachiMic 安装时，将 REEL_HACHIMIC 指向包含 studio/cuda_predictor.py 的源码根目录。未设置就直接用 Qwen。变量仅本次终端有效。

在 private 下放入自有或获授权的 ref.wav 和逐字对应的 ref.txt（UTF-8）。台词一行一句，每行最多 30 字。输出目录不可已存在。

~~~powershell
.\reel.cmd voice examples\script.txt --ref private\ref.wav -o output\speech
.\reel.cmd make output\speech\voice.wav --srt output\speech\script.srt --motion -o output\film
~~~

每句单独保存 WAV；合并时留 150 ms 气口，SRT 按实际片段时长生成。传入 SRT 时句内按字均分；希望跟人口播节奏时，省略 --srt 走识别并校对。动效渲染前用 loudnorm 处理人声。发布前试听漏字、英文缩写、人声稳定性，并按音色许可标注合成配音。

The voice worker outputs sentence WAVs, voice.wav and script.srt. Omitting --srt on the second command trades exact script spelling for ASR word timing. Listen for truncation and pronunciation errors.
