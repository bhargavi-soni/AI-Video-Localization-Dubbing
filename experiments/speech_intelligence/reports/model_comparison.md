# Speech model comparison

| Model/version | Language | Speakers | Clip length | Runtime | Observed issues |
|---|---|---:|---:|---:|---|
| pyannote/speaker-diarization-3.1 | English | 2 | 30s | N/A | DLL blocked by Application Control policy |

## Known limitations
- pandas DLL blocked by Application Control policy on this machine
- Real inference could not be tested
- Model access granted on Hugging Face successfully
- HF_TOKEN set successfully
- All 3 contract tests passed
- torchcodec not installed correctly