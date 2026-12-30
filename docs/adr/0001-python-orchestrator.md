# ADR 0001: Python as the provisioning orchestrator

## Status

Accepted

## Context

The previous provisioning flow was a Bash script. It worked but was harder to
test, harder to extend and duplicated package information in a Markdown guide.
The repository is meant to demonstrate Linux environment control and software
design skills.

## Decision

Implement the provisioning logic in Python 3.11+ using only the standard
library, with `argparse` as the CLI framework.

Configuration payloads remain in their native formats (INI, Lua) and package
lists remain plain text manifests. Python orchestrates; it does not rewrite
configuration formats.

## Consequences

- The pipeline is unit-testable with fake runners and temporary home directories.
- No runtime dependencies need to be installed.
- Shell scripts are no longer required for provisioning.
- Writing new steps requires touching Python code rather than appending shell.
