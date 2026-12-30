# Local Ollama meeting analysis

The analysis worker calls the Ollama `/api/chat` endpoint on the configured internal host. It chunks transcripts to a bounded character budget, requests JSON output, validates the response with Pydantic and discards decisions/action items whose source segment IDs are not present in the input chunk.

The worker stores:
- Draft decisions in `decision`.
- Draft action items in `action_item`.
- Full structured summary, topics, risks and open questions in `meeting_minutes.content_json`.

All minutes are stored with status `DRAFT`; this pipeline does not publish or approve content. A reviewer UI and approval-history workflow are still required. Configure `OLLAMA_BASE_URL` and `OLLAMA_MODEL` to an internal Ollama service. No external AI endpoint is used.
