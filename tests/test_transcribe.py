
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from pipeline.transcribe import _transcribe_chunk, transcribe_audio


class TestTranscription(unittest.TestCase):

    def test_missing_audio_file(self):
        with self.assertRaises(FileNotFoundError):
            transcribe_audio("this_file_does_not_exist.wav")

    def test_transcribe_chunk_formats_segments_and_offsets(self):
        fake_response = SimpleNamespace(
            segments=[
                SimpleNamespace(
                    start=1.5,
                    end=3.0,
                    text=" Hello there. ",
                ),
                SimpleNamespace(
                    start=4.0,
                    end=5.5,
                    text="How are you?",
                ),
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
            suffix=".wav", delete=False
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

        self.assertEqual(segments[0], {
            "id": 0,
            "start": 301.5,
            "end": 303.0,
            "text": "Hello there.",
            "speaker": "SPEAKER_1",
        })

        self.assertEqual(segments[1]["start"], 304.0)
        self.assertEqual(segments[1]["end"], 305.5)

    @patch("pipeline.transcribe._transcribe_chunk")
    @patch("pipeline.transcribe.split_audio")
    @patch("pipeline.transcribe.get_duration")
    @patch("pipeline.transcribe.Groq")
    @patch.dict(os.environ, {"GROQ_API_KEY": "test-key"})
    def test_long_audio_uses_chunks_and_sequential_ids(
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
                "speaker": "SPEAKER_1",
            }]

        mock_transcribe.side_effect = fake_transcription

        with tempfile.NamedTemporaryFile(
            suffix=".wav", delete=False
        ) as audio:
            audio_path = audio.name

        try:
            segments = transcribe_audio(audio_path)
        finally:
            os.unlink(audio_path)

        self.assertEqual(len(segments), 3)
        self.assertEqual([s["id"] for s in segments], [0, 1, 2])
        self.assertEqual(
            [s["start"] for s in segments],
            [1.0, 301.0, 601.0],
        )
        self.assertEqual(
            [call.args[2] for call in mock_transcribe.call_args_list],
            [0, 300, 600],
        )


if __name__ == "__main__":
    unittest.main()
