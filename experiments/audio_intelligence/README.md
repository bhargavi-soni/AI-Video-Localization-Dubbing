# DubFlow Audio Intelligence Experiments

This folder is an **isolated research module**. It is not imported by the production pipeline.

## Install

From this directory, use a dedicated virtual environment.

Core signal analysis and tests:

```powershell
python -m pip install -r requirements-core.txt
python -m pytest validation -v
```

Optional emotion-classification adapter:

```powershell
python -m pip install -r requirements-emotion.txt
$env:AUDIO_EMOTION_MODEL = "your-reviewed-audio-classification-checkpoint"
python examples/run_analysis.py path\to\audio.wav
```

Choose and evaluate the checkpoint deliberately. The adapter returns the labels supplied by that checkpoint; it does not guarantee a universal emotion taxonomy or reliable emotion inference.

Optional vocal/accompaniment separation:

```powershell
python -m pip install -r requirements-separation.txt
```

Then call `separate_vocals(path)` from Python. Demucs may download model weights on first use and can be resource-intensive. It separates vocals from accompaniment; it does not promise dialogue-only extraction or perfect music/SFX separation.

## TTS smoke benchmark

Install the optional providers separately:

```powershell
python -m pip install edge-tts gTTS
```

Call `benchmark_tts(text, language)`. The current Edge TTS mapping covers only en, es, hi, fr and de. Other language codes are reported as skipped for Edge TTS rather than silently treated as supported. gTTS availability depends on its own supported language list and network access.

The benchmark measures generation time and saves sample files. It does **not** measure naturalness, pronunciation, emotion, speaker consistency or translation quality. Listen to samples and score them separately.

## Limitations and safety

- Quality metrics are basic signal indicators, not a complete intelligibility or perceptual-quality score.
- Silence is estimated using 50 ms frames and a fixed RMS threshold; adjust for the recording domain.
- Emotion outputs are model-specific predictions and require human listening and validation.
- Vocal separation is imperfect and may leave music or effects in either stem.
- Do not use private recordings or clone voices without appropriate permission and consent.
- Do not connect this module to production until it has separate integration tests and an explicit interface review.
