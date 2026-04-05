import logging
import re
import shutil
import tempfile
from pathlib import Path
from typing import Optional, Tuple

from youtube_transcript_api import (
    YouTubeTranscriptApi,
    YouTubeTranscriptApiException,
    NoTranscriptFound,
    TranscriptsDisabled,
)

logger = logging.getLogger(__name__)

# Priority list for caption languages (API tries in order; then any available track).
PREFERRED_LANGS = [
    "en",
    "en-US",
    "en-GB",
    "en-IN",
    "hi",
    "es",
    "fr",
    "de",
    "pt",
    "pt-BR",
    "ja",
    "ko",
    "zh",
    "zh-Hans",
    "zh-Hant",
    "it",
    "ru",
    "ar",
    "nl",
    "pl",
    "tr",
    "vi",
    "th",
    "id",
    "ms",
    "fil",
    "uk",
    "cs",
    "sv",
    "da",
    "fi",
    "no",
    "ro",
    "he",
    "el",
    "hu",
    "bg",
    "hr",
    "sk",
    "sl",
]


def get_video_id(url: str) -> str:
    """Extract the 11-character video ID from a YouTube URL or accept a bare ID."""
    raw = url.strip()
    if not raw:
        raise ValueError("Empty URL.")

    # Bare video ID
    if re.fullmatch(r"[a-zA-Z0-9_-]{11}", raw):
        return raw

    patterns = [
        r"(?:v=|/v/|vi/|/embed/|/shorts/|/live/|youtu\.be/)([a-zA-Z0-9_-]{11})",
        r"[?&]v=([a-zA-Z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, raw)
        if match:
            return match.group(1)

    raise ValueError(
        "Could not parse a YouTube video ID from this link. "
        "Use a standard watch URL, youtu.be link, Shorts, or paste the 11-character video ID."
    )


def _text_from_fetched(ft) -> str:
    return " ".join(s.text.strip() for s in ft if s.text).strip()


def _try_youtube_captions(video_id: str) -> Optional[str]:
    api = YouTubeTranscriptApi()
    try:
        tlist = api.list(video_id)
    except TranscriptsDisabled:
        logger.info("No caption tracks for video %s (transcripts disabled).", video_id)
        return None
    except YouTubeTranscriptApiException as e:
        logger.info("Could not list transcripts for %s: %s", video_id, e)
        return None

    transcript = None
    try:
        transcript = tlist.find_transcript(PREFERRED_LANGS)
    except NoTranscriptFound:
        try:
            transcript = next(iter(tlist))
        except StopIteration:
            return None

    try:
        ft = transcript.fetch()
        text = _text_from_fetched(ft)
        return text or None
    except YouTubeTranscriptApiException as e:
        logger.warning("Failed to fetch caption lines for %s: %s", video_id, e)
        return None


def _transcribe_audio_with_whisper(
    video_id: str, model_size: str, device: str
) -> str:
    import yt_dlp
    from faster_whisper import WhisperModel

    out_dir = Path(tempfile.mkdtemp(prefix="ytrag_audio_"))
    out_template = str(out_dir / "audio.%(ext)s")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": out_template,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 60,
    }
    watch_url = f"https://www.youtube.com/watch?v={video_id}"

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([watch_url])
    except Exception as e:
        shutil.rmtree(out_dir, ignore_errors=True)
        raise RuntimeError(
            f"Could not download audio (is the video public and available?). {e}"
        ) from e

    audio_files = sorted(out_dir.glob("audio.*"))
    if not audio_files:
        shutil.rmtree(out_dir, ignore_errors=True)
        raise RuntimeError("Download finished but no audio file was produced.")

    audio_path = str(audio_files[0])
    try:
        compute_type = "int8" if device == "cpu" else "float16"
        model = WhisperModel(model_size, device=device, compute_type=compute_type)
        segments, _info = model.transcribe(audio_path, beam_size=5)
        parts = [seg.text.strip() for seg in segments if seg.text]
        return " ".join(parts).strip()
    finally:
        shutil.rmtree(out_dir, ignore_errors=True)


def extract_transcript(url: str) -> Tuple[str, str]:
    """
    Returns (text, source) where source is 'youtube_captions' or 'speech_recognition'.
    """
    from config import settings

    video_id = get_video_id(url)

    text = _try_youtube_captions(video_id)
    if text:
        return text, "youtube_captions"

    if not settings.USE_AUDIO_TRANSCRIPTION:
        raise ValueError(
            "This video has no usable captions. Enable USE_AUDIO_TRANSCRIPTION or "
            "choose a video with captions."
        )

    logger.info(
        "No captions from YouTube; transcribing audio with Whisper "
        "(model=%s, first run may download weights)...",
        settings.WHISPER_MODEL,
    )
    text = _transcribe_audio_with_whisper(
        video_id,
        settings.WHISPER_MODEL,
        settings.WHISPER_DEVICE,
    )
    if not text:
        raise ValueError(
            "Speech recognition produced no text. The video may be silent, too long, "
            "or ffmpeg may be missing (install ffmpeg and ensure it is on PATH)."
        )
    return text, "speech_recognition"
