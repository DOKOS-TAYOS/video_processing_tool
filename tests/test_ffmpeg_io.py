from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

from video_processing.ffmpeg_io import (
    PCM_BLOCK_FRAMES,
    FFmpegCommandError,
    FFmpegNoAudioStreamError,
    decode_audio_file,
    encode_audio_file,
)


def test_decode_audio_file_reports_missing_audio_stream_clearly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    input_path = tmp_path / "input.mp4"
    input_path.write_bytes(b"video")
    runtime_dir = tmp_path / "runtime"
    runtime_dir.mkdir()

    monkeypatch.setattr(
        "video_processing.ffmpeg_io._run_ffmpeg",
        lambda command: (_ for _ in ()).throw(
            FFmpegCommandError("Output file #0 does not contain any stream")
        ),
    )

    with pytest.raises(FFmpegNoAudioStreamError) as exc_info:
        decode_audio_file(input_path=input_path, sample_rate=48000, runtime_dir=runtime_dir)

    assert str(exc_info.value) == (
        "El archivo no contiene una pista de audio utilizable para el modo 1."
    )


@pytest.mark.parametrize("channels", [1, 2])
def test_decode_pcm16_exact_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, channels: int
) -> None:
    pcm = np.array([-32768, -1, 0, 1, 32767], dtype=np.int16)
    if channels == 2:
        pcm = np.column_stack((pcm, pcm[::-1]))
    wavfile.write(tmp_path / "decoded.wav", 48000, pcm)
    monkeypatch.setattr("video_processing.ffmpeg_io._run_ffmpeg", lambda command: None)

    audio, rate = decode_audio_file(tmp_path / "input.wav", 48000, tmp_path)

    assert rate == 48000
    assert type(audio) is np.ndarray
    assert audio.dtype == np.float32
    np.testing.assert_array_equal(audio, pcm.astype(np.float32) / 32768)


@pytest.mark.parametrize("channels", [1, 2])
def test_encode_pcm16_preserves_quantization_and_block_boundaries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, channels: int
) -> None:
    samples = np.array(
        [
            -2,
            -1,
            -0.5,
            -1 / 65536,
            0,
            1 / 65536,
            0.5,
            1,
            2,
            np.nextafter(np.float32(42 / 32768), np.float32(0)),
            np.nextafter(np.float32(-100 / 32768), np.float32(-1)),
            np.nan,
            np.inf,
            -np.inf,
        ],
        dtype=np.float32,
    )
    expected = np.array(
        [-32768, -32768, -16384, -1, 0, 0, 16384, 32767, 32767, 42, -100, -32768, 32767, -32768],
        dtype=np.int16,
    )
    frames = PCM_BLOCK_FRAMES + 17
    audio = np.resize(samples, frames)
    pcm = np.resize(expected, frames)
    if channels == 2:
        audio = np.column_stack((audio, audio[::-1]))
        pcm = np.column_stack((pcm, pcm[::-1]))
    original = audio.copy()
    commands: list[list[str]] = []
    monkeypatch.setattr("video_processing.ffmpeg_io._run_ffmpeg", commands.append)

    assert encode_audio_file(audio, 48000, tmp_path / "out.mp3", tmp_path) == tmp_path / "out.mp3"

    rate, actual = wavfile.read(tmp_path / "processed.wav")
    assert rate == 48000
    assert actual.dtype == np.int16
    np.testing.assert_array_equal(actual, pcm)
    np.testing.assert_array_equal(audio, original)
    assert "libmp3lame" in commands[0]
