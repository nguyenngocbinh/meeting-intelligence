# Microsoft Teams integration

Start with manual upload, then add Microsoft Graph post-meeting recording/transcript download after Entra app permissions and tenant policies are approved. Verify meeting scope, RSC/application permission support, VTT speaker attribution and recording policy in the target tenant. Use outbound polling for private-only environments. Graph change notifications require an HTTPS endpoint reachable by Microsoft; otherwise use polling or a hardened DMZ relay. Never log tokens or meeting content. Real-time media bot is a separate platform workstream.
