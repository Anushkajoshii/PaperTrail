import io
import json

import httpx
import pytest

from papertrail.config import Settings
from papertrail.models import Language
from papertrail.tools.transcribe import (
    AwsTranscriber,
    GroqWhisperTranscriber,
    TranscriptionError,
    get_transcriber,
    media_format_for,
    parse_subtitles,
    parse_transcribe_output,
    transcript_from_text_file,
)

SRT = """1
00:00:01,000 --> 00:00:04,500
Namaste doston,

2
00:00:04,500 --> 00:00:09,000
<i>is stock ne</i> pichle saal 300% return diya.
"""

VTT = """WEBVTT

NOTE made by hand

00:01.000 --> 00:03.000
Nifty hit 26,000 today.

00:01:03.250 --> 00:01:05.000 align:start
Buy before Monday.
"""


def test_parse_srt():
    segs = parse_subtitles(SRT)
    assert [(s.start_seconds, s.end_seconds) for s in segs] == [(1.0, 4.5), (4.5, 9.0)]
    assert segs[1].text == "is stock ne pichle saal 300% return diya."  # tags removed


def test_parse_vtt_with_header_notes_and_settings():
    segs = parse_subtitles(VTT)
    assert [s.text for s in segs] == ["Nifty hit 26,000 today.", "Buy before Monday."]
    assert segs[1].start_seconds == pytest.approx(63.25)


def test_text_file_transcripts():
    t = transcript_from_text_file("clip.srt", SRT)
    assert t.source == "subtitle_file" and t.language is Language.HINGLISH
    assert t.text.startswith("Namaste doston")
    plain = transcript_from_text_file("post.TXT", "  Nifty is at 24,000.  ")
    assert plain.text == "Nifty is at 24,000." and plain.segments == []
    with pytest.raises(TranscriptionError, match="Unsupported"):
        transcript_from_text_file("deck.pdf", "x")
    with pytest.raises(TranscriptionError, match="No captions"):
        transcript_from_text_file("empty.vtt", "WEBVTT\n")


def test_media_format():
    assert media_format_for("uploads/abc/Clip.MP4") == "mp4"
    with pytest.raises(TranscriptionError, match="Supported"):
        media_format_for("uploads/x.mov")


TRANSCRIBE_JSON = {
    "results": {
        "language_code": "hi-IN",
        "transcripts": [{"transcript": "यह शेयर बढ़ेगा। अभी खरीदें।"}],
        "audio_segments": [
            {"transcript": "यह शेयर बढ़ेगा।", "start_time": "0.5", "end_time": "2.1"},
            {"transcript": "अभी खरीदें।", "start_time": "2.1", "end_time": "3.0"},
        ],
    }
}


def test_parse_transcribe_output_with_audio_segments():
    t = parse_transcribe_output(TRANSCRIBE_JSON)
    assert t.language is Language.HINDI and t.detected_language_code == "hi-IN"
    assert [s.start_seconds for s in t.segments] == [0.5, 2.1]


def test_parse_transcribe_output_from_items():
    data = {
        "results": {
            "transcripts": [{"transcript": "Buy now. Target 500"}],
            "items": [
                {
                    "type": "pronunciation",
                    "start_time": "0.0",
                    "end_time": "0.3",
                    "alternatives": [{"content": "Buy"}],
                },
                {
                    "type": "pronunciation",
                    "start_time": "0.3",
                    "end_time": "0.6",
                    "alternatives": [{"content": "now"}],
                },
                {"type": "punctuation", "alternatives": [{"content": "."}]},
                {
                    "type": "pronunciation",
                    "start_time": "1.0",
                    "end_time": "1.4",
                    "alternatives": [{"content": "Target"}],
                },
                {
                    "type": "pronunciation",
                    "start_time": "1.4",
                    "end_time": "1.9",
                    "alternatives": [{"content": "500"}],
                },
            ],
        }
    }
    segs = parse_transcribe_output(data).segments
    assert [(s.text, s.start_seconds) for s in segs] == [("Buy now.", 0.0), ("Target 500", 1.0)]


class FakeTranscribe:
    def __init__(self, statuses):
        self.statuses = list(statuses)
        self.started = None

    def start_transcription_job(self, **kwargs):
        self.started = kwargs

    def get_transcription_job(self, TranscriptionJobName):
        status = self.statuses.pop(0)
        job = {"TranscriptionJobStatus": status}
        if status == "FAILED":
            job["FailureReason"] = "bad audio"
        return {"TranscriptionJob": job}


class FakeS3:
    def __init__(self):
        self.requested = None

    def get_object(self, Bucket, Key):
        self.requested = (Bucket, Key)
        return {"Body": io.BytesIO(json.dumps(TRANSCRIBE_JSON).encode())}


def test_aws_transcriber_happy_path():
    tr, s3 = FakeTranscribe(["IN_PROGRESS", "IN_PROGRESS", "COMPLETED"]), FakeS3()
    sleeps = []
    t = AwsTranscriber(tr, s3, "pt-media", poll_seconds=2, sleep=sleeps.append).transcribe(
        "uploads/1/clip.mp4"
    )
    assert t.language is Language.HINDI and sleeps == [2, 2]
    req = tr.started
    assert req["Media"]["MediaFileUri"] == "s3://pt-media/uploads/1/clip.mp4"
    assert req["IdentifyLanguage"] is True and req["LanguageOptions"] == ["en-IN", "hi-IN"]
    assert {"Key": "project", "Value": "papertrail"} in req["Tags"]
    assert s3.requested == ("pt-media", f"transcripts/{req['TranscriptionJobName']}.json")


def test_aws_transcriber_failure_and_timeout():
    with pytest.raises(TranscriptionError, match="bad audio"):
        AwsTranscriber(FakeTranscribe(["FAILED"]), FakeS3(), "b", sleep=lambda s: None).wait("j")
    slow = AwsTranscriber(
        FakeTranscribe(["IN_PROGRESS"] * 5),
        FakeS3(),
        "b",
        poll_seconds=1,
        timeout_seconds=2,
        sleep=lambda s: None,
    )
    with pytest.raises(TranscriptionError, match="did not finish"):
        slow.wait("j")


def test_transcriber_without_bucket_explains_local_alternative():
    with pytest.raises(TranscriptionError, match=r"\.srt/\.vtt/\.txt"):
        AwsTranscriber.from_settings(Settings(_env_file=None))


# --- Groq Whisper --------------------------------------------------------------------------


def _whisper(handler):
    return GroqWhisperTranscriber(
        httpx.Client(transport=httpx.MockTransport(handler)),
        "https://api.groq.com/openai/v1",
        read_bytes=lambda key: b"audio-bytes",
    )


def test_groq_whisper_returns_text_segments_and_language():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["body"] = request.content
        return httpx.Response(
            200,
            json={
                "language": "hindi",
                "text": " Tata Motors ka target 1500 hai, March tak pakka jayega. ",
                "segments": [
                    {"start": 0.0, "end": 2.5, "text": " Tata Motors ka target 1500 hai,"},
                    {"start": 2.5, "end": 4.0, "text": " March tak pakka jayega."},
                ],
            },
        )

    t = _whisper(handler).transcribe("uploads/abc.m4a")
    assert seen["url"].endswith("/audio/transcriptions")
    assert b"whisper-large-v3" in seen["body"] and b"audio-bytes" in seen["body"]
    assert t.text == "Tata Motors ka target 1500 hai, March tak pakka jayega."
    assert [s.end_seconds for s in t.segments] == [2.5, 4.0]
    assert t.source == "groq_whisper" and t.detected_language_code == "hindi"


def test_groq_whisper_errors_are_clear():
    with pytest.raises(TranscriptionError, match="Groq HTTP 429"):
        _whisper(lambda r: httpx.Response(429)).transcribe("uploads/abc.mp3")
    with pytest.raises(TranscriptionError, match="No speech"):
        _whisper(lambda r: httpx.Response(200, json={"text": "  "})).transcribe("uploads/a.mp3")
    with pytest.raises(TranscriptionError, match="Unsupported"):
        _whisper(lambda r: httpx.Response(200)).transcribe("uploads/a.exe")


def test_transcriber_choice():
    groq = Settings(_env_file=None, groq_api_key="gsk_test_not_real", media_bucket="b")
    assert isinstance(get_transcriber(groq, lambda k: b""), GroqWhisperTranscriber)
    aws_only = Settings(_env_file=None, media_bucket="b", aws_region="ap-southeast-2")
    assert isinstance(get_transcriber(aws_only, None), AwsTranscriber)
    assert get_transcriber(Settings(_env_file=None), None) is None
