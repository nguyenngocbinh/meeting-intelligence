# Architecture

MVP processes post-meeting artifacts from Graph or manual upload. Store original media and SHA-256; normalize via FFmpeg to mono 16 kHz; run TinyASR in a worker; preserve timestamps; prefer Teams VTT speaker attribution; evaluate diarization as fallback; analyze bounded transcript chunks; require source segment IDs for every extracted decision/action; generate editable draft minutes; human approval before publication.

Every stage must be idempotent and independently retryable. Graph artifact retrieval is asynchronous and not a live audio stream.
