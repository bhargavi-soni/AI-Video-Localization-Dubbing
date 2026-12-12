import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from audio_intelligence.pipeline import analyze_audio

parser = argparse.ArgumentParser()
parser.add_argument("audio")
parser.add_argument("--output", default="audio_report.json")
args = parser.parse_args()
report = analyze_audio(args.audio)
Path(args.output).write_text(
    json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
)
print(f"Saved audio report to {args.output}")