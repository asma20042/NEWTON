# Security policy

## Supported versions

NEWTON 1.0.0-rc.1 is a source-only release candidate for evaluation. It is
not a security-certified product. Report any suspected vulnerability before
using it in a sensitive environment.

## Reporting a vulnerability

Please use the repository's private vulnerability reporting feature when
available (Security > Report a vulnerability). Do not post recordings,
personal data, credentials, or exploitable details in public issues.
If private reporting is not yet enabled, open a general issue requesting
a private reporting channel without disclosing the vulnerability itself.

Include the affected version, operating system, safe reproduction steps,
expected and actual behavior, and any relevant sanitized diagnostic output.
There is no guaranteed response or remediation SLA during the preview.

## Safe installation

Use the reviewed source release and hash-pinned requirements. Do not bypass
failed integrity checks or disable Windows security. Do not run as an
administrator. Keep Python, Windows, and optional Ollama updated.

See SECURITY-REVIEW.md and DEPENDENCY-REVIEW.md for the review scope,
evidence and limitations.
