# Security policy

## Supported versions

Security fixes are applied to the latest development version on the default branch. This project is currently an alpha-stage simulator and is not certified for controlling physical robots.

## Reporting a vulnerability

Do not publish exploit details in a public issue. Use GitHub's private vulnerability reporting feature for this repository when it is enabled. Include the affected revision, impact, reproduction steps, and any safe mitigation.

## Deployment boundaries

- The HTTP service binds to `127.0.0.1` by default.
- The built-in server is intended for local development and trusted simulation environments.
- Do not expose the service directly to an untrusted network or the public internet.
- Put any externally reachable deployment behind an authenticated reverse proxy and TLS termination.
- Keep simulator state and mission inputs synthetic until a separate safety and security review approves any real-world integration.
- Never commit API keys, credentials, private telemetry, or local environment files.

## Continuous integration

The CI workflow uses read-only repository permissions. Dependabot checks the Python and GitHub Actions dependency surfaces on a monthly schedule.
