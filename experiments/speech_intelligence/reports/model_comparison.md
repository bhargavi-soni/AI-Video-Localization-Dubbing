# Speech model comparison

## Current status

| Model/version | Intended test | Real inference completed | Result |
|---|---|---:|---|
| pyannote/speaker-diarization-3.1 | English, 2 speakers, 30-second sample | No | Blocked by local Windows Application Control / dependency loading |

## Known limitations

- The local machine blocked a required dependency DLL, so real model inference was not completed.
- Hugging Face model access was granted, but access approval alone does not verify that inference works.
- The three original contract tests verified only output validation and overlap grouping; they did not verify model inference.
- The demo produced zero turns. This is **not** evidence of successful diarization and must be retested using a known speech sample on a compatible runtime.
- The updated adapter defaults to `pyannote/speaker-diarization-community-1` and supports both current `DiarizeOutput` and legacy `Annotation` return types.
