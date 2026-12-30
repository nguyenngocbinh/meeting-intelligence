# Security baseline

- Keep secrets in a secret manager; never commit `.env`.
- Require TLS and enterprise SSO before production.
- Enforce meeting-level authorization on audio, transcripts, minutes and exports.
- Encrypt files and backups at rest; define retention and secure deletion.
- Audit view, download, edit, approve and delete operations.
- Obtain required recording notice/consent.
- Do not send audio, transcripts, embeddings or prompts to external AI services.
- Treat AI output as draft and require human approval.
- Limit upload sizes/types, quotas and worker concurrency.
- Restrict Redis, SQL Server and storage to trusted networks.
