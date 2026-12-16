# video-processing

CLI en Python para procesar audio con un flujo inspirado en un workflow personal tipo Audacity (sin afiliacion con el software Audacity) y dejar el proyecto listo para fases futuras de sincronizacion y recorte.

## Requisitos y comandos

- Git, Python 3.12 y FFmpeg/FFprobe disponibles en la terminal.
- Trabaja desde la raíz de la copia del repositorio. Usa archivos propios o de prueba.
- [Instalar](#instalación-desde-cero) · [Procesar audio](#procesar-audio) · [Modo 1](#modo-1) · [Modo 2](#modo-2) · [Pruebas](#pruebas-locales) · [Build Windows](#build-windows).

## Instalación desde cero

Instala Git y Python 3.12 antes de ejecutar estos bloques. Para FFmpeg en Windows,
puedes usar WinGet (si está disponible) o los paquetes enlazados desde
[ffmpeg.org/download.html](https://ffmpeg.org/download.html). Si instalas FFmpeg
manualmente, añade su carpeta de ejecutables al PATH.

```powershell
winget install --id Gyan.FFmpeg --exact
```

Abre una terminal nueva y verifica que ambos ejecutables responden. Desde una
carpeta donde quieras crear la copia local:

```powershell
git clone https://github.com/DOKOS-TAYOS/video_processing_tool.git
cd video_processing_tool
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
ffmpeg -version
ffprobe -version
.\.venv\Scripts\video-processing.exe --help
```

Linux (por ejemplo Ubuntu/Debian): instala FFmpeg con
`sudo apt install ffmpeg` y asegúrate de disponer de Python 3.12 con soporte venv.
Desde la carpeta de descarga:

```bash
git clone https://github.com/DOKOS-TAYOS/video_processing_tool.git
cd video_processing_tool
python3.12 -m venv .venv
.venv/bin/python -m pip install -e .
ffmpeg -version
ffprobe -version
.venv/bin/video-processing --help
```

El último comando muestra los subcomandos disponibles. Si falla algún paso,
corrige el error antes de continuar. No es necesario activar el entorno.
Los bloques siguientes asumen que la instalación ha terminado y que estás en la
raíz del repositorio. Para actualizar una copia limpia, revisa `git status`,
ejecuta `git pull --ff-only` y repite la instalación editable con el intérprete
del entorno. No sobrescribas ajustes locales.

## Procesar audio

Para seleccionar el archivo y la carpeta de salida mediante diálogos (requiere
una sesión gráfica con Tkinter):

```powershell
.\.venv\Scripts\video-processing.exe process-audio
```

Para indicar rutas sin diálogos, PowerShell:

```powershell
$audio = Read-Host "Ruta del archivo de audio"
$salida = Read-Host "Ruta de una carpeta de salida nueva o vacía"
.\.venv\Scripts\video-processing.exe process-audio --input $audio --output-dir $salida --format wav
```

Linux/Bash:

```bash
read -r -p "Ruta del archivo de audio: " audio
read -r -p "Carpeta de salida nueva o vacía: " salida
.venv/bin/video-processing process-audio --input "$audio" --output-dir "$salida" --format wav
```

El resultado es un archivo de audio procesado; la CLI imprime su ruta.
Puedes elegir `--format mp3` en lugar de `wav`.

## Modo 1

Genera audio procesado y un plan de edición JSON a partir de un vídeo o medio
con audio. PowerShell:

```powershell
$entrada = Read-Host "Ruta del vídeo o medio"
$salida = Read-Host "Carpeta de salida nueva o vacía"
.\.venv\Scripts\video-processing.exe mode-1 --input $entrada --output-dir $salida --format wav
```

Linux/Bash:

```bash
read -r -p "Ruta del vídeo o medio: " entrada
read -r -p "Carpeta de salida nueva o vacía: " salida
.venv/bin/video-processing mode-1 --input "$entrada" --output-dir "$salida" --format wav
```

Comprueba el audio `__processed.wav` y el plan `__edit_plan.json`. El plan
incluye `speech_start`, `first_loud_sound`, `recommended_anchor` y avisos cuando
no hay una marca fiable. No equivale a un vídeo final ya editado.

## Modo 2

Combina vídeo y audio externo de una misma grabación. El audio de cámara
permite estimar el offset; el audio externo se procesa y exporta.

```powershell
$video = Read-Host "Ruta del vídeo"
$audio = Read-Host "Ruta del audio externo"
$salida = Read-Host "Carpeta de salida nueva o vacía"
.\.venv\Scripts\video-processing.exe mode-2 --video $video --audio $audio --output-dir $salida --format wav
```

```bash
read -r -p "Ruta del vídeo: " video
read -r -p "Ruta del audio externo: " audio
read -r -p "Carpeta de salida nueva o vacía: " salida
.venv/bin/video-processing mode-2 --video "$video" --audio "$audio" --output-dir "$salida" --format wav
```

Revisa el audio y el JSON: `inputs`, `video_sync` y `edits`. Comprueba el offset
y los avisos antes de utilizar el plan para editar vídeo.

## Prueba sintética

Desde la raíz, con FFmpeg instalado, crea una señal de prueba en una carpeta
temporal nueva. No sirve para evaluar detección de voz real.

```powershell
$demo = Join-Path ([System.IO.Path]::GetTempPath()) ("video-processing-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $demo | Out-Null
ffmpeg -n -f lavfi -i "sine=frequency=440:duration=5" (Join-Path $demo "demo.wav")
if ($LASTEXITCODE -ne 0) { throw "Falló FFmpeg" }
.\.venv\Scripts\video-processing.exe process-audio --input (Join-Path $demo "demo.wav") --output-dir $demo --format wav
Get-ChildItem $demo
```

El directorio debe contener el WAV de entrada y el procesado si el comando
termina correctamente. Esta receta está contrastada con las opciones de la CLI;
no constituye una prueba de instalación ejecutada en todos los sistemas.

## Pruebas locales

Instala el extra de desarrollo en el entorno existente y ejecuta las pruebas
desde la raíz.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
```

```bash
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m pytest
.venv/bin/python -m ruff check .
```

Si la CLI no arranca, comprueba el intérprete, el PATH de FFmpeg/FFprobe y
`--help` del subcomando. Si faltan los diálogos en Linux, usa rutas explícitas
o instala Tkinter para tu distribución e intérprete.

## Configuracion

El preset editable vive en `config/settings.toml`.

Si `config/user_curve.csv` no existe, el programa usa `config/audacity_default_curve.csv` (curva EQ propia de este proyecto, inspirada en un workflow tipo Audacity; no proviene del software Audacity).

La seccion `[sync_detection]` controla la deteccion base para `mode-1`:

- `speech_window_ms`: tamano de ventana RMS para buscar el inicio de habla.
- `speech_min_duration_ms`: tiempo minimo sostenido por encima del umbral para aceptar voz.
- `speech_threshold_dbfs`: umbral de energia para detectar voz.
- `loud_sound_window_ms`: ventana de suavizado para buscar el primer sonido fuerte.
- `loud_sound_threshold_dbfs`: umbral de amplitud para detectar el primer pico relevante.

La seccion `[silence_editing]` controla el recorte temporal del audio final:

- `silence_threshold_dbfs`: nivel maximo para considerar un tramo como silencio.
- `min_trim_silence_seconds`: silencio minimo para recortarlo.
- `long_pause_seconds`: a partir de aqui se inserta marca sonora en vez de dejar el silencio completo.
- `edge_padding_seconds`: margen que se conserva al entrar y al salir del silencio.

La seccion `[pause_marker]` define el beep neutro para pausas largas:

- `beep_frequency_hz`
- `beep_duration_ms`
- `beep_level_dbfs`
- `fade_ms`

## JSON de salida

El `edit_plan.json` conserva los campos ya existentes y ahora puede incluir:

- `inputs`
- `video_sync`
- `edits`

`edits` contiene operaciones como:

- `trim_silence`
- `pause_marker`

Cada operacion registra tiempos de origen y tiempos de salida para poder reutilizar el plan en la fase de video.

## Licencia

MIT — ver `LICENSE`. Copyright (c) 2026 Alejandro Mata Ali.

Dependencias de terceros y FFmpeg (runtime externo, no incluido): `NOTICE` y `THIRD_PARTY_LICENSES.md`.

## Build Windows

Desde la raíz de la copia instalada con `.venv` de Windows, genera un `.exe` único. El script instala el extra `build-win` y empaqueta `config/`. FFmpeg sigue siendo un requisito externo:

```powershell
.\scripts\build_windows_exe.ps1
```

El ejecutable se deja en:

```powershell
dist\video-processing.exe
```

Comprobaciones rapidas recomendadas despues del build:

```powershell
.\dist\video-processing.exe --help
.\dist\video-processing.exe mode-1 --help
.\dist\video-processing.exe mode-2 --help
```
