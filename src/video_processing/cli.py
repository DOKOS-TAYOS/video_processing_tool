from __future__ import annotations

import argparse
from pathlib import Path

from video_processing.config import load_app_config
from video_processing.dialogs import pick_input_file, pick_output_directory
from video_processing.ffmpeg_io import FFmpegCommandError, FFmpegNotAvailableError
from video_processing.mode_1 import Mode1Result, process_mode_1_job
from video_processing.mode_2 import Mode2Result, process_mode_2_job
from video_processing.processing import ProcessResult, process_audio_job


def _resolve_input_path(input_path: Path | None) -> Path:
    if input_path is not None:
        return input_path

    print("Abriendo selector de archivo...")
    chosen_path = pick_input_file()
    if chosen_path is None:
        print("No se selecciono ningun archivo de entrada.")
        raise SystemExit(1)
    return chosen_path


def _resolve_output_directory(output_dir: Path | None) -> Path:
    if output_dir is not None:
        return output_dir

    print("Abriendo selector de carpeta de salida...")
    chosen_path = pick_output_directory()
    if chosen_path is None:
        print("No se selecciono ninguna carpeta de salida.")
        raise SystemExit(1)
    return chosen_path


def _print_result(result: ProcessResult | None) -> None:
    if result is None:
        return

    for warning in result.warnings:
        print(f"Aviso: {warning}")
    print(f"Audio procesado guardado en: {result.output_path}")


def _print_mode_1_result(result: Mode1Result | None) -> None:
    if result is None:
        return

    for warning in result.warnings:
        print(f"Aviso: {warning}")
    print(f"Audio procesado guardado en: {result.output_path}")
    print(f"Plan de edicion guardado en: {result.edit_plan_path}")
    if result.recommended_anchor is not None:
        print(f"Ancla recomendada: {result.recommended_anchor}")


def _print_mode_2_result(result: Mode2Result | None) -> None:
    if result is None:
        return

    for warning in result.warnings:
        print(f"Aviso: {warning}")
    print(f"Audio procesado guardado en: {result.output_path}")
    print(f"Plan de edicion guardado en: {result.edit_plan_path}")
    if result.recommended_anchor is not None:
        print(f"Ancla recomendada: {result.recommended_anchor}")
    if result.video_sync.offset_anchor is not None:
        print(
            "Offset externo-camara: "
            f"{result.video_sync.external_audio_offset_seconds:.3f} s "
            f"({result.video_sync.offset_anchor})"
        )


def _resolve_output_format(output_format: str | None, default_output_format: str) -> str:
    resolved_output_format = (output_format or default_output_format).lower()
    if resolved_output_format not in {"wav", "mp3"}:
        print("El formato de salida debe ser wav o mp3.")
        raise SystemExit(1)
    return resolved_output_format


def _handle_processing_error(error: Exception) -> None:
    print(str(error))
    raise SystemExit(1) from error


def process_audio_command(
    input_path: Path | None = None,
    output_dir: Path | None = None,
    output_format: str | None = None,
    config_path: Path | None = None,
) -> None:
    """Procesa un audio o medio compatible y exporta solo el audio final."""
    config = load_app_config(config_path)
    resolved_input_path = _resolve_input_path(input_path)
    resolved_output_dir = _resolve_output_directory(output_dir)
    resolved_output_format = _resolve_output_format(output_format, config.default_output_format)

    if not resolved_input_path.exists():
        print(f"No existe el archivo de entrada: {resolved_input_path}")
        raise SystemExit(1)

    try:
        result = process_audio_job(
            input_path=resolved_input_path,
            output_dir=resolved_output_dir,
            output_format=resolved_output_format,
            config=config,
        )
    except (FFmpegCommandError, FFmpegNotAvailableError) as error:
        _handle_processing_error(error)
    _print_result(result)


def mode_1_command(
    input_path: Path | None = None,
    output_dir: Path | None = None,
    output_format: str | None = None,
    config_path: Path | None = None,
) -> None:
    """Genera audio procesado y un plan JSON con sincronizacion base para video."""
    config = load_app_config(config_path)
    resolved_input_path = _resolve_input_path(input_path)
    resolved_output_dir = _resolve_output_directory(output_dir)
    resolved_output_format = _resolve_output_format(output_format, config.default_output_format)

    if not resolved_input_path.exists():
        print(f"No existe el archivo de entrada: {resolved_input_path}")
        raise SystemExit(1)

    try:
        result = process_mode_1_job(
            input_path=resolved_input_path,
            output_dir=resolved_output_dir,
            output_format=resolved_output_format,
            config=config,
        )
    except (FFmpegCommandError, FFmpegNotAvailableError) as error:
        _handle_processing_error(error)
    _print_mode_1_result(result)


def mode_2_command(
    video_path: Path,
    audio_path: Path,
    output_dir: Path | None = None,
    output_format: str | None = None,
    config_path: Path | None = None,
) -> None:
    """Procesa audio externo, calcula el offset con el video y exporta audio + JSON."""
    config = load_app_config(config_path)
    resolved_output_dir = _resolve_output_directory(output_dir)
    resolved_output_format = _resolve_output_format(output_format, config.default_output_format)

    if not video_path.exists():
        print(f"No existe el archivo de video: {video_path}")
        raise SystemExit(1)
    if not audio_path.exists():
        print(f"No existe el archivo de audio: {audio_path}")
        raise SystemExit(1)

    try:
        result = process_mode_2_job(
            video_path=video_path,
            audio_path=audio_path,
            output_dir=resolved_output_dir,
            output_format=resolved_output_format,
            config=config,
        )
    except (FFmpegCommandError, FFmpegNotAvailableError) as error:
        _handle_processing_error(error)
    _print_mode_2_result(result)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Procesado de audio para flujos de edicion de video.",
        allow_abbrev=False,
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name, handler in (
        ("process-audio", process_audio_command),
        ("mode-1", mode_1_command),
        ("mode-2", mode_2_command),
    ):
        command = commands.add_parser(
            name, help=handler.__doc__, description=handler.__doc__, allow_abbrev=False
        )
        if name == "mode-2":
            command.add_argument("--video", dest="video_path", type=Path, required=True)
            command.add_argument("--audio", dest="audio_path", type=Path, required=True)
        else:
            command.add_argument("--input", dest="input_path", type=Path)
        command.add_argument("--output-dir", type=Path)
        command.add_argument("--format", dest="output_format")
        command.add_argument("--config", dest="config_path", type=Path)
        command.set_defaults(handler=handler)
    return parser


def run_cli(argv: list[str] | None = None) -> int:
    try:
        args = vars(_build_parser().parse_args(argv))
        handler = args.pop("handler")
        args.pop("command")
        handler(**args)
    except SystemExit as error:
        return error.code if isinstance(error.code, int) else 1
    return 0
