# Security Policy

## Reporting a vulnerability

Please use GitHub's private vulnerability reporting for the public repository
when available. Do not include active manifest URLs, access tokens, cookies,
OAuth credentials, or personally identifying Kodi logs in a public issue.

Include the affected Find It version, Kodi version, operating system, a minimal
synthetic reproduction, and the security impact. Redact URL path credentials
and sensitive query values before attaching diagnostics.

## Data boundaries

Find It stores settings, caches, Trakt tokens, favourites, history, and exported
library content in Kodi's user profile. None of those files belong in this
source repository. A packaged release contains empty settings defaults and no
service credentials.

Playback is disabled independently for each configured manifest until the user
acknowledges that they are authorised to access the streams it supplies.
