# TinyASR integration

This project integrates the C API from [dkaraush/tinyasr](https://github.com/dkaraush/tinyasr), pinned to commit `c2e03f26442ab2e4b9e14c3919a85eede2f86d84`. The API header currently identifies itself as version 10.

## Native library and models

The upstream Cargo manifest produces an `.rlib` and static library by default. The setup scripts add `cdylib` to the local checkout so Python `ctypes` can load a shared library/DLL. They do not change or vendor upstream source into this repository.

Rust 1.89 or newer is required because the upstream runtime uses AVX-512 target features stabilized in that release. The native build scripts compile the pinned upstream revision locally.

Run on Windows PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup_tinyasr.ps1
```

On Linux:

```bash
bash scripts/setup_tinyasr.sh
```

The scripts build the pinned source and download the Vietnamese `vi.tzf.gz` model plus `silero_vad.onnx.gz`, then decompress them because `tinyasr_load_file` expects uncompressed files. Keep these binaries and model files out of Git; `.gitignore` excludes `.build/` and `models/`.

Set these values in `.env` using the paths printed by the setup script:

- `ASR_BACKEND=tinyasr`
- `TINYASR_LIBRARY_PATH=...`
- `TINYASR_MODEL_PATH=.../vi.tzf`
- `TINYASR_VAD_PATH=.../silero_vad.onnx`
- `TINYASR_LANGUAGE=vi`
- `TINYASR_THREADS=4`

## Python adapter

The adapter loads the model once per worker task, configures native threads, creates a file-recognition handle, streams bounded 10-second PCM chunks, drains JSON results after each push, finishes and drains the final results, and releases native handles. Input must be mono 16 kHz signed 16-bit PCM WAV, produced by FFmpeg.

TinyASR's file API returns text and word timestamps; the adapter maps these to transcript segments. The C API documents that returned JSON strings are owned by the native object, so each result is decoded immediately before calling `tinyasr_file_next` again.

## Validation before production

- Confirm the DLL/shared library architecture matches Python (x64) and operating system.
- Confirm the model file includes language code `vi`.
- Run the adapter unit test and a non-sensitive Vietnamese audio fixture.
- Measure WER/CER, processing time, peak memory and concurrent worker behavior.
- Do not claim speaker diarization from TinyASR output; speaker attribution must come from Teams VTT or a separately validated diarization component.
