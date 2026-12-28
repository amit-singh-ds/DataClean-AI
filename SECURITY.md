# Security policy

DataClean AI processes files locally. Run the app on loopback only; do not expose its development server to a network. Keep Python and dependencies supported and use the latest available release.

## Report a vulnerability

Prefer GitHub's private vulnerability reporting if the repository offers it (Security → Report a vulnerability). If private reporting is unavailable, open a minimal public issue asking for a private contact method without including exploit details, credentials, personal data, or real client files.

Include the affected version, environment, minimal synthetic reproduction, expected behavior, and impact through an appropriate private channel. Do not attach sensitive datasets. Maintainers will review reports as availability permits; no response-time guarantee is made.

## Known scope

Spreadsheet formula guards are conservative and cannot guarantee behavior in every spreadsheet application. Review exported data, use trusted inputs, and prefer literal XLSX cells when appropriate. Source-check attestations are not independent verification. The included server is single-user and local, not a hardened multi-user deployment.
