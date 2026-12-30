# TinyASR integration

TinyASR C API input is mono float PCM at 16 kHz in [-1,1]. Decode audio/video with FFmpeg, then convert PCM samples to float32. Use recognizer and Silero VAD models compatible with the exact TinyASR library version.

Full-file lifecycle: load model, configure threads before processing, create file handle using `vi`, push bounded PCM chunks, drain `tinyasr_file_next`, finish and drain remaining results, then free handles. Copy JSON output immediately because returned strings are owned by the native object and valid only until its next call.

The current Python adapter deliberately raises NotImplementedError. Do not set ASR_BACKEND=tinyasr until ctypes bindings are implemented and ABI-tested against the pinned header and native binary. Validate timestamp bounds, empty/corrupt input, long recordings and Vietnamese domain WER/CER.
