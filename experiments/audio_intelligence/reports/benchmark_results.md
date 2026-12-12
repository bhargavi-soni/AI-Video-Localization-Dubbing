# Audio Intelligence Benchmark Results

## Submitted sample measurements

The following measurements were supplied with the original PR. They are retained as reference results, not claimed as a fresh independent rerun of the revised code.

| File | Duration | Sample rate | Channels | Peak | RMS | Clipping | Estimated silence |
|---|---:|---:|---:|---:|---:|---|---:|
| sample.wav | 1.000 s | 16,000 Hz | 1 | 0.200012 | 0.14142 | No | 0% |
| dubbed_track.wav | 8.432 s | 44,100 Hz | 1 | 0.492126 | 0.076758 | No | 48.52% |

## Interpretation and limitations

- These are basic signal-level measurements, not a full intelligibility, naturalness or perceptual-quality evaluation.
- Silence is estimated from 50 ms frames using a fixed RMS threshold. Results depend on the threshold and recording conditions.
- The original submission did not run a configured emotion model; no emotion result is claimed.
- The original submission did not run Demucs; no source-separation result is claimed.
- The revised validation suite adds synthetic tests. A real recording and optional model runs still need separate manual evaluation.

## Conclusion

The module provides basic signal diagnostics and optional adapters for emotion-classification experiments, vocal/accompaniment separation and TTS smoke benchmarking. Those optional capabilities must be installed and evaluated separately before any production integration.
