from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import uuid
import wave
from pathlib import Path
from typing import Final

import numpy as np
from numpy.typing import NDArray
from scipy.io import wavfile


class FFmpegNotAvailableError(RuntimeError):
    """Raised when FFmpeg cannot be found."""


class FFmpegCommandError(RuntimeError):
    """Raised when an FFmpeg command fails."""


class FFmpegNoAudioStreamError(FFmpegCommandError):
    """Raised when the input media has no usable audio stream."""


AudioArray = NDArray[np.float32]
PCM_SCALE: Final[float] = 32768.0
PCM_BLOCK_FRAMES: Final[int] = 262_144


def ensure_ffmpeg_available() -> None:
    if shutil.which("ffmpeg") is None:
        message = "FFmpeg no esta disponible en el sistema. Instala ffmpeg y vuelve a intentarlo."
        raise FFmpegNotAvailableError(message)


def build_output_path(input_path: Path, output_dir: Path, output_format: str) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    suffix = f".{output_format.lower()}"
    base_name = f"{input_path.stem}__processed"
    candidate = output_dir / f"{base_name}{suffix}"

    if candidate.resolve() != input_path.resolve() and not candidate.exists():
        return candidate

    index = 1
    while True:
        alternative = output_dir / f"{base_name}_{index:02d}{suffix}"
        if alternative.resolve() != input_path.resolve() and not alternative.exists():
            return alternative
        index += 1


def create_runtime_directory(base_dir: Path) -> Path:
    if getattr(sys, "frozen", False):
        runtime_root = Path(tempfile.gettempdir()) / "video-processing" / "runtime"
    else:
        runtime_root = base_dir / ".tmp" / "runtime"
    runtime_root.mkdir(parents=True, exist_ok=True)
    job_dir = runtime_root / uuid.uuid4().hex
    job_dir.mkdir(parents=True, exist_ok=True)
    return job_dir


def remove_runtime_directory(runtime_dir: Path) -> None:
    shutil.rmtree(runtime_dir, ignore_errors=True)


def _run_ffmpeg(command: list[str]) -> None:
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        stderr = completed.stderr.strip() or "FFmpeg ha fallado sin mensaje detallado."
        raise FFmpegCommandError(stderr)


def _looks_like_missing_audio_stream(error_message: str) -> bool:
    normalized_message = error_message.lower()
    patterns = (
        "does not contain any stream",
        "matches no streams",
        "stream map",
        "audio stream",
        "without any stream",
    )
    return any(pattern in normalized_message for pattern in patterns)


def decode_audio_file(
    input_path: Path,
    sample_rate: int,
    runtime_dir: Path,
    missing_audio_message: str | None = None,
) -> tuple[AudioArray, int]:
    decoded_path = runtime_dir / "decoded.wav"
    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
        "-vn",
        "-ar",
        str(sample_rate),
        "-acodec",
        "pcm_s16le",
        str(decoded_path),
    ]
    try:
        _run_ffmpeg(command)
    except FFmpegCommandError as exc:
        if _looks_like_missing_audio_stream(str(exc)):
            message = (
                missing_audio_message
                or "El archivo no contiene una pista de audio utilizable para el modo 1."
            )
            raise FFmpegNoAudioStreamError(message) from exc
        raise
    detected_sample_rate, pcm = wavfile.read(decoded_path, mmap=True)
    if pcm.dtype.kind != "i" or pcm.dtype.itemsize != 2:
        raise FFmpegCommandError("FFmpeg no genero audio PCM de 16 bits.")
    audio = np.asarray(pcm, dtype=np.float32)
    audio *= np.float32(1.0 / PCM_SCALE)
    return audio, int(detected_sample_rate)


def _write_pcm16(path: Path, audio: AudioArray, sample_rate: int) -> None:
    """Write PCM16 with bounded temporary memory and the previous quantization rule."""
    channels = 1 if audio.ndim == 1 else audio.shape[1]
    with wave.open(str(path), "wb") as output:
        output.setnchannels(channels)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        for start in range(0, len(audio), PCM_BLOCK_FRAMES):
            block = np.clip(audio[start : start + PCM_BLOCK_FRAMES], -1.0, 1.0)
            block[np.isnan(block)] = -1.0
            # libsndfile rounded to signed 32-bit precision before discarding
            # the lower 16 bits. Keep that rule, including negative values.
            block *= np.float32(2**31)
            np.rint(block, out=block)
            block *= np.float32(2**-16)
            np.floor(block, out=block)
            np.clip(block, -32768, 32767, out=block)
            output.writeframesraw(block.astype("<i2").tobytes())


def encode_audio_file(
    audio: AudioArray,
    sample_rate: int,
    output_path: Path,
    runtime_dir: Path,
) -> Path:
    intermediate_path = runtime_dir / "processed.wav"
    _write_pcm16(intermediate_path, audio, sample_rate)

    if output_path.suffix.lower() == ".mp3":
        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(intermediate_path),
            "-codec:a",
            "libmp3lame",
            "-q:a",
            "2",
            str(output_path),
        ]
    else:
        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(intermediate_path),
            "-acodec",
            "pcm_s16le",
            str(output_path),
        ]

    _run_ffmpeg(command)
    return output_path
