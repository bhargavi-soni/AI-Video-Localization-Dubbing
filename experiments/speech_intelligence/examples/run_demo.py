import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from speech_intelligence.pipeline import analyze_audio

parser = argparse.ArgumentParser()
parser.add_argument("audio", help="Path to a WAV/MP3 audio file")
parser.add_argument("--output", default="speech_analysis.json")
parser.add_argument("--model", default=None)
args = parser.parse_args()

report = analyze_audio(args.audio, model_id=args.model)
Path(args.output).write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(f"Saved {len(report['segments'])} turns to {args.output}")