"""Optional worker, launched in a separate Qwen3-TTS Python environment."""
import os
from pathlib import Path
import sys


def main(script, reference, output):
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    if not os.environ.get('REEL_QWEN'):
        raise ValueError('Set REEL_QWEN to a local Qwen3-TTS Base model directory')
    base = Path(os.environ['REEL_QWEN']).resolve(strict=True)
    ref = Path(reference).resolve(strict=True)
    transcript = ref.with_suffix('.txt').read_text('utf-8-sig').strip()
    lines = [s.strip() for s in Path(script).read_text('utf-8-sig').splitlines() if s.strip()]
    if not transcript or not lines or max(map(len, lines)) > 30:
        raise ValueError('Provide reference transcript and 1–30 characters per script line')
    out = Path(output).resolve()
    if out.exists():
        raise FileExistsError(out)

    import numpy as np
    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel

    if not torch.cuda.is_available():
        raise RuntimeError('Voice worker requires CUDA; use existing audio with reel make instead')
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    engine = Qwen3TTSModel.from_pretrained(
        str(base), device_map='cuda', dtype=dtype, attn_implementation='sdpa',
        local_files_only=True, use_safetensors=True)
    if os.getenv('REEL_HACHIMIC'):
        sys.path.insert(0, str(Path(os.environ['REEL_HACHIMIC']).resolve(strict=True)))
        from studio.cuda_predictor import enable
        enable(torch, engine)

    sound, rate = sf.read(ref, dtype='float32', always_2d=True)
    prompt = engine.create_voice_clone_prompt(ref_audio=(sound.mean(axis=1), rate),
                                              ref_text=transcript)
    out.mkdir(parents=True)
    parts, cues = [], []
    samples = 0
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from reel.subtitles import stamp
    for i, line in enumerate(lines, 1):
        wavs, sr = engine.generate_voice_clone(
            text=line, language='Chinese', voice_clone_prompt=prompt,
            non_streaming_mode=True, max_new_tokens=320)
        audio = np.asarray(wavs[0]).reshape(-1)
        if i > 1 and sr != previous:
            raise ValueError('Sample rate changed between clips')
        if not audio.size or not np.isfinite(audio).all() or np.max(abs(audio)) < .001:
            raise ValueError(f'Invalid audio at line {i}')
        previous = sr
        start = round(samples*1000/sr)
        samples += audio.size
        end = round(samples*1000/sr)
        cues.append(f'{i}\n{stamp(start)} --> {stamp(end)}\n{line}\n')
        sf.write(out/f'{i:03}.wav', audio, sr)
        parts.append(audio)
        if i < len(lines):
            gap = np.zeros(round(.15*sr), dtype=np.float32)
            parts.append(gap)
            samples += len(gap)
    sf.write(out/'voice.wav', np.concatenate(parts), sr)
    (out/'script.srt').write_text('\n'.join(cues), 'utf-8-sig')
    print(out)


if __name__ == '__main__':
    main(*sys.argv[1:])
