# Microsoft Teams integration

MVP should use Microsoft Graph post-meeting recording/transcript artifacts. Start with manual uploads until the Microsoft 365 admin approves an Entra application, least-privilege permissions, meeting access model and recording/transcription policies.

Verify actual tenant support for VTT speaker attribution, meeting scope and artifact availability. Use outbound polling in private-only networks. Graph change notifications require HTTPS callback reachable by Microsoft; use a hardened DMZ relay or polling. Never log credentials, tokens, transcript content or signed download URLs.

Graph artifact retrieval is not live audio. A Teams real-time media bot is a separate hosting and compliance workstream.
