# Security baseline

- Store secrets in approved secret manager; never commit `.env`.
- Require TLS and enterprise SSO before production.
- Enforce meeting-level authorization for recordings, transcripts, minutes and exports.
- Encrypt files and backups at rest; agree retention and secure deletion with data owners.
- Audit view, download, edit, approve and delete operations.
- Obtain required recording notice/consent and comply with internal policies.
- Do not send audio, transcript, embeddings or prompts to external AI services.
- Treat LLM content as untrusted draft; require human approval.
- Restrict upload sizes/types, storage quotas and worker concurrency.
- Keep Redis, SQL Server and NAS ports inside trusted networks.
