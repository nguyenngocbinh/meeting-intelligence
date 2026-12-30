# TinyASR integration

TinyASR C API requires mono float PCM at 16 kHz in [-1,1]. Decode media with FFmpeg and convert PCM samples to float32. Use version-compatible recognizer and Silero VAD model files. For full-file recognition: load model; set threads before processing; create file handle with language `vi`; push bounded PCM chunks; drain `tinyasr_file_next`; finish and drain remaining output; free handles. Copy returned JSON immediately because native strings are owned by the object and valid only until its next call.

The Python adapter is currently a deliberate NotImplemented boundary. Do not set ASR_BACKEND=tinyasr until ctypes bindings are implemented and tested against the pinned header and binary. Validate timestamps, empty/corrupt audio, long recordings and Vietnamese domain WER/CER.
