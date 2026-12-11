from pathlib import Path

import pytest

from video_processing.cli import run_cli
from video_processing.ffmpeg_io import FFmpegNoAudioStreamError


def test_cli_asks_for_dialogs_when_paths_are_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    chosen_input = tmp_path / "input.wav"
    chosen_input.write_bytes(b"audio")
    chosen_output = tmp_path / "output"
    chosen_output.mkdir()

    monkeypatch.setattr("video_processing.cli.pick_input_file", lambda: chosen_input)
    monkeypatch.setattr("video_processing.cli.pick_output_directory", lambda: chosen_output)
    monkeypatch.setattr(
        "video_processing.cli.process_audio_job",
        lambda input_path, output_dir, output_format, config: None,
    )

    result = run_cli(["process-audio"])

    assert result == 0
    output = capsys.readouterr().out
    assert "Abriendo selector de archivo" in output
    assert "Abriendo selector de carpeta de salida" in output


def test_cli_uses_explicit_paths_without_opening_dialogs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    input_path = tmp_path / "voice.wav"
    input_path.write_bytes(b"audio")
    output_dir = tmp_path / "out"
    received: dict[str, Path | str] = {}

    monkeypatch.setattr(
        "video_processing.cli.pick_input_file",
        lambda: (_ for _ in ()).throw(AssertionError("No deberia abrir selector de archivo")),
    )
    monkeypatch.setattr(
        "video_processing.cli.pick_output_directory",
        lambda: (_ for _ in ()).throw(AssertionError("No deberia abrir selector de carpeta")),
    )

    def fake_process_audio_job(
        input_path: Path, output_dir: Path, output_format: str, config: object
    ) -> None:
        received["input"] = input_path
        received["output_dir"] = output_dir
        received["format"] = output_format

    monkeypatch.setattr("video_processing.cli.process_audio_job", fake_process_audio_job)

    result = run_cli(
        [
            "process-audio",
            "--input",
            str(input_path),
            "--output-dir",
            str(output_dir),
            "--format",
            "mp3",
        ]
    )

    assert result == 0
    assert received == {"input": input_path, "output_dir": output_dir, "format": "mp3"}


def test_cli_mode_1_uses_explicit_paths_without_opening_dialogs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    input_path = tmp_path / "clip.mp4"
    input_path.write_bytes(b"video")
    output_dir = tmp_path / "out"
    received: dict[str, Path | str] = {}

    monkeypatch.setattr(
        "video_processing.cli.pick_input_file",
        lambda: (_ for _ in ()).throw(AssertionError("No deberia abrir selector de archivo")),
    )
    monkeypatch.setattr(
        "video_processing.cli.pick_output_directory",
        lambda: (_ for _ in ()).throw(AssertionError("No deberia abrir selector de carpeta")),
    )

    def fake_process_mode_1_job(
        input_path: Path, output_dir: Path, output_format: str, config: object
    ) -> None:
        received["input"] = input_path
        received["output_dir"] = output_dir
        received["format"] = output_format

    monkeypatch.setattr("video_processing.cli.process_mode_1_job", fake_process_mode_1_job)

    result = run_cli(
        [
            "mode-1",
            "--input",
            str(input_path),
            "--output-dir",
            str(output_dir),
            "--format",
            "mp3",
        ]
    )

    assert result == 0
    assert received == {"input": input_path, "output_dir": output_dir, "format": "mp3"}


def test_cli_mode_1_shows_clear_message_when_media_has_no_audio(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    input_path = tmp_path / "clip.mp4"
    input_path.write_bytes(b"video")
    output_dir = tmp_path / "out"

    monkeypatch.setattr(
        "video_processing.cli.process_mode_1_job",
        lambda input_path, output_dir, output_format, config: (_ for _ in ()).throw(
            FFmpegNoAudioStreamError(
                "El archivo no contiene una pista de audio utilizable para el modo 1."
            )
        ),
    )

    result = run_cli(["mode-1", "--input", str(input_path), "--output-dir", str(output_dir)])

    assert result == 1
    assert (
        "El archivo no contiene una pista de audio utilizable para el modo 1."
        in capsys.readouterr().out
    )


def test_cli_mode_2_uses_explicit_paths_without_opening_dialogs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    video_path = tmp_path / "clip.mp4"
    audio_path = tmp_path / "voice.wav"
    video_path.write_bytes(b"video")
    audio_path.write_bytes(b"audio")
    output_dir = tmp_path / "out"
    received: dict[str, Path | str] = {}

    monkeypatch.setattr(
        "video_processing.cli.pick_input_file",
        lambda: (_ for _ in ()).throw(AssertionError("No deberia abrir selector de archivo")),
    )
    monkeypatch.setattr(
        "video_processing.cli.pick_output_directory",
        lambda: (_ for _ in ()).throw(AssertionError("No deberia abrir selector de carpeta")),
    )

    def fake_process_mode_2_job(
        video_path: Path,
        audio_path: Path,
        output_dir: Path,
        output_format: str,
        config: object,
    ) -> None:
        received["video"] = video_path
        received["audio"] = audio_path
        received["output_dir"] = output_dir
        received["format"] = output_format

    monkeypatch.setattr("video_processing.cli.process_mode_2_job", fake_process_mode_2_job)

    result = run_cli(
        [
            "mode-2",
            "--video",
            str(video_path),
            "--audio",
            str(audio_path),
            "--output-dir",
            str(output_dir),
            "--format",
            "mp3",
        ]
    )

    assert result == 0
    assert received == {
        "video": video_path,
        "audio": audio_path,
        "output_dir": output_dir,
        "format": "mp3",
    }


def test_cli_mode_2_shows_clear_message_when_video_has_no_audio_reference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    video_path = tmp_path / "clip.mp4"
    audio_path = tmp_path / "voice.wav"
    video_path.write_bytes(b"video")
    audio_path.write_bytes(b"audio")
    output_dir = tmp_path / "out"

    monkeypatch.setattr(
        "video_processing.cli.process_mode_2_job",
        lambda video_path, audio_path, output_dir, output_format, config: (_ for _ in ()).throw(
            FFmpegNoAudioStreamError(
                "El archivo no contiene una pista de audio utilizable para el modo 2."
            )
        ),
    )

    result = run_cli(
        [
            "mode-2",
            "--video",
            str(video_path),
            "--audio",
            str(audio_path),
            "--output-dir",
            str(output_dir),
        ]
    )

    assert result == 1
    assert (
        "El archivo no contiene una pista de audio utilizable para el modo 2."
        in capsys.readouterr().out
    )


@pytest.mark.parametrize("command", ["process-audio", "mode-1", "mode-2"])
def test_cli_help(command: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_cli([command, "--help"]) == 0
    output = capsys.readouterr().out
    for option in ("--output-dir", "--format", "--config"):
        assert option in output
    assert ("--video" if command == "mode-2" else "--input") in output


@pytest.mark.parametrize("args", [[], ["unknown"], ["mode-2"], ["process-audio", "--out", "x"]])
def test_cli_invalid_arguments(args: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    assert run_cli(args) == 2
    assert "error:" in capsys.readouterr().err


def test_cli_cancelled_dialog(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("video_processing.cli.pick_input_file", lambda: None)
    assert run_cli(["process-audio"]) == 1
    assert "No se selecciono ningun archivo de entrada" in capsys.readouterr().out
