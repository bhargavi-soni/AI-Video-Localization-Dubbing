
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from pipeline.transcribe import (
    _deduplicate_segments,
    _transcribe_chunk,
    transcribe_audio,
)


class TestTranscription(unittest.TestCase):

    def test_missing_audio_file(self):
        with self.assertRaises(FileNotFoundError):
            transcribe_audio("this_file_does_not_exist.wav")

    def test_transcribe_chunk_formats_segments_and_offsets(self):
        fake_response = SimpleNamespace(
            segments=[
                SimpleNamespace(start=1.5, end=3.0, text=" Hello there. "),
                SimpleNamespace(start=4.0, end=5.5, text="How are you?"),
            ]
        )

        fake_client = SimpleNamespace(
            audio=SimpleNamespace(
                transcriptions=SimpleNamespace(
                    create=lambda **kwargs: fake_response
                )
            )
        )

        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False,
        ) as audio:
            audio_path = audio.name

        try:
            segments = _transcribe_chunk(
                fake_client,
                audio_path,
                offset_sec=300,
            )
        finally:
            os.unlink(audio_path)

        self.assertEqual(len(segments), 2)

        self.assertEqual(
            segments[0],
            {
                "id": 0,
                "start": 301.5,
                "end": 303.0,
                "text": "Hello there.",
            },
        )

        self.assertEqual(
            segments[1],
            {
                "id": 1,
                "start": 304.0,
                "end": 305.5,
                "text": "How are you?",
            },
        )

        for segment in segments:
            self.assertNotIn("speaker", segment)
            self.assertNotIn("speaker_id", segment)

    @patch("pipeline.transcribe._transcribe_chunk")
    @patch("pipeline.transcribe.split_audio")
    @patch("pipeline.transcribe.get_duration")
    @patch("pipeline.transcribe.Groq")
    @patch.dict(os.environ, {"GROQ_API_KEY": "test-key"})
    def test_long_audio_uses_overlapping_chunks_and_sequential_ids(
        self,
        mock_groq,
        mock_duration,
        mock_split,
        mock_transcribe,
    ):
        mock_duration.return_value = 620

        def create_fake_chunk(source, start, duration, output):
            with open(output, "wb") as file:
                file.write(b"fake audio")
            return output

        mock_split.side_effect = create_fake_chunk

        def fake_transcription(client, path, offset, language):
            return [{
                "id": 0,
                "start": float(offset) + 1,
                "end": float(offset) + 2,
                "text": f"Chunk at {offset}",
            }]

        mock_transcribe.side_effect = fake_transcription

        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False,
        ) as audio:
            audio_path = audio.name

        try:
            segments = transcribe_audio(audio_path)
        finally:
            os.unlink(audio_path)

        self.assertEqual(
            [segment["id"] for segment in segments],
            [0, 1, 2],
        )

        self.assertEqual(
            [segment["start"] for segment in segments],
            [1.0, 299.0, 597.0],
        )

        self.assertEqual(
            [call.args[2] for call in mock_transcribe.call_args_list],
            [0, 298, 596],
        )

        self.assertEqual(
            [call.args[1] for call in mock_split.call_args_list],
            [0, 298, 596],
        )

        self.assertEqual(
            [call.args[2] for call in mock_split.call_args_list],
            [300, 300, 24],
        )

        for segment in segments:
            self.assertNotIn("speaker", segment)
            self.assertNotIn("speaker_id", segment)

    def test_deduplicates_same_speech_in_overlapping_window(self):
        segments = [
            {
                "id": 0,
                "start": 298.8,
                "end": 300.0,
                "text": "We need to leave now.",
            },
            {
                "id": 1,
                "start": 299.0,
                "end": 300.2,
                "text": "We need to leave now.",
            },
        ]

        result = _deduplicate_segments(segments)

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["text"],
            "We need to leave now.",
        )

    def test_does_not_remove_genuine_repeated_dialogue_outside_overlap(self):
        segments = [
            {
                "id": 0,
                "start": 10.0,
                "end": 11.0,
                "text": "Stop!",
            },
            {
                "id": 1,
                "start": 20.0,
                "end": 21.0,
                "text": "Stop!",
            },
        ]

        self.assertEqual(
            len(_deduplicate_segments(segments)),
            2,
        )

    def test_rejects_invalid_segment_timestamps(self):
        fake_response = SimpleNamespace(
            segments=[
                SimpleNamespace(
                    start=4.0,
                    end=2.0,
                    text="Broken timing",
                )
            ]
        )

        fake_client = SimpleNamespace(
            audio=SimpleNamespace(
                transcriptions=SimpleNamespace(
                    create=lambda **kwargs: fake_response
                )
            )
        )

        with tempfile.NamedTemporaryFile(suffix=".wav") as audio:
            with self.assertRaises(RuntimeError):
                _transcribe_chunk(
                    fake_client,
                    audio.name,
                    offset_sec=0,
                )

    def test_passes_requested_language_to_groq(self):
        captured = {}

        fake_response = SimpleNamespace(
            segments=[
                SimpleNamespace(
                    start=0.0,
                    end=1.0,
                    text="Hola",
                )
            ]
        )

        def create(**kwargs):
            captured.update(kwargs)
            return fake_response

        fake_client = SimpleNamespace(
            audio=SimpleNamespace(
                transcriptions=SimpleNamespace(
                    create=create,
                )
            )
        )

        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False,
        ) as audio:
            audio_path = audio.name

        try:
            _transcribe_chunk(
                fake_client,
                audio_path,
                0,
                language="es",
            )
        finally:
            os.unlink(audio_path)

        self.assertEqual(captured["language"], "es")


if __name__ == "__main__":
    unittest.main()
